"""Lost & Found, Student Belongings & Personal Property Management DTOs.

Milestone: Module 4.15 — Lost & Found, Student Belongings & Personal Property Management (Phase 30)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Chain of Custody, Dispute Prevention & Secure Handover Accountability
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# 1. CATEGORIES
# =============================================================================

class LostFoundCategoryCreate(BaseModel):
    category_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    category_type: str = Field("Personal", description="Personal, Electronics, Common, Institutional, High_Value")
    is_high_value: bool = Field(False)
    requires_serial_number: bool = Field(False)
    default_holding_days: int = Field(60, ge=7, le=365)
    special_handling_notes: Optional[str] = Field("", max_length=500)
    is_active: bool = Field(True)


class LostFoundCategoryUpdate(BaseModel):
    name: Optional[str] = None
    category_type: Optional[str] = None
    is_high_value: Optional[bool] = None
    requires_serial_number: Optional[bool] = None
    default_holding_days: Optional[int] = None
    special_handling_notes: Optional[str] = None
    is_active: Optional[bool] = None


class LostFoundCategoryResponse(BaseModel):
    id: int
    category_code: str
    name: str
    category_type: str
    is_high_value: bool
    requires_serial_number: bool
    default_holding_days: int
    special_handling_notes: Optional[str] = ""
    is_active: bool
    created_at: Optional[str] = None


# =============================================================================
# 2. LOST ITEM REPORTS
# =============================================================================

class LostItemReportCreate(BaseModel):
    category_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    distinguishing_marks: Optional[str] = Field("", max_length=1000)
    brand: Optional[str] = Field("", max_length=100)
    model: Optional[str] = Field("", max_length=100)
    colour: Optional[str] = Field("", max_length=50)
    serial_number: Optional[str] = Field("", max_length=100)
    estimated_value_paise: Optional[int] = Field(0, ge=0)
    date_lost: str = Field(..., description="YYYY-MM-DD")
    approximate_time: Optional[str] = Field("", max_length=50)
    campus_id: Optional[int] = Field(None, gt=0)
    hostel_id: Optional[int] = Field(None, gt=0)
    building_id: Optional[int] = Field(None, gt=0)
    room_id: Optional[int] = Field(None, gt=0)
    specific_location: str = Field(..., min_length=2, max_length=255)
    contact_preference: Optional[str] = Field("Phone", description="Phone, Email, In_Person, App_Notification")
    contact_phone: Optional[str] = Field("", max_length=50)
    contact_email: Optional[str] = Field("", max_length=100)
    photograph_url: Optional[str] = Field("", max_length=500)
    remarks: Optional[str] = Field("", max_length=500)


class LostItemReportUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    distinguishing_marks: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    colour: Optional[str] = None
    serial_number: Optional[str] = None
    estimated_value_paise: Optional[int] = None
    date_lost: Optional[str] = None
    approximate_time: Optional[str] = None
    specific_location: Optional[str] = None
    contact_preference: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    photograph_url: Optional[str] = None
    status: Optional[str] = None  # Draft, Submitted, Under_Review, Searching, Potential_Match_Found, Recovered, Closed, Cancelled
    remarks: Optional[str] = None


class LostItemReportResponse(BaseModel):
    id: int
    report_number: str
    reported_by_user_id: int
    reported_by_name: Optional[str] = ""
    owner_type: str
    owner_id: int
    owner_name: Optional[str] = ""
    category_id: int
    category_name: Optional[str] = ""
    title: str
    description: str
    distinguishing_marks: Optional[str] = ""
    brand: Optional[str] = ""
    model: Optional[str] = ""
    colour: Optional[str] = ""
    serial_number: Optional[str] = ""
    estimated_value_paise: int
    date_lost: str
    approximate_time: Optional[str] = ""
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = ""
    building_id: Optional[int] = None
    room_id: Optional[int] = None
    specific_location: str
    contact_preference: str
    contact_phone: Optional[str] = ""
    contact_email: Optional[str] = ""
    photograph_url: Optional[str] = ""
    status: str
    linked_security_incident_id: Optional[int] = None
    remarks: Optional[str] = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 3. FOUND ITEMS
# =============================================================================

class FoundItemCreate(BaseModel):
    category_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    identifying_characteristics: Optional[str] = Field("", max_length=1000)
    brand: Optional[str] = Field("", max_length=100)
    model: Optional[str] = Field("", max_length=100)
    colour: Optional[str] = Field("", max_length=50)
    serial_number: Optional[str] = Field("", max_length=100)
    estimated_value_paise: Optional[int] = Field(0, ge=0)
    date_found: str = Field(..., description="YYYY-MM-DD")
    time_found: Optional[str] = Field("", max_length=50)
    campus_id: Optional[int] = Field(None, gt=0)
    hostel_id: Optional[int] = Field(None, gt=0)
    building_id: Optional[int] = Field(None, gt=0)
    room_id: Optional[int] = Field(None, gt=0)
    specific_location: str = Field(..., min_length=2, max_length=255)
    found_by_name: Optional[str] = Field("", max_length=150)
    found_by_contact: Optional[str] = Field("", max_length=100)
    initial_condition: str = Field("Intact", description="Intact, Minor_Damage, Severe_Damage, Working, Non_Functional")
    custody_location: str = Field("Hostel Security Desk", max_length=150)
    storage_locker_ref: Optional[str] = Field("", max_length=100)
    is_sensitive: bool = Field(False)
    is_high_value: bool = Field(False)
    photograph_url: Optional[str] = Field("", max_length=500)
    remarks: Optional[str] = Field("", max_length=500)


class FoundItemUpdate(BaseModel):
    title: Optional[str] = None
    category_id: Optional[int] = None
    description: Optional[str] = None
    identifying_characteristics: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    colour: Optional[str] = None
    serial_number: Optional[str] = None
    estimated_value_paise: Optional[int] = None
    initial_condition: Optional[str] = None
    custody_location: Optional[str] = None
    storage_locker_ref: Optional[str] = None
    is_sensitive: Optional[bool] = None
    is_high_value: Optional[bool] = None
    photograph_url: Optional[str] = None
    status: Optional[str] = None  # Reported, Received, In_Custody, Under_Identification, Claim_Pending, Returned, Disputed, Unclaimed, Disposed
    remarks: Optional[str] = None


class FoundItemResponse(BaseModel):
    id: int
    reference_number: str
    category_id: int
    category_name: Optional[str] = ""
    title: str
    description: str
    identifying_characteristics: Optional[str] = ""
    brand: Optional[str] = ""
    model: Optional[str] = ""
    colour: Optional[str] = ""
    serial_number: Optional[str] = ""
    estimated_value_paise: int
    date_found: str
    time_found: Optional[str] = ""
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = ""
    building_id: Optional[int] = None
    room_id: Optional[int] = None
    specific_location: str
    found_by_user_id: Optional[int] = None
    found_by_name: Optional[str] = ""
    found_by_contact: Optional[str] = ""
    received_by_user_id: int
    received_by_name: Optional[str] = ""
    initial_condition: str
    custody_location: str
    storage_locker_ref: Optional[str] = ""
    is_sensitive: bool
    is_high_value: bool
    photograph_url: Optional[str] = ""
    qr_code_token: str
    status: str
    linked_security_incident_id: Optional[int] = None
    custody_review_due_date: Optional[str] = None
    remarks: Optional[str] = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 4. MATCHING ENGINE
# =============================================================================

class LostFoundMatchReview(BaseModel):
    review_status: str = Field(..., description="Confirmed, Rejected, Investigating")
    review_notes: Optional[str] = Field("", max_length=1000)


class LostFoundMatchResponse(BaseModel):
    id: int
    match_code: str
    lost_report_id: int
    lost_report_number: Optional[str] = ""
    lost_title: Optional[str] = ""
    found_item_id: int
    found_reference_number: Optional[str] = ""
    found_title: Optional[str] = ""
    match_score: int
    confidence_level: str
    match_explanation: str
    review_status: str
    reviewed_by_user_id: Optional[int] = None
    reviewed_by_name: Optional[str] = ""
    review_notes: Optional[str] = ""
    matched_at: Optional[str] = None
    reviewed_at: Optional[str] = None


# =============================================================================
# 5. CUSTODY TRANSFERS
# =============================================================================

class CustodyTransferCreate(BaseModel):
    found_item_id: int = Field(..., gt=0)
    to_custodian_id: int = Field(..., gt=0)
    to_location: str = Field(..., min_length=3, max_length=150)
    transfer_reason: str = Field(..., min_length=3, max_length=500)
    item_condition: Optional[str] = Field("Intact", max_length=50)


class CustodyTransferResponse(BaseModel):
    id: int
    transfer_code: str
    found_item_id: int
    item_title: Optional[str] = ""
    from_custodian_id: int
    from_custodian_name: Optional[str] = ""
    to_custodian_id: int
    to_custodian_name: Optional[str] = ""
    from_location: str
    to_location: str
    transfer_reason: str
    item_condition: str
    authorized_by_user_id: int
    authorized_by_name: Optional[str] = ""
    transferred_at: Optional[str] = None


# =============================================================================
# 6. ITEM CLAIMS & VERIFICATION
# =============================================================================

class ItemClaimCreate(BaseModel):
    found_item_id: int = Field(..., gt=0)
    lost_report_id: Optional[int] = Field(None, gt=0)
    ownership_description: str = Field(..., min_length=10, max_length=2000)
    private_distinguishing_details: str = Field(..., min_length=5, max_length=1000)
    supporting_evidence_url: Optional[str] = Field("", max_length=500)


class ItemClaimAction(BaseModel):
    status: str = Field(..., description="Approved, Rejected, Additional_Evidence_Required")
    verification_notes: Optional[str] = Field("", max_length=1000)
    rejection_reason: Optional[str] = Field("", max_length=1000)


class ItemClaimResponse(BaseModel):
    id: int
    claim_code: str
    found_item_id: int
    found_reference_number: Optional[str] = ""
    found_title: Optional[str] = ""
    lost_report_id: Optional[int] = None
    claimant_user_id: int
    claimant_name: Optional[str] = ""
    claimant_type: str
    claimant_owner_id: int
    ownership_description: str
    private_distinguishing_details: str
    supporting_evidence_url: Optional[str] = ""
    status: str
    verified_by_user_id: Optional[int] = None
    verified_by_name: Optional[str] = ""
    verification_notes: Optional[str] = ""
    rejection_reason: Optional[str] = ""
    verified_at: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 7. DISPUTED OWNERSHIP
# =============================================================================

class ItemDisputeCreate(BaseModel):
    found_item_id: int = Field(..., gt=0)
    primary_claim_id: int = Field(..., gt=0)
    contesting_claim_id: int = Field(..., gt=0)
    investigation_notes: Optional[str] = Field("", max_length=1000)


class ItemDisputeResolve(BaseModel):
    dispute_status: str = Field(..., description="Resolved, Escalated_To_Chief_Warden, Referred_To_Police")
    resolution_decision: str = Field(..., min_length=5, max_length=1000)
    awarded_claim_id: Optional[int] = Field(None, gt=0)


class ItemDisputeResponse(BaseModel):
    id: int
    dispute_code: str
    found_item_id: int
    found_title: Optional[str] = ""
    primary_claim_id: int
    primary_claimant_name: Optional[str] = ""
    contesting_claim_id: int
    contesting_claimant_name: Optional[str] = ""
    investigating_officer_id: int
    investigating_officer_name: Optional[str] = ""
    dispute_status: str
    investigation_notes: Optional[str] = ""
    resolution_decision: Optional[str] = ""
    awarded_claim_id: Optional[int] = None
    resolved_at: Optional[str] = None
    created_at: Optional[str] = None


# =============================================================================
# 8. ITEM HANDOVER & RETURN
# =============================================================================

class ItemHandoverCreate(BaseModel):
    claim_id: int = Field(..., gt=0)
    recipient_id_type: str = Field(..., description="Student_ID, Employee_ID, Aadhaar, Passport, Driver_License, Other")
    recipient_id_number: str = Field(..., min_length=2, max_length=100)
    item_condition_at_handover: Optional[str] = Field("Good", max_length=50)
    witness_officer_id: Optional[int] = Field(None, gt=0)
    recipient_acknowledgment_notes: Optional[str] = Field("", max_length=500)


class ItemHandoverResponse(BaseModel):
    id: int
    handover_code: str
    found_item_id: int
    found_title: Optional[str] = ""
    claim_id: int
    recipient_user_id: int
    recipient_name: str
    recipient_id_type: str
    recipient_id_number: str
    releasing_officer_id: int
    releasing_officer_name: Optional[str] = ""
    witness_officer_id: Optional[int] = None
    witness_officer_name: Optional[str] = ""
    item_condition_at_handover: str
    handover_status: str
    recipient_acknowledgment_notes: Optional[str] = ""
    digital_acknowledgment_hash: Optional[str] = ""
    receipt_number: str
    handed_over_at: Optional[str] = None


# =============================================================================
# 9. UNCLAIMED PROPERTY
# =============================================================================

class UnclaimedReviewCreate(BaseModel):
    found_item_id: int = Field(..., gt=0)
    recommendation: str = Field(..., description="Auction, Donate_To_Charity, Institutional_Repurpose, Recycle_Purge, Extend_Holding")
    justification: str = Field(..., min_length=5, max_length=1000)


class UnclaimedReviewAction(BaseModel):
    action: str = Field(..., description="Approve, Reject, Execute")
    execution_notes: Optional[str] = Field("", max_length=1000)


class UnclaimedReviewResponse(BaseModel):
    id: int
    review_code: str
    found_item_id: int
    found_title: Optional[str] = ""
    days_in_custody: int
    review_date: str
    custody_verified: bool
    recommendation: str
    justification: str
    reviewed_by_user_id: int
    reviewed_by_name: Optional[str] = ""
    approval_status: str
    approved_by_user_id: Optional[int] = None
    approved_by_name: Optional[str] = ""
    execution_notes: Optional[str] = ""
    executed_at: Optional[str] = None
    created_at: Optional[str] = None


# =============================================================================
# 10. STUDENT PERSONAL BELONGINGS VOLUNTARY REGISTRY
# =============================================================================

class StudentBelongingCreate(BaseModel):
    category_id: int = Field(..., gt=0)
    item_name: str = Field(..., min_length=3, max_length=150)
    brand: Optional[str] = Field("", max_length=100)
    model: Optional[str] = Field("", max_length=100)
    serial_number: Optional[str] = Field("", max_length=100)
    colour: Optional[str] = Field("", max_length=50)
    distinguishing_marks: Optional[str] = Field("", max_length=500)
    approximate_value_paise: Optional[int] = Field(0, ge=0)
    photograph_url: Optional[str] = Field("", max_length=500)


class StudentBelongingUpdate(BaseModel):
    item_name: Optional[str] = None
    category_id: Optional[int] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    colour: Optional[str] = None
    distinguishing_marks: Optional[str] = None
    approximate_value_paise: Optional[int] = None
    photograph_url: Optional[str] = None
    is_active: Optional[bool] = None


class StudentBelongingResponse(BaseModel):
    id: int
    registration_code: str
    student_id: int
    student_name: Optional[str] = ""
    category_id: int
    category_name: Optional[str] = ""
    item_name: str
    brand: Optional[str] = ""
    model: Optional[str] = ""
    serial_number: Optional[str] = ""
    colour: Optional[str] = ""
    distinguishing_marks: Optional[str] = ""
    approximate_value_paise: int
    photograph_url: Optional[str] = ""
    is_verified: bool
    is_active: bool
    registered_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 11. SECURITY INCIDENT ESCALATION
# =============================================================================

class LostFoundSecurityEscalationCreate(BaseModel):
    severity: str = Field("Medium", description="Low, Medium, High, Critical")
    incident_category: str = Field("Theft", description="Theft, Property_Damage, Other")
    escalation_reason: str = Field(..., min_length=5, max_length=1000)


# =============================================================================
# 12. DASHBOARD METRICS & TELEMETRY
# =============================================================================

class LostFoundDashboardMetricsResponse(BaseModel):
    total_lost_reports: int
    total_found_items: int
    open_lost_reports: int
    items_in_custody: int
    potential_matches: int
    pending_claims: int
    claims_under_verification: int
    approved_claims: int
    disputed_items: int
    returned_items: int
    unclaimed_items: int
    high_value_items_in_custody: int
    registered_student_belongings: int
    average_recovery_days: float
    category_breakdown: List[Dict[str, Any]]
    monthly_trend: List[Dict[str, Any]]
