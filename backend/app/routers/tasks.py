"""FastAPI Router for Centralized Task, SLA, Escalation & Work Assignment Engine (Module 4.23 - Phase 38)
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Path

from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.task_service import CentralizedTaskEngine
from backend.app.models.task_dto import (
    TaskCreateDTO,
    TaskStatusTransitionDTO,
    TaskDeclineDTO,
    TaskProgressDTO,
    TaskCommentDTO,
    TaskChecklistItemUpdateDTO,
    TaskEvidenceUploadDTO,
    TaskDependencyCreateDTO,
    TaskDependencyOverrideDTO,
    TaskReassignmentDTO,
    TaskVerificationDTO,
    RecurringTaskCreateDTO
)

router = APIRouter(prefix="/api/v1/tasks", tags=["Centralized Task & SLA Engine"])


@router.get("/categories", response_model=List[Dict[str, Any]])
def list_categories(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List operational task categories."""
    return CentralizedTaskEngine.list_categories(active_only=active_only)


@router.post("", response_model=Dict[str, Any])
def create_task(
    payload: TaskCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a new centralized operational task with SLA timer and assignment."""
    return CentralizedTaskEngine.create_task(payload, current_user)


@router.get("", response_model=List[Dict[str, Any]])
def list_tasks(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    category_code: Optional[str] = Query(None),
    source_module: Optional[str] = Query(None),
    assigned_user_id: Optional[int] = Query(None),
    hostel_id: Optional[int] = Query(None),
    overdue_only: bool = Query(False),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List tasks matching filters and institutional scope."""
    filters = {
        "status": status,
        "priority": priority,
        "category_code": category_code,
        "source_module": source_module,
        "assigned_user_id": assigned_user_id,
        "hostel_id": hostel_id,
        "overdue_only": overdue_only
    }
    return CentralizedTaskEngine.list_tasks(filters, current_user)


@router.get("/dashboard/metrics", response_model=Dict[str, Any])
def get_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve operational task dashboard KPIs, SLA compliance, and workload metrics."""
    return CentralizedTaskEngine.get_dashboard_metrics(current_user)


@router.get("/reports/{report_type}", response_model=List[Dict[str, Any]])
def get_task_report(
    report_type: str = Path(..., description="overdue_tasks, sla_breaches, employee_workload, verification_queue, general"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Generate structured analytical reports across tasks, SLAs, and workloads."""
    return CentralizedTaskEngine.get_task_report(report_type, current_user)


@router.get("/{task_identifier}", response_model=Dict[str, Any])
def get_task(
    task_identifier: str = Path(..., description="Numeric Task ID or Task Number string, e.g. TSK-202611-XXXXX"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve complete task details, SLA tracking, team members, checklists, dependencies, and history."""
    return CentralizedTaskEngine.get_task(task_identifier)


@router.post("/{task_id}/transition", response_model=Dict[str, Any])
def transition_status(
    task_id: int,
    payload: TaskStatusTransitionDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Perform a verified lifecycle status transition."""
    return CentralizedTaskEngine.transition_status(task_id, payload, current_user)


@router.post("/{task_id}/accept", response_model=Dict[str, Any])
def accept_task(
    task_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Acknowledge and accept an assigned task."""
    return CentralizedTaskEngine.accept_task(task_id, current_user)


@router.post("/{task_id}/decline", response_model=Dict[str, Any])
def decline_task(
    task_id: int,
    payload: TaskDeclineDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Decline assigned task with mandatory reason."""
    return CentralizedTaskEngine.decline_task(task_id, payload, current_user)


@router.post("/{task_id}/start", response_model=Dict[str, Any])
def start_work(
    task_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Start task work, validating all prerequisite dependencies."""
    return CentralizedTaskEngine.start_work(task_id, current_user)


@router.post("/{task_id}/progress", response_model=Dict[str, Any])
def update_progress(
    task_id: int,
    payload: TaskProgressDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update task percentage progress and remarks."""
    return CentralizedTaskEngine.update_progress(task_id, payload, current_user)


@router.post("/{task_id}/comments", response_model=Dict[str, Any])
def add_comment(
    task_id: int,
    payload: TaskCommentDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Add a comment or report a blocker to the task."""
    return CentralizedTaskEngine.add_comment(task_id, payload, current_user)


@router.post("/{task_id}/reassign", response_model=Dict[str, Any])
def reassign_task(
    task_id: int,
    payload: TaskReassignmentDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Reassign task to an alternate officer or role group."""
    return CentralizedTaskEngine.reassign_task(task_id, payload, current_user)


@router.put("/checklist-items/{item_id}", response_model=Dict[str, Any])
def update_checklist_item(
    item_id: int,
    payload: TaskChecklistItemUpdateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Toggle checklist item completion status."""
    return CentralizedTaskEngine.update_checklist_item(item_id, payload, current_user)


@router.post("/{task_id}/evidence", response_model=Dict[str, Any])
def upload_evidence(
    task_id: int,
    payload: TaskEvidenceUploadDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Attach completion evidence to task."""
    return CentralizedTaskEngine.upload_evidence(task_id, payload, current_user)


@router.post("/{task_id}/dependencies", response_model=Dict[str, Any])
def add_dependency(
    task_id: int,
    payload: TaskDependencyCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Add a prerequisite dependency with anti-circular loop verification."""
    return CentralizedTaskEngine.add_dependency(task_id, payload, current_user)


@router.post("/{task_id}/dependencies/{prereq_id}/override", response_model=Dict[str, Any])
def override_dependency(
    task_id: int,
    prereq_id: int,
    payload: TaskDependencyOverrideDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Authorized supervisor override of a blocking prerequisite."""
    return CentralizedTaskEngine.override_dependency(task_id, prereq_id, payload, current_user)


@router.post("/{task_id}/verify", response_model=Dict[str, Any])
def verify_completion(
    task_id: int,
    payload: TaskVerificationDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Independently verify completed task with SoD enforcement."""
    return CentralizedTaskEngine.verify_completion(task_id, payload, current_user)


@router.post("/recurring", response_model=Dict[str, Any])
def create_recurring_definition(
    payload: RecurringTaskCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a recurring operational task definition."""
    return CentralizedTaskEngine.create_recurring_definition(payload, current_user)


@router.post("/recurring/trigger", response_model=List[Dict[str, Any]])
def trigger_recurring_tasks(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Trigger periodic generator pass for due recurring tasks."""
    return CentralizedTaskEngine.generate_recurring_tasks()


@router.post("/escalations/evaluate", response_model=List[Dict[str, Any]])
def evaluate_escalations(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Evaluate SLA deadlines and trigger multi-level escalations."""
    return CentralizedTaskEngine.evaluate_sla_and_escalate()
