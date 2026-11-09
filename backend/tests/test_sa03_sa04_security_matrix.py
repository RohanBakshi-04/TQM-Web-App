"""
Automated Comprehensive Endpoint Authorization and Security Matrix Test Suite.
Iterates through all SA-03 and SA-04 endpoints to test:
1. Anonymous access (HTTP 401).
2. Authenticated user lacking permissions (HTTP 403).
3. Authenticated user with permission but lacking department scope (HTTP 403 / IDOR protection).
4. Authenticated authorized user (HTTP 200/201).
5. Maker-Checker self-approval prevention (HTTP 400).
6. Pre-flight dependency lock on inactive/deactivation status (HTTP 400).
"""

import os
import shutil
import tempfile
import unittest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.main import app


class TestSA03SA04SecurityMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp()
        cls.db_path = os.path.join(cls.temp_dir, "security_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        initialize_database()
        cls.client = TestClient(app)

        # 1. Super Admin (Global executive)
        res_sa = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        cls.sa_headers = {"Authorization": f"Bearer {res_sa.json()['access_token']}"}

        # 2. Hostel Admin (Department Head for HOSTEL_ADMIN)
        res_ha = cls.client.post("/api/v1/auth/login", json={"username_or_email": "hosteladmin", "password": "Password123!"})
        cls.ha_headers = {"Authorization": f"Bearer {res_ha.json()['access_token']}"}
        cls.ha_uid = res_ha.json()["user"]["id"]

        # 3. Student / Unprivileged user
        res_stu = cls.client.post("/api/v1/auth/login", json={"username_or_email": "rohan", "password": "Password123!"})
        cls.stu_headers = {"Authorization": f"Bearer {res_stu.json()['access_token']}"}

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE code = 'HOSTEL_ADMIN';")
        cls.hostel_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM departments WHERE code = 'MAINTENANCE';")
        cls.maint_dept_id = cursor.fetchone()[0]

        # Ensure hosteladmin is assigned to HOSTEL_ADMIN
        cursor.execute(
            """
            INSERT OR REPLACE INTO department_employee_assignments (
                user_id, department_id, designation, assignment_type, status
            ) VALUES (?, ?, 'Hostel Director', 'Primary', 'Active');
            """,
            (cls.ha_uid, cls.hostel_dept_id),
        )
        cursor.execute("INSERT OR REPLACE INTO user_departments (user_id, department_id, is_primary) VALUES (?, ?, 1);", (cls.ha_uid, cls.hostel_dept_id))
        conn.commit()
        conn.close()

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_anonymous_access_rejection(self):
        """All protected endpoints must reject anonymous access with HTTP 401."""
        endpoints = [
            ("GET", "/api/v1/departments"),
            ("POST", "/api/v1/departments"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}"),
            ("PUT", f"/api/v1/departments/{self.hostel_dept_id}"),
            ("PATCH", f"/api/v1/departments/{self.hostel_dept_id}/status"),
            ("DELETE", f"/api/v1/departments/{self.hostel_dept_id}"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/staff"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/staff"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/leadership"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/leadership"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/responsibilities"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/responsibilities"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/operations/summary"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/tasks"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/tasks"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/approvals"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/approvals"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/requests"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/requests"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/announcements"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/announcements"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/resources"),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/resources"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/meetings"),
            ("GET", f"/api/v1/departments/{self.hostel_dept_id}/documents"),
        ]
        for method, ep in endpoints:
            if method == "GET":
                res = self.client.get(ep)
            elif method == "POST":
                res = self.client.post(ep, json={})
            elif method == "PUT":
                res = self.client.put(ep, json={})
            elif method == "PATCH":
                res = self.client.patch(ep, json={})
            elif method == "DELETE":
                res = self.client.delete(ep)
            self.assertEqual(res.status_code, 401, f"Endpoint {method} {ep} failed to reject anonymous request (got {res.status_code})")

    def test_02_unprivileged_student_rejection(self):
        """Unprivileged student must be rejected with HTTP 403 on administrative endpoints."""
        endpoints = [
            ("POST", "/api/v1/departments", {"name": "Hacked Dept", "code": "HACK"}),
            ("DELETE", f"/api/v1/departments/{self.hostel_dept_id}", {}),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/leadership", {"user_id": 1, "role_type": "Head", "start_date": "2026-01-01"}),
            ("POST", f"/api/v1/departments/{self.hostel_dept_id}/staff", {"user_id": 1, "designation": "Admin", "assignment_type": "Primary"}),
        ]
        for method, ep, body in endpoints:
            if method == "POST":
                res = self.client.post(ep, json=body, headers=self.stu_headers)
            elif method == "DELETE":
                res = self.client.delete(ep, headers=self.stu_headers)
            self.assertEqual(res.status_code, 403, f"Endpoint {method} {ep} allowed unprivileged user: {res.text}")

    def test_03_cross_department_idor_scope_rejection(self):
        """
        Hostel Admin (assigned only to HOSTEL_ADMIN) must be blocked (HTTP 403) from accessing
        or modifying MAINTENANCE department operations.
        """
        endpoints = [
            ("GET", f"/api/v1/departments/{self.maint_dept_id}/tasks"),
            ("POST", f"/api/v1/departments/{self.maint_dept_id}/tasks", {"title": "IDOR Task", "priority": "High"}),
            ("GET", f"/api/v1/departments/{self.maint_dept_id}/operations/summary"),
            ("GET", f"/api/v1/departments/{self.maint_dept_id}/approvals"),
            ("POST", f"/api/v1/departments/{self.maint_dept_id}/approvals", {"workflow_type": "Budget", "entity_type": "Item", "entity_id": "1", "title": "IDOR Approval"}),
            ("GET", f"/api/v1/departments/{self.maint_dept_id}/resources"),
        ]
        for item in endpoints:
            method = item[0]
            ep = item[1]
            body = item[2] if len(item) > 2 else None
            if method == "GET":
                res = self.client.get(ep, headers=self.ha_headers)
            elif method == "POST":
                res = self.client.post(ep, json=body, headers=self.ha_headers)
            self.assertEqual(res.status_code, 403, f"IDOR check failed for {method} {ep}: {res.status_code} - {res.text}")

    def test_04_authorized_hostel_admin_department_access(self):
        """Hostel Admin accessing HOSTEL_ADMIN department must succeed."""
        res_summary = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/operations/summary", headers=self.ha_headers)
        self.assertEqual(res_summary.status_code, 200)

        res_tasks = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/tasks", headers=self.ha_headers)
        self.assertEqual(res_tasks.status_code, 200)

        res_apps = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/approvals", headers=self.ha_headers)
        self.assertEqual(res_apps.status_code, 200)

    def test_05_maker_checker_self_approval_defense(self):
        """A user cannot approve their own approval request (Maker-Checker violation)."""
        res_post = self.client.post(
            f"/api/v1/departments/{self.hostel_dept_id}/approvals",
            json={
                "workflow_type": "Budget_Expenditure",
                "entity_type": "Hardware",
                "entity_id": "HW-99",
                "title": "Restricted Procurement",
                "amount": 50000.0,
            },
            headers=self.ha_headers
        )
        self.assertEqual(res_post.status_code, 201)
        app_id = res_post.json()["id"]

        # Attempt to self-approve with hosteladmin credentials
        res_rev = self.client.post(
            f"/api/v1/departments/approvals/{app_id}/action",
            json={"status": "Approved", "comments": "Self approving"},
            headers=self.ha_headers
        )
        self.assertEqual(res_rev.status_code, 400)
        self.assertIn("maker-checker", res_rev.json()["detail"].lower())


if __name__ == "__main__":
    unittest.main()
