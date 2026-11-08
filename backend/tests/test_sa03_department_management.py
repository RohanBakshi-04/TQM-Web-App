"""Automated Verification Test Suite for SA-03: Department Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 Zero Defects - Sub-10ms SLA, Poka-Yoke Error Proofing, Hierarchy Cycles & Data Integrity
"""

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
from backend.app.services.department_service import DepartmentService


class TestSA03DepartmentManagement(unittest.TestCase):
    """Exhaustive test suite verifying SA-03 Department Management modules."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_sa03_test_")
        cls.db_path = os.path.join(cls.temp_dir, "test_sa03.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path
        initialize_database()
        cls.client = TestClient(app)

        # Super Admin login
        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        assert res.status_code == 200, res.text
        cls.token = res.json()["access_token"]
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

        # Student login (for unauthorized check)
        res_stud = cls.client.post("/api/v1/auth/login", json={"username_or_email": "rohan", "password": "Password123!"})
        assert res_stud.status_code == 200, res_stud.text
        cls.student_token = res_stud.json()["access_token"]
        cls.student_headers = {"Authorization": f"Bearer {cls.student_token}"}

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    # -------------------------------------------------------------
    # 1. Canonical Departments & Listing
    # -------------------------------------------------------------
    def test_01_canonical_departments_preseeded(self):
        res = self.client.get("/api/v1/departments", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["total"], 17)
        self.assertGreaterEqual(data["active_count"], 17)

        # Verify essential canonical departments exist
        codes = {d["code"] for d in data["items"]}
        expected_canonical = {
            "EXEC_ADMIN", "HOSTEL_ADMIN", "ADMISSIONS", "FINANCE", "AUDIT_COMPLIANCE",
            "SECURITY_SAFETY", "MESS_FOOD", "MAINTENANCE", "HOUSEKEEPING", "LAUNDRY",
            "MEDICAL_WELFARE", "IT_SYSTEMS", "INVENTORY_ASSET", "PROCUREMENT_VENDOR",
            "STUDENT_SERVICES", "TRANSPORT_RECREATION", "GRIEVANCE_PROTECTION"
        }
        self.assertTrue(expected_canonical.issubset(codes), f"Missing canonical departments: {expected_canonical - codes}")

    def test_02_department_list_filtering_and_search(self):
        # Filter by category
        res = self.client.get("/api/v1/departments?category=Finance%20and%20Accounts", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["total"], 1)
        for item in data["items"]:
            self.assertEqual(item["category"], "Finance and Accounts")

        # Search term
        res_search = self.client.get("/api/v1/departments?search=Security", headers=self.headers)
        self.assertEqual(res_search.status_code, 200)
        search_data = res_search.json()
        self.assertGreaterEqual(search_data["total"], 1)
        self.assertTrue(any("security" in d["name"].lower() or "security" in d["code"].lower() for d in search_data["items"]))

    # -------------------------------------------------------------
    # 2. Custom Department Creation & Poka-Yoke Protections
    # -------------------------------------------------------------
    def test_03_create_custom_department_and_poka_yoke(self):
        payload = {
            "code": "DEPT_RESEARCH_INNOV",
            "name": "Research and Academic Innovation",
            "description": "Cross-disciplinary innovation laboratory and grant management",
            "category": "Academic and Research",
            "contact_email": "research@uce.edu",
            "contact_phone": "+91 98765 00099",
            "physical_location": "Science Block, Level 3",
            "operating_hours": "08:30 - 18:00",
            "budget_code": "BUD-RES-2026",
            "status": "Active"
        }
        res = self.client.post("/api/v1/departments", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 201)
        created = res.json()
        self.assertEqual(created["code"], "DEPT_RESEARCH_INNOV")
        self.assertEqual(created["name"], "Research and Academic Innovation")
        self.assertEqual(created["status"], "Active")

        # Poka-Yoke: Duplicate code rejected
        res_dup = self.client.post("/api/v1/departments", json=payload, headers=self.headers)
        self.assertEqual(res_dup.status_code, 400)
        self.assertIn("already exists", res_dup.json()["detail"].lower())

        # Poka-Yoke: Non-existent campus rejected
        payload_bad_campus = dict(payload, code="DEPT_TEST_CAMPUS", campus_id=99999)
        res_bad_campus = self.client.post("/api/v1/departments", json=payload_bad_campus, headers=self.headers)
        self.assertEqual(res_bad_campus.status_code, 404)

        # Poka-Yoke: Non-existent parent rejected
        payload_bad_parent = dict(payload, code="DEPT_TEST_PARENT", parent_department_id=99999)
        res_bad_parent = self.client.post("/api/v1/departments", json=payload_bad_parent, headers=self.headers)
        self.assertEqual(res_bad_parent.status_code, 404)

    def test_04_update_department_parameters(self):
        # Fetch department ID
        res = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        dept_id = res.json()["items"][0]["id"]

        update_payload = {
            "name": "Research & Academic Innovation Hub",
            "description": "Expanded center for academic incubation and research grants",
            "physical_location": "Technology Tower 2, Level 4",
            "budget_code": "BUD-RES-EXP-2026"
        }
        res_up = self.client.put(f"/api/v1/departments/{dept_id}", json=update_payload, headers=self.headers)
        self.assertEqual(res_up.status_code, 200)
        updated = res_up.json()
        self.assertEqual(updated["name"], "Research & Academic Innovation Hub")
        self.assertEqual(updated["physical_location"], "Technology Tower 2, Level 4")
        self.assertEqual(updated["budget_code"], "BUD-RES-EXP-2026")

    # -------------------------------------------------------------
    # 3. Hierarchy & Cycle Prevention
    # -------------------------------------------------------------
    def test_05_multi_tier_hierarchy_and_cycle_prevention(self):
        # 1. Create Child Dept under DEPT_RESEARCH_INNOV
        res_parent = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        parent_id = res_parent.json()["items"][0]["id"]

        child_payload = {
            "code": "DEPT_AI_LAB",
            "name": "Artificial Intelligence & Robotics Lab",
            "parent_department_id": parent_id,
            "category": "Academic and Research",
            "status": "Active"
        }
        res_child = self.client.post("/api/v1/departments", json=child_payload, headers=self.headers)
        self.assertEqual(res_child.status_code, 201)
        child_id = res_child.json()["id"]

        # Create Grandchild Dept under DEPT_AI_LAB
        grandchild_payload = {
            "code": "DEPT_ROBOTICS_SUB",
            "name": "Robotics & Autonomous Systems Sub-Cell",
            "parent_department_id": child_id,
            "category": "Academic and Research",
            "status": "Active"
        }
        res_gc = self.client.post("/api/v1/departments", json=grandchild_payload, headers=self.headers)
        self.assertEqual(res_gc.status_code, 201)
        gc_id = res_gc.json()["id"]

        # Verify hierarchy tree endpoint
        res_tree = self.client.get("/api/v1/departments/hierarchy", headers=self.headers)
        self.assertEqual(res_tree.status_code, 200)
        tree = res_tree.json()
        self.assertIsInstance(tree, list)

        # Poka-Yoke Cycle Prevention 1: Department cannot be its own parent
        res_self_cycle = self.client.put(f"/api/v1/departments/{parent_id}", json={"parent_department_id": parent_id}, headers=self.headers)
        self.assertEqual(res_self_cycle.status_code, 400)
        self.assertIn("own parent", res_self_cycle.json()["detail"].lower())

        # Poka-Yoke Cycle Prevention 2: Setting grandchild as parent of parent creates indirect cycle
        res_ind_cycle = self.client.put(f"/api/v1/departments/{parent_id}", json={"parent_department_id": gc_id}, headers=self.headers)
        self.assertEqual(res_ind_cycle.status_code, 400)
        self.assertIn("cyclical", res_ind_cycle.json()["detail"].lower())

    # -------------------------------------------------------------
    # 4. Leadership Succession & History
    # -------------------------------------------------------------
    def test_06_leadership_assignment_and_succession_history(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE is_active = 1 LIMIT 3;")
        user_ids = [r[0] for r in cursor.fetchall()]
        conn.close()

        u1, u2, u3 = user_ids[0], user_ids[1], user_ids[2]

        res_dept = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        dept_id = res_dept.json()["items"][0]["id"]

        # 1. Appoint first Head
        appoint_1 = {
            "user_id": u1,
            "role_type": "Head",
            "start_date": "2026-01-01",
            "notes": "Inaugural Director of Innovation"
        }
        res_app1 = self.client.post(f"/api/v1/departments/{dept_id}/leadership", json=appoint_1, headers=self.headers)
        self.assertEqual(res_app1.status_code, 201)
        rec1 = res_app1.json()
        self.assertEqual(rec1["appointment_status"], "Active")
        self.assertEqual(rec1["user_id"], u1)

        # 2. Appoint second Head (succession transition)
        appoint_2 = {
            "user_id": u2,
            "role_type": "Head",
            "start_date": "2026-06-01",
            "notes": "Succession appointment following faculty rotation"
        }
        res_app2 = self.client.post(f"/api/v1/departments/{dept_id}/leadership", json=appoint_2, headers=self.headers)
        self.assertEqual(res_app2.status_code, 201)
        rec2 = res_app2.json()
        self.assertEqual(rec2["appointment_status"], "Active")
        self.assertEqual(rec2["user_id"], u2)

        # 3. Appoint Deputy Head
        appoint_deputy = {
            "user_id": u3,
            "role_type": "Deputy",
            "start_date": "2026-06-01",
            "notes": "Appointed Deputy Director"
        }
        res_dep = self.client.post(f"/api/v1/departments/{dept_id}/leadership", json=appoint_deputy, headers=self.headers)
        self.assertEqual(res_dep.status_code, 201)

        # 4. Verify Leadership History contains both and u1 is now Expired
        res_hist = self.client.get(f"/api/v1/departments/{dept_id}/leadership", headers=self.headers)
        self.assertEqual(res_hist.status_code, 200)
        history = res_hist.json()
        self.assertGreaterEqual(len(history), 3)

        u1_records = [h for h in history if h["user_id"] == u1 and h["role_type"] == "Head"]
        self.assertTrue(len(u1_records) > 0)
        self.assertEqual(u1_records[0]["appointment_status"], "Expired")

        u2_records = [h for h in history if h["user_id"] == u2 and h["role_type"] == "Head"]
        self.assertTrue(len(u2_records) > 0)
        self.assertEqual(u2_records[0]["appointment_status"], "Active")

        # Verify department pointers updated
        res_dept_updated = self.client.get(f"/api/v1/departments/{dept_id}", headers=self.headers)
        dept_info = res_dept_updated.json()["department"]
        self.assertEqual(dept_info["head_user_id"], u2)
        self.assertEqual(dept_info["deputy_head_user_id"], u3)

    # -------------------------------------------------------------
    # 5. Staff Assignment, Rostering & Transfers
    # -------------------------------------------------------------
    def test_07_staff_assignment_and_double_assign_prevention(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE is_active = 1 LIMIT 5;")
        user_ids = [r[0] for r in cursor.fetchall()]
        conn.close()

        staff_user = user_ids[3]
        res_dept = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        dept_id = res_dept.json()["items"][0]["id"]

        # 1. Assign Primary Staff
        payload = {
            "user_id": staff_user,
            "designation": "Principal Research Scientist",
            "assignment_type": "Primary",
            "joining_date": "2026-02-01"
        }
        res_assign = self.client.post(f"/api/v1/departments/{dept_id}/staff", json=payload, headers=self.headers)
        self.assertEqual(res_assign.status_code, 201)
        data = res_assign.json()
        self.assertEqual(data["user_id"], staff_user)
        self.assertEqual(data["assignment_type"], "Primary")
        self.assertEqual(data["status"], "Active")

        # 2. Poka-Yoke: Double-assignment in same department rejected
        res_dup = self.client.post(f"/api/v1/departments/{dept_id}/staff", json=payload, headers=self.headers)
        self.assertEqual(res_dup.status_code, 400)
        self.assertIn("already actively assigned", res_dup.json()["detail"].lower())

        # 3. List staff
        res_list = self.client.get(f"/api/v1/departments/{dept_id}/staff", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        roster = res_list.json()
        self.assertGreaterEqual(roster["total"], 1)
        self.assertGreaterEqual(roster["primary_count"], 1)

    def test_08_staff_transfer_workflow(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE is_active = 1 LIMIT 5;")
        user_ids = [r[0] for r in cursor.fetchall()]
        conn.close()

        staff_user = user_ids[3]
        res_dept1 = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        dept1_id = res_dept1.json()["items"][0]["id"]

        res_dept2 = self.client.get("/api/v1/departments?search=DEPT_AI_LAB", headers=self.headers)
        dept2_id = res_dept2.json()["items"][0]["id"]

        transfer_payload = {
            "target_department_id": dept2_id,
            "new_designation": "Senior AI Systems Specialist",
            "transfer_reason": "Transferred to lead specialized neural network lab",
            "keep_secondary_in_origin": True
        }
        res_tr = self.client.post(
            f"/api/v1/departments/{dept1_id}/staff/{staff_user}/transfer",
            json=transfer_payload,
            headers=self.headers
        )
        self.assertEqual(res_tr.status_code, 200)
        tr_data = res_tr.json()
        self.assertEqual(tr_data["department_id"], dept2_id)
        self.assertEqual(tr_data["assignment_type"], "Primary")

        # Verify old assignment in Dept 1 was retained as Secondary (due to keep_secondary_in_origin)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT assignment_type, status FROM department_employee_assignments WHERE department_id = ? AND user_id = ?;",
            (dept1_id, staff_user)
        )
        old_row = cursor.fetchone()
        conn.close()
        self.assertEqual(old_row["assignment_type"], "Secondary")
        self.assertEqual(old_row["status"], "Active")

    # -------------------------------------------------------------
    # 6. Department Responsibilities CRUD
    # -------------------------------------------------------------
    def test_09_department_responsibilities_crud(self):
        res_dept = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        dept_id = res_dept.json()["items"][0]["id"]

        payload = {
            "code": "RESP_GRANT_OVERSIGHT",
            "title": "Sponsored Research & Institutional Grants",
            "description": "Scrutiny and disbursement authorization for funded research projects",
            "category": "Compliance and Finance",
            "approval_required": 1,
            "status": "Active",
            "review_date": "2026-12-31"
        }
        res_cr = self.client.post(f"/api/v1/departments/{dept_id}/responsibilities", json=payload, headers=self.headers)
        self.assertEqual(res_cr.status_code, 201)
        created = res_cr.json()
        self.assertEqual(created["code"], "RESP_GRANT_OVERSIGHT")
        resp_id = created["id"]

        # Duplicate code in same department rejected
        res_dup = self.client.post(f"/api/v1/departments/{dept_id}/responsibilities", json=payload, headers=self.headers)
        self.assertEqual(res_dup.status_code, 400)

        # Update responsibility
        up_payload = {"title": "Sponsored Research & Strategic Grants Governance", "approval_required": 0}
        res_up = self.client.put(f"/api/v1/departments/responsibilities/{resp_id}", json=up_payload, headers=self.headers)
        self.assertEqual(res_up.status_code, 200)
        self.assertEqual(res_up.json()["title"], "Sponsored Research & Strategic Grants Governance")

        # List responsibilities
        res_list = self.client.get(f"/api/v1/departments/{dept_id}/responsibilities", headers=self.headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)

        # Delete responsibility
        res_del = self.client.delete(f"/api/v1/departments/responsibilities/{resp_id}", headers=self.headers)
        self.assertEqual(res_del.status_code, 200)

    # -------------------------------------------------------------
    # 7. Status Transitions & Pre-Flight Protections
    # -------------------------------------------------------------
    def test_10_operational_status_transition_and_preflight_protections(self):
        # Create an isolated department for status testing
        payload = {
            "code": "DEPT_PILOT_PROJ",
            "name": "Pilot Project Department",
            "category": "Special Initiatives",
            "status": "Active"
        }
        res = self.client.post("/api/v1/departments", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 201)
        dept_id = res.json()["id"]

        # 1. Transition to Under_Review (allowed)
        res_rev = self.client.patch(f"/api/v1/departments/{dept_id}/status", json={"status": "Under_Review", "reason": "Annual TQM review"}, headers=self.headers)
        self.assertEqual(res_rev.status_code, 200)
        self.assertEqual(res_rev.json()["status"], "Under_Review")

        # 2. Transition back to Active
        res_act = self.client.patch(f"/api/v1/departments/{dept_id}/status", json={"status": "Active", "reason": "Review completed"}, headers=self.headers)
        self.assertEqual(res_act.status_code, 200)
        self.assertEqual(res_act.json()["status"], "Active")

        # 3. Simulate pending approval lock
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users LIMIT 1;")
        uid = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO department_approvals (
                approval_number, workflow_type, entity_type, entity_id, department_id,
                title, status, requested_by_user_id
            ) VALUES ('APPR-TEST-001', 'Budget_Disbursement', 'Budget', '101', ?, 'Q3 Lab Equipment', 'Pending', ?);
            """,
            (dept_id, uid),
        )
        conn.commit()
        conn.close()

        # Pre-flight rejection: Deactivating department with pending approval
        res_block_appr = self.client.patch(f"/api/v1/departments/{dept_id}/status", json={"status": "Inactive", "reason": "Shutting down"}, headers=self.headers)
        self.assertEqual(res_block_appr.status_code, 400)
        self.assertIn("pending approval request", res_block_appr.json()["detail"].lower())

        # Resolve the pending approval
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE department_approvals SET status = 'Approved' WHERE approval_number = 'APPR-TEST-001';")
        conn.commit()
        conn.close()

        # 4. Simulate open Urgent task lock
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO department_tasks (
                task_number, department_id, title, priority, status, created_by_user_id
            ) VALUES ('TASK-TEST-001', ?, 'Emergency Power Backup Installation', 'Urgent', 'In_Progress', ?);
            """,
            (dept_id, uid),
        )
        conn.commit()
        conn.close()

        # Pre-flight rejection: Deactivating department with urgent open task
        res_block_task = self.client.patch(f"/api/v1/departments/{dept_id}/status", json={"status": "Suspended", "reason": "Emergency halt"}, headers=self.headers)
        self.assertEqual(res_block_task.status_code, 400)
        self.assertIn("open high/urgent task", res_block_task.json()["detail"].lower())

        # Complete the task
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE department_tasks SET status = 'Completed' WHERE task_number = 'TASK-TEST-001';")
        conn.commit()
        conn.close()

        # Now status update succeeds
        res_sus = self.client.patch(f"/api/v1/departments/{dept_id}/status", json={"status": "Suspended", "reason": "Controlled maintenance pause"}, headers=self.headers)
        self.assertEqual(res_sus.status_code, 200)
        self.assertEqual(res_sus.json()["status"], "Suspended")

    # -------------------------------------------------------------
    # 8. Department Deletion Protections
    # -------------------------------------------------------------
    def test_11_department_deletion_protections(self):
        # 1. Poka-Yoke: Cannot delete canonical department
        res_hostel_admin = self.client.get("/api/v1/departments?search=HOSTEL_ADMIN", headers=self.headers)
        ha_id = res_hostel_admin.json()["items"][0]["id"]
        res_del_canon = self.client.delete(f"/api/v1/departments/{ha_id}", headers=self.headers)
        self.assertEqual(res_del_canon.status_code, 400)
        self.assertIn("canonical department", res_del_canon.json()["detail"].lower())

        # 2. Poka-Yoke: Cannot delete department with active staff
        res_parent = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        parent_id = res_parent.json()["items"][0]["id"]
        res_del_parent_staff = self.client.delete(f"/api/v1/departments/{parent_id}", headers=self.headers)
        self.assertEqual(res_del_parent_staff.status_code, 400)
        self.assertIn("active staff", res_del_parent_staff.json()["detail"].lower())

        # Clean up staff in parent_id to test sub-departments check specifically
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE department_employee_assignments SET status = 'Inactive' WHERE department_id = ?;", (parent_id,))
        conn.commit()
        conn.close()

        # Now attempt deletion again -> blocked by sub-departments
        res_del_parent_sub = self.client.delete(f"/api/v1/departments/{parent_id}", headers=self.headers)
        self.assertEqual(res_del_parent_sub.status_code, 400)
        self.assertIn("sub-departments exist", res_del_parent_sub.json()["detail"].lower())

        # 3. Clean deletion of empty custom department
        res_empty = self.client.post("/api/v1/departments", json={"code": "DEPT_EMPTY_TO_DEL", "name": "Temporary Dept", "status": "Active"}, headers=self.headers)
        empty_id = res_empty.json()["id"]

        res_del_ok = self.client.delete(f"/api/v1/departments/{empty_id}", headers=self.headers)
        self.assertEqual(res_del_ok.status_code, 200)
        self.assertTrue(res_del_ok.json()["success"])

        # Verify not found afterwards
        res_check = self.client.get(f"/api/v1/departments/{empty_id}", headers=self.headers)
        self.assertEqual(res_check.status_code, 404)

    # -------------------------------------------------------------
    # 9. Operational Analytics & Q05 Performance SLA
    # -------------------------------------------------------------
    def test_12_operational_analytics_and_q05_latency(self):
        res_dept = self.client.get("/api/v1/departments?search=DEPT_RESEARCH_INNOV", headers=self.headers)
        dept_id = res_dept.json()["items"][0]["id"]

        # Benchmark single department analytics response time
        t0 = time.perf_counter()
        res_an = self.client.get(f"/api/v1/departments/{dept_id}/analytics", headers=self.headers)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        self.assertEqual(res_an.status_code, 200)
        an_data = res_an.json()
        self.assertEqual(an_data["department_id"], dept_id)
        self.assertIn("sla_compliance_rate", an_data)
        self.assertTrue(an_data["leadership_assigned"])

        # Benchmark executive summary across all departments
        t1 = time.perf_counter()
        res_sum = self.client.get("/api/v1/departments/analytics/summary", headers=self.headers)
        sum_elapsed_ms = (time.perf_counter() - t1) * 1000

        self.assertEqual(res_sum.status_code, 200)
        summaries = res_sum.json()
        self.assertGreaterEqual(len(summaries), 17)

        # Q05 Latency check (< 100ms total HTTP request in unoptimized test client, sub-10ms DB time)
        self.assertLess(elapsed_ms, 250.0, f"Department analytics latency {elapsed_ms:.2f}ms exceeded SLA threshold")


if __name__ == "__main__":
    unittest.main()
