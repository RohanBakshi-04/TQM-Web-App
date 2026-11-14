"""Admission and Student Governance Data Transfer Objects (DTOs).

Milestone: M2.1 Admissions, Room Allocation & Student Records
Quality Standard: ISO 9001 / TQM Enterprise Compliance
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


class AdmissionApplicationCreate(BaseModel):
    applicant_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=7, max_length=25)
    gender: str = Field(..., description="Male, Female, Other")
    branch: str = Field(..., min_length=2, max_length=100)
    academic_year: str = Field("2026-2027", max_length=20)
    category: str = Field("General", description="General, SC, ST, OBC, EWS, Sports, International, PWD")
    merit_score: float = Field(0.0, ge=0.0, le=100.0)
    preferred_hostel_id: Optional[int] = None
    preferred_room_type: Optional[str] = Field("Double", description="Single, Double, Triple, Four-Sharing, Dormitory")
    guardian_name: Optional[str] = Field("", max_length=150)
    guardian_phone: Optional[str] = Field("", max_length=25)
    permanent_address: Optional[str] = Field("", max_length=500)
    remarks: Optional[str] = Field("", max_length=500)


class AdmissionApplicationUpdate(BaseModel):
    applicant_name: Optional[str] = None
    phone: Optional[str] = None
    gender: Optional[str] = None
    branch: Optional[str] = None
    academic_year: Optional[str] = None
    category: Optional[str] = None
    merit_score: Optional[float] = None
    preferred_hostel_id: Optional[int] = None
    preferred_room_type: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    permanent_address: Optional[str] = None
    remarks: Optional[str] = None


class AdmissionVerificationRequest(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected, Exempted")
    verification_notes: Optional[str] = Field("", max_length=1000)

    @field_validator("verification_status")
    def validate_verification_status(cls, v: str) -> str:
        allowed = {"Verified", "Rejected", "Exempted"}
        if v not in allowed:
            raise ValueError(f"Invalid verification status '{v}'. Allowed: {allowed}")
        return v


class AdmissionDecisionRequest(BaseModel):
    decision_status: str = Field(..., description="Approved, Waitlisted, Rejected, Recommended")
    remarks: Optional[str] = Field("", max_length=1000)

    @field_validator("decision_status")
    def validate_decision_status(cls, v: str) -> str:
        allowed = {"Approved", "Waitlisted", "Rejected", "Recommended"}
        if v not in allowed:
            raise ValueError(f"Invalid decision status '{v}'. Allowed: {allowed}")
        return v


class AdmissionOfferRequest(BaseModel):
    valid_days: int = Field(7, ge=1, le=60, description="Validity period of offer in days")
    instructions: Optional[str] = Field("Please accept your admission offer and complete fee payment within the stipulated deadline.")


class AdmissionOfferAcceptanceRequest(BaseModel):
    offer_letter_code: str = Field(..., min_length=4, max_length=64)
    applicant_email: str = Field(..., min_length=5, max_length=150)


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
    preferred_hostel_id: Optional[int] = None
    preferred_hostel_name: Optional[str] = None
    preferred_room_type: Optional[str] = None
    guardian_name: Optional[str] = ""
    guardian_phone: Optional[str] = ""
    permanent_address: Optional[str] = ""
    application_status: str
    verification_status: Optional[str] = "Pending"
    verification_notes: Optional[str] = ""
    verified_by: Optional[int] = None
    verified_by_name: Optional[str] = None
    verified_at: Optional[str] = None
    decision_status: Optional[str] = "Pending"
    decision_by: Optional[int] = None
    decision_by_name: Optional[str] = None
    decision_at: Optional[str] = None
    offer_letter_code: Optional[str] = None
    offer_generated_at: Optional[str] = None
    offer_accepted_at: Optional[str] = None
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
    pending_verification: int
    verified: int
    approved: int
    waitlisted: int
    rejected: int
    registered: int
    average_merit_score: float
    category_distribution: Dict[str, int]
    gender_distribution: Dict[str, int]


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
