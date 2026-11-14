from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import List, Optional, Dict, Any

from backend.app.services.auth_dependencies import get_current_user
from backend.app.models.workflow_dto import (
    GrievanceCreateDTO, GrievanceResponseDTO,
    GrievanceHearingCreateDTO, GrievanceHearingResponseDTO,
    GrievanceWitnessCreateDTO, GrievanceWitnessResponseDTO,
    GrievanceATRCreateDTO, GrievanceATRResponseDTO,
    GrievanceAppealCreateDTO, GrievanceAppealReviewDTO, GrievanceAppealResponseDTO,
    NoDuesRequestCreateDTO, NoDuesClearanceSignOffDTO, NoDuesRequestResponseDTO,
    SLAEscalationTriggerDTO, SLAEscalationResponseDTO
)
from backend.app.services import workflow_service

router = APIRouter(prefix="/api/v1/workflow", tags=["Unified Workflow & Grievance Engine (M5.1)"])

# ============================================================================
# 1. GRIEVANCE & ANTI-RAGGING CELL
# ============================================================================

@router.post("/grievances", response_model=GrievanceResponseDTO, status_code=status.HTTP_201_CREATED)
def create_grievance(dto: GrievanceCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.create_grievance(dto, current_user=current_user)

@router.get("/grievances", response_model=List[GrievanceResponseDTO])
def list_grievances(
    tier: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    student_id: Optional[int] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return workflow_service.list_grievances(tier=tier, status=status, student_id=student_id)

@router.post("/grievances/hearings", response_model=GrievanceHearingResponseDTO, status_code=status.HTTP_201_CREATED)
def schedule_grievance_hearing(dto: GrievanceHearingCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.schedule_grievance_hearing(dto, conducted_by=current_user["id"])

@router.post("/grievances/witnesses", response_model=GrievanceWitnessResponseDTO, status_code=status.HTTP_201_CREATED)
def record_witness_statement(dto: GrievanceWitnessCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.record_witness_statement(dto, recorded_by=current_user["id"])

@router.post("/grievances/atr", response_model=GrievanceATRResponseDTO, status_code=status.HTTP_201_CREATED)
def submit_grievance_atr(dto: GrievanceATRCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.submit_grievance_atr(dto, authority_user_id=current_user["id"])

@router.post("/grievances/appeals", response_model=GrievanceAppealResponseDTO, status_code=status.HTTP_201_CREATED)
def appeal_grievance_verdict(dto: GrievanceAppealCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.appeal_grievance_verdict(dto, appellant_user_id=current_user["id"])

@router.post("/grievances/appeals/{appeal_id}/review", response_model=GrievanceAppealResponseDTO)
def review_grievance_appeal(appeal_id: int, dto: GrievanceAppealReviewDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.review_grievance_appeal(appeal_id, dto, reviewer_user_id=current_user["id"])

# ============================================================================
# 2. MULTI-DEPARTMENT CLEARANCE (NO DUES)
# ============================================================================

@router.post("/no-dues", response_model=NoDuesRequestResponseDTO, status_code=status.HTTP_201_CREATED)
def create_no_dues_request(dto: NoDuesRequestCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.create_no_dues_request(dto)

@router.get("/no-dues/{request_id}", response_model=NoDuesRequestResponseDTO)
def get_no_dues_request(request_id: int, current_user: dict = Depends(get_current_user)):
    return workflow_service.get_no_dues_request(request_id)

@router.get("/no-dues", response_model=List[NoDuesRequestResponseDTO])
def list_no_dues_requests(student_id: Optional[int] = Query(None), current_user: dict = Depends(get_current_user)):
    return workflow_service.list_no_dues_requests(student_id=student_id)

@router.post("/no-dues/{request_id}/clearances/{department_name}", response_model=NoDuesRequestResponseDTO)
def sign_off_no_dues_clearance(
    request_id: int,
    department_name: str,
    dto: NoDuesClearanceSignOffDTO,
    current_user: dict = Depends(get_current_user)
):
    return workflow_service.sign_off_no_dues_clearance(
        request_id=request_id,
        department_name=department_name,
        dto=dto,
        clearing_user_id=current_user["id"]
    )

# ============================================================================
# 3. SLA ESCALATIONS ENGINE
# ============================================================================

@router.post("/sla/escalations", response_model=SLAEscalationResponseDTO, status_code=status.HTTP_201_CREATED)
def trigger_sla_escalation(dto: SLAEscalationTriggerDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.trigger_sla_escalation(dto)

@router.get("/sla/escalations", response_model=List[SLAEscalationResponseDTO])
def list_sla_escalations(entity_type: Optional[str] = Query(None), current_user: dict = Depends(get_current_user)):
    return workflow_service.list_sla_escalations(entity_type=entity_type)
