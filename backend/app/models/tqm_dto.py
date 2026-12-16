"""Pydantic Data Transfer Objects for TQM, Quality Assurance & Continuous Improvement.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.26 — TQM, Quality Assurance & Continuous Improvement (Phase 41)
Quality Goal: Q05 - Response Time Reduction & Comprehensive Quality Governance
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# =============================================================================
# 1. QUALITY POLICIES & OBJECTIVES
# =============================================================================

class QualityPolicyCreateDTO(BaseModel):
    policy_code: str = Field(..., description="Unique policy code e.g. POL_HYGIENE_2026")
    title: str = Field(..., description="Policy title")
    scope: str = Field("Institution_Wide", description="Institution_Wide, Hostel, Department")
    department_id: Optional[int] = None
    policy_statement: str = Field(..., description="Full text policy statement")
    effective_date: str = Field(..., description="YYYY-MM-DD")
    review_cycle_months: int = Field(12, ge=1, le=36)
    version: str = Field("1.0")


class QualityPolicyResponseDTO(BaseModel):
    id: int
    policy_code: str
    title: str
    scope: str
    department_id: Optional[int]
    policy_statement: str
    effective_date: str
    review_cycle_months: int
    next_review_date: Optional[str]
    status: str
    version: str
    created_at: str


class QualityObjectiveCreateDTO(BaseModel):
    objective_code: str = Field(..., description="Unique code e.g. OBJ_Q05_SLA")
    policy_id: Optional[int] = None
    title: str = Field(..., description="Objective title")
    target_metric: str = Field(..., description="Metric description")
    target_value: float = Field(..., description="Target threshold")
    unit_of_measure: str = Field(..., description="ms, %, count, score")
    department_id: Optional[int] = None
    process_owner_id: Optional[int] = None
    measurement_frequency: str = Field("Monthly", description="Daily, Weekly, Monthly, Quarterly")


class QualityObjectiveResponseDTO(BaseModel):
    id: int
    objective_code: str
    policy_id: Optional[int]
    title: str
    target_metric: str
    target_value: float
    current_value: float
    unit_of_measure: str
    department_id: Optional[int]
    process_owner_id: Optional[int]
    measurement_frequency: str
    status: str
    created_at: str


# =============================================================================
# 2. AUDITS & INSPECTION CHECKLISTS
# =============================================================================

class AuditChecklistCreateDTO(BaseModel):
    item_number: int
    standard_reference: str
    checkpoint_description: str


class AuditChecklistUpdateDTO(BaseModel):
    compliance_status: str = Field(..., description="Pending, Compliant, Non_Compliant, Observation, Not_Applicable")
    auditor_notes: Optional[str] = None
    evidence_url: Optional[str] = None


class QualityAuditCreateDTO(BaseModel):
    audit_title: str
    audit_type: str = Field("Internal", description="Internal, Departmental, Hostel_Level, Process_Specific, Infrastructure, Service_Quality")
    scope_description: str
    lead_auditor_id: int
    department_id: Optional[int] = None
    hostel_id: Optional[int] = None
    scheduled_date: str
    checklists: List[AuditChecklistCreateDTO] = Field(default_factory=list)


class QualityAuditResponseDTO(BaseModel):
    id: int
    audit_number: str
    audit_title: str
    audit_type: str
    scope_description: str
    lead_auditor_id: int
    department_id: Optional[int]
    hostel_id: Optional[int]
    scheduled_date: str
    completed_date: Optional[str]
    status: str
    findings_summary: Optional[str]
    total_findings: int
    created_at: str
    checklists: List[Dict[str, Any]] = Field(default_factory=list)


# =============================================================================
# 3. NONCONFORMITIES & ROOT CAUSE ANALYSIS (RCA)
# =============================================================================

class NonconformityCreateDTO(BaseModel):
    source_type: str = Field("Audit", description="Audit, Inspection, Grievance, Incident, Survey, Operational")
    source_id: Optional[int] = None
    audit_id: Optional[int] = None
    department_id: Optional[int] = None
    hostel_id: Optional[int] = None
    title: str
    description: str
    severity: str = Field("Major", description="Critical, Major, Minor, Observation")
    responsible_owner_id: int
    identified_date: str
    target_resolution_date: str
    supporting_evidence: Optional[str] = None


class NonconformityResponseDTO(BaseModel):
    id: int
    nc_number: str
    source_type: str
    source_id: Optional[int]
    audit_id: Optional[int]
    department_id: Optional[int]
    hostel_id: Optional[int]
    title: str
    description: str
    severity: str
    responsible_owner_id: int
    identified_date: str
    target_resolution_date: str
    resolved_date: Optional[str]
    status: str
    supporting_evidence: Optional[str]
    created_at: str


class RootCauseAnalysisCreateDTO(BaseModel):
    nonconformity_id: int
    rca_method: str = Field("5_Whys", description="5_Whys, Fishbone_Ishikawa, Pareto, Contributing_Factor, Hybrid")
    five_whys: Optional[List[Dict[str, str]]] = Field(default_factory=list, description="List of {'why': '...', 'because': '...'}")
    fishbone_factors: Optional[Dict[str, List[str]]] = Field(default_factory=dict, description="Categories: People, Process, Equipment, Environment, Material, Management")
    contributing_factors: Optional[str] = None
    root_cause_summary: str
    supporting_evidence: Optional[str] = None


class RootCauseAnalysisResponseDTO(BaseModel):
    id: int
    nonconformity_id: int
    rca_method: str
    five_whys_json: Optional[str]
    fishbone_factors_json: Optional[str]
    contributing_factors: Optional[str]
    root_cause_summary: str
    supporting_evidence: Optional[str]
    analyst_user_id: int
    reviewed_by_user_id: Optional[int]
    created_at: str


# =============================================================================
# 4. CORRECTIVE AND PREVENTIVE ACTIONS (CAPA)
# =============================================================================

class CAPACreateDTO(BaseModel):
    nonconformity_id: int
    capa_type: str = Field("Corrective", description="Corrective, Preventive, Both")
    action_plan: str
    responsible_owner_id: int
    target_completion_date: str
    effectiveness_criteria: Optional[str] = None


class CAPAVerificationDTO(BaseModel):
    effectiveness_outcome: str = Field(..., description="Effective, Partially_Effective, Ineffective")
    notes: Optional[str] = None


class CAPAResponseDTO(BaseModel):
    id: int
    capa_number: str
    nonconformity_id: int
    capa_type: str
    action_plan: str
    responsible_owner_id: int
    target_completion_date: str
    actual_completion_date: Optional[str]
    linked_task_id: Optional[int]
    linked_workflow_instance_id: Optional[int]
    implementation_evidence: Optional[str]
    status: str
    effectiveness_criteria: Optional[str]
    effectiveness_verified_by: Optional[int]
    effectiveness_outcome: Optional[str]
    created_at: str


# =============================================================================
# 5. CONTINUOUS IMPROVEMENT & KAIZEN (PDCA)
# =============================================================================

class ContinuousImprovementCreateDTO(BaseModel):
    title: str
    category: str = Field("Kaizen", description="Kaizen, Quality_Circle, Student_Suggestion, Employee_Suggestion, Process_Optimization")
    department_id: Optional[int] = None
    hostel_id: Optional[int] = None
    problem_statement: str
    proposed_solution: str
    implementation_plan: Optional[str] = None
    responsible_owner_id: Optional[int] = None
    baseline_metrics: Optional[str] = None


class PDCAUpdateDTO(BaseModel):
    pdca_stage: str = Field(..., description="Plan, Do, Check, Act, Standardized, Rejected")
    measured_outcome: Optional[str] = None
    before_after_comparison: Optional[str] = None
    supporting_evidence: Optional[str] = None


class ContinuousImprovementResponseDTO(BaseModel):
    id: int
    initiative_number: str
    title: str
    category: str
    proposer_user_id: int
    department_id: Optional[int]
    hostel_id: Optional[int]
    pdca_stage: str
    problem_statement: str
    proposed_solution: str
    implementation_plan: Optional[str]
    responsible_owner_id: Optional[int]
    baseline_metrics: Optional[str]
    measured_outcome: Optional[str]
    before_after_comparison: Optional[str]
    supporting_evidence: Optional[str]
    status: str
    created_at: str


# =============================================================================
# 6. STAKEHOLDER SATISFACTION SURVEYS & FEEDBACK
# =============================================================================

class SatisfactionSurveyCreateDTO(BaseModel):
    survey_code: str
    title: str
    target_audience: str = Field("Student", description="Student, Parent, Employee, All")
    service_category: str = Field("Overall", description="Mess_Food, Accommodation, Maintenance, Healthcare, Security, Administration, Overall")
    start_date: str
    end_date: str
    is_anonymous: bool = True
    questions: List[Dict[str, Any]] = Field(default_factory=list)


class SatisfactionResponseSubmitDTO(BaseModel):
    survey_id: int
    answers: Dict[str, Any]
    overall_rating: float = Field(..., ge=1.0, le=5.0)
    feedback_text: Optional[str] = None
    create_grievance_if_low: bool = Field(False, description="Auto-link to grievance system if score < 2.5")


class SatisfactionSurveyResponseDTO(BaseModel):
    id: int
    survey_code: str
    title: str
    target_audience: str
    service_category: str
    start_date: str
    end_date: str
    is_anonymous: bool
    status: str
    questions_json: str
    total_responses: int
    average_score: float
    created_at: str


# =============================================================================
# 7. Q05 RESPONSE-TIME METRICS & EXECUTIVE DASHBOARD
# =============================================================================

class Q05MetricResponseDTO(BaseModel):
    id: int
    metric_key: str
    metric_name: str
    measurement_definition: str
    measurement_method: str
    baseline_value_ms: float
    target_value_ms: float
    actual_measured_ms: float
    variance_pct: float
    measurement_period: str
    responsible_owner: str
    supporting_evidence: str
    last_measured_at: str


class TQMExecutiveDashboardDTO(BaseModel):
    overall_quality_score: float
    audit_completion_rate: float
    open_nonconformities_count: int
    overdue_capa_count: int
    average_student_satisfaction: float
    average_employee_satisfaction: float
    total_continuous_improvements: int
    standardized_kaizens: int
    q05_metrics_summary: List[Q05MetricResponseDTO]
    nc_by_severity: Dict[str, int]
    audits_by_status: Dict[str, int]
