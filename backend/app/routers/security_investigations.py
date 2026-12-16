"""FastAPI Router for Security Incident, Investigation & Risk Management Module.

Milestone: Module 4.19 — Security Incident, Investigation & Risk Management (Phase 34)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Incident Governance, Confidential Case Segregation & End-to-End Chain of Custody
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from typing import List, Dict, Any, Optional

from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.incident_service import IncidentService
from backend.app.models.incident_dto import (
    IncidentReportCreate,
    IncidentTriageRequest,
    IncidentAssignRequest,
    IncidentStatusUpdateRequest,
    InvestigationNoteCreate,
    InvestigationFindingsSubmit,
    InvestigationReviewDecision,
    IncidentEvidenceCreate,
    EvidenceCustodyTransferRequest,
    WitnessStatementCreate,
    WitnessStatementCorrectRequest,
    CorrelateEventRequest,
    RiskRegisterCreate,
    RiskAssessmentCreate,
    CapaRecordCreate,
    CapaVerificationRequest,
    IncidentEscalationRequest,
    IncidentClosureRequest,
    IncidentReopenRequest
)

router = APIRouter(prefix="/api/v1/security-investigations", tags=["Security Incidents & Investigations"])


# -------------------------------------------------------------
# 1. INCIDENT REPORTING & REGISTRY
# -------------------------------------------------------------
@router.post("/incidents", status_code=status.HTTP_201_CREATED)
def report_incident(
    payload: IncidentReportCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Report an incident across security, operational, student welfare, or emergency categories."""
    return IncidentService.report_incident(payload, current_user)


@router.get("/incidents")
def list_incidents(
    status_filter: Optional[str] = Query(None, alias="status"),
    severity_filter: Optional[str] = Query(None, alias="severity"),
    category_filter: Optional[str] = Query(None, alias="category"),
    hostel_id: Optional[int] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List incidents applying role-based confidentiality safeguards."""
    return IncidentService.list_incidents(status_filter, severity_filter, category_filter, hostel_id, limit, offset, current_user)


@router.get("/incidents/{incident_id}")
def get_incident(
    incident_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve full incident details, history, involved persons, and investigation status."""
    return IncidentService.get_incident(incident_id, current_user)


@router.post("/incidents/{incident_id}/triage")
def triage_incident(
    incident_id: int = Path(..., ge=1),
    payload: IncidentTriageRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Triage incoming incident: validate severity, risk classification, and department referral."""
    return IncidentService.triage_incident(incident_id, payload, current_user)


@router.post("/incidents/{incident_id}/assign")
def assign_investigator(
    incident_id: int = Path(..., ge=1),
    payload: IncidentAssignRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Assign lead and secondary investigators with scope objectives and deadline."""
    return IncidentService.assign_investigator(incident_id, payload, current_user)


@router.post("/incidents/{incident_id}/status")
def update_incident_status(
    incident_id: int = Path(..., ge=1),
    payload: IncidentStatusUpdateRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update incident lifecycle status with auditable operational reasoning."""
    return IncidentService.update_incident_status(incident_id, payload, current_user)


# -------------------------------------------------------------
# 2. INVESTIGATION WORKSPACE & FINDINGS
# -------------------------------------------------------------
@router.post("/investigations/{investigation_id}/notes", status_code=status.HTTP_201_CREATED)
def add_investigation_note(
    investigation_id: int = Path(..., ge=1),
    payload: InvestigationNoteCreate = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record auditable investigator notes or confidential hypotheses."""
    return IncidentService.add_investigation_note(investigation_id, payload, current_user)


@router.post("/investigations/{investigation_id}/findings")
def submit_investigation_findings(
    investigation_id: int = Path(..., ge=1),
    payload: InvestigationFindingsSubmit = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit formal investigation findings and recommendations for review."""
    return IncidentService.submit_investigation_findings(investigation_id, payload, current_user)


@router.post("/investigations/{investigation_id}/review")
def review_investigation(
    investigation_id: int = Path(..., ge=1),
    payload: InvestigationReviewDecision = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Supervisory Maker-Checker review and approval of investigation findings."""
    return IncidentService.review_investigation(investigation_id, payload, current_user)


# -------------------------------------------------------------
# 3. EVIDENCE MANAGEMENT & CHAIN OF CUSTODY
# -------------------------------------------------------------
@router.post("/incidents/{incident_id}/evidence", status_code=status.HTTP_201_CREATED)
def register_evidence(
    incident_id: int = Path(..., ge=1),
    payload: IncidentEvidenceCreate = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Ingest evidence with SHA-256 cryptographic digest and initiate chain of custody."""
    return IncidentService.register_evidence(incident_id, payload, current_user)


@router.post("/evidence/{evidence_id}/transfer")
def transfer_evidence_custody(
    evidence_id: int = Path(..., ge=1),
    payload: EvidenceCustodyTransferRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Transfer evidence custody maintaining an unbroken, verifiable chain of custody."""
    return IncidentService.transfer_evidence_custody(evidence_id, payload, current_user)


@router.get("/evidence/{evidence_id}/custody")
def get_evidence_chain_of_custody(
    evidence_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve complete tamper-evident chain of custody history."""
    return IncidentService.get_evidence_chain_of_custody(evidence_id, current_user)


# -------------------------------------------------------------
# 4. WITNESS MANAGEMENT & DEPOSITIONS
# -------------------------------------------------------------
@router.post("/incidents/{incident_id}/witnesses", status_code=status.HTTP_201_CREATED)
def record_witness_statement(
    incident_id: int = Path(..., ge=1),
    payload: WitnessStatementCreate = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record witness deposition with confidentiality classifications."""
    return IncidentService.record_witness_statement(incident_id, payload, current_user)


@router.post("/witnesses/{statement_id}/correct")
def correct_witness_statement(
    statement_id: int = Path(..., ge=1),
    payload: WitnessStatementCorrectRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Amend witness statement using non-destructive versioning."""
    return IncidentService.correct_witness_statement(statement_id, payload, current_user)


# -------------------------------------------------------------
# 5. TELEMETRY CORRELATION & INCIDENT TIMELINE
# -------------------------------------------------------------
@router.post("/incidents/{incident_id}/correlate")
def correlate_event(
    incident_id: int = Path(..., ge=1),
    payload: CorrelateEventRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Correlate verified CCTV, gate pass, turnstile, or IoT events to an incident."""
    return IncidentService.correlate_event(incident_id, payload, current_user)


@router.get("/incidents/{incident_id}/timeline")
def get_incident_timeline(
    incident_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve full chronological timeline distinguishing system events from manual logs."""
    return IncidentService.get_incident_timeline(incident_id, current_user)


# -------------------------------------------------------------
# 6. INSTITUTIONAL RISK REGISTER & RISK ASSESSMENTS
# -------------------------------------------------------------
@router.post("/risks", status_code=status.HTTP_201_CREATED)
def create_risk_entry(
    payload: RiskRegisterCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register institutional risk with 5x5 likelihood-impact matrix scoring."""
    return IncidentService.create_risk_entry(payload, current_user)


@router.get("/risks")
def list_risks(
    category: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List institutional risk register entries."""
    return IncidentService.list_risks(category, level)


@router.post("/risks/{risk_id}/assess")
def assess_risk(
    risk_id: int = Path(..., ge=1),
    payload: RiskAssessmentCreate = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Perform periodic or incident-driven risk re-assessment."""
    return IncidentService.assess_risk(risk_id, payload, current_user)


# -------------------------------------------------------------
# 7. CORRECTIVE & PREVENTIVE ACTION (CAPA) WORKFLOW
# -------------------------------------------------------------
@router.post("/capa", status_code=status.HTTP_201_CREATED)
def create_capa_record(
    payload: CapaRecordCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Issue a Corrective or Preventive Action with root-cause analysis."""
    return IncidentService.create_capa_record(payload, current_user)


@router.post("/capa/{capa_id}/verify")
def verify_capa_record(
    capa_id: int = Path(..., ge=1),
    payload: CapaVerificationRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Perform independent verification of completed CAPA implementation."""
    return IncidentService.verify_capa_record(capa_id, payload, current_user)


# -------------------------------------------------------------
# 8. ESCALATION, CLOSURE & REOPENING
# -------------------------------------------------------------
@router.post("/incidents/{incident_id}/escalate")
def escalate_incident(
    incident_id: int = Path(..., ge=1),
    payload: IncidentEscalationRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Trigger multi-tier management escalation."""
    return IncidentService.escalate_incident(incident_id, payload, current_user)


@router.post("/incidents/{incident_id}/close")
def close_incident(
    incident_id: int = Path(..., ge=1),
    payload: IncidentClosureRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Formal closure sign-off with CAPA verification quality gates."""
    return IncidentService.close_incident(incident_id, payload, current_user)


@router.post("/incidents/{incident_id}/reopen")
def reopen_incident(
    incident_id: int = Path(..., ge=1),
    payload: IncidentReopenRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Reopen previously closed or resolved case on new evidence."""
    return IncidentService.reopen_incident(incident_id, payload, current_user)


# -------------------------------------------------------------
# 9. DASHBOARD & 25 ANALYTICAL REPORTS
# -------------------------------------------------------------
@router.get("/dashboard/metrics")
def get_security_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Executive security operations dashboard with incident and risk metrics."""
    return IncidentService.get_security_dashboard(current_user)


@router.get("/analytics/{report_name}")
def get_analytics_report(
    report_name: str = Path(..., description="One of 25 standard analytical report keys"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Fetch any of 25 standardized security incident and risk reports."""
    return IncidentService.get_analytics_report(report_name, current_user)
