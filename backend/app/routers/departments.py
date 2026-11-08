"""REST API Router for Department Management (SA-03).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms SLA), Poka-Yoke Error Proofing, Zero-Defect Delivery
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Response, status

from backend.app.database.connection import get_db_connection
from backend.app.models.department_dto import (
    DepartmentAnalyticsResponse,
    DepartmentCreate,
    DepartmentDetailResponse,
    DepartmentHierarchyNode,
    DepartmentLeadershipAssign,
    DepartmentLeadershipRecord,
    DepartmentListResponse,
    DepartmentResponsibilityCreate,
    DepartmentResponsibilityRecord,
    DepartmentResponsibilityUpdate,
    DepartmentResponse,
    DepartmentStaffAssign,
    DepartmentStaffListResponse,
    DepartmentStaffRecord,
    DepartmentStaffTransfer,
    DepartmentStatusUpdate,
    DepartmentUpdate,
)
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_permissions,
    verify_department_scope,
)
from backend.app.services.department_service import DepartmentService

router = APIRouter(prefix="/api/v1/departments", tags=["Department Management"])


# =============================================================
# Module A: Registry, List & Hierarchy
# =============================================================

@router.get("", response_model=DepartmentListResponse, summary="List Institutional Departments")
def list_departments(
    category: Optional[str] = Query(None, description="Filter by department category"),
    campus_id: Optional[int] = Query(None, description="Filter by campus location ID"),
    status: Optional[str] = Query(None, description="Filter by operational status"),
    search: Optional[str] = Query(None, description="Search term for code, name, or description"),
    institution_id: int = Query(1, description="Institution ID"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        return DepartmentService.list_departments(
            conn,
            category=category,
            campus_id=campus_id,
            status_filter=status,
            search=search,
            institution_id=institution_id,
        )
    finally:
        conn.close()


@router.get("/hierarchy", response_model=List[DepartmentHierarchyNode], summary="Get Department Hierarchy Tree")
def get_department_hierarchy(
    institution_id: int = Query(1, description="Institution ID"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        return DepartmentService.get_hierarchy_tree(conn, institution_id=institution_id)
    finally:
        conn.close()


@router.get("/analytics/summary", response_model=List[DepartmentAnalyticsResponse], summary="Executive Cross-Department Analytics")
def get_all_departments_analytics(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.analytics:read")),
):
    try:
        return DepartmentService.get_all_departments_analytics(conn)
    finally:
        conn.close()


@router.get("/{department_id}", response_model=DepartmentDetailResponse, summary="Get Department Details")
def get_department_details(
    department_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.get_department_detail(conn, department_id)
    finally:
        conn.close()


@router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED, summary="Create Department")
def create_department(
    data: DepartmentCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:create")),
):
    try:
        return DepartmentService.create_department(conn, data, current_user)
    finally:
        conn.close()


@router.put("/{department_id}", response_model=DepartmentResponse, summary="Update Department")
def update_department(
    department_id: int,
    data: DepartmentUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:update")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.update_department(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.delete("/{department_id}", summary="Delete Custom Department")
def delete_department(
    department_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:delete")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.delete_department(conn, department_id, current_user)
    finally:
        conn.close()


@router.patch("/{department_id}/status", response_model=DepartmentResponse, summary="Transition Operational Status")
def update_department_status(
    department_id: int,
    data: DepartmentStatusUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.status:update")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.update_department_status(conn, department_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Module B: Leadership Management
# =============================================================

@router.get("/{department_id}/leadership", response_model=List[DepartmentLeadershipRecord], summary="Get Leadership Succession History")
def get_leadership_history(
    department_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.get_leadership_history(conn, department_id)
    finally:
        conn.close()


@router.post("/{department_id}/leadership", response_model=DepartmentLeadershipRecord, status_code=status.HTTP_201_CREATED, summary="Appoint Leadership")
def assign_leadership(
    department_id: int,
    data: DepartmentLeadershipAssign,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.leadership:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.assign_leadership(conn, department_id, data, current_user)
    finally:
        conn.close()


# =============================================================
# Module C: Staff Rostering & Transfers
# =============================================================

@router.get("/{department_id}/staff", response_model=DepartmentStaffListResponse, summary="List Department Staff Roster")
def list_department_staff(
    department_id: int,
    assignment_type: Optional[str] = Query(None, description="Filter by assignment type: Primary, Secondary, Temporary"),
    status: Optional[str] = Query("Active", description="Filter by assignment status: Active, Inactive, Transferred"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.list_staff(conn, department_id, assignment_type=assignment_type, status_filter=status)
    finally:
        conn.close()


@router.post("/{department_id}/staff", response_model=DepartmentStaffRecord, status_code=status.HTTP_201_CREATED, summary="Assign Staff Member")
def assign_staff(
    department_id: int,
    data: DepartmentStaffAssign,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.staff:assign")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.assign_staff(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.post("/{department_id}/staff/{user_id}/transfer", response_model=DepartmentStaffRecord, summary="Transfer Staff to Another Department")
def transfer_staff(
    department_id: int,
    user_id: int,
    data: DepartmentStaffTransfer,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.staff:assign")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        verify_department_scope(current_user, data.target_department_id, conn)
        return DepartmentService.transfer_staff(conn, department_id, user_id, data, current_user)
    finally:
        conn.close()


@router.delete("/{department_id}/staff/{user_id}", summary="Deactivate/Remove Staff from Department")
def remove_staff(
    department_id: int,
    user_id: int,
    reason: str = Query("Deassigned by administrator", description="Reason for removal"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.staff:assign")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.remove_staff(conn, department_id, user_id, current_user, reason=reason)
    finally:
        conn.close()


# =============================================================
# Module D: Responsibilities Management
# =============================================================

@router.get("/{department_id}/responsibilities", response_model=List[DepartmentResponsibilityRecord], summary="List Department Responsibilities")
def list_responsibilities(
    department_id: int,
    status: Optional[str] = Query(None, description="Filter by status: Active, Under_Review, Deprecated"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.list_responsibilities(conn, department_id, status_filter=status)
    finally:
        conn.close()


@router.post("/{department_id}/responsibilities", response_model=DepartmentResponsibilityRecord, status_code=status.HTTP_201_CREATED, summary="Create Responsibility")
def create_responsibility(
    department_id: int,
    data: DepartmentResponsibilityCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.responsibilities:manage")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.create_responsibility(conn, department_id, data, current_user)
    finally:
        conn.close()


@router.put("/responsibilities/{resp_id}", response_model=DepartmentResponsibilityRecord, summary="Update Responsibility")
def update_responsibility(
    resp_id: int,
    data: DepartmentResponsibilityUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.responsibilities:manage")),
):
    try:
        return DepartmentService.update_responsibility(conn, resp_id, data, current_user)
    finally:
        conn.close()


@router.delete("/responsibilities/{resp_id}", summary="Delete Responsibility")
def delete_responsibility(
    resp_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.responsibilities:manage")),
):
    try:
        return DepartmentService.delete_responsibility(conn, resp_id, current_user)
    finally:
        conn.close()


# =============================================================
# Module E: Operational Analytics
# =============================================================

@router.get("/{department_id}/analytics", response_model=DepartmentAnalyticsResponse, summary="Get Department Operational Analytics")
def get_department_analytics(
    department_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments.analytics:read")),
):
    try:
        verify_department_scope(current_user, department_id, conn)
        return DepartmentService.get_department_analytics(conn, department_id)
    finally:
        conn.close()
