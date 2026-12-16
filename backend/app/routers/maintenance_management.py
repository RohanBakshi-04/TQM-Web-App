"""REST API Router for Preventive, Corrective & Emergency Maintenance Management.

Enterprise Edition v2.4.0 - Module 4.6 (Prompt 21/60)
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.maintenance_management_dto import (
    ChecklistCreate,
    EmergencyEscalationCreate,
    EmergencyRequestCreate,
    MaintenanceCategoryCreate,
    MaintenanceRequestCreate,
    MaintenanceRequestDecision,
    MaintenanceRequestTriage,
    MaintenanceSLAPolicyCreate,
    MaintenanceTeamCreate,
    MaintenanceTeamMemberAdd,
    PreventiveMaintenancePlanCreate,
    PreventivePlanPostpone,
    PreventiveScheduleRunRequest,
    WorkOrderAssign,
    WorkOrderComplete,
    WorkOrderCreate,
    WorkOrderInspectionSubmit,
    WorkOrderPartConsume,
    WorkOrderPartIssue,
    WorkOrderPartReserve,
    WorkOrderPartReturn,
    WorkOrderStatusUpdate,
    WorkOrderVerify,
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.maintenance_management_service import MaintenanceManagementService

router = APIRouter(prefix="/api/v1/maintenance", tags=["Maintenance Management"])


# =============================================================================
# 1. Categories Master
# =============================================================================
@router.get("/categories", response_model=List[Dict[str, Any]])
def list_maintenance_categories(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return MaintenanceManagementService.list_categories(is_active=is_active)


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_maintenance_category(
    payload: MaintenanceCategoryCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.create_category(payload, current_user)


# =============================================================================
# 2. Teams & Staff
# =============================================================================
@router.get("/teams", response_model=List[Dict[str, Any]])
def list_maintenance_teams(
    hostel_id: Optional[int] = Query(None, description="Filter by hostel ID"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return MaintenanceManagementService.list_teams(hostel_id=hostel_id)


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_maintenance_team(
    payload: MaintenanceTeamCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.create_team(payload, current_user)


@router.post("/teams/members")
def add_team_member(
    payload: MaintenanceTeamMemberAdd,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.add_team_member(payload, current_user)


@router.get("/technicians/workload")
def get_technician_workload(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> List[Dict[str, Any]]:
    return MaintenanceManagementService.get_technician_workload()


# =============================================================================
# 3. Requests & Triage
# =============================================================================
@router.get("/requests", response_model=List[Dict[str, Any]])
def list_maintenance_requests(
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    priority_filter: Optional[str] = Query(None, description="Filter by priority"),
    hostel_id: Optional[int] = Query(None, description="Filter by hostel"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    # If student, scope to their own requests
    roles = set(current_user.get("roles", []))
    req_uid = None
    if "student" in roles and not roles.intersection({"super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager"}):
        req_uid = current_user.get("user_id") or current_user.get("id")

    return MaintenanceManagementService.list_requests(
        status_filter=status_filter,
        priority_filter=priority_filter,
        hostel_id=hostel_id,
        requested_by_user_id=req_uid,
        limit=limit,
        offset=offset
    )


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def submit_maintenance_request(
    payload: MaintenanceRequestCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.submit_request(payload, current_user)


@router.get("/requests/{request_id}")
def get_maintenance_request(
    request_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.get_request(request_id)


@router.post("/requests/triage")
def triage_maintenance_request(
    payload: MaintenanceRequestTriage,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.triage_request(payload, current_user)


@router.post("/requests/decide")
def decide_maintenance_request(
    payload: MaintenanceRequestDecision,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.decide_request(payload, current_user)


# =============================================================================
# 4. Preventive Maintenance Plans
# =============================================================================
@router.get("/preventive/plans", response_model=List[Dict[str, Any]])
def list_preventive_plans(
    hostel_id: Optional[int] = Query(None, description="Hostel ID"),
    status_filter: Optional[str] = Query(None, description="Active, Paused, Retired"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return MaintenanceManagementService.list_preventive_plans(hostel_id=hostel_id, status_filter=status_filter)


@router.post("/preventive/plans", status_code=status.HTTP_201_CREATED)
def create_preventive_plan(
    payload: PreventiveMaintenancePlanCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.create_preventive_plan(payload, current_user)


@router.get("/preventive/plans/{plan_id}")
def get_preventive_plan(
    plan_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.get_preventive_plan(plan_id)


@router.post("/preventive/plans/postpone")
def postpone_preventive_plan(
    payload: PreventivePlanPostpone,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.postpone_preventive_plan(payload, current_user)


@router.post("/preventive/schedule/run")
def run_scheduled_preventive_maintenance(
    payload: PreventiveScheduleRunRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.run_scheduled_preventive_maintenance(payload, current_user)


# =============================================================================
# 5. Work Orders Management
# =============================================================================
@router.get("/work-orders", response_model=List[Dict[str, Any]])
def list_work_orders(
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    priority_filter: Optional[str] = Query(None, description="Filter by priority"),
    assigned_technician_id: Optional[int] = Query(None, description="Filter by technician ID"),
    hostel_id: Optional[int] = Query(None, description="Filter by hostel ID"),
    asset_id: Optional[int] = Query(None, description="Filter by asset ID"),
    work_type: Optional[str] = Query(None, description="Filter by work type"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    # If technician, filter to their assigned work orders
    roles = set(current_user.get("roles", []))
    is_tech = any(r in roles for r in ("maintenance_staff", "electrician", "plumber", "carpenter"))
    is_admin = bool(roles.intersection({"super_admin", "hostel_admin", "warden", "maintenance_manager"}))
    if is_tech and not is_admin and not assigned_technician_id:
        assigned_technician_id = current_user.get("user_id") or current_user.get("id")

    return MaintenanceManagementService.list_work_orders(
        status_filter=status_filter,
        priority_filter=priority_filter,
        assigned_technician_id=assigned_technician_id,
        hostel_id=hostel_id,
        asset_id=asset_id,
        work_type=work_type,
        limit=limit,
        offset=offset
    )


@router.post("/work-orders", status_code=status.HTTP_201_CREATED)
def create_work_order(
    payload: WorkOrderCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.create_work_order(payload, current_user)


@router.get("/work-orders/{work_order_id}")
def get_work_order(
    work_order_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.get_work_order(work_order_id)


@router.post("/work-orders/assign")
def assign_work_order(
    payload: WorkOrderAssign,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.assign_work_order(payload, current_user)


@router.post("/work-orders/status")
def update_work_order_status(
    payload: WorkOrderStatusUpdate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager", "electrician", "plumber", "carpenter"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.update_work_order_status(payload, current_user)


@router.post("/work-orders/complete")
def complete_work_order(
    payload: WorkOrderComplete,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager", "electrician", "plumber", "carpenter"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.complete_work_order(payload, current_user)


@router.post("/work-orders/verify")
def verify_and_close_work_order(
    payload: WorkOrderVerify,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.verify_and_close_work_order(payload, current_user)


# =============================================================================
# 6. Checklists & Inspections
# =============================================================================
@router.get("/checklists", response_model=List[Dict[str, Any]])
def list_maintenance_checklists(
    category_id: Optional[int] = Query(None, description="Category filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return MaintenanceManagementService.list_checklists(category_id=category_id)


@router.post("/checklists", status_code=status.HTTP_201_CREATED)
def create_maintenance_checklist(
    payload: ChecklistCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.create_checklist(payload, current_user)


@router.post("/inspections")
def record_inspection_observation(
    payload: WorkOrderInspectionSubmit,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.record_inspection_observation(payload, current_user)


# =============================================================================
# 7. Spare Parts & Inventory
# =============================================================================
@router.post("/parts/reserve")
def reserve_spare_part(
    payload: WorkOrderPartReserve,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.reserve_spare_part(payload, current_user)


@router.post("/parts/issue")
def issue_spare_part(
    payload: WorkOrderPartIssue,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.issue_spare_part(payload, current_user)


@router.post("/parts/consume")
def consume_spare_part(
    payload: WorkOrderPartConsume,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.consume_spare_part(payload, current_user)


@router.post("/parts/return")
def return_spare_part(
    payload: WorkOrderPartReturn,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_staff", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.return_spare_part(payload, current_user)


# =============================================================================
# 8. Emergency Maintenance & Escalations
# =============================================================================
@router.post("/emergency", status_code=status.HTTP_201_CREATED)
def submit_emergency_request(
    payload: EmergencyRequestCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.submit_emergency_request(payload, current_user)


@router.post("/escalations")
def escalate_maintenance(
    payload: EmergencyEscalationCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.escalate_maintenance(payload, current_user)


# =============================================================================
# 9. SLA Policies
# =============================================================================
@router.get("/sla-policies", response_model=List[Dict[str, Any]])
def list_sla_policies(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return MaintenanceManagementService.list_sla_policies()


@router.post("/sla-policies", status_code=status.HTTP_201_CREATED)
def create_sla_policy(
    payload: MaintenanceSLAPolicyCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "maintenance_manager"))
) -> Dict[str, Any]:
    return MaintenanceManagementService.create_sla_policy(payload, current_user)


# =============================================================================
# 10. Executive Dashboard
# =============================================================================
@router.get("/dashboard")
def get_maintenance_dashboard(
    hostel_id: Optional[int] = Query(None, description="Hostel filter"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return MaintenanceManagementService.get_dashboard_metrics(hostel_id=hostel_id)
