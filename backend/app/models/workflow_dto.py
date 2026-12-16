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
    witness_name: str = Field(..., min_length=2, max_length=120)
    witness_role: str = Field(..., min_length=2, max_length=80)
    statement_text: str = Field(..., min_length=10, max_length=5000)

class GrievanceWitnessResponseDTO(BaseModel):
    id: int
    grievance_id: int
    witness_name: str
    witness_role: str
    statement_text: str
    recorded_by: int
    recorded_by_name: Optional[str] = None
    recorded_at: str

class GrievanceATRCreateDTO(BaseModel):
    grievance_id: int = Field(..., gt=0)
    investigation_findings: str = Field(..., min_length=10, max_length=4000)
    disciplinary_verdict: str = Field(..., pattern="^(Warning|Fine|Hostel_Suspension|Expulsion|Exonerated|Mutual_Resolution|Apology_Recorded)$")
    fine_amount_paise: int = Field(0, ge=0)
    action_summary: str = Field(..., min_length=5, max_length=2000)
    evidence_summary: Optional[str] = Field("", max_length=2000)
    investigation_completed: bool = False
    conclude_immediately: bool = False

class GrievanceATRUpdateDTO(BaseModel):
    investigation_findings: Optional[str] = Field(None, min_length=10, max_length=4000)
    disciplinary_verdict: Optional[str] = Field(None, pattern="^(Warning|Fine|Hostel_Suspension|Expulsion|Exonerated|Mutual_Resolution|Apology_Recorded)$")
    fine_amount_paise: Optional[int] = Field(None, ge=0)
    action_summary: Optional[str] = Field(None, min_length=5, max_length=2000)
    evidence_summary: Optional[str] = Field(None, max_length=2000)
    investigation_completed: Optional[bool] = None

class GrievanceATRConcludeDTO(BaseModel):
    atr_id: Optional[int] = Field(None, gt=0)
    evidence_verified: bool = True
    investigation_completed: bool = True
    closure_remarks: Optional[str] = Field("", max_length=1000)

class GrievanceATRResponseDTO(BaseModel):
    id: int
    report_code: str
    grievance_id: int
    investigation_findings: str
    disciplinary_verdict: str
    fine_amount_paise: int
    action_summary: str
    evidence_summary: Optional[str] = ""
    investigation_completed: int = 0
    status: str = "Pending_Review"
    approved_by_authority: int
    authority_name: Optional[str] = None
    concluded_by: Optional[int] = None
    concluded_by_name: Optional[str] = None
    concluded_at: Optional[str] = None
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


# ============================================================================
# 4. PHASE 37: UNIVERSAL WORKFLOW, APPROVAL & DELEGATION ENGINE DTOs
# ============================================================================

class WorkflowStepConditionDTO(BaseModel):
    field_name: str = Field(..., min_length=1, max_length=50)
    operator: str = Field(..., pattern="^(>|>=|<|<=|==|!=|IN|CONTAINS)$")
    field_value: str = Field(..., min_length=1)
    logical_connector: str = Field("AND", pattern="^(AND|OR)$")
    action_on_match: str = Field("Require_Step", pattern="^(Require_Step|Skip_Step|Escalate_Step)$")


class WorkflowStepCreateDTO(BaseModel):
    step_number: int = Field(..., ge=1)
    step_name: str = Field(..., min_length=2, max_length=100)
    step_type: str = Field("Sequential", pattern="^(Sequential|Parallel)$")
    approver_type: str = Field("Role_Group", pattern="^(Specific_User|Role_Group|Department_Head|Reporting_Manager|Authority_Matrix)$")
    approver_role: Optional[str] = None
    approver_user_id: Optional[int] = None
    approver_department_id: Optional[int] = None
    parallel_quorum_policy: str = Field("All", pattern="^(All|Any|Quorum_Count)$")
    required_approvals_count: int = Field(1, ge=1)
    sla_hours: int = Field(48, ge=1)
    timeout_action: str = Field("Escalate", pattern="^(Remind|Escalate|Reassign|None)$")
    escalate_to_role: Optional[str] = None
    rejection_behavior: str = Field("Reject_Workflow", pattern="^(Reject_Workflow|Return_To_Requester|Return_To_Previous_Step)$")
    conditions: List[WorkflowStepConditionDTO] = []


class WorkflowDefinitionCreateDTO(BaseModel):
    workflow_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=120)
    description: Optional[str] = None
    source_module: str = Field(..., min_length=2, max_length=50)
    category: str = Field(..., min_length=2, max_length=50)
    trigger_event: str = Field(..., min_length=3, max_length=60)
    applicable_institution_id: Optional[int] = None
    applicable_hostel_id: Optional[int] = None
    steps: List[WorkflowStepCreateDTO] = Field(..., min_length=1)


class WorkflowDefinitionUpdateDTO(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    steps: Optional[List[WorkflowStepCreateDTO]] = None
    change_summary: Optional[str] = "Updated workflow configuration"


class WorkflowDefinitionResponseDTO(BaseModel):
    id: int
    workflow_code: str
    name: str
    description: Optional[str] = None
    source_module: str
    category: str
    trigger_event: str
    current_version: int
    is_active: int
    steps_count: int = 0
    created_at: str


class WorkflowTemplateCreateDTO(BaseModel):
    template_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=120)
    source_module: str = Field(..., min_length=2, max_length=50)
    category: str = Field(..., min_length=2, max_length=50)
    steps_config: dict = Field(...)
    is_system_template: bool = False


class WorkflowTemplateResponseDTO(BaseModel):
    id: int
    template_code: str
    name: str
    source_module: str
    category: str
    steps_config_json: str
    is_system_template: int
    created_at: str


class WorkflowInitiateDTO(BaseModel):
    workflow_code: str = Field(..., min_length=3, max_length=50)
    entity_type: str = Field(..., min_length=2, max_length=50)
    entity_id: int = Field(..., gt=0)
    priority: str = Field("Normal", pattern="^(Low|Normal|High|Critical)$")
    context_data: dict = Field(default_factory=dict)


class WorkflowApprovalDecisionDTO(BaseModel):
    decision: str = Field(..., pattern="^(Approve|Reject|Return_For_Correction|Request_Information|Forward|Reassign|Cancel)$")
    comments: str = Field(..., min_length=3, max_length=1000)
    supporting_document_ref: Optional[str] = None


class WorkflowCorrectionRequestDTO(BaseModel):
    correction_notes: str = Field(..., min_length=5, max_length=1000)
    missing_fields: Optional[List[str]] = []


class WorkflowResubmitDTO(BaseModel):
    resubmitted_data: dict = Field(...)
    comments: str = Field("Addressing correction requirements", min_length=2, max_length=500)


class WorkflowDelegationCreateDTO(BaseModel):
    delegatee_user_id: int = Field(..., gt=0)
    category_scope: str = Field("All", min_length=1, max_length=50)
    max_amount_limit_paise: Optional[int] = Field(None, ge=0)
    start_date: str = Field(..., min_length=10, max_length=10)
    end_date: str = Field(..., min_length=10, max_length=10)
    reason: str = Field(..., min_length=5, max_length=255)


class WorkflowDelegationResponseDTO(BaseModel):
    id: int
    delegator_user_id: int
    delegator_name: Optional[str] = None
    delegatee_user_id: int
    delegatee_name: Optional[str] = None
    category_scope: str
    max_amount_limit_paise: Optional[int] = None
    start_date: str
    end_date: str
    reason: str
    status: str
    created_at: str


class WorkflowReassignmentDTO(BaseModel):
    new_approver_user_id: int = Field(..., gt=0)
    reason: str = Field(..., min_length=5, max_length=255)


class MakerCheckerPolicyDTO(BaseModel):
    policy_code: str = Field(..., min_length=3, max_length=50)
    source_module: str = Field(..., min_length=2, max_length=50)
    rule_type: str = Field(..., pattern="^(No_Self_Approval|Creator_Cannot_Authorize|Dual_Authorization|Segregation_Of_Duties)$")
    description: str = Field(..., min_length=5, max_length=255)
    is_active: bool = True
    exception_allowed: bool = False


class ApprovalAuthorityRuleDTO(BaseModel):
    role_name: str = Field(..., min_length=2, max_length=50)
    transaction_category: str = Field(..., min_length=2, max_length=50)
    max_amount_paise: int = Field(..., ge=0)
    currency: str = Field("INR", max_length=5)
    institutional_scope_id: Optional[int] = None
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    is_active: bool = True

