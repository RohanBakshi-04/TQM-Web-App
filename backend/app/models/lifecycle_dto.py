"""Data Transfer Objects (DTOs) for Student Lifecycle, Academic Progression & Exit Management.

Milestone: M2.2 Phase 07 of 60
Features:
- Student 360° Profile (Personal, Admission, Academic, Hostel, Guardian, Financial, Services)
- 14 Lifecycle States & Transitions
- Academic Progression & Bulk Promotion
- Multi-Type Student Transfers (Campus, Dept, Programme, Hostel, Institution)
- Programme Changes
- Academic Interruptions & Rejoining
- Multi-Department Clearances, Graduation & Exit Workflows
- Chronological Lifecycle Timeline & Real Database Dashboard KPIs
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# =========================================================================
# 1. STUDENT 360° PROFILE DTOs
# =========================================================================

class Student360Personal(BaseModel):
    id: int
    student_id: str
    first_name: str
    last_name: str
    full_name: str
    email: str
    phone: str
    gender: str
    date_of_birth: Optional[str] = None
    blood_group: Optional[str] = None
    current_address: Optional[str] = ""
    permanent_address: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    postal_code: Optional[str] = ""
    country: Optional[str] = "India"
    emergency_contact_name: Optional[str] = ""
    emergency_contact_phone: Optional[str] = ""
    photo_url: Optional[str] = None


class Student360Admission(BaseModel):
    application_id: Optional[int] = None
    application_number: Optional[str] = None
    admission_date: str
    admission_cycle_code: Optional[str] = None
    admission_cycle_name: Optional[str] = None
    institution_id: int
    institution_name: Optional[str] = None
    campus_id: Optional[int] = 1
    campus_name: Optional[str] = None
    admission_category: Optional[str] = "General"
    enrollment_status: str


class Student360Academic(BaseModel):
    department: str
    programme: str
    course: str
    academic_year: str
    current_semester: int
    batch: Optional[str] = None
    roll_number: str
    academic_standing: str = "Good Standing"
    progression_history_count: int = 0


class Student360Hostel(BaseModel):
    has_active_allocation: bool = False
    allocation_id: Optional[int] = None
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = None
    building_name: Optional[str] = None
    floor_number: Optional[int] = None
    room_number: Optional[str] = None
    bed_number: Optional[str] = None
    residency_status: str = "Non-Resident"
    allocated_from: Optional[str] = None
    handover_checkin_completed: bool = False


class Student360Guardian(BaseModel):
    guardian_name: Optional[str] = ""
    guardian_relation: Optional[str] = "Parent"
    guardian_phone: Optional[str] = ""
    guardian_email: Optional[str] = ""
    authorized_communication: bool = True
    linked_parent_user_id: Optional[int] = None


class Student360Financial(BaseModel):
    is_authorized: bool = False
    fee_account_reference: Optional[str] = None
    total_invoiced_amount: float = 0.0
    total_paid_amount: float = 0.0
    outstanding_balance: float = 0.0
    payment_status: str = "No Invoices"
    scholarship_or_concession: Optional[str] = None


class Student360Services(BaseModel):
    attendance_rate_pct: float = 100.0
    total_leave_requests: int = 0
    active_leave_count: int = 0
    active_grievance_count: int = 0
    medical_allergies: Optional[str] = None
    chronic_conditions: Optional[str] = None
    disciplinary_record_count: int = 0
    has_active_disciplinary_action: bool = False


class Student360ProfileResponse(BaseModel):
    student_id_code: str
    current_status: str
    personal: Student360Personal
    admission: Student360Admission
    academic: Student360Academic
    hostel: Student360Hostel
    guardian: Student360Guardian
    financial: Student360Financial
    services: Student360Services
    effective_lifecycle_status: str
    generated_at: str


# =========================================================================
# 2. STUDENT STATUS & LIFECYCLE TRANSITION DTOs
# =========================================================================

VALID_LIFECYCLE_STATUSES = [
    'Applicant', 'Admitted', 'Enrolled', 'Active', 'On Leave', 
    'Academic Hold', 'Suspended', 'Transferred', 'Programme Changed', 
    'Graduated', 'Withdrawn', 'Expelled', 'Deceased', 'Alumni'
]

class StudentStatusChangeRequest(BaseModel):
    new_status: str = Field(..., description="Target lifecycle state")
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    reason: str = Field(..., min_length=3, description="Formal business justification")
    remarks: Optional[str] = None
    supporting_document_url: Optional[str] = None

    @field_validator("new_status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_LIFECYCLE_STATUSES:
            raise ValueError(f"Invalid status '{v}'. Must be one of {VALID_LIFECYCLE_STATUSES}")
        return v


class StudentStatusHistoryResponse(BaseModel):
    id: int
    student_id: int
    previous_status: Optional[str] = None
    new_status: str
    effective_date: str
    reason: str
    changed_by_user_id: Optional[int] = None
    changed_by_username: Optional[str] = None
    remarks: Optional[str] = None
    created_at: str


# =========================================================================
# 3. ACADEMIC PROGRESSION & PROMOTION DTOs
# =========================================================================

VALID_PROGRESSION_DECISIONS = [
    'Promoted', 'Repeated_Semester', 'Repeated_Year', 'Academic_Hold', 
    'Programme_Completed', 'Progression_Exception'
]

class AcademicProgressionRequest(BaseModel):
    new_academic_year: str = Field(..., description="Target academic year, e.g. 2027-2028")
    new_semester: int = Field(..., ge=1, le=12, description="Target semester number")
    decision: str = Field(default="Promoted")
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    credits_completed: float = Field(default=0.0, ge=0.0)
    gpa_score: float = Field(default=0.0, ge=0.0, le=10.0)
    remarks: Optional[str] = None
    supporting_references: Optional[str] = None

    @field_validator("decision")
    @classmethod
    def validate_decision(cls, v: str) -> str:
        if v not in VALID_PROGRESSION_DECISIONS:
            raise ValueError(f"Invalid decision '{v}'. Must be one of {VALID_PROGRESSION_DECISIONS}")
        return v


class AcademicProgressionResponse(BaseModel):
    progression_id: int
    student_id: int
    student_code: str
    previous_academic_year: Optional[str] = None
    new_academic_year: str
    previous_semester: Optional[int] = None
    new_semester: int
    decision: str
    effective_date: str
    decision_maker_user_id: Optional[int] = None
    created_at: str


class BulkPromotionPreviewRequest(BaseModel):
    institution_id: int = Field(default=1)
    campus_id: Optional[int] = None
    department_id: Optional[int] = None
    programme_id: Optional[int] = None
    from_academic_year: str = Field(..., description="Source year, e.g. 2026-2027")
    to_academic_year: str = Field(..., description="Target year, e.g. 2027-2028")
    from_semester: int = Field(..., ge=1, le=12)
    to_semester: int = Field(..., ge=1, le=12)
    min_attendance_pct: float = Field(default=75.0, ge=0.0, le=100.0)


class BulkPromotionCandidate(BaseModel):
    student_id: int
    student_code: str
    student_name: str
    branch: str
    current_year: str
    current_semester: int
    eligible: bool
    ineligibility_reasons: List[str] = []
    attendance_rate: float
    disciplinary_holds: int


class BulkPromotionPreviewResponse(BaseModel):
    total_candidates: int
    eligible_count: int
    ineligible_count: int
    from_academic_year: str
    to_academic_year: str
    from_semester: int
    to_semester: int
    candidates: List[BulkPromotionCandidate]


class BulkPromotionExecuteRequest(BaseModel):
    institution_id: int = Field(default=1)
    campus_id: Optional[int] = None
    from_academic_year: str
    to_academic_year: str
    from_semester: int
    to_semester: int
    student_ids: Optional[List[int]] = None
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    remarks: Optional[str] = "Bulk academic year advancement"


class BulkPromotionResponse(BaseModel):
    batch_code: str
    status: str
    total_processed: int
    promoted_count: int
    ineligible_count: int
    hold_count: int
    execution_time: str
    summary_notes: str


# =========================================================================
# 4. STUDENT TRANSFER DTOs
# =========================================================================

class StudentTransferRequest(BaseModel):
    transfer_type: str = Field(..., description="Campus | Department | Programme | Hostel | Institution")
    student_id: int
    to_institution_id: Optional[int] = None
    to_campus_id: Optional[int] = None
    to_department_id: Optional[int] = None
    to_programme_id: Optional[int] = None
    to_hostel_id: Optional[int] = None
    to_bed_id: Optional[int] = None
    reason: str = Field(..., min_length=5)
    requested_effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    supporting_documents: List[str] = Field(default_factory=list)

    @field_validator("transfer_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        valid = ['Campus', 'Department', 'Programme', 'Hostel', 'Institution']
        if v not in valid:
            raise ValueError(f"Invalid transfer type '{v}'. Must be in {valid}")
        return v


class StudentTransferReviewRequest(BaseModel):
    decision: str = Field(..., description="Approved | Rejected")
    remarks: Optional[str] = None


class StudentTransferResponse(BaseModel):
    id: int
    transfer_number: str
    student_id: int
    transfer_type: str
    from_institution_id: Optional[int] = None
    to_institution_id: Optional[int] = None
    from_campus_id: Optional[int] = None
    to_campus_id: Optional[int] = None
    from_hostel_id: Optional[int] = None
    to_hostel_id: Optional[int] = None
    reason: str
    status: str
    approval_step: str
    completion_date: Optional[str] = None
    created_at: str


# =========================================================================
# 5. PROGRAMME CHANGE DTOs
# =========================================================================

class ProgrammeChangeRequest(BaseModel):
    student_id: int
    to_programme_id: int
    to_branch: str
    reason: str = Field(..., min_length=5)


class ProgrammeChangeReviewRequest(BaseModel):
    decision: str = Field(..., description="Approved | Rejected")
    effective_date: Optional[str] = None
    remarks: Optional[str] = None


class ProgrammeChangeResponse(BaseModel):
    id: int
    request_number: str
    student_id: int
    from_programme_id: Optional[int] = None
    to_programme_id: int
    from_branch: Optional[str] = None
    to_branch: str
    reason: str
    status: str
    eligibility_status: str
    effective_date: Optional[str] = None
    created_at: str


# =========================================================================
# 6. ACADEMIC INTERRUPTION & REJOINING DTOs
# =========================================================================

class InterruptionRequest(BaseModel):
    student_id: int
    interruption_type: str = Field(..., description="Medical | Personal | Approved_Academic_Break | Institutional_Leave | Other")
    start_date: str
    expected_return_date: str
    reason: str = Field(..., min_length=5)
    supporting_document_url: Optional[str] = None
    academic_impact_notes: Optional[str] = None

    @field_validator("interruption_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        valid = ['Medical', 'Personal', 'Approved_Academic_Break', 'Institutional_Leave', 'Other']
        if v not in valid:
            raise ValueError(f"Invalid type '{v}'. Must be in {valid}")
        return v


class InterruptionReviewRequest(BaseModel):
    decision: str = Field(..., description="Approved | Rejected")
    remarks: Optional[str] = None


class RejoiningRequest(BaseModel):
    actual_return_date: str = Field(default_factory=lambda: date.today().isoformat())
    revised_semester: Optional[int] = None
    remarks: Optional[str] = None


class RejoiningReviewRequest(BaseModel):
    decision: str = Field(..., description="Approved | Rejected")
    revised_semester: Optional[int] = None
    remarks: Optional[str] = None


class InterruptionResponse(BaseModel):
    id: int
    interruption_number: str
    student_id: int
    interruption_type: str
    start_date: str
    expected_return_date: str
    actual_return_date: Optional[str] = None
    status: str
    reason: str
    academic_impact_notes: Optional[str] = None
    revised_semester: Optional[int] = None
    created_at: str


# =========================================================================
# 7. GRADUATION, WITHDRAWAL & EXIT DTOs
# =========================================================================

class StudentExitRequest(BaseModel):
    student_id: int
    exit_type: str = Field(..., description="Voluntary_Withdrawal | Admission_Cancellation | Institution_Initiated | Expulsion | Transfer_Out | Programme_Discontinuation | Graduation | Deceased")
    reason: str = Field(..., min_length=5)
    initiated_by: str = Field(default="Student")
    effective_date: str = Field(default_factory=lambda: date.today().isoformat())
    remarks: Optional[str] = None

    @field_validator("exit_type")
    @classmethod
    def validate_exit_type(cls, v: str) -> str:
        valid = [
            'Voluntary_Withdrawal', 'Admission_Cancellation', 'Institution_Initiated', 
            'Expulsion', 'Transfer_Out', 'Programme_Discontinuation', 'Graduation', 'Deceased'
        ]
        if v not in valid:
            raise ValueError(f"Invalid exit type '{v}'. Must be in {valid}")
        return v


class StudentClearanceUpdateRequest(BaseModel):
    department: str = Field(..., description="hostel | finance | inventory | library | security")
    status: str = Field(..., description="Cleared | Waived")
    remarks: Optional[str] = None

    @field_validator("department")
    @classmethod
    def validate_dept(cls, v: str) -> str:
        valid = ['hostel', 'finance', 'inventory', 'library', 'security']
        if v.lower() not in valid:
            raise ValueError(f"Invalid department '{v}'. Must be in {valid}")
        return v.lower()


class StudentExitApprovalRequest(BaseModel):
    decision: str = Field(..., description="Approved | Rejected")
    remarks: Optional[str] = None


class StudentExitResponse(BaseModel):
    id: int
    exit_number: str
    student_id: int
    student_code: str
    exit_type: str
    reason: str
    effective_date: str
    status: str
    hostel_clearance_status: str
    finance_clearance_status: str
    inventory_clearance_status: str
    library_clearance_status: str
    security_clearance_status: str
    all_clearances_completed: bool
    final_status: Optional[str] = None
    created_at: str


# =========================================================================
# 8. TIMELINE & DASHBOARD DTOs
# =========================================================================

class StudentTimelineEventResponse(BaseModel):
    id: int
    student_id: int
    event_type: str
    event_date: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    actor_role: Optional[str] = None
    reference_table: Optional[str] = None
    reference_id: Optional[str] = None
    remarks: Optional[str] = None
    created_at: str


class LifecycleDashboardKPIs(BaseModel):
    total_students: int
    active_students: int
    on_leave_students: int
    academic_hold_students: int
    suspended_students: int
    graduated_students: int
    withdrawn_students: int
    expelled_students: int
    awaiting_progression_count: int
    eligible_for_promotion_count: int
    pending_transfers_count: int
    pending_programme_changes_count: int
    pending_interruptions_count: int
    pending_exits_count: int
    incomplete_clearances_count: int
    department_distribution: Dict[str, int]
    semester_distribution: Dict[str, int]
    status_distribution: Dict[str, int]
