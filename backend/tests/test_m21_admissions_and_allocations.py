"""Automated Test Suite for M2.1 Admissions, Room Allocation & Student Records.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Operations, Strict Maker-Checker SoD, Sub-10ms Queries
Milestone: M2.1 - Admissions, Room Allocation & Student Records
Stakeholders: Admission Officer (Role #10), Hostel Clerk (Role #17), Room Allotment Officer (Role #45), Student Resident (Role #5)
"""

import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import date, datetime

from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from backend.app.services.security import hash_password


class TestM21AdmissionsAndAllocations(unittest.TestCase):
    """Rigorous verification suite for M2.1 Admissions, Allocations & Student Records."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m21_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m21_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        initialize_database(conn, seed=True)

        cursor = conn.cursor()
        pwd_hash = hash_password("Password123!")

        # 1. Room Allotment Officer user
        cursor.execute("""
            INSERT OR IGNORE INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (103, 'allotment', 'allotment@univ.edu', ?, '', 'Vikram', 'Mehta', '9800000045', 1, 'Active');
        """, (pwd_hash,))
        r_allot = cursor.execute("SELECT id FROM roles WHERE name = 'hostel_allotment_officer';").fetchone()
        if r_allot:
            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (103, ?);", (r_allot[0],))

        conn.commit()
        conn.close()

        cls.client = TestClient(app)

        # Helper to generate JWT token header
        def get_auth_header(username: str) -> dict:
            resp = cls.client.post("/api/v1/auth/login", json={
                "username_or_email": username,
                "password": "Password123!"
            })
            assert resp.status_code == 200, f"Login failed for {username}: {resp.text}"
            token = resp.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}

        cls.admin_headers = get_auth_header("superadmin")
        cls.adm_officer_headers = get_auth_header("admission")
        cls.clerk_headers = get_auth_header("clerk")
        cls.allotment_headers = get_auth_header("allotment")
        cls.student_headers = get_auth_header("rohan")

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        if os.path.exists(cls.temp_dir):
            shutil.rmtree(cls.temp_dir, ignore_errors=True)

    # =========================================================================
    # TEST SUITE: ADMISSIONS PIPELINE & WORKFLOW
    # =========================================================================

    def test_01_create_admission_application(self):
        """Test submitting a new student admission application."""
        payload = {
            "applicant_name": "Aarav Sharma",
            "email": "aarav.sharma@example.edu",
            "phone": "9876543210",
            "gender": "Male",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "category": "General",
            "merit_score": 92.5,
            "preferred_hostel_id": 1,
            "preferred_room_type": "Double",
            "guardian_name": "Ramesh Sharma",
            "guardian_phone": "9876543200",
            "permanent_address": "42 MG Road, New Delhi",
            "remarks": "Seeking hostel accommodation for 1st Year B.Tech"
        }
        resp = self.client.post("/api/v1/admissions", json=payload)
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertIn("APP-", data["application_number"])
        self.assertEqual(data["applicant_name"], "Aarav Sharma")
        self.assertEqual(data["application_status"], "Submitted")
        self.assertEqual(data["verification_status"], "Pending")
        self.assertEqual(data["decision_status"], "Pending")
        self.__class__.app_id = data["id"]
        self.__class__.app_email = data["email"]

    def test_02_duplicate_application_prevention(self):
        """Test duplicate active application prevention for the same email in current year."""
        payload = {
            "applicant_name": "Aarav Sharma Duplicate",
            "email": self.__class__.app_email,
            "phone": "9876543210",
            "gender": "Male",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "category": "General",
            "merit_score": 92.5
        }
        resp = self.client.post("/api/v1/admissions", json=payload)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("already exists", resp.json()["detail"])

    def test_03_list_and_filter_admissions(self):
        """Test listing and filtering admission applications."""
        resp = self.client.get(
            "/api/v1/admissions",
            params={"academic_year": "2026-2027", "search": "Aarav"},
            headers=self.adm_officer_headers
        )
        self.assertEqual(resp.status_code, 200)
        items = resp.json()
        self.assertGreaterEqual(len(items), 1)
        self.assertEqual(items[0]["applicant_name"], "Aarav Sharma")

    def test_04_verify_admission_application_by_clerk(self):
        """Test Hostel Clerk document verification (Maker step)."""
        app_id = self.__class__.app_id
        payload = {
            "verification_status": "Verified",
            "verification_notes": "Identity Aadhaar, 12th marksheet, and medical fitness certificate verified."
        }
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/verify",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["verification_status"], "Verified")
        self.assertEqual(data["application_status"], "Under_Review")
        self.assertIsNotNone(data["verified_by"])

    def test_05_maker_checker_sod_enforcement(self):
        """Test Maker-Checker SoD: Clerk who verified cannot render final approval."""
        app_id = self.__class__.app_id
        # Clerk (user 102) who verified attempts to approve
        payload = {
            "decision_status": "Approved",
            "remarks": "Self-approving my verified application"
        }
        # First ensure clerk lacks permission or if clerk attempts, SoD triggers
        # Even if superadmin or someone verified, let's test clerk being blocked
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/decision",
            json=payload,
            headers=self.clerk_headers
        )
        # Clerk doesn't have admission:approve role -> 403 Forbidden
        self.assertEqual(resp.status_code, 403)

        # Now test SoD rule: Have Admission Officer (user 101) verify an app, then attempt to approve it
        # Submit a second application for Maker-Checker self-approval test
        resp_sub = self.client.post("/api/v1/admissions", json={
            "applicant_name": "Rohan Verma",
            "email": "rohan.verma@example.edu",
            "phone": "9811223344",
            "gender": "Male",
            "branch": "Electrical",
            "academic_year": "2026-2027",
            "category": "OBC",
            "merit_score": 88.0
        })
        self.assertEqual(resp_sub.status_code, 201)
        rohan_id = resp_sub.json()["id"]

        # Admission Officer verifies rohan_id
        resp_ver = self.client.post(
            f"/api/v1/admissions/{rohan_id}/verify",
            json={"verification_status": "Verified", "verification_notes": "Verified by admission officer"},
            headers=self.adm_officer_headers
        )
        self.assertEqual(resp_ver.status_code, 200)

        # Now Admission Officer (same user 101) attempts to approve rohan_id -> Maker-Checker SoD violation!
        resp_sod = self.client.post(
            f"/api/v1/admissions/{rohan_id}/decision",
            json={"decision_status": "Approved", "remarks": "Approving own verified application"},
            headers=self.adm_officer_headers
        )
        self.assertEqual(resp_sod.status_code, 400)
        self.assertIn("Separation of Duties", resp_sod.json()["detail"])

    def test_06_approve_admission_application_by_admission_officer(self):
        """Test Admission Officer approving application verified by Clerk (Maker-Checker compliant)."""
        app_id = self.__class__.app_id
        # app_id was verified by Clerk (user 102). Decided by Admission Officer (user 101).
        payload = {
            "decision_status": "Approved",
            "remarks": "Candidate meets General category cutoff (Merit Score: 92.5). Approved."
        }
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/decision",
            json=payload,
            headers=self.adm_officer_headers
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["decision_status"], "Approved")
        self.assertEqual(data["application_status"], "Approved")
        self.assertIsNotNone(data["decision_by"])

    def test_07_generate_offer_letter(self):
        """Test generating official admission offer letter."""
        app_id = self.__class__.app_id
        payload = {
            "valid_days": 10,
            "instructions": "Accept offer and pay semester hostel fee within 10 days."
        }
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/offer",
            json=payload,
            headers=self.adm_officer_headers
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["decision_status"], "Approved")
        self.assertIsNotNone(data["offer_letter_code"])
        self.assertIn("OFFER-", data["offer_letter_code"])
        self.__class__.offer_code = data["offer_letter_code"]

    def test_08_accept_admission_offer(self):
        """Test candidate accepting admission offer using token code."""
        payload = {
            "offer_letter_code": self.__class__.offer_code,
            "applicant_email": self.__class__.app_email
        }
        resp = self.client.post("/api/v1/admissions/accept-offer", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["decision_status"], "Approved")
        self.assertIsNotNone(data["offer_accepted_at"])

    def test_09_register_student_by_clerk(self):
        """Test Hostel Clerk physically registering accepted applicant into active student resident."""
        app_id = self.__class__.app_id
        payload = {
            "semester": 1,
            "course": "B.Tech Computer Science",
            "date_of_birth": "2006-05-14",
            "blood_group": "B+",
            "city": "New Delhi",
            "state": "Delhi",
            "postal_code": "110001",
            "country": "India",
            "guardian_relation": "Father",
            "guardian_email": "ramesh.sharma@example.edu",
            "emergency_contact_name": "Ramesh Sharma",
            "emergency_contact_phone": "9876543200",
            "provision_user_account": True
        }
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/register",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "Registered")
        self.assertIsNotNone(data["student_id"])
        self.assertIn("STU-", data["student_code"])
        self.__class__.registered_student_id = data["student_id"]
        self.__class__.registered_student_code = data["student_code"]

    def test_10_prevent_double_registration(self):
        """Test preventing re-registration of an already registered applicant."""
        app_id = self.__class__.app_id
        payload = {"semester": 1}
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/register",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("already registered", resp.json()["detail"])

    def test_11_admission_stats_summary(self):
        """Test retrieving admission pipeline statistics and KPI distributions."""
        resp = self.client.get(
            "/api/v1/admissions/stats/summary",
            headers=self.adm_officer_headers
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(data["total_applications"], 2)
        self.assertGreaterEqual(data["approved"], 1)
        self.assertGreaterEqual(data["registered"], 1)
        self.assertIn("General", data["category_distribution"])
        self.assertIn("Male", data["gender_distribution"])

    # =========================================================================
    # TEST SUITE: ROOM ALLOCATION & UNALLOCATED QUEUE & HANDOVERS
    # =========================================================================

    def test_12_unallocated_students_queue(self):
        """Test newly registered student appears in unallocated queue."""
        resp = self.client.get(
            "/api/v1/allocations/unallocated-students",
            headers=self.allotment_headers
        )
        self.assertEqual(resp.status_code, 200)
        unallocated = resp.json()
        student_ids = [s["student_id"] for s in unallocated]
        self.assertIn(self.__class__.registered_student_id, student_ids)

    def test_13_room_allotment_by_allotment_officer(self):
        """Test Room Allotment Officer allocates student to an available bed."""
        # Find an available bed in hostel 1
        resp_beds = self.client.get(
            "/api/v1/allocations/available-beds",
            params={"hostel_id": 1},
            headers=self.allotment_headers
        )
        self.assertEqual(resp_beds.status_code, 200)
        beds = resp_beds.json()
        self.assertGreater(len(beds), 0, "Expected at least one available bed in hostel 1")
        target_bed = beds[0]
        self.__class__.target_bed_id = target_bed["bed_id"]

        # Allocate student
        payload = {
            "student_id": self.__class__.registered_student_id,
            "bed_id": target_bed["bed_id"],
            "start_date": date.today().isoformat(),
            "fee_status": "Paid",
            "remarks": "Standard 1st Year Allocation"
        }
        resp_alloc = self.client.post(
            "/api/v1/allocations",
            json=payload,
            headers=self.allotment_headers
        )
        self.assertEqual(resp_alloc.status_code, 201)
        data = resp_alloc.json()
        self.assertEqual(data["student_id"], self.__class__.registered_student_id)
        self.assertEqual(data["bed_id"], target_bed["bed_id"])
        self.assertEqual(data["allocation_status"], "Active")
        self.__class__.allocation_id = data["id"]

        # Verify student is now removed from unallocated queue
        resp_queue = self.client.get(
            "/api/v1/allocations/unallocated-students",
            headers=self.allotment_headers
        )
        self.assertEqual(resp_queue.status_code, 200)
        unallocated_after = [s["student_id"] for s in resp_queue.json()]
        self.assertNotIn(self.__class__.registered_student_id, unallocated_after)

    def test_14_room_handover_checkin(self):
        """Test recording room check-in handover inventory checklist."""
        alloc_id = self.__class__.allocation_id
        payload = {
            "handover_type": "check_in",
            "handover_date": date.today().isoformat(),
            "cleanliness_score": 5,
            "items_checklist": [
                {"item": "Bed Frame & Mattress", "status": "Good", "notes": "New mattress provided"},
                {"item": "Study Table & Chair", "status": "Good", "notes": "No scratches"},
                {"item": "Wardrobe / Cupboard", "status": "Good", "notes": "2 keys handed"},
                {"item": "Ceiling Fan & Lights", "status": "Good", "notes": "Operational"}
            ],
            "damages_notes": "None. Room in pristine condition.",
            "damage_assessed_amount": 0.0,
            "acknowledged_by_student": True,
            "student_remarks": "Received all items in satisfactory condition."
        }
        resp = self.client.post(
            f"/api/v1/allocations/{alloc_id}/handover",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["handover_type"], "check_in")
        self.assertEqual(data["cleanliness_score"], 5)
        self.assertEqual(len(data["items_checklist"]), 4)
        self.__class__.handover_checkin_id = data["id"]

    def test_15_checkin_allocation_completion(self):
        """Test marking arrival check-in on the allocation."""
        alloc_id = self.__class__.allocation_id
        resp = self.client.post(
            f"/api/v1/allocations/{alloc_id}/checkin",
            json={"checkin_date": date.today().isoformat()},
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIsNotNone(resp.json()["checkin_date"])

    def test_16_issue_and_verify_bonafide_letter(self):
        """Test issuing official student bonafide certificate."""
        student_id = self.__class__.registered_student_id
        payload = {
            "letter_type": "bonafide",
            "title": "Bonafide Hostel Residence Certificate",
            "content": f"This is to certify that student Aarav Sharma (ID: {self.__class__.registered_student_code}) is a bona fide resident of Boy's Hostel Block A for the academic session 2026-2027.",
            "valid_until": "2027-06-30"
        }
        resp = self.client.post(
            f"/api/v1/students/{student_id}/letters",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 201)
        letter = resp.json()
        self.assertIn("BON-", letter["reference_number"])
        self.assertEqual(letter["status"], "Issued")
        self.__class__.letter_id = letter["id"]

        # Verify letter can be retrieved by ID
        resp_get = self.client.get(
            f"/api/v1/students/letters/{letter['id']}",
            headers=self.clerk_headers
        )
        self.assertEqual(resp_get.status_code, 200)
        self.assertEqual(resp_get.json()["reference_number"], letter["reference_number"])

    def test_17_student_360_dossier(self):
        """Test retrieving 360-degree holistic student dossier."""
        student_id = self.__class__.registered_student_id
        resp = self.client.get(
            f"/api/v1/students/{student_id}",
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 200)
        dossier = resp.json()
        self.assertEqual(dossier["student_profile"]["id"], student_id)
        self.assertGreaterEqual(len(dossier["allocations"]), 1)
        self.assertGreaterEqual(len(dossier["letters"]), 1)
        self.assertGreaterEqual(len(dossier["handovers"]), 1)
        self.assertIn("financial_summary", dossier)
        self.assertIn("attendance_summary", dossier)

    def test_18_room_handover_checkout(self):
        """Test recording check-out inspection handover with damage assessment."""
        alloc_id = self.__class__.allocation_id
        payload = {
            "handover_type": "check_out",
            "handover_date": date.today().isoformat(),
            "cleanliness_score": 4,
            "items_checklist": [
                {"item": "Bed Frame & Mattress", "status": "Good", "notes": ""},
                {"item": "Study Table & Chair", "status": "Good", "notes": ""},
                {"item": "Wardrobe / Cupboard", "status": "Good", "notes": "Keys returned"},
                {"item": "Ceiling Fan & Lights", "status": "Good", "notes": ""}
            ],
            "damages_notes": "Minor scuff on study chair, waived.",
            "damage_assessed_amount": 0.0,
            "acknowledged_by_student": True,
            "student_remarks": "Cleared all room assets."
        }
        resp = self.client.post(
            f"/api/v1/allocations/{alloc_id}/handover",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()["handover_type"], "check_out")

    def test_19_checkout_allocation_completion(self):
        """Test completing room check-out on allocation."""
        alloc_id = self.__class__.allocation_id
        payload = {
            "checkout_date": date.today().isoformat(),
            "reason": "End of semester departure"
        }
        resp = self.client.post(
            f"/api/v1/allocations/{alloc_id}/checkout",
            json=payload,
            headers=self.clerk_headers
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["allocation_status"], "Vacated")

    def test_20_security_unauthorized_access(self):
        """Test negative security authorization: student cannot approve admissions."""
        app_id = self.__class__.app_id
        resp = self.client.post(
            f"/api/v1/admissions/{app_id}/decision",
            json={"decision_status": "Approved"},
            headers=self.student_headers
        )
        self.assertEqual(resp.status_code, 403)

        # Unauthenticated request to stats
        resp_unauth = self.client.get("/api/v1/admissions/stats/summary")
        self.assertEqual(resp_unauth.status_code, 401)


if __name__ == "__main__":
    unittest.main()
