"""REST API Router for Department Operations & Administration (SA-04).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms SLA), Poka-Yoke Error Proofing, Zero-Defect Delivery
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Response, status

from backend.app.database.connection import get_db_connection
from backend.app.models.department_operations_dto import (
    DepartmentAnnouncementCreate,
    DepartmentAnnouncementResponse,
    DepartmentApprovalCreate,
    DepartmentApprovalDecision,
    DepartmentApprovalListResponse,
    DepartmentApprovalResponse,
    DepartmentCommandCenterSummary,
    DepartmentDocumentCreate,
    DepartmentDocumentResponse,
    DepartmentMeetingCreate,
    DepartmentMeetingResponse,
    DepartmentMeetingUpdate,
    DepartmentRequestCreate,
    DepartmentRequestListResponse,
    DepartmentRequestResponse,
    DepartmentRequestUpdate,
    DepartmentResourceCreate,
    DepartmentResourceResponse,
    DepartmentResourceUpdate,
    DepartmentSLAPolicyCreate,
    DepartmentSLAPolicyResponse,
    DepartmentTaskCommentCreate,
    DepartmentTaskCommentResponse,
    DepartmentTaskCreate,
    DepartmentTaskListResponse,
    DepartmentTaskResponse,
    DepartmentTaskUpdate,
)
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_permissions,
    require_any_permission,
    verify_department_scope,
)
from backend.app.services.department_operations_service import DepartmentOperationsService

router = APIRouter(prefix="/api/v1/departments", tags=["Department Operations & Administration"])


# =============================================================
# Domain 1: Command Center Summary
# =============================================================

@router.get("/{department_id}/operations/summary", response_model=DepartmentCommandCenterSummary, summary="Department Command Center Summary")
def get_command_center_summary(
    department_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.reports:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.get_command_center_summary(conn, department_id)
    finally:
        conn.close()


# =============================================================
# Domain 2: Tasks & Action Item Engine
# =============================================================

@router.get("/{department_id}/tasks", response_model=DepartmentTaskListResponse, summary="List Department Tasks")
def list_department_tasks(
    department_id: int,
    status: Optional[str] = Query(None, description="Filter by task status"),
    priority: Optional[str] = Query(None, description="Filter by task priority"),
    assigned_user_id: Optional[int] = Query(None, description="Filter by assigned user ID"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.tasks:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_tasks(
            conn,
            department_id,
            status_filter=status,
            priority=priority,
            assigned_user_id=assigned_user_id,
        )
    finally:
        conn.close()


@router.post("/{department_id}/tasks", response_model=DepartmentTaskResponse, status_code=status.HTTP_201_CREATED, summary="Create Task")
def create_department_task(
    department_id: int,
    data: DepartmentTaskCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.tasks:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_task(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.get("/tasks/{task_id}", response_model=DepartmentTaskResponse, summary="Get Task by ID")
def get_department_task(
    task_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.tasks:read")),
):
    try:
        task = DepartmentOperationsService.get_task_by_id(conn, task_id)
        verify_department_scope(current_user, task.department_id, conn)
        return task
    finally:
        conn.close()


@router.put("/tasks/{task_id}", response_model=DepartmentTaskResponse, summary="Update Task")
def update_department_task(
    task_id: int,
    data: DepartmentTaskUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.tasks:update")),
):
    try:
        task = DepartmentOperationsService.get_task_by_id(conn, task_id)
        verify_department_scope(current_user, task.department_id, conn)
        return DepartmentOperationsService.update_task(conn, task_id, data, current_user)
    finally:
        conn.close()


@router.get("/tasks/{task_id}/comments", response_model=List[DepartmentTaskCommentResponse], summary="List Task Comments")
def list_task_comments(
    task_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.tasks:read")),
):
    try:
        task = DepartmentOperationsService.get_task_by_id(conn, task_id)
        verify_department_scope(current_user, task.department_id, conn)
        return DepartmentOperationsService.list_task_comments(conn, task_id)
    finally:
        conn.close()


@router.post("/tasks/{task_id}/comments", response_model=DepartmentTaskCommentResponse, status_code=status.HTTP_201_CREATED, summary="Add Task Comment")
def add_task_comment(
    task_id: int,
    data: DepartmentTaskCommentCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.tasks:update")),
):
    try:
        task = DepartmentOperationsService.get_task_by_id(conn, task_id)
        verify_department_scope(current_user, task.department_id, conn)
        return DepartmentOperationsService.add_task_comment(conn, task_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 3: Workflow & Approval Engine
# =============================================================

@router.get("/{department_id}/approvals", response_model=DepartmentApprovalListResponse, summary="List Department Approvals")
def list_department_approvals(
    department_id: int,
    status: Optional[str] = Query(None, description="Filter by approval status: Pending, Approved, Rejected, Returned"),
    workflow_type: Optional[str] = Query(None, description="Filter by workflow type"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.workflows:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_approvals(conn, department_id, status_filter=status, workflow_type=workflow_type)
    finally:
        conn.close()


@router.post("/{department_id}/approvals", response_model=DepartmentApprovalResponse, status_code=status.HTTP_201_CREATED, summary="Create Approval Request")
def create_approval_request(
    department_id: int,
    data: DepartmentApprovalCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.workflows:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_approval(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.get("/approvals/{approval_id}", response_model=DepartmentApprovalResponse, summary="Get Approval by ID")
def get_approval_by_id(
    approval_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.workflows:manage")),
):
    try:
        appr = DepartmentOperationsService.get_approval_by_id(conn, approval_id)
        verify_department_scope(current_user, appr.department_id, conn)
        return appr
    finally:
        conn.close()


@router.post("/approvals/{approval_id}/action", response_model=DepartmentApprovalResponse, summary="Action Approval Request (Maker-Checker)")
def action_approval_request(
    approval_id: int,
    data: DepartmentApprovalDecision,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.approvals:action")),
):
    try:
        appr = DepartmentOperationsService.get_approval_by_id(conn, approval_id)
        verify_department_scope(current_user, appr.department_id, conn)
        return DepartmentOperationsService.action_approval(conn, approval_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 4: Inter-Department Service Desk
# =============================================================

@router.get("/{department_id}/requests", response_model=DepartmentRequestListResponse, summary="List Service Desk Requests")
def list_service_requests(
    department_id: int,
    as_receiving: bool = Query(True, description="True for requests incoming to this department; False for outgoing"),
    status: Optional[str] = Query(None, description="Filter by request status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.requests:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_service_requests(
            conn,
            department_id,
            as_receiving=as_receiving,
            status_filter=status,
            priority=priority,
        )
    finally:
        conn.close()


@router.post("/{department_id}/requests", response_model=DepartmentRequestResponse, status_code=status.HTTP_201_CREATED, summary="Submit Service Request")
def create_service_request(
    department_id: int,
    data: DepartmentRequestCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.requests:create")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_service_request(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.get("/requests/{request_id}", response_model=DepartmentRequestResponse, summary="Get Service Request by ID")
def get_service_request_by_id(
    request_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.requests:manage")),
):
    try:
        req = DepartmentOperationsService.get_service_request_by_id(conn, request_id)
        # Accessible if user belongs to either requesting or receiving department
        try:
            verify_department_scope(current_user, req.receiving_department_id, conn)
        except Exception:
            verify_department_scope(current_user, req.requesting_department_id, conn)
        return req
    finally:
        conn.close()


@router.put("/requests/{request_id}", response_model=DepartmentRequestResponse, summary="Update / Resolve Service Request")
def update_service_request(
    request_id: int,
    data: DepartmentRequestUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.requests:manage")),
):
    try:
        req = DepartmentOperationsService.get_service_request_by_id(conn, request_id)
        verify_department_scope(current_user, req.receiving_department_id, conn)
        return DepartmentOperationsService.update_service_request(conn, request_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 5: Communications & Announcements
# =============================================================

@router.get("/{department_id}/announcements", response_model=List[DepartmentAnnouncementResponse], summary="List Department Announcements")
def list_department_announcements(
    department_id: int,
    include_inactive: bool = Query(False, description="Whether to include expired/inactive announcements"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.announcements:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_announcements(conn, department_id, include_inactive=include_inactive)
    finally:
        conn.close()


@router.post("/{department_id}/announcements", response_model=DepartmentAnnouncementResponse, status_code=status.HTTP_201_CREATED, summary="Create Announcement")
def create_department_announcement(
    department_id: int,
    data: DepartmentAnnouncementCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.announcements:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_announcement(conn, department_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 6: Physical Resources
# =============================================================

@router.get("/{department_id}/resources", response_model=List[DepartmentResourceResponse], summary="List Department Resources")
def list_department_resources(
    department_id: int,
    condition: Optional[str] = Query(None, description="Filter by condition status"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.resources:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_resources(conn, department_id, condition=condition)
    finally:
        conn.close()


@router.post("/{department_id}/resources", response_model=DepartmentResourceResponse, status_code=status.HTTP_201_CREATED, summary="Register Department Resource")
def create_department_resource(
    department_id: int,
    data: DepartmentResourceCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.resources:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_resource(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.put("/resources/{resource_id}", response_model=DepartmentResourceResponse, summary="Update Resource Status")
def update_department_resource(
    resource_id: int,
    data: DepartmentResourceUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.resources:manage")),
):
    try:
        return DepartmentOperationsService.update_resource(conn, resource_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 7: SLA Policies
# =============================================================

@router.get("/{department_id}/sla", response_model=List[DepartmentSLAPolicyResponse], summary="List SLA Policies")
def list_department_sla_policies(
    department_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("department.sla:manage", "departments.sla.manage", "department.workflows:manage", "institution:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_sla_policies(conn, department_id)
    finally:
        conn.close()


@router.post("/{department_id}/sla", response_model=DepartmentSLAPolicyResponse, summary="Upsert Department SLA Policy")
def upsert_department_sla_policy(
    department_id: int,
    data: DepartmentSLAPolicyCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("department.sla:manage", "departments.sla.manage", "department.workflows:manage", "institution:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.upsert_sla_policy(conn, department_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 8: Meetings & Scheduling
# =============================================================

@router.get("/{department_id}/meetings", response_model=List[DepartmentMeetingResponse], summary="List Department Meetings")
def list_department_meetings(
    department_id: int,
    status: Optional[str] = Query(None, description="Filter by meeting status"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.meetings:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_meetings(conn, department_id, status_filter=status)
    finally:
        conn.close()


@router.post("/{department_id}/meetings", response_model=DepartmentMeetingResponse, status_code=status.HTTP_201_CREATED, summary="Schedule Department Meeting")
def create_department_meeting(
    department_id: int,
    data: DepartmentMeetingCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.meetings:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_meeting(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.put("/meetings/{meeting_id}", response_model=DepartmentMeetingResponse, summary="Update Meeting or Record Minutes")
def update_department_meeting(
    meeting_id: int,
    data: DepartmentMeetingUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.meetings:manage")),
):
    try:
        return DepartmentOperationsService.update_meeting(conn, meeting_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Domain 9: Documents & SOP Records
# =============================================================

@router.get("/{department_id}/documents", response_model=List[DepartmentDocumentResponse], summary="List Department Documents")
def list_department_documents(
    department_id: int,
    document_type: Optional[str] = Query(None, description="Filter by document type: Policy, SOP, Minutes, Report, Notice, Manual"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.documents:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.list_documents(conn, department_id, document_type=document_type)
    finally:
        conn.close()


@router.post("/{department_id}/documents", response_model=DepartmentDocumentResponse, status_code=status.HTTP_201_CREATED, summary="Upload / Record Document")
def create_department_document(
    department_id: int,
    data: DepartmentDocumentCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("department.documents:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentOperationsService.create_document(conn, department_id, data, current_user)
    finally:
        conn.close()
