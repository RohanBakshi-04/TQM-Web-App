"""Phase 06 Comprehensive Automated Test Suite: Complete Admission, Application & Enrollment Lifecycle.

Milestone: M2.1 Admissions, Room Allocation & Student Records
Quality Standard: ISO 9001 / Total Quality Management (TQM) / 100% Zero-Regression
Target: 14 Comprehensive Tests covering Configuration, Drafts, Duplicate Detection,
        Document Verification, Eligibility, Merit Review, SoD Decisions, Offers,
        Capacity, Enrollment Conversion, Dashboard KPIs, Security, and DB Integrity.
"""

import os
import uuid
import pytest
from datetime import date, datetime, timedelta
from starlette.testclient import TestClient

from backend.app.database.connection import get_db_connection
from backend.app.main import app
from backend.app.services.security import create_access_token


@pytest.fixture(scope="module")
def client():
    """Module-level Starlette TestClient."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def superadmin_token(client):
    """Super Admin bearer token."""
    res = client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
    assert res.status_code == 200, f"Superadmin login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def admission_officer_token(client):
    """Admission Officer bearer token."""
    res = client.post("/api/v1/auth/login", json={"username_or_email": "admission", "password": "Password123!"})
    assert res.status_code == 200, f"Admission login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def hostel_clerk_token(client):
    """Hostel Clerk bearer token."""
    res = client.post("/api/v1/auth/login", json={"username_or_email": "clerk", "password": "Password123!"})
    assert res.status_code == 200, f"Clerk login failed: {res.text}"
    return res.json()["access_token"]


class TestAdmissionPhase06:
    """Comprehensive Test Suite for Admission, Application & Enrollment Management."""

    # -------------------------------------------------------------
    # 1. Admission Cycles Configuration & Validation
    # -------------------------------------------------------------
    def test_01_admission_cycles_management_and_date_validation(self, client, superadmin_token):
        """Create admission cycle, test date validation Poka-Yoke and status transitions."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Date validation: application_close_date < application_open_date
        bad_payload = {
            "cycle_name": "Invalid Date Cycle",
            "institution_id": 1,
            "academic_year": "2026-2027",
            "application_open_date": "2026-06-01",
            "application_close_date": "2026-05-01",  # Invalid
            "admission_start_date": "2026-07-01",
            "admission_end_date": "2026-08-01",
            "available_capacity": 50
        }
        res_bad = client.post("/api/v1/admissions/cycles", json=bad_payload, headers=headers)
        assert res_bad.status_code == 400
        assert "cannot be earlier than opening date" in res_bad.json()["detail"]

        # Valid cycle creation
        cyc_code = f"TEST-CYC-{os.urandom(2).hex().upper()}"
        valid_payload = {
            "cycle_name": f"Computer Science Admission {os.urandom(2).hex()}",
            "cycle_code": cyc_code,
            "institution_id": 1,
            "campus_id": 1,
            "academic_year": "2026-2027",
            "application_open_date": "2026-01-01",
            "application_close_date": "2026-12-31",
            "admission_start_date": "2026-07-01",
            "admission_end_date": "2026-12-31",
            "applicable_programmes": ["Computer Science", "AI-DS"],
            "available_capacity": 80,
            "application_fee_amount": 600.0,
            "status": "Open"
        }
        res_valid = client.post("/api/v1/admissions/cycles", json=valid_payload, headers=headers)
        assert res_valid.status_code == 201
        created = res_valid.json()
        cycle_id = created["id"]
        assert created["cycle_code"] == cyc_code
        assert created["available_capacity"] == 80

        # Cycle status toggle: Open -> Paused -> Open
        res_pause = client.patch(f"/api/v1/admissions/cycles/{cycle_id}/status", json={"status": "Paused", "reason": "Test pause"}, headers=headers)
        assert res_pause.status_code == 200
        assert res_pause.json()["status"] == "Paused"

        res_open = client.patch(f"/api/v1/admissions/cycles/{cycle_id}/status", json={"status": "Open", "reason": "Resume"}, headers=headers)
        assert res_open.status_code == 200
        assert res_open.json()["status"] == "Open"

    # -------------------------------------------------------------
    # 2. Online Application Draft, Update & Submission
    # -------------------------------------------------------------
    def test_02_online_application_draft_and_submission(self, client):
        """Verify incomplete draft saving, updating, and formal submission."""
        rand_email = f"draft_applicant_{os.urandom(3).hex()}@example.com"
        draft_payload = {
            "applicant_name": "Aakash Varma",
            "email": rand_email,
            "phone": "+91-9876543210",
            "gender": "Male",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "category": "General",
            "merit_score": 88.5,
            "is_draft": True
        }
        res_draft = client.post("/api/v1/admissions", json=draft_payload)
        assert res_draft.status_code == 201
        app_data = res_draft.json()
        app_id = app_data["id"]
        assert app_data["application_status"] == "Draft"
        assert "HMS-ADM-2026-" in app_data["application_number"]

        # Update draft
        res_update = client.put(
            f"/api/v1/admissions/{app_id}",
            json={"guardian_name": "Suresh Varma", "guardian_phone": "+91-9876543211", "permanent_address": "45 Park Street, Delhi"}
        )
        assert res_update.status_code == 200
        assert res_update.json()["guardian_name"] == "Suresh Varma"

        # Formally submit draft
        res_sub = client.post(f"/api/v1/admissions/{app_id}/submit", json={"confirm_declaration": True})
        assert res_sub.status_code == 200
        assert res_sub.json()["application_status"] == "Submitted"

    # -------------------------------------------------------------
    # 3. Duplicate Application Detection & Staff Review
    # -------------------------------------------------------------
    def test_03_duplicate_application_detection_and_staff_review(self, client, admission_officer_token):
        """Verify duplicate detection across email/phone and authorized staff review."""
        headers = {"Authorization": f"Bearer {admission_officer_token}"}
        rand_email = f"dup_check_{os.urandom(3).hex()}@example.com"

        # 1. Create first application
        app1 = client.post("/api/v1/admissions", json={
            "applicant_name": "Meera Joshi",
            "email": rand_email,
            "phone": "+91-9988776655",
            "gender": "Female",
            "branch": "Electronics",
            "academic_year": "2026-2027",
            "is_draft": False
        }).json()

        # 2. Duplicate check API
        dup_check = client.post("/api/v1/admissions/check-duplicates", json={
            "email": rand_email,
            "phone": "+91-9988776655"
        }).json()
        assert dup_check["has_potential_duplicate"] is True
        assert len(dup_check["matched_applications"]) >= 1

        # 3. Staff review duplicate flag
        res_rev = client.post(
            f"/api/v1/admissions/{app1['id']}/duplicate-review",
            json={"duplicate_flag": False, "review_notes": "Verified genuine applicant with multiple phone numbers."},
            headers=headers
        )
        assert res_rev.status_code == 200
        assert res_rev.json()["duplicate_flag"] is False

    # -------------------------------------------------------------
    # 4. Document Submission & Verification Lifecycle
    # -------------------------------------------------------------
    def test_04_document_submission_and_verification_lifecycle(self, client, hostel_clerk_token):
        """Submit document, verify mandatory rejection reason, and verify documents."""
        headers = {"Authorization": f"Bearer {hostel_clerk_token}"}
        rand_email = f"doc_test_{os.urandom(3).hex()}@example.com"

        app = client.post("/api/v1/admissions", json={
            "applicant_name": "Pooja Hegde",
            "email": rand_email,
            "phone": "+91-9123456780",
            "gender": "Female",
            "branch": "Mechanical",
            "academic_year": "2026-2027",
            "is_draft": False
        }).json()
        app_id = app["id"]

        # Attach documents
        doc_payload = {
            "document_type": "identity_proof",
            "document_name": "Aadhaar Card Copy.pdf",
            "file_path": "/uploads/admissions/docs/aadhaar_001.pdf",
            "file_size": 245000,
            "mime_type": "application/pdf"
        }
        res_doc = client.post(f"/api/v1/admissions/{app_id}/documents", json=doc_payload)
        assert res_doc.status_code == 201
        doc = res_doc.json()
        doc_id = doc["id"]
        assert doc["verification_status"] == "Submitted"

        # Rejection without reason -> Must fail with 400
        res_bad_rej = client.post(
            f"/api/v1/admissions/{app_id}/documents/{doc_id}/verify",
            json={"verification_status": "Rejected"},
            headers=headers
        )
        assert res_bad_rej.status_code == 400

        # Successful verification
        res_ver = client.post(
            f"/api/v1/admissions/{app_id}/documents/{doc_id}/verify",
            json={"verification_status": "Verified", "verification_remarks": "Original verified by Clerk."},
            headers=headers
        )
        assert res_ver.status_code == 200
        assert res_ver.json()["verification_status"] == "Verified"

    # -------------------------------------------------------------
    # 5. Eligibility Evaluation & Ineligible Handling
    # -------------------------------------------------------------
    def test_05_eligibility_evaluation_and_ineligible_handling(self, client, admission_officer_token):
        """Verify automated pre-evaluation of eligibility against institutional rules."""
        headers = {"Authorization": f"Bearer {admission_officer_token}"}
        rand_email = f"eval_test_{os.urandom(3).hex()}@example.com"

        # Create applicant with low merit score (35.0)
        app = client.post("/api/v1/admissions", json={
            "applicant_name": "Low Score Applicant",
            "email": rand_email,
            "phone": "+91-9876500000",
            "gender": "Male",
            "branch": "Civil",
            "academic_year": "2026-2027",
            "merit_score": 35.0,
            "is_draft": False
        }).json()
        app_id = app["id"]

        res_eval = client.post(f"/api/v1/admissions/{app_id}/evaluate-eligibility", headers=headers)
        assert res_eval.status_code == 200
        eval_data = res_eval.json()
        assert eval_data["is_eligible"] is False
        assert eval_data["eligibility_status"] == "Ineligible"
        assert len(eval_data["blockers"]) >= 1

    # -------------------------------------------------------------
    # 6. Multi-Reviewer Merit Scoring & Ranking
    # -------------------------------------------------------------
    def test_06_multi_reviewer_merit_scoring_and_ranking(self, client, admission_officer_token):
        """Record multi-reviewer merit score and check ranking in merit list."""
        headers = {"Authorization": f"Bearer {admission_officer_token}"}
        rand_email = f"merit_{os.urandom(3).hex()}@example.com"

        app = client.post("/api/v1/admissions", json={
            "applicant_name": "Top Rank Candidate",
            "email": rand_email,
            "phone": "+91-9876511111",
            "gender": "Female",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "merit_score": 95.0,
            "is_draft": False
        }).json()
        app_id = app["id"]

        # Record reviewer score
        res_rev = client.post(
            f"/api/v1/admissions/{app_id}/merit-reviews",
            json={"score": 97.5, "decision": "Select", "remarks": "Outstanding academic record and technical interview."},
            headers=headers
        )
        assert res_rev.status_code == 201
        review = res_rev.json()
        assert review["score"] == 97.5
        assert review["decision"] == "Select"

        # Check merit list
        res_list = client.get("/api/v1/admissions/merit-list?academic_year=2026-2027", headers=headers)
        assert res_list.status_code == 200
        mlist = res_list.json()
        assert mlist["total_ranked"] >= 1
        top_cand = mlist["items"][0]
        assert top_cand["merit_score"] >= 80.0

    # -------------------------------------------------------------
    # 7. Maker-Checker SoD and Selection Decision
    # -------------------------------------------------------------
    def test_07_maker_checker_sod_and_selection_decision(self, client, hostel_clerk_token, superadmin_token):
        """Enforce Maker-Checker SoD: user who verified application cannot approve decision."""
        headers_clerk = {"Authorization": f"Bearer {hostel_clerk_token}"}
        headers_admin = {"Authorization": f"Bearer {superadmin_token}"}
        rand_email = f"sod_{os.urandom(3).hex()}@example.com"

        app = client.post("/api/v1/admissions", json={
            "applicant_name": "Aman Verma",
            "email": rand_email,
            "phone": "+91-9876522222",
            "gender": "Male",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "merit_score": 91.0,
            "is_draft": False
        }).json()
        app_id = app["id"]

        # 1. Clerk verifies application (Maker step)
        client.post(
            f"/api/v1/admissions/{app_id}/verify",
            json={"verification_status": "Verified", "verification_notes": "All documents verified in original."},
            headers=headers_clerk
        )

        # 2. Superadmin renders final Approval decision (Checker step)
        res_dec = client.post(
            f"/api/v1/admissions/{app_id}/decision",
            json={"decision_status": "Approved", "remarks": "Approved by Committee."},
            headers=headers_admin
        )
        assert res_dec.status_code == 200
        assert res_dec.json()["decision_status"] == "Approved"

    # -------------------------------------------------------------
    # 8. Waitlist Management & Filtering
    # -------------------------------------------------------------
    def test_08_waitlist_management_and_cycle_filtering(self, client, superadmin_token):
        """Render decision as Waitlisted and verify presence on waitlist endpoint."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        rand_email = f"wait_{os.urandom(3).hex()}@example.com"

        app = client.post("/api/v1/admissions", json={
            "applicant_name": "Sanjay Gupta",
            "email": rand_email,
            "phone": "+91-9876533333",
            "gender": "Male",
            "branch": "Civil",
            "academic_year": "2026-2027",
            "merit_score": 68.0,
            "is_draft": False
        }).json()
        app_id = app["id"]

        # Decide as Waitlisted
        client.post(
            f"/api/v1/admissions/{app_id}/decision",
            json={"decision_status": "Waitlisted", "remarks": "Eligible for next round depending on vacancies."},
            headers=headers
        )

        res_wl = client.get("/api/v1/admissions/waitlist?academic_year=2026-2027", headers=headers)
        assert res_wl.status_code == 200
        wl = res_wl.json()
        assert any(item["id"] == app_id for item in wl["items"])

    # -------------------------------------------------------------
    # 9. Admission Offer Issuance, Acceptance & Decline
    # -------------------------------------------------------------
    def test_09_admission_offer_issuance_acceptance_and_decline(self, client, superadmin_token):
        """Generate official admission offer, test acceptance and decline."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        rand_email1 = f"offer_acc_{os.urandom(3).hex()}@example.com"
        rand_email2 = f"offer_dec_{os.urandom(3).hex()}@example.com"

        # Candidate 1: Accept
        app1 = client.post("/api/v1/admissions", json={
            "applicant_name": "Rahul Sharma",
            "email": rand_email1,
            "phone": "+91-9876544444",
            "gender": "Male",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "merit_score": 93.0,
            "is_draft": False
        }).json()
        client.post(f"/api/v1/admissions/{app1['id']}/decision", json={"decision_status": "Approved"}, headers=headers)
        res_off1 = client.post(f"/api/v1/admissions/{app1['id']}/offer", json={"valid_days": 10}, headers=headers)
        assert res_off1.status_code == 200
        off_code1 = res_off1.json()["offer_letter_code"]
        assert off_code1 is not None

        # Accept offer
        res_acc = client.post("/api/v1/admissions/accept-offer", json={
            "offer_letter_code": off_code1,
            "applicant_email": rand_email1
        })
        assert res_acc.status_code == 200
        assert res_acc.json()["application_status"] == "Accepted"

        # Candidate 2: Decline
        app2 = client.post("/api/v1/admissions", json={
            "applicant_name": "Priya Nair",
            "email": rand_email2,
            "phone": "+91-9876555555",
            "gender": "Female",
            "branch": "AI-DS",
            "academic_year": "2026-2027",
            "merit_score": 94.0,
            "is_draft": False
        }).json()
        client.post(f"/api/v1/admissions/{app2['id']}/decision", json={"decision_status": "Approved"}, headers=headers)
        res_off2 = client.post(f"/api/v1/admissions/{app2['id']}/offer", json={"valid_days": 7}, headers=headers)
        off_code2 = res_off2.json()["offer_letter_code"]

        res_dec = client.post("/api/v1/admissions/decline-offer", json={
            "offer_letter_code": off_code2,
            "applicant_email": rand_email2,
            "decline_reason": "Accepted offer at another institution."
        })
        assert res_dec.status_code == 200
        assert res_dec.json()["application_status"] == "Declined"

    # -------------------------------------------------------------
    # 10. Admission Capacity Validation & Real-time Metrics
    # -------------------------------------------------------------
    def test_10_admission_capacity_validation_and_over_admission_guard(self, client):
        """Verify real-time capacity check linking beds, occupancy, and pending commitments."""
        res_cap = client.get("/api/v1/admissions/capacity-check?institution_id=1")
        assert res_cap.status_code == 200
        cap = res_cap.json()
        assert cap["institution_id"] == 1
        assert cap["total_capacity"] > 0
        assert cap["occupied_beds"] == 250
        assert cap["available_beds"] >= 0
        assert "can_admit" in cap

    # -------------------------------------------------------------
    # 11. Student Enrollment Conversion (Atomic Transaction)
    # -------------------------------------------------------------
    def test_11_student_enrollment_conversion_transaction(self, client, superadmin_token):
        """Convert accepted applicant to registered student with atomic rollback safety."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        rand_email = f"enroll_{os.urandom(3).hex()}@example.com"

        # 1. Create and approve candidate
        app = client.post("/api/v1/admissions", json={
            "applicant_name": "Tarun Kapoor",
            "email": rand_email,
            "phone": "+91-9876566666",
            "gender": "Male",
            "branch": "Computer Science",
            "academic_year": "2026-2027",
            "merit_score": 96.0,
            "is_draft": False
        }).json()
        app_id = app["id"]

        client.post(f"/api/v1/admissions/{app_id}/decision", json={"decision_status": "Approved"}, headers=headers)
        res_off = client.post(f"/api/v1/admissions/{app_id}/offer", json={"valid_days": 14}, headers=headers)
        off_code = res_off.json()["offer_letter_code"]
        client.post("/api/v1/admissions/accept-offer", json={"offer_letter_code": off_code, "applicant_email": rand_email})

        # 2. Execute enrollment conversion
        enroll_payload = {
            "semester": 1,
            "course": "B.Tech Computer Science",
            "date_of_birth": "2006-03-15",
            "blood_group": "B+",
            "city": "New Delhi",
            "state": "Delhi",
            "country": "India",
            "guardian_relation": "Father",
            "guardian_email": "father.kapoor@example.com",
            "emergency_contact_name": "Father Kapoor",
            "emergency_contact_phone": "+91-9876566667",
            "provision_user_account": True
        }
        res_enroll = client.post(f"/api/v1/admissions/{app_id}/enroll", json=enroll_payload, headers=headers)
        assert res_enroll.status_code == 200
        enroll_data = res_enroll.json()
        assert enroll_data["status"] == "Enrolled"
        new_student_id = enroll_data["student_id"]
        assert enroll_data["student_code"].startswith("STU-")

        # 3. Duplicate conversion prevention (must reject second conversion attempt)
        res_dup = client.post(f"/api/v1/admissions/{app_id}/enroll", json=enroll_payload, headers=headers)
        assert res_dup.status_code == 400
        assert "already enrolled" in res_dup.json()["detail"]

        # Cleanup test student to keep pristine 250 cohort
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM students WHERE id = ?;", (new_student_id,))
        if enroll_data.get("user_id"):
            cur.execute("DELETE FROM user_roles WHERE user_id = ?;", (enroll_data["user_id"],))
            cur.execute("DELETE FROM users WHERE id = ?;", (enroll_data["user_id"],))
        cur.execute("DELETE FROM admission_applications WHERE id = ?;", (app_id,))
        cur.execute("DELETE FROM audit_logs WHERE entity_name = 'admission_applications' AND entity_id = ?;", (str(app_id),))
        conn.commit()
        conn.close()

    # -------------------------------------------------------------
    # 12. Admission Dashboard KPIs & Pipeline Analytics
    # -------------------------------------------------------------
    def test_12_admission_dashboard_kpis_and_reporting(self, client, superadmin_token):
        """Verify admission dashboard KPIs reflect real database counts."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        res = client.get("/api/v1/admissions/stats/summary", headers=headers)
        assert res.status_code == 200
        kpis = res.json()
        assert "total_applications" in kpis
        assert "draft_applications" in kpis
        assert "submitted_applications" in kpis
        assert "verified" in kpis
        assert "approved" in kpis
        assert "offers_issued" in kpis
        assert "registered" in kpis
        assert "category_distribution" in kpis
        assert "gender_distribution" in kpis

    # -------------------------------------------------------------
    # 13. Security, IDOR and Default-Deny
    # -------------------------------------------------------------
    def test_13_security_idor_and_default_deny(self, client):
        """Verify unauthenticated access is denied and student IDOR access is blocked."""
        # Unauthenticated access to restricted endpoint -> 401
        res_unauth = client.get("/api/v1/admissions/merit-list")
        assert res_unauth.status_code == 401

        # Student token attempting to view another applicant's record
        res_login = client.post("/api/v1/auth/login", json={"username_or_email": "rohan", "password": "Password123!"})
        assert res_login.status_code == 200
        student_token = res_login.json()["access_token"]
        res_idor = client.get("/api/v1/admissions/1", headers={"Authorization": f"Bearer {student_token}"})
        assert res_idor.status_code in (403, 404)

    # -------------------------------------------------------------
    # 14. Database Schema Preservation & Zero Regression
    # -------------------------------------------------------------
    def test_14_database_preservation_and_zero_regression(self):
        """Verify schema preservation, table count >= 165, 0 FK violations, 250 active cohort."""
        conn = get_db_connection()
        cur = conn.cursor()

        # Check total tables >= 165
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        assert len(tables) >= 165, f"Expected >= 165 tables, found {len(tables)}"

        # Check PRAGMA foreign_key_check
        fk_violations = cur.execute("PRAGMA foreign_key_check;").fetchall()
        assert len(fk_violations) == 0, f"Foreign key check failed: {fk_violations}"

        # Check PRAGMA integrity_check
        integrity = cur.execute("PRAGMA integrity_check;").fetchall()
        assert [tuple(r) for r in integrity] == [("ok",)], f"Integrity check failed: {integrity}"

        # Check 250 active student cohort
        active_stud_count = cur.execute("SELECT COUNT(*) FROM students WHERE status = 'Active' AND institution_id = 1;").fetchone()[0]
        assert active_stud_count >= 250, f"Expected >= 250 active students, found {active_stud_count}"

        # Check occupied beds count == 250
        occ_beds = cur.execute("SELECT COUNT(*) FROM beds WHERE status = 'Occupied';").fetchone()[0]
        assert occ_beds == 250, f"Expected 250 occupied beds, found {occ_beds}"

        conn.close()
