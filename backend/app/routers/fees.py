import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status, Response

from backend.app.database.connection import get_db_connection
from backend.app.services.auth_dependencies import get_current_user, require_roles, verify_student_isolation
from backend.app.services.cache_service import cache_service
from backend.app.models.finance_dto import (
    FeeStructureCreate,
    FeeStructureUpdate,
    InvoiceCreate,
    BulkInvoiceCreate,
    InvoiceDiscountApply,
    InvoiceCancelRequest,
    PaymentRecordCreate,
    PaymentReverseRequest,
    RefundRequestCreate,
    RefundReviewAction,
    BankChallanGenerateRequest,
    BankChallanVerifyRequest,
    BankChallanResponse,
    CashierShiftOpenRequest,
    CashierShiftCloseRequest,
    CashierShiftReconcileRequest,
    CashierShiftResponse,
    FeeWaiverRequestCreate,
    FeeWaiverDecisionRequest,
    FeeWaiverResponse,
    GatewayOrderCreateRequest,
    GatewayPaymentCaptureRequest,
    GatewayOrderResponse,
)
from backend.app.services.fee_service import FeeService
from backend.app.services.payment_service import PaymentService
from backend.app.services.financial_report_service import FinancialReportService
from backend.app.services.treasury_service import TreasuryService

fees_router = APIRouter(prefix="/api/v1/fees", tags=["Fee & Financial Management"])


# ==========================================
# 1. FEE STRUCTURE ENDPOINTS
# ==========================================

@fees_router.get("/structures", summary="List fee structures with filters")
def list_fee_structures(
    hostel_id: Optional[int] = Query(None, description="Filter by hostel ID"),
    academic_year: Optional[str] = Query(None, description="Filter by academic year"),
    fee_category: Optional[str] = Query(None, description="Filter by category"),
    is_active: Optional[bool] = Query(None, description="Filter active status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "hostel_id": hostel_id,
        "academic_year": academic_year,
        "fee_category": fee_category,
        "is_active": is_active
    }
    return FeeService.get_fee_structures(filters, current_user)


@fees_router.post("/structures", status_code=status.HTTP_201_CREATED, summary="Create a new fee structure")
def create_fee_structure(
    payload: FeeStructureCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.create_fee_structure(payload, current_user)


@fees_router.get("/structures/{id}", summary="Get fee structure details by ID")
def get_fee_structure(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.get_fee_structure(id, current_user)


@fees_router.put("/structures/{id}", summary="Update a fee structure")
def update_fee_structure(
    id: int,
    payload: FeeStructureUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.update_fee_structure(id, payload, current_user)


@fees_router.delete("/structures/{id}", summary="Delete or deactivate fee structure")
def delete_fee_structure(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.delete_fee_structure(id, current_user)


# ==========================================
# 2. INVOICE ENDPOINTS
# ==========================================

@fees_router.get("/invoices", response_model=None, summary="List invoices with RBAC filtering")
async def list_invoices(
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    invoice_number: Optional[str] = Query(None),
    due_before: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Response:
    active_role = ((current_user.get("active_role") or current_user.get("role") or "").strip().lower())
    uid = (current_user.get("user_id") or current_user.get("id"))
    json_cache_key = f"finance:inv:json:{active_role}:{uid}:{student_id}:{status}:{hostel_id}:{invoice_number}:{due_before}:{limit}:{offset}"
    cached_json = cache_service.get(json_cache_key)
    if cached_json is not None:
        return Response(content=cached_json, media_type="application/json")

    filters = {
        "student_id": student_id,
        "status": status,
        "hostel_id": hostel_id,
        "invoice_number": invoice_number,
        "due_before": due_before,
        "limit": limit,
        "offset": offset
    }
    invoices = FeeService.get_invoices(filters, current_user)
    json_bytes = json.dumps(invoices).encode("utf-8")
    cache_service.set(json_cache_key, json_bytes, ttl=300.0, tags=["finance", "fees", "invoices"])
    return Response(content=json_bytes, media_type="application/json")


@fees_router.post("/invoices", status_code=status.HTTP_201_CREATED, summary="Generate an individual invoice")
def create_invoice(
    payload: InvoiceCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.create_invoice(payload, current_user)


@fees_router.post("/invoices/bulk", status_code=status.HTTP_201_CREATED, summary="Generate bulk invoices")
def create_bulk_invoices(
    payload: BulkInvoiceCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.create_bulk_invoices(payload, current_user)




@fees_router.get("/invoices/my", summary="Get invoices for the authenticated resident student")
def get_my_invoices(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    student_id = current_user.get("linked_student_id")
    if not student_id:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            uid = current_user.get("user_id") or current_user.get("id")
            row = cursor.execute("SELECT id FROM students WHERE user_id = ?", (uid,)).fetchone()
            if row:
                student_id = row["id"]
        finally:
            conn.close()
    filters = {"student_id": student_id, "limit": limit, "offset": offset}
    return FeeService.get_invoices(filters, current_user)


@fees_router.get("/invoices/{id}", summary="Get single invoice details")
def get_invoice(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.get_invoice(id, current_user)


@fees_router.post("/invoices/{id}/discount", summary="Apply approved discount or concession")
def apply_discount(
    id: int,
    payload: InvoiceDiscountApply,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.apply_discount(id, payload, current_user)


@fees_router.post("/invoices/{id}/cancel", summary="Cancel invoice with audit reason")
def cancel_invoice(
    id: int,
    payload: InvoiceCancelRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.cancel_invoice(id, payload, current_user)




@fees_router.get("/invoices/student/{student_id}", summary="Get invoices for a specific student")
def get_student_invoices(
    student_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    verify_student_isolation(student_id, current_user)
    filters = {"student_id": student_id, "limit": limit, "offset": offset}
    return FeeService.get_invoices(filters, current_user)


@fees_router.get("/invoices/{id}/receipt", summary="Get official invoice receipt slip")
def get_invoice_receipt(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FeeService.generate_invoice_receipt(id, current_user)


# ==========================================
# 3. PAYMENT ENDPOINTS
# ==========================================

@fees_router.get("/payments", summary="List payment transactions with filters")
def list_payments(
    student_id: Optional[int] = Query(None),
    invoice_id: Optional[int] = Query(None),
    payment_method: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    payment_reference: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "student_id": student_id,
        "invoice_id": invoice_id,
        "payment_method": payment_method,
        "status": status,
        "payment_reference": payment_reference,
        "start_date": start_date,
        "end_date": end_date,
        "limit": limit,
        "offset": offset
    }
    return PaymentService.get_payments(filters, current_user)


@fees_router.post("/payments", status_code=status.HTTP_201_CREATED, summary="Record student payment against invoice")
def record_payment(
    payload: PaymentRecordCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentService.record_payment(payload, current_user)


@fees_router.get("/payments/{id}", summary="Get payment transaction details")
def get_payment(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentService.get_payment(id, current_user)


@fees_router.get("/payments/student/{student_id}", summary="Get payments by student ID")
def get_student_payments(
    student_id: int,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    verify_student_isolation(student_id, current_user)
    filters = {"student_id": student_id, "limit": limit, "offset": offset}
    return PaymentService.get_payments(filters, current_user)


@fees_router.post("/payments/{id}/verify", summary="Verify and confirm payment record")
def verify_payment(
    id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
):
    """Verify and officially confirm a recorded payment transaction (Accountants & Admins only)."""
    return PaymentService.verify_payment(id, current_user)


@fees_router.post("/payments/{id}/reverse", summary="Audited payment reversal")
def reverse_payment(
    id: int,
    payload: PaymentReverseRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentService.reverse_payment(id, payload, current_user)


@fees_router.get("/payments/{id}/receipt", summary="Get official payment confirmation receipt")
def get_payment_receipt(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentService.generate_payment_receipt(id, current_user)


# ==========================================
# 4. REFUND ENDPOINTS
# ==========================================

@fees_router.get("/refunds", summary="List refund requests")
def list_refunds(
    status: Optional[str] = Query(None),
    payment_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"status": status, "payment_id": payment_id, "limit": limit, "offset": offset}
    return PaymentService.get_refunds(filters, current_user)


@fees_router.post("/refunds", status_code=status.HTTP_201_CREATED, summary="Create a refund request")
def request_refund(
    payload: RefundRequestCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentService.request_refund(payload, current_user)


@fees_router.get("/refunds/{id}", summary="Get refund details by ID")
def get_refund(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentService.get_refund(id, current_user)


@fees_router.post("/refunds/{id}/approve", summary="Approve refund request")
def approve_refund(
    id: int,
    payload: Optional[RefundReviewAction] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    review = payload or RefundReviewAction(action="Approve")
    review.action = "Approve"
    return PaymentService.review_refund(id, review, current_user)


@fees_router.post("/refunds/{id}/reject", summary="Reject refund request with reason")
def reject_refund(
    id: int,
    payload: RefundReviewAction,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    payload.action = "Reject"
    return PaymentService.review_refund(id, payload, current_user)


@fees_router.post("/refunds/{id}/process", summary="Process approved refund and adjust ledger")
def process_refund(
    id: int,
    payload: Optional[RefundReviewAction] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    review = payload or RefundReviewAction(action="Process")
    review.action = "Process"
    return PaymentService.review_refund(id, review, current_user)


# ==========================================
# 5. FINANCIAL DASHBOARD & REPORTS ENDPOINTS
# ==========================================

@fees_router.get("/dashboard", summary="Financial dashboard analytics and metrics")
def get_financial_dashboard(
    hostel_id: Optional[int] = Query(None, description="Optional hostel ID filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialReportService.get_financial_dashboard(hostel_id, current_user)


@fees_router.get("/reports/collections", summary="Collections report with filters")
def get_collections_report(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    payment_method: Optional[str] = Query(None, description="Payment method"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "payment_method": payment_method,
        "hostel_id": hostel_id
    }
    return FinancialReportService.get_collections_report(filters, current_user)


@fees_router.get("/reports/dues", summary="Outstanding dues report")
def get_dues_report(
    status: Optional[str] = Query(None, description="Invoice status filter"),
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    min_amount: Optional[float] = Query(None, description="Minimum due amount"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "status": status,
        "hostel_id": hostel_id,
        "min_amount": min_amount
    }
    return FinancialReportService.get_dues_report(filters, current_user)


@fees_router.get("/reports/overdue", summary="Overdue invoices report with aging buckets")
def get_overdue_report(
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"hostel_id": hostel_id}
    return FinancialReportService.get_overdue_report(filters, current_user)


@fees_router.get("/reports/refunds", summary="Refunds audit report")
def get_refunds_report(
    status: Optional[str] = Query(None, description="Refund status"),
    start_date: Optional[str] = Query(None, description="Start date"),
    end_date: Optional[str] = Query(None, description="End date"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "status": status,
        "start_date": start_date,
        "end_date": end_date
    }
    return FinancialReportService.get_refunds_report(filters, current_user)


@fees_router.get("/reports/export", summary="Export financial report to CSV")
def export_financial_report_csv(
    report_type: str = Query(..., description="Report type: collections, dues, overdue, refunds"),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    payment_method: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "payment_method": payment_method,
        "hostel_id": hostel_id,
        "status": status
    }
    csv_data = FinancialReportService.export_csv(report_type, filters, current_user)
    filename = f"finance_{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


# ==========================================
# 6. M3.1: BANK CHALLANS ENDPOINTS
# ==========================================

@fees_router.post("/challans", response_model=BankChallanResponse, status_code=status.HTTP_201_CREATED, summary="Generate 3-part bank challan")
def generate_bank_challan(
    payload: BankChallanGenerateRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "student"))
):
    return TreasuryService.generate_bank_challan(payload, current_user)


@fees_router.get("/challans", response_model=List[BankChallanResponse], summary="List bank challans")
def list_bank_challans(
    student_id: Optional[int] = Query(None),
    invoice_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "auditor", "student", "parent_guardian"))
):
    filters = {"student_id": student_id, "invoice_id": invoice_id, "status": status, "limit": limit, "offset": offset}
    return TreasuryService.list_bank_challans(filters, current_user)


@fees_router.get("/challans/{challan_id}", response_model=BankChallanResponse, summary="Get bank challan details with 3 copies")
def get_bank_challan(
    challan_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "auditor", "student", "parent_guardian"))
):
    return TreasuryService.get_challan_details(challan_id, current_user)


@fees_router.post("/challans/{challan_id}/verify", response_model=BankChallanResponse, summary="Verify teller paid bank challan")
def verify_bank_challan(
    challan_id: int,
    payload: BankChallanVerifyRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier"))
):
    return TreasuryService.verify_bank_challan(challan_id, payload, current_user)


# ==========================================
# 7. M3.1: CASHIER SHIFTS & RECONCILIATION
# ==========================================

@fees_router.post("/cashier/shifts/open", response_model=CashierShiftResponse, status_code=status.HTTP_201_CREATED, summary="Open cashier daily shift")
def open_cashier_shift(
    payload: CashierShiftOpenRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier"))
):
    return TreasuryService.open_cashier_shift(payload, current_user)


@fees_router.get("/cashier/shifts", response_model=List[CashierShiftResponse], summary="List cashier shifts")
def list_cashier_shifts(
    cashier_id: Optional[int] = Query(None),
    shift_date: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "auditor"))
):
    filters = {"cashier_id": cashier_id, "shift_date": shift_date, "status": status, "limit": limit, "offset": offset}
    return TreasuryService.list_cashier_shifts(filters, current_user)


@fees_router.get("/cashier/shifts/{shift_id}", response_model=CashierShiftResponse, summary="Get shift details")
def get_cashier_shift(
    shift_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "auditor"))
):
    return TreasuryService.get_shift_details(shift_id, current_user)


@fees_router.post("/cashier/shifts/{shift_id}/close", response_model=CashierShiftResponse, summary="Close cashier shift with counted cash")
def close_cashier_shift(
    shift_id: int,
    payload: CashierShiftCloseRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier"))
):
    return TreasuryService.close_cashier_shift(shift_id, payload, current_user)


@fees_router.post("/cashier/shifts/{shift_id}/reconcile", response_model=CashierShiftResponse, summary="Audited reconciliation of shift by accountant")
def reconcile_cashier_shift(
    shift_id: int,
    payload: CashierShiftReconcileRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier"))
):
    return TreasuryService.reconcile_cashier_shift(shift_id, payload, current_user)


# ==========================================
# 8. M3.1: FEE WAIVERS & CONCESSIONS (MAKER-CHECKER)
# ==========================================

@fees_router.post("/waivers", response_model=FeeWaiverResponse, status_code=status.HTTP_201_CREATED, summary="Submit fee waiver request")
def request_fee_waiver(
    payload: FeeWaiverRequestCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "student"))
):
    return TreasuryService.request_fee_waiver(payload, current_user)


@fees_router.get("/waivers", response_model=List[FeeWaiverResponse], summary="List fee waiver requests")
def list_fee_waivers(
    student_id: Optional[int] = Query(None),
    invoice_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "auditor", "student", "parent_guardian"))
):
    filters = {"student_id": student_id, "invoice_id": invoice_id, "status": status, "limit": limit, "offset": offset}
    return TreasuryService.list_fee_waivers(filters, current_user)


@fees_router.get("/waivers/{waiver_id}", response_model=FeeWaiverResponse, summary="Get waiver request details")
def get_fee_waiver(
    waiver_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant", "cashier", "auditor", "student", "parent_guardian"))
):
    return TreasuryService.get_waiver_details(waiver_id, current_user)


@fees_router.post("/waivers/{waiver_id}/decision", response_model=FeeWaiverResponse, summary="Rule on fee waiver request (Maker-Checker)")
def decide_fee_waiver(
    waiver_id: int,
    payload: FeeWaiverDecisionRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "accountant"))
):
    return TreasuryService.decide_fee_waiver(waiver_id, payload, current_user)


# ==========================================
# 9. M3.1: PAYMENT GATEWAY INTEGRATION
# ==========================================

@fees_router.post("/gateway/order", response_model=GatewayOrderResponse, status_code=status.HTTP_201_CREATED, summary="Create payment gateway order")
def create_gateway_order(
    payload: GatewayOrderCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return TreasuryService.create_gateway_order(payload, current_user)


@fees_router.post("/gateway/capture", summary="Verify signature and capture online payment")
def capture_gateway_payment(
    payload: GatewayPaymentCaptureRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return TreasuryService.capture_gateway_payment(payload, current_user)

