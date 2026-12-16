"""Student Movement, Gate Pass & Curfew Management Data Transfer Objects (DTOs).

Milestone: Module 4.17 — Student Movement, Gate Pass & Curfew Management (Phase 32)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Sub-10ms Gate Processing Latency & Zero-Defect Ingress/Egress Accountability
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ==========================================
# 1. Movement Categories
# ==========================================

class MovementCategoryCreate(BaseModel):
    category_code: str = Field(..., min_length=2, max_length=50)
    category_name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    max_duration_hours: int = Field(12, ge=1, le=720)
    requires_guardian_approval: bool = False
    requires_warden_approval: bool = True
    requires_document: bool = False
    is_overnight: bool = False
    allowed_departure_time: str = Field("06:00")
    curfew_return_time: str = Field("21:00")


# ==========================================
# 2. Curfew Policies
# ==========================================

class CurfewPolicyCreate(BaseModel):
    policy_code: str = Field(..., min_length=2, max_length=50)
    policy_name: str = Field(..., min_length=2, max_length=100)
    hostel_id: Optional[int] = None
    campus_id: Optional[int] = None
    student_category: str = Field("All", description="All, Undergraduate, Postgraduate, First_Year")
    applicable_days: str = Field("ALL", description="ALL, WEEKDAY, WEEKEND, HOLIDAY")
    curfew_time: str = Field("21:00", description="HH:MM format")
    grace_period_minutes: int = Field(15, ge=0, le=120)
    effective_from: str = Field(..., description="YYYY-MM-DD")
    effective_to: Optional[str] = None


class CurfewPolicyUpdate(BaseModel):
    policy_name: Optional[str] = None
    curfew_time: Optional[str] = None
    grace_period_minutes: Optional[int] = None
    applicable_days: Optional[str] = None
    effective_to: Optional[str] = None
    is_active: Optional[bool] = None


# ==========================================
# 3. Student Movement Requests
# ==========================================

class MovementRequestCreate(BaseModel):
    movement_category: str = Field(..., description="Day_Out, Short_Outpass, Overnight_Leave, Home_Leave, Weekend_Leave, Emergency_Leave, Medical_Leave, Official_Duty, Academic_Visit, Sports_Event, Other")
    category_id: Optional[int] = None
    planned_departure_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    expected_return_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    destination: str = Field(..., min_length=2, max_length=255)
    purpose: str = Field(..., min_length=3, max_length=500)
    emergency_contact: Optional[str] = None
    travel_details: Optional[str] = None
    supporting_document_url: Optional[str] = None
    student_id: Optional[int] = None  # If submitted by admin/warden on behalf


class MovementApprovalRequest(BaseModel):
    remarks: Optional[str] = Field("", max_length=500)


class MovementRejectionRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500, description="Mandatory reason for denying movement")


class GuardianConsentRequest(BaseModel):
    consent_decision: str = Field(..., description="Approved or Rejected")
    remarks: Optional[str] = Field("", max_length=500)


# ==========================================
# 4. Student Gate Passes
# ==========================================

class StudentPassGenerateRequest(BaseModel):
    movement_id: int
    valid_hours_extension: Optional[int] = Field(0, ge=0, le=48)
    is_single_entry: bool = True


class GateVerificationRequest(BaseModel):
    qr_token: Optional[str] = None
    pass_number: Optional[str] = None
    gate_id: int
    direction: str = Field("Exit", description="Exit (departure) or Entry (return)")
    verification_method: str = Field("QR_Scan", description="QR_Scan, RFID_Tap, Manual_Desk, Biometric")
    remarks: Optional[str] = None


# ==========================================
# 5. Curfew Violations & Adjudication
# ==========================================

class CurfewViolationReviewRequest(BaseModel):
    resolution_status: str = Field(..., description="Warning_Issued, Disciplinary_Escalated, Exonerated_Excused, Closed")
    resolution_remarks: str = Field(..., min_length=3, max_length=500)


class CurfewExplanationRequest(BaseModel):
    explanation: str = Field(..., min_length=5, max_length=1000)


# ==========================================
# 6. Leave Extensions & Early Return
# ==========================================

class MovementExtensionCreate(BaseModel):
    movement_id: int
    requested_return_time: str = Field(..., description="YYYY-MM-DD HH:MM:SS")
    reason: str = Field(..., min_length=5, max_length=500)
    supporting_document_url: Optional[str] = None


class MovementExtensionApproval(BaseModel):
    decision: str = Field(..., description="Approved or Rejected")
    remarks: Optional[str] = Field("", max_length=500)


# ==========================================
# 7. Movement Restrictions (Blackout/Lockdown)
# ==========================================

class MovementRestrictionCreate(BaseModel):
    scope: str = Field("Campus_Wide", description="Campus_Wide, Hostel_Specific, Individual_Student")
    student_id: Optional[int] = None
    hostel_id: Optional[int] = None
    reason: str = Field(..., min_length=5, max_length=500)
    restriction_type: str = Field("Exam_Curfew", description="Exam_Curfew, Disciplinary_Suspension, Health_Quarantine, Special_Event_Lockdown")
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: str = Field(..., description="YYYY-MM-DD")


# ==========================================
# 8. Emergency Presence Snapshot
# ==========================================

class EmergencyRollCallTrigger(BaseModel):
    reason: Optional[str] = "Emergency Evacuation Roll-Call"
