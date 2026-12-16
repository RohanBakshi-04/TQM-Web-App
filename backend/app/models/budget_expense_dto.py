"""Module 3.8 / Phase 15: Institutional Budgeting, Expenses, Vendor Payments & Auditing DTOs.
Strict type validation, status enums, and request/response models.
All monetary amounts are strictly in integer paise (1 INR = 100 paise).
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# 1. BUDGET CATEGORIES
# =============================================================================

class BudgetCategoryCreateDTO(BaseModel):
    code: str = Field(..., description="Unique category code e.g. OP-MESS, OP-ELEC")
    name: str = Field(..., min_length=2, max_length=100)
    group_type: str = Field("Operational", description="Operational, Capital, Human_Resources, Student_Welfare, Contingency")
    description: Optional[str] = None
    gl_account_id: Optional[int] = None
    is_active: bool = True


class BudgetCategoryUpdateDTO(BaseModel):
    name: Optional[str] = None
    group_type: Optional[str] = None
    description: Optional[str] = None
    gl_account_id: Optional[int] = None
    is_active: Optional[bool] = None


# =============================================================================
# 2. COST CENTRES
# =============================================================================

class CostCentreCreateDTO(BaseModel):
    code: str = Field(..., description="Unique code e.g. CC-ADMIN-01, CC-MESS-01")
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    department_id: Optional[int] = None
    budget_owner_user_id: Optional[int] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    hostel_id: Optional[int] = None
    is_active: bool = True


class CostCentreUpdateDTO(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    budget_owner_user_id: Optional[int] = None
    is_active: Optional[bool] = None


# =============================================================================
# 3. INSTITUTIONAL BUDGETS
# =============================================================================

class InstitutionalBudgetCreateDTO(BaseModel):
    budget_name: str = Field(..., min_length=3, max_length=150)
    financial_year_id: int
    period_type: str = Field("Annual", description="Annual, Quarterly, Monthly, Custom")
    start_date: str
    end_date: str
    budget_category_id: int
    cost_centre_id: Optional[int] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    hostel_id: Optional[int] = None
    department_id: Optional[int] = None
    allocated_paise: int = Field(..., gt=0, description="Allocated amount in paise")
    warning_threshold_pct: float = Field(80.0, ge=50.0, le=100.0)
    notes: Optional[str] = None


class InstitutionalBudgetUpdateDTO(BaseModel):
    budget_name: Optional[str] = None
    allocated_paise: Optional[int] = None
    warning_threshold_pct: Optional[float] = None
    notes: Optional[str] = None


class BudgetApprovalDecisionDTO(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT, RETURN")
    approved_paise: Optional[int] = None
    notes: Optional[str] = None


# =============================================================================
# 4. BUDGET REALLOCATIONS
# =============================================================================

class BudgetReallocationCreateDTO(BaseModel):
    source_budget_id: int
    destination_budget_id: int
    amount_paise: int = Field(..., gt=0)
    reason: str = Field(..., min_length=5)


class BudgetReallocationDecisionDTO(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT")
    notes: Optional[str] = None


# =============================================================================
# 5. BUDGET COMMITMENTS
# =============================================================================

class BudgetCommitmentCreateDTO(BaseModel):
    budget_id: int
    cost_centre_id: Optional[int] = None
    amount_paise: int = Field(..., gt=0)
    source_type: str = Field("Purchase_Order", description="Purchase_Order, Contract, Work_Order, Other")
    source_reference_id: Optional[str] = None
    description: Optional[str] = None


# =============================================================================
# 6. EXPENSE RECORDS
# =============================================================================

class ExpenseRecordCreateDTO(BaseModel):
    budget_id: int
    category_id: Optional[int] = None
    cost_centre_id: Optional[int] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    hostel_id: Optional[int] = None
    vendor_id: Optional[int] = None
    payee_name: str
    description: str
    amount_paise: int = Field(..., gt=0)
    tax_amount_paise: int = Field(0, ge=0)
    payment_method: str = Field("Bank_Transfer", description="Bank_Transfer, Cash, Cheque, UPI")
    expense_date: str
    purchase_order_id: Optional[int] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    supporting_document_url: Optional[str] = None
    auto_post_gl: bool = True


class ExpenseRecordUpdateDTO(BaseModel):
    description: Optional[str] = None
    amount_paise: Optional[int] = None
    tax_amount_paise: Optional[int] = None
    invoice_number: Optional[str] = None
    supporting_document_url: Optional[str] = None


class ExpenseApprovalDecisionDTO(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT")
    notes: Optional[str] = None


# =============================================================================
# 7. EMPLOYEE REIMBURSEMENTS
# =============================================================================

class ReimbursementCreateDTO(BaseModel):
    employee_user_id: int
    expense_date: str
    budget_id: int
    category_id: Optional[int] = None
    cost_centre_id: Optional[int] = None
    amount_paise: int = Field(..., gt=0)
    description: str = Field(..., min_length=5)
    receipt_url: Optional[str] = None


class ReimbursementDecisionDTO(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT")
    notes: Optional[str] = None


class ReimbursementPaymentDTO(BaseModel):
    payment_reference: str
    payment_date: str
    bank_account_id: Optional[int] = None


# =============================================================================
# 8. EMPLOYEE & OPERATIONAL ADVANCES
# =============================================================================

class AdvanceRequestCreateDTO(BaseModel):
    recipient_user_id: int
    purpose: str = Field(..., min_length=5)
    requested_paise: int = Field(..., gt=0)
    settlement_deadline: str


class AdvanceApprovalDecisionDTO(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT")
    approved_paise: Optional[int] = None
    notes: Optional[str] = None


class AdvanceDisburseDTO(BaseModel):
    bank_account_id: Optional[int] = None
    disbursement_method: str = Field("Bank_Transfer", description="Bank_Transfer, Cash, Cheque")
    disbursement_date: str
    transaction_reference: Optional[str] = None


class AdvanceSettlementCreateDTO(BaseModel):
    advance_id: int
    settlement_amount_paise: int = Field(0, ge=0)
    return_cash_paise: int = Field(0, ge=0)
    notes: Optional[str] = None
    expense_data: Optional[ExpenseRecordCreateDTO] = None


# =============================================================================
# 9. VENDOR INVOICES & 3-WAY MATCHING
# =============================================================================

class VendorInvoiceCreateDTO(BaseModel):
    vendor_id: int
    po_id: Optional[int] = None
    invoice_number: str
    invoice_date: str
    due_date: str
    subtotal_paise: int = Field(..., gt=0)
    tax_paise: int = Field(0, ge=0)
    supporting_document_url: Optional[str] = None


class VendorInvoiceUpdateDTO(BaseModel):
    due_date: Optional[str] = None
    supporting_document_url: Optional[str] = None


class ThreeWayMatchResultDTO(BaseModel):
    invoice_id: int
    po_id: Optional[int]
    po_matched: bool
    grn_matched: bool
    amount_matched: bool
    status: str  # Matched, Discrepancy, Waived
    po_amount_paise: Optional[int]
    grn_received_quantity: Optional[float]
    invoice_amount_paise: int
    discrepancy_details: List[str] = []


# =============================================================================
# 10. VENDOR PAYMENT REQUESTS & SETTLEMENTS
# =============================================================================

class VendorPaymentRequestCreateDTO(BaseModel):
    vendor_id: int
    invoice_id: int
    requested_amount_paise: int = Field(..., gt=0)
    payment_method: str = Field("Bank_Transfer", description="Bank_Transfer, NEFT, RTGS, IMPS, Cheque, Cash")
    bank_account_id: Optional[int] = None
    beneficiary_details_json: Optional[str] = None


class VendorPaymentApprovalDTO(BaseModel):
    action: str = Field(..., description="APPROVE, REJECT")
    notes: Optional[str] = None


class VendorPaymentSettleDTO(BaseModel):
    transaction_reference: str
    settled_at: str
    bank_account_id: Optional[int] = None
    notes: Optional[str] = None


# =============================================================================
# 11. FINANCIAL CONTROL, AUDITING & DASHBOARD REPORTS
# =============================================================================

class BudgetVsActualItemDTO(BaseModel):
    budget_id: int
    budget_reference: str
    budget_name: str
    category_name: str
    cost_centre_name: Optional[str]
    allocated_paise: int
    approved_paise: int
    revised_paise: int
    committed_paise: int
    utilized_paise: int
    remaining_paise: int
    utilization_percentage: float
    status_alert: str  # Normal, Warning (>=80%), Overspent (>=100%)


class BudgetVsActualReportDTO(BaseModel):
    financial_year: str
    total_allocated_paise: int
    total_approved_paise: int
    total_committed_paise: int
    total_utilized_paise: int
    total_remaining_paise: int
    overall_utilization_percentage: float
    items: List[BudgetVsActualItemDTO]


class VendorAgeingBucketDTO(BaseModel):
    vendor_id: int
    vendor_name: str
    current_paise: int
    days_31_60_paise: int
    days_61_90_paise: int
    over_90_days_paise: int
    total_outstanding_paise: int


class BudgetExpenseDashboardDTO(BaseModel):
    active_budgets_count: int
    total_budget_approved_paise: int
    total_budget_utilized_paise: int
    total_budget_committed_paise: int
    budget_utilization_rate: float
    pending_approvals_count: int
    pending_expenses_paise: int
    pending_vendor_invoices_paise: int
    pending_reimbursements_paise: int
    unsettled_advances_paise: int
    overdue_advances_count: int
    recent_expenses: List[Dict[str, Any]]
