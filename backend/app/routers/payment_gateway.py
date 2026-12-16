"""FastAPI Router for Online Payment Gateway, UPI & Payment Reconciliation.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Transaction Discrepancies & Real-Time Payment Settlement
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Request, Response, status

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.models.payment_gateway_dto import (
    GatewayConfigCreate,
    GatewayConfigUpdate,
    GatewayConfigResponse,
    PaymentOrderCreate,
    PaymentOrderResponse,
    UPIInitiateRequest,
    UPIInitiateResponse,
    PaymentVerifyRequest,
    PaymentVerifyResponse,
    WebhookEventItem,
    RefundInitiateRequest,
    RefundTransactionResponse,
    ReconciliationRunRequest,
    ReconciliationBatchResponse,
    ReconciliationResolveRequest,
    SettlementRecordCreate,
    SettlementRecordResponse,
    PaymentDashboardMetricsResponse,
    StudentPaymentPortalSummary,
)
from backend.app.services.payment_gateway_service import PaymentGatewayService

payment_gateway_router = APIRouter(prefix="/api/v1/payments", tags=["Online Payment Gateway & Reconciliation"])


# ==========================================
# 1. GATEWAY CONFIGURATION ENDPOINTS
# ==========================================

@payment_gateway_router.post("/configs", response_model=GatewayConfigResponse, status_code=status.HTTP_201_CREATED, summary="Create payment gateway configuration")
def create_gateway_config(
    payload: GatewayConfigCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin"))
):
    return PaymentGatewayService.create_gateway_config(payload, current_user)


@payment_gateway_router.get("/configs", response_model=List[GatewayConfigResponse], summary="List gateway configurations")
def list_gateway_configs(
    provider_name: Optional[str] = Query(None),
    environment: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    filters = {"provider_name": provider_name, "environment": environment, "is_active": is_active}
    return PaymentGatewayService.list_gateway_configs(filters, current_user)


@payment_gateway_router.get("/configs/{config_id}", response_model=GatewayConfigResponse, summary="Get gateway configuration details")
def get_gateway_config(
    config_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.get_gateway_config(config_id, current_user)


@payment_gateway_router.put("/configs/{config_id}", response_model=GatewayConfigResponse, summary="Update gateway configuration")
def update_gateway_config(
    config_id: int,
    payload: GatewayConfigUpdate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin"))
):
    return PaymentGatewayService.update_gateway_config(config_id, payload, current_user)


@payment_gateway_router.post("/configs/{config_id}/validate", summary="Validate gateway configuration connectivity")
def validate_gateway_config(
    config_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin"))
):
    return PaymentGatewayService.validate_gateway_config(config_id, current_user)


# ==========================================
# 2. PAYMENT ORDER & INITIATION ENDPOINTS
# ==========================================

@payment_gateway_router.post("/orders", response_model=PaymentOrderResponse, status_code=status.HTTP_201_CREATED, summary="Create secure payment order from invoice")
def create_payment_order(
    payload: PaymentOrderCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.create_payment_order(payload, current_user)


@payment_gateway_router.get("/orders", summary="List payment orders")
def list_payment_orders(
    invoice_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    gateway_provider: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"invoice_id": invoice_id, "status": status, "gateway_provider": gateway_provider, "limit": limit, "offset": offset}
    return PaymentGatewayService.list_payment_orders(filters, current_user)


@payment_gateway_router.get("/orders/{order_ref}", response_model=PaymentOrderResponse, summary="Get payment order details")
def get_payment_order(
    order_ref: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.get_payment_order(order_ref, current_user)


@payment_gateway_router.post("/orders/{order_ref}/upi-initiate", response_model=UPIInitiateResponse, summary="Initiate UPI payment intent or dynamic QR")
def initiate_upi_payment(
    order_ref: str,
    payload: UPIInitiateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.initiate_upi_payment(order_ref, payload, current_user)


@payment_gateway_router.post("/orders/{order_ref}/verify", response_model=PaymentVerifyResponse, summary="Cryptographically verify payment and settle invoice")
def verify_payment(
    order_ref: str,
    payload: PaymentVerifyRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.verify_and_capture_payment(order_ref, payload, current_user)


@payment_gateway_router.post("/orders/{order_ref}/refresh-status", response_model=PaymentOrderResponse, summary="Refresh payment status from gateway")
def refresh_order_status(
    order_ref: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.refresh_order_status(order_ref, current_user)


@payment_gateway_router.post("/orders/{order_ref}/cancel", response_model=PaymentOrderResponse, summary="Cancel pending payment order")
def cancel_payment_order(
    order_ref: str,
    reason: str = Query("Cancelled by user", description="Cancellation reason"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.cancel_payment_order(order_ref, reason, current_user)


# ==========================================
# 3. WEBHOOK RECEIVER ENDPOINTS
# ==========================================

@payment_gateway_router.post("/webhooks/{provider}", summary="Universal server-side gateway webhook receiver")
async def receive_webhook(
    provider: str,
    request: Request
):
    payload_bytes = await request.body()
    signature = request.headers.get("X-Razorpay-Signature") or request.headers.get("x-webhook-signature") or request.headers.get("signature")
    return PaymentGatewayService.process_webhook(provider, payload_bytes, signature)


@payment_gateway_router.get("/webhooks/events", response_model=List[WebhookEventItem], summary="List processed webhook events")
def list_webhook_events(
    limit: int = Query(50, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin"))
):
    return PaymentGatewayService.list_webhook_events(limit, current_user)


# ==========================================
# 4. REFUND MANAGEMENT ENDPOINTS
# ==========================================

@payment_gateway_router.post("/refunds", response_model=RefundTransactionResponse, status_code=status.HTTP_201_CREATED, summary="Initiate gateway refund")
def initiate_refund(
    payload: RefundInitiateRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.initiate_gateway_refund(payload, current_user)


@payment_gateway_router.get("/refunds", response_model=List[RefundTransactionResponse], summary="List refund transactions")
def list_refunds(
    status: Optional[str] = Query(None),
    student_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    filters = {"status": status, "student_id": student_id, "limit": limit, "offset": offset}
    return PaymentGatewayService.list_refunds(filters, current_user)


# ==========================================
# 5. RECONCILIATION & SETTLEMENT ENDPOINTS
# ==========================================

@payment_gateway_router.post("/reconciliation/run", response_model=ReconciliationBatchResponse, status_code=status.HTTP_201_CREATED, summary="Run automated payment reconciliation")
def run_reconciliation(
    payload: ReconciliationRunRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.run_reconciliation_batch(payload, current_user)


@payment_gateway_router.get("/reconciliation/batches", response_model=List[ReconciliationBatchResponse], summary="List reconciliation batches")
def list_reconciliation_batches(
    limit: int = Query(50, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.list_reconciliation_batches(limit, current_user)


@payment_gateway_router.get("/reconciliation/batches/{batch_id}", summary="Get reconciliation batch details and records")
def get_reconciliation_batch(
    batch_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.get_reconciliation_batch(batch_id, current_user)


@payment_gateway_router.post("/reconciliation/records/{record_id}/resolve", summary="Resolve reconciliation mismatch")
def resolve_reconciliation_record(
    record_id: int,
    payload: ReconciliationResolveRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.resolve_reconciliation_record(record_id, payload, current_user)


@payment_gateway_router.post("/settlements", response_model=SettlementRecordResponse, status_code=status.HTTP_201_CREATED, summary="Record gateway bank settlement")
def record_settlement(
    payload: SettlementRecordCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.record_settlement(payload, current_user)


@payment_gateway_router.get("/settlements", response_model=List[SettlementRecordResponse], summary="List gateway bank settlements")
def list_settlements(
    limit: int = Query(50, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.list_settlements(limit, current_user)


# ==========================================
# 6. RECEIPTS & PORTAL SUMMARY ENDPOINTS
# ==========================================

@payment_gateway_router.get("/receipts/{payment_id_or_ref}", summary="Get official electronic payment receipt metadata")
def get_payment_receipt(
    payment_id_or_ref: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.get_payment_receipt(payment_id_or_ref, current_user)


@payment_gateway_router.get("/student/portal-summary", response_model=StudentPaymentPortalSummary, summary="Student payment portal summary & outstanding dues")
def get_student_portal_summary(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return PaymentGatewayService.get_student_portal_summary(current_user)


@payment_gateway_router.get("/dashboard/metrics", response_model=PaymentDashboardMetricsResponse, summary="Finance payment and reconciliation dashboard metrics")
def get_payment_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.get_dashboard_metrics({}, current_user)


@payment_gateway_router.get("/reports/{report_type}", summary="Get structured payment report")
def get_payment_report(
    report_type: str,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    return PaymentGatewayService.get_payment_report(report_type, {}, current_user)


@payment_gateway_router.get("/reports/{report_type}/export", summary="Export payment report as CSV")
def export_payment_report_csv(
    report_type: str,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "admin", "hostel_admin", "accountant"))
):
    csv_text = PaymentGatewayService.export_payment_report_csv(report_type, {}, current_user)
    filename = f"payment_report_{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
