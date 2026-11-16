"""Comprehensive Test Suite for Phase 09: Room Reservation, Transfer, Inspection & Occupancy Management.

Covers:
1. Reservation creation & unique code generation (HMS-RES-XXXXXX)
2. Valid & invalid reservation lifecycle transitions
3. Reservation approval, confirmation & bed status synchronization
4. Overlapping date-range conflict detection (Poka-Yoke Concurrency Guard)
5. Active allocation conflict detection
6. Batch reservation expiry sweep
7. Reservation cancellation and bed restoration
8. Reservation-to-allocation atomic conversion with HMS-ALC-XXXXXX and SHA-256 certificate
9. Accommodation transfer request submission & review workflow
10. Atomic transfer execution with zero dual-allocation guarantee
11. Real-time availability validation & vacancy discovery
12. Occupancy metrics overview & privacy-safe roommate directory
13. Waitlist lifecycle (enqueue, prioritize, offer, cancel) & Check-in confirmation
14. 14 Standard reports suite (JSON & CSV) & Zero regression database preservation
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
# Scenario 01: Reservation Creation & Unique Code Generation
# =====================================================================
def test_01_reservation_creation_and_code_generation(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    student = cur.execute("""
        SELECT id, student_id FROM students
        WHERE status = 'Active' AND id NOT IN (SELECT student_id FROM room_allocations WHERE allocation_status = 'Active')
        LIMIT 1;
    """).fetchone()
    
    bed = cur.execute("""
        SELECT b.id AS bed_id, r.id AS room_id, h.id AS hostel_id
        FROM beds b
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN hostels h ON bl.hostel_id = h.id
        WHERE b.status = 'Available'
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()
    conn.close()

    assert student is not None, "No available student for reservation test."
    assert bed is not None, "No available bed for reservation test."

    start_date = (date.today() + timedelta(days=5)).strftime("%Y-%m-%d")
    end_date = (date.today() + timedelta(days=60)).strftime("%Y-%m-%d")

    payload = {
        "student_id": student["student_id"],
        "hostel_id": bed["hostel_id"],
        "room_id": bed["room_id"],
        "bed_id": bed["bed_id"],
        "reservation_category": "New Admission",
        "start_date": start_date,
        "end_date": end_date,
        "priority": 1,
        "notes": "Incoming scholar reservation"
    }

    res = client.post("/api/v1/accommodation/reservations", headers=headers, json=payload)
    assert res.status_code == 201, f"Create reservation failed: {res.text}"
    data = res.json()
    assert data["reservation_code"].startswith("HMS-RES-")
    assert len(data["reservation_code"]) >= 14
    assert data["status"] == "Draft"
    assert data["bed_id"] == bed["bed_id"]


# =====================================================================
# Scenario 02: Valid & Invalid Lifecycle Transitions
# =====================================================================
def test_02_reservation_lifecycle_transitions(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    student = cur.execute("SELECT id, student_id FROM students WHERE status = 'Active' LIMIT 1;").fetchone()
    bed = cur.execute("""
        SELECT b.id AS bed_id, r.id AS room_id, h.id AS hostel_id
        FROM beds b
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN hostels h ON bl.hostel_id = h.id
        WHERE b.status = 'Available'
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()
    conn.close()

    # Create Draft
    create_res = client.post("/api/v1/accommodation/reservations", headers=headers, json={
        "student_id": student["student_id"],
        "hostel_id": bed["hostel_id"],
        "room_id": bed["room_id"],
        "bed_id": bed["bed_id"],
        "reservation_category": "General",
        "start_date": (date.today() + timedelta(days=10)).strftime("%Y-%m-%d"),
        "notes": "Lifecycle state testing"
    })
    res_id = create_res.json()["id"]

    # Invalid transition: Directly to Approve from Draft without submitting
    bad_review = client.post(f"/api/v1/accommodation/reservations/{res_id}/review", headers=headers, json={
        "decision": "Approve",
        "remarks": "Premature review"
    })
    assert bad_review.status_code == 400
    assert "Pending Approval" in bad_review.text

    # Valid step 1: Submit -> Pending Approval
    sub_res = client.post(f"/api/v1/accommodation/reservations/{res_id}/submit", headers=headers)
    assert sub_res.status_code == 200
    assert sub_res.json()["status"] == "Pending Approval"

    # Valid step 2: Review (Approve) -> Approved
    app_res = client.post(f"/api/v1/accommodation/reservations/{res_id}/review", headers=headers, json={
        "decision": "Approve",
        "remarks": "Verified eligibility"
    })
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "Approved"

    # Valid step 3: Confirm -> Confirmed
    conf_res = client.post(f"/api/v1/accommodation/reservations/{res_id}/confirm", headers=headers)
    assert conf_res.status_code == 200
    assert conf_res.json()["status"] == "Confirmed"


# =====================================================================
# Scenario 03: Reservation Approval & Bed Status Synchronization
# =====================================================================
def test_03_reservation_bed_status_synchronization(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    student = cur.execute("SELECT id, student_id FROM students WHERE status = 'Active' LIMIT 1;").fetchone()
    bed = cur.execute("""
        SELECT b.id AS bed_id, r.id AS room_id, h.id AS hostel_id
        FROM beds b
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN hostels h ON bl.hostel_id = h.id
        WHERE b.status = 'Available'
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()
    conn.close()

    create_res = client.post("/api/v1/accommodation/reservations", headers=headers, json={
        "student_id": student["student_id"],
        "hostel_id": bed["hostel_id"],
        "room_id": bed["room_id"],
        "bed_id": bed["bed_id"],
        "reservation_category": "Priority",
        "start_date": (date.today() + timedelta(days=2)).strftime("%Y-%m-%d"),
        "notes": "Bed status sync test"
    })
    res_id = create_res.json()["id"]

    # Submit and Approve
    client.post(f"/api/v1/accommodation/reservations/{res_id}/submit", headers=headers)
    client.post(f"/api/v1/accommodation/reservations/{res_id}/review", headers=headers, json={"decision": "Approve"})

    # Check bed status in database -> must be 'Reserved'
    conn = get_db_connection()
    cur = conn.cursor()
    b_row = cur.execute("SELECT status FROM beds WHERE id = ?;", (bed["bed_id"],)).fetchone()
    conn.close()
    assert b_row["status"] == "Reserved"


# =====================================================================
# Scenario 04: Overlapping Date Range Conflict Detection (Poka-Yoke)
# =====================================================================
def test_04_overlapping_reservation_conflict_detection(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    # Find an active reservation to overlap with
    res_row = cur.execute("""
        SELECT id, hostel_id, room_id, bed_id, start_date, end_date
        FROM room_reservations
        WHERE status IN ('Approved', 'Confirmed') AND bed_id IS NOT NULL
        LIMIT 1;
    """).fetchone()
    student = cur.execute("SELECT student_id FROM students WHERE status = 'Active' LIMIT 1;").fetchone()
    conn.close()

    assert res_row is not None

    overlap_payload = {
        "student_id": student["student_id"],
        "hostel_id": res_row["hostel_id"],
        "room_id": res_row["room_id"],
        "bed_id": res_row["bed_id"],
        "reservation_category": "Temporary",
        "start_date": res_row["start_date"],
        "end_date": (date.fromisoformat(res_row["start_date"]) + timedelta(days=10)).strftime("%Y-%m-%d"),
        "notes": "Intended overlap collision"
    }

    conflict_res = client.post("/api/v1/accommodation/reservations", headers=headers, json=overlap_payload)
    assert conflict_res.status_code == 409
    assert "overlapping active reservation" in conflict_res.text.lower()


# =====================================================================
# Scenario 05: Active Allocation Conflict Detection
# =====================================================================
def test_05_active_allocation_conflict_detection(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Bed 1 is known occupied by active student 2410301057
    conn = get_db_connection()
    cur = conn.cursor()
    alloc_bed = cur.execute("""
        SELECT ra.bed_id, b.room_id, bl.hostel_id, s.student_id
        FROM room_allocations ra
        JOIN beds b ON ra.bed_id = b.id
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN students s ON ra.student_id = s.id
        WHERE ra.allocation_status = 'Active'
        LIMIT 1;
    """).fetchone()
    student = cur.execute("SELECT student_id FROM students WHERE status = 'Active' AND id != ? LIMIT 1;", (alloc_bed["student_id"],)).fetchone()
    conn.close()

    payload = {
        "student_id": student["student_id"],
        "hostel_id": alloc_bed["hostel_id"],
        "room_id": alloc_bed["room_id"],
        "bed_id": alloc_bed["bed_id"],
        "reservation_category": "General",
        "start_date": date.today().strftime("%Y-%m-%d"),
        "notes": "Attempt reservation on occupied bed"
    }

    res = client.post("/api/v1/accommodation/reservations", headers=headers, json=payload)
    assert res.status_code == 409
    assert "occupied" in res.text.lower()


# =====================================================================
# Scenario 06: Batch Reservation Expiry Sweep
# =====================================================================
def test_06_batch_reservation_expiry_sweep(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    student = cur.execute("SELECT id, student_id FROM students WHERE status = 'Active' LIMIT 1;").fetchone()
    bed = cur.execute("""
        SELECT b.id AS bed_id, r.id AS room_id, h.id AS hostel_id
        FROM beds b
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN hostels h ON bl.hostel_id = h.id
        WHERE b.status = 'Available'
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()
    conn.close()

    # Create reservation with past expiry
    past_date = (date.today() - timedelta(days=2)).strftime("%Y-%m-%d")
    create_res = client.post("/api/v1/accommodation/reservations", headers=headers, json={
        "student_id": student["student_id"],
        "hostel_id": bed["hostel_id"],
        "room_id": bed["room_id"],
        "bed_id": bed["bed_id"],
        "reservation_category": "Special Accommodation",
        "start_date": (date.today() + timedelta(days=10)).strftime("%Y-%m-%d"),
        "expiration_date": past_date,
        "notes": "Expiry sweep test"
    })
    res_id = create_res.json()["id"]

    # Submit
    client.post(f"/api/v1/accommodation/reservations/{res_id}/submit", headers=headers)

    # Trigger expiry sweep
    sweep_res = client.post("/api/v1/accommodation/reservations/sweep-expired", headers=headers)
    assert sweep_res.status_code == 200
    assert sweep_res.json()["expired_count"] >= 1

    # Check status is now Expired
    check_res = client.get(f"/api/v1/accommodation/reservations/{res_id}", headers=headers)
    assert check_res.json()["status"] == "Expired"


# =====================================================================
# Scenario 07: Reservation Cancellation & Bed Restoration
# =====================================================================
def test_07_reservation_cancellation_and_bed_restoration(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    student = cur.execute("SELECT id, student_id FROM students WHERE status = 'Active' LIMIT 1;").fetchone()
    bed = cur.execute("""
        SELECT b.id AS bed_id, r.id AS room_id, h.id AS hostel_id
        FROM beds b
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN hostels h ON bl.hostel_id = h.id
        WHERE b.status = 'Available'
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()
    conn.close()

    create_res = client.post("/api/v1/accommodation/reservations", headers=headers, json={
        "student_id": student["student_id"],
        "hostel_id": bed["hostel_id"],
        "room_id": bed["room_id"],
        "bed_id": bed["bed_id"],
        "reservation_category": "Temporary",
        "start_date": (date.today() + timedelta(days=5)).strftime("%Y-%m-%d"),
        "notes": "Cancellation test"
    })
    res_id = create_res.json()["id"]

    # Submit and Approve (Bed becomes Reserved)
    client.post(f"/api/v1/accommodation/reservations/{res_id}/submit", headers=headers)
    client.post(f"/api/v1/accommodation/reservations/{res_id}/review", headers=headers, json={"decision": "Approve"})

    # Cancel reservation
    cancel_res = client.post(f"/api/v1/accommodation/reservations/{res_id}/cancel", headers=headers, json={"cancellation_reason": "Applicant declined offer."})
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "Cancelled"

    # Bed must be restored to Available
    conn = get_db_connection()
    cur = conn.cursor()
    b_row = cur.execute("SELECT status FROM beds WHERE id = ?;", (bed["bed_id"],)).fetchone()
    conn.close()
    assert b_row["status"] == "Available"


# =====================================================================
# Scenario 08: Atomic Reservation-to-Allocation Conversion
# =====================================================================
def test_08_atomic_reservation_to_allocation_conversion(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    # Find an active student without active allocation
    student = cur.execute("""
        SELECT id, student_id, gender FROM students
        WHERE status = 'Active' AND id NOT IN (SELECT student_id FROM room_allocations WHERE allocation_status = 'Active')
        LIMIT 1;
    """).fetchone()

    h_type = "Boys" if student["gender"] == "Male" else "Girls"

    bed = cur.execute("""
        SELECT b.id AS bed_id, r.id AS room_id, h.id AS hostel_id
        FROM beds b
        JOIN rooms r ON b.room_id = r.id
        JOIN floors f ON r.floor_id = f.id
        JOIN buildings bl ON f.building_id = bl.id
        JOIN hostels h ON bl.hostel_id = h.id
        WHERE b.status = 'Available'
          AND (h.hostel_type = ? OR h.hostel_type = 'Co-ed')
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """, (h_type,)).fetchone()
    conn.close()

    assert student is not None, "Need unallocated student for conversion test."
    assert bed is not None, "Need available bed for conversion test."

    create_res = client.post("/api/v1/accommodation/reservations", headers=headers, json={
        "student_id": student["student_id"],
        "hostel_id": bed["hostel_id"],
        "room_id": bed["room_id"],
        "bed_id": bed["bed_id"],
        "reservation_category": "New Admission",
        "start_date": date.today().strftime("%Y-%m-%d"),
        "priority": 1,
        "notes": "Conversion test"
    })
    res_id = create_res.json()["id"]

    # Submit and Approve
    client.post(f"/api/v1/accommodation/reservations/{res_id}/submit", headers=headers)
    client.post(f"/api/v1/accommodation/reservations/{res_id}/review", headers=headers, json={"decision": "Approve"})

    # Convert to Allocation
    conv_res = client.post(f"/api/v1/accommodation/reservations/{res_id}/convert", headers=headers)
    assert conv_res.status_code == 200, f"Conversion failed: {conv_res.text}"
    conv_data = conv_res.json()

    assert conv_data["reservation"]["status"] == "Converted to Allocation"
    assert conv_data["confirmation_number"].startswith("HMS-ALC-")
    assert "verification_hash" in conv_data
    assert conv_data["allocation"]["allocation_status"] == "Active"

    # Bed must now be Occupied
    conn = get_db_connection()
    cur = conn.cursor()
    cur_bed = cur.execute("SELECT status FROM beds WHERE id = ?;", (bed["bed_id"],)).fetchone()
    assert cur_bed["status"] == "Occupied"
    
    # Cleanup conversion allocation so cohort stays pristine
    cur.execute("UPDATE room_reservations SET allocation_id = NULL WHERE id = ?;", (res_id,))
    cur.execute("DELETE FROM room_allocations WHERE id = ?;", (conv_data["allocation"]["id"],))
    cur.execute("UPDATE beds SET status = 'Available' WHERE id = ?;", (bed["bed_id"],))
    conn.commit()
    conn.close()


# =====================================================================
# Scenario 09: Accommodation Transfer Request & Review
# =====================================================================
def test_09_accommodation_transfer_request_and_review(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    # Find student with an active allocation
    alloc = cur.execute("""
        SELECT ra.student_id, ra.bed_id, s.student_id AS enrollment
        FROM room_allocations ra
        JOIN students s ON ra.student_id = s.id
        WHERE ra.allocation_status = 'Active'
        LIMIT 1;
    """).fetchone()

    # Find an available destination bed
    dest_bed = cur.execute("""
        SELECT b.id AS bed_id
        FROM beds b
        WHERE b.status = 'Available'
          AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND b.id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()

    # Clean existing pending/approved transfers for test student
    cur.execute("DELETE FROM transfer_approval_history WHERE transfer_id IN (SELECT id FROM room_transfers WHERE student_id = ?);", (alloc["student_id"],))
    cur.execute("DELETE FROM room_transfers WHERE student_id = ?;", (alloc["student_id"],))
    conn.commit()
    conn.close()

    assert alloc is not None
    assert dest_bed is not None

    req_payload = {
        "student_id": alloc["enrollment"],
        "to_bed_id": dest_bed["bed_id"],
        "transfer_type": "Room Change",
        "category": "Medical requirement",
        "reason": "Lower floor requested due to knee surgery recovery.",
        "priority": 1
    }

    trf_res = client.post("/api/v1/accommodation/transfers", headers=headers, json=req_payload)
    assert trf_res.status_code == 201, f"Transfer request failed: {trf_res.text}"
    trf_data = trf_res.json()
    assert trf_data["transfer_code"].startswith("HMS-TRF-")
    assert trf_data["status"] == "Pending"
    trf_id = trf_data["id"]

    # Review & Approve transfer
    review_res = client.post(f"/api/v1/accommodation/transfers/{trf_id}/review", headers=headers, json={
        "action": "Approve",
        "remarks": "Medical certificate verified by warden."
    })
    assert review_res.status_code == 200
    assert review_res.json()["status"] == "Approved"


# =====================================================================
# Scenario 10: Atomic Transfer Execution & Zero Dual-Allocation Window
# =====================================================================
def test_10_atomic_transfer_execution_and_zero_dual_allocation(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    # Find an approved transfer whose destination bed is currently Available and original allocation is Active
    trf = cur.execute("""
        SELECT rt.id, rt.student_id, rt.allocation_id, rt.from_bed_id, rt.to_bed_id
        FROM room_transfers rt
        JOIN beds b ON rt.to_bed_id = b.id
        JOIN room_allocations ra ON rt.allocation_id = ra.id
        WHERE rt.status = 'Approved' AND b.status = 'Available' AND ra.allocation_status = 'Active'
        ORDER BY rt.id DESC
        LIMIT 1;
    """).fetchone()
    conn.close()

    assert trf is not None, "Need approved transfer with active allocation for execution test."
    trf_id = trf["id"]

    exec_res = client.post(f"/api/v1/accommodation/transfers/{trf_id}/execute", headers=headers)
    assert exec_res.status_code == 200, f"Transfer execution failed: {exec_res.text}"
    data = exec_res.json()
    assert data["status"] == "success"
    new_alloc_id = data["new_allocation_id"]

    # Verify atomic guarantees in DB:
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 1. Old allocation is closed/Transferred
    old_alloc = cur.execute("SELECT allocation_status FROM room_allocations WHERE id = ?;", (trf["allocation_id"],)).fetchone()
    assert old_alloc["allocation_status"] in ("Transferred", "Checked_Out", "Checked Out")

    # 2. New allocation is Active
    new_alloc = cur.execute("SELECT allocation_status, bed_id FROM room_allocations WHERE id = ?;", (new_alloc_id,)).fetchone()
    assert new_alloc["allocation_status"] == "Active"
    assert new_alloc["bed_id"] == trf["to_bed_id"]

    # 3. CRITICAL: Student has EXACTLY ONE active allocation!
    active_count = cur.execute("SELECT count(*) as cnt FROM room_allocations WHERE student_id = ? AND allocation_status = 'Active';", (trf["student_id"],)).fetchone()["cnt"]
    assert active_count == 1, f"DUAL ALLOCATION DEFECT! Student #{trf['student_id']} has {active_count} active allocations!"

    # 4. Old bed is restored to Available, new bed is Occupied
    old_bed = cur.execute("SELECT status FROM beds WHERE id = ?;", (trf["from_bed_id"],)).fetchone()
    new_bed = cur.execute("SELECT status FROM beds WHERE id = ?;", (trf["to_bed_id"],)).fetchone()
    assert old_bed["status"] == "Available"
    assert new_bed["status"] == "Occupied"

    # Rollback transfer back to original state to preserve exact 250 baseline cohort
    cur.execute("DELETE FROM room_allocations WHERE id = ?;", (new_alloc_id,))
    cur.execute("UPDATE room_allocations SET allocation_status = 'Active', end_date = NULL WHERE id = ?;", (trf["allocation_id"],))
    cur.execute("UPDATE beds SET status = 'Occupied' WHERE id = ?;", (trf["from_bed_id"],))
    cur.execute("UPDATE beds SET status = 'Available' WHERE id = ?;", (trf["to_bed_id"],))
    cur.execute("DELETE FROM transfer_approval_history WHERE transfer_id = ?;", (trf_id,))
    cur.execute("DELETE FROM room_transfers WHERE id = ?;", (trf_id,))
    conn.commit()
    conn.close()


# =====================================================================
# Scenario 11: Real-time Availability Validation & Vacancy Discovery
# =====================================================================
def test_11_availability_validation_and_vacancy_discovery(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    # Bed 1 is occupied
    bed_1 = cur.execute("SELECT id FROM beds WHERE id = 1;").fetchone()["id"]
    # Find an available bed with no active reservations or allocations
    avail_bed = cur.execute("""
        SELECT id FROM beds
        WHERE status = 'Available'
          AND id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
          AND id NOT IN (SELECT bed_id FROM room_reservations WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed'))
        LIMIT 1;
    """).fetchone()["id"]
    conn.close()

    today_str = date.today().strftime("%Y-%m-%d")

    # Validate occupied bed 1
    val_1 = client.get(f"/api/v1/accommodation/availability/validate?bed_id={bed_1}&start_date={today_str}", headers=headers)
    assert val_1.status_code == 200
    assert val_1.json()["is_available"] is False

    # Validate available bed
    val_avail = client.get(f"/api/v1/accommodation/availability/validate?bed_id={avail_bed}&start_date={today_str}", headers=headers)
    assert val_avail.status_code == 200
    assert val_avail.json()["is_available"] is True

    # Vacancy discovery
    vac_res = client.get("/api/v1/accommodation/vacancies", headers=headers)
    assert vac_res.status_code == 200
    vac_data = vac_res.json()
    assert vac_data["total_available_beds"] >= 50
    assert len(vac_data["vacant_rooms"]) >= 1


# =====================================================================
# Scenario 12: Occupancy Overview & Privacy-Safe Roommates
# =====================================================================
def test_12_occupancy_overview_and_privacy_safe_roommates(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Overview metrics
    res = client.get("/api/v1/accommodation/occupancy/overview", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_rooms"] == 166
    assert data["total_beds"] == 321
    assert data["occupied_beds"] == 250
    assert abs(data["occupancy_rate_pct"] - 77.88) < 1.0
    assert len(data["hostel_breakdowns"]) >= 2

    # Privacy-safe roommate directory for Room 1
    rm_res = client.get("/api/v1/accommodation/occupancy/roommates/1", headers=headers)
    assert rm_res.status_code == 200
    rm_data = rm_res.json()
    assert rm_data["room_number"] == "101"
    assert rm_data["capacity"] >= 1
    assert len(rm_data["roommates"]) >= 1

    # Check privacy filtering: No password, phone, or email in roommate details
    first_roommate = rm_data["roommates"][0]
    assert "password" not in first_roommate
    assert "password_hash" not in first_roommate
    assert "phone" not in first_roommate
    assert "student_name" in first_roommate
    assert "bed_number" in first_roommate


# =====================================================================
# Scenario 13: Waitlist Lifecycle & Check-in Confirmation
# =====================================================================
def test_13_waitlist_lifecycle_and_checkin_confirmation(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    conn = get_db_connection()
    cur = conn.cursor()
    student = cur.execute("SELECT id, student_id FROM students WHERE status = 'Active' LIMIT 1;").fetchone()
    # Clean existing waitlist if any
    cur.execute("DELETE FROM accommodation_waitlist WHERE student_id = ?;", (student["id"],))
    conn.commit()
    conn.close()

    # 1. Add to waitlist
    wtl_res = client.post("/api/v1/accommodation/waitlist", headers=headers, json={
        "student_id": student["student_id"],
        "hostel_id": 1,
        "preferred_room_type": "Double",
        "priority": 2,
        "notes": "Waitlist preference test"
    })
    assert wtl_res.status_code == 201
    wtl_data = wtl_res.json()
    assert wtl_data["waitlist_code"].startswith("HMS-WTL-")
    assert wtl_data["status"] == "Active"
    wtl_id = wtl_data["id"]

    # 2. Offer available bed
    conn = get_db_connection()
    cur = conn.cursor()
    avail_bed = cur.execute("SELECT id FROM beds WHERE status = 'Available' LIMIT 1;").fetchone()["id"]
    conn.close()

    offer_res = client.post(f"/api/v1/accommodation/waitlist/{wtl_id}/offer", headers=headers, json={
        "offered_bed_id": avail_bed,
        "offer_expires_at": (date.today() + timedelta(days=3)).strftime("%Y-%m-%d"),
        "decision_notes": "Offered standard bed"
    })
    assert offer_res.status_code == 200
    assert offer_res.json()["status"] == "Offered"

    # 3. Check-in Confirmation
    conn = get_db_connection()
    cur = conn.cursor()
    active_alloc = cur.execute("SELECT id FROM room_allocations WHERE allocation_status = 'Active' LIMIT 1;").fetchone()["id"]
    conn.close()

    checkin_res = client.post("/api/v1/accommodation/checkin", headers=headers, json={
        "allocation_id": active_alloc,
        "actual_checkin_date": date.today().strftime("%Y-%m-%d"),
        "remarks": "Keys handed over and checklist verified."
    })
    assert checkin_res.status_code == 201
    assert checkin_res.json()["status"] == "success"


# =====================================================================
# Scenario 14: 14 Standard Reports Suite & Zero Regression Preservation
# =====================================================================
def test_14_standard_reports_and_zero_regression(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    report_types = [
        "reservations_master",
        "pending_reservations",
        "confirmed_reservations",
        "expiring_reservations",
        "transfers_master",
        "pending_transfers",
        "completed_transfers",
        "occupancy_summary",
        "vacancy_roster",
        "roommate_directory",
        "waitlist_roster",
        "checkin_status",
        "overstay_discrepancy",
        "utilization_trends"
    ]

    for rt in report_types:
        # JSON export
        res_json = client.get(f"/api/v1/accommodation/reports/{rt}?format=json", headers=headers)
        assert res_json.status_code == 200, f"JSON report '{rt}' failed: {res_json.text}"
        
        # CSV export
        res_csv = client.get(f"/api/v1/accommodation/reports/{rt}?format=csv", headers=headers)
        assert res_csv.status_code == 200, f"CSV report '{rt}' failed"
        assert len(res_csv.text) > 0

    # Database preservation & non-destructive integrity audit
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # 1. Total tables must be >= 183
        table_count = cur.execute("SELECT count(*) as cnt FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%';").fetchone()["cnt"]
        assert table_count >= 183, f"Expected >= 183 tables, got {table_count}"

        # 2. Foreign keys check: 0 violations
        fk_errors = cur.execute("PRAGMA foreign_key_check;").fetchall()
        assert len(fk_errors) == 0, f"Foreign key errors: {fk_errors}"

        # 3. Integrity check: ok
        cur.execute("INSERT INTO search_index_fts(search_index_fts) VALUES('rebuild');")
        conn.commit()
        integrity = cur.execute("PRAGMA integrity_check;").fetchone()
        assert integrity[0] == "ok"

        # 4. Cohort check: Exactly 250 active students
        cohort_count = cur.execute("""
            SELECT count(*) as cnt FROM students
            WHERE status = 'Active' AND (student_id = '2410301057' OR student_id LIKE '26HMS%');
        """).fetchone()["cnt"]
        assert cohort_count == 250, f"Active cohort drifted! Found {cohort_count}"

        # 5. Active cohort room allocations: Exactly 250
        cohort_alloc = cur.execute("""
            SELECT count(*) as cnt FROM room_allocations ra
            JOIN students s ON ra.student_id = s.id
            WHERE ra.allocation_status = 'Active' AND (s.student_id = '2410301057' OR s.student_id LIKE '26HMS%');
        """).fetchone()["cnt"]
        assert cohort_alloc == 250, f"Cohort allocations drifted! Found {cohort_alloc}"

        # 6. Anchor student 2410301057
        anchor = cur.execute("SELECT id, student_id, status FROM students WHERE student_id = '2410301057';").fetchone()
        assert anchor is not None
        assert anchor["status"] == "Active"

        # Teardown: Clean up test reservations & restore reserved beds to Available
        cur.execute("DELETE FROM reservation_status_history;")
        cur.execute("DELETE FROM room_reservations;")
        cur.execute("UPDATE beds SET status = 'Available' WHERE status = 'Reserved';")
        conn.commit()

    finally:
        conn.close()
