"""Pydantic Data Transfer Objects for SA-04: Department Operations & Administration.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time, Poka-Yoke Error Proofing, Zero-Defect Delivery
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ==========================================
# Domain 1: Tasks & Action Item Engine
# ==========================================

class DepartmentTaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = Field("", max_length=2000)
    category: Optional[str] = Field("General", max_length=100)
    priority: str = Field("Medium", pattern="^(Low|Medium|High|Urgent)$")
    assigned_user_id: Optional[int] = None
    assigned_team: Optional[str] = Field(None, max_length=100)
    reviewer_user_id: Optional[int] = None
    start_date: Optional[str] = None
    due_date: Optional[str] = None
    estimated_hours: Optional[float] = Field(0.0, ge=0.0)


class DepartmentTaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = Field(None, pattern="^(Low|Medium|High|Urgent)$")
    status: Optional[str] = Field(
        None,
        pattern="^(Draft|Pending_Assignment|Assigned|Accepted|In_Progress|On_Hold|Under_Review|Completed|Rejected|Cancelled|Overdue)$"
    )
    assigned_user_id: Optional[int] = None
    assigned_team: Optional[str] = None
    reviewer_user_id: Optional[int] = None
    start_date: Optional[str] = None
    due_date: Optional[str] = None
    actual_hours: Optional[float] = Field(None, ge=0.0)
    estimated_hours: Optional[float] = Field(None, ge=0.0)


class DepartmentTaskCommentCreate(BaseModel):
    comment_text: str = Field(..., min_length=1, max_length=2000)
    is_internal: Optional[int] = Field(0, ge=0, le=1)


class DepartmentTaskCommentResponse(BaseModel):
    id: int
    task_id: int
    user_id: int
    user_name: Optional[str] = None
    comment_text: str
    is_internal: int = 0
    created_at: Optional[str] = None


class DepartmentTaskResponse(BaseModel):
    id: int
    task_number: str
    department_id: int
    department_name: Optional[str] = None
    title: str
    description: Optional[str] = None
    category: Optional[str] = "General"
    priority: str = "Medium"
    status: str = "Pending_Assignment"
    assigned_user_id: Optional[int] = None
    assigned_user_name: Optional[str] = None
    assigned_team: Optional[str] = None
    created_by_user_id: int
    created_by_user_name: Optional[str] = None
    reviewer_user_id: Optional[int] = None
    reviewer_user_name: Optional[str] = None
    start_date: Optional[str] = None
    due_date: Optional[str] = None
    completed_at: Optional[str] = None
    estimated_hours: float = 0.0
    actual_hours: float = 0.0
    is_overdue: bool = False
    comments_count: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class DepartmentTaskListResponse(BaseModel):
    items: List[DepartmentTaskResponse]
    total: int
    in_progress_count: int
    completed_count: int
    urgent_count: int
    overdue_count: int


# ==========================================
# Domain 2: Workflow & Approval Engine
# ==========================================

class DepartmentApprovalCreate(BaseModel):
    workflow_type: str = Field(..., min_length=2, max_length=100)
    entity_type: str = Field(..., min_length=2, max_length=100)
    entity_id: str = Field(..., min_length=1, max_length=100)
    step_number: Optional[int] = Field(1, ge=1)
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = Field("", max_length=2000)
    approver_user_id: Optional[int] = None
    deadline: Optional[str] = None


class DepartmentApprovalDecision(BaseModel):
    status: str = Field(..., pattern="^(Approved|Rejected|Returned)$")
    comments: Optional[str] = Field("", max_length=1000)


class DepartmentApprovalResponse(BaseModel):
    id: int
    approval_number: str
    workflow_type: str
    entity_type: str
    entity_id: str
    department_id: int
    department_name: Optional[str] = None
    step_number: int = 1
    title: str
    description: Optional[str] = None
    status: str = "Pending"
    requested_by_user_id: int
    requested_by_name: Optional[str] = None
    approver_user_id: Optional[int] = None
    approver_name: Optional[str] = None
    comments: Optional[str] = None
    decision_at: Optional[str] = None
    deadline: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class DepartmentApprovalListResponse(BaseModel):
    items: List[DepartmentApprovalResponse]
    total: int
    pending_count: int
    approved_count: int
    rejected_count: int


# ==========================================
# Domain 3: Inter-Department Service Desk
# ==========================================

class DepartmentRequestCreate(BaseModel):
    receiving_department_id: int
    category: Optional[str] = Field("General", max_length=100)
    priority: str = Field("Medium", pattern="^(Low|Medium|High|Urgent)$")
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    due_date: Optional[str] = None
    sla_hours: Optional[int] = Field(48, ge=1)


class DepartmentRequestUpdate(BaseModel):
    priority: Optional[str] = Field(None, pattern="^(Low|Medium|High|Urgent)$")
    status: Optional[str] = Field(
        None,
        pattern="^(Submitted|Acknowledged|Assigned|In_Progress|Waiting_For_Info|Escalated|Resolved|Verified|Closed|Rejected)$"
    )
    assigned_user_id: Optional[int] = None
    resolution_notes: Optional[str] = Field(None, max_length=2000)


class DepartmentRequestResponse(BaseModel):
    id: int
    request_number: str
    requesting_department_id: int
    requesting_department_name: Optional[str] = None
    receiving_department_id: int
    receiving_department_name: Optional[str] = None
    category: str = "General"
    priority: str = "Medium"
    title: str
    description: str
    status: str = "Submitted"
    requested_by_user_id: int
    requested_by_name: Optional[str] = None
    assigned_user_id: Optional[int] = None
    assigned_user_name: Optional[str] = None
    due_date: Optional[str] = None
    resolved_at: Optional[str] = None
    resolution_notes: Optional[str] = None
    sla_hours: int = 48
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class DepartmentRequestListResponse(BaseModel):
    items: List[DepartmentRequestResponse]
    total: int
    submitted_count: int
    in_progress_count: int
    resolved_count: int
    escalated_count: int


# ==========================================
# Domain 4: Communications & Announcements
# ==========================================

class DepartmentAnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=5, max_length=4000)
    priority: str = Field("Normal", pattern="^(Normal|Important|Urgent)$")
    target_scope: str = Field("Department", pattern="^(Department|Cross_Department|Institution)$")
    expires_at: Optional[str] = None


class DepartmentAnnouncementResponse(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str] = None
    title: str
    content: str
    priority: str = "Normal"
    target_scope: str = "Department"
    expires_at: Optional[str] = None
    created_by_user_id: int
    created_by_name: Optional[str] = None
    is_active: int = 1
    created_at: Optional[str] = None


# ==========================================
# Domain 5: Physical Resources & Equipment
# ==========================================

class DepartmentResourceCreate(BaseModel):
    resource_name: str = Field(..., min_length=2, max_length=150)
    resource_type: str = Field(..., min_length=2, max_length=100)
    asset_tag: Optional[str] = Field(None, max_length=50)
    serial_number: Optional[str] = Field(None, max_length=100)
    assigned_user_id: Optional[int] = None
    condition_status: str = Field("Good", pattern="^(New|Good|Fair|Needs_Repair|Damaged|Disposed)$")
    notes: Optional[str] = Field("", max_length=500)


class DepartmentResourceUpdate(BaseModel):
    resource_name: Optional[str] = None
    resource_type: Optional[str] = None
    assigned_user_id: Optional[int] = None
    condition_status: Optional[str] = Field(None, pattern="^(New|Good|Fair|Needs_Repair|Damaged|Disposed)$")
    is_active: Optional[int] = Field(None, ge=0, le=1)
    notes: Optional[str] = None


class DepartmentResourceResponse(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str] = None
    resource_name: str
    resource_type: str
    asset_tag: Optional[str] = None
    serial_number: Optional[str] = None
    assigned_user_id: Optional[int] = None
    assigned_user_name: Optional[str] = None
    condition_status: str = "Good"
    is_active: int = 1
    allocated_at: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ==========================================
# Domain 6: SLA Policies & Escalations
# ==========================================

class DepartmentSLAPolicyCreate(BaseModel):
    priority: str = Field(..., pattern="^(Low|Medium|High|Urgent)$")
    response_time_hours: int = Field(4, ge=1)
    resolution_time_hours: int = Field(48, ge=1)
    escalation_contact_user_id: Optional[int] = None
    is_active: Optional[int] = Field(1, ge=0, le=1)


class DepartmentSLAPolicyResponse(BaseModel):
    id: int
    department_id: int
    priority: str
    response_time_hours: int
    resolution_time_hours: int
    escalation_contact_user_id: Optional[int] = None
    escalation_contact_name: Optional[str] = None
    is_active: int = 1
    created_at: Optional[str] = None


# ==========================================
# Domain 7: Meetings & Records
# ==========================================

class DepartmentMeetingCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    agenda: Optional[str] = Field("", max_length=2000)
    scheduled_at: str
    duration_minutes: Optional[int] = Field(60, ge=10, le=480)
    location: Optional[str] = Field("Conference Room", max_length=150)
    meeting_link: Optional[str] = Field(None, max_length=255)


class DepartmentMeetingUpdate(BaseModel):
    title: Optional[str] = None
    agenda: Optional[str] = None
    scheduled_at: Optional[str] = None
    duration_minutes: Optional[int] = None
    location: Optional[str] = None
    meeting_link: Optional[str] = None
    minutes_of_meeting: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(Scheduled|In_Progress|Completed|Cancelled|Postponed)$")


class DepartmentMeetingResponse(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str] = None
    title: str
    agenda: Optional[str] = None
    scheduled_at: str
    duration_minutes: int = 60
    location: Optional[str] = "Conference Room"
    meeting_link: Optional[str] = None
    organizer_user_id: int
    organizer_name: Optional[str] = None
    minutes_of_meeting: Optional[str] = None
    status: str = "Scheduled"
    created_at: Optional[str] = None


# ==========================================
# Domain 8: Documents & SOP Records
# ==========================================

class DepartmentDocumentCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    document_type: str = Field("SOP", pattern="^(Policy|SOP|Minutes|Report|Notice|Manual)$")
    file_path: str = Field(..., min_length=1, max_length=300)
    version: Optional[str] = Field("1.0", max_length=20)
    is_public_to_department: Optional[int] = Field(1, ge=0, le=1)


class DepartmentDocumentResponse(BaseModel):
    id: int
    department_id: int
    department_name: Optional[str] = None
    title: str
    document_type: str
    file_path: str
    version: str = "1.0"
    uploaded_by_user_id: int
    uploaded_by_name: Optional[str] = None
    is_public_to_department: int = 1
    created_at: Optional[str] = None


# ==========================================
# Domain 9: Command Center Aggregation
# ==========================================

class DepartmentCommandCenterSummary(BaseModel):
    department_id: int
    department_code: str
    department_name: str
    category: str
    status: str
    head_user_name: Optional[str] = None
    active_staff_count: int = 0
    open_tasks_count: int = 0
    urgent_tasks_count: int = 0
    pending_approvals_count: int = 0
    open_service_requests_count: int = 0
    active_announcements_count: int = 0
    total_resources_count: int = 0
    upcoming_meetings_count: int = 0
    sla_compliance_rate: float = 100.0
    budget_allocated_paise: int = 0
    budget_expended_paise: int = 0
    budget_utilization_pct: float = 0.0
