"""Pydantic DTOs for Module 4.11: Student & Parent/Guardian Self-Service Portals.
Provides validation and schemas for student self-service dashboards, profile update requests,
attendance disputes, room service requests, parent/guardian registration, KYC verification,
student-guardian linking, granular access consent scopes, guardian inquiry tickets,
portal notification preferences, and security access logs.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# 1. Student Portal Preferences & Profile DTOs
# =============================================================================

class StudentPreferencesDTO(BaseModel):
    theme: str = Field(default="system", description="light | dark | system")
    dashboard_layout: str = Field(default="standard", description="standard | compact | expanded")
    preferred_language: str = Field(default="en", description="ISO 639-1 language code")

    @field_validator("theme")
    @classmethod
    def validate_theme(cls, v: str) -> str:
        allowed = {"light", "dark", "system"}
        if v not in allowed:
            raise ValueError(f"Invalid theme: {v}. Must be one of {allowed}")
        return v


class ProfileUpdateRequestCreateDTO(BaseModel):
    field_name: str = Field(..., description="Field to be updated")
    new_value: str = Field(..., min_length=1, max_length=512)
    reason: str = Field(..., min_length=3, max_length=1000)
    supporting_document_url: Optional[str] = None

    @field_validator("field_name")
    @classmethod
    def validate_field_name(cls, v: str) -> str:
        allowed = {
            "phone", "current_address", "permanent_address", "city", "state",
            "postal_code", "blood_group", "emergency_contact_name",
            "emergency_contact_phone", "guardian_phone", "guardian_email"
        }
        if v not in allowed:
            raise ValueError(
                f"Field '{v}' cannot be edited directly by student. "
                f"Permitted fields are: {sorted(list(allowed))}"
            )
        return v


class ProfileUpdateRequestReviewDTO(BaseModel):
    action: str = Field(..., description="Approved | Rejected")
    review_notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        allowed = {"Approved", "Rejected"}
        if v not in allowed:
            raise ValueError(f"Invalid review action: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# 2. Student Attendance Dispute DTOs
# =============================================================================

class AttendanceDisputeCreateDTO(BaseModel):
    attendance_id: Optional[int] = None
    attendance_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="YYYY-MM-DD")
    recorded_status: str = Field(..., min_length=1, max_length=32)
    claimed_status: str = Field(..., description="Present | On_Leave | Official_Duty | Medical_Leave")
    reason: str = Field(..., min_length=5, max_length=1000)
    supporting_document_url: Optional[str] = None

    @field_validator("claimed_status")
    @classmethod
    def validate_claimed_status(cls, v: str) -> str:
        allowed = {"Present", "On_Leave", "Official_Duty", "Medical_Leave"}
        if v not in allowed:
            raise ValueError(f"Invalid claimed status: {v}. Must be one of {allowed}")
        return v


class AttendanceDisputeReviewDTO(BaseModel):
    action: str = Field(..., description="Approved | Rejected | Under_Review")
    resolution_remarks: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        allowed = {"Approved", "Rejected", "Under_Review"}
        if v not in allowed:
            raise ValueError(f"Invalid review action: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# 3. Student Service & Room Change Request DTOs
# =============================================================================

class StudentServiceRequestCreateDTO(BaseModel):
    request_type: str = Field(..., description="Room_Change | Mess_Feedback | Bonafide_Certificate | Fee_Receipt_Copy | Hostel_ID_Card | Medical_Appointment_Request | General_Support")
    category: str = Field(default="General", max_length=64)
    subject: str = Field(..., min_length=3, max_length=256)
    description: str = Field(..., min_length=5, max_length=2000)
    priority: str = Field(default="Normal", description="Low | Normal | High | Urgent")

    @field_validator("request_type")
    @classmethod
    def validate_request_type(cls, v: str) -> str:
        allowed = {
            "Room_Change", "Mess_Feedback", "Bonafide_Certificate",
            "Fee_Receipt_Copy", "Hostel_ID_Card", "Medical_Appointment_Request", "General_Support"
        }
        if v not in allowed:
            raise ValueError(f"Invalid service request type: {v}. Must be one of {allowed}")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        allowed = {"Low", "Normal", "High", "Urgent"}
        if v not in allowed:
            raise ValueError(f"Invalid priority: {v}. Must be one of {allowed}")
        return v


class StudentServiceRequestReviewDTO(BaseModel):
    status: str = Field(..., description="In_Progress | Resolved | Rejected | Cancelled")
    resolution_notes: Optional[str] = Field(default=None, max_length=2000)
    assigned_department: Optional[str] = None
    assigned_to: Optional[int] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"In_Progress", "Resolved", "Rejected", "Cancelled"}
        if v not in allowed:
            raise ValueError(f"Invalid status: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# 4. Guardian Account & KYC Verification DTOs
# =============================================================================

class GuardianRegistrationDTO(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=128)
    relationship_to_ward: str = Field(..., description="Father | Mother | Guardian | Local_Guardian | Parent | Other")
    phone: str = Field(..., min_length=7, max_length=20)
    email: str = Field(..., min_length=5, max_length=128)
    occupation: Optional[str] = Field(default=None, max_length=128)
    residential_address: Optional[str] = Field(default=None, max_length=500)
    ward_identifier: str = Field(..., description="Student roll number, registration ID or institutional email")

    @field_validator("relationship_to_ward")
    @classmethod
    def validate_rel(cls, v: str) -> str:
        allowed = {"Father", "Mother", "Guardian", "Local_Guardian", "Parent", "Other"}
        if v not in allowed:
            raise ValueError(f"Invalid relationship: {v}. Must be one of {allowed}")
        return v


class GuardianVerificationSubmitDTO(BaseModel):
    government_id_type: str = Field(..., description="Aadhaar | Passport | Voter_ID | Driving_License | PAN | National_ID")
    id_document_masked: str = Field(..., min_length=4, max_length=64, description="Masked ID e.g. XXXX-XXXX-1234")
    document_proof_url: Optional[str] = None

    @field_validator("government_id_type")
    @classmethod
    def validate_id_type(cls, v: str) -> str:
        allowed = {"Aadhaar", "Passport", "Voter_ID", "Driving_License", "PAN", "National_ID"}
        if v not in allowed:
            raise ValueError(f"Invalid ID type: {v}. Must be one of {allowed}")
        return v


class GuardianVerificationReviewDTO(BaseModel):
    action: str = Field(..., description="Verified | Rejected")
    rejection_reason: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        allowed = {"Verified", "Rejected"}
        if v not in allowed:
            raise ValueError(f"Invalid action: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# 5. Student–Guardian Linking & Scope Management DTOs
# =============================================================================

class StudentGuardianLinkCreateDTO(BaseModel):
    student_id: int = Field(..., gt=0)
    guardian_user_id: int = Field(..., gt=0)
    relationship_type: str = Field(default="Father", description="Father | Mother | Guardian | Legal_Guardian | Local_Guardian | Parent | Other")
    is_primary: bool = True
    is_emergency_contact: bool = True
    valid_until: Optional[str] = None

    @field_validator("relationship_type")
    @classmethod
    def validate_rel_type(cls, v: str) -> str:
        allowed = {"Father", "Mother", "Guardian", "Legal_Guardian", "Local_Guardian", "Parent", "Other"}
        if v not in allowed:
            raise ValueError(f"Invalid relationship type: {v}. Must be one of {allowed}")
        return v


class GuardianAccessScopesUpdateDTO(BaseModel):
    scope_basic_profile: Optional[bool] = None
    scope_hostel_room: Optional[bool] = None
    scope_attendance: Optional[bool] = None
    scope_fee_finances: Optional[bool] = None
    scope_leave_outpass: Optional[bool] = None
    scope_transport: Optional[bool] = None
    scope_announcements: Optional[bool] = None
    scope_documents: Optional[bool] = None
    scope_medical_summary: Optional[bool] = None


class RelationshipRevocationDTO(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)


# =============================================================================
# 6. Guardian Request / Inquiry DTOs
# =============================================================================

class GuardianRequestCreateDTO(BaseModel):
    student_id: int = Field(..., gt=0)
    category: str = Field(..., description="Contact_Update | Information_Clarification | Appointment_Request | Hostel_Inquiry | Fee_Inquiry | Leave_Communication | Transport_Inquiry | General_Query")
    department: str = Field(..., description="Warden | Accounts | Administration | Transport | Chief_Warden")
    subject: str = Field(..., min_length=3, max_length=256)
    description: str = Field(..., min_length=5, max_length=2000)
    priority: str = Field(default="Normal", description="Low | Normal | High | Urgent")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        allowed = {
            "Contact_Update", "Information_Clarification", "Appointment_Request",
            "Hostel_Inquiry", "Fee_Inquiry", "Leave_Communication", "Transport_Inquiry", "General_Query"
        }
        if v not in allowed:
            raise ValueError(f"Invalid inquiry category: {v}. Must be one of {allowed}")
        return v

    @field_validator("department")
    @classmethod
    def validate_department(cls, v: str) -> str:
        allowed = {"Warden", "Accounts", "Administration", "Transport", "Chief_Warden"}
        if v not in allowed:
            raise ValueError(f"Invalid department: {v}. Must be one of {allowed}")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        allowed = {"Low", "Normal", "High", "Urgent"}
        if v not in allowed:
            raise ValueError(f"Invalid priority: {v}. Must be one of {allowed}")
        return v


class GuardianRequestResponseDTO(BaseModel):
    response_text: str = Field(..., min_length=2, max_length=2000)
    status: str = Field(default="Responded", description="Under_Review | Responded | Resolved | Closed")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"Under_Review", "Responded", "Resolved", "Closed"}
        if v not in allowed:
            raise ValueError(f"Invalid status: {v}. Must be one of {allowed}")
        return v


# =============================================================================
# 7. Notification Preferences DTOs
# =============================================================================

class PortalNotificationPreferencesDTO(BaseModel):
    email_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None
    push_enabled: Optional[bool] = None
    leave_alerts: Optional[bool] = None
    attendance_alerts: Optional[bool] = None
    fee_reminders: Optional[bool] = None
    transport_updates: Optional[bool] = None
    announcements: Optional[bool] = None
