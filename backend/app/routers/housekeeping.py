"""Housekeeping, Cleaning & Hygiene Management REST API Router (Module 4.7).
Enterprise Edition v2.4.0 - Prompt 22/60.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.housekeeping_dto import (
    HousekeepingLocationCreateDTO, HousekeepingLocationUpdateDTO,
    HousekeepingTeamCreateDTO, HousekeepingTeamMemberAddDTO,
    CleaningChecklistCreateDTO, CleaningScheduleCreateDTO, CleaningSchedulePostponeDTO,
    CleaningTaskCreateDTO, CleaningTaskAssignDTO, CleaningTaskStatusUpdateDTO,
    CleaningTaskInspectItemDTO,
    HousekeepingInspectionCreateDTO, HousekeepingInspectionReworkDTO,
    DeepCleaningPlanCreateDTO, DeepCleaningPlanUpdateDTO,
    HygieneComplaintCreateDTO, HygieneComplaintUpdateDTO, HygieneComplaintEscalateDTO,
    CleaningMaterialRequestDTO, CleaningMaterialIssueDTO, CleaningMaterialReturnDTO,
    CleaningEquipmentAssignDTO, CleaningEquipmentReturnDTO,
    PestControlRecordCreateDTO, PestControlTreatmentDTO,
    HousekeepingSLAPolicyDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services import housekeeping_service

router = APIRouter(prefix="/api/v1/housekeeping", tags=["Housekeeping & Hygiene Management"])


# =============================================================================
# 1. Housekeeping Locations Master
# =============================================================================

@router.get("/locations", response_model=List[Dict[str, Any]])
def list_locations(
    hostel_id: Optional[int] = Query(None),
    location_type: Optional[str] = Query(None),
    cleaning_category: Optional[str] = Query(None),
    cleanliness_status: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_housekeeping_locations(
        hostel_id=hostel_id,
        location_type=location_type,
        cleaning_category=cleaning_category,
        cleanliness_status=cleanliness_status,
        is_active=is_active
    )


@router.post("/locations", status_code=status.HTTP_201_CREATED)
def create_location(
    payload: HousekeepingLocationCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_housekeeping_location(payload, current_user["id"])


@router.get("/locations/{id}")
def get_location(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.get_housekeeping_location(id)


@router.put("/locations/{id}")
def update_location(
    id: int,
    payload: HousekeepingLocationUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.update_housekeeping_location(id, payload, current_user["id"])


# =============================================================================
# 2. Teams & Staff Workload Matrix
# =============================================================================

@router.get("/teams", response_model=List[Dict[str, Any]])
def list_teams(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_housekeeping_teams(hostel_id=hostel_id)


@router.post("/teams", status_code=status.HTTP_201_CREATED)
def create_team(
    payload: HousekeepingTeamCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_housekeeping_team(payload, current_user["id"])


@router.post("/teams/{id}/members", status_code=status.HTTP_201_CREATED)
def add_team_member(
    id: int,
    payload: HousekeepingTeamMemberAddDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.add_team_member(id, payload, current_user["id"])


@router.get("/workload-matrix")
def get_workload_matrix(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))
) -> List[Dict[str, Any]]:
    return housekeeping_service.get_staff_workload_matrix()


# =============================================================================
# 3. Cleaning Checklists & SOP Templates
# =============================================================================

@router.get("/checklists", response_model=List[Dict[str, Any]])
def list_checklists(
    location_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_cleaning_checklists(location_type=location_type)


@router.post("/checklists", status_code=status.HTTP_201_CREATED)
def create_checklist(
    payload: CleaningChecklistCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_cleaning_checklist(payload, current_user["id"])


@router.get("/checklists/{id}")
def get_checklist(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.get_cleaning_checklist(id)


# =============================================================================
# 4. Cleaning Schedules & Planning
# =============================================================================

@router.post("/schedules", status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: CleaningScheduleCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_cleaning_schedule(payload, current_user["id"])


@router.post("/schedules/{id}/postpone")
def postpone_schedule(
    id: int,
    payload: CleaningSchedulePostponeDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.postpone_cleaning_schedule(id, payload, current_user["id"])


@router.post("/schedules/{id}/run")
def run_schedule(
    id: int,
    target_date: Optional[str] = Query(None, description="YYYY-MM-DD target date"),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.run_cleaning_schedule(id, current_user["id"], target_date=target_date)


@router.post("/schedules/run-due")
def run_due_schedules(
    target_date: Optional[str] = Query(None, description="YYYY-MM-DD cutoff date"),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.run_due_cleaning_schedules(current_user["id"], target_date=target_date)


# =============================================================================
# 5. Cleaning Tasks
# =============================================================================

@router.get("/tasks", response_model=List[Dict[str, Any]])
def list_tasks(
    hostel_id: Optional[int] = Query(None),
    location_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    assigned_staff_id: Optional[int] = Query(None),
    shift: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    task_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_cleaning_tasks(
        hostel_id=hostel_id,
        location_id=location_id,
        status=status,
        assigned_staff_id=assigned_staff_id,
        shift=shift,
        date_from=date_from,
        date_to=date_to,
        task_type=task_type
    )


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(
    payload: CleaningTaskCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_cleaning_task(payload, current_user["id"])


@router.get("/tasks/{id}")
def get_task(
    id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.get_cleaning_task(id)


@router.post("/tasks/{id}/assign")
def assign_task(
    id: int,
    payload: CleaningTaskAssignDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.assign_cleaning_task(id, payload, current_user["id"])


@router.put("/tasks/{id}/status")
def update_task_status(
    id: int,
    payload: CleaningTaskStatusUpdateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.update_cleaning_task_status(id, payload, current_user["id"])


@router.post("/tasks/{id}/checklist-items")
def record_checklist_items(
    id: int,
    items: List[CleaningTaskInspectItemDTO],
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.record_task_checklist_items(id, items, current_user["id"])


# =============================================================================
# 6. Inspections & Quality Gates
# =============================================================================

@router.get("/inspections", response_model=List[Dict[str, Any]])
def list_inspections(
    location_id: Optional[int] = Query(None),
    task_id: Optional[int] = Query(None),
    result: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_housekeeping_inspections(location_id=location_id, task_id=task_id, result=result)


@router.post("/inspections", status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: HousekeepingInspectionCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_housekeeping_inspection(payload, current_user["id"])


# =============================================================================
# 7. Deep Cleaning & Periodic Sanitation
# =============================================================================

@router.get("/deep-cleaning", response_model=List[Dict[str, Any]])
def list_deep_cleaning_plans(
    location_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_deep_cleaning_plans(location_id=location_id, status=status)


@router.post("/deep-cleaning", status_code=status.HTTP_201_CREATED)
def create_deep_cleaning_plan(
    payload: DeepCleaningPlanCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.create_deep_cleaning_plan(payload, current_user["id"])


# =============================================================================
# 8. Hygiene Complaints & Escalation
# =============================================================================

@router.get("/complaints", response_model=List[Dict[str, Any]])
def list_complaints(
    status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    return housekeeping_service.list_hygiene_complaints(
        status=status, hostel_id=hostel_id, category=category, priority=priority
    )


@router.post("/complaints", status_code=status.HTTP_201_CREATED)
def submit_complaint(
    payload: HygieneComplaintCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.submit_hygiene_complaint(payload, current_user["id"])


@router.put("/complaints/{id}/resolve")
def resolve_complaint(
    id: int,
    payload: HygieneComplaintUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "assistant_warden"))
) -> Dict[str, Any]:
    return housekeeping_service.resolve_hygiene_complaint(id, payload, current_user["id"])


@router.post("/complaints/{id}/escalate")
def escalate_complaint(
    id: int,
    payload: HygieneComplaintEscalateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.escalate_hygiene_complaint(id, payload, current_user["id"])


# =============================================================================
# 9. Consumable Materials Integration
# =============================================================================

@router.post("/tasks/{id}/materials/request", status_code=status.HTTP_201_CREATED)
def request_material(
    id: int,
    payload: CleaningMaterialRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.request_cleaning_material(id, payload, current_user["id"])


@router.post("/tasks/{id}/materials/issue")
def issue_material(
    id: int,
    payload: CleaningMaterialIssueDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "inventory_manager", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.issue_cleaning_material(id, payload, current_user["id"])


@router.post("/tasks/{id}/materials/return")
def return_material(
    id: int,
    payload: CleaningMaterialReturnDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.return_cleaning_material(id, payload, current_user["id"])


# =============================================================================
# 10. Cleaning Equipment Tracking & Maintenance
# =============================================================================

@router.post("/equipment/assign", status_code=status.HTTP_201_CREATED)
def assign_equipment(
    payload: CleaningEquipmentAssignDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden", "housekeeping_staff"))
) -> Dict[str, Any]:
    return housekeeping_service.assign_cleaning_equipment(payload, current_user["id"])


@router.post("/equipment/{id}/return")
def return_equipment(
    id: int,
    payload: CleaningEquipmentReturnDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.return_cleaning_equipment(id, payload, current_user["id"])


# =============================================================================
# 11. Pest Control Observations
# =============================================================================

@router.get("/pest-control")
def list_pest_control(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    with housekeeping_service.get_db_connection() as conn:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT pc.*, hl.location_name, hl.location_code
            FROM pest_control_records pc
            JOIN housekeeping_locations hl ON pc.location_id = hl.id
            ORDER BY pc.id DESC
        """).fetchall()
        return [dict(r) for r in rows]


@router.post("/pest-control", status_code=status.HTTP_201_CREATED)
def log_pest_control(
    payload: PestControlRecordCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.log_pest_control_record(payload, current_user["id"])


@router.post("/pest-control/{id}/treatment")
def record_treatment(
    id: int,
    payload: PestControlTreatmentDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    return housekeeping_service.record_pest_control_treatment(id, payload, current_user["id"])


# =============================================================================
# 12. Executive Housekeeping Dashboard
# =============================================================================

@router.get("/dashboard")
def get_dashboard(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    return housekeeping_service.get_housekeeping_dashboard(hostel_id=hostel_id)
