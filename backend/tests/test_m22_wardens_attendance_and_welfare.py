"""Automated Test Suite for M2.2 Wardens, Attendance, Leave, Discipline, Welfare.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Operations, Strict Maker-Checker SoD, Sub-10ms Queries
Milestone: M2.2 - Wardens, Attendance, Leave, Discipline & Welfare
Stakeholders: Chief Warden (Role #3), Assistant Warden (Role #4), Student Resident (Role #5), Parent/Guardian (Role #11), Grievance Officer (Role #32)
"""

import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from backend.app.services.security import hash_password


class TestM22WardensAttendanceAndWelfare(unittest.TestCase):
    """Rigorous verification suite for M2.2 Wardens, Attendance, Leave, Discipline & Welfare."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m22_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m22_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        initialize_database(conn)

        # Seed essential test fixtures
        cursor = conn.cursor()
        hashed = hash_password("Test@123456")
        salt = "salt123"

        def create_user(uid, username, email, role_name):
            cursor.execute("""
                INSERT OR IGNORE INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
                VALUES (?, ?, ?, ?, ?, 'Test', 'User', '9876543210', 1, 'Active');
            """, (uid, username, email, hashed, salt))
            r_row = cursor.execute("SELECT id FROM roles WHERE name = ?;", (role_name,)).fetchone()
            if r_row:
                cursor.execute("""
                    INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?);
                """, (uid, r_row[0]))
            return uid

        cls.super_admin_id = create_user(201, "m22_admin", "admin@hms.test", "super_admin")
        cls.chief_warden_id = create_user(202, "m22_chief_warden", "chief.warden@hms.test", "warden")
        cls.asst_warden_id = create_user(203, "m22_asst_warden", "asst.warden@hms.test", "assistant_warden")
        cls.peer_warden_id = create_user(204, "m22_peer_warden", "peer.warden@hms.test", "assistant_warden")
        cls.guard_id = create_user(205, "m22_guard", "guard@hms.test", "security_guard")
        cls.parent_id = create_user(206, "m22_parent", "parent@hms.test", "parent_guardian")
        cls.grievance_id = create_user(207, "m22_grievance", "grievance@hms.test", "grievance_officer")
        cls.student_user_id = create_user(208, "m22_student", "student@hms.test", "student")

        # Create Hostel, Building, Floor, Room, Bed
        cursor.execute("""
            INSERT INTO hostels (name, code, hostel_type)
            VALUES ('Cauvery Hall', 'CH-01', 'Boys');
        """)
        cls.hostel_id = cursor.lastrowid

        # Link wardens to hostel
        cursor.execute("UPDATE users SET linked_hostel_id = ? WHERE id IN (?, ?, ?);",
                       (cls.hostel_id, cls.chief_warden_id, cls.asst_warden_id, cls.peer_warden_id))

        cursor.execute("INSERT INTO buildings (hostel_id, name, code, total_floors) VALUES (?, 'Block A', 'BLK-A', 3);", (cls.hostel_id,))
        cls.building_id = cursor.lastrowid

        cursor.execute("INSERT INTO floors (building_id, floor_number, floor_name) VALUES (?, 1, 'Floor 1');", (cls.building_id,))
        cls.floor_id = cursor.lastrowid

        cursor.execute("INSERT INTO rooms (floor_id, room_number, room_type, capacity, base_fee, status) VALUES (?, '101', 'Double', 2, 500000, 'Available');", (cls.floor_id,))
        cls.room_id = cursor.lastrowid

        cursor.execute("INSERT INTO beds (room_id, bed_number, status) VALUES (?, '101-A', 'Occupied');", (cls.room_id,))
        cls.bed_id = cursor.lastrowid

        # Create active Student record and allocation
        cursor.execute("""
            INSERT INTO students (user_id, student_id, first_name, last_name, email, phone, gender, branch, academic_year, status, admission_date)
            VALUES (?, 'STU-M22-001', 'Aarav', 'Sharma', 'aarav.sharma@hms.test', '9876543210', 'Male', 'Computer Science', '2026-2027', 'Active', '2026-08-01');
        """, (cls.student_user_id,))
        cls.student_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO room_allocations (student_id, room_id, bed_id, start_date, end_date, allocation_status, checkin_date)
            VALUES (?, ?, ?, '2026-08-01', '2027-05-31', 'Active', '2026-08-01');
        """, (cls.student_id, cls.room_id, cls.bed_id))
        cls.allocation_id = cursor.lastrowid

        # Link parent to student in parent_ward_mapping
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parent_ward_mapping (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_user_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                relationship TEXT DEFAULT 'Parent'
            );
        """)
        cursor.execute("INSERT INTO parent_ward_mapping (parent_user_id, student_id) VALUES (?, ?);", (cls.parent_id, cls.student_id))

        conn.commit()
        conn.close()

        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        if os.path.exists(cls.temp_dir):
            shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def _login(self, username, password="Test@123456"):
        resp = self.client.post("/api/v1/auth/login", json={"username_or_email": username, "password": password})
        self.assertEqual(resp.status_code, 200, f"Login failed for {username}: {resp.text}")
        data = resp.json()
        token = data.get("access_token")
        return {"Authorization": f"Bearer {token}"}

    # ==================== TESTS ====================

    def test_01_warden_dashboard_overview(self):
        """Verify aggregated operational metrics in the warden command center."""
        headers = self._login("m22_chief_warden")
        resp = self.client.get(f"/api/v1/wardens/dashboard?hostel_id={self.hostel_id}", headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["hostel_id"], self.hostel_id)
        self.assertEqual(data["hostel_name"], "Cauvery Hall")
        self.assertGreaterEqual(data["total_assigned_students"], 1)
        self.assertIn("present_today", data)
        self.assertIn("absent_today", data)
        self.assertIn("pending_leave_approvals", data)
        self.assertIn("active_outpasses", data)

    def test_02_shift_handover_creation_and_listing(self):
        """Warden records shift handover to oncoming warden."""
        headers = self._login("m22_chief_warden")
        today_str = date.today().isoformat()
        payload = {
            "hostel_id": self.hostel_id,
            "shift_name": "Evening",
            "shift_date": today_str,
            "present_students_count": 180,
            "absent_students_count": 15,
            "on_leave_students_count": 5,
            "active_outpasses_count": 10,
            "overdue_curfew_count": 0,
            "open_incidents_summary": "Routine check conducted, no noise complaints.",
            "notes_and_instructions": "Check Room 101 lock repair in the morning shift."
        }
        resp = self.client.post("/api/v1/wardens/shift-handovers", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.__class__.handover_id = data["id"]
        self.assertTrue(data["handover_number"].startswith("HND-"))
        self.assertEqual(data["status"], "Pending_Ack")
        self.assertEqual(data["outgoing_warden_name"], "m22_chief_warden")

        # List handovers
        list_resp = self.client.get(f"/api/v1/wardens/shift-handovers?hostel_id={self.hostel_id}", headers=headers)
        self.assertEqual(list_resp.status_code, 200)
        items = list_resp.json()
        self.assertGreaterEqual(len(items), 1)

    def test_03_shift_handover_self_ack_prevention_and_peer_ack(self):
        """Peer verification: Outgoing warden cannot self-acknowledge; oncoming peer acknowledges."""
        # 1. Outgoing warden attempts self-ack -> 400 Bad Request
        chief_headers = self._login("m22_chief_warden")
        bad_resp = self.client.post(
            f"/api/v1/wardens/shift-handovers/{self.handover_id}/ack",
            json={"acknowledgement_remarks": "Self acknowledging"},
            headers=chief_headers
        )
        self.assertEqual(bad_resp.status_code, 400)
        self.assertIn("cannot acknowledge their own handover", bad_resp.json()["detail"])

        # 2. Peer oncoming warden acknowledges
        peer_headers = self._login("m22_peer_warden")
        ack_resp = self.client.post(
            f"/api/v1/wardens/shift-handovers/{self.handover_id}/ack",
            json={"acknowledgement_remarks": "Received evening shift command smoothly."},
            headers=peer_headers
        )
        self.assertEqual(ack_resp.status_code, 200)
        ack_data = ack_resp.json()
        self.assertEqual(ack_data["status"], "Acknowledged")
        self.assertIsNotNone(ack_data["acknowledged_at"])
        self.assertEqual(ack_data["incoming_warden_name"], "m22_peer_warden")

    def test_04_room_inspection_logging_and_filtering(self):
        """Warden records physical room inspection with cleanliness rating and contraband notes."""
        headers = self._login("m22_asst_warden")
        today_str = date.today().isoformat()
        payload = {
            "room_id": self.room_id,
            "hostel_id": self.hostel_id,
            "inspection_date": today_str,
            "cleanliness_score": 4,
            "safety_compliance_score": 5,
            "unauthorized_items_found": "None",
            "maintenance_issues_noted": "Minor paint peel on north wall",
            "action_required": "Report to maintenance staff",
            "status": "Completed"
        }
        resp = self.client.post("/api/v1/wardens/room-inspections", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.__class__.inspection_id = data["id"]
        self.assertTrue(data["inspection_number"].startswith("INSP-"))
        self.assertEqual(data["cleanliness_score"], 4)
        self.assertEqual(data["room_number"], "101")

        # List inspections
        list_resp = self.client.get(f"/api/v1/wardens/room-inspections?room_id={self.room_id}", headers=headers)
        self.assertEqual(list_resp.status_code, 200)
        self.assertGreaterEqual(len(list_resp.json()), 1)

    def test_05_roll_call_attendance_with_session_and_geo(self):
        """Mark student attendance with roll-call session and geo-verification coordinates."""
        headers = self._login("m22_asst_warden")
        today_str = date.today().isoformat()
        payload = {
            "student_id": self.student_id,
            "date": today_str,
            "status": "Present",
            "session": "Night Roll-Call",
            "verification_method": "geo",
            "geo_lat": 12.9716,
            "geo_lng": 77.5946,
            "remarks": "Verified in room at 21:15"
        }
        resp = self.client.post("/api/v1/attendance", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["status"], "Present")
        self.assertEqual(data["session"], "Night Roll-Call")
        self.assertEqual(data["verification_method"], "geo")

    def test_06_unexcused_absent_parent_alerts_dispatch(self):
        """Verify automated SMS/Notification alerts dispatch to parents when students are marked Absent."""
        # 1. Correct attendance to Absent for test
        headers = self._login("m22_asst_warden")
        today_str = date.today().isoformat()

        # Find the attendance record id
        conn = sqlite3.connect(self.db_path)
        att_row = conn.execute("SELECT id FROM attendance WHERE student_id = ? AND date = ?;", (self.student_id, today_str)).fetchone()
        conn.close()

        correct_resp = self.client.put(
            f"/api/v1/attendance/{att_row[0]}",
            json={"new_status": "Absent", "reason": "Student not present during evening roll call"},
            headers=headers
        )
        self.assertEqual(correct_resp.status_code, 200)

        # 2. Trigger parent alerts
        alert_payload = {
            "date": today_str,
            "session": "Night Roll-Call",
            "hostel_id": self.hostel_id
        }
        alert_resp = self.client.post("/api/v1/wardens/trigger-parent-alerts", json=alert_payload, headers=headers)
        self.assertEqual(alert_resp.status_code, 200)
        alert_data = alert_resp.json()
        self.assertGreaterEqual(alert_data["total_absentees_identified"], 1)
        self.assertGreaterEqual(alert_data["alerts_dispatched"], 1)
        self.assertIn(self.student_id, alert_data["dispatched_student_ids"])

    def test_07_leave_application_and_parent_consent_workflow(self):
        """Multi-tier leave application: Student submits -> Parent approves consent -> Warden approves."""
        # 1. Student submits leave application
        stu_headers = self._login("m22_student")
        start_date = (date.today() + timedelta(days=1)).isoformat()
        end_date = (date.today() + timedelta(days=3)).isoformat()
        leave_payload = {
            "leave_type": "Home Leave",
            "start_date": start_date,
            "end_date": end_date,
            "departure_time": "09:00",
            "expected_return_time": "20:00",
            "reason": "Family function at home town",
            "destination": "Bangalore Central",
            "emergency_contact": "9876543210",
            "guardian_contact": "9876543211",
            "is_draft": False
        }
        leave_resp = self.client.post("/api/v1/leave", json=leave_payload, headers=stu_headers)
        self.assertEqual(leave_resp.status_code, 201)
        leave_data = leave_resp.json()
        self.__class__.leave_id = leave_data["id"]
        self.assertEqual(leave_data["status"], "Submitted")

        # 2. Parent grants consent
        parent_headers = self._login("m22_parent")
        consent_resp = self.client.post(
            f"/api/v1/leave/{self.leave_id}/parent-consent",
            json={"consent_decision": "Approved", "remarks": "Confirmed with student, permission granted."},
            headers=parent_headers
        )
        self.assertEqual(consent_resp.status_code, 200)
        consent_data = consent_resp.json()
        self.assertEqual(consent_data["parent_consent_status"], "Parent_Approved")

        # 3. Warden gives final approval
        warden_headers = self._login("m22_chief_warden")
        appr_resp = self.client.post(
            f"/api/v1/leave/{self.leave_id}/approve",
            json={"remarks": "Parent consent verified. Leave approved."},
            headers=warden_headers
        )
        self.assertEqual(appr_resp.status_code, 200)
        appr_data = appr_resp.json()
        self.assertEqual(appr_data["status"], "Approved")
        self.assertIsNotNone(appr_data["outpass"])
        self.__class__.outpass_ref = appr_data["outpass"]["outpass_number"]

    def test_08_outpass_gate_exit_and_curfew_violation_auto_infraction(self):
        """Security guard records gate exit and gate return with overdue curfew auto-infraction."""
        guard_headers = self._login("m22_guard")

        # 1. Gate Exit
        exit_resp = self.client.post(
            f"/api/v1/outpasses/{self.outpass_ref}/verify-exit",
            json={"remarks": "Student exited campus through Gate 1"},
            headers=guard_headers
        )
        self.assertEqual(exit_resp.status_code, 200)

        # 2. Simulate overdue return by setting expected_return_time to past time
        past_time = (datetime.now() - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")
        conn = sqlite3.connect(self.db_path)
        conn.execute("UPDATE outpasses SET expected_return_time = ? WHERE outpass_number = ?;", (past_time, self.outpass_ref))
        conn.commit()
        conn.close()

        # 3. Gate Return (Past Curfew)
        return_resp = self.client.post(
            f"/api/v1/outpasses/{self.outpass_ref}/verify-return",
            json={"remarks": "Student returned 2 hours past designated curfew."},
            headers=guard_headers
        )
        self.assertEqual(return_resp.status_code, 200)
        return_data = return_resp.json()
        outpass = return_data["outpass"]
        self.assertEqual(outpass["status"], "Returned")
        self.assertTrue(outpass["is_curfew_violation"])

        # 4. Verify automated Curfew Breach incident was logged in disciplinary_incidents
        conn = sqlite3.connect(self.db_path)
        inc_row = conn.execute("SELECT id, incident_number, category, status FROM disciplinary_incidents WHERE student_id = ? AND category = 'Curfew Breach';", (self.student_id,)).fetchone()
        conn.close()
        self.assertIsNotNone(inc_row)
        self.assertEqual(inc_row[2], "Curfew Breach")
        self.assertEqual(inc_row[3], "Reported")

    def test_09_disciplinary_incident_reporting_and_investigation(self):
        """Warden reports disciplinary misconduct incident and schedules hearing."""
        headers = self._login("m22_asst_warden")
        today_str = date.today().isoformat()
        payload = {
            "student_id": self.student_id,
            "category": "Noise",
            "severity": "Medium",
            "title": "Loud Music During Silent Study Hours",
            "description": "Student was operating high-power acoustic speakers post-22:00 in Room 101 despite verbal warnings.",
            "incident_date": today_str,
            "incident_time": "22:30",
            "location": "Room 101, Cauvery Hall",
            "witness_statements": "Floor representative and neighboring students complained of severe disturbance.",
            "evidence_urls": "https://hms.internal/evidence/inc_101.jpg"
        }
        resp = self.client.post("/api/v1/discipline/incidents", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.__class__.incident_id = data["id"]
        self.assertTrue(data["incident_number"].startswith("INC-"))
        self.assertEqual(data["status"], "Reported")

        # Update findings & schedule hearing
        update_payload = {
            "status": "Hearing_Scheduled",
            "investigating_officer_id": self.chief_warden_id,
            "findings": "Student admitted playing music but claimed studying for cultural fest."
        }
        upd_resp = self.client.put(f"/api/v1/discipline/incidents/{self.incident_id}", json=update_payload, headers=headers)
        self.assertEqual(upd_resp.status_code, 200)
        self.assertEqual(upd_resp.json()["status"], "Hearing_Scheduled")

    def test_10_disciplinary_action_sanction_issuance(self):
        """Issue formal disciplinary sanction (Monetary Fine) against student."""
        headers = self._login("m22_asst_warden")
        today_str = date.today().isoformat()
        payload = {
            "incident_id": self.incident_id,
            "student_id": self.student_id,
            "action_type": "Monetary Fine",
            "description": "Fine of Rs 500 imposed for repeated disturbance during quiet hours.",
            "fine_amount_paise": 50000,
            "hearing_date": today_str,
            "defense_statement": "Student expressed regret and pledged not to repeat."
        }
        resp = self.client.post("/api/v1/discipline/actions", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.__class__.action_id = data["id"]
        self.assertTrue(data["action_number"].startswith("DISC-"))
        self.assertEqual(data["fine_amount_inr"], 500.0)
        self.assertEqual(data["status"], "Active")
        self.assertEqual(data["appeal_status"], "None")

    def test_11_disciplinary_appeal_submission(self):
        """Student lodges appeal against disciplinary action."""
        headers = self._login("m22_student")
        payload = {
            "appeal_reason": "I apologize for the disturbance. As a first-time unintentional infraction, I request waiver of the monetary fine."
        }
        resp = self.client.post(f"/api/v1/discipline/actions/{self.action_id}/appeal", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["appeal_status"], "Appealed")
        self.assertEqual(data["appeal_reason"], payload["appeal_reason"])

    def test_12_maker_checker_sod_blocks_issuing_officer_from_ruling_on_appeal(self):
        """Poka-Yoke SoD: The officer who issued the disciplinary action CANNOT decide on its appeal."""
        # m22_asst_warden issued the action in test_10
        issuer_headers = self._login("m22_asst_warden")
        payload = {
            "appeal_decision": "Upheld",
            "appeal_remarks": "Self-justification attempt"
        }
        resp = self.client.post(f"/api/v1/discipline/actions/{self.action_id}/appeal-decision", json=payload, headers=issuer_headers)
        self.assertEqual(resp.status_code, 403)
        self.assertIn("Separation of Duties violation (SOD_DISCIPLINE_HEARING_APPEAL)", resp.json()["detail"])

    def test_13_independent_officer_resolves_appeal(self):
        """Independent authority (Chief Warden) rules on the appeal and modifies/overturns."""
        chief_headers = self._login("m22_chief_warden")
        payload = {
            "appeal_decision": "Overturned",
            "appeal_remarks": "First-time offense; written warning substituted and monetary fine waived."
        }
        resp = self.client.post(f"/api/v1/discipline/actions/{self.action_id}/appeal-decision", json=payload, headers=chief_headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["appeal_status"], "Overturned")
        self.assertEqual(data["status"], "Overturned")
        self.assertEqual(data["appeal_reviewed_by_name"], "m22_chief_warden")

    def test_14_student_welfare_counseling_record(self):
        """Warden records confidential student welfare and counseling check."""
        headers = self._login("m22_asst_warden")
        payload = {
            "student_id": self.student_id,
            "category": "Adjustment/Homesick",
            "summary": "First-year adjustment support and homesickness check-in",
            "detailed_notes": "Student feeling homesick after leaving home town. Discussed hostel activities and assigned peer mentor.",
            "follow_up_date": (date.today() + timedelta(days=7)).isoformat(),
            "referral_to": "Counselor",
            "confidentiality_level": "Confidential",
            "status": "In_Progress"
        }
        resp = self.client.post("/api/v1/welfare/records", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.__class__.welfare_id = data["id"]
        self.assertTrue(data["record_number"].startswith("WLF-"))
        self.assertEqual(data["category"], "Adjustment/Homesick")
        self.assertEqual(data["referral_to"], "Counselor")

        # Update welfare progress
        upd_resp = self.client.put(
            f"/api/v1/welfare/records/{self.welfare_id}",
            json={"status": "Resolved", "detailed_notes": "Follow-up completed: student settled in well with peer mentor."},
            headers=headers
        )
        self.assertEqual(upd_resp.status_code, 200)
        self.assertEqual(upd_resp.json()["status"], "Resolved")

    def test_15_anti_ragging_whistleblower_anonymous_complaint(self):
        """Anonymous whistleblower lodges anti-ragging complaint with secret tracking token."""
        payload = {
            "is_anonymous": True,
            "accused_description": "Senior students from 3rd floor Block B",
            "incident_date": date.today().isoformat(),
            "incident_location": "Hostel Common Room Corridor",
            "details": "Seniors demanding junior students perform embarrassing acts after 23:00.",
            "severity": "Critical",
            "evidence_urls": "https://hms.internal/evidence/corridor_clip.mp4"
        }
        resp = self.client.post("/api/v1/welfare/anti-ragging", json=payload)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.__class__.ragging_case_id = data["id"]
        self.assertTrue(data["case_number"].startswith("RAG-"))
        self.assertTrue(data["is_anonymous"])
        self.assertIsNotNone(data["anonymous_token"])
        self.assertEqual(data["complainant_name"], "[ANONYMOUS WHISTLEBLOWER]")
        self.assertIsNone(data["complainant_student_id"])
        self.assertTrue(data["escalated_to_director"])
        self.__class__.anon_token = data["anonymous_token"]

    def test_16_anti_ragging_investigation_and_committee_escalation(self):
        """Grievance Officer and Anti-Ragging Committee investigate and take enforcement action."""
        headers = self._login("m22_grievance")
        payload = {
            "status": "Action_Enforced",
            "assigned_committee_head_id": self.chief_warden_id,
            "findings_report": "CCTV surveillance confirmed corridor gathering. Three senior students identified and questioned.",
            "action_taken_summary": "Suspended accused students from hostel for 1 semester; zero-tolerance policy enforced."
        }
        resp = self.client.post(f"/api/v1/welfare/anti-ragging/{self.ragging_case_id}/investigate", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "Action_Enforced")
        self.assertIsNotNone(data["closed_at"])
        self.assertIn("Suspended accused students", data["action_taken_summary"])

    def test_17_negative_authorization_and_cross_student_isolation(self):
        """Verify unauthenticated calls are blocked and student cannot read confidential records of others."""
        # 1. Unauthenticated call blocked
        unauth_resp = self.client.post("/api/v1/wardens/shift-handovers", json={})
        self.assertEqual(unauth_resp.status_code, 401)

        # 2. Student cannot access other students' disciplinary incidents
        stu_headers = self._login("m22_student")
        inc_resp = self.client.get("/api/v1/discipline/incidents", headers=stu_headers)
        self.assertEqual(inc_resp.status_code, 200)
        # Verify all returned incidents belong to this student
        for inc in inc_resp.json():
            self.assertEqual(inc["student_id"], self.student_id)


if __name__ == "__main__":
    unittest.main()
