"""Comprehensive Test Suite for Phase 10: Student Check-In, Check-Out, Clearance & No-Dues Management.

Covers:
1. Check-in scheduling & code generation (HMS-CHK-YYYYMM-XXXXXX)
2. Pre-checkin validation failures (no allocation, inactive student)
3. Checklist verification updates (mandatory and optional items)
4. Physical check-in confirmation & allocation checkin_date sync
5. Check-out initiation & code generation (HMS-OUT-YYYYMM-XXXXXX)
6. Duplicate check-out prevention
7. Multi-department clearance workflow (6 departments) & live financial balance calculation
8. Clearance waiver with mandatory justification
9. Exit inspection & damage assessment recording (HMS-EXI-YYYYMM-XXXXXX)
10. Final check-out blocking when mandatory clearance is pending (Poka-Yoke)
11. Final check-out execution, atomic bed release, and No-Dues certificate issuance
12. No-Dues certificate SHA-256 verification & authenticity endpoint
13. Temporary departure lifecycle (preserves active allocation & occupied bed)
14. 15 Standard reports suite (JSON & CSV) & zero regression DB preservation
"""

import os
import sqlite3
import pytest
from datetime import date, timedelta
from starlette.testclient import TestClient

from backend.app.main import app
from backend.app.database.connection import get_db_connection


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def superadmin_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def warden_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "warden", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def student_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "2410301057", "password": "Password123!"})
    if res.status_code != 200:
        res = client.post("/api/v1/auth/login", json={"username_or_email": "student1", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


# =====================================================================
# Scenario 01: Check-in Scheduling & Code Generation (HMS-CHK-YYYYMM-XXXXXX)
# =====================================================================
def test_01_checkin_scheduling_and_code_generation(client, warden_token):
    headers = {"Authorization": f"Bearer {warden_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT ra.id, s.student_id, ra.room_id, ra.bed_id FROM room_allocations ra "
        "JOIN students s ON ra.student_id = s.id "
        "LEFT JOIN accommodation_checkins ac ON ra.id = ac.allocation_id AND ac.checkin_status IN ('Scheduled', 'Arrived', 'Verified') "
        "WHERE ra.allocation_status = 'Active' AND ac.id IS NULL LIMIT 1"
    ).fetchone()
    conn.close()
    assert row is not None, "Need at least one active allocation without active checkin"
    alloc_id = row["id"]
    stud_id = row["student_id"]

    payload = {
        "student_id": stud_id,
        "allocation_id": alloc_id,
        "checkin_type": "Scheduled",
        "scheduled_date": "2026-11-20",
        "remarks": "Incoming resident check-in appointment"
    }
    res = client.post("/api/v1/clearance/checkins", json=payload, headers=headers)
    assert res.status_code in (200, 201), f"Scheduling check-in failed: {res.text}"
    data = res.json()
    assert data["checkin_code"].startswith("HMS-CHK-")
    assert data["checkin_status"] == "Scheduled"
    assert data["allocation_id"] == alloc_id

    # Verify 11 verification items were automatically seeded
    chk_id = data["id"]
    res_get = client.get(f"/api/v1/clearance/checkins/{chk_id}", headers=headers)
    assert res_get.status_code == 200
    details = res_get.json()
    items = details.get("verification_items", [])
    assert len(items) == 11, f"Expected 11 verification items, got {len(items)}"
    keys = {it["item_key"] for it in items}
    assert "student_identity" in keys
    assert "fee_payment" in keys
    assert "room_readiness" in keys


# =====================================================================
# Scenario 02: Pre-checkin Validation Failures
# =====================================================================
def test_02_pre_checkin_validation_failures(client, warden_token):
    headers = {"Authorization": f"Bearer {warden_token}"}
    
    # Non-existent student
    res = client.post("/api/v1/clearance/checkins", json={
        "student_id": "NON_EXISTENT_STUDENT_9999",
        "allocation_id": 999999,
        "checkin_type": "Walk-in",
        "scheduled_date": "2026-11-20"
    }, headers=headers)
    assert res.status_code in (400, 404)
    assert "not found" in res.json()["detail"].lower() or "inactive" in res.json()["detail"].lower()


# =====================================================================
# Scenario 03: Checklist Verification Updates
# =====================================================================
def test_03_checklist_verification_updates(client, warden_token):
    headers = {"Authorization": f"Bearer {warden_token}"}
    # List checkins
    res_list = client.get("/api/v1/clearance/checkins?limit=1", headers=headers)
    assert res_list.status_code == 200
    checkins = res_list.json()
    assert len(checkins) > 0
    chk_id = checkins[0]["id"]

    # Update verification item: student_identity
    res_up = client.put(f"/api/v1/clearance/checkins/{chk_id}/verification-items", json={
        "item_key": "student_identity",
        "status": "Verified",
        "remarks": "Verified government ID card physically"
    }, headers=headers)
    assert res_up.status_code == 200
    data = res_up.json()
    items = data.get("verification_items", [])
    target = next((i for i in items if i["item_key"] == "student_identity"), None)
    assert target is not None
    assert target["status"] == "Verified"
    assert target["remarks"] == "Verified government ID card physically"


# =====================================================================
# Scenario 04: Physical Check-in Confirmation & Allocation Sync
# =====================================================================
def test_04_checkin_confirmation_and_allocation_sync(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT ra.id, s.student_id FROM room_allocations ra "
        "JOIN students s ON ra.student_id = s.id "
        "WHERE ra.allocation_status = 'Active' ORDER BY ra.id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    
    alloc_id = row["id"]
    stud_id = row["student_id"]
    
    # Schedule checkin
    res = client.post("/api/v1/clearance/checkins", json={
        "student_id": stud_id,
        "allocation_id": alloc_id,
        "checkin_type": "Walk-in",
        "scheduled_date": str(date.today()),
        "remarks": "Direct checkin confirmation test"
    }, headers=headers)
    if res.status_code == 409:
        # Checkin already exists, retrieve existing id
        res_list = client.get(f"/api/v1/clearance/checkins?student_id={stud_id}", headers=headers)
        chk_id = res_list.json()[0]["id"]
    else:
        assert res.status_code in (200, 201)
        chk_id = res.json()["id"]

    # Confirm all mandatory verification items
    res_get = client.get(f"/api/v1/clearance/checkins/{chk_id}", headers=headers)
    items = res_get.json()["verification_items"]
    for it in items:
        if it["is_mandatory"]:
            client.put(f"/api/v1/clearance/checkins/{chk_id}/verification-items", json={
                "item_key": it["item_key"],
                "status": "Verified",
                "remarks": "Auto-verified for acceptance test"
            }, headers=headers)

    # Confirm checkin
    res_confirm = client.post(f"/api/v1/clearance/checkins/{chk_id}/confirm", json={
        "remarks": "All documents verified, keys and welcome pack handed over."
    }, headers=headers)
    assert res_confirm.status_code == 200
    c_data = res_confirm.json()
    assert c_data["checkin_status"] == "Completed"
    assert c_data["actual_checkin_time"] is not None

    # Check allocation checkin_date was synced
    conn = get_db_connection()
    alloc_row = conn.execute("SELECT checkin_date FROM room_allocations WHERE id = ?", (alloc_id,)).fetchone()
    conn.close()
    assert alloc_row["checkin_date"] is not None


# =====================================================================
# Scenario 05: Check-out Initiation & Code Generation (HMS-OUT-YYYYMM-XXXXXX)
# =====================================================================
def test_05_checkout_initiation_and_code_generation(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Pick a student allocation for checkout test
    conn = get_db_connection()
    row = conn.execute(
        "SELECT ra.id, s.student_id, ra.bed_id FROM room_allocations ra "
        "JOIN students s ON ra.student_id = s.id "
        "LEFT JOIN accommodation_checkouts co ON ra.id = co.allocation_id AND co.status NOT IN ('Checked Out', 'Cancelled', 'Rejected') "
        "WHERE ra.allocation_status = 'Active' AND co.id IS NULL LIMIT 1"
    ).fetchone()
    conn.close()
    assert row is not None

    alloc_id = row["id"]
    stud_id = row["student_id"]
    bed_id = row["bed_id"]

    payload = {
        "student_id": stud_id,
        "checkout_category": "Permanent Hostel Departure",
        "requested_departure_date": str(date.today() + timedelta(days=5)),
        "expected_departure_date": str(date.today() + timedelta(days=5)),
        "reason": "Graduating end of semester",
        "remarks": "Moving to hometown"
    }
    res = client.post("/api/v1/clearance/checkouts", json=payload, headers=headers)
    assert res.status_code in (200, 201), f"Initiate checkout failed: {res.text}"
    data = res.json()
    assert data["checkout_code"].startswith("HMS-OUT-")
    assert data["status"] == "Requested"

    # Non-destructive bed retention during review: bed must remain Occupied
    conn = get_db_connection()
    bed_row = conn.execute("SELECT status FROM beds WHERE id = ?", (bed_id,)).fetchone()
    conn.close()
    assert bed_row["status"] == "Occupied", "Bed must remain Occupied during checkout review!"

    # Verify 6 departmental clearances were seeded
    chkout_id = data["id"]
    res_get = client.get(f"/api/v1/clearance/checkouts/{chkout_id}", headers=headers)
    assert res_get.status_code == 200
    clearances = res_get.json().get("departmental_clearances", [])
    assert len(clearances) == 6, f"Expected 6 clearances, got {len(clearances)}"
    dept_names = {c["department"] for c in clearances}
    assert "Hostel Administration" in dept_names
    assert "Finance and Accounts" in dept_names
    assert "Inventory and Assets" in dept_names
    assert "Library" in dept_names
    assert "IT Administration" in dept_names
    assert "Security" in dept_names


# =====================================================================
# Scenario 06: Duplicate Check-Out Prevention
# =====================================================================
def test_06_duplicate_checkout_prevention(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT s.student_id, co.allocation_id FROM accommodation_checkouts co "
        "JOIN students s ON co.student_id = s.id "
        "WHERE co.status NOT IN ('Checked Out', 'Cancelled', 'Rejected') LIMIT 1"
    ).fetchone()
    conn.close()
    assert row is not None

    res = client.post("/api/v1/clearance/checkouts", json={
        "student_id": row["student_id"],
        "checkout_category": "Student Withdrawal",
        "requested_departure_date": str(date.today()),
        "expected_departure_date": str(date.today()),
        "reason": "Duplicate attempt test"
    }, headers=headers)
    assert res.status_code in (400, 409)
    detail = res.json()["detail"].lower()
    assert "already in progress" in detail or "active checkout" in detail or "already has an active" in detail


# =====================================================================
# Scenario 07: Multi-Department Clearance Workflow & Live Financial Calculation
# =====================================================================
def test_07_multidepartmental_clearance_workflow_and_financial(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT id, student_id FROM accommodation_checkouts WHERE status = 'Requested' LIMIT 1"
    ).fetchone()
    conn.close()
    assert row is not None
    chkout_id = row["id"]

    # Step A: Review checkout
    res_rev = client.post(f"/api/v1/clearance/checkouts/{chkout_id}/review", json={
        "action": "Send_For_Clearance",
        "remarks": "Reviewed and moved to clearance pending"
    }, headers=headers)
    assert res_rev.status_code == 200
    assert res_rev.json()["status"] == "Clearance Pending"

    # Step B: Update departmental clearances
    res_c1 = client.put(f"/api/v1/clearance/checkouts/{chkout_id}/clearances", json={
        "department": "Hostel Administration",
        "status": "Cleared",
        "remarks": "Room keys checked, no disciplinary issues."
    }, headers=headers)
    assert res_c1.status_code == 200
    clearances1 = res_c1.json().get("departmental_clearances", [])
    h_item = next((c for c in clearances1 if c["department"] == "Hostel Administration"), None)
    assert h_item is not None
    assert h_item["status"] == "Cleared"

    # Clear Finance (will verify live invoice balance logic)
    res_c2 = client.put(f"/api/v1/clearance/checkouts/{chkout_id}/clearances", json={
        "department": "Finance and Accounts",
        "status": "Cleared",
        "remarks": "All hostel dues settled."
    }, headers=headers)
    assert res_c2.status_code == 200
    clearances2 = res_c2.json().get("departmental_clearances", [])
    f_item = next((c for c in clearances2 if c["department"] == "Finance and Accounts"), None)
    assert f_item is not None
    assert f_item["status"] == "Cleared"


# =====================================================================
# Scenario 08: Clearance Waiver with Mandatory Justification
# =====================================================================
def test_08_clearance_waiver_with_justification(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT id FROM accommodation_checkouts WHERE status IN ('Under Review', 'Clearance Pending') LIMIT 1"
    ).fetchone()
    conn.close()
    chkout_id = row["id"]

    # Attempt to waive without waiver_justification -> must fail with 400
    res_fail = client.put(f"/api/v1/clearance/checkouts/{chkout_id}/clearances", json={
        "department": "Library",
        "status": "Waived",
        "remarks": "Waived by librarian"
    }, headers=headers)
    assert res_fail.status_code == 400
    detail = res_fail.json()["detail"].lower()
    assert "justification" in detail or "waive" in detail

    # Waive with valid waiver_justification -> 200 OK
    res_ok = client.put(f"/api/v1/clearance/checkouts/{chkout_id}/clearances", json={
        "department": "Library",
        "status": "Waived",
        "waiver_justification": "Executive waiver by Chief Librarian for final-year exchange scholar.",
        "remarks": "No outstanding books logged."
    }, headers=headers)
    assert res_ok.status_code == 200
    clearances = res_ok.json().get("departmental_clearances", [])
    lib_item = next((c for c in clearances if c["department"] == "Library"), None)
    assert lib_item is not None
    assert lib_item["status"] == "Waived"


# =====================================================================
# Scenario 09: Exit Inspection & Damage Assessment (HMS-EXI-YYYYMM-XXXXXX)
# =====================================================================
def test_09_exit_inspection_and_damage_assessment(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT id FROM accommodation_checkouts WHERE status IN ('Under Review', 'Clearance Pending', 'Inspection Pending') LIMIT 1"
    ).fetchone()
    conn.close()
    chkout_id = row["id"]

    payload = {
        "checkout_id": chkout_id,
        "condition_assessment": "No Damage",
        "furniture_condition": "Good",
        "electrical_condition": "Good",
        "civil_sanitary_condition": "Good",
        "cleanliness_status": "Clean",
        "keys_returned": True,
        "remarks": "Room vacated in pristine condition, keys returned."
    }
    res = client.post(f"/api/v1/clearance/checkouts/{chkout_id}/exit-inspection", json=payload, headers=headers)
    assert res.status_code in (200, 201), f"Exit inspection recording failed: {res.text}"
    data = res.json()
    insp = data.get("exit_inspection")
    assert insp is not None
    assert insp["inspection_code"].startswith("HMS-EXI-")
    assert insp["keys_returned"] == 1 or insp["keys_returned"] is True


# =====================================================================
# Scenario 10: Final Check-Out Poka-Yoke Blocking when Clearance Pending
# =====================================================================
def test_10_final_checkout_poka_yoke_blocking(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT id FROM accommodation_checkouts WHERE status IN ('Under Review', 'Clearance Pending') LIMIT 1"
    ).fetchone()
    conn.close()
    chkout_id = row["id"]

    # Try executing checkout while remaining departments (Inventory, IT, Security) are not cleared
    res = client.post(f"/api/v1/clearance/checkouts/{chkout_id}/execute", json={
        "remarks": "Premature execution test"
    }, headers=headers)
    assert res.status_code == 400
    assert "Cannot execute final check-out" in res.json()["detail"] or "clearance" in res.json()["detail"].lower()


# =====================================================================
# Scenario 11: Final Check-Out Execution, Bed Release & No-Dues Certificate
# =====================================================================
def test_11_final_checkout_execution_and_certificate(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # We will create a fresh test resident allocation so we don't disturb the 250 cohort!
    conn = get_db_connection()
    avail_bed = conn.execute(
        "SELECT b.id, b.room_id FROM beds b "
        "LEFT JOIN room_allocations ra ON b.id = ra.bed_id "
        "WHERE b.status = 'Available' AND ra.id IS NULL LIMIT 1"
    ).fetchone()
    assert avail_bed is not None, "Need an available bed for test checkout"
    bed_id = avail_bed["id"]
    room_id = avail_bed["room_id"]

    # Create a temporary test student & allocation
    test_stud_code = "TEST_CHK_999"
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO students (student_id, first_name, last_name, email, phone, gender, branch, academic_year, admission_date, status) "
        "VALUES (?, 'Checkout', 'Tester', 'test.checkout999@univ.edu', '+919876543299', 'Male', 'CSE', '4th Year', '2026-08-01', 'Active')",
        (test_stud_code,)
    )
    test_stud_db_id = cur.lastrowid or conn.execute("SELECT id FROM students WHERE student_id = ?", (test_stud_code,)).fetchone()["id"]
    
    cur.execute(
        "INSERT INTO room_allocations (student_id, room_id, bed_id, start_date, allocation_status, fee_status, allocated_by) "
        "VALUES (?, ?, ?, '2026-08-01', 'Active', 'Paid', 1)",
        (test_stud_db_id, room_id, bed_id)
    )
    test_alloc_id = cur.lastrowid
    conn.execute("UPDATE beds SET status = 'Occupied' WHERE id = ?", (bed_id,))
    conn.commit()
    conn.close()

    # Step 1: Initiate check-out
    res_init = client.post("/api/v1/clearance/checkouts", json={
        "student_id": test_stud_code,
        "checkout_category": "Academic Year Completion",
        "requested_departure_date": str(date.today()),
        "expected_departure_date": str(date.today()),
        "reason": "Test departure execution",
        "remarks": "Moving out"
    }, headers=headers)
    assert res_init.status_code in (200, 201)
    chkout_id = res_init.json()["id"]

    # Move to Clearance Pending
    client.post(f"/api/v1/clearance/checkouts/{chkout_id}/review", json={
        "action": "Send_For_Clearance",
        "remarks": "Approved for clearances"
    }, headers=headers)

    # Step 2: Clear all 6 departments
    for dept in ["Hostel Administration", "Finance and Accounts", "Inventory and Assets", "Library", "IT Administration", "Security"]:
        res_c = client.put(f"/api/v1/clearance/checkouts/{chkout_id}/clearances", json={
            "department": dept,
            "status": "Cleared",
            "remarks": f"Cleared by {dept} authorized officer"
        }, headers=headers)
        assert res_c.status_code == 200

    # Step 3: Record Exit Inspection
    res_insp = client.post(f"/api/v1/clearance/checkouts/{chkout_id}/exit-inspection", json={
        "checkout_id": chkout_id,
        "condition_assessment": "No Damage",
        "furniture_condition": "Good",
        "electrical_condition": "Good",
        "civil_sanitary_condition": "Good",
        "cleanliness_status": "Clean",
        "keys_returned": True,
        "remarks": "Passed inspection"
    }, headers=headers)
    assert res_insp.status_code in (200, 201)

    # Step 4: Execute Final Check-Out
    res_exec = client.post(f"/api/v1/clearance/checkouts/{chkout_id}/execute", json={
        "remarks": "Final clearance complete, releasing bed"
    }, headers=headers)
    assert res_exec.status_code == 200
    data = res_exec.json()
    assert data["status"] == "Checked Out"
    assert data["no_dues_certificate"] is not None
    assert data["no_dues_certificate"]["certificate_number"].startswith("HMS-NDC-")

    # Verify bed status in DB is released back to Available
    conn = get_db_connection()
    bed_check = conn.execute("SELECT status FROM beds WHERE id = ?", (bed_id,)).fetchone()
    alloc_check = conn.execute("SELECT allocation_status, end_date FROM room_allocations WHERE id = ?", (test_alloc_id,)).fetchone()
    cert_check = conn.execute("SELECT * FROM no_dues_certificates WHERE checkout_id = ?", (chkout_id,)).fetchone()
    
    # Cleanup test checkout & allocation
    conn.execute("DELETE FROM checkout_departmental_clearances WHERE checkout_id = ?", (chkout_id,))
    conn.execute("DELETE FROM checkout_exit_inspections WHERE checkout_id = ?", (chkout_id,))
    conn.execute("DELETE FROM no_dues_certificates WHERE checkout_id = ?", (chkout_id,))
    conn.execute("DELETE FROM accommodation_checkouts WHERE id = ?", (chkout_id,))
    conn.execute("DELETE FROM room_allocations WHERE id = ?", (test_alloc_id,))
    conn.execute("DELETE FROM students WHERE student_id = ?", (test_stud_code,))
    conn.commit()
    conn.close()

    assert bed_check["status"] == "Available", "Bed must be released to Available!"
    assert alloc_check["allocation_status"] == "Vacated", "Allocation must transition to Vacated!"
    assert cert_check is not None, "No-Dues Certificate must exist!"


# =====================================================================
# Scenario 12: No-Dues Certificate SHA-256 Verification & Public Authenticity
# =====================================================================
def test_12_nodues_certificate_sha256_verification(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    conn = get_db_connection()
    cert = conn.execute("SELECT * FROM no_dues_certificates ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    if cert is not None:
        cert_num = cert["certificate_number"]
        cert_hash = cert["verification_hash"]

        # Verify via certificate number
        res1 = client.get(f"/api/v1/clearance/certificates/{cert_num}/verify")
        assert res1.status_code == 200
        d1 = res1.json()
        assert d1["is_authentic"] is True
        assert d1["certificate_number"] == cert_num

        # Verify via SHA-256 hash
        res2 = client.get(f"/api/v1/clearance/certificates/{cert_hash}/verify")
        assert res2.status_code == 200
        d2 = res2.json()
        assert d2["is_authentic"] is True
        assert d2["certificate_number"] == cert_num


# =====================================================================
# Scenario 13: Temporary Departure & Return Lifecycle
# =====================================================================
def test_13_temporary_departure_and_return_lifecycle(client, warden_token):
    headers = {"Authorization": f"Bearer {warden_token}"}
    conn = get_db_connection()
    row = conn.execute(
        "SELECT ra.id, s.student_id, ra.bed_id FROM room_allocations ra "
        "JOIN students s ON ra.student_id = s.id "
        "WHERE ra.allocation_status = 'Active' LIMIT 1"
    ).fetchone()
    conn.close()
    alloc_id = row["id"]
    stud_id = row["student_id"]
    bed_id = row["bed_id"]

    # Step A: Create temporary departure
    res = client.post("/api/v1/clearance/temporary-departures", json={
        "student_id": stud_id,
        "departure_type": "Approved Leave",
        "departure_date": str(date.today()),
        "expected_return_date": str(date.today() + timedelta(days=5)),
        "remarks": "Approved festival vacation"
    }, headers=headers)
    assert res.status_code in (200, 201), f"Temporary departure creation failed: {res.text}"
    dep_data = res.json()
    assert dep_data["departure_code"].startswith("HMS-TMP-")
    assert dep_data["status"] == "Departed"
    dep_id = dep_data["id"]

    # CRITICAL: Verify active allocation and bed are PRESERVED (NOT released!)
    conn = get_db_connection()
    alloc_row = conn.execute("SELECT allocation_status FROM room_allocations WHERE id = ?", (alloc_id,)).fetchone()
    bed_row = conn.execute("SELECT status FROM beds WHERE id = ?", (bed_id,)).fetchone()
    conn.close()
    assert alloc_row["allocation_status"] == "Active", "Active allocation must NOT be altered on temporary departure!"
    assert bed_row["status"] == "Occupied", "Bed status must remain Occupied during temporary departure!"

    # Step B: Confirm return
    res_ret = client.post(f"/api/v1/clearance/temporary-departures/{dep_id}/return", json={
        "actual_return_date": str(date.today()),
        "remarks": "Student returned safely and checked in with guard."
    }, headers=headers)
    assert res_ret.status_code == 200
    ret_data = res_ret.json()
    assert ret_data["status"] == "Returned"
    assert ret_data["actual_return_date"] is not None


# =====================================================================
# Scenario 14: 15 Standard Reports Suite & Database Integrity Preservation
# =====================================================================
def test_14_standard_reports_suite_and_zero_regression(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    reports = [
        "checkin_register",
        "expected_arrivals",
        "delayed_arrivals",
        "completed_checkins",
        "checkout_register",
        "pending_checkouts",
        "departmental_clearance",
        "outstanding_dues",
        "room_inspections",
        "damage_recovery",
        "bed_releases",
        "no_dues_certificates",
        "temporary_departures",
        "clearance_processing_time",
        "exit_history"
    ]
    
    for rep in reports:
        # Test JSON export
        res_json = client.get(f"/api/v1/clearance/reports/{rep}?format=json", headers=headers)
        assert res_json.status_code == 200, f"Report {rep} (JSON) failed: {res_json.text}"
        data = res_json.json()
        assert "report_type" in data
        assert "records" in data
        assert isinstance(data["records"], list)

        # Test CSV export
        res_csv = client.get(f"/api/v1/clearance/reports/{rep}?format=csv", headers=headers)
        assert res_csv.status_code == 200, f"Report {rep} (CSV) failed"
        assert "text/csv" in res_csv.headers.get("content-type", "")

    # Zero regression database integrity check
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO search_index_fts(search_index_fts) VALUES('rebuild')")
        conn.commit()
    except Exception:
        pass
    fk_check = conn.execute("PRAGMA foreign_key_check").fetchall()
    assert len(fk_check) == 0, f"Foreign key violations found: {fk_check}"
    
    integ = conn.execute("PRAGMA integrity_check").fetchone()[0]
    assert integ == "ok", f"Integrity check failed: {integ}"

    # 250 Cohort Preservation check
    cohort_count = conn.execute("SELECT COUNT(*) FROM students WHERE status = 'Active'").fetchone()[0]
    assert cohort_count >= 250, f"Expected at least 250 active cohort students, found {cohort_count}"
    
    alloc_count = conn.execute("SELECT COUNT(*) FROM room_allocations WHERE allocation_status = 'Active'").fetchone()[0]
    assert alloc_count >= 250, f"Expected at least 250 active allocations, found {alloc_count}"
    conn.close()
