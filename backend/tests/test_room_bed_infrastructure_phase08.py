"""Comprehensive Verification Test Suite for Phase 08:
Advanced Room, Bed, Infrastructure & Facility Management Module (M3.1)

14 Rigorous Test Scenarios:
1. Full 7-Tier Physical Infrastructure Hierarchy Traversal
2. Room Configuration & Poka-Yoke Capacity Protection
3. Bed Operational States & Transition Validation
4. Facility Blocking with Active Allocation Detection
5. Facility Unblocking & Operational Status Restoration
6. Facility Operational Status History Audit Trail
7. Infrastructure Condition Inspection Recording
8. Automatic Maintenance Task Creation for Critical Risk Inspections
9. Infrastructure Inspection Lifecycle & Status Updates
10. Room Amenities Inventory CRUD & Baseline Census
11. Real Database-Driven Capacity & Utilization Analytics Engine
12. Standard Infrastructure Reports Suite (JSON & CSV Export)
13. Security RBAC Default-Deny & Scope Protection
14. Database Architecture Preservation: 178 Tables, 0 FK Violations, 250 Active Cohort
"""

import os
import pytest
from starlette.testclient import TestClient

from backend.app.database.connection import get_db_connection
from backend.app.main import app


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
def warden_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "warden", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def student_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "rohan", "password": "Password123!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


# =====================================================================
# Scenario 1: Full 7-Tier Physical Infrastructure Hierarchy Traversal
# =====================================================================
def test_01_hierarchy_traversal(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    res = client.get("/api/v1/infrastructure/hierarchy", headers=headers)
    assert res.status_code == 200, f"Failed hierarchy fetch: {res.text}"
    data = res.json()
    assert "hierarchy" in data
    tree = data["hierarchy"]
    assert "children" in tree
    campuses = tree["children"]
    assert len(campuses) >= 1
    
    # Verify hostel tier in active campus
    active_campus = next((c for c in campuses if len(c.get("children", [])) > 0), campuses[0])
    hostels = active_campus.get("children", [])
    assert len(hostels) >= 1
    
    # Verify categories endpoint
    cat_res = client.get("/api/v1/infrastructure/categories", headers=headers)
    assert cat_res.status_code == 200
    categories = cat_res.json()
    assert len(categories) >= 8
    category_codes = [c["code"] for c in categories]
    assert "HOSTEL" in category_codes
    assert "ACADEMIC" in category_codes
    assert "DINING" in category_codes


# =====================================================================
# Scenario 2: Room Configuration & Poka-Yoke Capacity Protection
# =====================================================================
def test_02_room_configuration_and_poka_yoke_capacity_protection(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Room 2 (Room 102) has 2 active occupants
    # Attempting to reduce capacity to 1 should be BLOCKED with HTTP 400 (Poka-Yoke)
    res = client.patch(
        "/api/v1/infrastructure/rooms/2/configure",
        headers=headers,
        json={"capacity": 1}
    )
    assert res.status_code == 400, f"Poka-Yoke failed! Should have rejected capacity 1: {res.text}"
    assert "cannot reduce capacity" in res.text.lower() or "active occupants" in res.text.lower()

    # Valid reconfiguration of accessibility, occupancy type, and base fee
    valid_res = client.patch(
        "/api/v1/infrastructure/rooms/2/configure",
        headers=headers,
        json={
            "accessibility_type": "Wheelchair_Accessible",
            "occupancy_type": "Shared",
            "base_fee": 5200.0,
            "special_purpose": "Accessible Unit Floor 1"
        }
    )
    assert valid_res.status_code == 200, f"Valid room config failed: {valid_res.text}"
    updated = valid_res.json()
    assert updated["accessibility_type"] == "Wheelchair_Accessible"
    assert updated["occupancy_type"] == "Shared"
    assert updated["base_fee"] == 5200.0


# =====================================================================
# Scenario 3: Bed Operational States & Transition Validation
# =====================================================================
def test_03_bed_operational_states(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Pick bed 1113 (available bed)
    res = client.patch(
        "/api/v1/infrastructure/beds/1113/configure",
        headers=headers,
        json={
            "bed_category": "Orthopedic",
            "bed_condition": "Excellent",
            "status": "Temporarily Unavailable"
        }
    )
    assert res.status_code == 200, f"Bed config failed: {res.text}"
    data = res.json()
    assert data["bed_category"] == "Orthopedic"
    assert data["status"] == "Temporarily Unavailable"
    
    # Transition to Available
    res2 = client.patch(
        "/api/v1/infrastructure/beds/1113/configure",
        headers=headers,
        json={"status": "Available"}
    )
    assert res2.status_code == 200
    assert res2.json()["status"] == "Available"

    # Reject invalid status
    res_invalid = client.patch(
        "/api/v1/infrastructure/beds/1113/configure",
        headers=headers,
        json={"status": "InvalidStatusXYZ"}
    )
    assert res_invalid.status_code in (400, 422)


# =====================================================================
# Scenario 4: Facility Blocking with Active Allocation Detection
# =====================================================================
def test_04_facility_blocking_active_allocation_detection(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Clean any active block on room 1 before testing
    existing = client.get("/api/v1/infrastructure/blocks?entity_type=room&status=Active", headers=headers).json()
    for b in existing:
        if b["entity_id"] == 1:
            client.post(f"/api/v1/infrastructure/blocks/{b['id']}/resolve", headers=headers, json={"unblock_remarks": "Cleaned before test."})

    # Room 1 has active allocations
    payload = {
        "entity_type": "room",
        "entity_id": 1,
        "reason": "Plumbing emergency: severe pipe leakage requiring ceiling access",
        "block_type": "Maintenance",
        "effective_date": "2026-11-16",
        "expected_restoration_date": "2026-11-20"
    }
    res = client.post("/api/v1/infrastructure/blocks", headers=headers, json=payload)
    assert res.status_code == 201, f"Failed to block facility: {res.text}"
    block = res.json()
    assert block["status"] == "Active"
    assert block["has_active_allocations_impact"] is True
    assert block["affected_students_count"] >= 1
    assert "block_reference" in block

    # Verify room operational status was transitioned to Blocked
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT status FROM rooms WHERE id = 1")
        row = cur.fetchone()
        assert row["status"] == "Blocked"
    finally:
        conn.close()


# =====================================================================
# Scenario 5: Facility Unblocking & Operational Status Restoration
# =====================================================================
def test_05_facility_unblocking_and_restoration(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # List blocks to find the active block on room 1
    res = client.get("/api/v1/infrastructure/blocks?entity_type=room&status=Active", headers=headers)
    assert res.status_code == 200
    blocks = res.json()
    assert len(blocks) >= 1
    block_id = blocks[0]["id"]
    
    # Resolve the block
    resolve_res = client.post(
        f"/api/v1/infrastructure/blocks/{block_id}/resolve",
        headers=headers,
        json={"unblock_remarks": "Pipe replaced and pressure tested successfully."}
    )
    assert resolve_res.status_code == 200, f"Failed resolving block: {resolve_res.text}"
    resolved = resolve_res.json()
    assert resolved["status"] == "Resolved"
    assert resolved["unblock_remarks"] == "Pipe replaced and pressure tested successfully."
    assert resolved["actual_restoration_date"] is not None

    # Verify room restored to Occupied (since it has active allocations)
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT status FROM rooms WHERE id = 1")
        row = cur.fetchone()
        assert row["status"] in ("Occupied", "Available", "Full", "Partially_Occupied")
    finally:
        conn.close()


# =====================================================================
# Scenario 6: Facility Operational Status History Audit Trail
# =====================================================================
def test_06_operational_status_history(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    res = client.get("/api/v1/infrastructure/status-history?entity_type=room&entity_id=1", headers=headers)
    assert res.status_code == 200, f"Failed status history fetch: {res.text}"
    history = res.json()
    assert len(history) >= 2  # At least the block and unblock
    new_statuses = [h["new_status"] for h in history]
    assert "Blocked" in new_statuses


# =====================================================================
# Scenario 7: Infrastructure Condition Inspection Recording
# =====================================================================
def test_07_infrastructure_inspection_recording(client, warden_token):
    headers = {"Authorization": f"Bearer {warden_token}"}
    payload = {
        "entity_type": "room",
        "entity_id": 2,
        "inspection_date": "2026-11-16",
        "condition_rating": "Good",
        "risk_level": "Low",
        "cleanliness_score": 4,
        "safety_compliance_score": 5,
        "findings": "Room in clean state; ventilation functional; emergency egress clear.",
        "defects_identified": "Minor scuff mark near study desk.",
        "recommended_action": "Touch-up paint during term break."
    }
    res = client.post("/api/v1/infrastructure/inspections", headers=headers, json=payload)
    assert res.status_code == 201, f"Failed to record inspection: {res.text}"
    insp = res.json()
    assert insp["inspection_code"].startswith("INSP-")
    assert insp["condition_rating"] == "Good"
    assert insp["risk_level"] == "Low"
    assert insp["status"] == "Completed"


# =====================================================================
# Scenario 8: Automatic Maintenance Task Creation for Critical Risk
# =====================================================================
def test_08_critical_inspection_auto_maintenance_task(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    payload = {
        "entity_type": "room",
        "entity_id": 3,
        "inspection_date": "2026-11-16",
        "condition_rating": "Critical",
        "risk_level": "Critical",
        "cleanliness_score": 2,
        "safety_compliance_score": 1,
        "findings": "Exposed electrical socket with visible scorch marks. Immediate hazard.",
        "defects_identified": "Burnt wiring harness and cracked junction box.",
        "recommended_action": "Urgent electrician dispatch to isolate fuse and replace wiring."
    }
    res = client.post("/api/v1/infrastructure/inspections", headers=headers, json=payload)
    assert res.status_code == 201, f"Critical inspection failed: {res.text}"
    insp = res.json()
    assert insp["condition_rating"] == "Critical"
    assert insp["maintenance_task_id"] is not None, "Critical inspection MUST automatically spawn a maintenance task!"
    
    # Verify maintenance task was created in maintenance_tasks table
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, priority, status FROM maintenance_tasks WHERE id = ?", (insp["maintenance_task_id"],))
        task = cur.fetchone()
        assert task is not None
        assert "Remediate" in task["title"] or "Critical" in task["title"]
        assert task["priority"] in ("Critical", "High")
    finally:
        conn.close()


# =====================================================================
# Scenario 9: Infrastructure Inspection Lifecycle & Status Updates
# =====================================================================
def test_09_inspection_update(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    res = client.get("/api/v1/infrastructure/inspections?entity_type=room", headers=headers)
    assert res.status_code == 200
    inspections = res.json()
    assert len(inspections) >= 1
    insp_id = inspections[0]["id"]

    update_res = client.put(
        f"/api/v1/infrastructure/inspections/{insp_id}",
        headers=headers,
        json={
            "status": "Follow_Up_Required",
            "findings": "Verified follow up required post maintenance."
        }
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["status"] == "Follow_Up_Required"


# =====================================================================
# Scenario 10: Room Amenities Inventory CRUD & Baseline Census
# =====================================================================
def test_10_room_amenities_crud(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    # Verify baseline seeded amenities for room 1
    res = client.get("/api/v1/infrastructure/rooms/1/amenities", headers=headers)
    assert res.status_code == 200, f"Failed to list amenities: {res.text}"
    amenities = res.json()
    assert len(amenities) >= 5, f"Expected 5 baseline amenities in room 1, found {len(amenities)}"
    item_names = [a["item_name"] for a in amenities]
    assert "Single Steel Cot Frame" in item_names
    assert "Coir Orthopedic Mattress" in item_names
    assert "Engineered Wood Study Desk" in item_names
    assert "Ceiling Fan 1200mm 5-Speed" in item_names
    assert "LED Batten 20W DayWhite" in item_names

    # Add a new amenity item
    import uuid
    chair_code = f"AM-CHR-{uuid.uuid4().hex[:6].upper()}"
    create_res = client.post(
        "/api/v1/infrastructure/rooms/1/amenities",
        headers=headers,
        json={
            "item_code": chair_code,
            "item_name": "Ergonomic Study Chair",
            "category": "Furniture",
            "quantity": 2,
            "condition_rating": "Excellent",
            "responsible_department": "Maintenance",
            "asset_tag": "AST-RM101-CHR",
            "maintenance_status": "Operational"
        }
    )
    assert create_res.status_code == 201, f"Failed to add amenity: {create_res.text}"
    new_item = create_res.json()
    item_id = new_item["id"]
    assert new_item["item_code"] == chair_code

    # Update amenity
    update_res = client.put(
        f"/api/v1/infrastructure/amenities/{item_id}",
        headers=headers,
        json={"condition_rating": "Good", "notes": "Inspected and stable."}
    )
    assert update_res.status_code == 200
    assert update_res.json()["condition_rating"] == "Good"

    # Delete/deactivate amenity
    del_res = client.delete(f"/api/v1/infrastructure/amenities/{item_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"


# =====================================================================
# Scenario 11: Real Database-Driven Capacity & Utilization Analytics Engine
# =====================================================================
def test_11_real_database_capacity_utilization_analytics(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    res = client.get("/api/v1/infrastructure/analytics/overview", headers=headers)
    assert res.status_code == 200, f"Analytics failed: {res.text}"
    data = res.json()
    
    assert data["total_rooms"] == 166
    assert data["total_beds"] == 321
    assert data["occupied_beds"] == 250
    assert data["available_beds"] == 71
    assert abs(data["occupancy_rate_pct"] - 77.88) < 1.0
    assert abs(data["utilization_rate_pct"] - 77.88) < 1.0
    
    assert "condition_distribution" in data
    assert "hostel_breakdowns" in data
    assert len(data["hostel_breakdowns"]) >= 2
    assert "campus_breakdowns" in data


# =====================================================================
# Scenario 12: Standard Infrastructure Reports Suite (JSON & CSV Export)
# =====================================================================
def test_12_standard_infrastructure_reports(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}
    
    report_types = [
        "institutional_inventory",
        "campus_infrastructure",
        "hostel_capacity",
        "building_floor",
        "room_master",
        "bed_inventory",
        "occupancy_availability",
        "room_utilization",
        "hostel_utilization",
        "blocked_unavailable",
        "infrastructure_condition",
        "inspection_history",
        "room_amenities",
        "capacity_discrepancies",
    ]
    
    for rtype in report_types:
        # JSON format
        res_json = client.get(f"/api/v1/infrastructure/reports/{rtype}?format=json", headers=headers)
        assert res_json.status_code == 200, f"Failed JSON report for {rtype}: {res_json.text}"
        jdata = res_json.json()
        assert jdata["report_type"] == rtype
        assert "rows" in jdata
        assert jdata["row_count"] >= 0
        if rtype in ("institutional_inventory", "campus_infrastructure", "hostel_capacity", "room_master", "bed_inventory", "room_amenities"):
            assert jdata["row_count"] >= 1
        
        # CSV format
        res_csv = client.get(f"/api/v1/infrastructure/reports/{rtype}?format=csv", headers=headers)
        assert res_csv.status_code == 200, f"Failed CSV report for {rtype}: {res_csv.text}"
        assert "text/csv" in res_csv.headers["content-type"]
        if jdata["row_count"] >= 1:
            assert len(res_csv.text.splitlines()) >= 2  # Header + at least one row


# =====================================================================
# Scenario 13: Security RBAC Default-Deny & Scope Protection
# =====================================================================
def test_13_security_and_rbac_guards(client, student_token):
    headers = {"Authorization": f"Bearer {student_token}"}
    
    # Student attempting to block a room must be denied (403 Forbidden)
    res_block = client.post(
        "/api/v1/infrastructure/blocks",
        headers=headers,
        json={"entity_type": "room", "entity_id": 1, "reason": "Student attempt", "block_type": "Maintenance"}
    )
    assert res_block.status_code == 403, f"Expected 403 for student blocking facility, got {res_block.status_code}"

    # Student attempting to delete amenity must be denied (403 Forbidden)
    res_amenity = client.delete("/api/v1/infrastructure/amenities/1", headers=headers)
    assert res_amenity.status_code == 403, f"Expected 403 for student deleting amenity, got {res_amenity.status_code}"

    # Unauthenticated request must be denied (401 Unauthorized)
    res_unauth = client.get("/api/v1/infrastructure/categories")
    assert res_unauth.status_code == 401


# =====================================================================
# Scenario 14: Database Preservation: 178 Tables, 0 FK Violations, 250 Active Cohort
# =====================================================================
def test_14_database_preservation_and_zero_regression():
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # 1. Total tables must be >= 177
        cur.execute("SELECT count(*) as cnt FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
        table_count = cur.fetchone()["cnt"]
        assert table_count >= 177, f"Expected >= 177 tables, got {table_count}"
        
        # 2. PRAGMA foreign_key_check must return 0 violations
        cur.execute("PRAGMA foreign_key_check")
        fk_errors = cur.fetchall()
        assert len(fk_errors) == 0, f"Foreign key check failed with errors: {fk_errors}"
        
        # 3. PRAGMA integrity_check must be ok
        cur.execute("PRAGMA integrity_check")
        integrity = cur.fetchone()
        assert integrity[0] == "ok", f"Integrity check failed: {integrity}"
        
        # 4. Cohort check: Exactly 250 active students (2410301057 + 26HMS002-26HMS250)
        cur.execute("""
            SELECT count(*) as cnt FROM students 
            WHERE status = 'Active' 
              AND (student_id = '2410301057' OR student_id LIKE '26HMS%')
        """)
        active_students = cur.fetchone()["cnt"]
        assert active_students == 250, f"Active cohort altered! Expected 250, got {active_students}"
        
        # 5. Room allocations check: Exactly 250 active bed allocations for cohort
        cur.execute("""
            SELECT count(*) as cnt FROM room_allocations ra
            JOIN students s ON ra.student_id = s.id
            WHERE ra.allocation_status = 'Active'
              AND (s.student_id = '2410301057' OR s.student_id LIKE '26HMS%')
        """)
        active_allocations = cur.fetchone()["cnt"]
        assert active_allocations == 250, f"Active cohort allocations count altered! Expected 250, got {active_allocations}"
        
        cur.execute("SELECT count(*) as cnt FROM room_allocations WHERE allocation_status = 'Active'")
        total_active_alloc = cur.fetchone()["cnt"]
        assert total_active_alloc >= 250, f"Total active allocations regression! Expected >= 250, got {total_active_alloc}"
        
        # 6. Specific anchor student 2410301057 check
        cur.execute("SELECT id, student_id, first_name, status FROM students WHERE student_id = '2410301057'")
        anchor = cur.fetchone()
        assert anchor is not None, "Anchor student 2410301057 missing!"
        assert anchor["status"] == "Active"
    finally:
        conn.close()
