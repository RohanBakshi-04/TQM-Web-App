"""Warden Operations, Shift Handovers and Room Inspection DTOs.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time (< 10ms)
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ==================== WARDEN DASHBOARD DTOs ====================

class WardenDashboardOverview(BaseModel):
    """Aggregated operational dashboard metrics for wardens."""
    hostel_id: Optional[int] = None
    hostel_name: Optional[str] = None
    total_assigned_students: int
    present_today: int
    absent_today: int
    on_leave_today: int
    pending_leave_approvals: int
    active_outpasses: int
    overdue_curfew_outpasses: int
    open_disciplinary_incidents: int
    pending_room_inspections: int
    welfare_followups_due: int
    recent_incidents: List[Dict[str, Any]] = []


# ==================== SHIFT HANDOVER DTOs ====================

class WardenShiftHandoverCreate(BaseModel):
    """Payload for submitting a shift handover to the next incoming warden."""
    hostel_id: int = Field(..., gt=0, description="Hostel identifier")
    shift_name: str = Field(..., description="Morning, Evening, or Night")
    shift_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Shift date YYYY-MM-DD")
    present_students_count: int = Field(0, ge=0)
    absent_students_count: int = Field(0, ge=0)
    on_leave_students_count: int = Field(0, ge=0)
    active_outpasses_count: int = Field(0, ge=0)
    overdue_curfew_count: int = Field(0, ge=0)
    open_incidents_summary: Optional[str] = Field("", max_length=1000)
    notes_and_instructions: str = Field(..., min_length=5, max_length=2000, description="Key operational handover notes")


class WardenShiftHandoverAckRequest(BaseModel):
    """Payload for acknowledging and taking over a shift."""
    acknowledgement_remarks: Optional[str] = Field("", max_length=500)


class WardenShiftHandoverResponse(BaseModel):
    """DTO for a completed or pending shift handover."""
    id: int
    handover_number: str
    hostel_id: int
    hostel_name: Optional[str] = None
    outgoing_warden_id: int
    outgoing_warden_name: str
    incoming_warden_id: Optional[int] = None
    incoming_warden_name: Optional[str] = None
    shift_name: str
    shift_date: str
    present_students_count: int
    absent_students_count: int
    on_leave_students_count: int
    active_outpasses_count: int
    overdue_curfew_count: int
    open_incidents_summary: Optional[str] = ""
    notes_and_instructions: str
    status: str
    acknowledged_at: Optional[str] = None
    created_at: str


# ==================== ROOM INSPECTION DTOs ====================

class RoomInspectionCreate(BaseModel):
    """Payload for logging a physical room inspection."""
    room_id: int = Field(..., gt=0)
    hostel_id: int = Field(..., gt=0)
    inspection_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    cleanliness_score: int = Field(..., ge=1, le=5, description="1 to 5 rating")
    safety_compliance_score: int = Field(..., ge=1, le=5, description="1 to 5 rating")
    unauthorized_items_found: Optional[str] = Field("", max_length=500, description="Contraband, unauthorized heaters, etc.")
    maintenance_issues_noted: Optional[str] = Field("", max_length=500, description="Dampness, faulty wiring, broken locks")
    action_required: Optional[str] = Field("", max_length=500, description="Rectification orders or warning issued")
    status: str = Field("Completed", description="Completed or Follow_Up_Required")


class RoomInspectionResponse(BaseModel):
    """DTO for a logged room inspection record."""
    id: int
    inspection_number: str
    room_id: int
    room_number: Optional[str] = None
    hostel_id: int
    hostel_name: Optional[str] = None
    inspected_by: int
    inspected_by_name: str
    inspection_date: str
    cleanliness_score: int
    safety_compliance_score: int
    unauthorized_items_found: Optional[str] = ""
    maintenance_issues_noted: Optional[str] = ""
    action_required: Optional[str] = ""
    status: str
    created_at: str


# ==================== ABSENT PARENT ALERT DTOs ====================

class ParentAlertTriggerRequest(BaseModel):
    """Payload to trigger parent alerts for unexcused absentees."""
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    session: str = Field("Night Roll-Call", description="Morning, Evening, or Night Roll-Call")
    hostel_id: Optional[int] = Field(None, gt=0)


class ParentAlertTriggerResponse(BaseModel):
    """Summary of parent alerts dispatched."""
    date: str
    session: str
    total_absentees_identified: int
    alerts_dispatched: int
    dispatched_student_ids: List[int]
    message: str
