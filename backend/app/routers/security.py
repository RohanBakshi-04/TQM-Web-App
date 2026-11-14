"""Security, Surveillance, Gate Control and Emergency Management API Router.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Physical Perimeter Control
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.security_dto import (
    GateEntryLogCreate,
    GateEntryLogExit,
    GateEntryLogResponse,
    SecurityIncidentCreate,
    SecurityIncidentAction,
    SecurityIncidentResponse,
    NightPatrolLogCreate,
    NightPatrolLogResponse,
    VisitorBlacklistCreate,
    VisitorBlacklistResponse,
    EmergencySOSCreate,
    EmergencySOSAction,
    EmergencySOSResponse,
    EmergencyBroadcastCreate,
    EmergencyBroadcastResponse
)
from backend.app.services.security_service import SecurityService
from backend.app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/api/v1/security", tags=["Security & Emergency Management"])


# =============================================================================
# 1. GATE IN/OUT ACCESS CONTROL
# =============================================================================

@router.post("/gate-entries", response_model=GateEntryLogResponse, status_code=status.HTTP_201_CREATED)
def log_gate_entry(
    payload: GateEntryLogCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Log physical vehicle, delivery, or contractor entry at campus gate."""
    return SecurityService.log_gate_entry(payload, current_user)


@router.post("/gate-entries/{entry_id}/exit", response_model=GateEntryLogResponse)
def log_gate_exit(
    entry_id: int,
    payload: GateEntryLogExit,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Log vehicle/person exit at campus gate, closing the active session."""
    return SecurityService.log_gate_exit(entry_id, payload, current_user)


@router.get("/gate-entries", response_model=List[GateEntryLogResponse])
def list_gate_entries(
    status: Optional[str] = Query(None, description="Inside, Exited, Overstay"),
    entry_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List gate entry records with optional status and entry_type filters."""
    return SecurityService.list_gate_entries(status, entry_type, limit, offset)


# =============================================================================
# 2. SECURITY INCIDENTS & INVESTIGATION
# =============================================================================

@router.post("/incidents", response_model=SecurityIncidentResponse, status_code=status.HTTP_201_CREATED)
def report_security_incident(
    payload: SecurityIncidentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Report a security incident (theft, trespassing, altercation, etc.)."""
    return SecurityService.report_security_incident(payload, current_user)


@router.post("/incidents/{incident_id}/action", response_model=SecurityIncidentResponse)
def action_security_incident(
    incident_id: int,
    payload: SecurityIncidentAction,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Action or resolve a security incident enforcing Maker-Checker SoD."""
    return SecurityService.action_security_incident(incident_id, payload, current_user)


@router.get("/incidents", response_model=List[SecurityIncidentResponse])
def list_security_incidents(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List security incidents."""
    return SecurityService.list_security_incidents(status, severity, limit, offset)


# =============================================================================
# 3. NIGHT PATROLLING & CHECKPOINTS
# =============================================================================

@router.post("/patrols", response_model=NightPatrolLogResponse, status_code=status.HTTP_201_CREATED)
def log_night_patrol(
    payload: NightPatrolLogCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record guard night patrol checkpoint scan."""
    return SecurityService.log_night_patrol(payload, current_user)


@router.get("/patrols", response_model=List[NightPatrolLogResponse])
def list_night_patrols(
    patrol_date: Optional[str] = Query(None),
    shift: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List patrol scan logs."""
    return SecurityService.list_night_patrols(patrol_date, shift, limit, offset)


# =============================================================================
# 4. VISITOR BLACKLIST
# =============================================================================

@router.post("/blacklist", response_model=VisitorBlacklistResponse, status_code=status.HTTP_201_CREATED)
def blacklist_visitor(
    payload: VisitorBlacklistCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Blacklist an individual from campus access."""
    return SecurityService.blacklist_visitor(payload, current_user)


@router.get("/blacklist", response_model=List[VisitorBlacklistResponse])
def list_blacklisted_visitors(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List active blacklisted visitors."""
    return SecurityService.list_blacklisted_visitors()


# =============================================================================
# 5. EMERGENCY SOS ALARMS & CRISIS BROADCASTS
# =============================================================================

@router.post("/emergency/sos", response_model=EmergencySOSResponse, status_code=status.HTTP_201_CREATED)
def trigger_emergency_sos(
    payload: EmergencySOSCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Trigger an instant campus emergency SOS panic alarm."""
    return SecurityService.trigger_emergency_sos(payload, current_user)


@router.post("/emergency/sos/{alarm_id}/action", response_model=EmergencySOSResponse)
def action_emergency_sos(
    alarm_id: int,
    payload: EmergencySOSAction,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Dispatch emergency response team or resolve SOS alarm."""
    return SecurityService.action_emergency_sos(alarm_id, payload, current_user)


@router.get("/emergency/sos", response_model=List[EmergencySOSResponse])
def list_emergency_sos(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List emergency SOS panic alarms."""
    return SecurityService.list_emergency_sos(status)


@router.post("/emergency/broadcasts", response_model=EmergencyBroadcastResponse, status_code=status.HTTP_201_CREATED)
def create_emergency_broadcast(
    payload: EmergencyBroadcastCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Publish campus or hostel emergency broadcast alert."""
    return SecurityService.create_emergency_broadcast(payload, current_user)


@router.get("/emergency/broadcasts", response_model=List[EmergencyBroadcastResponse])
def list_emergency_broadcasts(
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List campus emergency broadcasts."""
    return SecurityService.list_emergency_broadcasts(is_active)
