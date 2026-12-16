"""Data Privacy, Consent, Retention & Personal Data Management DTOs.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q46 - Zero-Defect Privacy Governance, Consent Tracking & Personal Data Management
Phase: Phase 48 / 60 - Module 4.33
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date


# =============================================================================
# 1. PERSONAL DATA INVENTORY & PURPOSES
# =============================================================================

class DataInventoryCreateDTO(BaseModel):
    category_code: str = Field(..., min_length=3, max_length=64, description="Unique uppercase code, e.g. BIOMETRICS_FACE")
    category_name: str = Field(..., min_length=3, max_length=128)
    data_owner: str = Field(..., min_length=2, max_length=64)
    responsible_department: str = Field(..., min_length=2, max_length=64)
    purpose_of_collection: str = Field(..., min_length=5, max_length=256)
    data_source: str = Field(..., min_length=2, max_length=64)
    authorized_roles: List[str] = Field(..., min_length=1)
    classification_tier: str = Field(..., pattern="^(Public|Internal|Confidential|Highly Restricted)$")
    retention_policy_code: str = Field(..., min_length=3, max_length=64)
    sharing_restrictions: str = Field(..., min_length=5, max_length=256)
    processing_basis: str = Field(..., pattern="^(LEGITIMATE_INTEREST|CONTRACTUAL_NECESSITY|LEGAL_OBLIGATION|CONSENT|VITAL_INTEREST)$")
    is_sensitive: bool = False
    minimization_guideline: Optional[str] = None


class ProcessingPurposeCreateDTO(BaseModel):
    purpose_code: str = Field(..., min_length=3, max_length=64)
    purpose_name: str = Field(..., min_length=3, max_length=128)
    target_category: str = Field(..., min_length=2, max_length=64)
    responsible_module: str = Field(..., min_length=2, max_length=64)
    is_required: bool = True
    data_source: str = Field(..., min_length=2, max_length=64)
    applicable_policy_ref: Optional[str] = None
    authorized_roles: List[str] = Field(..., min_length=1)


# =============================================================================
# 2. CONSENT MANAGEMENT
# =============================================================================

class ConsentCreateDTO(BaseModel):
    subject_name: str = Field(..., min_length=2, max_length=128)
    subject_type: str = Field(default="STUDENT", pattern="^(STUDENT|PARENT|EMPLOYEE|VISITOR|OTHER)$")
    consent_category: str = Field(..., pattern="^(OPTIONAL_COMMUNICATION|BIOMETRIC_ACCESS|EMERGENCY_MEDICAL_SHARING|PARENT_NOTIFICATIONS|CAREER_PLACEMENT_SHARING|MEDIA_ALBUM|THIRD_PARTY_SERVICE)$")
    purpose_code: str = Field(..., min_length=3, max_length=64)
    notice_version: str = Field(default="v1.0", max_length=16)
    consent_source: str = Field(default="PORTAL", pattern="^(PORTAL|ADMISSION_FORM|PHYSICAL_FORM_VERIFIED|API)$")
    evidence_text: Optional[str] = None
    guardian_user_id: Optional[int] = None


class ConsentWithdrawDTO(BaseModel):
    withdrawal_reason: str = Field(..., min_length=5, max_length=512)


# =============================================================================
# 3. PRIVACY NOTICE MANAGEMENT
# =============================================================================

class PrivacyNoticeCreateDTO(BaseModel):
    notice_code: str = Field(..., min_length=3, max_length=64)
    title: str = Field(..., min_length=5, max_length=128)
    version: str = Field(..., min_length=2, max_length=16)
    effective_date: date
    publication_date: date
    status: str = Field(default="ACTIVE", pattern="^(DRAFT|ACTIVE|ARCHIVED|SUPERSEDED)$")
    content_markdown: str = Field(..., min_length=20)
    summary_of_changes: Optional[str] = None
    requires_acknowledgment: bool = True


class NoticeAcknowledgeDTO(BaseModel):
    notice_id: int


# =============================================================================
# 4. PERSONAL DATA REQUESTS (DSR / DSAR)
# =============================================================================

class PrivacyRequestCreateDTO(BaseModel):
    request_type: str = Field(..., pattern="^(ACCESS|RECTIFICATION|EXPORT|WITHDRAW_CONSENT|RESTRICTION|ERASURE)$")
    data_category: str = Field(default="ALL", max_length=64)
    target_record_ref: Optional[str] = None
    requester_email: Optional[str] = None
    response_notes: Optional[str] = None


class PrivacyRequestReviewDTO(BaseModel):
    decision: str = Field(..., pattern="^(APPROVED_FULL|APPROVED_PARTIAL|REJECTED_LEGAL_HOLD|REJECTED_STATUTORY_OBLIGATION|REJECTED_UNVERIFIED|REJECTED_DISPROPORTIONATE)$")
    decision_reason: str = Field(..., min_length=5, max_length=512)
    assigned_officer_id: Optional[int] = None
    due_date: Optional[date] = None


class PrivacyRequestFulfillDTO(BaseModel):
    completion_evidence: str = Field(..., min_length=5, max_length=512)
    response_notes: Optional[str] = None


# =============================================================================
# 5. DATA CORRECTION WORKFLOW
# =============================================================================

class DataCorrectionCreateDTO(BaseModel):
    request_id: Optional[int] = None
    entity_type: str = Field(..., min_length=2, max_length=64)
    entity_id: str = Field(..., min_length=1, max_length=64)
    field_name: str = Field(..., min_length=1, max_length=64)
    current_value: Optional[str] = None
    proposed_value: str = Field(..., min_length=1, max_length=512)
    evidence_document_ref: Optional[str] = None


class DataCorrectionReviewDTO(BaseModel):
    review_status: str = Field(..., pattern="^(APPROVED|REJECTED)$")
    review_notes: str = Field(..., min_length=5, max_length=512)


# =============================================================================
# 6. PRIVACY INCIDENT MANAGEMENT
# =============================================================================

class PrivacyIncidentCreateDTO(BaseModel):
    title: str = Field(..., min_length=5, max_length=128)
    affected_data_categories: List[str] = Field(..., min_length=1)
    affected_records_count: int = Field(default=1, ge=1)
    scope_assessment: str = Field(default="LOW", pattern="^(LOW|MODERATE|HIGH|SEVERE)$")
    incident_type: str = Field(..., pattern="^(UNAUTHORIZED_ACCESS|ACCIDENTAL_DISCLOSURE|INCORRECT_SHARING|UNAUTHORIZED_EXPORT|LOST_DEVICE|IMPROPER_MODIFICATION)$")
    responsible_officer_id: Optional[int] = None
    containment_actions: Optional[str] = None
    investigation_notes: Optional[str] = None
    remediation_plan: Optional[str] = None


class PrivacyIncidentUpdateDTO(BaseModel):
    status: str = Field(..., pattern="^(REPORTED|INVESTIGATING|CONTAINED|RESOLVED|CLOSED)$")
    scope_assessment: Optional[str] = Field(None, pattern="^(LOW|MODERATE|HIGH|SEVERE)$")
    containment_actions: Optional[str] = None
    investigation_notes: Optional[str] = None
    remediation_plan: Optional[str] = None
    closure_review_notes: Optional[str] = None


# =============================================================================
# 7. EXPORT GOVERNANCE
# =============================================================================

class ExportAuthorizationRequestDTO(BaseModel):
    target_entity: str = Field(..., min_length=2, max_length=64)
    export_purpose: str = Field(..., min_length=5, max_length=256)
    field_masking_applied: str = Field(default="STANDARD_MASK", pattern="^(NONE|STANDARD_MASK|ANONYMIZED)$")
    recipient_identity: str = Field(..., min_length=2, max_length=128)
    request_id: Optional[int] = None


class ExportAuthorizationReviewDTO(BaseModel):
    approval_status: str = Field(..., pattern="^(APPROVED|REJECTED)$")
    valid_days: int = Field(default=7, ge=1, le=30)
