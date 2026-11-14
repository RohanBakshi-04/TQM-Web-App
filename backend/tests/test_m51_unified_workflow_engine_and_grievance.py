import os
import shutil
import tempfile
import unittest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.main import app
from backend.app.services.auth_service import hash_password, create_access_token


class TestM51UnifiedWorkflowEngineAndGrievance(unittest.TestCase):
    case_id = None
    nodues_id = None

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m51_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m51_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        from backend.app.database.init_db import initialize_database
        conn = get_db_connection()
        initialize_database(conn)
        conn.close()

        cls.client = TestClient(app)

        # Create test users:
        # User 201: Student Complainant
        # User 202: Grievance Officer
        # User 203: Dean of Student Welfare
        # User 204: Department Clearance Incharge (Staff)
        with get_db_connection() as conn:
            cur = conn.cursor()
            pw = hash_password("Password@123")
            cur.execute("""
                INSERT OR IGNORE INTO users (id, username, email, password_hash, salt, first_name, last_name, is_active, token_version, account_status)
                VALUES (201, 'student_arjun', 'arjun@test.com', ?, 'salt201', 'Arjun', 'Student', 1, 1, 'Active'),
                       (202, 'officer_meera', 'meera@test.com', ?, 'salt202', 'Meera', 'Officer', 1, 1, 'Active'),
                       (203, 'dean_sharma', 'sharma@test.com', ?, 'salt203', 'Ramesh', 'Sharma', 1, 1, 'Active'),
                       (204, 'incharge_verma', 'verma@test.com', ?, 'salt204', 'Suresh', 'Verma', 1, 1, 'Active');
            """, (pw, pw, pw, pw))

            cur.execute("""
                INSERT OR IGNORE INTO students (
                    id, user_id, student_id, first_name, last_name, email,
                    phone, gender, branch, academic_year, admission_date, status
                ) VALUES (
                    201, 201, 'STU-M51-01', 'Arjun', 'Student', 'arjun@test.com',
                    '9123456789', 'Male', 'Mechanical', '2026', '2026-08-01', 'Active'
                );
            """)
            conn.commit()

        cls.student_token = create_access_token({"sub": "student_arjun", "user_id": 201, "token_version": 1})
        cls.officer_token = create_access_token({"sub": "officer_meera", "user_id": 202, "token_version": 1})
        cls.dean_token = create_access_token({"sub": "dean_sharma", "user_id": 203, "token_version": 1})
        cls.incharge_token = create_access_token({"sub": "incharge_verma", "user_id": 204, "token_version": 1})

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_create_grievance_student_and_anonymous(self):
        # 1. Registered Student Grievance (Critical Priority -> 48h SLA)
        headers = {"Authorization": f"Bearer {self.student_token}"}
        payload = {
            "complainant_type": "Student",
            "student_id": 201,
            "category": "Ragging_Harassment",
            "subject": "Verbal Harassment in Block B",
            "description": "Senior students demanded unauthorized chores in corridor at night.",
            "priority": "Critical",
            "is_anonymous": False
        }
        res = self.client.post("/api/v1/workflow/grievances", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertIn("grievance_code", data)
        self.assertEqual(data["category"], "Ragging_Harassment")
        self.assertEqual(data["status"], "Open")
        self.assertEqual(data["current_tier"], "Tier_1_Warden")
        self.assertEqual(data["student_id"], 201)
        self.assertIsNotNone(data["sla_deadline"])
        TestM51UnifiedWorkflowEngineAndGrievance.case_id = data["id"]

        # 2. Anonymous Grievance (Confidential Whistleblower)
        anon_payload = {
            "complainant_type": "Anonymous",
            "category": "Discipline_Unfairness",
            "subject": "Noise violations in common hall",
            "description": "Unauthorized sound system past curfew hours.",
            "priority": "Medium",
            "is_anonymous": True
        }
        res2 = self.client.post("/api/v1/workflow/grievances", json=anon_payload, headers=headers)
        self.assertEqual(res2.status_code, 201, res2.text)
        data2 = res2.json()
        self.assertIsNone(data2["student_id"])
        self.assertEqual(data2["is_anonymous"], 1)
        self.assertTrue(data2["anonymous_token"].startswith("anon_"))

        # 3. List Grievances
        res3 = self.client.get("/api/v1/workflow/grievances", headers=headers)
        self.assertEqual(res3.status_code, 200)
        self.assertGreaterEqual(len(res3.json()), 2)

    def test_02_schedule_grievance_hearing(self):
        headers = {"Authorization": f"Bearer {self.officer_token}"}
        payload = {
            "grievance_id": self.case_id,
            "hearing_date": "2026-11-20",
            "hearing_time": "14:00",
            "venue_or_meeting_link": "Committee Room 102, Main Admin Block",
            "committee_members_summary": "Warden Verma, Prof. Meera, Chief Proctor",
            "hearing_notes": "Both complainant and witnesses summoned for preliminary statement.",
            "complainant_present": True,
            "accused_present": True
        }
        res = self.client.post("/api/v1/workflow/grievances/hearings", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertEqual(data["grievance_id"], self.case_id)
        self.assertEqual(data["conducted_by"], 202)

        # Check status transitioned to Hearing_Scheduled
        res_list = self.client.get(f"/api/v1/workflow/grievances?student_id=201", headers=headers)
        cases = res_list.json()
        self.assertEqual(cases[0]["status"], "Hearing_Scheduled")

    def test_03_record_witness_statement(self):
        headers = {"Authorization": f"Bearer {self.officer_token}"}
        payload = {
            "grievance_id": self.case_id,
            "witness_name": "Rohan Kumar (Room 204)",
            "witness_role": "Peer Resident",
            "statement_text": "I witnessed the confrontation in the 2nd floor hallway at approximately 11:30 PM."
        }
        res = self.client.post("/api/v1/workflow/grievances/witnesses", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertEqual(data["witness_name"], "Rohan Kumar (Room 204)")
        self.assertEqual(data["recorded_by"], 202)

    def test_04_action_taken_report_and_sod_enforcement(self):
        # 1. SoD Violation: Student complainant (201) cannot submit ATR verdict on their own grievance
        student_headers = {"Authorization": f"Bearer {self.student_token}"}
        atr_payload = {
            "grievance_id": self.case_id,
            "investigation_findings": "Accused student admitted misconduct.",
            "disciplinary_verdict": "Hostel_Suspension",
            "fine_amount_paise": 500000,
            "action_summary": "1-semester suspension and community service in library."
        }
        res_fail = self.client.post("/api/v1/workflow/grievances/atr", json=atr_payload, headers=student_headers)
        self.assertEqual(res_fail.status_code, 403)
        self.assertIn("SoD Violation", res_fail.json()["detail"])

        # 2. Legitimate Authority submits ATR
        officer_headers = {"Authorization": f"Bearer {self.officer_token}"}
        res_ok = self.client.post("/api/v1/workflow/grievances/atr", json=atr_payload, headers=officer_headers)
        self.assertEqual(res_ok.status_code, 201, res_ok.text)
        data = res_ok.json()
        self.assertIn("report_code", data)
        self.assertEqual(data["disciplinary_verdict"], "Hostel_Suspension")
        self.assertEqual(data["approved_by_authority"], 202)

        # Check status is now Resolved
        res_list = self.client.get("/api/v1/workflow/grievances", headers=officer_headers)
        resolved_case = [c for c in res_list.json() if c["id"] == self.case_id][0]
        self.assertEqual(resolved_case["status"], "Resolved")
        self.assertIsNotNone(resolved_case["resolved_at"])

    def test_05_grievance_appeals_lifecycle(self):
        # 1. Student submits appeal to Tier 2 (Dean DSW)
        student_headers = {"Authorization": f"Bearer {self.student_token}"}
        appeal_payload = {
            "grievance_id": self.case_id,
            "appeal_reason": "Punishment is disproportionate; mitigating health circumstances were not considered.",
            "escalated_to_tier": "Tier_2_Dean_DSW"
        }
        res_app = self.client.post("/api/v1/workflow/grievances/appeals", json=appeal_payload, headers=student_headers)
        self.assertEqual(res_app.status_code, 201, res_app.text)
        appeal_data = res_app.json()
        appeal_id = appeal_data["id"]
        self.assertEqual(appeal_data["status"], "Submitted")
        self.assertEqual(appeal_data["escalated_to_tier"], "Tier_2_Dean_DSW")

        # 2. SoD check: Appellant (student 201) cannot review their own appeal
        review_payload = {
            "status": "Modified",
            "review_verdict": "Suspension waived; 100 hours campus community service ordered instead."
        }
        res_sod = self.client.post(f"/api/v1/workflow/grievances/appeals/{appeal_id}/review", json=review_payload, headers=student_headers)
        self.assertEqual(res_sod.status_code, 403)

        # 3. Dean (user 203) adjudicates the appeal
        dean_headers = {"Authorization": f"Bearer {self.dean_token}"}
        res_rev = self.client.post(f"/api/v1/workflow/grievances/appeals/{appeal_id}/review", json=review_payload, headers=dean_headers)
        self.assertEqual(res_rev.status_code, 200, res_rev.text)
        rev_data = res_rev.json()
        self.assertEqual(rev_data["status"], "Modified")
        self.assertEqual(rev_data["reviewed_by"], 203)

    def test_06_no_dues_request_and_8_department_auto_seed(self):
        headers = {"Authorization": f"Bearer {self.student_token}"}
        payload = {
            "student_id": 201,
            "academic_year": "2026-2027",
            "reason": "Graduation"
        }
        res = self.client.post("/api/v1/workflow/no-dues", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertEqual(data["overall_status"], "Pending_Approvals")
        self.assertIn("clearances", data)
        self.assertEqual(len(data["clearances"]), 8)

        dept_names = [c["department_name"] for c in data["clearances"]]
        expected_depts = ['Library', 'Mess', 'Hostel', 'Sports', 'Finance', 'Laboratory', 'Transport', 'Warden']
        self.assertCountEqual(dept_names, expected_depts)
        for c in data["clearances"]:
            self.assertEqual(c["status"], "Pending")

        TestM51UnifiedWorkflowEngineAndGrievance.nodues_id = data["id"]

    def test_07_no_dues_self_clearance_sod(self):
        student_headers = {"Authorization": f"Bearer {self.student_token}"}
        signoff_payload = {
            "status": "Cleared",
            "dues_amount_paise": 0,
            "clearance_remarks": "Self clearance attempt"
        }
        # Student 201 tries to clear their own 'Hostel' dues
        res = self.client.post(
            f"/api/v1/workflow/no-dues/{self.nodues_id}/clearances/Hostel",
            json=signoff_payload,
            headers=student_headers
        )
        self.assertEqual(res.status_code, 403)
        self.assertIn("SOD_NO_DUES_SELF_CLEARANCE", res.json()["detail"])

    def test_08_progressive_clearance_and_auto_approval(self):
        incharge_headers = {"Authorization": f"Bearer {self.incharge_token}"}
        depts = ['Library', 'Mess', 'Hostel', 'Sports', 'Finance', 'Laboratory', 'Transport']

        # Clear 7 departments
        for dept in depts:
            payload = {
                "status": "Cleared",
                "dues_amount_paise": 0,
                "clearance_remarks": f"All {dept} assets returned and fines settled."
            }
            res = self.client.post(
                f"/api/v1/workflow/no-dues/{self.nodues_id}/clearances/{dept}",
                json=payload,
                headers=incharge_headers
            )
            self.assertEqual(res.status_code, 200, res.text)
            self.assertEqual(res.json()["overall_status"], "Pending_Approvals")

        # Now clear the 8th department: 'Warden'
        final_payload = {
            "status": "Cleared",
            "dues_amount_paise": 0,
            "clearance_remarks": "Warden clearance approved. Room handed over."
        }
        res_final = self.client.post(
            f"/api/v1/workflow/no-dues/{self.nodues_id}/clearances/Warden",
            json=final_payload,
            headers=incharge_headers
        )
        self.assertEqual(res_final.status_code, 200, res_final.text)
        final_data = res_final.json()
        self.assertEqual(final_data["overall_status"], "Approved")
        self.assertIsNotNone(final_data["completed_at"])

    def test_09_sla_escalation_triggers_and_audit(self):
        headers = {"Authorization": f"Bearer {self.officer_token}"}
        payload = {
            "entity_type": "Grievance",
            "entity_id": self.case_id,
            "escalated_to_tier": "Tier_3_Disciplinary_Ombudsman",
            "trigger_reason": "SLA_Breached_Timer"
        }
        res = self.client.post("/api/v1/workflow/sla/escalations", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertEqual(data["entity_type"], "Grievance")
        self.assertEqual(data["escalated_to_tier"], "Tier_3_Disciplinary_Ombudsman")
        self.assertEqual(data["trigger_reason"], "SLA_Breached_Timer")

        # Check audit log query
        res_list = self.client.get("/api/v1/workflow/sla/escalations?entity_type=Grievance", headers=headers)
        self.assertEqual(res_list.status_code, 200)
        logs = res_list.json()
        self.assertGreaterEqual(len(logs), 1)
        self.assertEqual(logs[0]["escalated_to_tier"], "Tier_3_Disciplinary_Ombudsman")


if __name__ == "__main__":
    unittest.main()
