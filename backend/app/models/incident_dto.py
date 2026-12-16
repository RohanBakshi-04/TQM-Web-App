"""Pydantic Data Transfer Objects for Security Incident, Investigation & Risk Management Module.

Milestone: Module 4.19 — Security Incident, Investigation & Risk Management (Phase 34)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Incident Governance, Confidential Case Segregation & End-to-End Chain of Custody
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date


class IncidentReportCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, description="Brief title of incident")
    incident_category: str = Field(..., description="Category code or name (e.g. SEC-THEFT, OPS-FIRE-SMOKE)")
    incident_type: Optional[str] = Field("Security", description="Security, Hostel_Operational, Student_Welfare, Emergency")
    description: str = Field(..., min_length=5, description="Factual narrative of observed incident")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID if occurring on hostel grounds")
    specific_location: str = Field(..., min_length=2, description="Specific location (e.g. Block A 2nd Floor Corridor)")
    incident_time: datetime = Field(..., description="Observed timestamp of occurrence")
    severity: Optional[str] = Field("Moderate", description="Informational, Low, Moderate, High, Critical")
    risk_classification: Optional[str] = Field("Security_Risk", description="Risk type")
    immediate_safety_concerns: Optional[str] = Field(None, description="Immediate safety hazards or medical needs")
    is_confidential: Optional[bool] = Field(False, description="Flag for sensitive welfare/harassment allegations")
    anonymous_reporting: Optional[bool] = Field(False, description="Whether reporter requests anonymity")
    involved_persons: Optional[List[Dict[str, Any]]] = Field(None, description="List of involved persons if known")
    related_incident_id: Optional[int] = Field(None, description="Parent or related prior incident ID")


class IncidentTriageRequest(BaseModel):
    severity: str = Field(..., description="Informational, Low, Moderate, High, Critical")
    risk_classification: str = Field(..., description="Validated risk category")
    department_id: Optional[int] = Field(None, description="Referred department ID")
    initial_review_notes: Optional[str] = Field(None, description="Triage assessment notes")


class IncidentAssignRequest(BaseModel):
    lead_investigator_id: int = Field(..., description="User ID of assigned lead investigator")
    secondary_investigator_id: Optional[int] = Field(None, description="User ID of secondary investigator")
    deadline_date: date = Field(..., description="Investigation completion target date")
    objectives: Optional[str] = Field(None, description="Scope and specific investigation objectives")
    assignment_reason: Optional[str] = Field(None, description="Reason for investigator selection")


class IncidentStatusUpdateRequest(BaseModel):
    to_status: str = Field(..., description="Target status in incident lifecycle")
    reason: str = Field(..., min_length=3, description="Operational justification for transition")
    supporting_ref: Optional[str] = Field(None, description="Evidence or report reference")


class InvestigationNoteCreate(BaseModel):
    note_type: Optional[str] = Field("Observation", description="Observation, Interview_Note, Evidence_Note, Hypothesis, Supervisory_Remark")
    content: str = Field(..., min_length=3, description="Detailed investigator note")
    is_confidential: Optional[bool] = Field(False, description="Restrict note visibility")


class InvestigationFindingsSubmit(BaseModel):
    formal_findings: str = Field(..., min_length=10, description="Reconstructed factual findings")
    recommendations: str = Field(..., min_length=10, description="Preventive recommendations and disciplinary advice")
    stage: Optional[int] = Field(6, description="Investigation stage (6 = Findings Prepared)")


class InvestigationReviewDecision(BaseModel):
    review_decision: str = Field(..., description="Approved, Revisions_Required, Escalated")
    review_notes: Optional[str] = Field(None, description="Review remarks from supervisory authority")


class IncidentEvidenceCreate(BaseModel):
    evidence_category: str = Field(..., description="Photograph, Video, CCTV_Footage, Access_Log, QR_Verification_Log, Document, Witness_Statement_Doc, Inspection_Report, Medical_Report, Other")
    title: str = Field(..., min_length=3, description="Label for evidence item")
    description: Optional[str] = Field(None, description="Contextual details")
    source: str = Field(..., description="Hardware or human source of evidence")
    storage_path: Optional[str] = Field(None, description="File storage path or reference")
    file_sha256: str = Field(..., min_length=64, max_length=64, description="Cryptographic SHA-256 digest")
    file_size_bytes: Optional[int] = Field(0, description="Byte size")
    access_classification: Optional[str] = Field("Internal", description="Public, Internal, Confidential, Restricted_Legal")
    investigation_id: Optional[int] = Field(None, description="Linked investigation ID")


class EvidenceCustodyTransferRequest(BaseModel):
    transferred_to_user_id: int = Field(..., description="User ID of new evidence custodian")
    purpose_of_transfer: str = Field(..., min_length=3, description="Operational justification for handover")
    integrity_verified: Optional[bool] = Field(True, description="Whether hash check was verified upon receipt")
    remarks: Optional[str] = Field(None, description="Handover inspection remarks")


class WitnessStatementCreate(BaseModel):
    witness_type: str = Field(..., description="Student, Employee, Visitor, Security_Guard, External")
    witness_user_id: Optional[int] = Field(None, description="User ID if registered institutional member")
    witness_name: str = Field(..., min_length=2, description="Name of witness")
    witness_contact: Optional[str] = Field(None, description="Phone or email")
    statement_content: str = Field(..., min_length=10, description="Transcribed witness statement")
    confidentiality_level: Optional[str] = Field("Standard", description="Standard, Protected_Identity, Anonymous")
    investigation_id: Optional[int] = Field(None, description="Linked investigation ID")


class WitnessStatementCorrectRequest(BaseModel):
    corrected_content: str = Field(..., min_length=10, description="Revised statement content")
    correction_reason: str = Field(..., min_length=3, description="Justification for amendment")


class CorrelateEventRequest(BaseModel):
    source_module: str = Field(..., description="CCTV, Access_Control, Visitor_Pass, Student_Outpass, Biometric, Maintenance")
    reference_table: str = Field(..., description="Table name of referenced telemetry")
    reference_id: int = Field(..., description="Primary key in referenced table")
    event_timestamp: datetime = Field(..., description="Exact timestamp of telemetry event")
    event_summary: str = Field(..., description="Brief summary of event")
    relevance_notes: Optional[str] = Field(None, description="Investigative relevance to incident")


class TimelineEventCreate(BaseModel):
    event_timestamp: datetime = Field(..., description="Timestamp of milestone")
    event_category: str = Field(..., description="Occurrence, Reported, Triage, Assignment, Evidence_Collected, Witness_Examined, Correlation_Linked, Escalation, CAPA_Issued, Resolution, Closure")
    event_title: str = Field(..., min_length=3, description="Headline of event")
    event_details: str = Field(..., min_length=5, description="Full description")
    is_verified_system_event: Optional[bool] = Field(False, description="System telemetry vs manual observation")


class RiskRegisterCreate(BaseModel):
    risk_code: str = Field(..., min_length=3, description="Unique risk code (e.g. RSK-SEC-002)")
    title: str = Field(..., min_length=3, description="Risk title")
    description: str = Field(..., min_length=10, description="Risk scenario description")
    category: str = Field(..., description="Physical_Security, Student_Safety, Infrastructure, Fire_Safety, Electrical_Safety, Operational_Continuity, Data_Security, Financial_Risk, Compliance_Risk, Reputational_Risk")
    risk_owner_id: int = Field(..., description="User ID of designated risk owner")
    likelihood: int = Field(..., ge=1, le=5, description="Likelihood score 1 to 5")
    impact: int = Field(..., ge=1, le=5, description="Impact score 1 to 5")
    existing_controls: Optional[str] = Field(None, description="Existing institutional controls")
    residual_likelihood: int = Field(..., ge=1, le=5, description="Residual likelihood 1 to 5")
    residual_impact: int = Field(..., ge=1, le=5, description="Residual impact 1 to 5")
    mitigation_plan: Optional[str] = Field(None, description="Planned risk mitigation measures")
    target_completion_date: Optional[date] = Field(None, description="Mitigation target date")
    review_frequency_days: Optional[int] = Field(90, description="Days between reviews")
    location_hostel_id: Optional[int] = Field(None, description="Hostel ID if location-specific")


class RiskAssessmentCreate(BaseModel):
    likelihood: int = Field(..., ge=1, le=5, description="Re-assessed likelihood")
    impact: int = Field(..., ge=1, le=5, description="Re-assessed impact")
    assessment_notes: str = Field(..., min_length=5, description="Justification for evaluation")
    incident_id: Optional[int] = Field(None, description="Incident triggering review if applicable")


class CapaRecordCreate(BaseModel):
    capa_type: str = Field(..., description="Corrective_Action, Preventive_Action, Both")
    root_cause_analysis: str = Field(..., min_length=10, description="Root cause identified during investigation")
    proposed_action: str = Field(..., min_length=10, description="Action to be executed")
    responsible_owner_id: int = Field(..., description="User ID responsible for implementation")
    priority: Optional[str] = Field("Medium", description="Low, Medium, High, Urgent")
    target_date: date = Field(..., description="Completion deadline")
    incident_id: Optional[int] = Field(None, description="Source incident ID if applicable")
    risk_id: Optional[int] = Field(None, description="Source risk ID if applicable")
    department_id: Optional[int] = Field(None, description="Responsible department ID")


class CapaVerificationRequest(BaseModel):
    verification_notes: str = Field(..., min_length=5, description="Independent verification findings")
    status: str = Field("Verified_Closed", description="Verified_Closed or In_Progress")
    evidence_of_completion: Optional[str] = Field(None, description="Evidence reference of physical implementation")


class IncidentEscalationRequest(BaseModel):
    escalation_level: int = Field(..., ge=1, le=3, description="1 = Supervisor, 2 = Chief Warden, 3 = Campus Director")
    escalated_to_user_id: int = Field(..., description="User ID of authority escalated to")
    escalation_reason: str = Field(..., min_length=5, description="Reason for emergency escalation or SLA breach")
    sla_breach_hours: Optional[float] = Field(0.0, description="Elapsed hours beyond SLA")


class IncidentClosureRequest(BaseModel):
    closure_notes: str = Field(..., min_length=5, description="Formal closure rationale")
    final_resolution: str = Field(..., min_length=5, description="Executive summary of resolution")


class IncidentReopenRequest(BaseModel):
    reopened_reason: str = Field(..., min_length=5, description="New evidence or rationale for reopening")
