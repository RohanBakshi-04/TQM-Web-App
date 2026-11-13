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



    def test_07_token_version_exact_equality_matching_succeeds(self):
        """JWT token with exact matching token_version succeeds."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id, username, token_version FROM users WHERE username = 'superadmin'").fetchone()
            user_id = user["id"]
            db_ver = user["token_version"]

        token = create_access_token({
            "sub": "superadmin",
            "user_id": user_id,
            "roles": ["super_admin"],
            "active_role": "super_admin",
            "token_version": db_ver
        })
        resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["username"], "superadmin")

    def test_08_token_version_older_rejected(self):
        """JWT token with older token_version (lower than DB) is rejected with 401."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id, username, token_version FROM users WHERE username = 'superadmin'").fetchone()
            user_id = user["id"]
            db_ver = user["token_version"]

        older_token = create_access_token({
            "sub": "superadmin",
            "user_id": user_id,
            "roles": ["super_admin"],
            "active_role": "super_admin",
            "token_version": db_ver - 1
        })
        resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {older_token}"})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("revoked", resp.json()["detail"].lower())

    def test_09_token_version_higher_rejected(self):
        """JWT token with higher token_version (greater than DB) is rejected with 401."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id, username, token_version FROM users WHERE username = 'superadmin'").fetchone()
            user_id = user["id"]
            db_ver = user["token_version"]

        higher_token = create_access_token({
            "sub": "superadmin",
            "user_id": user_id,
            "roles": ["super_admin"],
            "active_role": "super_admin",
            "token_version": db_ver + 99
        })
        resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {higher_token}"})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("revoked", resp.json()["detail"].lower())

    def test_10_token_version_missing_rejected(self):
        """JWT token without token_version claim is rejected with 401."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id, username FROM users WHERE username = 'superadmin'").fetchone()
            user_id = user["id"]

        no_ver_token = create_access_token({
            "sub": "superadmin",
            "user_id": user_id,
            "roles": ["super_admin"],
            "active_role": "super_admin",
            "token_version": None
        })
        resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {no_ver_token}"})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("revoked", resp.json()["detail"].lower())

    def test_11_role_revocation_invalidates_session(self):
        """Mutating role status to Revoked increments token_version and invalidates tokens."""
        # 1. Login warden
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "warden",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        token = resp.json()["access_token"]
        user_id = resp.json()["user"]["id"]

        # Token works
        self.assertEqual(self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code, 200)

        # 2. Login admin to revoke role
        admin_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        admin_token = admin_resp.json()["access_token"]

        # Revoke warden role
        revoke_resp = self.client.post(
            f"/api/v1/admin/users/{user_id}/roles/warden/revoke",
            json={"reason": "Security audit role revoke"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        self.assertEqual(revoke_resp.status_code, 200)

        # 3. Warden token must now be invalid
        warden_check = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(warden_check.status_code, 401)
        self.assertIn("revoked", warden_check.json()["detail"].lower())

        # Restore role
        self.client.post(
            f"/api/v1/admin/users/{user_id}/roles/warden/reactivate",
            json={"reason": "Restoring role for test suite"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

    def test_12_admin_password_reset_invalidates_session(self):
        """Admin password reset increments token_version and invalidates user tokens."""
        # 1. Login user
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "asstwarden",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        user_token = resp.json()["access_token"]
        user_id = resp.json()["user"]["id"]

        self.assertEqual(self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {user_token}"}).status_code, 200)

        # 2. Superadmin resets password
        admin_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        admin_token = admin_resp.json()["access_token"]

        reset_resp = self.client.post(
            f"/api/v1/admin/users/{user_id}/password-reset",
            json={"reason": "Emergency credential rotation", "temporary_password": "NewAdminPassword123!"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        self.assertEqual(reset_resp.status_code, 200)

        # 3. User token must be rejected
        check_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {user_token}"})
        self.assertEqual(check_resp.status_code, 401)

        # 4. Login with new temp password succeeds
        new_login = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "asstwarden",
            "password": "NewAdminPassword123!"
        })
        self.assertEqual(new_login.status_code, 200)

        # Restore password back
        temp_tok = new_login.json()["access_token"]
        self.client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "NewAdminPassword123!", "new_password": "Password123!"},
            headers={"Authorization": f"Bearer {temp_tok}"}
        )

    def test_13_token_rotation_preserves_token_version(self):
        """Refreshed tokens preserve authoritative token_version and pass authentication."""
        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "accountant",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        raw_refresh = resp.cookies.get("refresh_token")

        rot_resp = self.client.post("/api/v1/auth/refresh", json={"refresh_token": raw_refresh})
        self.assertEqual(rot_resp.status_code, 200)
        new_access = rot_resp.json()["access_token"]

        # Verify access token works with get_current_user
        me_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"})
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.json()["username"], "accountant")

    def test_14_role_switch_preserves_token_version(self):
        """Role switch issues access token with authoritative token_version that passes authentication."""
        # Assign secondary role to warden so they have 2 roles
        with get_db_connection() as conn:
            w_user = conn.execute("SELECT id FROM users WHERE username = 'warden'").fetchone()
            r_row = conn.execute("SELECT id FROM roles WHERE name = 'assistant_warden'").fetchone()
            conn.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id, status) VALUES (?, ?, 'Active');", (w_user["id"], r_row["id"]))
            conn.commit()

        login_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "warden",
            "password": "Password123!"
        })
        self.assertEqual(login_resp.status_code, 200)
        token = login_resp.json()["access_token"]

        # Switch role
        switch_resp = self.client.post(
            "/api/v1/auth/switch-role",
            json={"role": "assistant_warden"},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(switch_resp.status_code, 200)
        switched_token = switch_resp.json()["access_token"]

        # Verify switched token works
        me_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {switched_token}"})
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.json()["active_role"], "assistant_warden")

    def test_15_archived_account_rejected_at_login_and_token_eval(self):
        """Archived accounts are rejected at login and active tokens are immediately invalidated."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id FROM users WHERE username = 'security'").fetchone()
            user_id = user["id"]

        resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "security",
            "password": "Password123!"
        })
        self.assertEqual(resp.status_code, 200)
        tok = resp.json()["access_token"]

        # Archive account via admin status update
        admin_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        adm_tok = admin_resp.json()["access_token"]

        put_resp = self.client.put(
            f"/api/v1/admin/users/{user_id}/status",
            json={"account_status": "Archived", "reason": "Student graduated / archived record"},
            headers={"Authorization": f"Bearer {adm_tok}"}
        )
        self.assertEqual(put_resp.status_code, 200)

        # Token must now be rejected
        chk = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"})
        self.assertEqual(chk.status_code, 401)

        # Login must be rejected
        log_chk = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "security",
            "password": "Password123!"
        })
        self.assertEqual(log_chk.status_code, 401)

        # Restore
        self.client.put(
            f"/api/v1/admin/users/{user_id}/status",
            json={"account_status": "Active", "reason": "Restoring test user"},
            headers={"Authorization": f"Bearer {adm_tok}"}
        )

    def test_16_concurrent_requests_during_revocation(self):
        """Concurrent requests during token_version revocation fail deterministically."""
        import concurrent.futures

        login_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        token = login_resp.json()["access_token"]
        user_id = login_resp.json()["user"]["id"]

        def send_me():
            return self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code

        # Run 5 parallel requests before revocation
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            pre_results = list(executor.map(lambda _: send_me(), range(5)))
        self.assertEqual(pre_results, [200, 200, 200, 200, 200])

        # Revoke user sessions
        AuthService.revoke_user_sessions(user_id)

        # Run 5 parallel requests after revocation
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            post_results = list(executor.map(lambda _: send_me(), range(5)))
        self.assertEqual(post_results, [401, 401, 401, 401, 401])



    def test_17_malformed_token_version_rejected(self):
        """Malformed token_version (string, list, or empty) fails cleanly with 401 Unauthorized."""
        with get_db_connection() as conn:
            user = conn.execute("SELECT id, username, token_version FROM users WHERE username = 'superadmin'").fetchone()
            user_id = user["id"]

        for malformed in ["not-an-int", "", [], {"ver": 1}]:
            bad_token = create_access_token({
                "sub": "superadmin",
                "user_id": user_id,
                "roles": ["super_admin"],
                "active_role": "super_admin",
                "token_version": malformed
            })
            resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_token}"})
            self.assertEqual(resp.status_code, 401)
            self.assertIn("revoked", resp.json()["detail"].lower())

    def test_18_user_with_token_version_gt_1_uses_authoritative_version_and_never_defaults_to_1(self):
        """Users with token_version > 1 always receive authoritative token_version and never fallback to 1."""
        username = "messmanager"
        with get_db_connection() as conn:
            # Set user token_version to 7
            conn.execute("UPDATE users SET token_version = 7, account_status = 'Active' WHERE username = ?", (username,))
            conn.commit()

        # 1. Login must issue token with token_version == 7
        login_resp = self.client.post("/api/v1/auth/login", json={
            "username_or_email": username,
            "password": "Password123!"
        })
        self.assertEqual(login_resp.status_code, 200)
        login_data = login_resp.json()
        self.assertEqual(login_data["user"]["token_version"], 7)
        token = login_data["access_token"]
        raw_refresh = login_resp.cookies.get("refresh_token")

        # 2. Token with version 7 must succeed against DB
        me_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me_resp.status_code, 200)

        # 3. A fallback token with version 1 must be REJECTED with 401
        fallback_v1_token = create_access_token({
            "sub": username,
            "user_id": login_data["user"]["id"],
            "roles": login_data["user"]["roles"],
            "active_role": "mess_manager",
            "token_version": 1
        })
        fallback_resp = self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {fallback_v1_token}"})
        self.assertEqual(fallback_resp.status_code, 401)
        self.assertIn("revoked", fallback_resp.json()["detail"].lower())

        # 4. Token refresh must issue token with version 7 (not 1)
        rot_resp = self.client.post("/api/v1/auth/refresh", json={"refresh_token": raw_refresh})
        self.assertEqual(rot_resp.status_code, 200)
        new_token = rot_resp.json()["access_token"]
        self.assertEqual(rot_resp.json()["user"]["token_version"], 7)
        self.assertEqual(self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code, 200)

        # Cleanup
        with get_db_connection() as conn:
            conn.execute("UPDATE users SET token_version = 1 WHERE username = ?", (username,))
            conn.commit()


if __name__ == "__main__":
    unittest.main()
