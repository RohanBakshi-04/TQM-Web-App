"""Test Suite for Milestone 4.1: Security, Surveillance, Medical & Emergency Management.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Perimeter & Health Records
"""

import os
import shutil
import tempfile
import unittest
from datetime import datetime
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.services.auth_service import hash_password


class TestMilestone41SecurityMedicalEmergency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m41_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m41_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = get_db_connection()
        initialize_database(conn)
        conn.close()

        cls.client = TestClient(app)
        cls.password = "M41SecurePass123!"
        hashed = hash_password(cls.password)

        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Insert test users
            cursor.execute("""
                INSERT OR IGNORE INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
                VALUES
                    (411, 'm41_guard', 'm41_guard@hms.edu', ?, 'salt411', 'Balwant', 'Singh', '9876543211', 1, 'Active'),
                    (412, 'm41_supervisor', 'm41_supervisor@hms.edu', ?, 'salt412', 'Inspector', 'Verma', '9876543212', 1, 'Active'),
                    (413, 'm41_doctor', 'm41_doctor@hms.edu', ?, 'salt413', 'Ananya', 'Sen', '9876543213', 1, 'Active'),
                    (414, 'm41_student', 'm41_student@hms.edu', ?, 'salt414', 'Rohan', 'Verma', '9876543214', 1, 'Active');
            """, (hashed, hashed, hashed, hashed))

            # Assign roles
            guard_role = cursor.execute("SELECT id FROM roles WHERE name = 'security_guard'").fetchone()[0]
            sup_role = cursor.execute("SELECT id FROM roles WHERE name = 'security_supervisor'").fetchone()[0]
            doc_role = cursor.execute("SELECT id FROM roles WHERE name = 'medical_officer'").fetchone()[0]
            stu_role = cursor.execute("SELECT id FROM roles WHERE name = 'student'").fetchone()[0]

            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (411, ?)", (guard_role,))
            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (412, ?)", (sup_role,))
            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (413, ?)", (doc_role,))
            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (414, ?)", (stu_role,))

            # Insert hostel and student
            cursor.execute("""
                INSERT OR IGNORE INTO hostels (id, name, code, hostel_type, address, is_active)
                VALUES (1, 'Vindhya Boys Hostel', 'VBH', 'Boys', 'North Campus', 1);
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO students (
                    id, user_id, student_id, first_name, last_name, email,
                    phone, gender, branch, academic_year, admission_date, status
                ) VALUES (
                    95, 414, 'ENR-M41-095', 'Rohan', 'Verma', 'm41_student@hms.edu',
                    '9876543214', 'Male', 'Computer Science', '2026', '2026-08-01', 'Active'
                );
            """)
            conn.commit()

        cls.guard_token = cls._login("m41_guard@hms.edu")
        cls.sup_token = cls._login("m41_supervisor@hms.edu")
        cls.doc_token = cls._login("m41_doctor@hms.edu")
        cls.student_token = cls._login("m41_student@hms.edu")

    @classmethod
    def _login(cls, email: str) -> str:
        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": email, "password": cls.password})
        assert res.status_code == 200, f"Login failed for {email}: {res.text}"
        return res.json()["access_token"]

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        if os.path.exists(cls.temp_dir):
            shutil.rmtree(cls.temp_dir, ignore_errors=True)

    # =========================================================================
    # TEST 1: Gate In/Out Access Control & Session Lifecycle
    # =========================================================================
    def test_01_gate_entry_and_exit(self):
        """Test gate vehicle/delivery entry and exit recording."""
        headers = {"Authorization": f"Bearer {self.guard_token}"}
        payload = {
            "entry_type": "Delivery",
            "driver_or_person_name": "Ramesh Swiggy",
            "contact_phone": "9811122233",
            "vehicle_number": "DL-01-AB-1234",
            "company_or_agency": "Swiggy Food",
            "purpose": "Meal delivery to Block B",
            "destination_hostel_id": 1,
            "gate_number": "North Gate 1",
            "remarks": "Order packet verified"
        }
        res = self.client.post("/api/v1/security/gate-entries", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        entry_id = data["id"]
        self.assertTrue(data["entry_number"].startswith("GATE-"))
        self.assertEqual(data["status"], "Inside")

        # Query list
        res_list = self.client.get("/api/v1/security/gate-entries?status=Inside", headers=headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertTrue(any(e["id"] == entry_id for e in res_list.json()))

        # Gate Exit
        exit_payload = {"remarks": "Exited cleanly after delivery"}
        res_exit = self.client.post(f"/api/v1/security/gate-entries/{entry_id}/exit", json=exit_payload, headers=headers)
        self.assertEqual(res_exit.status_code, 200, res_exit.text)
        self.assertEqual(res_exit.json()["status"], "Exited")
        self.assertIsNotNone(res_exit.json()["exit_time"])

    # =========================================================================
    # TEST 2: Visitor Blacklist Enforcement
    # =========================================================================
    def test_02_visitor_blacklist_blocking(self):
        """Test blacklisting a persona and verifying gate entry denial."""
        headers_sup = {"Authorization": f"Bearer {self.sup_token}"}
        bl_payload = {
            "visitor_name": "Suspicious Vendor X",
            "phone": "9999900000",
            "id_proof_number": "AADH-9988-7766",
            "reason_for_ban": "Previous trespassing and unauthorized photography"
        }
        res_bl = self.client.post("/api/v1/security/blacklist", json=bl_payload, headers=headers_sup)
        self.assertEqual(res_bl.status_code, 201, res_bl.text)

        # Attempt gate entry with banned phone
        headers_guard = {"Authorization": f"Bearer {self.guard_token}"}
        entry_payload = {
            "entry_type": "Visitor",
            "driver_or_person_name": "Suspicious Vendor X",
            "contact_phone": "9999900000",
            "purpose": "Campus visit",
            "gate_number": "Main Gate"
        }
        res_denied = self.client.post("/api/v1/security/gate-entries", json=entry_payload, headers=headers_guard)
        self.assertEqual(res_denied.status_code, 403)
        self.assertIn("Entry Denied", res_denied.json()["detail"])

    # =========================================================================
    # TEST 3: Security Incident Reporting & SoD Maker-Checker
    # =========================================================================
    def test_03_security_incident_reporting_and_sod(self):
        """Test incident reporting and Maker-Checker SoD on Critical incidents."""
        headers_guard = {"Authorization": f"Bearer {self.guard_token}"}
        inc_payload = {
            "incident_category": "Theft",
            "title": "Bicycle theft from stand",
            "description": "Geared bicycle reported missing from hostel bicycle stand",
            "location_hostel_id": 1,
            "specific_location": "Bicycle Stand C",
            "incident_time": datetime.now().isoformat(),
            "severity": "Critical"
        }
        res_inc = self.client.post("/api/v1/security/incidents", json=inc_payload, headers=headers_guard)
        self.assertEqual(res_inc.status_code, 201, res_inc.text)
        inc_id = res_inc.json()["id"]

        # SoD Enforcement: Guard who reported cannot self-resolve Critical incident
        action_payload = {
            "action": "Resolve",
            "findings": "Found behind mess",
            "corrective_action": "Returned to owner"
        }
        res_fail = self.client.post(f"/api/v1/security/incidents/{inc_id}/action", json=action_payload, headers=headers_guard)
        self.assertEqual(res_fail.status_code, 403)
        self.assertIn("SoD Violation", res_fail.json()["detail"])

        # Independent Supervisor resolves it
        headers_sup = {"Authorization": f"Bearer {self.sup_token}"}
        res_ok = self.client.post(f"/api/v1/security/incidents/{inc_id}/action", json=action_payload, headers=headers_sup)
        self.assertEqual(res_ok.status_code, 200, res_ok.text)
        self.assertEqual(res_ok.json()["status"], "Resolved")

    # =========================================================================
    # TEST 4: Night Patrol Checkpoint Verification
    # =========================================================================
    def test_04_night_patrol_logging(self):
        """Test guard night patrol checkpoint scan."""
        headers = {"Authorization": f"Bearer {self.guard_token}"}
        payload = {
            "patrol_date": "2026-11-14",
            "shift": "Night_1",
            "route_name": "Perimeter Outer Wall",
            "checkpoint_name": "Checkpoint Alpha (Generator Yard)",
            "status": "Normal",
            "observations": "Padlocks secured, generator quiet"
        }
        res = self.client.post("/api/v1/security/patrols", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        self.assertEqual(res.json()["status"], "Normal")

        # Query patrol logs
        res_list = self.client.get("/api/v1/security/patrols?shift=Night_1", headers=headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertGreaterEqual(len(res_list.json()), 1)

    # =========================================================================
    # TEST 5: Student Medical Profile Management
    # =========================================================================
    def test_05_student_medical_profile(self):
        """Test creating and reading student medical profile."""
        headers_doc = {"Authorization": f"Bearer {self.doc_token}"}
        payload = {
            "student_id": 95,
            "blood_group": "B+",
            "known_allergies": "Penicillin, Peanuts",
            "chronic_conditions": "Mild Asthma",
            "emergency_contact_name": "Suresh Verma (Father)",
            "emergency_contact_phone": "9876500001",
            "current_medications": "Inhaler PRN",
            "dietary_restrictions": "Vegetarian",
            "insurance_policy_no": "STAR-HLTH-2026-99"
        }
        res = self.client.post("/api/v1/medical/profiles", json=payload, headers=headers_doc)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["blood_group"], "B+")

        # Fetch profile
        res_get = self.client.get("/api/v1/medical/profiles/95", headers=headers_doc)
        self.assertEqual(res_get.status_code, 200)
        self.assertEqual(res_get.json()["known_allergies"], "Penicillin, Peanuts")

    # =========================================================================
    # TEST 6: Clinic OPD Consultation & Medicine Dispensation
    # =========================================================================
    def test_06_clinic_opd_visit_and_dispensations(self):
        """Test recording OPD consultation and medicine dispensation."""
        headers = {"Authorization": f"Bearer {self.doc_token}"}
        payload = {
            "student_id": 95,
            "visit_date": "2026-11-14",
            "vitals_bp": "120/80",
            "vitals_pulse": 76,
            "vitals_temp_f": 101.2,
            "vitals_spo2": 98,
            "symptoms": "High fever, sore throat, severe fatigue",
            "diagnosis": "Acute Pharyngitis / Viral Fever",
            "prescription": "Paracetamol 650mg TDS x 3 days, Azithromycin 500mg OD x 3 days",
            "doctor_notes": "Advised bed rest for 3 days and plenty of oral fluids",
            "requires_bed_rest": True,
            "bed_rest_days": 3,
            "follow_up_date": "2026-11-17",
            "dispensations": [
                {
                    "medicine_name": "Paracetamol 650mg",
                    "dosage": "1 tablet TDS",
                    "quantity_dispensed": 10,
                    "batch_number": "PCM-2026-11",
                    "expiry_date": "2028-05-31"
                },
                {
                    "medicine_name": "Azithromycin 500mg",
                    "dosage": "1 tablet OD",
                    "quantity_dispensed": 3,
                    "batch_number": "AZI-2026-09",
                    "expiry_date": "2027-12-31"
                }
            ]
        }
        res = self.client.post("/api/v1/medical/opd-visits", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        visit_id = data["id"]
        self.assertTrue(data["visit_number"].startswith("OPD-"))
        self.assertEqual(len(data["dispensations"]), 2)

        # Retrieve visit details
        res_get = self.client.get(f"/api/v1/medical/opd-visits/{visit_id}", headers=headers)
        self.assertEqual(res_get.status_code, 200)
        self.assertEqual(res_get.json()["diagnosis"], "Acute Pharyngitis / Viral Fever")
        self.assertEqual(len(res_get.json()["dispensations"]), 2)

        # Store visit_id for next test
        self.__class__.test_opd_visit_id = visit_id

    # =========================================================================
    # TEST 7: Official Sick Leave Medical Certificate
    # =========================================================================
    def test_07_issue_sick_leave_certificate(self):
        """Test issuance of medical certificate for student leave justification."""
        headers = {"Authorization": f"Bearer {self.doc_token}"}
        payload = {
            "opd_visit_id": self.__class__.test_opd_visit_id,
            "student_id": 95,
            "recommended_start_date": "2026-11-14",
            "recommended_end_date": "2026-11-17",
            "diagnosis_summary": "Acute viral infection requiring 3 days complete bed rest",
            "hospital_admit": False
        }
        res = self.client.post("/api/v1/medical/certificates", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201, res.text)
        cert_data = res.json()
        self.assertTrue(cert_data["certificate_number"].startswith("MEDCERT-"))
        self.assertEqual(cert_data["status"], "Issued")

        # List certificates
        res_list = self.client.get("/api/v1/medical/certificates?student_id=95", headers=headers)
        self.assertEqual(res_list.status_code, 200)
        self.assertTrue(any(c["certificate_number"] == cert_data["certificate_number"] for c in res_list.json()))

    # =========================================================================
    # TEST 8: Emergency SOS Panic Alarm Trigger & Dispatch
    # =========================================================================
    def test_08_emergency_sos_lifecycle(self):
        """Test triggering emergency SOS and responding to it."""
        headers_student = {"Authorization": f"Bearer {self.student_token}"}
        sos_payload = {
            "alarm_type": "Medical_Emergency",
            "location_hostel_id": 1,
            "specific_location": "Room 304, 3rd Floor East Wing",
            "details": "Student experiencing acute respiratory distress and severe wheezing"
        }
        res_sos = self.client.post("/api/v1/security/emergency/sos", json=sos_payload, headers=headers_student)
        self.assertEqual(res_sos.status_code, 201, res_sos.text)
        sos_data = res_sos.json()
        alarm_id = sos_data["id"]
        self.assertEqual(sos_data["status"], "Active")

        # Dispatch Security / Medical Response Team
        headers_sup = {"Authorization": f"Bearer {self.sup_token}"}
        dispatch_payload = {
            "action": "Dispatch",
            "response_notes": "First Aid Responder and Campus Ambulance dispatched to Room 304"
        }
        res_disp = self.client.post(f"/api/v1/security/emergency/sos/{alarm_id}/action", json=dispatch_payload, headers=headers_sup)
        self.assertEqual(res_disp.status_code, 200)
        self.assertEqual(res_disp.json()["status"], "Dispatched")

        # Resolve Alarm
        resolve_payload = {
            "action": "Resolve",
            "response_notes": "Patient stabilized with bronchodilator by Dr. Sen and moved to clinic"
        }
        res_res = self.client.post(f"/api/v1/security/emergency/sos/{alarm_id}/action", json=resolve_payload, headers=headers_sup)
        self.assertEqual(res_res.status_code, 200)
        self.assertEqual(res_res.json()["status"], "Resolved")
        self.assertIsNotNone(res_res.json()["resolved_at"])

    # =========================================================================
    # TEST 9: Campus Emergency Broadcast Alerts
    # =========================================================================
    def test_09_emergency_broadcast_issuance(self):
        """Test issuing emergency broadcast alert to campus residents."""
        headers_sup = {"Authorization": f"Bearer {self.sup_token}"}
        payload = {
            "title": "Severe Thunderstorm & Power Backup Warning",
            "message": "High wind and thunderstorm alert for North Campus. Residents are advised to stay indoors.",
            "severity": "Critical",
            "target_scope": "Campus_Wide",
            "broadcast_channels": "In-App,Web-Push,SMS"
        }
        res = self.client.post("/api/v1/security/emergency/broadcasts", json=payload, headers=headers_sup)
        self.assertEqual(res.status_code, 201, res.text)
        brd_data = res.json()
        self.assertTrue(brd_data["broadcast_code"].startswith("BRD-"))
        self.assertTrue(brd_data["is_active"])

        # Query active broadcasts
        res_list = self.client.get("/api/v1/security/emergency/broadcasts?is_active=true", headers=headers_sup)
        self.assertEqual(res_list.status_code, 200)
        self.assertTrue(any(b["broadcast_code"] == brd_data["broadcast_code"] for b in res_list.json()))


if __name__ == "__main__":
    unittest.main()
