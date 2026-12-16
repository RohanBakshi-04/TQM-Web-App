"""Document, Certificate and Digital Verification Management DTOs.

Milestone: Module 4.14 — Document, Certificate & Digital Verification Management (Phase 29)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Document Lifecycle, Cryptographic Verification & Auditable Archival Control
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# 1. DOCUMENT CATEGORIES
# =============================================================================

class DocumentCategoryCreate(BaseModel):
    category_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    description: Optional[str] = Field("", max_length=500)
    owner_type: str = Field("Student", description="Student, Employee, Institutional, Financial, Vendor, General")
    sensitivity_level: str = Field("Internal", description="Public, Internal, Restricted, Confidential")
    default_retention_years: int = Field(7, ge=1, le=100)
    requires_verification: bool = Field(True)
    is_active: bool = Field(True)


class DocumentCategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    owner_type: Optional[str] = None
    sensitivity_level: Optional[str] = None
    default_retention_years: Optional[int] = None
    requires_verification: Optional[bool] = None
    is_active: Optional[bool] = None


class DocumentCategoryResponse(BaseModel):
    id: int
    category_code: str
    name: str
    description: Optional[str] = ""
    owner_type: str
    sensitivity_level: str
    default_retention_years: int
    requires_verification: bool
    is_active: bool
    created_at: Optional[str] = None


# =============================================================================
# 2. CENTRAL DOCUMENT MASTER REGISTRY
# =============================================================================

class DocumentRegisterCreate(BaseModel):
    document_code: Optional[str] = Field(None, max_length=50)
    title: str = Field(..., min_length=3, max_length=200)
    category_id: int = Field(..., gt=0)
    document_type: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = Field("", max_length=1000)
    owner_type: str = Field("Student", description="Student, Employee, Institutional, Financial, Vendor, General")
    owner_id: int = Field(..., gt=0)
    related_module: Optional[str] = Field("", max_length=100)
    related_record_id: Optional[int] = Field(None, gt=0)
    institution_id: Optional[int] = Field(None, gt=0)
    campus_id: Optional[int] = Field(None, gt=0)
    hostel_id: Optional[int] = Field(None, gt=0)
    department_id: Optional[int] = Field(None, gt=0)
    sensitivity_level: Optional[str] = Field("Internal", description="Public, Internal, Restricted, Confidential")
    expiry_date: Optional[str] = Field(None, description="YYYY-MM-DD")
    tags: Optional[str] = Field("", max_length=255)
    # Initial version fields (if metadata-registered along with version)
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = Field(0, ge=0)
    mime_type: Optional[str] = Field("application/pdf")
    file_hash_sha256: Optional[str] = Field(None)


class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    category_id: Optional[int] = None
    document_type: Optional[str] = None
    description: Optional[str] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    department_id: Optional[int] = None
    status: Optional[str] = None  # Active, Archived, Disposed, On_Hold
    verification_status: Optional[str] = None  # Not_Submitted, Submitted, Pending_Review, Under_Verification, Verified, Rejected, Requires_Correction, Expired, Archived
    sensitivity_level: Optional[str] = None
    expiry_date: Optional[str] = None
    tags: Optional[str] = None


class DocumentVersionResponse(BaseModel):
    id: int
    document_id: int
    version_number: int
    version_label: str
    file_name: str
    file_path: str
    file_size: int
    mime_type: str
    file_hash_sha256: str
    change_summary: Optional[str] = ""
    uploaded_by_user_id: int
    is_current: bool
    created_at: Optional[str] = None


class DocumentResponse(BaseModel):
    id: int
    document_code: str
    title: str
    category_id: int
    category_name: Optional[str] = ""
    document_type: str
    description: Optional[str] = ""
    owner_type: str
    owner_id: int
    owner_name: Optional[str] = ""
    related_module: Optional[str] = ""
    related_record_id: Optional[int] = None
    institution_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    department_id: Optional[int] = None
    status: str
    verification_status: str
    sensitivity_level: str
    expiry_date: Optional[str] = None
    tags: Optional[str] = ""
    created_by_user_id: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    current_version: Optional[DocumentVersionResponse] = None


# =============================================================================
# 3. DOCUMENT VERSIONS & UPLOADS
# =============================================================================

class DocumentVersionCreate(BaseModel):
    version_label: Optional[str] = Field("v1.1", max_length=50)
    file_name: str = Field(..., min_length=1, max_length=255)
    file_path: str = Field(..., min_length=1, max_length=500)
    file_size: int = Field(..., ge=0)
    mime_type: str = Field("application/pdf", max_length=100)
    file_hash_sha256: str = Field(..., min_length=32, max_length=128)
    change_summary: Optional[str] = Field("", max_length=500)


# =============================================================================
# 4. DOCUMENT VERIFICATIONS
# =============================================================================

class DocumentVerificationCreate(BaseModel):
    document_id: int = Field(..., gt=0)
    version_id: Optional[int] = Field(None, gt=0)
    status: str = Field(..., description="Under_Verification, Verified, Rejected, Requires_Correction")
    checklist_summary: Optional[str] = Field("", max_length=1000)
    authenticity_notes: Optional[str] = Field("", max_length=1000)
    correction_notes: Optional[str] = Field("", max_length=1000)
    rejection_reason: Optional[str] = Field("", max_length=1000)


class DocumentVerificationResponse(BaseModel):
    id: int
    verification_code: str
    document_id: int
    version_id: int
    verifier_user_id: int
    verifier_name: Optional[str] = ""
    status: str
    checklist_summary: Optional[str] = ""
    authenticity_notes: Optional[str] = ""
    correction_notes: Optional[str] = ""
    rejection_reason: Optional[str] = ""
    verified_at: Optional[str] = None


# =============================================================================
# 5. DOCUMENT APPROVALS (MULTI-LEVEL & SOD)
# =============================================================================

class DocumentApprovalCreate(BaseModel):
    document_id: int = Field(..., gt=0)
    approval_level: int = Field(1, ge=1)
    approval_role: str = Field(..., min_length=2, max_length=100)
    assigned_user_id: Optional[int] = Field(None, gt=0)


class DocumentApprovalAction(BaseModel):
    action: str = Field(..., description="Approved, Rejected, Returned_For_Correction")
    comments: Optional[str] = Field("", max_length=1000)


class DocumentApprovalResponse(BaseModel):
    id: int
    approval_code: str
    document_id: int
    approval_level: int
    approval_role: str
    assigned_user_id: Optional[int] = None
    action: str
    action_by_user_id: Optional[int] = None
    action_by_name: Optional[str] = ""
    comments: Optional[str] = ""
    action_at: Optional[str] = None
    created_at: Optional[str] = None


# =============================================================================
# 6. DOCUMENT ACCESS GRANTS
# =============================================================================

class DocumentAccessGrantCreate(BaseModel):
    document_id: int = Field(..., gt=0)
    granted_to_user_id: Optional[int] = Field(None, gt=0)
    granted_to_role: Optional[str] = Field(None, max_length=100)
    access_scope: str = Field("Read", description="Read, Download, Verify, Manage")
    valid_until: Optional[str] = Field(None, description="ISO timestamp or YYYY-MM-DD")


class DocumentAccessGrantResponse(BaseModel):
    id: int
    document_id: int
    granted_to_user_id: Optional[int] = None
    granted_to_user_name: Optional[str] = ""
    granted_to_role: Optional[str] = None
    access_scope: str
    granted_by_user_id: int
    granted_by_name: Optional[str] = ""
    valid_until: Optional[str] = None
    is_revoked: bool
    revoked_reason: Optional[str] = ""
    created_at: Optional[str] = None


# =============================================================================
# 7. CERTIFICATE SIGNATORIES
# =============================================================================

class CertificateSignatoryCreate(BaseModel):
    signatory_code: Optional[str] = Field(None, max_length=50)
    user_id: Optional[int] = Field(None, gt=0)
    employee_id: Optional[int] = Field(None, gt=0)
    name: str = Field(..., min_length=3, max_length=150)
    designation: str = Field(..., min_length=2, max_length=150)
    department: Optional[str] = Field("Hostel Administration", max_length=150)
    signature_image_path: Optional[str] = Field("", max_length=500)
    digital_key_fingerprint: Optional[str] = Field("", max_length=128)
    permitted_categories: Optional[str] = Field("ALL", max_length=255)
    valid_from: str = Field(..., description="YYYY-MM-DD")
    valid_until: str = Field(..., description="YYYY-MM-DD")
    is_active: bool = Field(True)


class CertificateSignatoryUpdate(BaseModel):
    name: Optional[str] = None
    designation: Optional[str] = None
    department: Optional[str] = None
    signature_image_path: Optional[str] = None
    digital_key_fingerprint: Optional[str] = None
    permitted_categories: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    is_active: Optional[bool] = None


class CertificateSignatoryResponse(BaseModel):
    id: int
    signatory_code: str
    user_id: Optional[int] = None
    employee_id: Optional[int] = None
    name: str
    designation: str
    department: Optional[str] = ""
    signature_image_path: Optional[str] = ""
    digital_key_fingerprint: Optional[str] = ""
    permitted_categories: Optional[str] = "ALL"
    valid_from: str
    valid_until: str
    is_active: bool
    created_at: Optional[str] = None


# =============================================================================
# 8. CERTIFICATE TEMPLATES
# =============================================================================

class CertificateTemplateCreate(BaseModel):
    template_code: Optional[str] = Field(None, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    certificate_category: str = Field(..., description="Residency, Bonafide, Admission, Fee_Payment, No_Dues, Leaving, Conduct, Accommodation, Service, Employment, Sports_Participation, Event_Participation, General")
    institution_id: Optional[int] = Field(None, gt=0)
    header_text: Optional[str] = Field("", max_length=500)
    body_template: str = Field(..., min_length=10)
    footer_text: Optional[str] = Field("", max_length=500)
    terms_conditions: Optional[str] = Field("", max_length=1000)
    default_validity_days: int = Field(365, ge=0)
    requires_approval: bool = Field(True)
    default_signatory_id: Optional[int] = Field(None, gt=0)
    is_active: bool = Field(True)


class CertificateTemplateUpdate(BaseModel):
    name: Optional[str] = None
    certificate_category: Optional[str] = None
    institution_id: Optional[int] = None
    header_text: Optional[str] = None
    body_template: Optional[str] = None
    footer_text: Optional[str] = None
    terms_conditions: Optional[str] = None
    default_validity_days: Optional[int] = None
    requires_approval: Optional[bool] = None
    default_signatory_id: Optional[int] = None
    is_active: Optional[bool] = None


class CertificateTemplateResponse(BaseModel):
    id: int
    template_code: str
    name: str
    certificate_category: str
    institution_id: Optional[int] = None
    header_text: Optional[str] = ""
    body_template: str
    footer_text: Optional[str] = ""
    terms_conditions: Optional[str] = ""
    default_validity_days: int
    requires_approval: bool
    default_signatory_id: Optional[int] = None
    default_signatory_name: Optional[str] = ""
    is_active: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 9. CERTIFICATE ISSUANCE & REGISTRY
# =============================================================================

class CertificateGenerateCreate(BaseModel):
    template_id: int = Field(..., gt=0)
    owner_type: str = Field("Student", description="Student, Employee, General")
    owner_id: int = Field(..., gt=0)
    recipient_name: str = Field(..., min_length=2, max_length=150)
    source_module: str = Field(..., min_length=2, max_length=100)
    source_record_id: Optional[int] = Field(None, gt=0)
    issue_date: Optional[str] = Field(None, description="YYYY-MM-DD")
    expiry_date: Optional[str] = Field(None, description="YYYY-MM-DD")
    signatory_id: Optional[int] = Field(None, gt=0)
    context_data: Optional[Dict[str, Any]] = Field(default_factory=dict)


class CertificateRevokeRequest(BaseModel):
    revocation_reason: str = Field(..., min_length=5, max_length=500)


class CertificateResponse(BaseModel):
    id: int
    certificate_number: str
    certificate_type: str
    template_id: int
    template_name: Optional[str] = ""
    owner_type: str
    owner_id: int
    recipient_name: str
    source_module: str
    source_record_id: Optional[int] = None
    issue_date: str
    expiry_date: Optional[str] = None
    signatory_id: int
    signatory_name: Optional[str] = ""
    signatory_designation: Optional[str] = ""
    verification_code: str
    verification_url: str
    status: str
    revocation_reason: Optional[str] = ""
    revoked_by_user_id: Optional[int] = None
    revoked_at: Optional[str] = None
    file_path: Optional[str] = ""
    metadata_json: Optional[str] = "{}"
    issued_by_user_id: int
    created_at: Optional[str] = None


# =============================================================================
# 10. PUBLIC DIGITAL VERIFICATION (MINIMAL DISCLOSURE)
# =============================================================================

class PublicCertificateVerificationResponse(BaseModel):
    certificate_number: str
    certificate_type: str
    issuing_institution: str
    recipient_name: str
    issue_date: str
    expiry_date: Optional[str] = None
    status: str  # Valid, Revoked, Expired, Not_Found
    signatory_name: str
    signatory_designation: str
    verification_timestamp: str
    authenticity_verified: bool
    remarks: str


# =============================================================================
# 11. CERTIFICATE REQUESTS (SELF-SERVICE)
# =============================================================================

class CertificateRequestCreate(BaseModel):
    owner_type: str = Field("Student", description="Student, Employee")
    owner_id: int = Field(..., gt=0)
    template_id: int = Field(..., gt=0)
    purpose: str = Field(..., min_length=3, max_length=500)
    additional_details: Optional[str] = Field("", max_length=1000)


class CertificateRequestAction(BaseModel):
    action: str = Field(..., description="Approve, Reject")
    comments: Optional[str] = Field("", max_length=1000)


class CertificateRequestResponse(BaseModel):
    id: int
    request_code: str
    requester_user_id: int
    requester_name: Optional[str] = ""
    owner_type: str
    owner_id: int
    template_id: int
    template_name: Optional[str] = ""
    purpose: str
    additional_details: Optional[str] = ""
    status: str
    reviewer_user_id: Optional[int] = None
    reviewer_name: Optional[str] = ""
    review_comments: Optional[str] = ""
    generated_certificate_id: Optional[int] = None
    generated_certificate_number: Optional[str] = ""
    requested_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================================
# 12. RETENTION & DISPOSAL POLICIES
# =============================================================================

class DocumentRetentionPolicyCreate(BaseModel):
    policy_code: Optional[str] = Field(None, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    category_id: Optional[int] = Field(None, gt=0)
    retention_years: int = Field(..., ge=1, le=100)
    archival_action: str = Field("Archive", description="Archive, Dispose, Review_Required")
    legal_hold_supported: bool = Field(True)
    description: Optional[str] = Field("", max_length=500)
    is_active: bool = Field(True)


class DocumentRetentionPolicyResponse(BaseModel):
    id: int
    policy_code: str
    name: str
    category_id: Optional[int] = None
    category_name: Optional[str] = ""
    retention_years: int
    archival_action: str
    legal_hold_supported: bool
    description: Optional[str] = ""
    is_active: bool
    created_at: Optional[str] = None


class DocumentDisposalRequestCreate(BaseModel):
    document_id: int = Field(..., gt=0)
    policy_id: Optional[int] = Field(None, gt=0)
    justification: str = Field(..., min_length=5, max_length=1000)
    disposal_method: Optional[str] = Field("Secure_Digital_Purge", max_length=100)


class DocumentDisposalAction(BaseModel):
    action: str = Field(..., description="Approve, Reject, Execute")
    comments: Optional[str] = Field("", max_length=1000)


class DocumentDisposalResponse(BaseModel):
    id: int
    disposal_code: str
    document_id: int
    document_title: Optional[str] = ""
    policy_id: Optional[int] = None
    policy_name: Optional[str] = ""
    justification: str
    requested_by_user_id: int
    requested_by_name: Optional[str] = ""
    status: str
    approved_by_user_id: Optional[int] = None
    approved_by_name: Optional[str] = ""
    disposal_method: Optional[str] = "Secure_Digital_Purge"
    executed_at: Optional[str] = None
    created_at: Optional[str] = None


# =============================================================================
# 13. DASHBOARD METRICS & TELEMETRY
# =============================================================================

class DocumentDashboardMetricsResponse(BaseModel):
    total_documents: int
    active_documents: int
    verified_documents: int
    pending_verification: int
    rejected_documents: int
    requires_correction: int
    expiring_soon_30_days: int
    expired_documents: int
    total_certificates_issued: int
    active_certificates: int
    revoked_certificates: int
    pending_certificate_requests: int
    total_digital_verifications: int
    categories_breakdown: List[Dict[str, Any]]
    monthly_issuance_trend: List[Dict[str, Any]]
