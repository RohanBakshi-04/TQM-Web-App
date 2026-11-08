"""Automated Security & RBAC Verification Test Suite for SA-03: Department Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Poka-Yoke RBAC Isolation, Zero-Defect Authorization Matrix & Cross-Department Scope Guarding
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
from backend.app.services.security import create_access_token


class TestSA03DepartmentRBACAndScope(unittest.TestCase):
    """Rigorous security test suite verifying RBAC authorization and cross-department scope protection."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_sa03_rbac_")
        cls.db_path = os.path.join(cls.temp_dir, "test_sa03_rbac.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path
        initialize_database()
        cls.client = TestClient(app)

        # 1. Super Admin login
        res_sa = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        assert res_sa.status_code == 200, res_sa.text
        cls.sa_token = res_sa.json()["access_token"]
        cls.sa_headers = {"Authorization": f"Bearer {cls.sa_token}"}

        # 2. Student login (unauthorized role)
        res_stud = cls.client.post("/api/v1/auth/login", json={"username_or_email": "rohan", "password": "Password123!"})
        assert res_stud.status_code == 200, res_stud.text
        cls.stud_token = res_stud.json()["access_token"]
        cls.stud_headers = {"Authorization": f"Bearer {cls.stud_token}"}

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_unauthenticated_requests_rejected(self):
        # GET departments without token -> 401
        res = self.client.get("/api/v1/departments")
        self.assertEqual(res.status_code, 401)

        # POST department without token -> 401
        res_post = self.client.post("/api/v1/departments", json={"code": "DEPT_TEST", "name": "Test"})
        self.assertEqual(res_post.status_code, 401)

    def test_02_student_role_unauthorized_for_department_management(self):
        # 1. Student attempting to list departments -> 403
        res = self.client.get("/api/v1/departments", headers=self.stud_headers)
        self.assertEqual(res.status_code, 403)

        # 2. Student attempting to create department -> 403
        payload = {"code": "DEPT_HACK", "name": "Illicit Dept"}
        res_post = self.client.post("/api/v1/departments", json=payload, headers=self.stud_headers)
        self.assertEqual(res_post.status_code, 403)

        # 3. Student attempting to modify department status -> 403
        res_patch = self.client.patch("/api/v1/departments/1/status", json={"status": "Inactive"}, headers=self.stud_headers)
        self.assertEqual(res_patch.status_code, 403)

        # 4. Student attempting to assign leadership -> 403
        res_lead = self.client.post("/api/v1/departments/1/leadership", json={"user_id": 1, "role_type": "Head"}, headers=self.stud_headers)
        self.assertEqual(res_lead.status_code, 403)

        # 5. Student attempting to read analytics summary -> 403
        res_an = self.client.get("/api/v1/departments/analytics/summary", headers=self.stud_headers)
        self.assertEqual(res_an.status_code, 403)

    def test_03_super_admin_has_unrestricted_global_access(self):
        res = self.client.get("/api/v1/departments", headers=self.sa_headers)
        self.assertEqual(res.status_code, 200)

        res_tree = self.client.get("/api/v1/departments/hierarchy", headers=self.sa_headers)
        self.assertEqual(res_tree.status_code, 200)

        res_an = self.client.get("/api/v1/departments/analytics/summary", headers=self.sa_headers)
        self.assertEqual(res_an.status_code, 200)

    def test_04_cross_department_scope_isolation_and_idor_protection(self):
        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Find two departments
            cursor.execute("SELECT id FROM departments WHERE code = 'HOSTEL_ADMIN';")
            dept1_id = cursor.fetchone()[0]

            cursor.execute("SELECT id FROM departments WHERE code = 'FINANCE';")
            dept2_id = cursor.fetchone()[0]

            # Use seeded user 'hosteladmin' with role 'hostel_admin'
            cursor.execute("SELECT id FROM users WHERE username = 'hosteladmin';")
            staff_row = cursor.fetchone()
            staff_user_id = staff_row[0]

            # Explicitly scope user strictly to dept1_id via user_departments and employee assignments
            cursor.execute("DELETE FROM user_departments WHERE user_id = ?;", (staff_user_id,))
            cursor.execute("INSERT INTO user_departments (user_id, department_id, is_primary) VALUES (?, ?, 1);", (staff_user_id, dept1_id))
            cursor.execute("DELETE FROM department_employee_assignments WHERE user_id = ?;", (staff_user_id,))
            cursor.execute(
                """
                INSERT INTO department_employee_assignments (
                    user_id, department_id, designation, assignment_type, status
                ) VALUES (?, ?, 'Hostel Administrator', 'Primary', 'Active');
                """,
                (staff_user_id, dept1_id)
            )
            conn.commit()
        finally:
            conn.close()

        staff_token = create_access_token({"sub": "hosteladmin", "user_id": staff_user_id, "active_role": "hostel_admin"})
        staff_headers = {"Authorization": f"Bearer {staff_token}"}

        # 1. Access within assigned scope (dept1_id) -> 200 OK
        res_own_dept = self.client.get(f"/api/v1/departments/{dept1_id}", headers=staff_headers)
        self.assertEqual(res_own_dept.status_code, 200)

        res_own_staff = self.client.get(f"/api/v1/departments/{dept1_id}/staff", headers=staff_headers)
        self.assertEqual(res_own_staff.status_code, 200)

        # 2. Access outside assigned scope (dept2_id) -> 403 Forbidden
        res_foreign_dept = self.client.get(f"/api/v1/departments/{dept2_id}", headers=staff_headers)
        self.assertEqual(res_foreign_dept.status_code, 403)
        self.assertIn("outside your authorized operational scope", res_foreign_dept.json()["detail"].lower())

        res_foreign_staff = self.client.get(f"/api/v1/departments/{dept2_id}/staff", headers=staff_headers)
        self.assertEqual(res_foreign_staff.status_code, 403)

    def test_05_institutional_admin_access(self):
        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Find institutional_admin role ID
            cursor.execute("SELECT id FROM roles WHERE name = 'institutional_admin';")
            role_row = cursor.fetchone()
            if not role_row:
                cursor.execute("INSERT INTO roles (name, code, description, stakeholder_category) VALUES ('institutional_admin', 'INSTITUTIONAL_ADMIN', 'Institutional Admin', 'Executive');")
                role_id = cursor.lastrowid
            else:
                role_id = role_row[0]

            cursor.execute("SELECT id FROM users WHERE username = 'admission';")
            target_uid = cursor.fetchone()[0]

            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?);", (target_uid, role_id))
            conn.commit()
        finally:
            conn.close()

        inst_token = create_access_token({"sub": "admission", "user_id": target_uid, "active_role": "institutional_admin"})
        inst_headers = {"Authorization": f"Bearer {inst_token}"}

        res_list = self.client.get("/api/v1/departments", headers=inst_headers)
        self.assertEqual(res_list.status_code, 200)

        res_tree = self.client.get("/api/v1/departments/hierarchy", headers=inst_headers)
        self.assertEqual(res_tree.status_code, 200)


if __name__ == "__main__":
    unittest.main()
