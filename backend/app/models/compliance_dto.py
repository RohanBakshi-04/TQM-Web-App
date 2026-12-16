"""Pydantic DTOs for Module 4.27: Institutional Compliance, Statutory Audit & Regulatory Management
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

# ============================================================================
# 1. Compliance Framework DTOs
# ============================================================================

class ComplianceFrameworkCreateDTO(BaseModel):
    framework_code: str = Field(..., min_length=2, max_length=50, description="Unique framework identifier code")
    framework_name: str = Field(..., min_length=3, max_length=200, description="Official framework name")
    issuing_authority: str = Field(..., min_length=2, max_length=200, description="Issuing body/statutory authority")
    jurisdiction: str = Field("National", max_length=100, description="Jurisdiction (National, State, Municipal, Institutional)")
    scope: str = Field("Institution_Wide", description="Scope: Institution_Wide, Hostel, Department, Facility")
    institution_id: Optional[int] = Field(1, description="Target institution ID")
    is_mandatory: Optional[int] = Field(1, description="1 if legally mandatory, 0 if voluntary standard")
    description: Optional[str] = Field(None, description="Detailed scope and applicability notes")

class ComplianceFrameworkUpdateDTO(BaseModel):
    framework_name: Optional[str] = None
    issuing_authority: Optional[str] = None
    jurisdiction: Optional[str] = None
    scope: Optional[str] = None
    is_mandatory: Optional[int] = None
    status: Optional[str] = Field(None, description="Draft, Active, Under_Review, Superseded, Archived")
    description: Optional[str] = None

class ComplianceFrameworkResponseDTO(BaseModel):
    id: int
    framework_code: str
    framework_name: str
    issuing_authority: str
    jurisdiction: str
    scope: str
    institution_id: Optional[int]
    is_mandatory: int
    status: str
    description: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]

# ============================================================================
# 2. Compliance Category DTOs
# ============================================================================

class ComplianceCategoryResponseDTO(BaseModel):
    id: int
    category_code: str
    category_name: str
    description: Optional[str]
    applicable_department: Optional[str]
    display_order: int
    is_active: int
    created_at: Optional[str]

# ============================================================================
# 3. Compliance Requirement (Register) DTOs
# ============================================================================

class ComplianceRequirementCreateDTO(BaseModel):
    requirement_code: str = Field(..., min_length=3, max_length=50, description="Unique requirement code")
    framework_id: int = Field(..., description="Foreign key to compliance_frameworks")
    category_id: int = Field(..., description="Foreign key to compliance_categories")
    title: str = Field(..., min_length=3, max_length=250, description="Short title of obligation")
    description: str = Field(..., min_length=5, description="Full description of the requirement")
    authority_source_reference: Optional[str] = Field(None, description="Law, regulation, section, or circular reference")
    responsible_department_id: Optional[int] = Field(None, description="Accountable department ID")
    compliance_owner_id: Optional[int] = Field(None, description="User ID accountable for compliance")
    institution_id: Optional[int] = Field(1, description="Institution ID")
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    applicability_status: str = Field("Applicable", description="Applicable, Not_Applicable, Under_Review, Conditional")
    not_applicable_justification: Optional[str] = Field(None, description="Mandatory justification if Not_Applicable")
    current_status: Optional[str] = Field("Not_Assessed", description="Not_Assessed, Applicable, Not_Applicable, In_Progress, Compliant, Partially_Compliant, Non_Compliant, Under_Review, Evidence_Pending")
    risk_level: Optional[str] = Field("Medium", description="Low, Medium, High, Critical")
    effective_date: str = Field(..., description="YYYY-MM-DD effective date")
    due_date: Optional[str] = Field(None, description="YYYY-MM-DD next compliance deadline")
    review_frequency_months: Optional[int] = Field(12, description="Review cycle in months")
    evidence_requirements_summary: Optional[str] = Field(None, description="Required evidence artifacts description")
    notes_and_history: Optional[str] = None

class ComplianceRequirementUpdateDTO(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    authority_source_reference: Optional[str] = None
    responsible_department_id: Optional[int] = None
    compliance_owner_id: Optional[int] = None
    hostel_id: Optional[int] = None
    applicability_status: Optional[str] = None
    not_applicable_justification: Optional[str] = None
    current_status: Optional[str] = None
    risk_level: Optional[str] = None
    effective_date: Optional[str] = None
    due_date: Optional[str] = None
    review_frequency_months: Optional[int] = None
    last_reviewed_date: Optional[str] = None
    next_review_date: Optional[str] = None
    evidence_requirements_summary: Optional[str] = None
    notes_and_history: Optional[str] = None

class ComplianceRequirementResponseDTO(BaseModel):
    id: int
    requirement_code: str
    framework_id: int
    category_id: int
    category_name: Optional[str] = None
    framework_name: Optional[str] = None
    title: str
    description: str
    authority_source_reference: Optional[str]
    responsible_department_id: Optional[int]
    responsible_department_name: Optional[str] = None
    compliance_owner_id: Optional[int]
    compliance_owner_name: Optional[str] = None
    institution_id: Optional[int]
    campus_id: Optional[int]
    hostel_id: Optional[int]
    applicability_status: str
    not_applicable_justification: Optional[str]
    current_status: str
    risk_level: str
    effective_date: str
    due_date: Optional[str]
    review_frequency_months: int
    last_reviewed_date: Optional[str]
    next_review_date: Optional[str]
    evidence_requirements_summary: Optional[str]
    notes_and_history: Optional[str]
    evidence_count: Optional[int] = 0
    created_at: Optional[str]
    updated_at: Optional[str]

# ============================================================================
# 4. Compliance Evidence DTOs
# ============================================================================

class ComplianceEvidenceCreateDTO(BaseModel):
    requirement_id: int = Field(..., description="Target compliance requirement ID")
    evidence_type: str = Field(..., description="Policy_Document, Certificate, Inspection_Report, Audit_Report, Approval_Record, Training_Record, Maintenance_Record, Financial_Record, Safety_Record, CAPA_Evidence, Photograph_Attachment, Other")
    title: str = Field(..., min_length=3, max_length=200, description="Evidence title")
    description: Optional[str] = None
    document_id: Optional[int] = Field(None, description="Optional link to existing documents table entry")
    file_path: Optional[str] = Field(None, description="File storage path or URI")
    expiry_date: Optional[str] = Field(None, description="YYYY-MM-DD if document has expiration")
    version_number: Optional[str] = Field("1.0", description="Document revision version")
    is_confidential: Optional[int] = Field(0, description="1 if sensitive and restricted from general view")

class ComplianceEvidenceVerifyDTO(BaseModel):
    verification_status: str = Field(..., description="Verified, Rejected, Expired")
    verification_notes: Optional[str] = Field(None, description="Review remarks or rationale")

class ComplianceEvidenceResponseDTO(BaseModel):
    id: int
    evidence_code: str
    requirement_id: int
    requirement_code: Optional[str] = None
    requirement_title: Optional[str] = None
    document_id: Optional[int]
    evidence_type: str
    title: str
    description: Optional[str]
    file_path: Optional[str]
    uploaded_by_user_id: int
    uploaded_by_name: Optional[str] = None
    submission_date: str
    verification_status: str
    verified_by_user_id: Optional[int]
    verified_by_name: Optional[str] = None
    verified_at: Optional[str]
    verification_notes: Optional[str]
    expiry_date: Optional[str]
    version_number: str
    is_confidential: int
    created_at: Optional[str]

# ============================================================================
# 5. Compliance Audit DTOs
# ============================================================================

class ComplianceAuditAssessmentCreateDTO(BaseModel):
    requirement_id: int = Field(..., description="Assessed requirement ID")
    assessed_status: str = Field(..., description="Compliant, Partially_Compliant, Non_Compliant, Not_Applicable, Observation")
    finding_type: str = Field("None", description="None, Observation, Minor_Gap, Major_Noncompliance, Critical_Breach")
    finding_description: Optional[str] = None
    evidence_verified_notes: Optional[str] = None
    create_tqm_nonconformity: Optional[bool] = Field(False, description="Automatically register finding in TQM nonconformities engine")
    severity: Optional[str] = Field("Major", description="Critical, Major, Minor, Observation for TQM nonconformity")

class ComplianceAuditCreateDTO(BaseModel):
    audit_title: str = Field(..., min_length=3, max_length=200)
    audit_scope: str = Field(..., min_length=5)
    framework_id: Optional[int] = None
    tqm_audit_id: Optional[int] = Field(None, description="Optional link to parent TQM quality audit")
    lead_auditor_id: int = Field(..., description="User ID of auditor")
    department_id: Optional[int] = None
    hostel_id: Optional[int] = None
    scheduled_start_date: str = Field(..., description="YYYY-MM-DD")
    scheduled_end_date: str = Field(..., description="YYYY-MM-DD")
    findings_summary: Optional[str] = None

class ComplianceAuditUpdateDTO(BaseModel):
    audit_title: Optional[str] = None
    audit_scope: Optional[str] = None
    audit_status: Optional[str] = Field(None, description="Planned, Scheduled, In_Progress, Under_Review, Completed, Approved, Cancelled")
    overall_compliance_rating: Optional[str] = Field(None, description="Satisfactory, Needs_Improvement, Unsatisfactory, Critical_Gaps")
    actual_completion_date: Optional[str] = None
    findings_summary: Optional[str] = None

class ComplianceAuditAssessmentResponseDTO(BaseModel):
    id: int
    compliance_audit_id: int
    requirement_id: int
    requirement_code: Optional[str] = None
    requirement_title: Optional[str] = None
    assessed_status: str
    finding_type: str
    finding_description: Optional[str]
    evidence_verified_notes: Optional[str]
    linked_tqm_nonconformity_id: Optional[int]
    assessed_by_user_id: int
    assessed_at: Optional[str]

class ComplianceAuditResponseDTO(BaseModel):
    id: int
    audit_code: str
    tqm_audit_id: Optional[int]
    framework_id: Optional[int]
    framework_name: Optional[str] = None
    audit_title: str
    audit_scope: str
    lead_auditor_id: int
    lead_auditor_name: Optional[str] = None
    department_id: Optional[int]
    hostel_id: Optional[int]
    scheduled_start_date: str
    scheduled_end_date: str
    actual_completion_date: Optional[str]
    audit_status: str
    overall_compliance_rating: Optional[str]
    findings_summary: Optional[str]
    total_requirements_assessed: int
    compliant_count: int
    non_compliant_count: int
    approved_by_user_id: Optional[int]
    assessments: Optional[List[ComplianceAuditAssessmentResponseDTO]] = None
    created_at: Optional[str]

# ============================================================================
# 6. Compliance Risk DTOs
# ============================================================================

class ComplianceRiskCreateDTO(BaseModel):
    requirement_id: Optional[int] = Field(None, description="Associated requirement ID")
    risk_title: str = Field(..., min_length=3, max_length=200)
    risk_description: str = Field(..., min_length=5)
    likelihood: int = Field(..., ge=1, le=5, description="Likelihood score 1 to 5")
    impact: int = Field(..., ge=1, le=5, description="Impact score 1 to 5")
    risk_owner_id: int = Field(..., description="Accountable risk owner user ID")
    department_id: Optional[int] = None
    existing_controls: Optional[str] = None
    proposed_mitigation: Optional[str] = None
    target_mitigation_date: Optional[str] = None
    residual_likelihood: Optional[int] = Field(None, ge=1, le=5)
    residual_impact: Optional[int] = Field(None, ge=1, le=5)

class ComplianceRiskUpdateDTO(BaseModel):
    risk_title: Optional[str] = None
    risk_description: Optional[str] = None
    likelihood: Optional[int] = Field(None, ge=1, le=5)
    impact: Optional[int] = Field(None, ge=1, le=5)
    existing_controls: Optional[str] = None
    proposed_mitigation: Optional[str] = None
    target_mitigation_date: Optional[str] = None
    residual_likelihood: Optional[int] = Field(None, ge=1, le=5)
    residual_impact: Optional[int] = Field(None, ge=1, le=5)
    status: Optional[str] = Field(None, description="Open, Mitigating, Residual_Accepted, Closed")
    review_notes: Optional[str] = None

class ComplianceRiskResponseDTO(BaseModel):
    id: int
    risk_code: str
    requirement_id: Optional[int]
    requirement_code: Optional[str] = None
    requirement_title: Optional[str] = None
    risk_title: str
    risk_description: str
    likelihood: int
    impact: int
    inherent_risk_score: int
    inherent_risk_level: str
    risk_owner_id: int
    risk_owner_name: Optional[str] = None
    department_id: Optional[int]
    existing_controls: Optional[str]
    proposed_mitigation: Optional[str]
    target_mitigation_date: Optional[str]
    residual_likelihood: Optional[int]
    residual_impact: Optional[int]
    residual_risk_score: Optional[int]
    residual_risk_level: Optional[str]
    status: str
    review_history: Optional[str]
    created_at: Optional[str]

# ============================================================================
# 7. Regulatory Deadline & Renewal DTOs
# ============================================================================

class RegulatoryDeadlineCreateDTO(BaseModel):
    requirement_id: int = Field(..., description="Associated requirement ID")
    item_type: str = Field(..., description="Certificate_Expiry, License_Renewal, Safety_Inspection, Periodic_Audit, Policy_Review, Contract_Renewal, Training_Renewal, Statutory_Submission, Other")
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = None
    due_date: str = Field(..., description="YYYY-MM-DD")
    reminder_lead_days: Optional[int] = Field(30, ge=1, le=365)
    responsible_owner_id: int = Field(..., description="User ID accountable for renewal")
    department_id: Optional[int] = None
    create_task_record: Optional[bool] = Field(False, description="Automatically dispatch task in Prompt 38 task engine")

class RegulatoryDeadlineUpdateDTO(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = None
    reminder_lead_days: Optional[int] = None
    responsible_owner_id: Optional[int] = None
    status: Optional[str] = Field(None, description="Pending, In_Progress, Renewed, Overdue, Waived")
    completion_date: Optional[str] = None

class RegulatoryDeadlineResponseDTO(BaseModel):
    id: int
    deadline_code: str
    requirement_id: int
    requirement_code: Optional[str] = None
    requirement_title: Optional[str] = None
    item_type: str
    title: str
    description: Optional[str]
    due_date: str
    reminder_lead_days: int
    responsible_owner_id: int
    responsible_owner_name: Optional[str] = None
    department_id: Optional[int]
    status: str
    completion_date: Optional[str]
    linked_task_id: Optional[int]
    notification_sent: int
    escalated: int
    created_at: Optional[str]

# ============================================================================
# 8. Dashboard & Calendar DTOs
# ============================================================================

class ComplianceCalendarItemDTO(BaseModel):
    id: int
    event_type: str  # Audit, Deadline, Review, Inspection
    title: str
    date: str
    department_name: Optional[str] = None
    status: str
    reference_code: str

class DepartmentComplianceStatusDTO(BaseModel):
    department_id: int
    department_name: str
    total_requirements: int
    compliant: int
    non_compliant: int
    in_progress: int
    compliance_percentage: float

class ComplianceDashboardResponseDTO(BaseModel):
    total_applicable_requirements: int
    compliant_requirements: int
    partially_compliant_requirements: int
    non_compliant_requirements: int
    in_progress_requirements: int
    not_assessed_requirements: int
    evidence_pending_count: int
    upcoming_deadlines_count: int
    overdue_deadlines_count: int
    high_critical_risks_count: int
    open_tqm_nonconformities_count: int
    department_summary: List[DepartmentComplianceStatusDTO]
    compliance_score_percentage: float
    reporting_date: str
    data_source: str = "Hostel Management System Institutional Compliance Engine M4.27"
