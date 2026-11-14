"""Discipline, Incident Management and Sanctions DTOs.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time (< 10ms)
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ==================== INCIDENT DTOs ====================

class DisciplinaryIncidentCreate(BaseModel):
    """Payload for reporting a student misconduct incident."""
    student_id: int = Field(..., gt=0)
    category: str = Field(..., description="Curfew Breach, Noise, Unauthorized Guest, Property Damage, Substance Abuse, Ragging, Violence, Academic Dishonesty, Other")
    severity: str = Field("Medium", description="Low, Medium, High, Critical")
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=10, max_length=2000)
    incident_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    incident_time: Optional[str] = Field(None, max_length=10)
    location: Optional[str] = Field(None, max_length=150)
    witness_statements: Optional[str] = Field("", max_length=2000)
    evidence_urls: Optional[str] = Field("", max_length=1000)


class DisciplinaryIncidentUpdate(BaseModel):
    """Payload for updating investigation findings or status of an incident."""
    status: Optional[str] = Field(None, description="Under_Investigation, Hearing_Scheduled, Action_Taken, Dismissed, Closed")
    investigating_officer_id: Optional[int] = Field(None, gt=0)
    findings: Optional[str] = Field(None, max_length=2000)


class DisciplinaryIncidentResponse(BaseModel):
    """DTO for a reported disciplinary incident."""
    id: int
    incident_number: str
    student_id: int
    student_name: str
    student_roll_no: str
    room_number: Optional[str] = None
    hostel_name: Optional[str] = None
    reported_by: int
    reported_by_name: str
    category: str
    severity: str
    title: str
    description: str
    incident_date: str
    incident_time: Optional[str] = None
    location: Optional[str] = None
    witness_statements: Optional[str] = ""
    evidence_urls: Optional[str] = ""
    status: str
    investigating_officer_id: Optional[int] = None
    investigating_officer_name: Optional[str] = None
    findings: Optional[str] = ""
    created_at: str
    actions: List[Dict[str, Any]] = []


# ==================== DISCIPLINARY ACTION DTOs ====================

class DisciplinaryActionCreate(BaseModel):
    """Payload for issuing a disciplinary sanction or penalty."""
    incident_id: int = Field(..., gt=0)
    student_id: int = Field(..., gt=0)
    action_type: str = Field(..., description="Verbal Warning, Written Warning, Monetary Fine, Community Service, Hostel Suspension, Hostel Expulsion, Counseling Referral")
    description: str = Field(..., min_length=5, max_length=1000)
    fine_amount_paise: int = Field(0, ge=0)
    suspension_start_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    suspension_end_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    hearing_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    defense_statement: Optional[str] = Field("", max_length=2000)


class DisciplinaryAppealRequest(BaseModel):
    """Payload for a student to lodge an appeal against a sanction."""
    appeal_reason: str = Field(..., min_length=10, max_length=2000, description="Detailed justification for appeal")


class DisciplinaryAppealDecisionRequest(BaseModel):
    """Payload for an independent reviewer to rule on an appeal."""
    appeal_decision: str = Field(..., description="Upheld, Overturned, Modified")
    appeal_remarks: str = Field(..., min_length=5, max_length=1000)


class DisciplinaryActionResponse(BaseModel):
    """DTO for a disciplinary action record."""
    id: int
    action_number: str
    incident_id: int
    incident_number: Optional[str] = None
    incident_title: Optional[str] = None
    student_id: int
    student_name: str
    student_roll_no: str
    action_type: str
    description: str
    fine_amount_paise: int
    fine_amount_inr: float
    suspension_start_date: Optional[str] = None
    suspension_end_date: Optional[str] = None
    issued_by: int
    issued_by_name: str
    issued_at: str
    hearing_date: Optional[str] = None
    defense_statement: Optional[str] = ""
    appeal_status: str
    appeal_reason: Optional[str] = ""
    appeal_reviewed_by: Optional[int] = None
    appeal_reviewed_by_name: Optional[str] = None
    appeal_decision_at: Optional[str] = None
    appeal_remarks: Optional[str] = ""
    status: str
