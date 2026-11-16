"""Admission and Student Governance Data Transfer Objects (DTOs).

Milestone: M2.1 Admissions, Room Allocation & Student Records
Quality Standard: ISO 9001 / TQM Enterprise Compliance / Phase 06 Complete Lifecycle
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


# =========================================================================
# 1. ADMISSION CYCLES DTOs
# =========================================================================

class AdmissionCycleCreate(BaseModel):
    cycle_name: str = Field(..., min_length=3, max_length=150)
    cycle_code: Optional[str] = Field(None, max_length=50, description="Auto-generated if omitted")
    institution_id: int = Field(..., ge=1)
    campus_id: Optional[int] = Field(None, ge=1)
    academic_year: str = Field("2026-2027", max_length=20)
    application_open_date: str = Field(..., description="YYYY-MM-DD")
    application_close_date: str = Field(..., description="YYYY-MM-DD")
    admission_start_date: str = Field(..., description="YYYY-MM-DD")
    admission_end_date: str = Field(..., description="YYYY-MM-DD")
    applicable_programmes: List[str] = Field(default_factory=lambda: ["All"])
    eligible_hostels: List[str] = Field(default_factory=lambda: ["All"])
    available_capacity: int = Field(100, ge=1)
    application_fee_amount: float = Field(500.0, ge=0.0)
    eligibility_requirements: Dict[str, Any] = Field(default_factory=dict)
    required_documents: List[str] = Field(default_factory=lambda: ["photograph", "identity_proof", "academic_certificate", "address_proof"])
    selection_rules: Dict[str, Any] = Field(default_factory=dict)
    offer_validity_days: int = Field(7, ge=1, le=60)
    status: str = Field("Open", description="Draft, Scheduled, Open, Paused, Closed, Archived")


class AdmissionCycleUpdate(BaseModel):
    cycle_name: Optional[str] = None
    campus_id: Optional[int] = None
    academic_year: Optional[str] = None
    application_open_date: Optional[str] = None
    application_close_date: Optional[str] = None
    admission_start_date: Optional[str] = None
    admission_end_date: Optional[str] = None
    applicable_programmes: Optional[List[str]] = None
    eligible_hostels: Optional[List[str]] = None
    available_capacity: Optional[int] = None
    application_fee_amount: Optional[float] = None
    eligibility_requirements: Optional[Dict[str, Any]] = None
    required_documents: Optional[List[str]] = None
    selection_rules: Optional[Dict[str, Any]] = None
    offer_validity_days: Optional[int] = None
    status: Optional[str] = None


class AdmissionCycleStatusUpdate(BaseModel):
    status: str = Field(..., description="Draft, Scheduled, Open, Paused, Closed, Archived")
    reason: Optional[str] = Field("", max_length=500)


class AdmissionCycleResponse(BaseModel):
    id: int
    cycle_code: str
    cycle_name: str
    institution_id: int
    institution_name: Optional[str] = None
    campus_id: Optional[int] = None
    campus_name: Optional[str] = None
    academic_year: str
    application_open_date: str
    application_close_date: str
    admission_start_date: str
    admission_end_date: str
    applicable_programmes: List[str]
    eligible_hostels: List[str]
    available_capacity: int
    application_fee_amount: float
    eligibility_requirements: Dict[str, Any]
    required_documents: List[str]
    selection_rules: Dict[str, Any]
    offer_validity_days: int
    status: str
    total_applications: int = 0
    approved_applications: int = 0
    enrolled_count: int = 0
    remaining_capacity: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =========================================================================
# 2. ONLINE APPLICATION DTOs
# =========================================================================

class AdmissionApplicationCreate(BaseModel):
    applicant_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=7, max_length=25)
    gender: str = Field(..., description="Male, Female, Other")
    branch: str = Field(..., min_length=2, max_length=100)
    academic_year: str = Field("2026-2027", max_length=20)
    category: str = Field("General", description="General, SC, ST, OBC, EWS, Sports, International, PWD")
    merit_score: float = Field(0.0, ge=0.0, le=100.0)
    cycle_id: Optional[int] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    preferred_hostel_id: Optional[int] = None
    preferred_room_type: Optional[str] = Field("Double", description="Single, Double, Triple, Four-Sharing, Dormitory")
    date_of_birth: Optional[str] = Field("2005-01-01", description="YYYY-MM-DD")
    nationality: Optional[str] = Field("Indian", max_length=50)
    previous_institution: Optional[str] = Field("", max_length=200)
    previous_qualification: Optional[str] = Field("", max_length=100)
    course_applied: Optional[str] = Field("", max_length=100)
    guardian_name: Optional[str] = Field("", max_length=150)
    guardian_relation: Optional[str] = Field("Parent", max_length=50)
    guardian_phone: Optional[str] = Field("", max_length=25)
    guardian_email: Optional[str] = Field("", max_length=150)
    emergency_contact_name: Optional[str] = Field("", max_length=150)
    emergency_contact_phone: Optional[str] = Field("", max_length=25)
    permanent_address: Optional[str] = Field("", max_length=500)
    special_requirements: Optional[str] = Field("", max_length=500)
    remarks: Optional[str] = Field("", max_length=500)
    is_draft: bool = Field(False, description="Whether this submission is saved as an incomplete draft")


class AdmissionApplicationUpdate(BaseModel):
    applicant_name: Optional[str] = None
    phone: Optional[str] = None
    gender: Optional[str] = None
    branch: Optional[str] = None
    academic_year: Optional[str] = None
    category: Optional[str] = None
    merit_score: Optional[float] = None
    cycle_id: Optional[int] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    preferred_hostel_id: Optional[int] = None
    preferred_room_type: Optional[str] = None
    date_of_birth: Optional[str] = None
    nationality: Optional[str] = None
    previous_institution: Optional[str] = None
    previous_qualification: Optional[str] = None
    course_applied: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_relation: Optional[str] = None
    guardian_phone: Optional[str] = None
    guardian_email: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    permanent_address: Optional[str] = None
    special_requirements: Optional[str] = None
    remarks: Optional[str] = None


class AdmissionApplicationSubmit(BaseModel):
    confirm_declaration: bool = Field(True, description="Applicant confirms accuracy of submitted details")


class AdmissionApplicationWithdraw(BaseModel):
    withdraw_reason: str = Field(..., min_length=3, max_length=500)


class DuplicateCheckRequest(BaseModel):
    email: str
    phone: Optional[str] = None
    applicant_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    academic_year: Optional[str] = "2026-2027"


class DuplicateCheckResponse(BaseModel):
    has_potential_duplicate: bool
    matched_applications: List[Dict[str, Any]] = Field(default_factory=list)
    matched_students: List[Dict[str, Any]] = Field(default_factory=list)
    risk_level: str = "Low"  # Low, Medium, High


class DuplicateReviewRequest(BaseModel):
    duplicate_flag: bool = Field(..., description="True if confirmed duplicate, False if cleared")
    review_notes: str = Field(..., min_length=3, max_length=1000)


# =========================================================================
# 3. DOCUMENT VERIFICATION DTOs
# =========================================================================

class AdmissionDocumentCreate(BaseModel):
    document_type: str = Field(..., description="photograph, identity_proof, academic_certificate, mark_sheet, transfer_certificate, address_proof, guardian_id, other")
    document_name: str = Field(..., min_length=2, max_length=200)
    file_path: str = Field(..., min_length=3, max_length=500)
    file_size: int = Field(0, ge=0)
    mime_type: Optional[str] = Field("application/pdf", max_length=100)
    file_hash_sha256: Optional[str] = Field(None, max_length=64)


class AdmissionDocumentResponse(BaseModel):
    id: int
    application_id: int
    document_type: str
    document_name: str
    file_path: str
    file_size: int
    mime_type: str
    file_hash_sha256: Optional[str] = None
    verification_status: str
    rejection_reason: Optional[str] = None
    verification_remarks: Optional[str] = None
    verified_by: Optional[int] = None
    verified_by_name: Optional[str] = None
    verified_at: Optional[str] = None
    submitted_at: Optional[str] = None
    created_at: Optional[str] = None


class AdmissionDocumentVerifyRequest(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected, Resubmission_Required, Under_Review")
    rejection_reason: Optional[str] = Field(None, max_length=500)
    verification_remarks: Optional[str] = Field("", max_length=1000)

    @field_validator("verification_status")
    def validate_verification_status(cls, v: str) -> str:
        allowed = {"Verified", "Rejected", "Resubmission_Required", "Under_Review", "Exempted"}
        if v not in allowed:
            raise ValueError(f"Invalid verification status '{v}'. Allowed: {allowed}")
        return v


class AdmissionVerificationRequest(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected, Exempted")
    verification_notes: Optional[str] = Field("", max_length=1000)

    @field_validator("verification_status")
    def validate_verification_status(cls, v: str) -> str:
        allowed = {"Verified", "Rejected", "Exempted"}
        if v not in allowed:
            raise ValueError(f"Invalid verification status '{v}'. Allowed: {allowed}")
        return v


# =========================================================================
# 4. ELIGIBILITY & SELECTION DTOs
# =========================================================================

class EligibilityEvaluationResponse(BaseModel):
    application_id: int
    is_eligible: bool
    eligibility_status: str  # Eligible, Ineligible, Pending
    score: float
    evaluated_criteria: Dict[str, Any]
    blockers: List[str] = Field(default_factory=list)
    remarks: str


class AdmissionMeritReviewCreate(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0)
    decision: str = Field(..., description="Shortlist, Select, Waitlist, Reject")
    remarks: Optional[str] = Field("", max_length=1000)

    @field_validator("decision")
    def validate_decision(cls, v: str) -> str:
        allowed = {"Shortlist", "Select", "Waitlist", "Reject"}
        if v not in allowed:
            raise ValueError(f"Invalid review decision '{v}'. Allowed: {allowed}")
        return v


class AdmissionMeritReviewResponse(BaseModel):
    id: int
    application_id: int
    reviewer_user_id: int
    reviewer_name: Optional[str] = None
    score: float
    decision: str
    remarks: Optional[str] = None
    reviewed_at: str


class StatusTransitionRequest(BaseModel):
    new_status: str = Field(..., description="One of the 13 supported lifecycle stages")
    reason: Optional[str] = Field("", max_length=500)


class AdmissionDecisionRequest(BaseModel):
    decision_status: str = Field(..., description="Approved, Waitlisted, Rejected, Recommended")
    remarks: Optional[str] = Field("", max_length=1000)

    @field_validator("decision_status")
    def validate_decision_status(cls, v: str) -> str:
        allowed = {"Approved", "Waitlisted", "Rejected", "Recommended"}
        if v not in allowed:
            raise ValueError(f"Invalid decision status '{v}'. Allowed: {allowed}")
        return v


# =========================================================================
# 5. ADMISSION OFFER DTOs
# =========================================================================

class AdmissionOfferRequest(BaseModel):
    valid_days: int = Field(7, ge=1, le=60, description="Validity period of offer in days")
    instructions: Optional[str] = Field("Please accept your admission offer and complete fee payment within the stipulated deadline.")


class AdmissionOfferAcceptanceRequest(BaseModel):
    offer_letter_code: str = Field(..., min_length=4, max_length=64)
    applicant_email: str = Field(..., min_length=5, max_length=150)


class AdmissionOfferDeclineRequest(BaseModel):
    offer_letter_code: str = Field(..., min_length=4, max_length=64)
    applicant_email: str = Field(..., min_length=5, max_length=150)
    decline_reason: Optional[str] = Field("", max_length=500)


# =========================================================================
# 6. CAPACITY & ENROLLMENT CONVERSION DTOs
# =========================================================================

class AdmissionCapacityCheckResponse(BaseModel):
    institution_id: int
    institution_name: str
    campus_id: Optional[int] = None
    campus_name: Optional[str] = None
    total_capacity: int
    occupied_beds: int
    available_beds: int
    occupancy_rate: float
    active_cycles_committed: int
    remaining_admission_capacity: int
    can_admit: bool
    warning_notes: Optional[str] = None


class AdmissionRegistrationRequest(BaseModel):
    semester: int = Field(1, ge=1, le=12)
    course: Optional[str] = Field("", max_length=100)
    date_of_birth: Optional[str] = Field("2005-01-01")
    blood_group: Optional[str] = Field("O+")
    city: Optional[str] = Field("")
    state: Optional[str] = Field("")
    postal_code: Optional[str] = Field("")
    country: Optional[str] = Field("India")
    guardian_relation: Optional[str] = Field("Parent")
    guardian_email: Optional[str] = Field("")
    emergency_contact_name: Optional[str] = Field("")
    emergency_contact_phone: Optional[str] = Field("")
    provision_user_account: bool = Field(True, description="Whether to provision login user account for student")


class AdmissionEnrollmentResponse(BaseModel):
    application_id: int
    application_number: str
    student_id: int
    student_code: str
    user_id: Optional[int] = None
    username: Optional[str] = None
    enrollment_date: str
    institution_id: int
    campus_id: Optional[int] = None
    academic_year: str
    status: str = "Enrolled"


# =========================================================================
# 7. RESPONSE & TELEMETRY DTOs
# =========================================================================

class AdmissionApplicationResponse(BaseModel):
    id: int
    application_number: str
    applicant_name: str
    email: str
    phone: str
    gender: str
    branch: str
    academic_year: str
    category: Optional[str] = "General"
    merit_score: Optional[float] = 0.0
    cycle_id: Optional[int] = None
    cycle_name: Optional[str] = None
    institution_id: Optional[int] = 1
    institution_name: Optional[str] = None
    campus_id: Optional[int] = 1
    campus_name: Optional[str] = None
    preferred_hostel_id: Optional[int] = None
    preferred_hostel_name: Optional[str] = None
    preferred_room_type: Optional[str] = None
    date_of_birth: Optional[str] = None
    nationality: Optional[str] = "Indian"
    previous_institution: Optional[str] = None
    previous_qualification: Optional[str] = None
    course_applied: Optional[str] = None
    guardian_name: Optional[str] = ""
    guardian_relation: Optional[str] = "Parent"
    guardian_phone: Optional[str] = ""
    guardian_email: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    permanent_address: Optional[str] = ""
    special_requirements: Optional[str] = None
    application_status: str
    verification_status: Optional[str] = "Pending"
    verification_notes: Optional[str] = ""
    verified_by: Optional[int] = None
    verified_by_name: Optional[str] = None
    verified_at: Optional[str] = None
    eligibility_status: Optional[str] = "Pending"
    eligibility_notes: Optional[str] = None
    decision_status: Optional[str] = "Pending"
    decision_by: Optional[int] = None
    decision_by_name: Optional[str] = None
    decision_at: Optional[str] = None
    offer_letter_code: Optional[str] = None
    offer_generated_at: Optional[str] = None
    offer_expiry_date: Optional[str] = None
    offer_accepted_at: Optional[str] = None
    offer_declined_at: Optional[str] = None
    offer_decline_reason: Optional[str] = None
    withdrawn_at: Optional[str] = None
    withdraw_reason: Optional[str] = None
    application_fee_status: Optional[str] = "Unpaid"
    duplicate_flag: Optional[bool] = False
    registered_student_id: Optional[int] = None
    registered_student_code: Optional[str] = None
    registered_by: Optional[int] = None
    registered_at: Optional[str] = None
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[str] = None
    remarks: Optional[str] = ""
    applied_at: Optional[str] = None
    updated_at: Optional[str] = None


class AdmissionStatsResponse(BaseModel):
    total_applications: int
    draft_applications: int = 0
    submitted_applications: int = 0
    pending_verification: int = 0
    verified: int = 0
    under_review: int = 0
    shortlisted: int = 0
    approved: int = 0
    waitlisted: int = 0
    rejected: int = 0
    offers_issued: int = 0
    offers_accepted: int = 0
    offers_declined: int = 0
    registered: int = 0
    withdrawn: int = 0
    total_admission_capacity: int = 0
    remaining_admission_capacity: int = 0
    average_merit_score: float = 0.0
    category_distribution: Dict[str, int] = Field(default_factory=dict)
    gender_distribution: Dict[str, int] = Field(default_factory=dict)


# ==================== STUDENT LETTER / CERTIFICATE DTOs ====================

class StudentLetterCreate(BaseModel):
    letter_type: str = Field(..., description="bonafide, clearance, hostel_allotment, warning, recommendation, conduct, other")
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=10)
    valid_until: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None

    @field_validator("letter_type")
    def validate_letter_type(cls, v: str) -> str:
        allowed = {"bonafide", "clearance", "hostel_allotment", "warning", "recommendation", "conduct", "other"}
        if v not in allowed:
            raise ValueError(f"Invalid letter_type '{v}'. Allowed: {allowed}")
        return v


class StudentLetterResponse(BaseModel):
    id: int
    student_id: int
    student_name: str
    student_code: str
    letter_type: str
    title: str
    reference_number: str
    content: str
    status: str
    issued_by: Optional[int] = None
    issued_by_name: Optional[str] = None
    issued_at: str
    valid_until: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: str


# ==================== ROOM HANDOVER INSPECTION DTOs ====================

class HandoverItemCheck(BaseModel):
    item: str
    status: str = Field("Good", description="Good, Damaged, Missing, Repaired, Replaced")
    notes: Optional[str] = ""


class RoomHandoverCreate(BaseModel):
    handover_type: str = Field(..., description="check_in or check_out")
    handover_date: Optional[str] = None
    items_checklist: List[HandoverItemCheck] = Field(default_factory=list)
    cleanliness_score: int = Field(5, ge=1, le=5)
    damages_notes: Optional[str] = Field("", max_length=1000)
    damage_assessed_amount: float = Field(0.0, ge=0.0)
    acknowledged_by_student: bool = True
    student_remarks: Optional[str] = Field("", max_length=500)

    @field_validator("handover_type")
    def validate_handover_type(cls, v: str) -> str:
        allowed = {"check_in", "check_out"}
        if v not in allowed:
            raise ValueError(f"Invalid handover_type '{v}'. Allowed: {allowed}")
        return v


class RoomHandoverResponse(BaseModel):
    id: int
    allocation_id: int
    student_id: int
    student_name: str
    room_id: int
    room_number: str
    bed_id: int
    bed_number: str
    hostel_id: int
    hostel_name: str
    handover_type: str
    handover_date: str
    inspected_by: Optional[int] = None
    inspected_by_name: Optional[str] = None
    items_checklist: List[Dict[str, Any]]
    cleanliness_score: int
    damages_notes: Optional[str] = ""
    damage_assessed_amount: float
    acknowledged_by_student: bool
    student_remarks: Optional[str] = ""
    created_at: str
