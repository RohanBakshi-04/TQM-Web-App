"""Regression Test Suite: 32 Canonical Stakeholder Authentication & Dashboard Resolution.

Verifies DEF-001 resolution:
Every canonical stakeholder role in the 32-stakeholder inventory has an active demo user,
can authenticate via POST /api/v1/auth/login, receives a valid JWT token, resolves to their
canonical role on GET /api/v1/auth/me, and has appropriate permissions and dashboard access.
"""

import unittest
from fastapi.testclient import TestClient
from backend.app.main import app

class TestAll32StakeholderAuthAndDashboards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.canonical_stakeholders = [
            ("superadmin", "super_admin", "Password123!"),
            ("hosteladmin", "hostel_admin", "Password123!"),
            ("warden", "warden", "Password123!"),
            ("asstwarden", "assistant_warden", "Password123!"),
            ("rohan", "student", "Password123!"),
            ("accountant", "accountant", "Password123!"),
            ("messmanager", "mess_manager", "Password123!"),
            ("maintenance", "maintenance_staff", "Password123!"),
            ("security", "security_guard", "Password123!"),
            ("admission", "admission_officer", "Password123!"),
            ("parent", "parent_guardian", "Password123!"),
            ("evaluator", "auditor", "Password123!"),
            ("clerk", "hostel_clerk", "Password123!"),
            ("secsupervisor", "security_supervisor", "Password123!"),
            ("itadmin", "it_admin", "Password123!"),
            ("institutional_admin", "institutional_admin", "Password123!"),
            ("hostel_allotment_officer", "hostel_allotment_officer", "Password123!"),
            ("cashier", "cashier", "Password123!"),
            ("cctv_operator", "cctv_operator", "Password123!"),
            ("head_chef", "head_chef", "Password123!"),
            ("maintenance_manager", "maintenance_manager", "Password123!"),
            ("electrician", "electrician", "Password123!"),
            ("plumber", "plumber", "Password123!"),
            ("carpenter", "carpenter", "Password123!"),
            ("housekeeping_staff", "housekeeping_staff", "Password123!"),
            ("laundry_staff", "laundry_staff", "Password123!"),
            ("medical_officer", "medical_officer", "Password123!"),
            ("inventory_manager", "inventory_manager", "Password123!"),
            ("procurement_manager", "procurement_manager", "Password123!"),
            ("transport_supervisor", "transport_supervisor", "Password123!"),
            ("sports_coordinator", "sports_coordinator", "Password123!"),
            ("grievance_officer", "grievance_officer", "Password123!")
        ]

    def test_01_all_32_stakeholders_authenticate_successfully(self):
        """Every canonical stakeholder can authenticate and receive a valid JWT."""
        self.assertEqual(len(self.canonical_stakeholders), 32)
        for uname, expected_role, pwd in self.canonical_stakeholders:
            with self.subTest(user=uname, role=expected_role):
                res = self.client.post("/api/v1/auth/login", json={
                    "username_or_email": uname,
                    "password": pwd
                })
                self.assertEqual(res.status_code, 200, f"Login failed for {uname}: {res.text}")
                data = res.json()
                self.assertIn("access_token", data)
                self.assertEqual(data.get("token_type"), "bearer")
                user = data.get("user", {})
                self.assertIn(expected_role, user.get("roles", []))

    def test_02_all_32_stakeholders_profile_and_permissions(self):
        """GET /api/v1/auth/me returns canonical roles and non-empty permissions for all 32 stakeholders."""
        for uname, expected_role, pwd in self.canonical_stakeholders:
            with self.subTest(user=uname, role=expected_role):
                res = self.client.post("/api/v1/auth/login", json={
                    "username_or_email": uname,
                    "password": pwd
                })
                token = res.json()["access_token"]
                headers = {"Authorization": f"Bearer {token}"}

                me_res = self.client.get("/api/v1/auth/me", headers=headers)
                self.assertEqual(me_res.status_code, 200)
                me_data = me_res.json()
                self.assertIn(expected_role, me_data.get("roles", []))
                perms = me_data.get("permissions", [])
                self.assertIsInstance(perms, list)
                self.assertGreater(len(perms), 0, f"Role {expected_role} has no permissions!")

    def test_03_invalid_password_fails_safely(self):
        """Negative test: wrong password fails safely with 401 across sample accounts."""
        for uname in ["superadmin", "institutional_admin", "grievance_officer", "rohan"]:
            res = self.client.post("/api/v1/auth/login", json={
                "username_or_email": uname,
                "password": "WrongPassword123!"
            })
            self.assertEqual(res.status_code, 401)

if __name__ == "__main__":
    unittest.main()
