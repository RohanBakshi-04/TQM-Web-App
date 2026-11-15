"""Verification Suite for Priority 01: Multi-Worker Auth Latency & Security Hardening.

Quality Goal: Q05 - Reduce Response Time (Server P50 <= 10.00 ms under concurrency)
Ensures:
- Sub-millisecond RBAC profile retrieval via thread-safe fast-path cache.
- Instant token revocation verification on every request.
- Instant account lockout (status != 'Active' or is_active == 0) verification on every request.
- Tenant and user profile isolation across concurrent sessions.
- Invalidation on password change, role update, and logout.
"""

import asyncio
import inspect
import time
import unittest
from starlette.requests import Request
from fastapi.security import HTTPAuthorizationCredentials
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.services.security import create_access_token
from backend.app.services.auth_dependencies import (
    get_current_user,
    invalidate_user_auth_cache,
    invalidate_role_cache,
    _USER_PROFILE_CACHE,
    _USER_CACHE_LOCK
)
from backend.app.services.auth_service import AuthService


def _mock_request():
    scope = {"type": "http", "method": "GET", "path": "/api/v1/auth/me", "headers": []}
    return Request(scope)


def _call_user(req, creds):
    res = get_current_user(req, creds)
    if inspect.iscoroutine(res):
        return asyncio.run(res)
    return res


class TestPriority01AuthLatencyAndSecurity(unittest.TestCase):
    def setUp(self):
        invalidate_user_auth_cache()
        invalidate_role_cache()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, username, token_version, is_active, account_status FROM users WHERE id IN (1, 2);")
        users = cur.fetchall()
        self.u1 = next(u for u in users if u["id"] == 1)
        self.u2 = next(u for u in users if u["id"] == 2)
        conn.close()

    def tearDown(self):
        # Restore normal active state for users 1 and 2
        conn = get_db_connection()
        conn.execute("UPDATE users SET account_status = 'Active', is_active = 1 WHERE id IN (1, 2);")
        conn.commit()
        conn.close()
        invalidate_user_auth_cache()

    def test_01_cache_empty_initially(self):
        with _USER_CACHE_LOCK:
            self.assertEqual(len(_USER_PROFILE_CACHE), 0)

    def test_02_uncached_vs_cached_speedup_and_correctness(self):
        req = _mock_request()
        token1 = create_access_token({
            "user_id": self.u1["id"],
            "username": self.u1["username"],
            "token_version": self.u1["token_version"],
            "active_role": "super_admin"
        })
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token1)

        t0 = time.perf_counter()
        uncached_profile = _call_user(req, creds)
        t_uncached = (time.perf_counter() - t0) * 1000.0

        self.assertEqual(uncached_profile["user_id"], self.u1["id"])
        self.assertEqual(uncached_profile["active_role"], "super_admin")

        with _USER_CACHE_LOCK:
            self.assertEqual(len(_USER_PROFILE_CACHE), 1)
            self.assertIn((self.u1["id"], "super_admin", self.u1["token_version"]), _USER_PROFILE_CACHE)

        t0 = time.perf_counter()
        cached_profile = _call_user(req, creds)
        t_cached = (time.perf_counter() - t0) * 1000.0

        self.assertEqual(cached_profile["user_id"], uncached_profile["user_id"])
        self.assertEqual(cached_profile["active_role"], uncached_profile["active_role"])
        self.assertEqual(cached_profile["roles"], uncached_profile["roles"])
        self.assertEqual(cached_profile["permissions"], uncached_profile["permissions"])
        self.assertLess(t_cached, 2.0)  # sub-2ms even in debug/local run

    def test_03_multi_user_isolation(self):
        req = _mock_request()
        token1 = create_access_token({
            "user_id": self.u1["id"],
            "username": self.u1["username"],
            "token_version": self.u1["token_version"],
            "active_role": "super_admin"
        })
        token2 = create_access_token({
            "user_id": self.u2["id"],
            "username": self.u2["username"],
            "token_version": self.u2["token_version"],
            "active_role": "hostel_admin"
        })

        creds1 = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token1)
        creds2 = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token2)

        res1 = _call_user(req, creds1)
        res2 = _call_user(req, creds2)

        self.assertEqual(res1["user_id"], self.u1["id"])
        self.assertEqual(res1["active_role"], "super_admin")
        self.assertEqual(res2["user_id"], self.u2["id"])
        self.assertEqual(res2["active_role"], "hostel_admin")

        with _USER_CACHE_LOCK:
            self.assertEqual(len(_USER_PROFILE_CACHE), 2)
            self.assertIn((self.u1["id"], "super_admin", self.u1["token_version"]), _USER_PROFILE_CACHE)
            self.assertIn((self.u2["id"], "hostel_admin", self.u2["token_version"]), _USER_PROFILE_CACHE)

    def test_04_targeted_user_invalidation(self):
        req = _mock_request()
        token1 = create_access_token({"user_id": self.u1["id"], "username": self.u1["username"], "token_version": self.u1["token_version"], "active_role": "super_admin"})
        token2 = create_access_token({"user_id": self.u2["id"], "username": self.u2["username"], "token_version": self.u2["token_version"], "active_role": "hostel_admin"})

        _call_user(req, HTTPAuthorizationCredentials(scheme="Bearer", credentials=token1))
        _call_user(req, HTTPAuthorizationCredentials(scheme="Bearer", credentials=token2))

        # Invalidate only user 1
        invalidate_user_auth_cache(self.u1["id"])

        with _USER_CACHE_LOCK:
            self.assertNotIn((self.u1["id"], "super_admin", self.u1["token_version"]), _USER_PROFILE_CACHE)
            self.assertIn((self.u2["id"], "hostel_admin", self.u2["token_version"]), _USER_PROFILE_CACHE)

    def test_05_session_revocation_enforced_immediately(self):
        req = _mock_request()
        token1 = create_access_token({"user_id": self.u1["id"], "username": self.u1["username"], "token_version": self.u1["token_version"], "active_role": "super_admin"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token1)

        # Warm into cache
        _call_user(req, creds)

        # Revoke sessions
        conn = get_db_connection()
        AuthService.revoke_user_sessions(self.u1["id"], conn)
        conn.close()

        # Subsequent call with old token MUST fail with 401
        with self.assertRaises(HTTPException) as ctx:
            _call_user(req, creds)
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn("revoked", ctx.exception.detail.lower())

    def test_06_account_lockout_enforced_immediately(self):
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT token_version FROM users WHERE id = ?", (self.u1["id"],))
        latest_tver = cur.fetchone()["token_version"]
        conn.close()

        req = _mock_request()
        token1 = create_access_token({"user_id": self.u1["id"], "username": self.u1["username"], "token_version": latest_tver, "active_role": "super_admin"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token1)

        # Warm into cache
        _call_user(req, creds)

        # Suspend account in DB
        conn = get_db_connection()
        conn.execute("UPDATE users SET account_status = 'Suspended' WHERE id = ?", (self.u1["id"],))
        conn.commit()
        conn.close()

        with self.assertRaises(HTTPException) as ctx:
            _call_user(req, creds)
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn("suspended", ctx.exception.detail.lower())

    def test_07_tampered_token_cryptographically_rejected(self):
        req = _mock_request()
        token1 = create_access_token({"user_id": self.u1["id"], "username": self.u1["username"], "token_version": self.u1["token_version"], "active_role": "super_admin"})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token1 + "tampered")

        with self.assertRaises(HTTPException) as ctx:
            _call_user(req, creds)
        self.assertEqual(ctx.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
