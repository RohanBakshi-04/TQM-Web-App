"""Module 4.1 / Phase 16: FastAPI Router for Human Resource & Employee Lifecycle Management.
Endpoints: /api/v1/hr
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import PlainTextResponse

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.hr_service import HRManagementService
from backend.app.models.hr_dto import (
    EmployeeProfileCreateDTO, EmployeeProfileUpdateDTO,
    JobRequisitionCreateDTO, JobRequisitionApprovalDTO,
    JobApplicationCreateDTO, JobApplicationStageUpdateDTO, JobApplicationOfferDTO,
    RecruitmentInterviewCreateDTO, RecruitmentInterviewFeedbackDTO,
    EmployeeOnboardingCreateDTO, EmployeeOnboardingChecklistUpdateDTO,
    EmploymentContractCreateDTO, EmploymentContractRenewDTO,
    EmployeeTransferCreateDTO, EmployeeTransferDecisionDTO,
    EmployeePromotionCreateDTO, EmployeePromotionDecisionDTO,
    EmployeeDocumentCreateDTO, EmployeeDocumentVerifyDTO,
    TrainingProgrammeCreateDTO, TrainingEnrollParticipantDTO, TrainingAttendanceScoreDTO,
    PerformanceCycleCreateDTO, PerformanceReviewCreateDTO,
    PerformanceSelfReviewDTO, PerformanceManagerReviewDTO, PerformanceFinalizeDTO,
    EmployeeGrievanceCreateDTO, EmployeeGrievanceInvestigateDTO, EmployeeGrievanceResolveDTO,
    EmployeeDisciplinaryCreateDTO, EmployeeDisciplinaryActionDTO,
    EmployeeExitCreateDTO, EmployeeExitClearanceUpdateDTO, EmployeeExitFinalizeDTO,
    EmployeeSelfServiceUpdateDTO, HRMetricsDTO
)

router = APIRouter(prefix="/api/v1/hr", tags=["Human Resources & Employee Lifecycle"])


# =============================================================================
# 1. EMPLOYEE PROFILES & MASTER REGISTER
# =============================================================================

@router.get("/metrics/dashboard", response_model=Dict[str, Any])
def get_hr_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager", "hr"))
):
    return HRManagementService.get_hr_dashboard_metrics()


@router.get("/employees", response_model=Dict[str, Any])
def list_employees(
    search: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    designation_id: Optional[int] = Query(None),
    employment_status: Optional[str] = Query(None),
    employment_category: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager", "hr"))
):
    return HRManagementService.list_employee_profiles(
        search=search, department_id=department_id, designation_id=designation_id,
        employment_status=employment_status, employment_category=employment_category,
        page=page, limit=limit
    )


@router.post("/employees", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeProfileCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.create_employee_profile(payload, actor_user_id=current_user["id"])


@router.get("/employees/export/master-register", response_class=PlainTextResponse)
def export_master_register_csv(
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "hr"))
):
    csv_content = HRManagementService.export_master_register_csv()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=employee_master_register.csv"}
    )


@router.get("/employees/me", response_model=Optional[Dict[str, Any]])
def get_my_employee_profile(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return HRManagementService.get_employee_by_user_id(current_user["id"])


@router.put("/employees/me", response_model=Dict[str, Any])
def update_my_employee_profile(
    payload: EmployeeSelfServiceUpdateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return HRManagementService.update_self_service_profile(current_user["id"], payload)


@router.get("/employees/{employee_id}", response_model=Dict[str, Any])
def get_employee(
    employee_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "accountant", "warden", "manager", "hr"))
):
    return HRManagementService.get_employee_profile(employee_id)


@router.put("/employees/{employee_id}", response_model=Dict[str, Any])
def update_employee(
    employee_id: int,
    payload: EmployeeProfileUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.update_employee_profile(employee_id, payload, actor_user_id=current_user["id"])


@router.get("/employees/{employee_id}/service-record", response_model=Dict[str, Any])
def get_employee_service_record(
    employee_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.get_employee_service_record(employee_id)


# =============================================================================
# 2. RECRUITMENT & VACANCY MANAGEMENT
# =============================================================================

@router.get("/recruitment/requisitions", response_model=List[Dict[str, Any]])
def list_job_requisitions(
    department_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "warden", "manager", "hr"))
):
    return HRManagementService.list_job_requisitions(department_id=department_id, status=status)


@router.post("/recruitment/requisitions", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_job_requisition(
    payload: JobRequisitionCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "warden", "manager", "hr"))
):
    return HRManagementService.create_job_requisition(payload, actor_user_id=current_user["id"])


@router.get("/recruitment/requisitions/{requisition_id}", response_model=Dict[str, Any])
def get_job_requisition(
    requisition_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "warden", "manager", "hr"))
):
    return HRManagementService.get_job_requisition(requisition_id)


@router.post("/recruitment/requisitions/{requisition_id}/decision", response_model=Dict[str, Any])
def decide_job_requisition(
    requisition_id: int,
    payload: JobRequisitionApprovalDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.decide_job_requisition(requisition_id, payload.action, actor_user_id=current_user["id"], notes=payload.notes)


@router.get("/recruitment/applications", response_model=List[Dict[str, Any]])
def list_job_applications(
    requisition_id: Optional[int] = Query(None),
    stage: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "warden", "manager", "hr"))
):
    return HRManagementService.list_job_applications(requisition_id=requisition_id, stage=stage)


@router.post("/recruitment/applications", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_job_application(
    payload: JobApplicationCreateDTO
):
    return HRManagementService.create_job_application(payload)


@router.get("/recruitment/applications/{application_id}", response_model=Dict[str, Any])
def get_job_application(
    application_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "warden", "manager", "hr"))
):
    return HRManagementService.get_job_application(application_id)


@router.put("/recruitment/applications/{application_id}/stage", response_model=Dict[str, Any])
def update_application_stage(
    application_id: int,
    payload: JobApplicationStageUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.update_application_stage(
        application_id, payload.stage, actor_user_id=current_user["id"],
        rejection_reason=payload.rejection_reason, notes=payload.notes
    )


@router.post("/recruitment/applications/{application_id}/offer", response_model=Dict[str, Any])
def issue_job_offer(
    application_id: int,
    payload: JobApplicationOfferDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.issue_job_offer(application_id, payload, actor_user_id=current_user["id"])


@router.post("/recruitment/interviews", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: RecruitmentInterviewCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.schedule_interview(payload, actor_user_id=current_user["id"])


@router.get("/recruitment/interviews", response_model=List[Dict[str, Any]])
def list_interviews(
    application_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_interviews(application_id=application_id)


@router.put("/recruitment/interviews/{interview_id}/feedback", response_model=Dict[str, Any])
def record_interview_feedback(
    interview_id: int,
    payload: RecruitmentInterviewFeedbackDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.record_interview_feedback(interview_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 3. ONBOARDING & CONTRACTS
# =============================================================================

@router.get("/onboardings", response_model=List[Dict[str, Any]])
def list_onboardings(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.list_onboardings(status=status)


@router.post("/onboardings", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_onboarding(
    payload: EmployeeOnboardingCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.create_onboarding(payload, actor_user_id=current_user["id"])


@router.get("/onboardings/{onboarding_id}", response_model=Dict[str, Any])
def get_onboarding(
    onboarding_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.get_onboarding(onboarding_id)


@router.put("/onboardings/{onboarding_id}/checklist", response_model=Dict[str, Any])
def update_onboarding_checklist(
    onboarding_id: int,
    payload: EmployeeOnboardingChecklistUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.update_onboarding_checklist(
        onboarding_id, checklist=payload.checklist, status=payload.status,
        notes=payload.notes, actor_user_id=current_user["id"]
    )


@router.post("/onboardings/{onboarding_id}/complete", response_model=Dict[str, Any])
def complete_onboarding(
    onboarding_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.complete_onboarding(onboarding_id, actor_user_id=current_user["id"])


@router.get("/contracts", response_model=List[Dict[str, Any]])
def list_contracts(
    employee_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.list_contracts(employee_id=employee_id, status=status)


@router.post("/contracts", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_employment_contract(
    payload: EmploymentContractCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.create_employment_contract(payload, actor_user_id=current_user["id"])


@router.get("/contracts/expiring", response_model=List[Dict[str, Any]])
def get_expiring_contracts(
    days_ahead: int = Query(60, ge=1, le=365),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.get_expiring_contracts(days_ahead=days_ahead)


@router.get("/contracts/{contract_id}", response_model=Dict[str, Any])
def get_contract(
    contract_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.get_contract(contract_id)


@router.post("/contracts/{contract_id}/renew", response_model=Dict[str, Any])
def renew_contract(
    contract_id: int,
    payload: EmploymentContractRenewDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.renew_contract(contract_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 4. TRANSFERS & PROMOTIONS
# =============================================================================

@router.get("/transfers", response_model=List[Dict[str, Any]])
def list_transfers(
    employee_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_transfers(employee_id=employee_id, status=status)


@router.post("/transfers", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_transfer(
    payload: EmployeeTransferCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.create_transfer(payload, actor_user_id=current_user["id"])


@router.get("/transfers/{transfer_id}", response_model=Dict[str, Any])
def get_transfer(
    transfer_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.get_transfer(transfer_id)


@router.post("/transfers/{transfer_id}/decision", response_model=Dict[str, Any])
def decide_transfer(
    transfer_id: int,
    payload: EmployeeTransferDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.decide_transfer(transfer_id, payload, actor_user_id=current_user["id"])


@router.get("/promotions", response_model=List[Dict[str, Any]])
def list_promotions(
    employee_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_promotions(employee_id=employee_id, status=status)


@router.post("/promotions", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_promotion(
    payload: EmployeePromotionCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.create_promotion(payload, actor_user_id=current_user["id"])


@router.get("/promotions/{promotion_id}", response_model=Dict[str, Any])
def get_promotion(
    promotion_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.get_promotion(promotion_id)


@router.post("/promotions/{promotion_id}/decision", response_model=Dict[str, Any])
def decide_promotion(
    promotion_id: int,
    payload: EmployeePromotionDecisionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.decide_promotion(promotion_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 5. DOCUMENTS & VERIFICATION
# =============================================================================

@router.get("/documents", response_model=List[Dict[str, Any]])
def list_employee_documents(
    employee_id: int = Query(...),
    category: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_employee_documents(employee_id=employee_id, category=category)


@router.post("/documents", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def upload_employee_document(
    payload: EmployeeDocumentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.upload_employee_document(payload, actor_user_id=current_user["id"])


@router.put("/documents/{document_id}/verify", response_model=Dict[str, Any])
def verify_employee_document(
    document_id: int,
    payload: EmployeeDocumentVerifyDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.verify_employee_document(document_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 6. TRAINING & DEVELOPMENT
# =============================================================================

@router.get("/training/programmes", response_model=List[Dict[str, Any]])
def list_training_programmes(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_training_programmes(category=category, status=status)


@router.post("/training/programmes", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_training_programme(
    payload: TrainingProgrammeCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.create_training_programme(payload, actor_user_id=current_user["id"])


@router.post("/training/participants", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def enroll_training_participant(
    payload: TrainingEnrollParticipantDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.enroll_training_participant(payload, actor_user_id=current_user["id"])


@router.get("/training/programmes/{programme_id}/participants", response_model=List[Dict[str, Any]])
def list_training_participants(
    programme_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_training_participants(programme_id=programme_id)


@router.put("/training/participants/{participant_id}/score", response_model=Dict[str, Any])
def record_training_score(
    participant_id: int,
    payload: TrainingAttendanceScoreDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.record_training_completion(participant_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 7. PERFORMANCE MANAGEMENT
# =============================================================================

@router.get("/performance/cycles", response_model=List[Dict[str, Any]])
def list_performance_cycles(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_performance_cycles(status=status)


@router.post("/performance/cycles", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_performance_cycle(
    payload: PerformanceCycleCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.create_performance_cycle(payload, actor_user_id=current_user["id"])


@router.get("/performance/reviews", response_model=List[Dict[str, Any]])
def list_performance_reviews(
    cycle_id: Optional[int] = Query(None),
    employee_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_performance_reviews(cycle_id=cycle_id, employee_id=employee_id)


@router.post("/performance/reviews", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_performance_review(
    payload: PerformanceReviewCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.create_performance_review(payload, actor_user_id=current_user["id"])


@router.get("/performance/reviews/{review_id}", response_model=Dict[str, Any])
def get_performance_review(
    review_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.get_performance_review(review_id)


@router.put("/performance/reviews/{review_id}/self-review", response_model=Dict[str, Any])
def submit_self_review(
    review_id: int,
    payload: PerformanceSelfReviewDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return HRManagementService.submit_self_review(review_id, payload, user_id=current_user["id"])


@router.put("/performance/reviews/{review_id}/manager-review", response_model=Dict[str, Any])
def submit_manager_review(
    review_id: int,
    payload: PerformanceManagerReviewDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.submit_manager_review(review_id, payload, user_id=current_user["id"])


@router.put("/performance/reviews/{review_id}/finalize", response_model=Dict[str, Any])
def finalize_performance_review(
    review_id: int,
    payload: PerformanceFinalizeDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.finalize_performance_review(review_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 8. EMPLOYEE RELATIONS (GRIEVANCES & DISCIPLINARY)
# =============================================================================

@router.get("/grievances", response_model=List[Dict[str, Any]])
def list_grievances(
    employee_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_grievances(employee_id=employee_id, status=status)


@router.post("/grievances", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_grievance(
    payload: EmployeeGrievanceCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return HRManagementService.create_grievance(payload, actor_user_id=current_user["id"])


@router.get("/grievances/{grievance_id}", response_model=Dict[str, Any])
def get_grievance(
    grievance_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.get_grievance(grievance_id)


@router.put("/grievances/{grievance_id}/investigate", response_model=Dict[str, Any])
def investigate_grievance(
    grievance_id: int,
    payload: EmployeeGrievanceInvestigateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.investigate_grievance(grievance_id, payload, actor_user_id=current_user["id"])


@router.put("/grievances/{grievance_id}/resolve", response_model=Dict[str, Any])
def resolve_grievance(
    grievance_id: int,
    payload: EmployeeGrievanceResolveDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.resolve_grievance(grievance_id, payload, actor_user_id=current_user["id"])


@router.get("/disciplinary", response_model=List[Dict[str, Any]])
def list_disciplinary_records(
    employee_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.list_disciplinary_records(employee_id=employee_id, status=status)


@router.post("/disciplinary", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_disciplinary_record(
    payload: EmployeeDisciplinaryCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden"))
):
    return HRManagementService.create_disciplinary_record(payload, actor_user_id=current_user["id"])


@router.get("/disciplinary/{record_id}", response_model=Dict[str, Any])
def get_disciplinary_record(
    record_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.get_disciplinary_record(record_id)


@router.put("/disciplinary/{record_id}/action", response_model=Dict[str, Any])
def take_disciplinary_action(
    record_id: int,
    payload: EmployeeDisciplinaryActionDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.take_disciplinary_action(record_id, payload, actor_user_id=current_user["id"])


# =============================================================================
# 9. EMPLOYEE SEPARATION & CLEARANCES
# =============================================================================

@router.get("/exits", response_model=List[Dict[str, Any]])
def list_employee_exits(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.list_employee_exits(status=status)


@router.post("/exits", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def initiate_employee_exit(
    payload: EmployeeExitCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.initiate_employee_exit(payload, actor_user_id=current_user["id"])


@router.get("/exits/{exit_id}", response_model=Dict[str, Any])
def get_employee_exit(
    exit_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.get_employee_exit(exit_id)


@router.put("/exits/clearances/{clearance_id}", response_model=Dict[str, Any])
def update_exit_clearance(
    clearance_id: int,
    payload: EmployeeExitClearanceUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr", "warden", "manager"))
):
    return HRManagementService.update_exit_clearance(clearance_id, payload, actor_user_id=current_user["id"])


@router.post("/exits/{exit_id}/finalize", response_model=Dict[str, Any])
def finalize_employee_exit(
    exit_id: int,
    payload: EmployeeExitFinalizeDTO,
    current_user: Dict[str, Any] = Depends(require_roles("superadmin", "admin", "hr"))
):
    return HRManagementService.finalize_employee_exit(exit_id, payload, actor_user_id=current_user["id"])
