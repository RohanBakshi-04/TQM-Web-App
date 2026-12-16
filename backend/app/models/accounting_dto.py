"""Pydantic DTOs for Module 3.7 / Phase 14: Accounting, General Ledger & Financial Statements.
"""

from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, validator
from datetime import date, datetime


# -----------------------------------------------------------------------------
# 1. Financial Years & Accounting Periods DTOs
# -----------------------------------------------------------------------------

class FinancialYearCreateDTO(BaseModel):
    name: str = Field(..., description="Financial year identifier, e.g. '2026-2027'")
    start_date: str = Field(..., description="Start date YYYY-MM-DD")
    end_date: str = Field(..., description="End date YYYY-MM-DD")
    is_current: bool = Field(default=False)


class FinancialYearResponseDTO(BaseModel):
    id: int
    name: str
    start_date: str
    end_date: str
    status: str
    is_current: int
    created_at: str
    updated_at: str


class AccountingPeriodStatusUpdateDTO(BaseModel):
    action: Literal["Open", "Close", "Lock", "Reopen"] = Field(..., description="Desired period transition")
    reason: Optional[str] = Field(None, description="Justification for locking or reopening")


class AccountingPeriodResponseDTO(BaseModel):
    id: int
    financial_year_id: int
    period_name: str
    period_number: int
    start_date: str
    end_date: str
    status: str
    closed_by_user_id: Optional[int] = None
    closed_at: Optional[str] = None
    created_at: str
    updated_at: str


# -----------------------------------------------------------------------------
# 2. Chart of Accounts DTOs
# -----------------------------------------------------------------------------

class ChartOfAccountCreateDTO(BaseModel):
    account_code: str = Field(..., description="Unique alphanumeric account code, e.g. '1020'")
    account_name: str = Field(..., description="Human-readable title, e.g. 'HDFC Operational Account'")
    account_type: Literal["Asset", "Liability", "Equity", "Revenue", "Expense"] = Field(..., description="Primary classification")
    subcategory: str = Field(..., description="Subcategory, e.g. 'Bank Accounts', 'Direct Expenses'")
    parent_account_id: Optional[int] = Field(None, description="ID of parent group account")
    normal_balance: Literal["Debit", "Credit"] = Field(..., description="Default natural balance")
    description: Optional[str] = None
    institution_id: Optional[int] = Field(default=1)
    campus_id: Optional[int] = Field(default=1)
    opening_balance_paise: int = Field(default=0, ge=0)
    is_reconcilable: bool = Field(default=False)


class ChartOfAccountUpdateDTO(BaseModel):
    account_name: Optional[str] = None
    subcategory: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    is_reconcilable: Optional[bool] = None


class ChartOfAccountResponseDTO(BaseModel):
    id: int
    account_code: str
    account_name: str
    account_type: str
    subcategory: str
    parent_account_id: Optional[int] = None
    normal_balance: str
    description: Optional[str] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    opening_balance_paise: int
    current_balance_paise: int
    opening_balance_inr: float
    current_balance_inr: float
    is_active: int
    is_reconcilable: int
    is_system_account: int
    created_at: str
    updated_at: str


# -----------------------------------------------------------------------------
# 3. Journal Entry & Voucher DTOs
# -----------------------------------------------------------------------------

class JournalEntryLineItemDTO(BaseModel):
    account_id: int = Field(..., description="Chart of accounts ID")
    entry_type: Literal["Debit", "Credit"] = Field(..., description="Debit or Credit")
    amount_paise: int = Field(..., gt=0, description="Amount in integer paise")
    narration: Optional[str] = Field(None, description="Line-level narration")


class JournalEntryCreateDTO(BaseModel):
    voucher_type: Literal[
        "General_Journal", "Payment_Voucher", "Receipt_Voucher", "Contra_Voucher",
        "Adjustment_Voucher", "Credit_Note", "Debit_Note", "Reversal_Voucher",
        "Opening_Balance_Voucher", "Depreciation_Voucher"
    ] = Field(..., description="Standard voucher classification")
    entry_date: str = Field(..., description="Transaction date YYYY-MM-DD")
    narration: str = Field(..., min_length=3, description="Voucher transaction narration")
    lines: List[JournalEntryLineItemDTO] = Field(..., min_length=2, description="At least two balanced lines")
    source_module: Optional[Literal[
        "MANUAL", "FEE_BILLING", "PAYMENT_GATEWAY", "SCHOLARSHIPS",
        "CONCESSIONS", "REFUNDS", "INVENTORY", "PAYROLL", "FIXED_ASSETS",
        "BUDGETING", "EXPENSES", "VENDOR_PAYMENTS"
    ]] = Field(default="MANUAL")
    source_reference_id: Optional[str] = None
    source_reference_type: Optional[str] = None
    supporting_document_url: Optional[str] = None


class JournalEntryDecisionDTO(BaseModel):
    action: Literal["Approve", "Reject"] = Field(..., description="Maker-Checker decision")
    rejection_reason: Optional[str] = None


class JournalEntryReverseDTO(BaseModel):
    reason: str = Field(..., min_length=5, description="Audited justification for journal reversal")


class JournalEntryLineResponseDTO(BaseModel):
    id: int
    journal_entry_id: int
    line_number: int
    account_id: int
    account_code: str
    account_name: str
    account_type: str
    entry_type: str
    amount_paise: int
    amount_inr: float
    narration: Optional[str] = None
    reconciliation_status: str
    reconciled_at: Optional[str] = None


class JournalEntryResponseDTO(BaseModel):
    id: int
    entry_number: str
    voucher_type: str
    entry_date: str
    financial_year_id: int
    accounting_period_id: int
    period_name: str
    narration: str
    source_module: str
    source_reference_id: Optional[str] = None
    source_reference_type: Optional[str] = None
    total_debit_paise: int
    total_credit_paise: int
    total_amount_inr: float
    status: str
    created_by_user_id: int
    reviewed_by_user_id: Optional[int] = None
    approved_by_user_id: Optional[int] = None
    posted_by_user_id: Optional[int] = None
    posted_at: Optional[str] = None
    is_reversal: int
    reversal_of_entry_id: Optional[int] = None
    supporting_document_url: Optional[str] = None
    lines: List[JournalEntryLineResponseDTO] = []
    created_at: str
    updated_at: str


# -----------------------------------------------------------------------------
# 4. Bank Account & Reconciliation DTOs
# -----------------------------------------------------------------------------

class BankAccountCreateDTO(BaseModel):
    account_code: str = Field(..., description="Bank identifier code, e.g. 'BANK-HDFC-01'")
    account_name: str = Field(..., description="Account display title")
    gl_account_id: int = Field(..., description="Underlying asset GL account")
    bank_name: str = Field(..., description="Financial institution name")
    branch_name: Optional[str] = None
    account_number_masked: str = Field(..., description="Masked account number, e.g. 'XXXX-XXXX-1234'")
    ifsc_code: Optional[str] = None
    account_type: Literal["Current", "Savings", "Escrow", "Cash_In_Hand"] = Field(default="Current")
    currency: str = Field(default="INR")
    opening_balance_paise: int = Field(default=0, ge=0)


class BankAccountResponseDTO(BaseModel):
    id: int
    account_code: str
    account_name: str
    gl_account_id: int
    gl_account_code: str
    gl_account_name: str
    bank_name: str
    branch_name: Optional[str] = None
    account_number_masked: str
    ifsc_code: Optional[str] = None
    account_type: str
    currency: str
    opening_balance_paise: int
    current_balance_paise: int
    opening_balance_inr: float
    current_balance_inr: float
    status: str
    created_at: str


class BankStatementImportDTO(BaseModel):
    statement_reference: str = Field(..., description="Unique statement reference, e.g. 'STMT-SBI-202611'")
    start_date: str = Field(..., description="Statement start date YYYY-MM-DD")
    end_date: str = Field(..., description="Statement end date YYYY-MM-DD")
    opening_balance_paise: int = Field(..., description="Opening balance in paise")
    closing_balance_paise: int = Field(..., description="Closing balance in paise")
    transactions_csv: str = Field(..., description="Raw CSV rows: date,reference,description,type,amount_paise")


class BankReconciliationCreateDTO(BaseModel):
    bank_account_id: int
    statement_id: Optional[int] = None
    reconciliation_date: str
    period_id: int
    statement_balance_paise: int
    notes: Optional[str] = None


class BankReconciliationResponseDTO(BaseModel):
    id: int
    reconciliation_reference: str
    bank_account_id: int
    bank_account_name: str
    statement_id: Optional[int] = None
    reconciliation_date: str
    period_id: int
    statement_balance_paise: int
    statement_balance_inr: float
    book_balance_paise: int
    book_balance_inr: float
    outstanding_deposits_paise: int
    outstanding_deposits_inr: float
    unpresented_checks_paise: int
    unpresented_checks_inr: float
    reconciled_balance_paise: int
    reconciled_balance_inr: float
    discrepancy_paise: int
    discrepancy_inr: float
    status: str
    prepared_by_user_id: int
    approved_by_user_id: Optional[int] = None
    approved_at: Optional[str] = None
    notes: Optional[str] = None
    created_at: str


# -----------------------------------------------------------------------------
# 5. Financial Statements & Operational Reporting DTOs
# -----------------------------------------------------------------------------

class TrialBalanceItemDTO(BaseModel):
    account_id: int
    account_code: str
    account_name: str
    account_type: str
    subcategory: str
    normal_balance: str
    opening_debit_paise: int
    opening_credit_paise: int
    period_debit_paise: int
    period_credit_paise: int
    closing_debit_paise: int
    closing_credit_paise: int
    closing_balance_inr: float


class TrialBalanceResponseDTO(BaseModel):
    financial_year: str
    period_name: Optional[str] = None
    as_of_date: str
    total_debit_paise: int
    total_credit_paise: int
    total_debit_inr: float
    total_credit_inr: float
    is_balanced: bool
    accounts: List[TrialBalanceItemDTO]


class ProfitLossStatementDTO(BaseModel):
    financial_year: str
    period_range: str
    operating_revenue_paise: int
    operating_revenue_inr: float
    other_income_paise: int
    other_income_inr: float
    total_revenue_paise: int
    total_revenue_inr: float
    direct_expenses_paise: int
    direct_expenses_inr: float
    operating_expenses_paise: int
    operating_expenses_inr: float
    administrative_expenses_paise: int
    administrative_expenses_inr: float
    depreciation_paise: int
    depreciation_inr: float
    total_expenses_paise: int
    total_expenses_inr: float
    net_surplus_deficit_paise: int
    net_surplus_deficit_inr: float
    breakdown_by_category: Dict[str, Any]


class BalanceSheetDTO(BaseModel):
    as_of_date: str
    current_assets_paise: int
    current_assets_inr: float
    non_current_assets_paise: int
    non_current_assets_inr: float
    total_assets_paise: int
    total_assets_inr: float
    current_liabilities_paise: int
    current_liabilities_inr: float
    non_current_liabilities_paise: int
    non_current_liabilities_inr: float
    total_liabilities_paise: int
    total_liabilities_inr: float
    fund_balance_equity_paise: int
    fund_balance_equity_inr: float
    period_surplus_deficit_paise: int
    period_surplus_deficit_inr: float
    total_equity_paise: int
    total_equity_inr: float
    total_liabilities_and_equity_paise: int
    total_liabilities_and_equity_inr: float
    is_balanced: bool
    discrepancy_paise: int


class CashFlowStatementDTO(BaseModel):
    as_of_date: str
    period_name: Optional[str] = None
    cash_from_operating_activities_paise: int
    cash_from_operating_activities_inr: float
    cash_from_investing_activities_paise: int
    cash_from_investing_activities_inr: float
    cash_from_financing_activities_paise: int
    cash_from_financing_activities_inr: float
    net_cash_movement_paise: int
    net_cash_movement_inr: float
    opening_cash_balance_paise: int
    opening_cash_balance_inr: float
    closing_cash_balance_paise: int
    closing_cash_balance_inr: float


class AccountingDashboardMetricsDTO(BaseModel):
    total_bank_balance_inr: float
    total_cash_in_hand_inr: float
    total_fee_receivables_inr: float
    total_vendor_payables_inr: float
    current_surplus_deficit_inr: float
    pending_vouchers_count: int
    unreconciled_transactions_count: int
    active_periods_count: int
    recent_vouchers: List[Dict[str, Any]]
