"""Unit and Integration Tests for M1.1 Identity, Session Invalidation & Account Lifecycle.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Security & Identity Architecture
Milestone: M1.1 - Complete RBAC, Identity & Permission Architecture
"""

import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.migrations import run_migrations
from backend.app.database.seeder import seed_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from backend.app.services.security import create_access_token, hash_password


class TestM11IdentityAndSession(unittest.TestCase):
    """Rigorous verification suite for M1.1 User Lifecycle, JWT Token Invalidation, and Brute-Force Lockout."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m11_identity_")
        cls.db_path = os.path.join(cls.temp_dir, "m11_identity.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        run_migrations(conn)
        seed_database(conn)
        conn.close()

        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_active_account_authentication_succeeds(self):
        """Active user can authenticate and receives valid JWT token with token_version."""
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("access_token", data)
        self.assertEqual(data["user"]["account_status"], "Active")
        self.assertGreaterEqual(data["user"]["token_version"], 1)

    def test_02_suspended_account_rejected_at_login_and_token_eval(self):
        """Suspended account cannot authenticate and existing JWT tokens are immediately rejected."""
        # 1. Login user to get valid token
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "warden",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        token = resp.json()["access_token"]
        user_id = resp.json()["user"]["id"]

        # 2. Token works initially
        me_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me_resp.status_code, 200)

        # 3. Suspend user account in DB
        with get_db_connection() as conn:
            conn.execute(
                "UPDATE users SET account_status = 'Suspended', status_reason = 'Disciplinary hold' WHERE id = ?",
                (user_id,)
            )
            conn.commit()

        # 4. Token must now be rejected immediately
        me_resp2 = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me_resp2.status_code, 401)
        self.assertIn("suspended", me_resp2.json()["detail"].lower())

        # 5. Subsequent login must be rejected
        login_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "warden",
            "password": "Password123!"
        })
        self.assertEqual(login_resp.status_code, 401)
        self.assertIn("suspended", login_resp.json()["detail"].lower())

        # Restore account for subsequent tests
        with get_db_connection() as conn:
            conn.execute("UPDATE users SET account_status = 'Active' WHERE id = ?", (user_id,))
            conn.commit()

    def test_03_deactivated_account_rejected(self):
        """Deactivated account cannot log in and tokens are rejected."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id FROM users WHERE username = 'accountant'").fetchone()
            user_id = user["id"]
            conn.execute("UPDATE users SET account_status = 'Deactivated' WHERE id = ?", (user_id,))
            conn.commit()

        login_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "accountant",
            "password": "Password123!"
        })
        self.assertEqual(login_resp.status_code, 401)
        self.assertIn("deactivated", login_resp.json()["detail"].lower())

        # Restore
        with get_db_connection() as conn:
            conn.execute("UPDATE users SET account_status = 'Active' WHERE id = ?", (user_id,))
            conn.commit()

    def test_04_session_revocation_via_token_version(self):
        """Changing token_version immediately invalidates older JWT tokens without waiting for expiry."""
        # 1. Login user
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        token1 = resp.json()["access_token"]
        user_id = resp.json()["user"]["id"]

        # Token 1 works
        self.assertEqual(
            self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token1}"}).status_code,
            200
        )

        # 2. Revoke user sessions
        AuthService.revoke_user_sessions(user_id)

        # 3. Token 1 must now be rejected because token_version in token is older than DB
        revoked_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token1}"})
        self.assertEqual(revoked_resp.status_code, 401)
        self.assertTrue(any(w in revoked_resp.json()["detail"].lower() for w in ("revoked", "invalidated")))

        # 4. New login issues fresh token with updated token_version
        resp2 = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        self.assertEqual(resp2.status_code, 200)
        token2 = resp2.json()["access_token"]

        self.assertEqual(
            self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token2}"}).status_code,
            200
        )

    def test_05_password_change_invalidates_all_active_sessions(self):
        """User password change revokes all active sessions immediately."""
        # Login
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "rohan",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        token = resp.json()["access_token"]

        # Change password
        ch_resp = self.client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "Password123!",
                "new_password": "NewSecretPassword456!"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(ch_resp.status_code, 200)

        # Old token must now be invalid
        me_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me_resp.status_code, 401)

        # Login with new password succeeds
        new_login = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "rohan",
            "password": "NewSecretPassword456!"
        })
        self.assertEqual(new_login.status_code, 200)

        # Reset password back
        new_token = new_login.json()["access_token"]
        self.client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "NewSecretPassword456!",
                "new_password": "Password123!"
            },
            headers={"Authorization": f"Bearer {new_token}"}
        )

    def test_06_brute_force_lockout_after_five_failed_attempts(self):
        """Account locks after 5 consecutive failed login attempts."""
        username = "messmanager"
        # Reset any prior failures
        with get_db_connection() as conn:
            conn.execute(
                "UPDATE users SET failed_login_attempts = 0, locked_until = NULL, account_status = 'Active' WHERE username = ?",
                (username,)
            )
            conn.commit()

        # 5 failed login attempts
        for i in range(5):
            fail_resp = self.client.post("/api/v1/auth/login", json={
                "username_or_email": username,
                "password": "WrongPassword!"
            })
            self.assertEqual(fail_resp.status_code, 401)

        # 6th attempt should be locked out (HTTP 429)
        lock_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": username,
            "password": "Password123!"
        })
        self.assertEqual(lock_resp.status_code, 429)
        self.assertIn("locked", lock_resp.json()["detail"].lower())

        # Cleanup
        with get_db_connection() as conn:
            conn.execute(
                "UPDATE users SET failed_login_attempts = 0, locked_until = NULL, account_status = 'Active' WHERE username = ?",
                (username,)
            )
            conn.commit()


if __name__ == "__main__":
    unittest.main()
