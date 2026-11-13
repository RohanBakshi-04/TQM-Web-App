"""Pydantic Data Transfer Objects for M1.2 Institutional Governance & Administrative Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Objective: Q05 - Zero-Defect Data Transfer & Schema Validation
Milestone: M1.2 - Institutional Governance & Administrative Management
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# =============================================================================
# 1. SUMMARY & HIERARCHY DTOs
# =============================================================================

class GovernanceSummaryResponse(BaseModel):
    institutions_count: int
    campuses_count: int
    hostels_count: int
    departments_count: int
    active_policies: int
    pending_policy_approvals: int
    active_leadership_assignments: int
    active_staff_assignments: int
    upcoming_calendar_events: int
    active_inspections: int
    pending_corrective_actions: int


class InstitutionStatusUpdate(BaseModel):
    is_active: int = Field(..., ge=0, le=1, description="1 for Active, 0 for Inactive")
    reason: Optional[str] = Field(None, description="Administrative justification for status transition")


# =============================================================================
# 2. LEADERSHIP MANAGEMENT DTOs
# =============================================================================

class LeadershipAppointRequest(BaseModel):
    entity_type: str = Field(..., description="institution, campus, hostel, department, unit")
    entity_id: int = Field(..., description="ID of the entity")
    user_id: int = Field(..., description="User ID of appointee")
    position_title: str = Field(..., description="Display title (e.g. Chief Warden, Campus Director)")
    role_code: str = Field(..., description="Canonical role code")
    start_date: str = Field(..., description="YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="YYYY-MM-DD")
    is_exclusive: int = Field(1, description="1 if only one leader can hold this title on entity")
    notes: Optional[str] = None


class LeadershipReplaceRequest(BaseModel):
    new_user_id: int = Field(..., description="User ID of successor appointee")
    start_date: str = Field(..., description="YYYY-MM-DD")
    replacement_reason: str = Field(..., description="Succession or replacement rationale")


class LeadershipTerminateRequest(BaseModel):
    reason: str = Field(..., description="Termination or suspension rationale")


class LeadershipResponse(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    user_id: int
    position_title: str
    role_code: str
    appointment_status: str
    is_exclusive: int
    start_date: str
    end_date: Optional[str] = None
    appointed_by_user_id: Optional[int] = None
    termination_reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    leader_name: Optional[str] = None
    leader_email: Optional[str] = None
    leader_username: Optional[str] = None
    appointed_by_username: Optional[str] = None


# =============================================================================
# 3. STAFF ASSIGNMENT DTOs
# =============================================================================

class StaffAssignRequest(BaseModel):
    user_id: int
    entity_type: str
    entity_id: int
    designation: str = "Administrative Staff"
    assignment_type: str = "Primary"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    notes: Optional[str] = None


class StaffTransferRequest(BaseModel):
    target_entity_type: str
    target_entity_id: int
    new_designation: Optional[str] = None
    transfer_reason: Optional[str] = None


class StaffTerminateRequest(BaseModel):
    reason: str


class StaffResponse(BaseModel):
    id: int
    user_id: int
    entity_type: str
    entity_id: int
    designation: str
    assignment_type: str
    status: str
    start_date: str
    end_date: Optional[str] = None
    assigned_by_user_id: Optional[int] = None
    transfer_reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None
    username: Optional[str] = None
    active_role: Optional[str] = None
    assigned_by_username: Optional[str] = None


# =============================================================================
# 4. GOVERNANCE POLICY DTOs
# =============================================================================

class PolicyCreateRequest(BaseModel):
    title: str
    category: str
    content: str
    description: Optional[str] = None
    scope_type: str = "institution"
    scope_id: str = "1"
    effective_date: Optional[str] = None
    review_date: Optional[str] = None
    policy_code: Optional[str] = None
    attachment_url: Optional[str] = None


class PolicyUpdateRequest(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    content: Optional[str] = None
    description: Optional[str] = None
    effective_date: Optional[str] = None
    review_date: Optional[str] = None
    change_summary: Optional[str] = None


class PolicyActionRequest(BaseModel):
    notes: Optional[str] = None


class PolicyReviseRequest(BaseModel):
    new_content: str
    change_summary: str


class PolicyVersionRecord(BaseModel):
    id: int
    policy_id: int
    version_number: int
    title: str
    content: str
    change_summary: Optional[str] = None
    effective_date: Optional[str] = None
    approved_by_user_id: Optional[int] = None
    approved_at: Optional[str] = None
    created_at: Optional[str] = None
    approved_by_username: Optional[str] = None


class PolicyResponse(BaseModel):
    id: int
    policy_code: str
    title: str
    category: str
    description: Optional[str] = None
    content: str
    scope_type: str
    scope_id: str
    version_number: int
    status: str
    effective_date: Optional[str] = None
    review_date: Optional[str] = None
    author_user_id: int
    reviewer_user_id: Optional[int] = None
    approver_user_id: Optional[int] = None
    approved_at: Optional[str] = None
    published_at: Optional[str] = None
    change_summary: Optional[str] = None
    attachment_url: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    author_name: Optional[str] = None
    author_username: Optional[str] = None
    approver_name: Optional[str] = None
    approver_username: Optional[str] = None
    superseded_by_policy_id: Optional[int] = None


class PolicyDetailResponse(PolicyResponse):
    versions: List[PolicyVersionRecord] = []


# =============================================================================
# 5. CONFIGURATION DTOs
# =============================================================================

class ConfigSetRequest(BaseModel):
    scope_type: str = Field(..., description="institution, campus, hostel, department")
    scope_id: str
    config_key: str
    config_value: str
    is_secret: int = 0
    description: Optional[str] = None


class ConfigResponse(BaseModel):
    id: int
    scope_type: str
    scope_id: str
    config_key: str
    config_value: str
    is_secret: int
    description: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    updated_by_username: Optional[str] = None


class EffectiveConfigResponse(BaseModel):
    config_key: str
    effective_value: str
    resolved_scope: str
    resolved_scope_id: str
    is_override: bool
    is_secret: bool


# =============================================================================
# 6. ADMINISTRATIVE CALENDAR DTOs
# =============================================================================

class CalendarEventCreateRequest(BaseModel):
    title: str
    category: str
    start_time: str
    end_time: str
    description: Optional[str] = None
    scope_type: str = "institution"
    scope_id: str = "1"
    responsible_department_id: Optional[int] = None
    responsible_user_id: Optional[int] = None
    reminder_lead_hours: int = 24
    is_recurring: int = 0


class CalendarEventUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = None


class CalendarEventResponse(BaseModel):
    id: int
    title: str
    category: str
    description: Optional[str] = None
    start_time: str
    end_time: str
    scope_type: str
    scope_id: str
    responsible_department_id: Optional[int] = None
    responsible_user_id: Optional[int] = None
    status: str
    reminder_lead_hours: int
    is_recurring: int
    created_at: Optional[str] = None
    department_name: Optional[str] = None
    responsible_user_name: Optional[str] = None
    created_by_username: Optional[str] = None


# =============================================================================
# 7. INSPECTIONS & COMPLIANCE DTOs
# =============================================================================

class InspectionScheduleRequest(BaseModel):
    title: str
    category: str
    scope_type: str
    scope_id: str
    scheduled_date: str
    lead_inspector_user_id: int
    secondary_inspector_user_id: Optional[int] = None
    checklist: Optional[List[Dict[str, Any]]] = None
    inspection_code: Optional[str] = None


class InspectionFindingsRequest(BaseModel):
    checklist_results: List[Dict[str, Any]]
    overall_remarks: Optional[str] = None


class CorrectiveActionUpdateRequest(BaseModel):
    status: str
    remediation_notes: Optional[str] = None
    evidence_attachment_url: Optional[str] = None


class CorrectiveActionResponse(BaseModel):
    id: int
    inspection_id: int
    item_description: str
    severity: str
    corrective_action_required: str
    assigned_owner_user_id: Optional[int] = None
    due_date: str
    status: str
    remediation_notes: Optional[str] = None
    remediated_at: Optional[str] = None
    verified_by_user_id: Optional[int] = None
    verified_at: Optional[str] = None
    evidence_attachment_url: Optional[str] = None
    created_at: Optional[str] = None
    owner_name: Optional[str] = None
    verified_by_username: Optional[str] = None


class InspectionDetailResponse(BaseModel):
    id: int
    inspection_code: str
    title: str
    category: str
    scope_type: str
    scope_id: str
    scheduled_date: str
    status: str
    lead_inspector_user_id: int
    secondary_inspector_user_id: Optional[int] = None
    checklist: List[Dict[str, Any]] = []
    score_percent: Optional[float] = None
    overall_remarks: Optional[str] = None
    completed_at: Optional[str] = None
    closed_at: Optional[str] = None
    closed_by_user_id: Optional[int] = None
    created_at: Optional[str] = None
    lead_inspector_name: Optional[str] = None
    secondary_inspector_name: Optional[str] = None
    closed_by_username: Optional[str] = None
    corrective_actions: List[CorrectiveActionResponse] = []
