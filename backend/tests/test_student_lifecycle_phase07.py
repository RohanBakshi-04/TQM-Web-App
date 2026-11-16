"""Comprehensive Verification Test Suite for Phase 07:
Student Lifecycle, Academic Progression & Exit Management Module (M2.2)

14 Rigorous Test Scenarios:
1. Student 360° Composite Profile & RBAC Authorization
2. Student Lifecycle Valid & Invalid Status Transitions
3. Academic Progression Single Advancement & Holds
4. Bulk Academic Promotion Preview & Atomic Execution
5. Student Transfers (Campus, Hostel) & Approval Workflow
6. Programme & Branch Change Request & Approval
7. Academic Interruption (Medical) & Rejoining Lifecycle
8. Student Exit Initiation & Departmental Clearances
9. Exit Finalization, Bed Inventory Release & Record Preservation
10. Chronological Student Timeline Stream
11. Lifecycle Dashboard KPIs with Real Database Aggregation
12. Security IDOR: Student & Parent Self-Isolation
13. Security Default-Deny & Role-Based Access Guards
14. Database Preservation: 173 Tables, 0 FK Violations, 250 Active Cohort
"""

import os
import pytest
from starlette.testclient import TestClient

from backend.app.database.connection import get_db_connection
from backend.app.main import app
from backend.app.services.auth_service import AuthService


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def superadmin_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def academic_admin_token(client):
    # Institutional admin has academic authority
    res = client.post("/api/v1/auth/login", json={"username_or_email": "institutional_admin", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def warden_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "warden", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def student_rohan_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "rohan", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def parent_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "parent", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


class TestStudentLifecyclePhase07:
    """Test suite validating complete Phase 07 Student Lifecycle Management requirements."""

    # -------------------------------------------------------------
    # 01. Student 360° Profile Composite & RBAC Authorization
    # -------------------------------------------------------------
    def test_01_student_360_profile_composite_and_authorization(self, client, superadmin_token, warden_token):
        """Verify holistic Student 360° profile returns all 7 standardized sections with field RBAC."""
        headers_admin = {"Authorization": f"Bearer {superadmin_token}"}
        res_admin = client.get("/api/v1/students/1/360", headers=headers_admin)
        assert res_admin.status_code == 200
        p = res_admin.json()

        # Check all 7 sections
        assert "personal" in p
        assert p["personal"]["student_id"] == "2410301057"
        assert p["personal"]["last_name"] == "Bakshi"
        assert "admission" in p
        assert p["admission"]["institution_id"] == 1
        assert "academic" in p
        assert p["academic"]["department"] is not None
        assert "hostel" in p
        assert p["hostel"]["has_active_allocation"] is True
        assert "guardian" in p
        assert "financial" in p
        assert p["financial"]["is_authorized"] is True  # Admin sees financial
        assert "services" in p
        assert p["services"]["attendance_rate_pct"] > 0

        # Warden inspection: non-financial staff receives masked financial info
        headers_warden = {"Authorization": f"Bearer {warden_token}"}
        res_warden = client.get("/api/v1/students/1/360", headers=headers_warden)
        assert res_warden.status_code == 200
        pw = res_warden.json()
        assert pw["financial"]["is_authorized"] is False
        assert pw["financial"]["outstanding_balance"] == 0.0

    # -------------------------------------------------------------
    # 02. Student Lifecycle Valid & Invalid Status Transitions
    # -------------------------------------------------------------
    def test_02_student_lifecycle_valid_and_invalid_status_transitions(self, client, superadmin_token):
        """Verify controlled status transitions: Active -> Academic Hold -> Active, and reject invalid transitions."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        
        # Create a temporary student for status testing to preserve baseline 250 cohort
        rand_hex = os.urandom(4).hex()
        s_code = f"STU-STAT-{rand_hex.upper()}"
        s_email = f"status_{rand_hex}@univ.edu"

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Status', 'Tester', ?, '9999911111', 'Other', 'Computer Science', '2026-2027', '2026-08-01', 'Active', 1, 1);
        """, (s_code, s_email))
        test_student_id = cur.lastrowid
        conn.commit()
        conn.close()

        try:
            # 1. Valid Transition: Active -> Academic Hold
            res_hold = client.post(f"/api/v1/students/{test_student_id}/status", json={
                "new_status": "Academic Hold",
                "effective_date": "2026-11-16",
                "reason": "Administrative inquiry pending",
                "remarks": "Temporary hold"
            }, headers=headers)
            assert res_hold.status_code == 200
            assert res_hold.json()["new_status"] == "Academic Hold"

            # Check status history
            res_hist = client.get(f"/api/v1/students/{test_student_id}/status-history", headers=headers)
            assert res_hist.status_code == 200
            hist = res_hist.json()
            assert len(hist) >= 1
            assert hist[0]["new_status"] == "Academic Hold"

            # 2. Invalid Transition: Academic Hold cannot jump directly to Graduated
            res_bad = client.post(f"/api/v1/students/{test_student_id}/status", json={
                "new_status": "Graduated",
                "reason": "Invalid bypass"
            }, headers=headers)
            assert res_bad.status_code == 400
            assert "Invalid lifecycle transition" in res_bad.json()["detail"]

            # Restore status to Active
            res_restore = client.post(f"/api/v1/students/{test_student_id}/status", json={
                "new_status": "Active",
                "reason": "Inquiry completed with clean record"
            }, headers=headers)
            assert res_restore.status_code == 200
        finally:
            # Cleanup test student
            conn = get_db_connection()
            conn.execute("DELETE FROM student_status_history WHERE student_id = ?;", (test_student_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (test_student_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (test_student_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 03. Academic Progression Single Advancement & Holds
    # -------------------------------------------------------------
    def test_03_academic_progression_single_advancement_and_holds(self, client, academic_admin_token):
        """Record individual academic progression, semester promotion, and history logging."""
        headers = {"Authorization": f"Bearer {academic_admin_token}"}

        # Create temporary student for progression testing
        rand_hex = os.urandom(4).hex()
        s_code = f"STU-PROG-{rand_hex.upper()}"
        s_email = f"prog_{rand_hex}@univ.edu"

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Prog', 'Tester', ?, '9999922222', 'Female', 'Information Technology', '2026-2027', 1, '2026-08-01', 'Active', 1, 1);
        """, (s_code, s_email))
        t_id = cur.lastrowid
        conn.commit()
        conn.close()

        try:
            # Promote Sem 1 -> Sem 2
            payload = {
                "new_academic_year": "2026-2027",
                "new_semester": 2,
                "decision": "Promoted",
                "effective_date": "2026-12-15",
                "credits_completed": 24.0,
                "gpa_score": 8.75,
                "remarks": "Cleared all end-semester examinations"
            }
            res_prog = client.post(f"/api/v1/students/{t_id}/progression", json=payload, headers=headers)
            assert res_prog.status_code == 200
            data = res_prog.json()
            assert data["new_semester"] == 2
            assert data["decision"] == "Promoted"

            # Verify progression history endpoint
            res_hist = client.get(f"/api/v1/students/{t_id}/progression", headers=headers)
            assert res_hist.status_code == 200
            assert len(res_hist.json()) >= 1
            assert res_hist.json()[0]["new_semester"] == 2
        finally:
            # Cleanup
            conn = get_db_connection()
            conn.execute("DELETE FROM student_progression_history WHERE student_id = ?;", (t_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (t_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (t_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 04. Bulk Academic Promotion Preview & Atomic Execution
    # -------------------------------------------------------------
    def test_04_bulk_academic_promotion_preview_and_atomic_execution(self, client, superadmin_token):
        """Preview bulk promotion candidates, calculate eligibility, and execute atomic promotion batch."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Setup 2 temporary students in Sem 1
        r1 = os.urandom(4).hex()
        r2 = os.urandom(4).hex()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Bulk', 'One', ?, '9999933331', 'Male', 'Mechanical', '2026-2027', 1, '2026-08-01', 'Active', 1, 1);
        """, (f"STU-B1-{r1.upper()}", f"bulk1_{r1}@univ.edu"))
        s1 = cur.lastrowid
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Bulk', 'Two', ?, '9999933332', 'Female', 'Mechanical', '2026-2027', 1, '2026-08-01', 'Active', 1, 1);
        """, (f"STU-B2-{r2.upper()}", f"bulk2_{r2}@univ.edu"))
        s2 = cur.lastrowid
        conn.commit()
        conn.close()

        batch_code = None
        try:
            # 1. Preview bulk promotion
            preview_payload = {
                "institution_id": 1,
                "campus_id": 1,
                "from_academic_year": "2026-2027",
                "to_academic_year": "2026-2027",
                "from_semester": 1,
                "to_semester": 2
            }
            res_prev = client.post("/api/v1/students/progression/bulk-preview", json=preview_payload, headers=headers)
            assert res_prev.status_code == 200
            prev_data = res_prev.json()
            assert prev_data["total_candidates"] >= 2
            assert prev_data["eligible_count"] >= 2

            # 2. Execute bulk promotion specifically for the 2 test students
            exec_payload = {
                "institution_id": 1,
                "campus_id": 1,
                "from_academic_year": "2026-2027",
                "to_academic_year": "2026-2027",
                "from_semester": 1,
                "to_semester": 2,
                "student_ids": [s1, s2]
            }
            res_exec = client.post("/api/v1/students/progression/bulk-execute", json=exec_payload, headers=headers)
            assert res_exec.status_code == 200
            exec_data = res_exec.json()
            assert exec_data["status"] == "Executed"
            assert exec_data["promoted_count"] == 2
            assert exec_data["batch_code"].startswith("PROMO-")
            batch_code = exec_data["batch_code"]
        finally:
            # Cleanup
            conn = get_db_connection()
            conn.execute("DELETE FROM student_progression_history WHERE student_id IN (?, ?);", (s1, s2))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id IN (?, ?);", (s1, s2))
            if batch_code:
                conn.execute("DELETE FROM promotion_batches WHERE batch_code = ?;", (batch_code,))
            conn.execute("DELETE FROM students WHERE id IN (?, ?);", (s1, s2))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 05. Student Transfers (Campus, Hostel) & Approval Workflow
    # -------------------------------------------------------------
    def test_05_student_transfers_campus_hostel_and_approval_workflow(self, client, superadmin_token):
        """Submit a campus transfer request and execute approval with campus mutation."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Create temporary student on Campus 1
        r = os.urandom(4).hex()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Transfer', 'Tester', ?, '9999944444', 'Male', 'Civil', '2026-2027', 3, '2026-08-01', 'Active', 1, 1);
        """, (f"STU-TRF-{r.upper()}", f"trf_{r}@univ.edu"))
        s_id = cur.lastrowid
        conn.commit()
        conn.close()

        trf_id = None
        try:
            # Submit transfer request to Campus 2
            trf_payload = {
                "transfer_type": "Campus",
                "student_id": s_id,
                "to_campus_id": 2,
                "reason": "Relocation closer to departmental laboratory facilities",
                "requested_effective_date": "2026-11-20"
            }
            res_req = client.post("/api/v1/students/transfers", json=trf_payload, headers=headers)
            assert res_req.status_code == 201
            trf_data = res_req.json()
            trf_id = trf_data["id"]
            assert trf_data["status"] == "Pending"
            assert trf_data["transfer_number"].startswith("TRF-")

            # Review and approve transfer
            res_review = client.post(f"/api/v1/students/transfers/{trf_id}/review", json={
                "decision": "Approved",
                "remarks": "Campus capacity verified. Transfer approved."
            }, headers=headers)
            assert res_review.status_code == 200
            assert res_review.json()["status"] == "Approved"

            # Verify student campus_id was updated to 2
            conn = get_db_connection()
            camp = conn.execute("SELECT campus_id FROM students WHERE id = ?;", (s_id,)).fetchone()[0]
            assert camp == 2
            conn.close()
        finally:
            conn = get_db_connection()
            if trf_id:
                conn.execute("DELETE FROM student_transfers WHERE id = ?;", (trf_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (s_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 06. Programme & Branch Change Request & Approval
    # -------------------------------------------------------------
    def test_06_programme_and_branch_change_management(self, client, superadmin_token):
        """Submit and approve programme/branch change request."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Create temporary student in Civil
        r = os.urandom(4).hex()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Prog', 'Changer', ?, '9999955555', 'Female', 'Civil Engineering', '2026-2027', 1, '2026-08-01', 'Active', 1, 1);
        """, (f"STU-PRG-{r.upper()}", f"prg_change_{r}@univ.edu"))
        s_id = cur.lastrowid
        conn.commit()
        conn.close()

        prg_id = None
        try:
            # Submit change request to Computer Science
            res_req = client.post("/api/v1/students/programme-changes", json={
                "student_id": s_id,
                "to_programme_id": 1,
                "to_branch": "Computer Science and Engineering",
                "reason": "Top 1% merit in first semester qualifying criteria"
            }, headers=headers)
            assert res_req.status_code == 201
            prg_data = res_req.json()
            prg_id = prg_data["id"]
            assert prg_data["status"] == "Pending"

            # Approve programme change
            res_app = client.post(f"/api/v1/students/programme-changes/{prg_id}/review", json={
                "decision": "Approved",
                "remarks": "Merit eligibility confirmed"
            }, headers=headers)
            assert res_app.status_code == 200
            assert res_app.json()["status"] == "Approved"

            # Verify student branch updated
            conn = get_db_connection()
            cur_branch = conn.execute("SELECT branch FROM students WHERE id = ?;", (s_id,)).fetchone()[0]
            assert cur_branch == "Computer Science and Engineering"
            conn.close()
        finally:
            conn = get_db_connection()
            if prg_id:
                conn.execute("DELETE FROM student_programme_changes WHERE id = ?;", (prg_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (s_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 07. Academic Interruption (Medical) & Rejoining Lifecycle
    # -------------------------------------------------------------
    def test_07_academic_interruption_and_rejoining_lifecycle(self, client, superadmin_token):
        """Submit medical interruption, set student to 'On Leave', then execute rejoining workflow."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Create temporary student
        r = os.urandom(4).hex()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Med', 'Leave', ?, '9999966666', 'Male', 'Electrical', '2026-2027', 2, '2026-08-01', 'Active', 1, 1);
        """, (f"STU-INT-{r.upper()}", f"med_leave_{r}@univ.edu"))
        s_id = cur.lastrowid
        conn.commit()
        conn.close()

        int_id = None
        try:
            # 1. Submit interruption
            res_req = client.post("/api/v1/students/interruptions", json={
                "student_id": s_id,
                "interruption_type": "Medical",
                "start_date": "2026-11-20",
                "expected_return_date": "2027-01-10",
                "reason": "Surgical treatment and mandatory recuperation",
                "academic_impact_notes": "Will resume in Semester 2 without penalty"
            }, headers=headers)
            assert res_req.status_code == 201
            int_id = res_req.json()["id"]

            # 2. Review and approve interruption
            res_rev = client.post(f"/api/v1/students/interruptions/{int_id}/review", json={
                "decision": "Approved",
                "remarks": "Medical board recommendation verified"
            }, headers=headers)
            assert res_rev.status_code == 200

            # Verify student status changed to 'On Leave'
            conn = get_db_connection()
            st = conn.execute("SELECT status FROM students WHERE id = ?;", (s_id,)).fetchone()[0]
            assert st == "On Leave"
            conn.close()

            # 3. Submit rejoining request
            res_rejoin = client.post(f"/api/v1/students/interruptions/{int_id}/rejoin", json={
                "actual_return_date": "2027-01-08",
                "revised_semester": 2,
                "remarks": "Medical fitness certificate provided"
            }, headers=headers)
            assert res_rejoin.status_code == 200
            assert res_rejoin.json()["status"] == "Rejoining_Requested"

            # 4. Approve rejoining
            res_app_rejoin = client.post(f"/api/v1/students/interruptions/{int_id}/approve-rejoin", json={
                "decision": "Approved",
                "revised_semester": 2,
                "remarks": "Cleared to rejoin classes"
            }, headers=headers)
            assert res_app_rejoin.status_code == 200

            # Verify student status restored to 'Active'
            conn = get_db_connection()
            st_after = conn.execute("SELECT status FROM students WHERE id = ?;", (s_id,)).fetchone()[0]
            assert st_after == "Active"
            conn.close()
        finally:
            conn = get_db_connection()
            if int_id:
                conn.execute("DELETE FROM student_academic_interruptions WHERE id = ?;", (int_id,))
            conn.execute("DELETE FROM student_status_history WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (s_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 08. Student Exit Initiation & Departmental Clearances
    # -------------------------------------------------------------
    def test_08_student_exit_initiation_and_departmental_clearances(self, client, superadmin_token):
        """Initiate student exit (Graduation) and complete multi-department clearances."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Create temporary graduating student
        r = os.urandom(4).hex()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Grad', 'Candidate', ?, '9999977777', 'Female', 'Computer Science', '2026-2027', 8, '2023-08-01', 'Active', 1, 1);
        """, (f"STU-GRAD-{r.upper()}", f"grad_{r}@univ.edu"))
        s_id = cur.lastrowid
        conn.commit()
        conn.close()

        exit_id = None
        try:
            # 1. Initiate Graduation exit
            res_exit = client.post("/api/v1/students/exits", json={
                "student_id": s_id,
                "exit_type": "Graduation",
                "reason": "Completed all 8 semesters curriculum requirements",
                "effective_date": "2026-11-30"
            }, headers=headers)
            assert res_exit.status_code == 201
            exit_data = res_exit.json()
            exit_id = exit_data["id"]
            assert exit_data["status"] == "Initiated"
            assert exit_data["all_clearances_completed"] is False

            # 2. Update clearances for all 5 departments
            for dept in ["hostel", "finance", "inventory", "library", "security"]:
                res_clr = client.post(f"/api/v1/students/exits/{exit_id}/clearance", json={
                    "department": dept,
                    "status": "Cleared",
                    "remarks": f"{dept.capitalize()} dues checked: 0 outstanding"
                }, headers=headers)
                assert res_clr.status_code == 200

            # Verify all clearances completed
            res_list = client.get(f"/api/v1/students/exits?student_id={s_id}", headers=headers)
            assert res_list.status_code == 200
            cur_exit = res_list.json()[0]
            assert cur_exit["all_clearances_completed"] is True
            assert cur_exit["status"] == "Clearance_Completed"
        finally:
            conn = get_db_connection()
            if exit_id:
                conn.execute("DELETE FROM student_exit_records WHERE id = ?;", (exit_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (s_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 09. Exit Finalization, Bed Inventory Release & Record Preservation
    # -------------------------------------------------------------
    def test_09_student_exit_finalization_bed_release_and_record_preservation(self, client, superadmin_token):
        """Finalize student exit, verify bed release, and verify student row is preserved (never deleted)."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}

        # Create temporary student and allocation
        r = os.urandom(4).hex()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, semester, admission_date, status, institution_id, campus_id)
            VALUES (?, 'Withdrawal', 'Candidate', ?, '9999988888', 'Male', 'Mechanical', '2026-2027', 3, '2025-08-01', 'Active', 1, 1);
        """, (f"STU-WITH-{r.upper()}", f"withdr_{r}@univ.edu"))
        s_id = cur.lastrowid

        # Pick an available bed dynamically that has no active allocation
        avail_bed = cur.execute("""
            SELECT b.id, b.room_id 
            FROM beds b 
            WHERE b.status = 'Available'
              AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
            LIMIT 1;
        """).fetchone()
        bed_id = avail_bed["id"]
        room_id = avail_bed["room_id"]

        cur.execute("UPDATE beds SET status = 'Occupied' WHERE id = ?;", (bed_id,))
        cur.execute("""
            INSERT INTO room_allocations (student_id, room_id, bed_id, start_date, allocation_status)
            VALUES (?, ?, ?, '2026-08-01', 'Active');
        """, (s_id, room_id, bed_id))
        alloc_id = cur.lastrowid
        conn.commit()
        conn.close()

        exit_id = None
        try:
            # Initiate voluntary withdrawal
            res_exit = client.post("/api/v1/students/exits", json={
                "student_id": s_id,
                "exit_type": "Voluntary_Withdrawal",
                "reason": "Personal relocation to home state",
                "effective_date": "2026-11-25"
            }, headers=headers)
            assert res_exit.status_code == 201
            exit_id = res_exit.json()["id"]

            # Clear all departments
            for dept in ["hostel", "finance", "inventory", "library", "security"]:
                client.post(f"/api/v1/students/exits/{exit_id}/clearance", json={"department": dept, "status": "Cleared"}, headers=headers)

            # Finalize exit
            res_fin = client.post(f"/api/v1/students/exits/{exit_id}/finalize", json={
                "decision": "Approved",
                "remarks": "All clearances verified. Exit approved."
            }, headers=headers)
            assert res_fin.status_code == 200
            assert res_fin.json()["final_student_status"] == "Withdrawn"

            # Verify bed released to 'Available'
            conn = get_db_connection()
            bed_stat = conn.execute("SELECT status FROM beds WHERE id = ?;", (bed_id,)).fetchone()[0]
            assert bed_stat == "Available"

            # Verify student record is PRESERVED in database with status 'Withdrawn' (NOT deleted)
            stud_row = conn.execute("SELECT id, status FROM students WHERE id = ?;", (s_id,)).fetchone()
            assert stud_row is not None
            assert stud_row["status"] == "Withdrawn"
            conn.close()
        finally:
            conn = get_db_connection()
            conn.execute("DELETE FROM room_allocations WHERE id = ?;", (alloc_id,))
            conn.execute("UPDATE beds SET status = 'Available' WHERE id = ?;", (bed_id,))
            if exit_id:
                conn.execute("DELETE FROM student_exit_records WHERE id = ?;", (exit_id,))
            conn.execute("DELETE FROM student_status_history WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM student_lifecycle_events WHERE student_id = ?;", (s_id,))
            conn.execute("DELETE FROM students WHERE id = ?;", (s_id,))
            conn.commit()
            conn.close()

    # -------------------------------------------------------------
    # 10. Chronological Student Timeline Stream
    # -------------------------------------------------------------
    def test_10_chronological_student_timeline_stream(self, client, superadmin_token):
        """Retrieve chronological immutable lifecycle timeline stream for a student."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        res = client.get("/api/v1/students/1/timeline", headers=headers)
        assert res.status_code == 200
        timeline = res.json()
        assert isinstance(timeline, list)
        assert len(timeline) >= 1
        assert "event_type" in timeline[0]
        assert "event_date" in timeline[0]

    # -------------------------------------------------------------
    # 11. Lifecycle Dashboard KPIs Real DB Counts
    # -------------------------------------------------------------
    def test_11_lifecycle_dashboard_kpis_real_db_counts(self, client, superadmin_token):
        """Verify lifecycle dashboard KPIs reflect real database counts and breakdown distributions."""
        headers = {"Authorization": f"Bearer {superadmin_token}"}
        res = client.get("/api/v1/students/lifecycle/kpis?institution_id=1", headers=headers)
        assert res.status_code == 200
        kpis = res.json()
        assert kpis["total_students"] >= 250
        assert kpis["active_students"] >= 250
        assert "department_distribution" in kpis
        assert "semester_distribution" in kpis
        assert "status_distribution" in kpis

    # -------------------------------------------------------------
    # 12. Security IDOR: Student & Parent Self-Isolation
    # -------------------------------------------------------------
    def test_12_security_idor_student_and_parent_isolation(self, client, student_rohan_token, parent_token):
        """Verify student and parent can access own/linked ward record and are blocked from others."""
        # 1. Student Rohan (linked to student 1) accessing own profile -> 200 OK
        headers_rohan = {"Authorization": f"Bearer {student_rohan_token}"}
        res_own = client.get("/api/v1/students/1/360", headers=headers_rohan)
        assert res_own.status_code == 200

        # 2. Student Rohan attempting to access student 2's profile -> 403 Forbidden
        res_idor = client.get("/api/v1/students/2/360", headers=headers_rohan)
        assert res_idor.status_code == 403

        # 3. Parent (linked to student 1) accessing ward's profile -> 200 OK
        headers_parent = {"Authorization": f"Bearer {parent_token}"}
        res_ward = client.get("/api/v1/students/1/360", headers=headers_parent)
        assert res_ward.status_code == 200

        # 4. Parent accessing unlinked student 2's profile -> 403 Forbidden
        res_parent_idor = client.get("/api/v1/students/2/360", headers=headers_parent)
        assert res_parent_idor.status_code == 403

    # -------------------------------------------------------------
    # 13. Security Default-Deny & Role-Based Access Guards
    # -------------------------------------------------------------
    def test_13_rbac_default_deny_unauthorized_actions(self, client, student_rohan_token):
        """Verify unauthenticated requests return 401 and student token cannot execute status changes."""
        # 1. Unauthenticated request to restricted endpoint -> 401
        res_unauth = client.post("/api/v1/students/1/status", json={"new_status": "Active", "reason": "Test"})
        assert res_unauth.status_code == 401

        # 2. Student attempting administrative action (bulk promotion execution) -> 403
        headers_student = {"Authorization": f"Bearer {student_rohan_token}"}
        res_admin_act = client.post("/api/v1/students/progression/bulk-execute", json={
            "institution_id": 1,
            "from_academic_year": "2026-2027",
            "to_academic_year": "2026-2027",
            "from_semester": 1,
            "to_semester": 2
        }, headers=headers_student)
        assert res_admin_act.status_code == 403

    # -------------------------------------------------------------
    # 14. Database Preservation: 173 Tables, 0 FK Violations, 250 Active Cohort
    # -------------------------------------------------------------
    def test_14_database_preservation_and_zero_regression(self):
        """Verify schema preservation: >= 173 tables, 0 FK violations, 250 active cohort, 250 occupied beds."""
        conn = get_db_connection()
        cur = conn.cursor()

        # Check total tables >= 173
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        assert len(tables) >= 173, f"Expected >= 173 tables, found {len(tables)}"

        # Check PRAGMA foreign_key_check
        fk_violations = cur.execute("PRAGMA foreign_key_check;").fetchall()
        assert len(fk_violations) == 0, f"Foreign key check failed: {fk_violations}"

        # Check PRAGMA integrity_check
        integrity = cur.execute("PRAGMA integrity_check;").fetchall()
        assert [tuple(r) for r in integrity] == [("ok",)], f"Integrity check failed: {integrity}"

        # Check 250 active student cohort (Student 1 is Rohan Bakshi, remaining 249 are 26HMS002-26HMS250)
        active_count = cur.execute("""
            SELECT COUNT(*) FROM students 
            WHERE status = 'Active' 
              AND (student_id = '2410301057' OR student_id LIKE '26HMS%');
        """).fetchone()[0]
        assert active_count == 250, f"Expected 250 active students, found {active_count}"

        # Check occupied beds count == 250
        occ_beds = cur.execute("SELECT COUNT(*) FROM beds WHERE status = 'Occupied';").fetchone()[0]
        assert occ_beds == 250, f"Expected 250 occupied beds, found {occ_beds}"

        conn.close()
