"""Module 3.7 / Phase 14: FastAPI Router for Complete Accounting, General Ledger & Financial Statements.
Endpoints: /api/v1/accounting
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import PlainTextResponse

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.accounting_service import AccountingService
from backend.app.models.accounting_dto import (
    FinancialYearCreateDTO, FinancialYearResponseDTO,
    AccountingPeriodStatusUpdateDTO, AccountingPeriodResponseDTO,
    ChartOfAccountCreateDTO, ChartOfAccountUpdateDTO, ChartOfAccountResponseDTO,
    JournalEntryCreateDTO, JournalEntryResponseDTO,
    JournalEntryDecisionDTO, JournalEntryReverseDTO,
    BankAccountCreateDTO, BankAccountResponseDTO,
    BankStatementImportDTO, BankReconciliationCreateDTO, BankReconciliationResponseDTO,
    TrialBalanceResponseDTO, ProfitLossStatementDTO, BalanceSheetDTO, CashFlowStatementDTO,
    AccountingDashboardMetricsDTO
)

router = APIRouter(prefix="/api/v1/accounting", tags=["Accounting & General Ledger"])


# -----------------------------------------------------------------------------
# 1. Financial Years & Accounting Periods
# -----------------------------------------------------------------------------

@router.post("/financial-years", response_model=FinancialYearResponseDTO, status_code=status.HTTP_201_CREATED)
def create_financial_year(
    payload: FinancialYearCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.create_financial_year(payload)


@router.get("/financial-years", response_model=List[FinancialYearResponseDTO])
def list_financial_years(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.list_financial_years()


@router.get("/periods", response_model=List[AccountingPeriodResponseDTO])
def list_accounting_periods(
    financial_year_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.list_accounting_periods(financial_year_id)


@router.patch("/periods/{period_id}/status", response_model=AccountingPeriodResponseDTO)
def update_period_status(
    period_id: int,
    payload: AccountingPeriodStatusUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.update_period_status(period_id, payload, current_user)


# -----------------------------------------------------------------------------
# 2. Chart of Accounts (COA)
# -----------------------------------------------------------------------------

@router.post("/coa", response_model=ChartOfAccountResponseDTO, status_code=status.HTTP_201_CREATED)
def create_chart_of_account(
    payload: ChartOfAccountCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.create_account(payload, current_user)


@router.get("/coa", response_model=List[ChartOfAccountResponseDTO])
def list_chart_of_accounts(
    account_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.list_accounts(account_type, is_active)


@router.get("/coa/{account_id}", response_model=ChartOfAccountResponseDTO)
def get_chart_of_account(
    account_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_account(account_id)


@router.patch("/coa/{account_id}", response_model=ChartOfAccountResponseDTO)
def update_chart_of_account(
    account_id: int,
    payload: ChartOfAccountUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.update_account(account_id, payload)


@router.delete("/coa/{account_id}")
def delete_chart_of_account(
    account_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin"))
):
    return AccountingService.delete_account(account_id)


# -----------------------------------------------------------------------------
# 3. Journal Entries & Vouchers
# -----------------------------------------------------------------------------

@router.post("/journals", response_model=JournalEntryResponseDTO, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreateDTO,
    auto_post: bool = Query(False, description="Post immediately if authorized"),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.create_journal_entry(payload, current_user, auto_post=auto_post)


@router.get("/journals")
def list_journal_entries(
    period_id: Optional[int] = Query(None),
    voucher_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    source_module: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.list_journal_entries(period_id, voucher_type, status, source_module, page, limit)


@router.get("/journals/{entry_id}", response_model=JournalEntryResponseDTO)
def get_journal_entry(
    entry_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_journal_entry(entry_id)


@router.post("/journals/{entry_id}/submit", response_model=JournalEntryResponseDTO)
def submit_journal_entry(
    entry_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.submit_journal_entry(entry_id, current_user)


@router.post("/journals/{entry_id}/decision", response_model=JournalEntryResponseDTO)
def decide_journal_entry(
    entry_id: int,
    payload: JournalEntryDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.decide_journal_entry(entry_id, payload, current_user)


@router.post("/journals/{entry_id}/reverse", response_model=JournalEntryResponseDTO)
def reverse_journal_entry(
    entry_id: int,
    payload: JournalEntryReverseDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.reverse_journal_entry(entry_id, payload, current_user)


# -----------------------------------------------------------------------------
# 4. General Ledger & Financial Statements
# -----------------------------------------------------------------------------

@router.get("/ledger/{account_id}")
def get_general_ledger(
    account_id: int,
    period_id: Optional[int] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_general_ledger(account_id, period_id, start_date, end_date)


@router.get("/trial-balance", response_model=TrialBalanceResponseDTO)
def get_trial_balance(
    financial_year_id: Optional[int] = Query(None),
    period_id: Optional[int] = Query(None),
    as_of_date: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_trial_balance(financial_year_id, period_id, as_of_date)


@router.get("/profit-loss", response_model=ProfitLossStatementDTO)
def get_profit_and_loss(
    financial_year_id: Optional[int] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_profit_and_loss(financial_year_id, start_date, end_date)


@router.get("/balance-sheet", response_model=BalanceSheetDTO)
def get_balance_sheet(
    as_of_date: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_balance_sheet(as_of_date)


@router.get("/cash-flow", response_model=CashFlowStatementDTO)
def get_cash_flow(
    financial_year_id: Optional[int] = Query(None),
    period_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_cash_flow(financial_year_id, period_id)


# -----------------------------------------------------------------------------
# 5. Bank Accounts & Bank Reconciliation
# -----------------------------------------------------------------------------

@router.post("/bank-accounts", response_model=BankAccountResponseDTO, status_code=status.HTTP_201_CREATED)
def create_bank_account(
    payload: BankAccountCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.create_bank_account(payload)


@router.get("/bank-accounts", response_model=List[BankAccountResponseDTO])
def list_bank_accounts(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.list_bank_accounts()


@router.get("/bank-accounts/{bank_id}", response_model=BankAccountResponseDTO)
def get_bank_account(
    bank_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_bank_account(bank_id)


@router.post("/bank-accounts/{bank_id}/statements/import")
def import_bank_statement(
    bank_id: int,
    payload: BankStatementImportDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.import_bank_statement(bank_id, payload, current_user)


@router.post("/reconciliations", response_model=BankReconciliationResponseDTO, status_code=status.HTTP_201_CREATED)
def create_bank_reconciliation(
    payload: BankReconciliationCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.create_bank_reconciliation(payload, current_user)


@router.get("/reconciliations/{recon_id}", response_model=BankReconciliationResponseDTO)
def get_bank_reconciliation(
    recon_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_bank_reconciliation(recon_id)


@router.post("/reconciliations/{recon_id}/auto-match")
def auto_match_reconciliation(
    recon_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.auto_match_reconciliation(recon_id, current_user)


@router.post("/reconciliations/{recon_id}/approve", response_model=BankReconciliationResponseDTO)
def approve_bank_reconciliation(
    recon_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin"))
):
    return AccountingService.approve_bank_reconciliation(recon_id, current_user)


# -----------------------------------------------------------------------------
# 6. Operational Accounting Integration Endpoints
# -----------------------------------------------------------------------------

@router.post("/integrations/invoice/{invoice_id}")
def post_invoice_journal(
    invoice_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.post_invoice_journal(invoice_id, current_user)


@router.post("/integrations/payment/{payment_id}")
def post_payment_journal(
    payment_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.post_payment_journal(payment_id, current_user)


@router.post("/integrations/scholarship-adjustment/{disbursement_id}")
def post_scholarship_adjustment_journal(
    disbursement_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.post_scholarship_adjustment_journal(disbursement_id, current_user)


@router.post("/integrations/scholarship-payout/{disbursement_id}")
def post_scholarship_payout_journal(
    disbursement_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.post_scholarship_payout_journal(disbursement_id, current_user)


@router.post("/integrations/concession/{concession_id}")
def post_concession_journal(
    concession_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.post_concession_journal(concession_id, current_user)


@router.post("/integrations/refund/{refund_request_id}")
def post_refund_journal(
    refund_request_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant"))
):
    return AccountingService.post_refund_journal(refund_request_id, current_user)


# -----------------------------------------------------------------------------
# 7. Ageing, Dashboards & CSV Exports
# -----------------------------------------------------------------------------

@router.get("/ageing/receivables")
def get_receivables_ageing(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_receivables_ageing()


@router.get("/ageing/payables")
def get_payables_ageing(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_payables_ageing()


@router.get("/dashboard/metrics", response_model=AccountingDashboardMetricsDTO)
def get_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    return AccountingService.get_dashboard_metrics()


@router.get("/reports/export-csv")
def export_report_csv(
    report_type: str = Query(..., description="trial_balance, general_ledger, journals"),
    account_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden"))
):
    csv_content = AccountingService.export_report_csv(report_type, account_id)
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=hms_accounting_{report_type}.csv"}
    )
