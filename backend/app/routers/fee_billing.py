"""
Phase 11: Advanced Fee Structure, Billing & Invoice Management Router
Mounted with prefix /api/v1/billing
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status, Response, HTTPException

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.models.fee_billing_dto import (
    FeeCategoryCreate,
    FeeCategoryUpdate,
    FeeComponentCreate,
    AdvancedFeeStructureCreate,
    AdvancedFeeStructureUpdate,
    StudentFeeAssignmentCreate,
    BulkStudentFeeAssignmentCreate,
    BillingPeriodCreate,
    BillingRunExecuteRequest,
    InstallmentScheduleCreate,
    LateFeeRuleCreate,
    LateFeeAssessRequest,
    LateFeeWaiverRequest,
    FeeAdjustmentRequest,
    FeeAdjustmentDecision,
    PaymentAllocationCreate,
    InvoiceStatusUpdateRequest,
)
from backend.app.services.fee_billing_service import FeeBillingService

fee_billing_router = APIRouter(prefix="/api/v1/billing", tags=["Advanced Fee & Billing Engine"])

FINANCE_STAFF = ["super_admin", "admin", "accountant", "hostel_admin"]
EXECUTIVE_ADMIN = ["super_admin", "admin"]


# =============================================================================
# 1. FEE CATEGORIES
# =============================================================================

@fee_billing_router.get("/categories", summary="List fee categories")
def list_fee_categories(
    category_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    institution_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"category_type": category_type, "is_active": is_active, "institution_id": institution_id}
    return FeeBillingService.list_categories(filters)


@fee_billing_router.post("/categories", status_code=status.HTTP_201_CREATED, summary="Create fee category")
def create_fee_category(
    payload: FeeCategoryCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.create_category(payload, user_id)


@fee_billing_router.put("/categories/{cat_id}", summary="Update fee category")
def update_fee_category(
    cat_id: int,
    payload: FeeCategoryUpdate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.update_category(cat_id, payload, user_id)


# =============================================================================
# 2. ADVANCED FEE STRUCTURES & CONTROLLED VERSIONING
# =============================================================================

@fee_billing_router.get("/structures", summary="List fee structures")
def list_fee_structures(
    academic_year: Optional[str] = Query(None),
    fee_category: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    institution_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "academic_year": academic_year,
        "fee_category": fee_category,
        "is_active": is_active,
        "institution_id": institution_id
    }
    return FeeBillingService.list_structures(filters)


@fee_billing_router.post("/structures", status_code=status.HTTP_201_CREATED, summary="Create advanced fee structure")
def create_fee_structure(
    payload: AdvancedFeeStructureCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.create_structure(payload, user_id)


@fee_billing_router.get("/structures/{fs_id}", summary="Get fee structure details with components and versions")
def get_fee_structure(
    fs_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeBillingService.get_structure(fs_id)


@fee_billing_router.put("/structures/{fs_id}", summary="Update fee structure with automatic versioning protection")
def update_fee_structure(
    fs_id: int,
    payload: AdvancedFeeStructureUpdate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.update_structure(fs_id, payload, user_id)


# =============================================================================
# 3. STUDENT FEE ASSIGNMENT ENGINE
# =============================================================================

@fee_billing_router.post("/assignments", status_code=status.HTTP_201_CREATED, summary="Assign fee structure to student")
def assign_student_fee(
    payload: StudentFeeAssignmentCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.assign_student_fee(payload, user_id)


@fee_billing_router.post("/assignments/bulk", summary="Bulk assign fee structure to cohort")
def bulk_assign_fee(
    payload: BulkStudentFeeAssignmentCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.bulk_assign_fee(payload, user_id)


@fee_billing_router.get("/assignments", summary="List student fee assignments")
def list_fee_assignments(
    student_id: Optional[int] = Query(None),
    fee_structure_id: Optional[int] = Query(None),
    academic_year: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "student_id": student_id,
        "fee_structure_id": fee_structure_id,
        "academic_year": academic_year,
        "status": status_filter
    }
    return FeeBillingService.list_assignments(filters)


# =============================================================================
# 4. BILLING PERIODS & BILLING RUN ENGINE
# =============================================================================

@fee_billing_router.post("/periods", status_code=status.HTTP_201_CREATED, summary="Create billing period")
def create_billing_period(
    payload: BillingPeriodCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.create_billing_period(payload, user_id)


@fee_billing_router.get("/periods", summary="List billing periods")
def list_billing_periods(
    academic_year: Optional[str] = Query(None),
    cycle_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"academic_year": academic_year, "cycle_type": cycle_type, "status": status_filter}
    return FeeBillingService.list_billing_periods(filters)


@fee_billing_router.post("/runs/preview", summary="Preview billing run metrics without generating invoices")
def preview_billing_run(
    payload: BillingRunExecuteRequest,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    payload.is_preview_only = True
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.execute_billing_run(payload, user_id)


@fee_billing_router.post("/runs/execute", status_code=status.HTTP_201_CREATED, summary="Execute transactional billing run")
def execute_billing_run(
    payload: BillingRunExecuteRequest,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    payload.is_preview_only = False
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.execute_billing_run(payload, user_id)


# =============================================================================
# 5. INSTALLMENT MANAGEMENT
# =============================================================================

@fee_billing_router.post("/invoices/{invoice_id}/installments", status_code=status.HTTP_201_CREATED, summary="Create installment plan")
def create_installment_schedule(
    invoice_id: int,
    payload: InstallmentScheduleCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    payload.invoice_id = invoice_id
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.create_installment_schedule(payload, user_id)


@fee_billing_router.get("/invoices/{invoice_id}/installments", summary="Get invoice installment schedules")
def get_invoice_installments(
    invoice_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeBillingService.get_invoice_installments(invoice_id)


# =============================================================================
# 6. LATE FEES & PENALTY ASSESSMENTS
# =============================================================================

@fee_billing_router.post("/late-fees/rules", status_code=status.HTTP_201_CREATED, summary="Create late fee rule")
def create_late_fee_rule(
    payload: LateFeeRuleCreate,
    current_user: Dict[str, Any] = Depends(require_roles(EXECUTIVE_ADMIN))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.create_late_fee_rule(payload, user_id)


@fee_billing_router.get("/late-fees/rules", summary="List late fee rules")
def list_late_fee_rules(current_user: Dict[str, Any] = Depends(get_current_user)):
    return FeeBillingService.list_late_fee_rules()


@fee_billing_router.post("/late-fees/assess", summary="Assess late fees on overdue invoices")
def assess_late_fees(
    payload: LateFeeAssessRequest,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.assess_late_fees(payload, user_id)


@fee_billing_router.post("/late-fees/assessments/{assessment_id}/waive", summary="Waive assessed late fee")
def waive_late_fee(
    assessment_id: int,
    payload: LateFeeWaiverRequest,
    current_user: Dict[str, Any] = Depends(require_roles(EXECUTIVE_ADMIN))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.waive_late_fee(assessment_id, payload, user_id)


# =============================================================================
# 7. FEE ADJUSTMENTS (MAKER-CHECKER)
# =============================================================================

@fee_billing_router.post("/adjustments", status_code=status.HTTP_201_CREATED, summary="Request fee adjustment/discount")
def request_fee_adjustment(
    payload: FeeAdjustmentRequest,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.request_adjustment(payload, user_id)


@fee_billing_router.get("/adjustments", summary="List fee adjustments")
def list_fee_adjustments(
    invoice_id: Optional[int] = Query(None),
    student_id: Optional[int] = Query(None),
    approval_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"invoice_id": invoice_id, "student_id": student_id, "approval_status": approval_status}
    return FeeBillingService.list_adjustments(filters)


@fee_billing_router.post("/adjustments/{adj_id}/decision", summary="Maker-Checker decision on adjustment")
def decide_fee_adjustment(
    adj_id: int,
    payload: FeeAdjustmentDecision,
    current_user: Dict[str, Any] = Depends(require_roles(EXECUTIVE_ADMIN))
):
    return FeeBillingService.decide_adjustment(adj_id, payload, current_user)


# =============================================================================
# 8. PAYMENT ALLOCATION & RECONCILIATION
# =============================================================================

@fee_billing_router.post("/allocations", status_code=status.HTTP_201_CREATED, summary="Allocate verified payment to invoice")
def allocate_payment(
    payload: PaymentAllocationCreate,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.allocate_payment(payload, user_id)


# =============================================================================
# 9. INVOICE STATUS LIFECYCLE
# =============================================================================

@fee_billing_router.post("/invoices/{invoice_id}/status", summary="Transition invoice lifecycle status")
def transition_invoice_status(
    invoice_id: int,
    payload: InvoiceStatusUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return FeeBillingService.transition_invoice_status(invoice_id, payload, user_id)


# =============================================================================
# 10. STUDENT FEE PORTAL & STATEMENT
# =============================================================================

@fee_billing_router.get("/portal/summary", summary="Student fee summary portal")
def get_portal_summary(current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user.get("user_id") or current_user.get("id")
    roles = current_user.get("roles", [])

    # If student, find student id
    if "student" in roles:
        from backend.app.database.connection import get_db_connection
        conn = get_db_connection()
        st = conn.execute("SELECT id FROM students WHERE user_id = ?", (user_id,)).fetchone()
        conn.close()
        if not st:
            raise HTTPException(status_code=404, detail="Student profile not found.")
        target_student_id = st["id"]
    else:
        # Default for admin testing
        target_student_id = 1

    return FeeBillingService.get_student_portal_summary(target_student_id)


@fee_billing_router.get("/portal/statement/{student_id}", summary="Detailed student fee ledger statement")
def get_student_fee_statement(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeBillingService.get_student_fee_statement(student_id)


# =============================================================================
# 11. FINANCIAL CLEARANCE INTEGRATION
# =============================================================================

@fee_billing_router.get("/clearance/check/{student_id}", summary="Check student financial clearance status")
def check_financial_clearance(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeBillingService.check_financial_clearance(student_id)


# =============================================================================
# 12. FINANCE DASHBOARD & 18 OPERATIONAL REPORTS
# =============================================================================

@fee_billing_router.get("/dashboard/metrics", summary="Real-time financial dashboard telemetry")
def get_dashboard_metrics(current_user: Dict[str, Any] = Depends(get_current_user)):
    return FeeBillingService.get_dashboard_metrics()


@fee_billing_router.get("/reports/{report_type}", summary="Export standard operational reports in JSON or CSV")
def get_billing_report(
    report_type: str,
    format: str = Query("json", description="json or csv"),
    current_user: Dict[str, Any] = Depends(require_roles(FINANCE_STAFF))
):
    result = FeeBillingService.get_report(report_type, format)
    if format.lower() == "csv":
        return Response(content=result, media_type="text/csv", headers={
            "Content-Disposition": f"attachment; filename=hms_report_{report_type}.csv"
        })
    return result
