"""
Phase 11 Test Suite: Advanced Fee Structure, Billing & Invoice Management
Verifies:
- Configurable fee categories & duplicate prevention
- Advanced fee structures & controlled versioning
- Student fee assignment (individual & bulk)
- Billing period & idempotent billing run execution
- Installment scheduling & reconciliation
- Late fee rules & penalty assessments
- Maker-checker fee adjustments & discounts
- Payment allocation & status transitions
- Invoice lifecycle state machine with Poka-Yoke controls
- Student portal & financial clearance integration
- 18 operational reports in JSON and CSV
- 250-student cohort preservation & zero regression
"""
import pytest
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
    assert res.status_code == 200, f"Superadmin login failed: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def accountant_token(client):
    res = client.post("/api/v1/auth/login", json={"username_or_email": "accountant", "password": "Password123!"})
    assert res.status_code == 200, f"Accountant login failed: {res.text}"
    return res.json()["access_token"]


# =============================================================================
# Scenario 01: Fee Category Configuration & Duplicate Prevention
# =============================================================================
def test_01_fee_category_configuration_and_duplicate_prevention(client, accountant_token):
    import uuid
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # 1. List existing seeded categories
    res = client.get("/api/v1/billing/categories", headers=headers)
    assert res.status_code == 200
    cats = res.json()
    assert len(cats) >= 12
    codes = {c["category_code"] for c in cats}
    assert "FC-ACAD-TUI" in codes
    assert "FC-HOSTEL-ACCOM" in codes
    assert "FC-MESS-MONTH" in codes

    # 2. Create new category with unique code
    test_code = f"FC-TEST-{uuid.uuid4().hex[:6].upper()}"
    payload = {
        "category_code": test_code,
        "name": "High-Speed WiFi Amenity Fee",
        "category_type": "Other",
        "description": "High-bandwidth campus WiFi access",
        "accounting_code": "ACC-5001"
    }
    res_create = client.post("/api/v1/billing/categories", json=payload, headers=headers)
    assert res_create.status_code in (200, 201)
    data = res_create.json()
    assert data["category_code"] == test_code
    assert data["is_active"] == 1

    # 3. Duplicate prevention: Poka-Yoke 409 Conflict
    res_dup = client.post("/api/v1/billing/categories", json=payload, headers=headers)
    assert res_dup.status_code == 409, "Duplicate category code must return 409 Conflict"

    # 4. Update category
    cat_id = data["id"]
    res_upd = client.put(f"/api/v1/billing/categories/{cat_id}", json={"name": "Dedicated WiFi Service"}, headers=headers)
    assert res_upd.status_code == 200
    assert res_upd.json()["name"] == "Dedicated WiFi Service"


# =============================================================================
# Scenario 02: Advanced Fee Structure Creation & Controlled Versioning
# =============================================================================
def test_02_advanced_fee_structure_creation_and_versioning_protection(client, accountant_token, superadmin_token):
    headers_acc = {"Authorization": f"Bearer {accountant_token}"}

    # 1. Create fee structure with components
    payload = {
        "name": "B.Tech Semester 5 Hostel Deluxe Fee",
        "fee_category": "Hostel Accommodation Fee",
        "academic_year": "2026-27",
        "semester": "5th",
        "room_type": "Single",
        "amount_paise": 7500000,  # 75,000 INR
        "payment_frequency": "Semester",
        "components": [
            {"name": "Room Rent", "amount_paise": 5000000, "is_mandatory": True},
            {"name": "Utility Charges", "amount_paise": 1500000, "is_mandatory": True},
            {"name": "Maintenance Deposit", "amount_paise": 1000000, "is_refundable": True}
        ]
    }
    res = client.post("/api/v1/billing/structures", json=payload, headers=headers_acc)
    assert res.status_code in (200, 201), f"Create structure failed: {res.text}"
    fs = res.json()
    assert fs["code"].startswith("HMS-FS-")
    assert fs["version"] == 1
    assert len(fs["components"]) == 3
    assert len(fs["versions"]) == 1
    fs_id = fs["id"]

    # 2. Update without invoices: updates version 1 in place
    res_upd = client.put(f"/api/v1/billing/structures/{fs_id}", json={"description": "Deluxe single room plan"}, headers=headers_acc)
    assert res_upd.status_code == 200
    assert res_upd.json()["version"] == 1

    # 3. Issue an invoice against this structure
    conn = get_db_connection()
    st_row = conn.execute("SELECT id FROM students WHERE status = 'Active' LIMIT 1").fetchone()
    conn.close()
    st_id = st_row["id"]

    inv_res = client.post("/api/v1/fees/invoices", json={
        "student_id": st_id,
        "fee_structure_id": fs_id,
        "issue_date": "2026-11-01",
        "due_date": "2026-11-20",
        "total_amount": 75000.0
    }, headers=headers_acc)
    assert inv_res.status_code in (200, 201)

    # 4. Now modify amount_paise: Poka-Yoke creates Version 2 to protect historical invoice!
    res_v2 = client.put(f"/api/v1/billing/structures/{fs_id}", json={
        "amount_paise": 8000000,  # 80,000 INR
        "change_summary": "Revised utility rates for new intake"
    }, headers=headers_acc)
    assert res_v2.status_code == 200
    updated_fs = res_v2.json()
    assert updated_fs["version"] == 2
    assert len(updated_fs["versions"]) == 2
    assert updated_fs["versions"][0]["version_number"] == 2


# =============================================================================
# Scenario 03: Fee Component Configuration & Decimal Safety
# =============================================================================
def test_03_fee_component_configuration_and_paise_accuracy(client, accountant_token):
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # Retrieve structure created in test_02
    res_list = client.get("/api/v1/billing/structures", headers=headers)
    assert res_list.status_code == 200
    structures = res_list.json()
    assert len(structures) > 0
    fs_id = structures[0]["id"]

    res_get = client.get(f"/api/v1/billing/structures/{fs_id}", headers=headers)
    assert res_get.status_code == 200
    comps = res_get.json()["components"]
    for c in comps:
        assert isinstance(c["amount_paise"], int)
        assert c["amount_paise"] > 0
        assert "currency" in c
        assert "is_mandatory" in c


# =============================================================================
# Scenario 04: Individual & Bulk Student Fee Assignment
# =============================================================================
def test_04_individual_and_bulk_student_fee_assignment(client, accountant_token):
    import uuid
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # Create fresh unique structure for assignment test
    fs_res = client.post("/api/v1/billing/structures", json={
        "name": f"Assignment Test Structure {uuid.uuid4().hex[:6]}",
        "fee_category": "Academic Fee",
        "academic_year": "2026-27",
        "amount_paise": 5000000,
        "payment_frequency": "Semester"
    }, headers=headers)
    assert fs_res.status_code in (200, 201)
    fs_id = fs_res.json()["id"]

    conn = get_db_connection()
    students = conn.execute("SELECT id FROM students WHERE status = 'Active' LIMIT 3").fetchall()
    conn.close()

    st1_id = students[0]["id"]

    # 1. Individual assignment
    payload = {
        "student_id": st1_id,
        "fee_structure_id": fs_id,
        "academic_year": "2026-27",
        "semester": "5th",
        "remarks": "Standard allocation fee structure"
    }
    res_assign = client.post("/api/v1/billing/assignments", json=payload, headers=headers)
    assert res_assign.status_code in (200, 201)
    data = res_assign.json()
    assert data["assignment_code"].startswith("HMS-SFA-")
    assert data["status"] == "Active"

    # 2. Duplicate assignment prevention (409 Conflict)
    res_dup = client.post("/api/v1/billing/assignments", json=payload, headers=headers)
    assert res_dup.status_code == 409

    # 3. Bulk assignment
    st_ids = [s["id"] for s in students]
    bulk_payload = {
        "fee_structure_id": fs_id,
        "academic_year": "2026-27",
        "student_ids": st_ids
    }
    res_bulk = client.post("/api/v1/billing/assignments/bulk", json=bulk_payload, headers=headers)
    assert res_bulk.status_code == 200
    bulk_data = res_bulk.json()
    assert bulk_data["total_eligible"] == 3
    # 1 was already assigned, so skipped_count >= 1
    assert bulk_data["skipped_count"] >= 1
    assert bulk_data["assigned_count"] >= 1


# =============================================================================
# Scenario 05: Billing Period & Billing Cycle Management
# =============================================================================
def test_05_billing_period_and_cycle_management(client, accountant_token):
    headers = {"Authorization": f"Bearer {accountant_token}"}

    payload = {
        "name": "Academic Year 2026-27 Spring Semester Billing",
        "academic_year": "2026-27",
        "cycle_type": "Semester",
        "start_date": "2027-01-01",
        "end_date": "2027-05-31",
        "payment_due_date": "2027-01-20"
    }
    res = client.post("/api/v1/billing/periods", json=payload, headers=headers)
    assert res.status_code in (200, 201)
    data = res.json()
    assert data["period_code"].startswith("BP-")
    assert data["status"] == "Open"

    # List periods
    res_list = client.get("/api/v1/billing/periods?academic_year=2026-27", headers=headers)
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 1


# =============================================================================
# Scenario 06: Billing Run Preview & Idempotent Batch Execution
# =============================================================================
def test_06_billing_run_preview_and_idempotent_execution(client, accountant_token):
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # Find a billing period
    res_p = client.get("/api/v1/billing/periods", headers=headers)
    assert res_p.status_code == 200
    periods = res_p.json()
    assert len(periods) > 0
    bp_id = periods[0]["id"]

    # 1. Preview mode
    prev_payload = {
        "billing_period_id": bp_id,
        "academic_year": "2026-27",
        "is_preview_only": True
    }
    res_prev = client.post("/api/v1/billing/runs/preview", json=prev_payload, headers=headers)
    assert res_prev.status_code == 200
    preview_data = res_prev.json()
    assert preview_data["mode"] == "Preview"
    assert "expected_invoices" in preview_data
    assert "expected_billed_paise" in preview_data

    # 2. Execution mode
    exec_payload = {
        "billing_period_id": bp_id,
        "academic_year": "2026-27",
        "is_preview_only": False
    }
    res_exec = client.post("/api/v1/billing/runs/execute", json=exec_payload, headers=headers)
    assert res_exec.status_code in (200, 201)
    exec_data = res_exec.json()
    assert exec_data["run_code"].startswith("HMS-BRUN-")
    assert exec_data["invoices_generated"] >= 0

    # 3. Idempotency test: Re-running execution generates 0 duplicate invoices
    res_re_exec = client.post("/api/v1/billing/runs/execute", json=exec_payload, headers=headers)
    assert res_re_exec.status_code in (200, 201)
    re_data = res_re_exec.json()
    assert re_data["invoices_generated"] == 0, "Second billing run execution must generate 0 duplicate invoices!"


# =============================================================================
# Scenario 07: Installment Schedule Creation & Balance Reconciliation
# =============================================================================
def test_07_installment_schedule_creation_and_balance_reconciliation(client, accountant_token):
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # Create fresh test invoice
    inv_res = client.post("/api/v1/fees/invoices", json={
        "student_id": 1,
        "issue_date": "2026-11-01",
        "due_date": "2026-11-30",
        "total_amount": 20000.0,
        "items": [{"title": "Installment Test Fee", "amount": 20000.0}]
    }, headers=headers)
    assert inv_res.status_code in (200, 201)
    inv_data = inv_res.json()
    inv_id = inv_data["id"]
    tot_paise = inv_data.get("total_amount_paise") or 2000000

    # 1. Equal 2-installment plan
    payload = {
        "invoice_id": inv_id,
        "plan_type": "Equal",
        "number_of_installments": 2
    }
    res = client.post(f"/api/v1/billing/invoices/{inv_id}/installments", json=payload, headers=headers)
    assert res.status_code in (200, 201), f"Create installments failed: {res.text}"
    data = res.json()
    assert data["total_installments"] == 2
    assert len(data["installment_references"]) == 2

    # Verify installment list
    res_list = client.get(f"/api/v1/billing/invoices/{inv_id}/installments", headers=headers)
    assert res_list.status_code == 200
    ins_list = res_list.json()
    assert len(ins_list) == 2
    sum_due = sum(i["amount_due_paise"] for i in ins_list)
    assert sum_due == tot_paise, "Installment amounts must reconcile exactly to invoice balance!"


# =============================================================================
# Scenario 08: Late Fee Rules & Penalty Assessment Engine
# =============================================================================
def test_08_late_fee_rules_and_penalty_assessment_engine(client, superadmin_token, accountant_token):
    headers_adm = {"Authorization": f"Bearer {superadmin_token}"}
    headers_acc = {"Authorization": f"Bearer {accountant_token}"}

    # 1. Create late fee rule
    rule_payload = {
        "rule_name": "Standard Overdue Fine Policy",
        "calculation_type": "Daily",
        "rate_paise_or_percent": 10000.0,  # 100 INR / day
        "grace_period_days": 0,            # 0 days for deterministic test
        "maximum_cap_paise": 500000        # 5,000 INR cap
    }
    res_rule = client.post("/api/v1/billing/late-fees/rules", json=rule_payload, headers=headers_adm)
    assert res_rule.status_code in (200, 201)
    rule_id = res_rule.json()["id"]

    # 2. Assess late fees on overdue invoices as of future date
    assess_payload = {
        "rule_id": rule_id,
        "as_of_date": "2027-02-01"
    }
    res_assess = client.post("/api/v1/billing/late-fees/assess", json=assess_payload, headers=headers_acc)
    assert res_assess.status_code == 200
    assess_data = res_assess.json()
    assert "invoices_evaluated" in assess_data
    assert "penalties_assessed" in assess_data


# =============================================================================
# Scenario 09: Late Fee Waiver with Executive Justification
# =============================================================================
def test_09_late_fee_waiver_with_justification(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}

    conn = get_db_connection()
    lfa_row = conn.execute("SELECT id FROM late_fee_assessments WHERE status = 'Applied' LIMIT 1").fetchone()
    conn.close()

    if lfa_row:
        lfa_id = lfa_row["id"]
        waiver_payload = {
            "waiver_reason": "Executive waiver granted due to documented medical emergency during exam period."
        }
        res_waive = client.post(f"/api/v1/billing/late-fees/assessments/{lfa_id}/waive", json=waiver_payload, headers=headers)
        assert res_waive.status_code == 200
        data = res_waive.json()
        assert data["status"] == "Waived"
        assert "medical emergency" in data["waiver_reason"]


# =============================================================================
# Scenario 10: Fee Adjustments & Maker-Checker Controls
# =============================================================================
def test_10_fee_adjustments_and_maker_checker_controls(client, accountant_token, superadmin_token):
    headers_acc = {"Authorization": f"Bearer {accountant_token}"}
    headers_adm = {"Authorization": f"Bearer {superadmin_token}"}

    # Create fresh test invoice
    inv_res = client.post("/api/v1/fees/invoices", json={
        "student_id": 1,
        "issue_date": "2026-11-01",
        "due_date": "2026-11-30",
        "total_amount": 15000.0,
        "items": [{"title": "Adjustment Test Fee", "amount": 15000.0}]
    }, headers=headers_acc)
    assert inv_res.status_code in (200, 201)
    inv_id = inv_res.json()["id"]

    # 1. Request adjustment
    req_payload = {
        "invoice_id": inv_id,
        "adjustment_type": "Concession",
        "amount_paise": 500000,  # 5,000 INR
        "reason": "Merit-cum-means approved scholarship concession",
        "supporting_document_ref": "DOC-SCHOL-2026-99"
    }
    res_req = client.post("/api/v1/billing/adjustments", json=req_payload, headers=headers_acc)
    assert res_req.status_code in (200, 201)
    adj_id = res_req.json()["id"]

    # 2. Maker-checker decision: Super Admin approves
    dec_payload = {
        "action": "Approved",
        "decision_notes": "Concession verified and approved by authority."
    }
    res_dec = client.post(f"/api/v1/billing/adjustments/{adj_id}/decision", json=dec_payload, headers=headers_adm)
    assert res_dec.status_code == 200
    dec_data = res_dec.json()
    assert dec_data["approval_status"] == "Approved"


# =============================================================================
# Scenario 11: Payment Allocation & Reconciliation
# =============================================================================
def test_11_payment_allocation_and_status_transitions(client, accountant_token):
    import uuid
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # Create fresh test invoice
    inv_res = client.post("/api/v1/fees/invoices", json={
        "student_id": 1,
        "issue_date": "2026-11-01",
        "due_date": "2026-11-30",
        "total_amount": 10000.0,
        "items": [{"title": "Allocation Test Fee", "amount": 10000.0}]
    }, headers=headers)
    assert inv_res.status_code in (200, 201)
    inv_id = inv_res.json()["id"]
    st_id = 1

    # Record verified payment in existing payment table with unique transaction_id
    txn_code = f"TXN-ALLOC-{uuid.uuid4().hex[:8].upper()}"
    pmt_res = client.post("/api/v1/fees/payments", json={
        "invoice_id": inv_id,
        "student_id": st_id,
        "amount": 1000.0,
        "payment_method": "Bank Transfer",
        "transaction_id": txn_code,
        "notes": "Verified NEFT payment for allocation"
    }, headers=headers)
    assert pmt_res.status_code in (200, 201)
    pmt_id = pmt_res.json()["id"]

    # Allocate payment
    alloc_payload = {
        "payment_id": pmt_id,
        "invoice_id": inv_id,
        "allocated_amount_paise": 100000  # 1,000 INR
    }
    res_alloc = client.post("/api/v1/billing/allocations", json=alloc_payload, headers=headers)
    assert res_alloc.status_code in (200, 201)
    alloc_data = res_alloc.json()
    assert alloc_data["allocated_amount_paise"] == 100000


# =============================================================================
# Scenario 12: Poka-Yoke Invoice Status Lifecycle
# =============================================================================
def test_12_poka_yoke_invoice_status_lifecycle_and_reason_enforcement(client, accountant_token):
    headers = {"Authorization": f"Bearer {accountant_token}"}

    # Create fresh test invoice
    inv_res = client.post("/api/v1/fees/invoices", json={
        "student_id": 1,
        "issue_date": "2026-11-01",
        "due_date": "2026-11-30",
        "total_amount": 5000.0,
        "items": [{"title": "Lifecycle Test Fee", "amount": 5000.0}]
    }, headers=headers)
    assert inv_res.status_code in (200, 201)
    inv_id = inv_res.json()["id"]

    # 1. Poka-Yoke: Cannot mark 'Paid' while balance remains
    res_paid = client.post(f"/api/v1/billing/invoices/{inv_id}/status", json={"new_status": "Paid"}, headers=headers)
    assert res_paid.status_code == 400, "Cannot transition invoice to Paid when unpaid balance remains!"

    # 2. Poka-Yoke: Requires mandatory reason for Cancellation
    res_cancel_noreason = client.post(f"/api/v1/billing/invoices/{inv_id}/status", json={"new_status": "Cancelled"}, headers=headers)
    assert res_cancel_noreason.status_code == 400, "Cancellation requires mandatory reason!"

    # 3. Valid cancellation with reason
    res_cancel = client.post(f"/api/v1/billing/invoices/{inv_id}/status", json={
        "new_status": "Cancelled",
        "reason": "Administrative correction: duplicate structure applied in error"
    }, headers=headers)
    assert res_cancel.status_code == 200
    assert res_cancel.json()["status"] == "Cancelled"


# =============================================================================
# Scenario 13: Student Fee Portal & Financial Clearance Sync
# =============================================================================
def test_13_student_fee_portal_and_financial_clearance_sync(client, superadmin_token):
    headers = {"Authorization": f"Bearer {superadmin_token}"}

    conn = get_db_connection()
    st_row = conn.execute("SELECT id FROM students WHERE status = 'Active' LIMIT 1").fetchone()
    conn.close()
    st_id = st_row["id"]

    # 1. Portal summary
    res_sum = client.get("/api/v1/billing/portal/summary", headers=headers)
    assert res_sum.status_code == 200
    summary = res_sum.json()
    assert "total_invoiced_paise" in summary
    assert "total_outstanding_paise" in summary

    # 2. Portal detailed statement
    res_stmt = client.get(f"/api/v1/billing/portal/statement/{st_id}", headers=headers)
    assert res_stmt.status_code == 200
    stmt = res_stmt.json()
    assert "payment_history" in stmt
    assert "invoices" in stmt

    # 3. Financial clearance check integration (connecting to Phase 10 clearance engine)
    res_clr = client.get(f"/api/v1/billing/clearance/check/{st_id}", headers=headers)
    assert res_clr.status_code == 200
    clr = res_clr.json()
    assert "financial_clearance_status" in clr
    assert clr["financial_clearance_status"] in ("Cleared", "Blocked")


# =============================================================================
# Scenario 14: 18 Operational Reports Suite & Zero Regression
# =============================================================================
def test_14_operational_reports_suite_and_zero_regression(client, accountant_token):
    headers = {"Authorization": f"Bearer {accountant_token}"}

    reports = [
        "fee_structure_master",
        "student_fee_assignment",
        "billing_run",
        "student_invoice_register",
        "outstanding_dues",
        "overdue_invoice",
        "installment_schedule",
        "partial_payment",
        "late_fee_assessment",
        "discount_and_adjustment",
        "payment_allocation",
        "student_fee_statement",
        "hostel_billing",
        "mess_billing",
        "admission_fee",
        "financial_clearance",
        "cancelled_invoice",
        "collection_summary"
    ]

    for rep in reports:
        # JSON export
        res_json = client.get(f"/api/v1/billing/reports/{rep}?format=json", headers=headers)
        assert res_json.status_code == 200, f"Report {rep} (JSON) failed: {res_json.text}"
        data = res_json.json()
        assert "report_type" in data
        assert "records" in data

        # CSV export
        res_csv = client.get(f"/api/v1/billing/reports/{rep}?format=csv", headers=headers)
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

    # Bed capacity check
    occ_beds = conn.execute("SELECT COUNT(*) FROM beds WHERE status = 'Occupied'").fetchone()[0]
    avail_beds = conn.execute("SELECT COUNT(*) FROM beds WHERE status = 'Available'").fetchone()[0]
    assert occ_beds == 250, f"Expected 250 occupied beds, found {occ_beds}"
    assert avail_beds == 71, f"Expected 71 available beds, found {avail_beds}"
    conn.close()
