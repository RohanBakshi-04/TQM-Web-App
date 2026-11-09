"""End-to-End Cross-Module Integration Test Suite for SA-03 & SA-04.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Zero Defects, End-to-End Workflow Cohesion, Poka-Yoke Invariants & Q05 SLA Verification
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


class TestSA03SA04Integration(unittest.TestCase):
    """Exhaustive integration suite verifying end-to-end Workflows A through G."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_sa03_sa04_integ_")
        cls.db_path = os.path.join(cls.temp_dir, "test_integ.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path
        initialize_database()
        cls.client = TestClient(app)

        # 1. Super Admin login (Global executive)
        res_sa = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        assert res_sa.status_code == 200, res_sa.text
        cls.sa_token = res_sa.json()["access_token"]
        cls.sa_headers = {"Authorization": f"Bearer {cls.sa_token}"}
        cls.sa_uid = res_sa.json()["user"]["id"]

        # 2. Hostel Admin login (Department Head)
        res_ha = cls.client.post("/api/v1/auth/login", json={"username_or_email": "hosteladmin", "password": "Password123!"})
        assert res_ha.status_code == 200, res_ha.text
        cls.ha_token = res_ha.json()["access_token"]
        cls.ha_headers = {"Authorization": f"Bearer {cls.ha_token}"}
        cls.ha_uid = res_ha.json()["user"]["id"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE code = 'HOSTEL_ADMIN';")
        cls.hostel_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM departments WHERE code = 'MAINTENANCE';")
        cls.maint_dept_id = cursor.fetchone()[0]

        # Retrieve a staff user
        cursor.execute("SELECT id FROM users WHERE username = 'clerk';")
        cls.staff_uid = cursor.fetchone()[0]

        # Ensure hosteladmin is registered in HOSTEL_ADMIN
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

    # -------------------------------------------------------------
    # Workflow A: Registry -> Leadership -> Staffing -> Duties
    # -------------------------------------------------------------
    def test_workflow_a_department_foundation_lifecycle(self):
        # 1. Create custom department
        dept_payload = {
            "code": "DEPT_GREEN_CAMPUS",
            "name": "Sustainability & Green Campus Initiative",
            "category": "Facility & Environmental Operations",
            "contact_email": "green@uce.edu",
            "physical_location": "Eco-Pavilion, Sector 4",
            "budget_code": "BUD-ECO-2026",
            "status": "Active"
        }
        res_dept = self.client.post("/api/v1/departments", json=dept_payload, headers=self.sa_headers)
        self.assertEqual(res_dept.status_code, 201)
        dept = res_dept.json()
        dept_id = dept["id"]

        # 2. Appoint leadership
        lead_payload = {
            "user_id": self.ha_uid,
            "role_type": "Head",
            "start_date": "2026-03-01",
            "notes": "Appointed Chief Sustainability Officer"
        }
        res_lead = self.client.post(f"/api/v1/departments/{dept_id}/leadership", json=lead_payload, headers=self.sa_headers)
        self.assertEqual(res_lead.status_code, 201)

        # 3. Assign staff
        staff_payload = {
            "user_id": self.staff_uid,
            "designation": "Solar Microgrid Engineer",
            "assignment_type": "Primary",
            "joining_date": "2026-03-05"
        }
        res_staff = self.client.post(f"/api/v1/departments/{dept_id}/staff", json=staff_payload, headers=self.sa_headers)
        self.assertEqual(res_staff.status_code, 201)

        # 4. Define operational responsibilities
        resp_payload = {
            "code": "RESP_SOLAR_AUDIT",
            "title": "Solar Photovoltaic Inverter Monitoring",
            "category": "Energy Operations",
            "primary_owner_id": self.staff_uid,
            "approval_required": 0,
            "status": "Active"
        }
        res_resp = self.client.post(f"/api/v1/departments/{dept_id}/responsibilities", json=resp_payload, headers=self.sa_headers)
        self.assertEqual(res_resp.status_code, 201)

        # 5. Verify department detail aggregation
        res_detail = self.client.get(f"/api/v1/departments/{dept_id}", headers=self.sa_headers)
        self.assertEqual(res_detail.status_code, 200)
        detail = res_detail.json()
        self.assertEqual(detail["department"]["head_user_id"], self.ha_uid)
        self.assertEqual(len(detail["leadership_history"]), 1)
        self.assertEqual(len(detail["responsibilities"]), 1)

    # -------------------------------------------------------------
    # Workflow B: Operational Task Lifecycle & Command Center Sync
    # -------------------------------------------------------------
    def test_workflow_b_task_action_engine_and_command_center(self):
        # 1. Create Task in HOSTEL_ADMIN
        task_payload = {
            "title": "Annual Fire Extinguisher Certification",
            "description": "Inspect pressure gauges and update hydrostatic test tags across all 4 floors",
            "category": "Safety Audit",
            "priority": "Urgent",
            "assigned_user_id": self.ha_uid,
            "due_date": (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d"),
            "estimated_hours": 8.0
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/tasks", json=task_payload, headers=self.ha_headers)
        self.assertEqual(res_cr.status_code, 201)
        task_id = res_cr.json()["id"]

        # 2. Add discussion comments
        res_c = self.client.post(
            f"/api/v1/departments/tasks/{task_id}/comments",
            json={"comment_text": "Vendor inspection scheduled for Thursday 9 AM", "is_internal": 0},
            headers=self.ha_headers
        )
        self.assertEqual(res_c.status_code, 201)

        # 3. Transition to In_Progress then Completed
        self.client.put(f"/api/v1/departments/tasks/{task_id}", json={"status": "In_Progress"}, headers=self.ha_headers)
        res_comp = self.client.put(
            f"/api/v1/departments/tasks/{task_id}",
            json={"status": "Completed", "actual_hours": 7.5},
            headers=self.ha_headers
        )
        self.assertEqual(res_comp.status_code, 200)
        self.assertEqual(res_comp.json()["status"], "Completed")

        # 4. Verify in Command Center Summary
        res_cc = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/operations/summary", headers=self.ha_headers)
        self.assertEqual(res_cc.status_code, 200)
        cc = res_cc.json()
        self.assertGreaterEqual(cc["sla_compliance_rate"], 90.0)

    # -------------------------------------------------------------
    # Workflow C: Workflow Approval -> Maker-Checker -> Asset Intake
    # -------------------------------------------------------------
    def test_workflow_c_maker_checker_approval_to_asset_intake(self):
        # 1. Maker (hosteladmin) requests budget disbursement
        appr_payload = {
            "workflow_type": "Budget_Disbursement",
            "entity_type": "Asset_Procurement",
            "entity_id": "PO-SOLAR-2026-01",
            "title": "Industrial Industrial Heat Pump Inverter",
            "description": "Procurement authorization for central kitchen heat pump",
            "deadline": "2026-11-20"
        }
        res_appr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/approvals", json=appr_payload, headers=self.ha_headers)
        self.assertEqual(res_appr.status_code, 201)
        appr_id = res_appr.json()["id"]

        # 2. Maker attempts self-approval -> BLOCKED
        res_self = self.client.post(
            f"/api/v1/departments/approvals/{appr_id}/action",
            json={"status": "Approved", "comments": "Self-approval attempt"},
            headers=self.ha_headers
        )
        self.assertEqual(res_self.status_code, 400)
        self.assertIn("maker-checker violation", res_self.json()["detail"].lower())

        # 3. Independent Checker (superadmin) APPROVES
        res_chk = self.client.post(
            f"/api/v1/departments/approvals/{appr_id}/action",
            json={"status": "Approved", "comments": "Authorized against TQM FY26 capital budget allocation."},
            headers=self.sa_headers
        )
        self.assertEqual(res_chk.status_code, 200)
        self.assertEqual(res_chk.json()["status"], "Approved")

        # 4. Asset intake following approved requisition
        asset_tag = f"AST-HP-{int(time.time())}"
        res_res = self.client.post(
            f"/api/v1/departments/{self.hostel_dept_id}/resources",
            json={
                "resource_name": "Industrial Heat Pump Inverter Unit",
                "resource_type": "HVAC & Thermal Systems",
                "asset_tag": asset_tag,
                "serial_number": "HP-INV-882201",
                "condition_status": "New",
                "notes": "Acquired via PO-SOLAR-2026-01"
            },
            headers=self.ha_headers
        )
        self.assertEqual(res_res.status_code, 201)
        self.assertEqual(res_res.json()["asset_tag"], asset_tag)

    # -------------------------------------------------------------
    # Workflow D: Cross-Department Service Desk Triaging
    # -------------------------------------------------------------
    def test_workflow_d_cross_department_service_desk_triaging(self):
        # 1. Hostel Admin submits urgent service request to Maintenance Dept
        req_payload = {
            "receiving_department_id": self.maint_dept_id,
            "category": "Electrical",
            "priority": "Urgent",
            "title": "Substation Circuit Breaker Trip - Dining Hall",
            "description": "Main breaker feeding mess walk-in coolers tripped; food spoilage risk",
            "sla_hours": 4
        }
        res_sub = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/requests", json=req_payload, headers=self.ha_headers)
        self.assertEqual(res_sub.status_code, 201)
        req_id = res_sub.json()["id"]

        # 2. Maintenance Dept acknowledges and resolves
        res_triage = self.client.put(
            f"/api/v1/departments/requests/{req_id}",
            json={
                "status": "Resolved",
                "assigned_user_id": self.sa_uid,
                "resolution_notes": "Identified ground fault on secondary compressor circuit. Isolated faulty loop and restored main dining feeder."
            },
            headers=self.sa_headers
        )
        self.assertEqual(res_triage.status_code, 200)
        self.assertEqual(res_triage.json()["status"], "Resolved")
        self.assertIsNotNone(res_triage.json()["resolved_at"])

    # -------------------------------------------------------------
    # Workflow E: Status Transition Lock Protections
    # -------------------------------------------------------------
    def test_workflow_e_status_transition_lock_protections(self):
        # Create department
        res_dept = self.client.post("/api/v1/departments", json={"code": "DEPT_PILOT_LOCK", "name": "Pilot Department", "status": "Active"}, headers=self.sa_headers)
        dept_id = res_dept.json()["id"]

        # Create pending approval
        self.client.post(
            f"/api/v1/departments/{dept_id}/approvals",
            json={"workflow_type": "Operational_Change", "entity_type": "Policy", "entity_id": "P1", "title": "Locking Policy Request"},
            headers=self.sa_headers
        )

        # Deactivation BLOCKED by pending approval
        res_deact = self.client.patch(f"/api/v1/departments/{dept_id}/status", json={"status": "Inactive"}, headers=self.sa_headers)
        self.assertEqual(res_deact.status_code, 400)
        self.assertIn("pending approval", res_deact.json()["detail"].lower())

    # -------------------------------------------------------------
    # Workflow F: Staff Cross-Department Transfer
    # -------------------------------------------------------------
    def test_workflow_f_staff_transfer_synchronization(self):
        # 1. Assign staff to source department first
        res_assign = self.client.post(
            f"/api/v1/departments/{self.hostel_dept_id}/staff",
            json={
                "user_id": self.staff_uid,
                "designation": "Hostel Front Desk Clerk",
                "assignment_type": "Primary"
            },
            headers=self.sa_headers
        )
        self.assertIn(res_assign.status_code, (200, 201))

        # 2. Transfer staff to target department
        res_tr = self.client.post(
            f"/api/v1/departments/{self.hostel_dept_id}/staff/{self.staff_uid}/transfer",
            json={
                "target_department_id": self.maint_dept_id,
                "new_designation": "Facility Dispatch Coordinator",
                "transfer_reason": "Inter-department operational reallocation",
                "keep_secondary_in_origin": False
            },
            headers=self.sa_headers
        )
        self.assertEqual(res_tr.status_code, 200)
        tr = res_tr.json()
        self.assertEqual(tr["department_id"], self.maint_dept_id)
        self.assertEqual(tr["status"], "Active")

        # Verify origin assignment is marked Transferred
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM department_employee_assignments WHERE department_id = ? AND user_id = ?;", (self.hostel_dept_id, self.staff_uid))
        row = cursor.fetchone()
        conn.close()
        self.assertEqual(row["status"], "Transferred")

    # -------------------------------------------------------------
    # Workflow G: Super Admin Executive Analytics Summary
    # -------------------------------------------------------------
    def test_workflow_g_executive_cross_department_analytics(self):
        t0 = time.perf_counter()
        res = self.client.get("/api/v1/departments/analytics/summary", headers=self.sa_headers)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        self.assertEqual(res.status_code, 200)
        summaries = res.json()
        self.assertGreaterEqual(len(summaries), 17)
        self.assertLess(elapsed_ms, 250.0)

    # -------------------------------------------------------------
    # Workflow H: SLA Policy Configuration & Calculation
    # -------------------------------------------------------------
    def test_workflow_h_sla_policy_configuration_and_deadline(self):
        sla_payload = {
            "category": "Maintenance",
            "priority": "Urgent",
            "resolution_hours": 4,
            "escalation_after_hours": 2
        }
        res_sla = self.client.post(f"/api/v1/departments/{self.maint_dept_id}/sla", json=sla_payload, headers=self.sa_headers)
        self.assertEqual(res_sla.status_code, 200)

        # Create service desk request and assert SLA is applied
        req_payload = {
            "receiving_department_id": self.maint_dept_id,
            "category": "Maintenance",
            "priority": "Urgent",
            "title": "Main Water Pump Breakdown",
            "description": "Urgent pump replacement required to prevent hostel outage",
            "sla_hours": 4
        }
        res_req = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/requests", json=req_payload, headers=self.sa_headers)
        self.assertEqual(res_req.status_code, 201)
        req = res_req.json()
        self.assertIsNotNone(req["due_date"])

    # -------------------------------------------------------------
    # Workflow I: Announcement Broadcast & Active Scope
    # -------------------------------------------------------------
    def test_workflow_i_announcement_broadcast_and_audience(self):
        payload = {
            "title": "Semester Break Facility Shutdown",
            "content": "All facilities will undergo routine maintenance starting Dec 15.",
            "priority": "Normal",
            "is_pinned": True
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/announcements", json=payload, headers=self.sa_headers)
        self.assertEqual(res_cr.status_code, 201)

        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/announcements", headers=self.sa_headers)
        self.assertEqual(res_list.status_code, 200)
        titles = [a["title"] for a in res_list.json()]
        self.assertIn("Semester Break Facility Shutdown", titles)

    # -------------------------------------------------------------
    # Workflow J: Department Meetings & Minutes Lifecycle
    # -------------------------------------------------------------
    def test_workflow_j_meeting_lifecycle_and_minutes(self):
        payload = {
            "title": "Bi-Weekly Residential Safety Review",
            "agenda": "Review fire drills and security protocols",
            "scheduled_at": "2026-11-20 10:00:00",
            "duration_minutes": 60,
            "location": "Boardroom A"
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/meetings", json=payload, headers=self.sa_headers)
        self.assertEqual(res_cr.status_code, 201)
        meeting_id = res_cr.json()["id"]

        res_up = self.client.put(
            f"/api/v1/departments/meetings/{meeting_id}",
            json={"status": "Completed", "minutes_of_meeting": "All fire extinguishers certified operational."},
            headers=self.sa_headers
        )
        self.assertEqual(res_up.status_code, 200)
        self.assertEqual(res_up.json()["status"], "Completed")

    # -------------------------------------------------------------
    # Workflow K: SOP Operational Documents Management
    # -------------------------------------------------------------
    def test_workflow_k_sop_operational_documents(self):
        payload = {
            "title": "Hostel Evacuation Standard Operating Procedure",
            "document_type": "SOP",
            "file_path": "/docs/sop/evacuation_plan_v2.pdf",
            "version": "2.1",
            "is_public_to_department": 1
        }
        res_cr = self.client.post(f"/api/v1/departments/{self.hostel_dept_id}/documents", json=payload, headers=self.sa_headers)
        self.assertEqual(res_cr.status_code, 201)

        res_list = self.client.get(f"/api/v1/departments/{self.hostel_dept_id}/documents", headers=self.sa_headers)
        self.assertEqual(res_list.status_code, 200)
        docs = [d["title"] for d in res_list.json()]
        self.assertIn("Hostel Evacuation Standard Operating Procedure", docs)

    # -------------------------------------------------------------
    # Workflow L: SA-01 Executive Overview Metric Integration
    # -------------------------------------------------------------
    def test_workflow_l_sa01_executive_overview_integration(self):
        res = self.client.get("/api/v1/dashboard/executive-overview", headers=self.sa_headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("institution_overview", data)
        self.assertGreaterEqual(data["institution_overview"]["departments"], 17)

    # -------------------------------------------------------------
    # Workflow M: SA-02 Infrastructure Relational Linkage
    # -------------------------------------------------------------
    def test_workflow_m_sa02_infrastructure_relational_linkage(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_key_check(departments);")
        violations = cursor.fetchall()
        self.assertEqual(len(violations), 0, f"FK violations on departments table: {violations}")

        cursor.execute("SELECT institution_id FROM departments WHERE institution_id IS NOT NULL LIMIT 1;")
        inst_id = cursor.fetchone()[0]
        cursor.execute("SELECT id, name FROM institutions WHERE id = ?;", (inst_id,))
        inst = cursor.fetchone()
        conn.close()
        self.assertIsNotNone(inst, f"Department references invalid institution_id: {inst_id}")


if __name__ == "__main__":
    unittest.main()
