"""
Pydantic DTOs for Phase 18: Payroll, Salary, Allowance & Statutory Deduction Management
Module 4.3
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


# =====================================================================
# Salary Structure DTOs
# =====================================================================
class SalaryStructureCreate(BaseModel):
    structure_code: str = Field(..., description="Unique structure code e.g. STR-WARDEN-L2")
    structure_name: str
    pay_grade: str = Field(..., description="Grade_A, Grade_B, Grade_C, Grade_D, Contractual, Executive")
    applicable_category: str = "Permanent"
    effective_from: str
    basic_salary_paise: int = Field(..., description="Base salary in integer paise (e.g. 4500000)")
    da_pct: float = Field(default=10.0, description="Dearness Allowance percentage")
    hra_pct: float = Field(default=20.0, description="House Rent Allowance percentage")
    conveyance_allowance_paise: int = Field(default=200000)
    medical_allowance_paise: int = Field(default=150000)
    special_allowance_paise: int = Field(default=250000)
    overtime_rate_multiplier: float = Field(default=1.5)
    pf_rate_employee_pct: float = Field(default=12.0)
    pf_rate_employer_pct: float = Field(default=12.0)
    esi_rate_employee_pct: float = Field(default=0.75)
    esi_rate_employer_pct: float = Field(default=3.25)
    is_active: bool = True


class SalaryStructureUpdate(BaseModel):
    structure_name: Optional[str] = None
    pay_grade: Optional[str] = None
    applicable_category: Optional[str] = None
    basic_salary_paise: Optional[int] = None
    da_pct: Optional[float] = None
    hra_pct: Optional[float] = None
    conveyance_allowance_paise: Optional[int] = None
    medical_allowance_paise: Optional[int] = None
    special_allowance_paise: Optional[int] = None
    overtime_rate_multiplier: Optional[float] = None
    pf_rate_employee_pct: Optional[float] = None
    pf_rate_employer_pct: Optional[float] = None
    esi_rate_employee_pct: Optional[float] = None
    esi_rate_employer_pct: Optional[float] = None
    is_active: Optional[bool] = None


class SalaryStructureResponse(BaseModel):
    id: int
    structure_code: str
    structure_name: str
    pay_grade: str
    applicable_category: str
    effective_from: str
    basic_salary_paise: int
    da_pct: float
    hra_pct: float
    conveyance_allowance_paise: int
    medical_allowance_paise: int
    special_allowance_paise: int
    overtime_rate_multiplier: float
    pf_rate_employee_pct: float
    pf_rate_employer_pct: float
    esi_rate_employee_pct: float
    esi_rate_employer_pct: float
    is_active: bool
    created_at: Optional[str] = None


# =====================================================================
# Employee Payroll Profile DTOs
# =====================================================================
class PayrollProfileCreate(BaseModel):
    employee_id: int
    payroll_code: Optional[str] = None
    pay_grade: str = "Grade_C"
    salary_payment_mode: str = "Bank_Transfer"
    bank_name: Optional[str] = "State Bank of India"
    bank_branch: Optional[str] = "University Campus Branch"
    bank_account_number: str
    bank_ifsc_code: str = "SBIN0001234"
    pan_number: Optional[str] = None
    pf_uan_number: Optional[str] = None
    esi_number: Optional[str] = None
    pf_eligible: bool = True
    esi_eligible: bool = True
    pt_eligible: bool = True
    tds_regime: str = "New"
    tax_slab_pct: float = 0.0
    base_salary_paise: int = 3500000
    salary_structure_id: Optional[int] = None


class PayrollProfileUpdate(BaseModel):
    pay_grade: Optional[str] = None
    salary_payment_mode: Optional[str] = None
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc_code: Optional[str] = None
    pan_number: Optional[str] = None
    pf_uan_number: Optional[str] = None
    esi_number: Optional[str] = None
    pf_eligible: Optional[bool] = None
    esi_eligible: Optional[bool] = None
    pt_eligible: Optional[bool] = None
    tds_regime: Optional[str] = None
    tax_slab_pct: Optional[float] = None
    base_salary_paise: Optional[int] = None
    salary_structure_id: Optional[int] = None
    is_payroll_active: Optional[bool] = None


class PayrollProfileResponse(BaseModel):
    id: int
    employee_id: int
    employee_code: Optional[str] = None
    employee_name: Optional[str] = None
    department_name: Optional[str] = None
    designation_name: Optional[str] = None
    payroll_code: str
    pay_grade: str
    salary_payment_mode: str
    bank_name: Optional[str]
    bank_branch: Optional[str]
    bank_account_number: Optional[str]
    bank_ifsc_code: Optional[str]
    pan_number: Optional[str]
    pf_uan_number: Optional[str]
    esi_number: Optional[str]
    pf_eligible: bool
    esi_eligible: bool
    pt_eligible: bool
    tds_regime: str
    tax_slab_pct: float
    base_salary_paise: int
    salary_structure_id: Optional[int]
    structure_code: Optional[str] = None
    is_payroll_active: bool


# =====================================================================
# Payroll Period DTOs
# =====================================================================
class PayrollPeriodCreate(BaseModel):
    period_code: str = Field(..., description="Unique period code e.g. PR-2026-12")
    period_name: str
    financial_year_id: int = 1
    start_date: str
    end_date: str
    cutoff_date: str
    disbursement_date: Optional[str] = None


class PayrollPeriodResponse(BaseModel):
    id: int
    period_code: str
    period_name: str
    financial_year_id: Optional[int]
    start_date: str
    end_date: str
    cutoff_date: str
    disbursement_date: Optional[str]
    status: str
    total_employees_count: int
    gross_earnings_paise: int
    total_deductions_paise: int
    net_salaries_paise: int
    employer_contributions_paise: int
    journal_entry_id: Optional[int]
    approved_by_user_id: Optional[int]
    approved_at: Optional[str]


# =====================================================================
# Payroll Calculation & Run DTOs
# =====================================================================
class PayrollRunExecuteRequest(BaseModel):
    payroll_period_id: int
    run_type: str = "Standard"  # Standard, Correction_Rerun, Supplementary, Arrears_Only
    executed_by_user_id: int = 1


class PayrollApprovalRequest(BaseModel):
    action_type: str = Field(..., description="Approved or Rejected")
    action_by_user_id: int
    remarks: Optional[str] = None


class PayrollRunEmployeeResponse(BaseModel):
    id: int
    run_id: int
    employee_id: int
    employee_code: Optional[str] = None
    employee_name: Optional[str] = None
    department_name: Optional[str] = None
    total_calendar_days: int
    payable_days: float
    unpaid_leave_days: float
    overtime_hours: float
    basic_pay_paise: int
    da_paise: int
    hra_paise: int
    conveyance_paise: int
    medical_paise: int
    special_allowance_paise: int
    overtime_pay_paise: int
    bonus_incentive_paise: int
    arrears_pay_paise: int
    gross_earnings_paise: int
    pf_employee_paise: int
    esi_employee_paise: int
    professional_tax_paise: int
    tds_tax_paise: int
    advance_recovery_paise: int
    unpaid_leave_deduction_paise: int
    total_deductions_paise: int
    net_salary_paise: int
    pf_employer_paise: int
    esi_employer_paise: int
    total_employer_cost_paise: int
    status: str


# =====================================================================
# Payslip DTOs
# =====================================================================
class PayslipResponse(BaseModel):
    id: int
    payslip_number: str
    payroll_period_id: int
    period_code: Optional[str] = None
    period_name: Optional[str] = None
    employee_id: int
    employee_code: Optional[str] = None
    employee_name: Optional[str] = None
    designation_name: Optional[str] = None
    department_name: Optional[str] = None
    bank_account_masked: Optional[str] = None
    issue_date: str
    gross_earnings_paise: int
    total_deductions_paise: int
    net_salary_paise: int
    net_salary_words: str
    payment_status: str
    payment_reference: Optional[str] = None
    is_published: bool
    earnings_breakdown: Optional[Dict[str, int]] = None
    deductions_breakdown: Optional[Dict[str, int]] = None


# =====================================================================
# Salary Revisions & Arrears DTOs
# =====================================================================
class SalaryRevisionCreate(BaseModel):
    employee_id: int
    new_structure_id: int
    new_base_paise: int
    effective_date: str
    reason: str
    approved_by_user_id: int


class PayrollArrearsCreate(BaseModel):
    employee_id: int
    from_period: str
    to_period: str
    calculated_arrears_paise: int
    payout_period_id: Optional[int] = None
    notes: Optional[str] = None


# =====================================================================
# Advance Recovery Instruction DTOs
# =====================================================================
class PayrollRecoveryInstructionCreate(BaseModel):
    employee_id: int
    advance_request_id: Optional[int] = None
    total_recoverable_paise: int
    monthly_installment_paise: int


# =====================================================================
# Payment Batch & Disbursement DTOs
# =====================================================================
class PaymentBatchCreate(BaseModel):
    payroll_period_id: int
    payment_method: str = "Bank_Transfer"  # Bank_Transfer, NEFT, RTGS, IMPS, Cheque, Cash
    bank_account_id: int = 2  # Primary Bank Account (SBI)
    processed_by_user_id: int = 1


class PaymentSettleRequest(BaseModel):
    batch_id: int
    utr_reference: str
    settled_by_user_id: int = 1


# =====================================================================
# Accounting Integration DTOs
# =====================================================================
class PayrollJournalPostRequest(BaseModel):
    payroll_period_id: int
    posted_by_user_id: int = 1
