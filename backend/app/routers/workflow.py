from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import List, Optional, Dict, Any

from backend.app.services.auth_dependencies import get_current_user
from backend.app.models.workflow_dto import (
    GrievanceCreateDTO, GrievanceResponseDTO,
    GrievanceHearingCreateDTO, GrievanceHearingResponseDTO,
    GrievanceWitnessCreateDTO, GrievanceWitnessResponseDTO,
    GrievanceATRCreateDTO, GrievanceATRUpdateDTO, GrievanceATRConcludeDTO, GrievanceATRResponseDTO,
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
    return workflow_service.record_witness_statement(dto, recorded_by=current_user["id"], current_user=current_user)

@router.get("/grievances/{grievance_id}/witnesses", response_model=List[GrievanceWitnessResponseDTO])
def list_witness_statements(grievance_id: int, current_user: dict = Depends(get_current_user)):
    return workflow_service.list_witness_statements(grievance_id)

@router.post("/grievances/atr", response_model=GrievanceATRResponseDTO, status_code=status.HTTP_201_CREATED)
def submit_grievance_atr(dto: GrievanceATRCreateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.submit_grievance_atr(dto, authority_user_id=current_user["id"], current_user=current_user)

@router.get("/grievances/{grievance_id}/atr", response_model=List[GrievanceATRResponseDTO])
def list_grievance_atrs(grievance_id: int, current_user: dict = Depends(get_current_user)):
    return workflow_service.list_grievance_atrs(grievance_id)

@router.put("/grievances/atr/{atr_id}", response_model=GrievanceATRResponseDTO)
def update_grievance_atr(atr_id: int, dto: GrievanceATRUpdateDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.update_grievance_atr(atr_id, dto, editor_user_id=current_user["id"], current_user=current_user)

@router.post("/grievances/{grievance_id}/atr/conclude", response_model=GrievanceATRResponseDTO)
def conclude_grievance_atr(grievance_id: int, dto: GrievanceATRConcludeDTO, current_user: dict = Depends(get_current_user)):
    return workflow_service.conclude_grievance_atr(grievance_id, dto, officer_user_id=current_user["id"], current_user=current_user)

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


# ============================================================================
# 4. PHASE 37: UNIVERSAL WORKFLOW, APPROVAL & DELEGATION ENGINE ROUTER
# ============================================================================

from backend.app.models.workflow_dto import (
    WorkflowDefinitionCreateDTO,
    WorkflowDefinitionUpdateDTO,
    WorkflowTemplateCreateDTO,
    WorkflowInitiateDTO,
    WorkflowApprovalDecisionDTO,
    WorkflowResubmitDTO,
    WorkflowDelegationCreateDTO,
    WorkflowReassignmentDTO,
    ApprovalAuthorityRuleDTO
)
from backend.app.services.workflow_service import UniversalWorkflowEngine

@router.get("/definitions")
def list_workflow_definitions(
    source_module: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.list_workflow_definitions(source_module, category, is_active)

@router.post("/definitions", status_code=status.HTTP_201_CREATED)
def create_workflow_definition(
    dto: WorkflowDefinitionCreateDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.create_workflow_definition(dto, current_user)

@router.get("/definitions/{wf_identifier}")
def get_workflow_definition(
    wf_identifier: str,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.get_workflow_definition(wf_identifier)

@router.put("/definitions/{workflow_id}")
def update_workflow_definition(
    workflow_id: int,
    dto: WorkflowDefinitionUpdateDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.update_workflow_definition(workflow_id, dto, current_user)

@router.get("/definitions/{workflow_id}/versions")
def get_workflow_versions(
    workflow_id: int,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.get_workflow_versions(workflow_id)

@router.get("/templates")
def list_workflow_templates(
    source_module: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.list_workflow_templates(source_module)

@router.post("/templates", status_code=status.HTTP_201_CREATED)
def create_workflow_template(
    dto: WorkflowTemplateCreateDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.create_workflow_template(dto, current_user)

@router.post("/instances", status_code=status.HTTP_201_CREATED)
def initiate_workflow_instance(
    dto: WorkflowInitiateDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.initiate_workflow(dto, current_user)

@router.get("/instances/{instance_identifier}")
def get_workflow_instance(
    instance_identifier: str,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.get_workflow_instance(instance_identifier)

@router.post("/instances/{instance_id}/decide")
def submit_approval_decision(
    instance_id: int,
    dto: WorkflowApprovalDecisionDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.submit_approval_decision(instance_id, dto, current_user)

@router.post("/instances/{instance_id}/resubmit")
def resubmit_workflow(
    instance_id: int,
    dto: WorkflowResubmitDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.resubmit_workflow(instance_id, dto, current_user)

@router.get("/inbox")
def get_user_inbox(
    status_filter: str = Query("Pending"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user.get("user_id") or current_user.get("id") or 1
    return UniversalWorkflowEngine.get_user_inbox(user_id, status_filter, page, limit)

@router.get("/delegations")
def list_delegations(
    user_id: Optional[int] = Query(None),
    active_only: bool = Query(True),
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.list_delegations(user_id, active_only)

@router.post("/delegations", status_code=status.HTTP_201_CREATED)
def create_delegation(
    dto: WorkflowDelegationCreateDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.create_delegation(dto, current_user)

@router.delete("/delegations/{delegation_id}")
def revoke_delegation(
    delegation_id: int,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.revoke_delegation(delegation_id, current_user)

@router.post("/assignments/{assignment_id}/reassign")
def reassign_approval(
    assignment_id: int,
    dto: WorkflowReassignmentDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.reassign_approval(assignment_id, dto, current_user)

@router.get("/authority-matrix")
def list_authority_matrix(
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.list_authority_matrix()

@router.post("/authority-matrix", status_code=status.HTTP_201_CREATED)
def create_authority_rule(
    dto: ApprovalAuthorityRuleDTO,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.create_authority_rule(dto, current_user)

@router.get("/maker-checker")
def list_maker_checker_policies(
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.list_maker_checker_policies()

@router.get("/dashboard/metrics")
def get_workflow_dashboard_metrics(
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.get_dashboard_metrics()

@router.get("/reports/{report_type}")
def generate_workflow_report(
    report_type: str,
    current_user: dict = Depends(get_current_user)
):
    return UniversalWorkflowEngine.generate_report(report_type)
