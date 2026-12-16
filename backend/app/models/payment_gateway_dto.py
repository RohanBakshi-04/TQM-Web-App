"""Data Transfer Objects (DTOs) for Online Payment Gateway, UPI & Payment Reconciliation.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Financial Discrepancies & Real-Time Payment Settlement
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ==========================================
# 1. GATEWAY CONFIGURATION DTOs
# ==========================================

class GatewayConfigCreate(BaseModel):
    config_code: str = Field(..., min_length=3, max_length=50, description="Unique configuration code (e.g., PGC-SANDBOX-RZP)")
    provider_name: str = Field(..., description="Provider name: MockSandbox, Razorpay, Cashfree, PayU")
    provider_account_id: Optional[str] = Field(None, description="Merchant account ID")
    institution_id: Optional[int] = Field(None, description="Scoped Institution ID")
    campus_id: Optional[int] = Field(None, description="Scoped Campus ID")
    environment: str = Field("Sandbox", description="Environment: Sandbox or Production")
    public_key: str = Field(..., description="Public API Key or Key ID")
    secret_key_ref: str = Field(..., description="Secret Key value or reference")
    webhook_secret_ref: Optional[str] = Field(None, description="Webhook signature secret")
    supported_methods: str = Field("UPI,NetBanking,Card,Wallet", description="Comma-separated payment methods")
    currency: str = Field("INR", description="Three-letter ISO currency code")
    is_active: bool = Field(True, description="Active status")


class GatewayConfigUpdate(BaseModel):
    provider_account_id: Optional[str] = None
    environment: Optional[str] = None
    public_key: Optional[str] = None
    secret_key_ref: Optional[str] = None
    webhook_secret_ref: Optional[str] = None
    supported_methods: Optional[str] = None
    is_active: Optional[bool] = None


class GatewayConfigResponse(BaseModel):
    id: int
    config_code: str
    provider_name: str
    provider_account_id: Optional[str]
    institution_id: Optional[int]
    campus_id: Optional[int]
    environment: str
    public_key: str
    masked_secret: str
    masked_webhook_secret: Optional[str]
    supported_methods: List[str]
    currency: str
    is_active: bool
    validation_status: str
    last_validated_at: Optional[str]
    created_at: str
    updated_at: str


# ==========================================
# 2. PAYMENT ORDER & INITIATION DTOs
# ==========================================

class PaymentOrderCreate(BaseModel):
    invoice_id: int = Field(..., description="HMS Invoice ID to pay")
    amount_paise: Optional[int] = Field(None, description="Optional custom partial payment amount in paise. If omitted, pays entire balance.")
    payment_method: str = Field("All", description="Selected payment method: UPI, NetBanking, Card, Wallet, All")
    gateway_provider: Optional[str] = Field("MockSandbox", description="Gateway provider preference: MockSandbox, Razorpay, Cashfree")
    upi_vpa: Optional[str] = Field(None, description="Optional UPI Virtual Payment Address (e.g., student@upi)")


class PaymentOrderResponse(BaseModel):
    id: int
    order_reference: str
    invoice_id: int
    invoice_number: str
    student_id: int
    student_name: str
    institution_id: Optional[int]
    campus_id: Optional[int]
    amount_paise: int
    amount_inr: float
    currency: str
    gateway_provider: str
    gateway_order_id: str
    status: str
    payment_method_selected: str
    checkout_url: Optional[str]
    qr_code_data: Optional[str]
    upi_intent_uri: Optional[str]
    failure_reason: Optional[str]
    expires_at: Optional[str]
    created_at: str
    updated_at: str


class UPIInitiateRequest(BaseModel):
    vpa: Optional[str] = Field(None, description="Virtual Payment Address for UPI Collect")
    flow_type: str = Field("intent", description="UPI flow: intent, qr, collect")


class UPIInitiateResponse(BaseModel):
    order_reference: str
    flow_type: str
    qr_code_data: Optional[str]
    upi_intent_uri: Optional[str]
    vpa: Optional[str]
    amount_paise: int
    amount_inr: float
    expires_at: Optional[str]
    status: str


# ==========================================
# 3. VERIFICATION & WEBHOOK DTOs
# ==========================================

class PaymentVerifyRequest(BaseModel):
    gateway_payment_id: str = Field(..., description="Gateway transaction / payment identifier")
    gateway_signature: str = Field(..., description="Cryptographic HMAC payment signature")
    gateway_order_id: Optional[str] = Field(None, description="External gateway order identifier")


class PaymentVerifyResponse(BaseModel):
    order_reference: str
    payment_reference: str
    receipt_number: str
    invoice_id: int
    status: str
    amount_paise: int
    amount_inr: float
    remaining_invoice_balance_paise: int
    remaining_invoice_balance_inr: float
    invoice_status: str
    verified_at: str
    message: str


class WebhookEventItem(BaseModel):
    id: int
    event_id: str
    gateway_provider: str
    event_type: str
    status: str
    error_message: Optional[str]
    processed_at: Optional[str]
    created_at: str


# ==========================================
# 4. REFUND DTOs
# ==========================================

class RefundInitiateRequest(BaseModel):
    payment_reference: str = Field(..., description="HMS Payment Reference (e.g., PAY-YYYYMM-XXXX)")
    amount_paise: Optional[int] = Field(None, description="Optional refund amount in paise. If omitted, full refund.")
    reason: str = Field(..., min_length=5, description="Audited reason for refund")


class RefundDecisionRequest(BaseModel):
    decision: str = Field(..., description="Ruling: Approved or Rejected")
    decision_notes: Optional[str] = Field(None, description="Audited decision remarks")


class RefundTransactionResponse(BaseModel):
    id: int
    refund_reference: str
    payment_order_id: Optional[int]
    payment_id: int
    payment_reference: str
    invoice_id: int
    student_id: int
    student_name: str
    amount_paise: int
    amount_inr: float
    reason: str
    status: str
    gateway_refund_id: Optional[str]
    failure_reason: Optional[str]
    requested_by_user_id: int
    approved_by_user_id: Optional[int]
    created_at: str
    processed_at: Optional[str]


# ==========================================
# 5. RECONCILIATION & SETTLEMENT DTOs
# ==========================================

class ReconciliationRunRequest(BaseModel):
    gateway_provider: str = Field("MockSandbox", description="Gateway provider: MockSandbox, Razorpay, Cashfree")
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: str = Field(..., description="YYYY-MM-DD")


class ReconciliationBatchResponse(BaseModel):
    id: int
    batch_reference: str
    gateway_provider: str
    start_date: str
    end_date: str
    total_records: int
    matched_records: int
    mismatched_records: int
    total_amount_paise: int
    total_amount_inr: float
    status: str
    created_at: str


class ReconciliationRecordResponse(BaseModel):
    id: int
    batch_id: int
    payment_order_id: Optional[int]
    payment_id: Optional[int]
    gateway_payment_id: Optional[str]
    gateway_order_id: Optional[str]
    hms_amount_paise: Optional[int]
    gateway_amount_paise: Optional[int]
    discrepancy_type: str
    resolution_notes: Optional[str]
    resolved_at: Optional[str]
    created_at: str


class ReconciliationResolveRequest(BaseModel):
    resolution_notes: str = Field(..., min_length=5, description="Audited resolution reason")


class SettlementRecordCreate(BaseModel):
    settlement_reference: str = Field(..., description="Settlement reference or UTR")
    gateway_provider: str = Field(..., description="Gateway provider name")
    gateway_settlement_id: Optional[str] = None
    settlement_date: str = Field(..., description="Settlement Date (YYYY-MM-DD)")
    gross_amount_paise: int = Field(..., description="Total gross collected paise")
    fee_amount_paise: int = Field(0, description="Gateway transaction fees paise")
    tax_amount_paise: int = Field(0, description="Taxes deducted paise")
    currency: str = Field("INR", description="Currency")
    utr_number: Optional[str] = Field(None, description="Bank UTR Number")
    notes: Optional[str] = None


class SettlementRecordResponse(BaseModel):
    id: int
    settlement_reference: str
    gateway_provider: str
    gateway_settlement_id: Optional[str]
    settlement_date: str
    gross_amount_paise: int
    gross_amount_inr: float
    fee_amount_paise: int
    fee_amount_inr: float
    tax_amount_paise: int
    tax_amount_inr: float
    net_amount_paise: int
    net_amount_inr: float
    currency: str
    utr_number: Optional[str]
    status: str
    notes: Optional[str]
    created_at: str


# ==========================================
# 6. DASHBOARD & REPORT DTOs
# ==========================================

class PaymentDashboardMetricsResponse(BaseModel):
    total_orders: int
    successful_orders: int
    pending_orders: int
    failed_orders: int
    total_collected_paise: int
    total_collected_inr: float
    upi_collected_paise: int
    upi_collected_inr: float
    card_collected_paise: int
    card_collected_inr: float
    net_banking_collected_paise: int
    net_banking_collected_inr: float
    wallet_collected_paise: int
    wallet_collected_inr: float
    refunds_processed_paise: int
    refunds_processed_inr: float
    refunds_pending_count: int
    unreconciled_discrepancies_count: int
    settlement_pending_paise: int
    settlement_pending_inr: float
    last_updated: str


class StudentPaymentPortalSummary(BaseModel):
    student_id: int
    student_name: str
    total_outstanding_paise: int
    total_outstanding_inr: float
    active_invoices_count: int
    pending_orders_count: int
    recent_payments: List[Dict[str, Any]]
    active_invoices: List[Dict[str, Any]]
