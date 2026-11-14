"""Student Welfare, Counseling, and Anti-Ragging DTOs.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time (< 10ms)
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ==================== STUDENT WELFARE DTOs ====================

class StudentWelfareRecordCreate(BaseModel):
    """Payload for logging a student welfare check or counseling session."""
    student_id: int = Field(..., gt=0)
    category: str = Field(..., description="Academic, Mental Health, Physical Health, Adjustment/Homesick, Financial Distress, Routine Welfare Check, Special Needs")
    summary: str = Field(..., min_length=3, max_length=200)
    detailed_notes: Optional[str] = Field("", max_length=3000)
    follow_up_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    referral_to: str = Field("None", description="None, Counselor, Medical Officer, Warden, Academic Advisor, Parents")
    confidentiality_level: str = Field("Confidential", description="Standard, Confidential, Strictly_Confidential")
    status: str = Field("Open", description="Open, In_Progress, Resolved, Closed")


class StudentWelfareRecordUpdate(BaseModel):
    """Payload for updating a welfare record status and progress notes."""
    status: Optional[str] = Field(None, description="Open, In_Progress, Resolved, Closed")
    detailed_notes: Optional[str] = Field(None, max_length=3000)
    follow_up_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    referral_to: Optional[str] = None


class StudentWelfareRecordResponse(BaseModel):
    """DTO for a student welfare and counseling record."""
    id: int
    record_number: str
    student_id: int
    student_name: str
    student_roll_no: str
    room_number: Optional[str] = None
    hostel_name: Optional[str] = None
    recorded_by: int
    recorded_by_name: str
    category: str
    summary: str
    detailed_notes: Optional[str] = ""
    follow_up_date: Optional[str] = None
    referral_to: str
    confidentiality_level: str
    status: str
    created_at: str
    updated_at: Optional[str] = None


# ==================== ANTI-RAGGING COMPLAINT DTOs ====================

class AntiRaggingComplaintCreate(BaseModel):
    """Payload for lodging an anti-ragging complaint with optional anonymous protection."""
    student_id: Optional[int] = Field(None, description="Optional: complainant student ID (omitted if anonymous)")
    is_anonymous: bool = Field(False, description="If true, student identity is completely masked and a token is returned")
    accused_description: str = Field(..., min_length=3, max_length=500, description="Names, room numbers, or descriptions of accused individuals")
    incident_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    incident_location: str = Field(..., min_length=3, max_length=200)
    details: str = Field(..., min_length=15, max_length=3000, description="Full details of the incident")
    severity: str = Field("High", description="Medium, High, Critical")
    evidence_urls: Optional[str] = Field("", max_length=1000)


class AntiRaggingInvestigationUpdate(BaseModel):
    """Payload for updating anti-ragging investigation findings and actions taken."""
    status: str = Field(..., description="Investigation_Underway, Committee_Formed, Action_Enforced, Dismissed, Closed")
    assigned_committee_head_id: Optional[int] = Field(None, gt=0)
    findings_report: Optional[str] = Field("", max_length=3000)
    action_taken_summary: Optional[str] = Field("", max_length=2000)


class AntiRaggingComplaintResponse(BaseModel):
    """DTO for an anti-ragging complaint."""
    id: int
    case_number: str
    complainant_student_id: Optional[int] = None
    complainant_name: Optional[str] = None
    is_anonymous: bool
    anonymous_token: Optional[str] = None
    accused_description: str
    incident_date: str
    incident_location: str
    details: str
    severity: str
    evidence_urls: Optional[str] = ""
    status: str
    assigned_committee_head_id: Optional[int] = None
    assigned_committee_head_name: Optional[str] = None
    findings_report: Optional[str] = ""
    action_taken_summary: Optional[str] = ""
    escalated_to_director: bool
    escalated_at: str
    created_at: str
    closed_at: Optional[str] = None
