"""Discipline and Student Conduct API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.discipline_dto import (
    DisciplinaryIncidentCreate,
    DisciplinaryIncidentUpdate,
    DisciplinaryIncidentResponse,
    DisciplinaryActionCreate,
    DisciplinaryActionResponse,
    DisciplinaryAppealRequest,
    DisciplinaryAppealDecisionRequest
)
from backend.app.services.discipline_service import DisciplineService
from backend.app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/api/v1/discipline", tags=["Discipline Management"])


# ==================== INCIDENT ENDPOINTS ====================

@router.post("/incidents", response_model=DisciplinaryIncidentResponse, status_code=status.HTTP_201_CREATED)
def report_incident(
    payload: DisciplinaryIncidentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Report a student misconduct incident."""
    return DisciplineService.report_incident(payload, current_user)


@router.get("/incidents", response_model=List[DisciplinaryIncidentResponse], status_code=status.HTTP_200_OK)
def list_incidents(
    student_id: Optional[int] = Query(None, gt=0),
    category: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None, gt=0),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List disciplinary incidents with role-scoped filtering."""
    filters = {
        "student_id": student_id,
        "category": category,
        "severity": severity,
        "status": status,
        "hostel_id": hostel_id,
        "limit": limit,
        "offset": offset
    }
    return DisciplineService.get_incidents(filters, current_user)


@router.get("/incidents/{incident_id}", response_model=DisciplinaryIncidentResponse, status_code=status.HTTP_200_OK)
def get_incident(
    incident_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get complete disciplinary incident dossier."""
    return DisciplineService.get_incident_details(incident_id, current_user)


@router.put("/incidents/{incident_id}", response_model=DisciplinaryIncidentResponse, status_code=status.HTTP_200_OK)
def update_incident(
    incident_id: int,
    payload: DisciplinaryIncidentUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update investigation findings or status of an incident."""
    return DisciplineService.update_incident(incident_id, payload, current_user)


# ==================== DISCIPLINARY ACTIONS & APPEALS ====================

@router.post("/actions", response_model=DisciplinaryActionResponse, status_code=status.HTTP_201_CREATED)
def issue_disciplinary_action(
    payload: DisciplinaryActionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Issue a formal disciplinary action (warning, fine, suspension)."""
    return DisciplineService.issue_action(payload, current_user)


@router.get("/actions", response_model=List[DisciplinaryActionResponse], status_code=status.HTTP_200_OK)
def list_disciplinary_actions(
    student_id: Optional[int] = Query(None, gt=0),
    incident_id: Optional[int] = Query(None, gt=0),
    action_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List disciplinary actions."""
    filters = {
        "student_id": student_id,
        "incident_id": incident_id,
        "action_type": action_type,
        "status": status,
        "limit": limit,
        "offset": offset
    }
    return DisciplineService.get_actions(filters, current_user)


@router.get("/actions/{action_id}", response_model=DisciplinaryActionResponse, status_code=status.HTTP_200_OK)
def get_disciplinary_action(
    action_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single disciplinary action details."""
    return DisciplineService.get_action_details(action_id, current_user)


@router.post("/actions/{action_id}/appeal", response_model=DisciplinaryActionResponse, status_code=status.HTTP_200_OK)
def submit_appeal(
    action_id: int,
    payload: DisciplinaryAppealRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Student submits an appeal against a disciplinary action."""
    return DisciplineService.submit_appeal(action_id, payload, current_user)


@router.post("/actions/{action_id}/appeal-decision", response_model=DisciplinaryActionResponse, status_code=status.HTTP_200_OK)
def decide_appeal(
    action_id: int,
    payload: DisciplinaryAppealDecisionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Review and rule on a disciplinary appeal with Maker-Checker SoD enforcement."""
    return DisciplineService.decide_appeal(action_id, payload, current_user)
