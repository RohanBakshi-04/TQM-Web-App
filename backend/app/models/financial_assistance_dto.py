"""Pydantic Data Transfer Objects for Financial Assistance, Scholarships, Concessions & Refunds (Phase 13).

Strictly enforces integer-paise financial arithmetic and typed validation schemas.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


# -----------------------------------------------------------------------------
# 1. FUNDING SOURCE DTOs
# -----------------------------------------------------------------------------

class FundingSourceCreate(BaseModel):
    source_code: str = Field(..., min_length=3, max_length=50, description="Unique code, e.g. FND-SRC-2026-001")
    name: str = Field(..., min_length=2, max_length=150)
    source_type: str = Field(..., description="Institutional, Government, External_Donor, Corporate_CSR, Endowment")
    institution_id: int
    campus_id: Optional[int] = None
    total_allocated_paise: int = Field(..., ge=0, description="Total allocated funds in paise")
    fiscal_year: str = Field(..., description="e.g. 2026-2027")
    contact_person: Optional[str] = None
    notes: Optional[str] = None


class FundingSourceUpdate(BaseModel):
    name: Optional[str] = None
    total_allocated_paise: Optional[int] = Field(None, ge=0)
    contact_person: Optional[str] = None
    status: Optional[str] = Field(None, description="Active, Exhausted, Suspended, Closed")
    notes: Optional[str] = None


class FundingSourceResponse(BaseModel):
    id: int
    source_code: str
    name: str
    source_type: str
    institution_id: int
    campus_id: Optional[int] = None
    total_allocated_paise: int
    total_allocated_inr: float
    awarded_paise: int
    awarded_inr: float
    disbursed_paise: int
    disbursed_inr: float
    remaining_paise: int
    remaining_inr: float
    fiscal_year: str
    contact_person: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: Optional[str] = None


# -----------------------------------------------------------------------------
# 2. SCHOLARSHIP PROGRAMME DTOs
# -----------------------------------------------------------------------------

class ScholarshipProgrammeCreate(BaseModel):
    programme_code: str = Field(..., min_length=3, max_length=50, description="e.g. SCH-PROG-2026-MERIT")
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    category: str = Field(..., description="Merit, Need_Based, Government_Sponsored, Institutional, Sports_Achievement, Emergency_Aid, Special_Purpose")
    institution_id: int
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    academic_year: str = Field(..., description="e.g. 2026-2027")
    applicable_semester: Optional[str] = None
    funding_source_id: Optional[int] = None
    total_budget_paise: int = Field(0, ge=0)
    max_award_paise: int = Field(0, ge=0)
    award_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    max_beneficiaries: Optional[int] = Field(None, ge=1)
    application_start_date: Optional[str] = None
    application_end_date: Optional[str] = None
    disbursement_method: str = Field("Fee_Adjustment", description="Fee_Adjustment, Direct_Disbursement, Hybrid")
    renewal_allowed: bool = True
    eligibility_criteria_json: Optional[str] = "{}"
    required_documents_json: Optional[str] = "[]"
    status: str = Field("Draft", description="Draft, Published, Active, Suspended, Closed, Archived")


class ScholarshipProgrammeUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    total_budget_paise: Optional[int] = Field(None, ge=0)
    max_award_paise: Optional[int] = Field(None, ge=0)
    award_percentage: Optional[float] = None
    max_beneficiaries: Optional[int] = None
    application_start_date: Optional[str] = None
    application_end_date: Optional[str] = None
    disbursement_method: Optional[str] = None
    renewal_allowed: Optional[bool] = None
    eligibility_criteria_json: Optional[str] = None
    required_documents_json: Optional[str] = None
    status: Optional[str] = None


class ScholarshipProgrammeResponse(BaseModel):
    id: int
    programme_code: str
    name: str
    description: Optional[str] = None
    category: str
    institution_id: int
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    academic_year: str
    applicable_semester: Optional[str] = None
    funding_source_id: Optional[int] = None
    funding_source_name: Optional[str] = None
    total_budget_paise: int
    total_budget_inr: float
    max_award_paise: int
    max_award_inr: float
    award_percentage: Optional[float] = None
    max_beneficiaries: Optional[int] = None
    current_beneficiaries: int = 0
    application_start_date: Optional[str] = None
    application_end_date: Optional[str] = None
    disbursement_method: str
    renewal_allowed: bool
    eligibility_criteria: Optional[Dict[str, Any]] = None
    required_documents: Optional[List[str]] = None
    status: str
    created_at: Optional[str] = None


# -----------------------------------------------------------------------------
# 3. SCHOLARSHIP APPLICATION DTOs
# -----------------------------------------------------------------------------

class ScholarshipApplicationCreate(BaseModel):
    programme_id: int
    student_id: Optional[int] = None  # If student applies self, resolved via token
    academic_year: str = Field(..., description="e.g. 2026-2027")
    semester: Optional[str] = "Semester 1"
    requested_amount_paise: Optional[int] = Field(None, ge=0)
    current_cgpa: Optional[float] = Field(None, ge=0.0, le=10.0)
    family_annual_income_paise: Optional[int] = Field(None, ge=0)
    attendance_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    statement_of_purpose: Optional[str] = None


class ScholarshipApplicationUpdate(BaseModel):
    requested_amount_paise: Optional[int] = Field(None, ge=0)
    current_cgpa: Optional[float] = None
    family_annual_income_paise: Optional[int] = None
    attendance_percentage: Optional[float] = None
    statement_of_purpose: Optional[str] = None


class ApplicationDocumentCreate(BaseModel):
    document_type: str = Field(..., description="Income_Certificate, Marksheet_Transcript, Category_Certificate, Sports_Certificate, Aadhaar_ID, Bank_Passbook, Other")
    document_name: str
    file_path: str
    file_size: Optional[int] = 0


class ApplicationDocumentVerify(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected")
    verification_notes: Optional[str] = None


class ScholarshipApplicationReview(BaseModel):
    assigned_reviewer_id: Optional[int] = None
    eligibility_status: Optional[str] = Field(None, description="Pending, Eligible, Ineligible, Conditional")
    eligibility_notes: Optional[str] = None
    verification_checklist: Optional[Dict[str, bool]] = None
    reviewer_remarks: Optional[str] = None


class ScholarshipApplicationDecision(BaseModel):
    action: str = Field(..., description="Approve, Reject, Return_For_Correction")
    remarks: Optional[str] = None
    rejection_reason: Optional[str] = None
    approved_amount_paise: Optional[int] = Field(None, ge=0)


class ScholarshipApplicationResponse(BaseModel):
    id: int
    application_reference: str
    programme_id: int
    programme_code: Optional[str] = None
    programme_name: Optional[str] = None
    category: Optional[str] = None
    student_id: int
    student_name: Optional[str] = None
    student_roll_no: Optional[str] = None
    academic_year: str
    semester: Optional[str] = None
    requested_amount_paise: Optional[int] = 0
    requested_amount_inr: Optional[float] = 0.0
    current_cgpa: Optional[float] = None
    family_annual_income_paise: Optional[int] = None
    family_annual_income_inr: Optional[float] = None
    attendance_percentage: Optional[float] = None
    statement_of_purpose: Optional[str] = None
    status: str
    assigned_reviewer_id: Optional[int] = None
    eligibility_status: str
    eligibility_notes: Optional[str] = None
    verification_checklist: Optional[Dict[str, Any]] = None
    reviewer_remarks: Optional[str] = None
    committee_remarks: Optional[str] = None
    rejection_reason: Optional[str] = None
    submitted_at: Optional[str] = None
    approved_at: Optional[str] = None
    created_at: Optional[str] = None
    documents: Optional[List[Dict[str, Any]]] = None


# -----------------------------------------------------------------------------
# 4. SCHOLARSHIP AWARD & DISBURSEMENT DTOs
# -----------------------------------------------------------------------------

class ScholarshipAwardCreate(BaseModel):
    application_id: int
    award_amount_paise: int = Field(..., gt=0)
    award_type: str = Field("Fixed", description="Fixed, Percentage, Semester_Based, Annual, One_Time")
    disbursement_method: str = Field("Fee_Adjustment", description="Fee_Adjustment, Direct_Disbursement")
    award_date: Optional[str] = None
    notes: Optional[str] = None


class ScholarshipAwardResponse(BaseModel):
    id: int
    award_reference: str
    application_id: int
    programme_id: int
    programme_name: Optional[str] = None
    student_id: int
    student_name: Optional[str] = None
    award_amount_paise: int
    award_amount_inr: float
    disbursed_amount_paise: int
    disbursed_amount_inr: float
    remaining_amount_paise: int
    remaining_amount_inr: float
    award_type: str
    disbursement_method: str
    award_date: str
    academic_year: str
    semester: Optional[str] = None
    status: str
    awarded_by_user_id: int
    notes: Optional[str] = None
    created_at: Optional[str] = None


class ScholarshipDisbursementCreate(BaseModel):
    award_id: int
    amount_paise: Optional[int] = Field(None, gt=0, description="Omit to disburse full remaining balance")
    disbursement_method: Optional[str] = Field(None, description="Fee_Adjustment, Bank_Transfer, Cheque")
    invoice_id: Optional[int] = Field(None, description="Target invoice ID for Fee_Adjustment")
    payment_reference: Optional[str] = Field(None, description="Bank UTR / cheque reference for direct payout")
    notes: Optional[str] = None


class ScholarshipDisbursementResponse(BaseModel):
    id: int
    disbursement_reference: str
    award_id: int
    student_id: int
    invoice_id: Optional[int] = None
    amount_paise: int
    amount_inr: float
    disbursement_method: str
    payment_reference: Optional[str] = None
    status: str
    disbursed_by_user_id: int
    disbursed_at: Optional[str] = None
    notes: Optional[str] = None


# -----------------------------------------------------------------------------
# 5. SCHOLARSHIP RENEWAL DTOs
# -----------------------------------------------------------------------------

class ScholarshipRenewalCreate(BaseModel):
    original_award_id: int
    academic_year: str = Field(..., description="e.g. 2027-2028")
    semester: Optional[str] = "Semester 1"
    cgpa_achieved: float = Field(..., ge=0.0, le=10.0)
    attendance_percentage: float = Field(..., ge=0.0, le=100.0)
    disciplinary_clearance: bool = True


class ScholarshipRenewalDecision(BaseModel):
    action: str = Field(..., description="Approve, Reject, Suspend")
    approved_amount_paise: Optional[int] = Field(None, ge=0)
    decision_notes: Optional[str] = None


class ScholarshipRenewalResponse(BaseModel):
    id: int
    renewal_reference: str
    original_award_id: int
    student_id: int
    programme_id: int
    academic_year: str
    semester: Optional[str] = None
    cgpa_achieved: float
    attendance_percentage: float
    disciplinary_clearance: bool
    status: str
    approved_amount_paise: Optional[int] = None
    approved_amount_inr: Optional[float] = None
    new_award_id: Optional[int] = None
    decision_date: Optional[str] = None
    decision_notes: Optional[str] = None
    created_at: Optional[str] = None


# -----------------------------------------------------------------------------
# 6. CONCESSION & WAIVER DTOs
# -----------------------------------------------------------------------------

class ConcessionPolicyCreate(BaseModel):
    policy_code: str = Field(..., min_length=3, max_length=50)
    title: str = Field(..., min_length=2, max_length=150)
    concession_category: str = Field(..., description="Sibling_Discount, Staff_Ward, Merit_Concession, Economically_Weaker_Section, Sports_Quota, Special_Waiver, Late_Fee_Waiver")
    institution_id: int
    campus_id: Optional[int] = None
    applicable_fee_heads_json: Optional[str] = '["ALL"]'
    concession_type: str = Field("Fixed", description="Fixed, Percentage")
    concession_value_paise_or_percent: float = Field(..., gt=0)
    max_concession_paise: Optional[int] = Field(None, ge=0)
    combinable: bool = False
    approval_authority_role: str = "accountant"


class ConcessionPolicyResponse(BaseModel):
    id: int
    policy_code: str
    title: str
    concession_category: str
    institution_id: int
    campus_id: Optional[int] = None
    applicable_fee_heads: Optional[List[str]] = None
    concession_type: str
    concession_value_paise_or_percent: float
    max_concession_paise: Optional[int] = None
    combinable: bool
    approval_authority_role: str
    status: str
    created_at: Optional[str] = None


class ConcessionRequestCreate(BaseModel):
    policy_id: Optional[int] = None
    student_id: Optional[int] = None  # Resolved if student self-service
    invoice_id: int
    concession_category: str = Field(..., description="Sibling_Discount, Staff_Ward, Merit_Concession, Economically_Weaker_Section, Sports_Quota, Special_Waiver, Late_Fee_Waiver")
    requested_paise: int = Field(..., gt=0)
    reason: str = Field(..., min_length=3)
    supporting_document_ref: Optional[str] = None


class ConcessionRequestDecision(BaseModel):
    action: str = Field(..., description="Approve, Reject")
    approved_paise: Optional[int] = Field(None, ge=0)
    decision_notes: Optional[str] = None


class ConcessionRequestResponse(BaseModel):
    id: int
    concession_reference: str
    policy_id: Optional[int] = None
    student_id: int
    student_name: Optional[str] = None
    invoice_id: int
    invoice_number: Optional[str] = None
    concession_category: str
    requested_paise: int
    requested_inr: float
    approved_paise: int
    approved_inr: float
    reason: str
    supporting_document_ref: Optional[str] = None
    status: str
    requested_by_user_id: int
    reviewed_by_user_id: Optional[int] = None
    decision_date: Optional[str] = None
    decision_notes: Optional[str] = None
    fee_adjustment_id: Optional[int] = None
    created_at: Optional[str] = None


# -----------------------------------------------------------------------------
# 7. REFUND POLICY & REQUEST DTOs
# -----------------------------------------------------------------------------

class RefundPolicyCreate(BaseModel):
    policy_code: str = Field(..., min_length=3, max_length=50)
    title: str = Field(..., min_length=2, max_length=150)
    refund_reason_type: str = Field(..., description="Admission_Cancellation, Hostel_Withdrawal, Room_Change, Duplicate_Payment, Overpayment, Excess_Caution_Deposit, Exceptional")
    institution_id: int
    campus_id: Optional[int] = None
    time_threshold_days: int = Field(0, ge=0)
    refund_percentage: float = Field(100.0, ge=0.0, le=100.0)
    deduction_paise: int = Field(0, ge=0)
    non_refundable_heads_json: Optional[str] = "[]"
    approval_levels: int = 1


class RefundPolicyResponse(BaseModel):
    id: int
    policy_code: str
    title: str
    refund_reason_type: str
    institution_id: int
    campus_id: Optional[int] = None
    time_threshold_days: int
    refund_percentage: float
    deduction_paise: int
    deduction_inr: float
    non_refundable_heads: Optional[List[str]] = None
    approval_levels: int
    is_active: bool
    version: int
    created_at: Optional[str] = None


class RefundCalculateRequest(BaseModel):
    payment_id: int
    policy_id: Optional[int] = None
    refund_reason_type: Optional[str] = None


class RefundCalculationResult(BaseModel):
    payment_id: int
    original_amount_paise: int
    original_amount_inr: float
    already_refunded_paise: int
    already_refunded_inr: float
    non_refundable_paise: int
    non_refundable_inr: float
    deductions_paise: int
    deductions_inr: float
    eligible_refundable_paise: int
    eligible_refundable_inr: float
    policy_applied: Optional[str] = None


class RefundRequestCreateP13(BaseModel):
    payment_id: int
    policy_id: Optional[int] = None
    requested_paise: Optional[int] = Field(None, gt=0, description="Omit to request maximum calculated eligible refund")
    refund_reason: str = Field(..., min_length=3)
    supporting_document_url: Optional[str] = None
    student_bank_details: Optional[Dict[str, str]] = None


class RefundRequestDecision(BaseModel):
    action: str = Field(..., description="Approve, Reject")
    approved_paise: Optional[int] = Field(None, ge=0)
    rejection_reason: Optional[str] = None


class RefundRequestProcess(BaseModel):
    gateway_provider: Optional[str] = Field("mock_sandbox", description="mock_sandbox, razorpay, cashfree, manual_bank_transfer")
    bank_reference: Optional[str] = Field(None, description="UTR for manual bank payouts")
    processing_notes: Optional[str] = None


class RefundRequestResponseP13(BaseModel):
    id: int
    refund_reference: str
    policy_id: Optional[int] = None
    student_id: int
    student_name: Optional[str] = None
    payment_id: int
    invoice_id: Optional[int] = None
    original_amount_paise: int
    original_amount_inr: float
    already_refunded_paise: int
    already_refunded_inr: float
    non_refundable_paise: int
    deductions_paise: int
    eligible_refundable_paise: int
    eligible_refundable_inr: float
    requested_paise: int
    requested_inr: float
    approved_paise: int
    approved_inr: float
    refund_reason: str
    supporting_document_url: Optional[str] = None
    student_bank_details: Optional[Dict[str, Any]] = None
    status: str
    requested_by_user_id: int
    reviewed_by_user_id: Optional[int] = None
    approved_by_user_id: Optional[int] = None
    approved_at: Optional[str] = None
    rejection_reason: Optional[str] = None
    gateway_refund_transaction_id: Optional[int] = None
    processed_at: Optional[str] = None
    created_at: Optional[str] = None


# -----------------------------------------------------------------------------
# 8. DASHBOARD & REPORT DTOs
# -----------------------------------------------------------------------------

class FinancialAssistanceDashboardMetrics(BaseModel):
    total_funding_allocated_inr: float
    total_funding_awarded_inr: float
    total_funding_disbursed_inr: float
    total_funding_remaining_inr: float
    active_programmes_count: int
    total_applications_count: int
    pending_applications_count: int
    awarded_beneficiaries_count: int
    total_concessions_approved_inr: float
    pending_concessions_count: int
    total_refunds_processed_inr: float
    pending_refund_requests_count: int


class StudentAssistanceSummary(BaseModel):
    student_id: int
    available_programmes: List[Dict[str, Any]]
    my_applications: List[Dict[str, Any]]
    my_awards: List[Dict[str, Any]]
    my_concessions: List[Dict[str, Any]]
    my_refund_requests: List[Dict[str, Any]]
