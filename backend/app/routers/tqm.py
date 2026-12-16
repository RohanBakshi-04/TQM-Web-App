"""FastAPI REST API Router for TQM, Quality Assurance & Continuous Improvement.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.26 — TQM, Quality Assurance & Continuous Improvement (Phase 41)
Quality Goal: Q05 - Response Time Reduction & Comprehensive Quality Governance
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.tqm_dto import (
    QualityPolicyCreateDTO,
    QualityObjectiveCreateDTO,
    QualityAuditCreateDTO,
    AuditChecklistUpdateDTO,
    NonconformityCreateDTO,
    RootCauseAnalysisCreateDTO,
    CAPACreateDTO,
    CAPAVerificationDTO,
    ContinuousImprovementCreateDTO,
    PDCAUpdateDTO,
    SatisfactionSurveyCreateDTO,
    SatisfactionResponseSubmitDTO,
    TQMExecutiveDashboardDTO,
    Q05MetricResponseDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.tqm_service import TQMQualityService

router = APIRouter(prefix="/api/v1/tqm", tags=["TQM & Quality Management"])


# =============================================================================
# 1. QUALITY POLICIES & OBJECTIVES
# =============================================================================

@router.get("/policies")
def list_quality_policies(
    status: Optional[str] = Query(None, description="Active, Draft, Archived, Under_Review"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List institutional quality policies."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_quality_policies(conn, status_filter=status)
    finally:
        conn.close()


@router.post("/policies", status_code=status.HTTP_201_CREATED)
def create_quality_policy(
    payload: QualityPolicyCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Configure a new institutional quality policy (Admin only)."""
    conn = get_db_connection()
    try:
        return TQMQualityService.create_quality_policy(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.get("/objectives")
def list_quality_objectives(
    policy_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List measurable quality objectives."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_quality_objectives(conn, policy_id=policy_id)
    finally:
        conn.close()


@router.post("/objectives", status_code=status.HTTP_201_CREATED)
def create_quality_objective(
    payload: QualityObjectiveCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Create a new quality objective with target metrics (Admin only)."""
    conn = get_db_connection()
    try:
        return TQMQualityService.create_quality_objective(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


# =============================================================================
# 2. QUALITY AUDITS & INSPECTION CHECKLISTS
# =============================================================================

@router.get("/audits")
def list_quality_audits(
    audit_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List scheduled, active, and completed quality audits."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_quality_audits(conn, audit_type=audit_type, status_filter=status)
    finally:
        conn.close()


@router.post("/audits", status_code=status.HTTP_201_CREATED)
def schedule_quality_audit(
    payload: QualityAuditCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> Dict[str, Any]:
    """Schedule a new quality audit with associated inspection checklists."""
    conn = get_db_connection()
    try:
        return TQMQualityService.create_quality_audit(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.get("/audits/{audit_id}")
def get_quality_audit_detail(
    audit_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve quality audit details and its full checklist."""
    conn = get_db_connection()
    try:
        return TQMQualityService.get_quality_audit(conn, audit_id=audit_id)
    finally:
        conn.close()


@router.put("/audits/checklists/{checklist_id}")
def update_audit_checklist_item(
    checklist_id: int,
    payload: AuditChecklistUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> Dict[str, Any]:
    """Record auditor evaluation and compliance status on a checklist item."""
    conn = get_db_connection()
    try:
        return TQMQualityService.update_audit_checklist(conn, checklist_id=checklist_id, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.post("/audits/{audit_id}/complete")
def complete_quality_audit(
    audit_id: int,
    findings_summary: str = Query(..., min_length=5),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> Dict[str, Any]:
    """Complete a quality audit and record final findings summary."""
    conn = get_db_connection()
    try:
        return TQMQualityService.complete_quality_audit(conn, audit_id=audit_id, findings_summary=findings_summary, current_user=current_user)
    finally:
        conn.close()


# =============================================================================
# 3. NONCONFORMITIES & ROOT CAUSE ANALYSIS (RCA)
# =============================================================================

@router.get("/nonconformities")
def list_nonconformities(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List quality nonconformities across operational departments."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_nonconformities(conn, status_filter=status, severity=severity)
    finally:
        conn.close()


@router.post("/nonconformities", status_code=status.HTTP_201_CREATED)
def create_nonconformity(
    payload: NonconformityCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor", "warden"))
) -> Dict[str, Any]:
    """Log an operational nonconformity and assign a responsible process owner."""
    conn = get_db_connection()
    try:
        return TQMQualityService.create_nonconformity(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.get("/nonconformities/{nc_id}")
def get_nonconformity_detail(
    nc_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve nonconformity details including linked RCA and CAPA actions."""
    conn = get_db_connection()
    try:
        return TQMQualityService.get_nonconformity(conn, nc_id=nc_id)
    finally:
        conn.close()


@router.post("/nonconformities/{nc_id}/rca", status_code=status.HTTP_201_CREATED)
def record_root_cause_analysis(
    nc_id: int,
    payload: RootCauseAnalysisCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor", "warden"))
) -> Dict[str, Any]:
    """Conduct and record Root Cause Analysis (5 Whys or Fishbone/Ishikawa)."""
    conn = get_db_connection()
    try:
        payload.nonconformity_id = nc_id
        return TQMQualityService.record_root_cause_analysis(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


# =============================================================================
# 4. CORRECTIVE AND PREVENTIVE ACTIONS (CAPA)
# =============================================================================

@router.get("/capa")
def list_capa_records(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List CAPA records with task and workflow progression status."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_capa_records(conn, status_filter=status)
    finally:
        conn.close()


@router.post("/capa", status_code=status.HTTP_201_CREATED)
def create_capa_record(
    payload: CAPACreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor", "warden"))
) -> Dict[str, Any]:
    """Create a CAPA action plan with seamless integration into Prompt 38 Task Engine."""
    conn = get_db_connection()
    try:
        return TQMQualityService.create_capa_record(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.post("/capa/{capa_id}/verify")
def verify_capa_effectiveness(
    capa_id: int,
    payload: CAPAVerificationDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> Dict[str, Any]:
    """Perform effectiveness verification to close or reopen a CAPA record."""
    conn = get_db_connection()
    try:
        return TQMQualityService.verify_capa_effectiveness(conn, capa_id=capa_id, payload=payload, current_user=current_user)
    finally:
        conn.close()


# =============================================================================
# 5. CONTINUOUS IMPROVEMENT & KAIZEN (PDCA)
# =============================================================================

@router.get("/improvements")
def list_continuous_improvements(
    pdca_stage: Optional[str] = Query(None, description="Plan, Do, Check, Act, Standardized"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List Kaizen and continuous improvement initiatives."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_continuous_improvements(conn, pdca_stage=pdca_stage)
    finally:
        conn.close()


@router.post("/improvements", status_code=status.HTTP_201_CREATED)
def submit_continuous_improvement(
    payload: ContinuousImprovementCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit a new continuous improvement idea or Kaizen proposal."""
    conn = get_db_connection()
    try:
        return TQMQualityService.submit_continuous_improvement(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.put("/improvements/{initiative_id}/pdca")
def update_pdca_stage(
    initiative_id: int,
    payload: PDCAUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    """Progress Kaizen initiative through PDCA cycle stages (Plan -> Do -> Check -> Act -> Standardize)."""
    conn = get_db_connection()
    try:
        return TQMQualityService.update_pdca_stage(conn, initiative_id=initiative_id, payload=payload, current_user=current_user)
    finally:
        conn.close()


# =============================================================================
# 6. STAKEHOLDER SATISFACTION SURVEYS & FEEDBACK
# =============================================================================

@router.get("/surveys")
def list_satisfaction_surveys(
    target_audience: Optional[str] = Query(None, description="Student, Parent, Employee, All"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List active satisfaction surveys."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_satisfaction_surveys(conn, target_audience=target_audience)
    finally:
        conn.close()


@router.post("/surveys", status_code=status.HTTP_201_CREATED)
def create_satisfaction_survey(
    payload: SatisfactionSurveyCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "warden"))
) -> Dict[str, Any]:
    """Create a new stakeholder satisfaction survey."""
    conn = get_db_connection()
    try:
        return TQMQualityService.create_satisfaction_survey(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


@router.post("/surveys/responses", status_code=status.HTTP_201_CREATED)
def submit_satisfaction_response(
    payload: SatisfactionResponseSubmitDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit satisfaction feedback with cryptographic anonymity and grievance auto-link."""
    conn = get_db_connection()
    try:
        return TQMQualityService.submit_satisfaction_response(conn, payload=payload, current_user=current_user)
    finally:
        conn.close()


# =============================================================================
# 7. Q05 RESPONSE-TIME METRICS & EXECUTIVE DASHBOARD
# =============================================================================

@router.get("/q05/metrics")
def list_q05_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List evidence-based Q05 response-time indicators with baseline vs actual variances."""
    conn = get_db_connection()
    try:
        return TQMQualityService.list_q05_metrics(conn)
    finally:
        conn.close()


@router.put("/q05/metrics/{metric_key}")
def record_q05_measurement(
    metric_key: str,
    actual_measured_ms: float = Query(..., ge=0.0),
    supporting_evidence: str = Query(..., min_length=5),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> Dict[str, Any]:
    """Record a verified Q05 response-time measurement with reproducible test evidence."""
    conn = get_db_connection()
    try:
        return TQMQualityService.update_q05_measurement(
            conn, metric_key=metric_key, actual_ms=actual_measured_ms, supporting_evidence=supporting_evidence
        )
    finally:
        conn.close()


@router.get("/dashboard", response_model=TQMExecutiveDashboardDTO)
def get_tqm_executive_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> TQMExecutiveDashboardDTO:
    """Retrieve real-time executive TQM dashboard with verified KPIs and Q05 telemetry."""
    conn = get_db_connection()
    try:
        data = TQMQualityService.get_tqm_executive_dashboard(conn)
        return TQMExecutiveDashboardDTO(**data)
    finally:
        conn.close()
