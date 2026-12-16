"""Pydantic DTOs for Centralized Task, SLA, Escalation & Work Assignment Engine (Module 4.23 - Phase 38)
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# 1. Task Category DTOs
# ---------------------------------------------------------------------------
class TaskCategoryCreateDTO(BaseModel):
    category_code: str = Field(..., description="Unique category code, e.g. Maintenance, Housekeeping")
    category_name: str = Field(..., description="Display name of the category")
    description: Optional[str] = None
    default_priority: str = Field("Medium", description="Critical, High, Medium, Low")
    requires_evidence: bool = False
    requires_verification: bool = True
    is_active: bool = True


# ---------------------------------------------------------------------------
# 2. SLA & Escalation Policy DTOs
# ---------------------------------------------------------------------------
class SLAPolicyCreateDTO(BaseModel):
    policy_code: str = Field(..., description="Unique SLA policy code, e.g. SLA-MAINT-CRIT")
    policy_name: str = Field(..., description="Human-readable policy name")
    category_code: str = Field(..., description="Matching task category code")
    priority: str = Field("Medium", description="Critical, High, Medium, Low")
    response_target_minutes: int = Field(60, ge=1, description="Minutes to acknowledge/accept")
    start_target_minutes: int = Field(120, ge=1, description="Minutes to start work")
    resolution_target_minutes: int = Field(1440, ge=1, description="Minutes to complete work")
    verification_target_minutes: int = Field(240, ge=1, description="Minutes to verify")
    calendar_mode: str = Field("Calendar_Hours", description="Calendar_Hours, Business_Hours, Working_Days")
    business_start_time: str = "09:00"
    business_end_time: str = "18:00"
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    pause_on_hold: bool = True
    pause_on_awaiting_info: bool = True
    warning_threshold_percent: int = Field(75, ge=1, le=99)
    is_active: bool = True


class EscalationPolicyCreateDTO(BaseModel):
    policy_code: str
    policy_name: str
    sla_policy_code: str
    trigger_event: str = Field(..., description="Not_Acknowledged, Not_Accepted, Not_Started, Approaching_Deadline, Deadline_Breached, Repeated_Breach")
    escalation_level: int = Field(..., ge=1, le=6)
    target_role: Optional[str] = None
    target_user_id: Optional[int] = None
    notification_channel: str = "in_app,email"
    repeat_interval_minutes: int = 0
    max_repeat_count: int = 2
    is_active: bool = True


# ---------------------------------------------------------------------------
# 3. Task Creation & Manipulation DTOs
# ---------------------------------------------------------------------------
class TaskTeamMemberInputDTO(BaseModel):
    user_id: int
    team_role: str = Field("Supporting", description="Leader, Primary, Supporting, Reviewer")
    responsibilities: Optional[str] = None


class TaskCreateDTO(BaseModel):
    title: str = Field(..., min_length=3, max_length=250)
    description: Optional[str] = None
    category_code: str
    source_module: str = "AdHoc"
    source_record_type: Optional[str] = None
    source_record_id: Optional[int] = None
    source_reference: Optional[str] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    building_or_location: Optional[str] = None
    assignment_mode: str = Field("Individual", description="Individual, Team, Role_Group, Unassigned")
    assigned_user_id: Optional[int] = None
    assigned_role: Optional[str] = None
    assigned_department_id: Optional[int] = None
    team_members: Optional[List[TaskTeamMemberInputDTO]] = None
    priority: str = Field("Medium", description="Critical, High, Medium, Low")
    sla_policy_code: Optional[str] = None
    scheduled_start_date: Optional[str] = None
    due_date: Optional[str] = None
    requires_evidence: Optional[bool] = None
    requires_verification: Optional[bool] = None
    initial_checklists: Optional[List[str]] = None
    workflow_instance_id: Optional[int] = None


class TaskUpdateDTO(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[str] = None
    building_or_location: Optional[str] = None


class TaskStatusTransitionDTO(BaseModel):
    new_status: str = Field(..., description="Valid lifecycle status transition")
    reason: Optional[str] = None
    supporting_evidence_ref: Optional[str] = None


class TaskAssignmentDTO(BaseModel):
    assignee_type: str = Field("User", description="User, Team, Role_Group, External_Vendor")
    user_id: Optional[int] = None
    role_name: Optional[str] = None
    team_name: Optional[str] = None
    team_members: Optional[List[TaskTeamMemberInputDTO]] = None
    assignment_reason: Optional[str] = None


class TaskDeclineDTO(BaseModel):
    reason: str = Field(..., min_length=5)


class TaskProgressDTO(BaseModel):
    progress_percentage: int = Field(..., ge=0, le=100)
    remarks: Optional[str] = None


class TaskCommentDTO(BaseModel):
    comment_text: str = Field(..., min_length=1)
    is_internal: bool = False
    is_blocker_report: bool = False


class TaskChecklistCreateDTO(BaseModel):
    checklist_title: str
    items: List[str]


class TaskChecklistItemUpdateDTO(BaseModel):
    is_completed: bool
    remarks: Optional[str] = None
    evidence_reference: Optional[str] = None


class TaskEvidenceUploadDTO(BaseModel):
    evidence_type: str = Field(..., description="Photo, Document, Inspection_Report, Work_Sheet, Signoff_Slip, System_Log")
    file_name: str
    file_url: str
    file_size_bytes: Optional[int] = None
    mime_type: Optional[str] = None
    document_management_id: Optional[int] = None
    description: Optional[str] = None


class TaskDependencyCreateDTO(BaseModel):
    prerequisite_task_id: int
    dependency_type: str = Field("Finish_To_Start", description="Finish_To_Start, Start_To_Start, Parent_Child, Related")
    is_blocking: bool = True


class TaskDependencyOverrideDTO(BaseModel):
    override_reason: str = Field(..., min_length=5)


class TaskReassignmentDTO(BaseModel):
    new_assigned_user_id: Optional[int] = None
    new_assigned_role: Optional[str] = None
    reason: str = Field(..., min_length=5)


class TaskVerificationDTO(BaseModel):
    decision: str = Field(..., description="Verified_Approved, Verified_Rejected, Requires_Rework, Request_Additional_Evidence")
    quality_rating: Optional[int] = Field(None, ge=1, le=5)
    notes: Optional[str] = None


class RecurringTaskCreateDTO(BaseModel):
    recurrence_code: str
    title: str
    description: Optional[str] = None
    category_code: str
    source_module: str = "Routine"
    frequency: str = Field("Daily", description="Daily, Weekly, Monthly, Custom")
    interval_value: int = 1
    days_of_week: Optional[str] = None
    day_of_month: Optional[int] = None
    start_date: str
    end_date: Optional[str] = None
    scheduled_time: str = "09:00"
    assignment_mode: str = "Role_Group"
    assigned_role: Optional[str] = None
    assigned_user_id: Optional[int] = None
    assigned_department_id: Optional[int] = None
    hostel_id: Optional[int] = None
    sla_policy_code: Optional[str] = None


class WorkloadCapacityUpdateDTO(BaseModel):
    user_id: int
    max_active_tasks: int = 10
    daily_capacity_hours: float = 8.0
    is_available_for_assignment: bool = True
    unavailable_reason: Optional[str] = None
    unavailable_until: Optional[str] = None
