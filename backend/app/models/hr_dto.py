"""Module 4.1 / Phase 16: Human Resource Management (HRM) and Employee Lifecycle Management DTOs.
Strict type validation, status enums, and request/response models.
All monetary amounts are strictly in integer paise (1 INR = 100 paise).
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# 1. EMPLOYEE PROFILES
# =============================================================================

class EmployeeProfileCreateDTO(BaseModel):
    user_id: Optional[int] = None
    staff_profile_id: Optional[int] = None
    employee_code: Optional[str] = None
    employee_number: Optional[str] = None  # alias
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = None
    official_email: Optional[str] = None  # alias
    phone: Optional[str] = None
    primary_phone: Optional[str] = None  # alias
    date_of_birth: Optional[str] = None
    gender: Optional[str] = "Other"
    department_id: Optional[int] = None
    designation_id: Optional[int] = None
    reporting_manager_id: Optional[int] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    hostel_id: Optional[int] = None
    cost_centre_id: Optional[int] = None
    employment_category: str = Field("Permanent")
    employment_status: str = Field("Active")
    probation_status: str = Field("Confirmed")
    probation_end_date: Optional[str] = None
    joining_date: str = Field(...)
    exit_date: Optional[str] = None
    work_location: Optional[str] = None
    profile_photo_url: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    address_json: Optional[str] = None
    current_address: Optional[str] = None  # alias
    qualifications_json: Optional[str] = None
    skills_json: Optional[str] = None
    pan_number: Optional[str] = None
    confirmation_date: Optional[str] = None


class EmployeeProfileUpdateDTO(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    official_email: Optional[str] = None
    phone: Optional[str] = None
    primary_phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    department_id: Optional[int] = None
    designation_id: Optional[int] = None
    reporting_manager_id: Optional[int] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    cost_centre_id: Optional[int] = None
    employment_category: Optional[str] = None
    employment_status: Optional[str] = None
    probation_status: Optional[str] = None
    probation_end_date: Optional[str] = None
    joining_date: Optional[str] = None
    exit_date: Optional[str] = None
    work_location: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    address_json: Optional[str] = None
    current_address: Optional[str] = None
    pan_number: Optional[str] = None
    confirmation_date: Optional[str] = None


# =============================================================================
# 2. RECRUITMENT & VACANCY MANAGEMENT
# =============================================================================

class JobRequisitionCreateDTO(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    department_id: int
    designation_id: Optional[int] = None
    campus_id: Optional[int] = 1
    hostel_id: Optional[int] = None
    vacancies_count: int = Field(1, ge=1)
    employment_category: str = Field("Permanent")
    employment_type: Optional[str] = None  # alias
    experience_years_min: Optional[float] = 0.0
    required_experience_years: Optional[float] = 0.0
    min_salary_paise: int = 0
    max_salary_paise: int = 0
    job_description: Optional[str] = None
    required_qualifications: Optional[str] = None
    requirements: Optional[str] = None  # alias


class JobRequisitionApprovalDTO(BaseModel):
    action: str = Field(..., description="Approve, Reject, Publish, Close, Cancel")
    notes: Optional[str] = None


class JobApplicationCreateDTO(BaseModel):
    requisition_id: int
    candidate_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=3, max_length=150)
    phone: str = Field(..., min_length=5, max_length=20)
    resume_url: Optional[str] = None
    resume_file_path: Optional[str] = None  # alias
    cover_letter: Optional[str] = None
    experience_years: Optional[float] = 0.0
    total_experience_years: Optional[float] = 0.0  # alias
    highest_qualification: Optional[str] = None
    source: Optional[str] = "Portal"


class JobApplicationStageUpdateDTO(BaseModel):
    stage: str = Field(..., description="Applied, Screened, Interviewing, Shortlisted, Offered, Accepted, Rejected, Withdrawn")
    rejection_reason: Optional[str] = None
    notes: Optional[str] = None


class JobApplicationOfferDTO(BaseModel):
    offered_salary_paise: int = Field(..., ge=0)
    offer_date: str = Field(...)
    joining_deadline: Optional[str] = None
    joining_target_date: Optional[str] = None  # alias
    notes: Optional[str] = None


class RecruitmentInterviewCreateDTO(BaseModel):
    application_id: int
    round_number: int = Field(1, ge=1)
    round_name: str = Field("Technical")
    interviewer_user_id: Optional[int] = None
    interviewer_name: Optional[str] = None
    scheduled_at: str = Field(...)
    location_or_link: Optional[str] = None
    mode: Optional[str] = None


class RecruitmentInterviewFeedbackDTO(BaseModel):
    status: str = Field("Completed")
    rating: Optional[int] = Field(None, ge=1, le=5)
    feedback: Optional[str] = None
    recommendation: Optional[str] = Field(None, description="Strong_Hire, Hire, Hold, Reject")


# =============================================================================
# 3. ONBOARDING & CONTRACTS
# =============================================================================

class EmployeeOnboardingCreateDTO(BaseModel):
    application_id: Optional[int] = None
    employee_profile_id: Optional[int] = None
    employee_id: Optional[int] = None  # alias
    user_id: Optional[int] = None
    candidate_name: Optional[str] = None
    official_email: Optional[str] = None
    primary_phone: Optional[str] = None
    joining_date: str = Field(...)
    department_id: Optional[int] = None
    designation_id: Optional[int] = None
    reporting_manager_id: Optional[int] = None
    checklist_template: Optional[Dict[str, Any]] = None


class EmployeeOnboardingChecklistUpdateDTO(BaseModel):
    checklist: Dict[str, Any] = Field(...)
    status: Optional[str] = None
    notes: Optional[str] = None


class EmploymentContractCreateDTO(BaseModel):
    employee_id: int
    contract_type: str = Field("Permanent")
    start_date: str = Field(...)
    end_date: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    terms_summary: Optional[str] = None  # alias
    base_salary_paise: int = Field(0, ge=0)
    contract_document_url: Optional[str] = None
    document_file_path: Optional[str] = None  # alias
    probation_period_months: Optional[int] = 0
    notice_period_days: Optional[int] = 30


class EmploymentContractRenewDTO(BaseModel):
    new_end_date: str = Field(...)
    new_base_salary_paise: Optional[int] = None
    renewal_notes: Optional[str] = None


# =============================================================================
# 4. TRANSFERS & PROMOTIONS
# =============================================================================

class EmployeeTransferCreateDTO(BaseModel):
    employee_id: int
    transfer_type: str = Field("Department")
    from_department_id: Optional[int] = None
    to_department_id: Optional[int] = None
    from_campus_id: Optional[int] = None
    to_campus_id: Optional[int] = None
    from_hostel_id: Optional[int] = None
    to_hostel_id: Optional[int] = None
    effective_date: str = Field(...)
    transfer_reason: Optional[str] = None
    reason: Optional[str] = None  # alias


class EmployeeTransferDecisionDTO(BaseModel):
    action: str = Field(...)
    approval_notes: Optional[str] = None


class EmployeePromotionCreateDTO(BaseModel):
    employee_id: int
    from_designation_id: Optional[int] = None
    previous_designation_id: Optional[int] = None  # alias
    to_designation_id: Optional[int] = None
    new_designation_id: Optional[int] = None  # alias
    effective_date: str = Field(...)
    promotion_reason: Optional[str] = None
    justification: Optional[str] = None  # alias
    performance_score: Optional[float] = None
    previous_salary_paise: Optional[int] = 0
    new_salary_paise: Optional[int] = 0


class EmployeePromotionDecisionDTO(BaseModel):
    action: str = Field(...)
    approval_notes: Optional[str] = None


# =============================================================================
# 5. DOCUMENTS & VERIFICATION
# =============================================================================

class EmployeeDocumentCreateDTO(BaseModel):
    employee_id: int
    document_category: str = Field(...)
    document_name: Optional[str] = None
    document_title: Optional[str] = None  # alias
    document_number: Optional[str] = None
    file_path: str = Field(...)
    file_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    expiry_date: Optional[str] = None


class EmployeeDocumentVerifyDTO(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected")
    rejection_reason: Optional[str] = None


# =============================================================================
# 6. TRAINING & PERFORMANCE
# =============================================================================

class TrainingProgrammeCreateDTO(BaseModel):
    title: str = Field(...)
    description: Optional[str] = None
    category: str = Field("Compliance")
    trainer_name: Optional[str] = None
    start_date: str = Field(...)
    end_date: str = Field(...)
    capacity: int = Field(30, ge=1)
    location_or_url: Optional[str] = None
    venue: Optional[str] = None  # alias
    total_hours: Optional[float] = 1.0


class TrainingEnrollParticipantDTO(BaseModel):
    programme_id: int
    employee_id: int


class TrainingAttendanceScoreDTO(BaseModel):
    attendance_status: str = Field("Attended")
    score_percentage: Optional[float] = None
    assessment_score: Optional[float] = None  # alias
    completion_status: Optional[str] = "Completed"
    passed: Optional[bool] = True
    feedback: Optional[str] = None


class PerformanceCycleCreateDTO(BaseModel):
    title: Optional[str] = None
    cycle_name: Optional[str] = None  # alias
    cycle_code: Optional[str] = None
    cycle_type: Optional[str] = "Annual"
    start_date: str = Field(...)
    end_date: str = Field(...)
    self_review_deadline: Optional[str] = None
    manager_review_deadline: Optional[str] = None


class PerformanceReviewCreateDTO(BaseModel):
    cycle_id: int
    employee_id: int
    reviewer_user_id: Optional[int] = None
    reviewer_employee_id: Optional[int] = None  # alias


class PerformanceSelfReviewDTO(BaseModel):
    self_evaluation_notes: Optional[str] = None
    self_assessment_text: Optional[str] = None  # alias
    self_rating: float = Field(..., ge=1.0, le=5.0)


class PerformanceManagerReviewDTO(BaseModel):
    manager_evaluation_notes: Optional[str] = None
    manager_assessment_text: Optional[str] = None  # alias
    manager_rating: float = Field(..., ge=1.0, le=5.0)
    strengths: Optional[str] = None
    areas_for_improvement: Optional[str] = None
    promotion_recommended: Optional[bool] = False
    salary_revision_recommended_pct: Optional[float] = 0.0


class PerformanceFinalizeDTO(BaseModel):
    final_rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    final_score: Optional[float] = None
    final_grade: Optional[str] = "A"
    hr_remarks: Optional[str] = None


# =============================================================================
# 7. EMPLOYEE RELATIONS (GRIEVANCE & DISCIPLINARY)
# =============================================================================

class EmployeeGrievanceCreateDTO(BaseModel):
    employee_id: int
    category: str = Field("Workplace")
    subject: str = Field(...)
    description: str = Field(...)
    is_confidential: bool = True


class EmployeeGrievanceInvestigateDTO(BaseModel):
    investigator_employee_id: Optional[int] = None
    assigned_investigator_user_id: Optional[int] = None  # alias
    investigation_notes: Optional[str] = None


class EmployeeGrievanceResolveDTO(BaseModel):
    resolution_summary: Optional[str] = None
    resolution_text: Optional[str] = None  # alias
    action_taken: Optional[str] = None
    satisfaction_level: Optional[str] = None


class EmployeeDisciplinaryCreateDTO(BaseModel):
    employee_id: int
    incident_date: str = Field(...)
    incident_category: Optional[str] = "Misconduct"
    violation_category: Optional[str] = None  # alias
    incident_description: Optional[str] = None
    description: Optional[str] = None  # alias
    witness_names: Optional[str] = None


class EmployeeDisciplinaryActionDTO(BaseModel):
    action_taken: str = Field(...)
    action_description: Optional[str] = None
    action_effective_date: Optional[str] = None
    suspension_days: Optional[int] = 0


# =============================================================================
# 8. EMPLOYEE SEPARATION & CLEARANCES
# =============================================================================

class EmployeeExitCreateDTO(BaseModel):
    employee_id: int
    separation_type: Optional[str] = "Resignation"
    separation_reason: Optional[str] = None
    resignation_reason: Optional[str] = None  # alias
    notice_date: Optional[str] = None
    resignation_date: Optional[str] = None  # alias
    requested_last_working_day: Optional[str] = None
    proposed_last_working_day: Optional[str] = None  # alias


class EmployeeExitClearanceUpdateDTO(BaseModel):
    department_scope: Optional[str] = None
    department_type: Optional[str] = None  # alias
    clearance_status: Optional[str] = "Cleared"
    status: Optional[str] = None  # alias
    dues_payable_paise: Optional[int] = 0
    assets_pending_return: Optional[str] = None
    remarks: Optional[str] = None
    dues_or_assets_recovered_notes: Optional[str] = None  # alias


class EmployeeExitFinalizeDTO(BaseModel):
    final_last_working_day: Optional[str] = None
    actual_exit_date: Optional[str] = None  # alias
    gratuity_payable_paise: Optional[int] = 0
    leave_encashment_paise: Optional[int] = 0
    final_settlement_net_paise: Optional[int] = 0
    service_certificate_issued: Optional[bool] = True
    relieving_letter_issued: Optional[bool] = True
    is_eligible_for_rehire: Optional[bool] = True
    final_remarks: Optional[str] = None


# =============================================================================
# 9. EMPLOYEE SELF-SERVICE & ANALYTICS
# =============================================================================

class EmployeeSelfServiceUpdateDTO(BaseModel):
    email: Optional[str] = None
    personal_email: Optional[str] = None
    phone: Optional[str] = None
    primary_phone: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    current_address: Optional[str] = None
    pan_number: Optional[str] = None


class HRMetricsDTO(BaseModel):
    total_employees: int
    active_employees: int
    on_probation: int
    contractual: int
    permanent: int
    open_requisitions: int
    open_applications: int
    active_grievances: int
    pending_exits: int
    department_distribution: Dict[str, int]
    gender_distribution: Dict[str, int]
