"""Warden Operations and Command Center API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.warden_dto import (
    WardenDashboardOverview,
    WardenShiftHandoverCreate,
    WardenShiftHandoverAckRequest,
    WardenShiftHandoverResponse,
    RoomInspectionCreate,
    RoomInspectionResponse,
    ParentAlertTriggerRequest,
    ParentAlertTriggerResponse
)
from backend.app.services.warden_service import WardenService
from backend.app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/api/v1/wardens", tags=["Warden Operations"])


@router.get("/dashboard", response_model=WardenDashboardOverview, status_code=status.HTTP_200_OK)
def get_warden_dashboard(
    hostel_id: Optional[int] = Query(None, gt=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve operational metrics for the warden command center."""
    return WardenService.get_dashboard_overview(hostel_id, current_user)


@router.post("/shift-handovers", response_model=WardenShiftHandoverResponse, status_code=status.HTTP_201_CREATED)
def create_shift_handover(
    payload: WardenShiftHandoverCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a formal shift handover to oncoming warden."""
    return WardenService.create_shift_handover(payload, current_user)


@router.post("/shift-handovers/{handover_id}/ack", response_model=WardenShiftHandoverResponse, status_code=status.HTTP_200_OK)
def acknowledge_shift_handover(
    handover_id: int,
    payload: WardenShiftHandoverAckRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Peer warden assumes responsibility and acknowledges shift handover."""
    return WardenService.acknowledge_shift_handover(handover_id, payload, current_user)


@router.get("/shift-handovers", response_model=List[WardenShiftHandoverResponse], status_code=status.HTTP_200_OK)
def list_shift_handovers(
    hostel_id: Optional[int] = Query(None, gt=0),
    shift_date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Query shift handovers with optional filters."""
    filters = {
        "hostel_id": hostel_id,
        "shift_date": shift_date,
        "status": status,
        "limit": limit,
        "offset": offset
    }
    return WardenService.get_shift_handovers(filters, current_user)


@router.post("/room-inspections", response_model=RoomInspectionResponse, status_code=status.HTTP_201_CREATED)
def record_room_inspection(
    payload: RoomInspectionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record physical room inspection results, cleanliness ratings and contraband detection."""
    return WardenService.record_room_inspection(payload, current_user)


@router.get("/room-inspections", response_model=List[RoomInspectionResponse], status_code=status.HTTP_200_OK)
def list_room_inspections(
    hostel_id: Optional[int] = Query(None, gt=0),
    room_id: Optional[int] = Query(None, gt=0),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List room inspection reports."""
    filters = {
        "hostel_id": hostel_id,
        "room_id": room_id,
        "status": status,
        "limit": limit,
        "offset": offset
    }
    return WardenService.get_room_inspections(filters, current_user)


@router.post("/trigger-parent-alerts", response_model=ParentAlertTriggerResponse, status_code=status.HTTP_200_OK)
def trigger_parent_alerts(
    payload: ParentAlertTriggerRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Trigger automated notifications/SMS alerts to parents of unexcused absentees."""
    return WardenService.trigger_parent_alerts(payload, current_user)
