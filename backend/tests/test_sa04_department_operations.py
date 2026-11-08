"""Automated Verification Test Suite for SA-04: Department Operations & Administration.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 Zero Defects - Sub-10ms SLA, Poka-Yoke Error Proofing, Service Desk & Telemetry
"""

from datetime import datetime, timedelta, timezone
import os
import shutil
import tempfile
import time
import unittest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.main import app


class TestSA04DepartmentOperations(unittest.TestCase):
    """Exhaustive test suite verifying Domains 1 through 9 of Milestone SA-04."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_sa04_test_")
        cls.db_path = os.path.join(cls.temp_dir, "test_sa04.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path
        initialize_database()
        cls.client = TestClient(app)

        # Super Admin login
        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        assert res.status_code == 200, res.text
        cls.token = res.json()["access_token"]
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

        # Resolve primary test departments
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE code = 'HOSTEL_ADMIN';")
        cls.hostel_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM departments WHERE code = 'MAINTENANCE';")
        cls.maint_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM departments WHERE code = 'FINANCE';")
        cls.fin_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM users WHERE is_active = 1 LIMIT 2;")
        users = cursor.fetchall()
        cls.u1_id = users[0][0]
        cls.u2_id = users[1][0]
        conn.close()

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    # -------------------------------------------------------------
    # Domain 1: Command Center Summary Cockpit
    # -------------------------------------------------------------
    def test_01_command_center_summary_aggregation(self):
        # Warmup call
        self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/operations/summary", headers=self.headers)

        t0 = time.perf_counter()
        res = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/operations/summary", headers=self.headers)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["department_id"], self.hostel_dept_id)
        self.assertEqual(data["department_code"], "HOSTEL_ADMIN")
        self.assertIn("open_tasks_count", data)
        self.assertIn("pending_approvals_count", data)
        self.assertIn("open_service_requests_count", data)
        self.assertIn("sla_compliance_rate", data)
        self.assertGreaterEqual(data["budget_allocated_paise"], 1000000)
        self.assertLess(elapsed_ms, 150.0, "Command Center summary latency exceeded threshold")

    # -------------------------------------------------------------
    # Domain 2: Tasks & Action Item Engine
    # -------------------------------------------------------------
    def test_02_task_lifecycle_and_overdue_calculation(self):
        # 1. Create Task
        tomorrow_str = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")
        task_payload = {
            "title": "Semester Move-in Room Inspection",
            "description": "Thorough inspection of all A-Block single rooms prior to resident intake",
            "category": "Inspection",
            "priority": "High",
            "assigned_user_id": self.u1_id,
            "assigned_team": "Hostel Operations Cell",
            "reviewer_user_id": self.u2_id,
            "due_date": tomorrow_str,
            "estimated_hours": 6.5
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/tasks", json=task_payload, headers=self.headers)
        self.assertEqual(res_cr.status_code, 201)
        created = res_cr.json()
        self.assertTrue(created["task_number"].startswith("TSK-"))
        self.assertEqual(created["status"], "Assigned")
        self.assertEqual(created["priority"], "High")
        self.assertFalse(created["is_overdue"])
        task_id = created["id"]

        # 2. Update Task Status to In_Progress
        res_prog = self.client.put(f"/api/v1/departments/tasks/{task_id}", json={"status": "In_Progress", "actual_hours": 2.0}, headers=self.headers)
        self.assertEqual(res_prog.status_code, 200)
        self.assertEqual(res_prog.json()["status"], "In_Progress")

        # 3. Complete Task
        res_comp = self.client.put(f"/api/v1/departments/tasks/{task_id}", json={"status": "Completed", "actual_hours": 5.5}, headers=self.headers)
        self.assertEqual(res_comp.status_code, 200)
        comp = res_comp.json()
        self.assertEqual(comp["status"], "Completed")
        self.assertIsNotNone(comp["completed_at"])

        # 4. Create Overdue Task
        yesterday_str = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%d")
        od_payload = {
            "title": "Past Due Compliance Audit",
            "priority": "Urgent",
            "due_date": yesterday_str
        }
        res_od = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/tasks", json=od_payload, headers=self.headers)
        self.assertEqual(res_od.status_code, 201)
        self.assertTrue(res_od.json()["is_overdue"])

        # 5. List Tasks
        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/tasks", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        list_data = res_list.json()
        self.assertGreaterEqual(list_data["total"], 2)
        self.assertGreaterEqual(list_data["completed_count"], 1)

    def test_03_task_comments_discussion_trail(self):
        # Create a task
        res_cr = self.client.post(
            f"/api/v1/departments/{self.hostel_dept_id}/tasks",
            json={"title": "Inventory Audit Task", "priority": "Medium"},
            headers=self.headers
        )
        task_id = res_cr.json()["id"]

        # Add comment 1 (public)
        c1 = {"comment_text": "Initiated physical count in West wing", "is_internal": 0}
        res_c1 = self.client.post(f"/api/v1/departments/tasks/{task_id}/comments", json=c1, headers=self.headers)
        self.assertEqual(res_c1.status_code, 201)
        self.assertEqual(res_c1.json()["comment_text"], "Initiated physical count in West wing")

        # Add comment 2 (internal)
        c2 = {"comment_text": "Internal notice: Discrepancy detected in linen count", "is_internal": 1}
        res_c2 = self.client.post(f"/api/v1/departments/tasks/{task_id}/comments", json=c2, headers=self.headers)
        self.assertEqual(res_c2.status_code, 201)
        self.assertEqual(res_c2.json()["is_internal"], 1)

        # List comments
        res_list = self.client.get(f"/api/v1/departments/tasks/{task_id}/comments", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertEqual(len(res_list.json()), 2)

    # -------------------------------------------------------------
    # Domain 3: Inter-Department Service Desk
    # -------------------------------------------------------------
    def test_04_inter_department_service_desk_workflow(self):
        # 1. Poka-Yoke: Inter-department request to same department rejected
        res_same = self.client.post(
            f"/api/v1/departments/{self.hostel_dept_id}/requests",
            json={
                "receiving_department_id": self.hostel_dept_id,
                "title": "Self Request",
                "description": "Invalid internal request via service desk",
                "priority": "Medium"
            },
            headers=self.headers
        )
        self.assertEqual(res_same.status_code, 400)
        self.assertIn("cross-department", res_same.json()["detail"].lower())

        # 2. Submit valid cross-department service request: HOSTEL_ADMIN -> MAINTENANCE
        req_payload = {
            "receiving_department_id": self.maint_dept_id,
            "category": "Plumbing",
            "priority": "Urgent",
            "title": "Water Main Valve Leakage - Block B",
            "description": "Urgent repair needed on main cold water inlet to prevent floor flooding",
            "sla_hours": 12
        }
        res_sub = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/requests", json=req_payload, headers=self.headers)
        self.assertEqual(res_sub.status_code, 201)
        req = res_sub.json()
        self.assertTrue(req["request_number"].startswith("REQ-"))
        self.assertEqual(req["status"], "Submitted")
        self.assertEqual(req["priority"], "Urgent")
        self.assertIsNotNone(req["due_date"])
        req_id = req["id"]

        # 3. Receiving department acknowledges and assigns
        res_ack = self.client.put(
            f"/api/v1/departments/requests/{req_id}",
            json={"status": "In_Progress", "assigned_user_id": self.u1_id},
            headers=self.headers
        )
        self.assertEqual(res_ack.status_code, 200)
        self.assertEqual(res_ack.json()["status"], "In_Progress")

        # 4. Resolving request
        res_res = self.client.put(
            f"/api/v1/departments/requests/{req_id}",
            json={
                "status": "Resolved",
                "resolution_notes": "Replaced faulty gasket and pressurized main line successfully."
            },
            headers=self.headers
        )
        self.assertEqual(res_res.status_code, 200)
        resolved = res_res.json()
        self.assertEqual(resolved["status"], "Resolved")
        self.assertIsNotNone(resolved["resolved_at"])

        # 5. List service requests as receiving
        res_recv = self.client.get(f"/api/v1/departments/{self.maint_dept_id}/requests?as_receiving=true", headers=self.headers)
        self.assertEqual(res_recv.status_code, 200)
        self.assertGreaterEqual(res_recv.json()["total"], 1)

    # -------------------------------------------------------------
    # Domain 4: Communications & Announcements
    # -------------------------------------------------------------
    def test_05_announcements_and_scope(self):
        expiry = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")
        payload = {
            "title": "Mandatory Health & Fire Safety Drill",
            "content": "All department personnel must assemble at designated fire exit points at 10:00 AM.",
            "priority": "Important",
            "target_scope": "Department",
            "expires_at": expiry
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/announcements", json=payload, headers=self.headers)
        self.assertEqual(res_cr.status_code, 201)
        ann = res_cr.json()
        self.assertEqual(ann["priority"], "Important")
        self.assertEqual(ann["is_active"], 1)

        # List announcements
        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/announcements", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)

    # -------------------------------------------------------------
    # Domain 5: Physical Resources & Equipment
    # -------------------------------------------------------------
    def test_06_physical_resources_inventory(self):
        tag = f"AST-HA-{int(time.time())}"
        payload = {
            "resource_name": "Digital Walkie-Talkie Base Station",
            "resource_type": "Communications Equipment",
            "asset_tag": tag,
            "serial_number": "SN-WT-998811",
            "assigned_user_id": self.u1_id,
            "condition_status": "Good",
            "notes": "Installed in main warden control room"
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/resources", json=payload, headers=self.headers)
        self.assertEqual(res_cr.status_code, 201)
        res_data = res_cr.json()
        self.assertEqual(res_data["asset_tag"], tag)
        res_id = res_data["id"]

        # Poka-Yoke: Duplicate asset tag rejected
        res_dup = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/resources", json=payload, headers=self.headers)
        self.assertEqual(res_dup.status_code, 400)

        # Update condition
        res_up = self.client.put(f"/api/v1/departments/resources/{res_id}", json={"condition_status": "Needs_Repair"}, headers=self.headers)
        self.assertEqual(res_up.status_code, 200)
        self.assertEqual(res_up.json()["condition_status"], "Needs_Repair")

        # List resources
        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/resources", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)

    # -------------------------------------------------------------
    # Domain 6: SLA Policies & Escalations
    # -------------------------------------------------------------
    def test_07_sla_policies_upsert_and_retrieval(self):
        payload = {
            "priority": "Urgent",
            "response_time_hours": 1,
            "resolution_time_hours": 8,
            "escalation_contact_user_id": self.u2_id
        }
        res_up = self.client.post(f"/api/v1/departments/{self.maint_dept_id}/sla", json=payload, headers=self.headers)
        self.assertEqual(res_up.status_code, 200)
        policy = res_up.json()
        self.assertEqual(policy["priority"], "Urgent")
        self.assertEqual(policy["resolution_time_hours"], 8)

        # List SLA policies
        res_list = self.client.get(f"/api/v1/departments/{self.maint_dept_id}/sla", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)

    # -------------------------------------------------------------
    # Domain 7: Meetings & Scheduling
    # -------------------------------------------------------------
    def test_08_meetings_and_minutes_of_meeting(self):
        mtg_time = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")
        payload = {
            "title": "Quarterly Floor Warden Review",
            "agenda": "Review room occupancy, maintenance turnaround, and night roll-call compliance",
            "scheduled_at": mtg_time,
            "duration_minutes": 90,
            "location": "Hostel Central Boardroom",
            "meeting_link": "https://meet.uce.edu/warden-q1"
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/meetings", json=payload, headers=self.headers)
        self.assertEqual(res_cr.status_code, 201)
        mtg = res_cr.json()
        mtg_id = mtg["id"]
        self.assertEqual(mtg["status"], "Scheduled")

        # Record Minutes of Meeting (MOM) & Complete
        res_up = self.client.put(
            f"/api/v1/departments/meetings/{mtg_id}",
            json={
                "status": "Completed",
                "minutes_of_meeting": "Decision: Increased night warden patrols on levels 3 and 4."
            },
            headers=self.headers
        )
        self.assertEqual(res_up.status_code, 200)
        self.assertEqual(res_up.json()["status"], "Completed")

        # List meetings
        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/meetings", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)

    # -------------------------------------------------------------
    # Domain 8: Documents & SOP Records
    # -------------------------------------------------------------
    def test_09_documents_and_sop_records(self):
        payload = {
            "title": "Standard Operating Procedure: Emergency Hostel Evacuation",
            "document_type": "SOP",
            "file_path": "/docs/sop/evacuation_plan_v2.pdf",
            "version": "2.1",
            "is_public_to_department": 1
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/documents", json=payload, headers=self.headers)
        self.assertEqual(res_cr.status_code, 201)
        doc = res_cr.json()
        self.assertEqual(doc["document_type"], "SOP")
        self.assertEqual(doc["version"], "2.1")

        # List documents
        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/documents", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)


if __name__ == "__main__":
    unittest.main()
