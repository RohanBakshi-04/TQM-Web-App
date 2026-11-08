"""Automated Workflow & Maker-Checker Verification Test Suite for SA-04.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Poka-Yoke Maker-Checker Isolation, Zero-Defect Approval State Machine & Scope Guarding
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


class TestSA04WorkflowsAndApprovals(unittest.TestCase):
    """Rigorous verification of Maker-Checker separation of duties and approval workflows."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_sa04_wf_")
        cls.db_path = os.path.join(cls.temp_dir, "test_sa04_wf.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path
        initialize_database()
        cls.client = TestClient(app)

        # 1. Super Admin login (Independent Checker)
        res_sa = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        assert res_sa.status_code == 200, res_sa.text
        cls.checker_token = res_sa.json()["access_token"]
        cls.checker_headers = {"Authorization": f"Bearer {cls.checker_token}"}
        cls.checker_uid = res_sa.json()["user"]["id"]

        # 2. Hostel Admin login (Maker)
        res_ha = cls.client.post("/api/v1/auth/login", json={"username_or_email": "hosteladmin", "password": "Password123!"})
        assert res_ha.status_code == 200, res_ha.text
        cls.maker_token = res_ha.json()["access_token"]
        cls.maker_headers = {"Authorization": f"Bearer {cls.maker_token}"}
        cls.maker_uid = res_ha.json()["user"]["id"]

        # Resolve primary test departments
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE code = 'HOSTEL_ADMIN';")
        cls.hostel_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM departments WHERE code = 'FINANCE';")
        cls.fin_dept_id = cursor.fetchone()[0]

        # Ensure maker is assigned to HOSTEL_ADMIN department
        cursor.execute(
            """
            INSERT OR REPLACE INTO department_employee_assignments (
                user_id, department_id, designation, assignment_type, status
            ) VALUES (?, ?, 'Hostel Director', 'Primary', 'Active');
            """,
            (cls.maker_uid, cls.hostel_dept_id),
        )
        cursor.execute("INSERT OR REPLACE INTO user_departments (user_id, department_id, is_primary) VALUES (?, ?, 1);", (cls.maker_uid, cls.hostel_dept_id))
        conn.commit()
        conn.close()

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_approval_creation_and_numbering(self):
        payload = {
            "workflow_type": "Operational_Change",
            "entity_type": "Floor_Policy",
            "entity_id": "FP-2026-001",
            "step_number": 1,
            "title": "Extended Study Hall Hours Authorization",
            "description": "Request to operate common study halls 24x7 during end-of-semester exam period",
            "deadline": "2026-11-30"
        }
        res = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/approvals", json=payload, headers=self.maker_headers)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertTrue(data["approval_number"].startswith("APR-"))
        self.assertEqual(data["status"], "Pending")
        self.assertEqual(data["requested_by_user_id"], self.maker_uid)

    def test_02_poka_yoke_maker_checker_self_approval_blocked(self):
        # 1. Maker creates an approval request
        payload = {
            "workflow_type": "Operational_Change",
            "entity_type": "Policy",
            "entity_id": "POL-CURFEW-2026",
            "step_number": 1,
            "title": "Extended Weekend Curfew Authorization",
            "description": "Request to extend library curfew on exam weekends"
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/approvals", json=payload, headers=self.maker_headers)
        self.assertEqual(res_cr.status_code, 201)
        appr_id = res_cr.json()["id"]

        # 2. Maker attempts to APPROVE their own submission -> BLOCKED by Poka-Yoke!
        res_self_appr = self.client.post(
            f"/api/v1/departments/approvals/{appr_id}/action",
            json={"status": "Approved", "comments": "Self approving my own request"},
            headers=self.maker_headers
        )
        self.assertEqual(res_self_appr.status_code, 400)
        self.assertIn("maker-checker violation", res_self_appr.json()["detail"].lower())

    def test_03_independent_checker_approval_lifecycle(self):
        # 1. Maker creates an approval request
        payload = {
            "workflow_type": "Staff_Leave",
            "entity_type": "Leave_Application",
            "entity_id": "LV-2026-0042",
            "step_number": 1,
            "title": "Medical Leave Requisition - Senior Warden",
            "description": "5 days medical leave with medical practitioner certificate"
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/approvals", json=payload, headers=self.maker_headers)
        self.assertEqual(res_cr.status_code, 201)
        appr_id = res_cr.json()["id"]

        # 2. Independent Checker APPROVES the submission -> SUCCESS!
        res_action = self.client.post(
            f"/api/v1/departments/approvals/{appr_id}/action",
            json={"status": "Approved", "comments": "Approved following review of medical certificate."},
            headers=self.checker_headers
        )
        self.assertEqual(res_action.status_code, 200)
        decided = res_action.json()
        self.assertEqual(decided["status"], "Approved")
        self.assertEqual(decided["approver_user_id"], self.checker_uid)
        self.assertIsNotNone(decided["decision_at"])

        # 3. Poka-Yoke: Already decided request cannot be decided again
        res_re_action = self.client.post(
            f"/api/v1/departments/approvals/{appr_id}/action",
            json={"status": "Rejected", "comments": "Attempting to reverse decision"},
            headers=self.checker_headers
        )
        self.assertEqual(res_re_action.status_code, 400)
        self.assertIn("already been decided", res_re_action.json()["detail"].lower())

    def test_04_approval_rejection_and_return_workflow(self):
        # 1. Maker creates an approval request
        payload = {
            "workflow_type": "Resource_Requisition",
            "entity_type": "Equipment",
            "entity_id": "REQ-EQ-901",
            "step_number": 1,
            "title": "Additional High-End Server Rack",
            "description": "Requisition for additional blade server chassis"
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/approvals", json=payload, headers=self.maker_headers)
        self.assertEqual(res_cr.status_code, 201)
        appr_id = res_cr.json()["id"]

        # 2. Checker returns for additional info
        res_ret = self.client.post(
            f"/api/v1/departments/approvals/{appr_id}/action",
            json={"status": "Returned", "comments": "Provide detailed vendor quotation before budget sign-off."},
            headers=self.checker_headers
        )
        self.assertEqual(res_ret.status_code, 200)
        self.assertEqual(res_ret.json()["status"], "Returned")


if __name__ == "__main__":
    unittest.main()
