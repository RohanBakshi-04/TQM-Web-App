"""FastAPI Router for Emergency Response, Disaster Recovery & Evacuation Management Module.

Milestone: Module 4.20 — Emergency Response, Disaster Recovery & Evacuation Management (Phase 35)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Incident Governance, Life Safety Accountability & Safe Controlled DR
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from typing import List, Dict, Any, Optional

from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.emergency_service import EmergencyService
from backend.app.models.emergency_dto import (
    EmergencyReportCreate,
    EmergencyActivationRequest,
    EmergencyStatusUpdateRequest,
    EmergencyResponseTeamAssign,
    EmergencyBroadcastCreate,
    EvacuationPlanCreate,
    AssemblyPointCreate,
    EvacuationInitiateRequest,
    EvacuationProgressUpdate,
    AccountabilityRollCallVerify,
    AssistanceRegistryCreate,
    SafetyEquipmentCreate,
    EquipmentInspectionLog,
    EmergencyDrillSchedule,
    EmergencyDrillComplete,
    DisasterRecoveryPlanCreate,
    DisasterRecoveryTestExecute,
    EmergencyClosureRequest
)

router = APIRouter(prefix="/api/v1/emergency-management", tags=["Emergency Response & Disaster Recovery"])


# -------------------------------------------------------------
# 1. EMERGENCY INCIDENT REPORTING & LIFECYCLE MANAGEMENT
# -------------------------------------------------------------
@router.post("/emergencies", status_code=status.HTTP_201_CREATED)
def report_emergency(
    payload: EmergencyReportCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Report an emergency incident across Fire, Medical, Natural Disaster, Security, Infrastructure, or Hazmat."""
    return EmergencyService.report_emergency(payload, current_user)


@router.get("/emergencies")
def list_emergencies(
    status_filter: Optional[str] = Query(None, alias="status"),
    category_filter: Optional[str] = Query(None, alias="category"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List emergency incidents with optional status and category filters."""
    return EmergencyService.list_emergencies(status_filter, category_filter)


@router.get("/emergencies/{emergency_id}")
def get_emergency(
    emergency_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve full emergency incident record, team assignments, and timeline."""
    return EmergencyService.get_emergency(emergency_id)


@router.post("/emergencies/{emergency_id}/activate")
def activate_emergency(
    emergency_id: int = Path(..., ge=1),
    payload: EmergencyActivationRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Activate formal emergency protocol and appoint Incident Commander."""
    return EmergencyService.activate_emergency(emergency_id, payload, current_user)


@router.patch("/emergencies/{emergency_id}/status")
def update_emergency_status(
    emergency_id: int = Path(..., ge=1),
    payload: EmergencyStatusUpdateRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update active emergency lifecycle status (e.g. Response_in_Progress, Under_Control)."""
    return EmergencyService.update_emergency_status(emergency_id, payload, current_user)


@router.post("/emergencies/{emergency_id}/close")
def close_emergency(
    emergency_id: int = Path(..., ge=1),
    payload: EmergencyClosureRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Formally close an emergency with post-incident review, remediation, and root-cause analysis."""
    return EmergencyService.close_emergency(emergency_id, payload, current_user)


@router.get("/emergencies/{emergency_id}/timeline")
def get_emergency_timeline(
    emergency_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve chronologically ordered audit logs and timeline events for an emergency."""
    return EmergencyService.get_emergency_timeline(emergency_id)


# -------------------------------------------------------------
# 2. EMERGENCY RESPONSE TEAMS & INCIDENT COMMAND
# -------------------------------------------------------------
@router.post("/emergencies/{emergency_id}/teams")
def assign_response_team(
    emergency_id: int = Path(..., ge=1),
    payload: EmergencyResponseTeamAssign = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Assign or deploy an emergency response team member (First Aider, Fire Warden, Evacuation Marshal)."""
    return EmergencyService.assign_response_team(emergency_id, payload, current_user)


# -------------------------------------------------------------
# 3. MULTI-CHANNEL EMERGENCY BROADCASTS
# -------------------------------------------------------------
@router.post("/broadcasts", status_code=status.HTTP_201_CREATED)
def issue_emergency_broadcast(
    payload: EmergencyBroadcastCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Publish high-priority emergency broadcast across in-app, SMS, push, and email channels."""
    return EmergencyService.issue_emergency_broadcast(payload, current_user)


# -------------------------------------------------------------
# 4. EVACUATION PLANS & ASSEMBLY POINTS
# -------------------------------------------------------------
@router.post("/evacuation-plans", status_code=status.HTTP_201_CREATED)
def create_evacuation_plan(
    payload: EvacuationPlanCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create or register an institutional floor-level evacuation plan with primary and secondary routes."""
    return EmergencyService.create_evacuation_plan(payload, current_user)


@router.get("/evacuation-plans")
def list_evacuation_plans(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List approved building evacuation plans."""
    return EmergencyService.list_evacuation_plans(hostel_id)


@router.post("/assembly-points", status_code=status.HTTP_201_CREATED)
def create_assembly_point(
    payload: AssemblyPointCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register physical safe assembly point with designated capacity and coordinator."""
    return EmergencyService.create_assembly_point(payload, current_user)


@router.get("/assembly-points")
def list_assembly_points(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List designated outdoor/safe assembly zones."""
    return EmergencyService.list_assembly_points(hostel_id)


@router.post("/emergencies/{emergency_id}/evacuate")
def initiate_evacuation(
    emergency_id: int = Path(..., ge=1),
    payload: EvacuationInitiateRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Initiate building or wing evacuation and create floor-by-floor tracking records."""
    return EmergencyService.initiate_evacuation(emergency_id, payload, current_user)


@router.patch("/evacuation-progress/{progress_id}")
def update_evacuation_progress(
    progress_id: int = Path(..., ge=1),
    payload: EvacuationProgressUpdate = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update floor evacuation clearance status (In_Progress, Cleared, Impeded) and record marshals."""
    return EmergencyService.update_evacuation_progress(progress_id, payload, current_user)


# -------------------------------------------------------------
# 5. MULTI-STAKEHOLDER ROLL-CALL & ACCOUNTABILITY
# -------------------------------------------------------------
@router.post("/emergencies/{emergency_id}/reconcile-accountability")
def reconcile_emergency_accountability(
    emergency_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Dynamically reconcile expected occupants from active residents, staff on duty, and approved visitors."""
    return EmergencyService.reconcile_emergency_accountability(emergency_id, current_user)


@router.post("/emergencies/{emergency_id}/verify-rollcall")
def verify_rollcall(
    emergency_id: int = Path(..., ge=1),
    payload: AccountabilityRollCallVerify = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Mark an occupant as Accounted_Safe, Injured, Missing, or Hospitalized at an assembly point."""
    return EmergencyService.verify_rollcall(emergency_id, payload, current_user)


# -------------------------------------------------------------
# 6. PERSONS REQUIRING ASSISTANCE REGISTRY
# -------------------------------------------------------------
@router.post("/assistance-registry", status_code=status.HTTP_201_CREATED)
def register_person_for_assistance(
    payload: AssistanceRegistryCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register student or staff member with mobility/medical assistance needs during evacuations."""
    return EmergencyService.register_person_for_assistance(payload, current_user)


@router.get("/assistance-registry")
def list_assistance_registry(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List registry of persons requiring specialized assistance during evacuations."""
    return EmergencyService.list_assistance_registry(hostel_id)


# -------------------------------------------------------------
# 7. FIRE & SAFETY EQUIPMENT REGISTER
# -------------------------------------------------------------
@router.post("/safety-equipment", status_code=status.HTTP_201_CREATED)
def register_safety_equipment(
    payload: SafetyEquipmentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register fire extinguishers, hydrants, smoke detectors, alarms, and emergency lighting."""
    return EmergencyService.register_safety_equipment(payload, current_user)


@router.post("/safety-equipment/{equipment_id}/inspections")
def log_equipment_inspection(
    equipment_id: int = Path(..., ge=1),
    payload: EquipmentInspectionLog = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Log periodic inspection, pressure test, or defect on safety equipment."""
    return EmergencyService.log_equipment_inspection(equipment_id, payload, current_user)


# -------------------------------------------------------------
# 8. EMERGENCY DRILLS & SIMULATION MANAGEMENT
# -------------------------------------------------------------
@router.post("/drills", status_code=status.HTTP_201_CREATED)
def schedule_emergency_drill(
    payload: EmergencyDrillSchedule,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Schedule fire, earthquake, or evacuation simulation drill with target clearance time."""
    return EmergencyService.schedule_emergency_drill(payload, current_user)


@router.post("/drills/{drill_id}/complete")
def complete_emergency_drill(
    drill_id: int = Path(..., ge=1),
    payload: EmergencyDrillComplete = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record completed drill metrics, clearance duration, headcount, and evaluation score."""
    return EmergencyService.complete_emergency_drill(drill_id, payload, current_user)


# -------------------------------------------------------------
# 9. DISASTER RECOVERY & BUSINESS CONTINUITY PLANNING (BCP)
# -------------------------------------------------------------
@router.post("/disaster-recovery/plans", status_code=status.HTTP_201_CREATED)
def create_disaster_recovery_plan(
    payload: DisasterRecoveryPlanCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register mission-critical service DR/BCP plan defining RTO, RPO, and failover runbook."""
    return EmergencyService.create_disaster_recovery_plan(payload, current_user)


@router.post("/disaster-recovery/tests", status_code=status.HTTP_201_CREATED)
def execute_disaster_recovery_test(
    payload: DisasterRecoveryTestExecute,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Audit and record a controlled DR restore simulation in an isolated non-production sandbox."""
    return EmergencyService.execute_disaster_recovery_test(payload, current_user)


# -------------------------------------------------------------
# 10. OPERATIONS DASHBOARD & ANALYTICAL REPORTS
# -------------------------------------------------------------
@router.get("/dashboard/metrics")
def get_emergency_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve real-time Emergency Command Dashboard metrics and operational status."""
    return EmergencyService.get_emergency_dashboard()


@router.get("/reports/{report_name}")
def get_analytics_report(
    report_name: str = Path(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve one of the 24 pre-built emergency management and disaster recovery analytical reports."""
    return EmergencyService.get_analytics_report(report_name)
