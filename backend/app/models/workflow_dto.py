from pydantic import BaseModel, Field
from typing import Optional, List

# ============================================================================
# 1. GRIEVANCE & ANTI-RAGGING DTOs
# ============================================================================

class GrievanceCreateDTO(BaseModel):
    complainant_type: str = Field("Student", pattern="^(Student|Staff|Parent|Anonymous)$")
    student_id: Optional[int] = None
    category: str = Field(..., pattern="^(Academic_Hostel|Mess_Food|Ragging_Harassment|Discipline_Unfairness|Fee_Dispute|Facility_Neglect|Staff_Misconduct|Security_Safety|General)$")
    subject: str = Field(..., min_length=5, max_length=150)
    description: str = Field(..., min_length=10, max_length=2000)
    priority: str = Field("Medium", pattern="^(Low|Medium|High|Urgent|Critical)$")
    is_anonymous: bool = False

class GrievanceResponseDTO(BaseModel):
    id: int
    grievance_code: str
    complainant_type: str
    student_id: Optional[int] = None
    student_name: Optional[str] = None
    category: str
    subject: str
    description: str
    priority: str
    current_tier: str
    status: str
    assigned_officer_id: Optional[int] = None
    assigned_officer_name: Optional[str] = None
    sla_deadline: str
    is_anonymous: int
    anonymous_token: Optional[str] = None
    created_at: str
    resolved_at: Optional[str] = None

class GrievanceHearingCreateDTO(BaseModel):
    grievance_id: int = Field(..., gt=0)
    hearing_date: str = Field(..., min_length=10, max_length=10)
    hearing_time: str = Field(..., min_length=4, max_length=10)
    venue_or_meeting_link: str = Field(..., min_length=3, max_length=200)
    committee_members_summary: str = Field(..., min_length=3, max_length=250)
    hearing_notes: Optional[str] = ""
    complainant_present: bool = True
    accused_present: bool = True

class GrievanceHearingResponseDTO(BaseModel):
    id: int
    grievance_id: int
    hearing_date: str
    hearing_time: str
    venue_or_meeting_link: str
    committee_members_summary: str
    hearing_notes: Optional[str] = ""
    complainant_present: int
    accused_present: int
    conducted_by: int
    conducted_by_name: Optional[str] = None
    created_at: str

class GrievanceWitnessCreateDTO(BaseModel):
    grievance_id: int = Field(..., gt=0)
    witness_name: str = Field(..., min_length=2, max_length=100)
    witness_role: str = Field(..., min_length=2, max_length=60)
    statement_text: str = Field(..., min_length=10, max_length=2000)

class GrievanceWitnessResponseDTO(BaseModel):
    id: int
    grievance_id: int
    witness_name: str
    witness_role: str
    statement_text: str
    recorded_by: int
    recorded_at: str

class GrievanceATRCreateDTO(BaseModel):
    grievance_id: int = Field(..., gt=0)
    investigation_findings: str = Field(..., min_length=10, max_length=2000)
    disciplinary_verdict: str = Field(..., pattern="^(Warning|Fine|Hostel_Suspension|Expulsion|Exonerated|Mutual_Resolution|Apology_Recorded)$")
    fine_amount_paise: int = Field(0, ge=0)
    action_summary: str = Field(..., min_length=5, max_length=1000)

class GrievanceATRResponseDTO(BaseModel):
    id: int
    report_code: str
    grievance_id: int
    investigation_findings: str
    disciplinary_verdict: str
    fine_amount_paise: int
    action_summary: str
    approved_by_authority: int
    authority_name: Optional[str] = None
    submitted_at: str

class GrievanceAppealCreateDTO(BaseModel):
    grievance_id: int = Field(..., gt=0)
    appeal_reason: str = Field(..., min_length=10, max_length=1000)
    escalated_to_tier: str = Field("Tier_2_Dean_DSW", pattern="^(Tier_2_Dean_DSW|Tier_3_Disciplinary_Ombudsman)$")

class GrievanceAppealReviewDTO(BaseModel):
    status: str = Field(..., pattern="^(Upheld|Overturned|Modified)$")
    review_verdict: str = Field(..., min_length=5, max_length=1000)

class GrievanceAppealResponseDTO(BaseModel):
    id: int
    grievance_id: int
    appellant_user_id: int
    appellant_name: Optional[str] = None
    appeal_reason: str
    escalated_to_tier: str
    status: str
    review_verdict: Optional[str] = ""
    reviewed_by: Optional[int] = None
    appealed_at: str
    decided_at: Optional[str] = None

# ============================================================================
# 2. MULTI-DEPARTMENT CLEARANCE (NO DUES) DTOs
# ============================================================================

class NoDuesRequestCreateDTO(BaseModel):
    student_id: int = Field(..., gt=0)
    academic_year: str = Field("2026-2027", min_length=4, max_length=20)
    reason: str = Field(..., pattern="^(Graduation|Semester_Break|Hostel_Vacation|Program_Withdrawal|Room_Transfer)$")

class NoDuesClearanceSignOffDTO(BaseModel):
    status: str = Field(..., pattern="^(Cleared|Dues_Pending)$")
    dues_amount_paise: int = Field(0, ge=0)
    clearance_remarks: Optional[str] = ""

class NoDuesClearanceResponseDTO(BaseModel):
    id: int
    request_id: int
    department_name: str
    status: str
    dues_amount_paise: int
    clearance_remarks: Optional[str] = ""
    cleared_by_user_id: Optional[int] = None
    cleared_by_name: Optional[str] = None
    cleared_at: Optional[str] = None

class NoDuesRequestResponseDTO(BaseModel):
    id: int
    request_code: str
    student_id: int
    student_name: Optional[str] = None
    student_roll_no: Optional[str] = None
    academic_year: str
    reason: str
    overall_status: str
    requested_at: str
    completed_at: Optional[str] = None
    clearances: List[NoDuesClearanceResponseDTO] = []

# ============================================================================
# 3. SLA ESCALATIONS DTOs
# ============================================================================

class SLAEscalationTriggerDTO(BaseModel):
    entity_type: str = Field(..., pattern="^(Complaint|Grievance|Maintenance_Task|Anti_Ragging)$")
    entity_id: int = Field(..., gt=0)
    escalated_to_tier: str = Field(..., pattern="^(Tier_2_Dean_DSW|Tier_3_Disciplinary_Ombudsman|Executive_Director)$")
    trigger_reason: str = Field("SLA_Breached_Timer", pattern="^(SLA_Breached_Timer|Manual_Warden_Escalation|Emergency_Trigger|Appellant_Escalation)$")

class SLAEscalationResponseDTO(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    previous_tier: str
    escalated_to_tier: str
    trigger_reason: str
    escalated_at: str
    acknowledged_by_user_id: Optional[int] = None
    acknowledged_at: Optional[str] = None
