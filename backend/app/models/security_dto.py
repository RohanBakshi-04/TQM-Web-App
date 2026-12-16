"""Security, Surveillance, Gate Control and Emergency DTOs.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Gate Access Control
"""

from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field


class GateEntryLogCreate(BaseModel):
    entry_type: str = Field(..., description="Vehicle, Delivery, Staff, Student_Gate, Contractor, Visitor")
    driver_or_person_name: str = Field(..., min_length=2, max_length=150)
    contact_phone: str = Field(..., min_length=6, max_length=30)
    vehicle_number: Optional[str] = Field(None, max_length=50)
    company_or_agency: Optional[str] = Field(None, max_length=100)
    purpose: str = Field(..., min_length=2, max_length=255)
    destination_hostel_id: Optional[int] = Field(None, gt=0)
    gate_number: str = Field("Main Gate", max_length=50)
    remarks: Optional[str] = Field("", max_length=500)


class GateEntryLogExit(BaseModel):
    remarks: Optional[str] = Field("", max_length=500)


class GateEntryLogResponse(BaseModel):
    id: int
    entry_number: str
    entry_type: str
    driver_or_person_name: str
    contact_phone: str
    vehicle_number: Optional[str] = None
    company_or_agency: Optional[str] = None
    purpose: str
    destination_hostel_id: Optional[int] = None
    gate_number: str
    entry_time: str
    exit_time: Optional[str] = None
    status: str
    security_guard_id: int
    remarks: Optional[str] = ""
    created_at: str


class SecurityIncidentCreate(BaseModel):
    incident_category: str = Field(..., description="Theft, Trespassing, Physical_Altercation, Unauthorized_Entry, Property_Damage, Substance_Violation, Other")
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5)
    location_hostel_id: Optional[int] = Field(None, gt=0)
    specific_location: str = Field(..., min_length=2, max_length=200)
    incident_time: str = Field(..., description="ISO datetime e.g. 2026-11-14T12:00:00")
    severity: str = Field("Medium", description="Low, Medium, High, Critical")


class SecurityIncidentAction(BaseModel):
    action: str = Field(..., description="Investigate, Resolve, Escalate, Dismiss")
    findings: Optional[str] = Field(None, description="Investigative notes / summary")
    corrective_action: Optional[str] = Field(None, description="Action taken / disciplinary referral")


class SecurityIncidentResponse(BaseModel):
    id: int
    incident_number: str
    incident_category: str
    title: str
    description: str
    location_hostel_id: Optional[int] = None
    specific_location: str
    incident_time: str
    severity: str
    reported_by_user_id: int
    status: str
    investigating_officer_id: Optional[int] = None
    findings: Optional[str] = None
    corrective_action: Optional[str] = None
    resolved_at: Optional[str] = None
    created_at: str


class NightPatrolLogCreate(BaseModel):
    patrol_date: str = Field(..., description="YYYY-MM-DD")
    shift: Literal["Night_1", "Night_2", "Day_Patrol"] = Field(..., description="Night_1, Night_2, Day_Patrol")
    route_name: str = Field(..., min_length=2, max_length=100)
    checkpoint_name: str = Field(..., min_length=2, max_length=100)
    status: Literal["Normal", "Incident_Observed", "Secured_Tampered"] = Field("Normal", description="Normal, Incident_Observed, Secured_Tampered")
    observations: Optional[str] = Field("", max_length=500)


class NightPatrolLogResponse(BaseModel):
    id: int
    patrol_date: str
    shift: str
    route_name: str
    checkpoint_name: str
    scanned_at: str
    security_guard_id: int
    status: str
    observations: Optional[str] = ""
    created_at: str


class VisitorBlacklistCreate(BaseModel):
    visitor_name: str = Field(..., min_length=2, max_length=150)
    phone: str = Field(..., min_length=6, max_length=30)
    id_proof_number: Optional[str] = Field(None, max_length=50)
    reason_for_ban: str = Field(..., min_length=5, max_length=500)


class VisitorBlacklistResponse(BaseModel):
    id: int
    visitor_name: str
    phone: str
    id_proof_number: Optional[str] = None
    reason_for_ban: str
    banned_by_user_id: int
    banned_at: str
    is_active: bool
    created_at: str


class EmergencySOSCreate(BaseModel):
    alarm_type: Literal["Medical_Emergency", "Fire_Smoke", "Security_Threat", "Violence_Assault", "Natural_Disaster", "Other"] = Field(
        ..., description="Medical_Emergency, Fire_Smoke, Security_Threat, Violence_Assault, Natural_Disaster, Other"
    )
    location_hostel_id: Optional[int] = Field(None, gt=0)
    specific_location: str = Field(..., min_length=2, max_length=200)
    details: Optional[str] = Field("", max_length=500)


class EmergencySOSAction(BaseModel):
    action: str = Field(..., description="Dispatch, Resolve, False_Alarm")
    response_notes: Optional[str] = Field("", max_length=1000)


class EmergencySOSResponse(BaseModel):
    id: int
    alarm_code: str
    alarm_type: str
    location_hostel_id: Optional[int] = None
    specific_location: str
    triggered_by_user_id: int
    triggered_at: str
    status: str
    response_notes: Optional[str] = ""
    resolved_at: Optional[str] = None
    resolved_by_user_id: Optional[int] = None
    created_at: str


class EmergencyBroadcastCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=5)
    severity: Literal["Advisory", "Urgent", "Critical"] = Field("Urgent", description="Advisory, Urgent, Critical")
    target_scope: Literal["Campus_Wide", "Hostel_Specific"] = Field("Campus_Wide", description="Campus_Wide, Hostel_Specific")
    target_hostel_id: Optional[int] = Field(None, gt=0)
    broadcast_channels: str = Field("In-App,Web-Push", max_length=100)
    expires_at: Optional[str] = None


class EmergencyBroadcastResponse(BaseModel):
    id: int
    broadcast_code: str
    title: str
    message: str
    severity: str
    target_scope: str
    target_hostel_id: Optional[int] = None
    target_hostel_name: Optional[str] = None
    broadcast_channels: str
    issued_by_user_id: int
    is_active: bool
    recipient_count: int = 0
    queued_count: int = 0
    sent_count: int = 0
    delivered_count: int = 0
    failed_count: int = 0
    delivery_status: str = "Delivered"
    issued_at: str
    expires_at: Optional[str] = None
    created_at: str
