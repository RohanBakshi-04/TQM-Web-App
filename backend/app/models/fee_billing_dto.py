"""
Phase 11: Advanced Fee Structure, Billing & Invoice Management DTOs
Decimal-safe financial models using paise representation.
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


class FeeCategoryCreate(BaseModel):
    category_code: str = Field(..., min_length=2, max_length=50, description="Unique category code (e.g., FC-ACAD-TUI)")
    name: str = Field(..., min_length=2, max_length=150, description="Display name for category")
    category_type: str = Field(..., description="Category classification: Academic, Hostel, Mess, Deposit, Penalty, Other")
    description: Optional[str] = None
    accounting_code: Optional[str] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None


class FeeCategoryUpdate(BaseModel):
    name: Optional[str] = None
    category_type: Optional[str] = None
    description: Optional[str] = None
    accounting_code: Optional[str] = None
    is_active: Optional[bool] = None


class FeeComponentCreate(BaseModel):
    fee_structure_id: int
    category_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=150)
    amount_paise: int = Field(..., ge=0, description="Component amount in paise")
    currency: str = "INR"
    billing_frequency: str = Field("Semester", description="One-Time, Monthly, Quarterly, Semester, Annual, Custom")
    is_mandatory: bool = True
    is_refundable: bool = False
    is_taxable: bool = False
    tax_rate_percent: float = Field(0.0, ge=0.0, le=100.0)
    late_fee_applicable: bool = True
    installment_eligible: bool = True
    description: Optional[str] = None


class AdvancedFeeStructureCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    code: Optional[str] = None
    fee_category: str = "Hostel Accommodation Fee"
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    programme: Optional[str] = None
    academic_year: str = "2026-27"
    semester: Optional[str] = "5th"
    room_type: Optional[str] = "Double"
    hostel_id: Optional[int] = None
    student_category: Optional[str] = None
    amount_paise: int = Field(..., ge=0, description="Total structure amount in paise")
    payment_frequency: str = "Semester"
    late_fine_amount_paise: int = Field(0, ge=0)
    effective_start_date: Optional[str] = None
    effective_end_date: Optional[str] = None
    components: Optional[List[Dict[str, Any]]] = None
    description: Optional[str] = None


class AdvancedFeeStructureUpdate(BaseModel):
    name: Optional[str] = None
    amount_paise: Optional[int] = None
    payment_frequency: Optional[str] = None
    late_fine_amount_paise: Optional[int] = None
    effective_start_date: Optional[str] = None
    effective_end_date: Optional[str] = None
    approval_status: Optional[str] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None
    change_summary: Optional[str] = None


class StudentFeeAssignmentCreate(BaseModel):
    student_id: int
    fee_structure_id: int
    academic_year: str = "2026-27"
    semester: Optional[str] = None
    billing_period_id: Optional[int] = None
    remarks: Optional[str] = None


class BulkStudentFeeAssignmentCreate(BaseModel):
    fee_structure_id: int
    academic_year: str = "2026-27"
    semester: Optional[str] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    programme: Optional[str] = None
    hostel_id: Optional[int] = None
    billing_period_id: Optional[int] = None
    student_ids: Optional[List[int]] = None


class BillingPeriodCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    academic_year: str = "2026-27"
    cycle_type: str = Field("Semester", description="Academic_Year, Semester, Monthly, Quarterly, One_Time, Custom")
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: str = Field(..., description="YYYY-MM-DD")
    payment_due_date: str = Field(..., description="YYYY-MM-DD")
    invoice_generation_date: Optional[str] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None


class BillingRunExecuteRequest(BaseModel):
    billing_period_id: int
    fee_structure_id: Optional[int] = None
    academic_year: Optional[str] = None
    semester: Optional[str] = None
    programme: Optional[str] = None
    hostel_id: Optional[int] = None
    is_preview_only: bool = False


class InstallmentScheduleCreate(BaseModel):
    invoice_id: int
    plan_type: str = Field("Equal", description="Equal, Percentage, Custom")
    number_of_installments: int = Field(2, ge=2, le=12)
    installments: Optional[List[Dict[str, Any]]] = None


class LateFeeRuleCreate(BaseModel):
    rule_name: str = Field(..., min_length=3, max_length=150)
    institution_id: Optional[int] = None
    calculation_type: str = Field("Daily", description="Fixed, Daily, Monthly, Percentage")
    rate_paise_or_percent: float = Field(..., ge=0.0)
    grace_period_days: int = Field(7, ge=0)
    maximum_cap_paise: int = Field(100000, ge=0)


class LateFeeAssessRequest(BaseModel):
    invoice_id: Optional[int] = None
    rule_id: Optional[int] = None
    as_of_date: Optional[str] = None


class LateFeeWaiverRequest(BaseModel):
    waiver_reason: str = Field(..., min_length=5, description="Executive justification for waiving late fee")


class FeeAdjustmentRequest(BaseModel):
    invoice_id: int
    adjustment_type: str = Field(..., description="Institutional_Discount, Early_Payment_Discount, Concession, Administrative_Adjustment, Fee_Correction, Penalty_Waiver")
    amount_paise: int = Field(..., gt=0, description="Adjustment amount in paise")
    reason: str = Field(..., min_length=5, description="Detailed justification")
    supporting_document_ref: Optional[str] = None


class FeeAdjustmentDecision(BaseModel):
    action: str = Field(..., description="Approved or Rejected")
    decision_notes: Optional[str] = None


class PaymentAllocationCreate(BaseModel):
    payment_id: int
    invoice_id: int
    installment_id: Optional[int] = None
    allocated_amount_paise: int = Field(..., gt=0)


class InvoiceStatusUpdateRequest(BaseModel):
    new_status: str = Field(..., description="Draft, Generated, Issued, Partially Paid, Paid, Overdue, Cancelled, Adjusted, Written Off")
    reason: Optional[str] = None
