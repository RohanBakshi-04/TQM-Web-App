"""Module 3.8 / Phase 15: FastAPI Router for Institutional Budgeting, Expenses, Vendor Payments & Auditing.
Endpoints: /api/v1/budget-expenses
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import PlainTextResponse

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.budget_expense_service import BudgetExpenseService
from backend.app.models.budget_expense_dto import (
    BudgetCategoryCreateDTO, BudgetCategoryUpdateDTO,
    CostCentreCreateDTO, CostCentreUpdateDTO,
    InstitutionalBudgetCreateDTO, InstitutionalBudgetUpdateDTO, BudgetApprovalDecisionDTO,
    BudgetReallocationCreateDTO, BudgetReallocationDecisionDTO,
    BudgetCommitmentCreateDTO,
    ExpenseRecordCreateDTO, ExpenseRecordUpdateDTO, ExpenseApprovalDecisionDTO,
    ReimbursementCreateDTO, ReimbursementDecisionDTO, ReimbursementPaymentDTO,
    AdvanceRequestCreateDTO, AdvanceApprovalDecisionDTO, AdvanceDisburseDTO,
    AdvanceSettlementCreateDTO,
    VendorInvoiceCreateDTO, VendorInvoiceUpdateDTO, ThreeWayMatchResultDTO,
    VendorPaymentRequestCreateDTO, VendorPaymentApprovalDTO, VendorPaymentSettleDTO,
    BudgetVsActualReportDTO, BudgetExpenseDashboardDTO
)

router = APIRouter(prefix="/api/v1/budget-expenses", tags=["Budgeting, Expenses & Vendor Payments"])


# -----------------------------------------------------------------------------
# 1. Budget Categories & Cost Centres
# -----------------------------------------------------------------------------

@router.get("/categories", response_model=List[Dict[str, Any]])
def list_categories(
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_categories(is_active)


@router.post("/categories", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_category(
    payload: BudgetCategoryCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.create_category(payload)


@router.get("/cost-centres", response_model=List[Dict[str, Any]])
def list_cost_centres(
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_cost_centres(is_active)


@router.post("/cost-centres", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_cost_centre(
    payload: CostCentreCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.create_cost_centre(payload)


# -----------------------------------------------------------------------------
# 2. Institutional Budgets
# -----------------------------------------------------------------------------

@router.get("/budgets", response_model=List[Dict[str, Any]])
def list_budgets(
    financial_year_id: Optional[int] = Query(None),
    budget_category_id: Optional[int] = Query(None),
    cost_centre_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_budgets(financial_year_id, budget_category_id, cost_centre_id, status_filter)


@router.get("/budgets/{budget_id}", response_model=Dict[str, Any])
def get_budget(
    budget_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.get_budget(budget_id)


@router.post("/budgets", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_budget(
    payload: InstitutionalBudgetCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.create_budget(payload, current_user)


@router.post("/budgets/{budget_id}/approval", response_model=Dict[str, Any])
def decide_budget_approval(
    budget_id: int,
    payload: BudgetApprovalDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.decide_budget_approval(budget_id, payload, current_user)


# -----------------------------------------------------------------------------
# 3. Budget Reallocations & Commitments
# -----------------------------------------------------------------------------

@router.post("/reallocations", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def request_reallocation(
    payload: BudgetReallocationCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.request_reallocation(payload, current_user)


@router.post("/reallocations/{realloc_id}/decision", response_model=Dict[str, Any])
def decide_reallocation(
    realloc_id: int,
    payload: BudgetReallocationDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.decide_reallocation(realloc_id, payload, current_user)


@router.post("/commitments", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_commitment(
    payload: BudgetCommitmentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.create_commitment(payload, current_user)


# -----------------------------------------------------------------------------
# 4. Expense Records
# -----------------------------------------------------------------------------

@router.get("/expenses", response_model=List[Dict[str, Any]])
def list_expenses(
    budget_id: Optional[int] = Query(None),
    cost_centre_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_expenses(budget_id, cost_centre_id, status_filter)


@router.get("/expenses/{expense_id}", response_model=Dict[str, Any])
def get_expense(
    expense_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.get_expense(expense_id)


@router.post("/expenses", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseRecordCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.create_expense(payload, current_user)


@router.post("/expenses/{expense_id}/decision", response_model=Dict[str, Any])
def decide_expense(
    expense_id: int,
    payload: ExpenseApprovalDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.decide_expense(expense_id, payload, current_user)


# -----------------------------------------------------------------------------
# 5. Employee Reimbursements
# -----------------------------------------------------------------------------

@router.get("/reimbursements", response_model=List[Dict[str, Any]])
def list_reimbursements(
    employee_user_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_reimbursements(employee_user_id, status_filter)


@router.post("/reimbursements", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_reimbursement(
    payload: ReimbursementCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.create_reimbursement(payload)


@router.post("/reimbursements/{reimbursement_id}/decision", response_model=Dict[str, Any])
def decide_reimbursement(
    reimbursement_id: int,
    payload: ReimbursementDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.decide_reimbursement(reimbursement_id, payload, current_user)


@router.post("/reimbursements/{reimbursement_id}/pay", response_model=Dict[str, Any])
def pay_reimbursement(
    reimbursement_id: int,
    payload: ReimbursementPaymentDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.pay_reimbursement(reimbursement_id, payload, current_user)


# -----------------------------------------------------------------------------
# 6. Employee & Operational Advances
# -----------------------------------------------------------------------------

@router.get("/advances", response_model=List[Dict[str, Any]])
def list_advances(
    recipient_user_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_advances(recipient_user_id, status_filter)


@router.post("/advances", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_advance(
    payload: AdvanceRequestCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.create_advance(payload)


@router.post("/advances/{advance_id}/decision", response_model=Dict[str, Any])
def decide_advance(
    advance_id: int,
    payload: AdvanceApprovalDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.decide_advance(advance_id, payload, current_user)


@router.post("/advances/{advance_id}/disburse", response_model=Dict[str, Any])
def disburse_advance(
    advance_id: int,
    payload: AdvanceDisburseDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.disburse_advance(advance_id, payload, current_user)


@router.post("/advances/settlements", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def settle_advance(
    payload: AdvanceSettlementCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.settle_advance(payload, current_user)


# -----------------------------------------------------------------------------
# 7. Vendor Invoices & 3-Way Matching
# -----------------------------------------------------------------------------

@router.get("/vendor-invoices", response_model=List[Dict[str, Any]])
def list_vendor_invoices(
    vendor_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_vendor_invoices(vendor_id, status_filter)


@router.get("/vendor-invoices/{invoice_id}", response_model=Dict[str, Any])
def get_vendor_invoice(
    invoice_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.get_vendor_invoice(invoice_id)


@router.post("/vendor-invoices", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_vendor_invoice(
    payload: VendorInvoiceCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.create_vendor_invoice(payload, current_user)


@router.post("/vendor-invoices/{invoice_id}/three-way-match", response_model=ThreeWayMatchResultDTO)
def run_three_way_match(
    invoice_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.run_three_way_match(invoice_id, current_user)


@router.post("/vendor-invoices/{invoice_id}/approve", response_model=Dict[str, Any])
def approve_vendor_invoice(
    invoice_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.approve_vendor_invoice(invoice_id, current_user)


# -----------------------------------------------------------------------------
# 8. Vendor Payment Requests & Settlements
# -----------------------------------------------------------------------------

@router.get("/vendor-payments", response_model=List[Dict[str, Any]])
def list_payment_requests(
    vendor_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.list_payment_requests(vendor_id, status_filter)


@router.post("/vendor-payments", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_payment_request(
    payload: VendorPaymentRequestCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager"))
):
    return BudgetExpenseService.create_payment_request(payload, current_user)


@router.post("/vendor-payments/{payment_id}/decision", response_model=Dict[str, Any])
def decide_payment_request(
    payment_id: int,
    payload: VendorPaymentApprovalDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.decide_payment_request(payment_id, payload, current_user)


@router.post("/vendor-payments/{payment_id}/settle", response_model=Dict[str, Any])
def settle_vendor_payment(
    payment_id: int,
    payload: VendorPaymentSettleDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return BudgetExpenseService.settle_vendor_payment(payment_id, payload, current_user)


# -----------------------------------------------------------------------------
# 9. Reports, Dashboards & CSV Exports
# -----------------------------------------------------------------------------

@router.get("/reports/budget-vs-actual", response_model=BudgetVsActualReportDTO)
def get_budget_vs_actual(
    financial_year_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.get_budget_vs_actual(financial_year_id)


@router.get("/reports/budget-vs-actual/export-csv")
def export_budget_vs_actual_csv(
    financial_year_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    csv_content = BudgetExpenseService.export_budget_vs_actual_csv(financial_year_id)
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="budget_vs_actual_report.csv"'}
    )


@router.get("/reports/vendor-ageing", response_model=List[Dict[str, Any]])
def get_vendor_ageing(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.get_vendor_ageing()


@router.get("/dashboard/overview", response_model=BudgetExpenseDashboardDTO)
def get_dashboard_overview(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return BudgetExpenseService.get_dashboard_overview()
