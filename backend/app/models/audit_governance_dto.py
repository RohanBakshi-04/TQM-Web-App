"""
Audit and Governance Data Transfer Objects (DTOs)
Phase 45: M4.30 Centralized Audit Trail, Activity History & Data Governance
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class AuditFieldChangeDTO(BaseModel):
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    is_sensitive: bool = False
    is_masked: bool = False
    change_reason: Optional[str] = None


class AuditEventCreateDTO(BaseModel):
    event_category: str = Field(..., description="AUTHENTICATION, STUDENT_ADMISSION, FINANCE, HR, OPERATIONS, SECURITY_WELFARE, ADMINISTRATION, DATA_GOVERNANCE, SYSTEM")
    event_type: str = Field(..., description="Granular event type code e.g. LOGIN_SUCCESS, RECORD_UPDATED")
    actor_user_id: Optional[int] = None
    actor_username: Optional[str] = None
    actor_role: Optional[str] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    module: str = Field(..., description="Affected module name")
    action: str = Field(..., description="CREATE, READ, UPDATE, DELETE, APPROVE, REJECT, LOGIN, EXPORT, VERIFY, ARCHIVE")
    affected_entity_type: Optional[str] = None
    affected_entity_id: Optional[str] = None
    record_reference: Optional[str] = None
    outcome: str = Field(default="SUCCESS", description="SUCCESS, FAILURE, WARNING, DENIED")
    reason: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    source_interface: str = "API"
    correlation_id: Optional[str] = None
    workflow_id: Optional[str] = None
    transaction_reference: Optional[str] = None
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None
    field_changes: Optional[List[AuditFieldChangeDTO]] = None
    metadata: Optional[Dict[str, Any]] = None


class AuditEventResponseDTO(BaseModel):
    id: int
    event_reference: str
    event_category: str
    event_type: str
    actor_user_id: Optional[int] = None
    actor_username: Optional[str] = None
    actor_role: Optional[str] = None
    institution_id: Optional[int] = 1
    campus_id: Optional[int] = 1
    module: str
    action: str
    affected_entity_type: Optional[str] = None
    affected_entity_id: Optional[str] = None
    record_reference: Optional[str] = None
    outcome: str
    reason: Optional[str] = None
    ip_address: Optional[str] = None
    source_interface: Optional[str] = None
    correlation_id: Optional[str] = None
    workflow_id: Optional[str] = None
    transaction_reference: Optional[str] = None
    before_state_json: Optional[str] = None
    after_state_json: Optional[str] = None
    metadata_json: Optional[str] = None
    previous_event_hash: Optional[str] = None
    event_hash: str
    is_tamper_flagged: int = 0
    created_at: str
    changes: Optional[List[Dict[str, Any]]] = []


class AuditQueryFilterDTO(BaseModel):
    event_reference: Optional[str] = None
    category: Optional[str] = None
    event_type: Optional[str] = None
    module: Optional[str] = None
    actor_id: Optional[int] = None
    actor_role: Optional[str] = None
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    record_reference: Optional[str] = None
    outcome: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    correlation_id: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=500)


class AuditExportRequestDTO(BaseModel):
    format: str = Field(default="csv", description="csv, html, json")
    filter: Optional[AuditQueryFilterDTO] = None


class AuditVerificationResultDTO(BaseModel):
    total_events_checked: int
    valid_chain_length: int
    integrity_status: str  # "VERIFIED" or "TAMPER_DETECTED"
    broken_event_references: List[str] = []
    checked_at: str


class RecordTimelineQueryDTO(BaseModel):
    entity_type: str
    entity_id: str
    limit: int = Field(default=50, ge=1, le=200)


class UserActivityQueryDTO(BaseModel):
    user_id: int
    days: int = Field(default=30, ge=1, le=365)
    limit: int = Field(default=50, ge=1, le=200)


class DataClassificationDTO(BaseModel):
    id: Optional[int] = None
    entity_type: str
    field_name: str
    classification_tier: str  # Public, Internal, Confidential, Highly Restricted
    data_category: str  # PII, FINANCIAL, HEALTH, SECURITY, ACADEMIC, OPERATIONAL
    masking_rule: str = "NONE"  # NONE, PARTIAL_PHONE, PARTIAL_EMAIL, REDACT_FULL, HASH
    is_encrypted_at_rest: bool = False
    owner_department: str = "EXEC_ADMIN"
    description: Optional[str] = None


class DataQualityRuleDTO(BaseModel):
    id: Optional[int] = None
    rule_code: str
    rule_name: str
    target_module: str
    target_entity: str
    issue_type: str  # MISSING_REQUIRED, INVALID_FORMAT, DUPLICATE_RECORD, ORPHANED_REFERENCE, INVALID_TRANSITION, OUTDATED_MASTER
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    rule_logic: Dict[str, Any]
    is_active: bool = True
    responsible_role: str = "Data Steward"


class DataQualityIssueDTO(BaseModel):
    id: Optional[int] = None
    issue_reference: str
    rule_id: Optional[int] = None
    target_module: str
    target_entity: str
    record_id: str
    record_reference: Optional[str] = None
    issue_type: str
    severity: str
    description: str
    detected_value: Optional[str] = None
    resolution_status: str = "OPEN"  # OPEN, INVESTIGATING, CORRECTED, FALSE_POSITIVE, WAIVED
    resolution_notes: Optional[str] = None
    resolved_by_user_id: Optional[int] = None
    detected_at: Optional[str] = None
    resolved_at: Optional[str] = None


class DataRetentionPolicyDTO(BaseModel):
    id: Optional[int] = None
    policy_code: str
    category_name: str
    target_module: str
    target_entity: str
    retention_period_months: int = 36
    policy_effective_date: str
    archival_action: str = "ARCHIVE_COLD"  # ARCHIVE_COLD, PURGE, ANONYMIZE, FLAG_REVIEW
    legal_hold_active: bool = False
    legal_hold_reason: Optional[str] = None
    review_frequency_months: int = 12
    is_active: bool = True


class LegalHoldRequestDTO(BaseModel):
    policy_id: int
    legal_hold_active: bool
    legal_hold_reason: Optional[str] = None
    user_id: int


class GovernanceDashboardDTO(BaseModel):
    total_audit_events: int
    events_last_24h: int
    events_last_7d: int
    failed_auth_events: int
    sensitive_data_access_events: int
    events_by_category: Dict[str, int]
    events_by_outcome: Dict[str, int]
    data_quality_score: float
    open_data_quality_issues: int
    active_retention_policies: int
    records_under_legal_hold: int
    audit_integrity_status: str
    last_integrity_check: Optional[str] = None
