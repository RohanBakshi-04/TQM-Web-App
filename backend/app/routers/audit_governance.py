"""
Enterprise Centralized Audit Trail, Activity History & Data Governance API Router
Phase 45: M4.30 Centralized Audit Trail, Activity History & Data Governance
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from backend.app.models.audit_governance_dto import (
    AuditEventCreateDTO, AuditEventResponseDTO, AuditQueryFilterDTO,
    AuditExportRequestDTO, AuditVerificationResultDTO, RecordTimelineQueryDTO,
    UserActivityQueryDTO, DataClassificationDTO, DataQualityRuleDTO,
    DataQualityIssueDTO, DataRetentionPolicyDTO, LegalHoldRequestDTO,
    GovernanceDashboardDTO
)
from backend.app.services.audit_governance_service import (
    EnterpriseAuditService, DataGovernanceService
)
from backend.app.routers.auth import get_current_user

audit_router = APIRouter(prefix="/api/v1/audit", tags=["Centralized Audit Trail"])
governance_router = APIRouter(prefix="/api/v1/governance", tags=["Data Governance & Compliance"])


# =============================================================================
# 1. CENTRALIZED AUDIT TRAIL ENDPOINTS
# =============================================================================

@audit_router.get("/events")
def query_audit_events(
    event_reference: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    module: Optional[str] = Query(None),
    actor_id: Optional[int] = Query(None),
    actor_role: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[str] = Query(None),
    record_reference: Optional[str] = Query(None),
    outcome: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    correlation_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=500),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Query enterprise audit trail events with multi-predicate filtering and pagination.
    """
    f = AuditQueryFilterDTO(
        event_reference=event_reference,
        category=category,
        event_type=event_type,
        module=module,
        actor_id=actor_id,
        actor_role=actor_role,
        entity_type=entity_type,
        entity_id=entity_id,
        record_reference=record_reference,
        outcome=outcome,
        start_date=start_date,
        end_date=end_date,
        correlation_id=correlation_id,
        page=page,
        page_size=page_size
    )
    user_role = current_user.get("role", "Auditor")
    return EnterpriseAuditService.query_events(f, user_role=user_role)


@audit_router.post("/events", status_code=status.HTTP_201_CREATED)
def record_audit_event(
    event: AuditEventCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Record an enterprise audit event with cryptographic hash chaining.
    """
    if not event.actor_user_id:
        event.actor_user_id = current_user.get("id")
    if not event.actor_username:
        event.actor_username = current_user.get("username")
    if not event.actor_role:
        event.actor_role = current_user.get("role")

    return EnterpriseAuditService.log_event(event)


@audit_router.get("/events/{event_id}")
def get_audit_event_detail(
    event_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Inspect an individual audit event with associated field-level change history.
    """
    user_role = current_user.get("role", "Auditor")
    evt = EnterpriseAuditService.get_event_detail(event_id, user_role=user_role)
    if not evt:
        raise HTTPException(status_code=404, detail="Audit event not found")
    return evt


@audit_router.get("/timeline/{entity_type}/{entity_id}")
def get_record_timeline(
    entity_type: str,
    entity_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Retrieve chronological activity timeline for a specific business entity.
    """
    user_role = current_user.get("role", "Auditor")
    return EnterpriseAuditService.get_record_timeline(entity_type, entity_id, user_role=user_role)


@audit_router.get("/user-activity/{user_id}")
def get_user_activity(
    user_id: int,
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Retrieve user activity history for security governance and audits.
    """
    return EnterpriseAuditService.get_user_activity(user_id, days=days, limit=limit)


@audit_router.get("/verify", response_model=AuditVerificationResultDTO)
def verify_audit_trail_integrity(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Execute full cryptographic SHA-256 chain verification across all audit records.
    """
    return EnterpriseAuditService.verify_audit_chain()


@audit_router.post("/export")
def export_audit_trail(
    req: AuditExportRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Export audit trail records in CSV, Printable HTML, or JSON format.
    """
    f = req.filter or AuditQueryFilterDTO()
    user_role = current_user.get("role", "Auditor")
    return EnterpriseAuditService.export_audit_trail(f, fmt=req.format, user_role=user_role)


# =============================================================================
# 2. DATA GOVERNANCE & COMPLIANCE ENDPOINTS
# =============================================================================

@governance_router.get("/classifications")
def list_data_classifications(
    entity_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List data classification policies across entity fields.
    """
    return DataGovernanceService.list_classifications(entity_type)


@governance_router.post("/classifications")
def set_data_classification(
    dto: DataClassificationDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Configure classification tier and masking rule for an entity field.
    """
    return DataGovernanceService.set_classification(dto)


@governance_router.get("/quality/rules")
def list_data_quality_rules(
    module: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List automated data quality validation rules.
    """
    return DataGovernanceService.list_quality_rules(module)


@governance_router.post("/quality/scan")
def run_data_quality_scan(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Trigger automated data quality evaluation scan across live database records.
    """
    return DataGovernanceService.run_quality_checks()


@governance_router.get("/quality/issues")
def list_data_quality_issues(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List detected data quality issues and discrepancies.
    """
    return DataGovernanceService.list_quality_issues(status)


@governance_router.put("/quality/issues/{issue_id}")
def resolve_data_quality_issue(
    issue_id: int,
    resolution_status: str = Query(..., pattern="^(OPEN|INVESTIGATING|CORRECTED|FALSE_POSITIVE|WAIVED)$"),
    notes: str = Query(""),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update resolution status for a detected data quality issue.
    """
    user_id = current_user.get("id", 1)
    return DataGovernanceService.resolve_quality_issue(issue_id, resolution_status, notes, user_id)


@governance_router.get("/retention/policies")
def list_data_retention_policies(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List data retention schedules and archival policies.
    """
    return DataGovernanceService.list_retention_policies()


@governance_router.post("/retention/legal-hold")
def set_retention_legal_hold(
    req: LegalHoldRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Apply or release a legal hold on a data retention policy.
    """
    user_id = current_user.get("id", req.user_id)
    return DataGovernanceService.set_legal_hold(
        policy_id=req.policy_id,
        active=req.legal_hold_active,
        reason=req.legal_hold_reason or "Legal investigation hold",
        user_id=user_id
    )


@governance_router.get("/dashboard", response_model=GovernanceDashboardDTO)
def get_governance_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get aggregated data governance dashboard metrics.
    """
    return DataGovernanceService.get_governance_dashboard()
