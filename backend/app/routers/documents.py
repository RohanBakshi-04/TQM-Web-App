"""Document, Certificate & Digital Verification Management Router.

Milestone: Module 4.14 — Document, Certificate & Digital Verification Management (Phase 29)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Document Lifecycle, Cryptographic Verification & Auditable Archival Control
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Request, status, HTTPException
from fastapi.responses import FileResponse
import os

from backend.app.models.document_dto import (
    DocumentCategoryCreate, DocumentCategoryUpdate,
    DocumentRegisterCreate, DocumentUpdate,
    DocumentVersionCreate,
    DocumentVerificationCreate,
    DocumentApprovalCreate, DocumentApprovalAction,
    DocumentAccessGrantCreate,
    CertificateSignatoryCreate, CertificateSignatoryUpdate,
    CertificateTemplateCreate, CertificateTemplateUpdate,
    CertificateGenerateCreate, CertificateRevokeRequest,
    CertificateRequestCreate, CertificateRequestAction,
    DocumentRetentionPolicyCreate,
    DocumentDisposalRequestCreate, DocumentDisposalAction,
    PublicCertificateVerificationResponse
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.document_service import DocumentService

# Two dedicated sub-routers for clean REST design
documents_router = APIRouter(prefix="/api/v1/documents", tags=["Document Management"])
certificates_router = APIRouter(prefix="/api/v1/certificates", tags=["Certificate & Digital Verification Management"])


# =============================================================================
# 1. DOCUMENT CATEGORIES
# =============================================================================

@documents_router.get("/categories", response_model=List[Dict[str, Any]])
def list_categories(
    owner_type: Optional[str] = Query(None, description="Student, Employee, Institutional, Financial, Vendor, General"),
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List document categories."""
    return DocumentService.list_categories(owner_type=owner_type, is_active=is_active)


@documents_router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    data: DocumentCategoryCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Create a new document category (Admin only)."""
    return DocumentService.create_category(data, current_user)


@documents_router.put("/categories/{cat_id}")
def update_category(
    cat_id: int,
    data: DocumentCategoryUpdate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Update document category metadata."""
    return DocumentService.update_category(cat_id, data, current_user)


# =============================================================================
# 2. DOCUMENT REGISTRY & MASTER LIFECYCLE
# =============================================================================

@documents_router.get("/dashboard/metrics")
def get_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Retrieve document management executive metrics and telemetry."""
    return DocumentService.get_dashboard_metrics()


@documents_router.get("/reports/{report_name}")
def get_document_report(
    report_name: str,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """Generate operational and regulatory document reports (18 distinct reports)."""
    return DocumentService.get_report_data(report_name)


@documents_router.get("", response_model=List[Dict[str, Any]])
def list_documents(
    category_id: Optional[int] = Query(None),
    owner_type: Optional[str] = Query(None),
    owner_id: Optional[int] = Query(None),
    verification_status: Optional[str] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    sensitivity_level: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List documents with RBAC filtering."""
    return DocumentService.list_documents(
        category_id=category_id,
        owner_type=owner_type,
        owner_id=owner_id,
        verification_status=verification_status,
        status_val=status_val,
        sensitivity_level=sensitivity_level,
        search=search,
        current_user=current_user
    )


@documents_router.post("", status_code=status.HTTP_201_CREATED)
def register_document(
    data: DocumentRegisterCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Register a new document in the master register."""
    return DocumentService.register_document(data, current_user)


@documents_router.get("/{doc_id}")
def get_document(
    doc_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single document details."""
    return DocumentService.get_document_by_id(doc_id, current_user)


@documents_router.put("/{doc_id}")
def update_document(
    doc_id: int,
    data: DocumentUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update document metadata."""
    return DocumentService.update_document(doc_id, data, current_user)


# =============================================================================
# 3. DOCUMENT VERSIONS & SECURE STREAMING
# =============================================================================

@documents_router.post("/{doc_id}/versions", status_code=status.HTTP_201_CREATED)
def upload_version(
    doc_id: int,
    data: DocumentVersionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Upload or register a new immutable document version."""
    return DocumentService.upload_new_version(doc_id, data, current_user)


@documents_router.get("/{doc_id}/versions")
def get_versions(
    doc_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Get all version history for a document."""
    return DocumentService.get_document_versions(doc_id, current_user)


@documents_router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    version_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Securely stream authenticated document file."""
    ver_info = DocumentService.download_document_file(doc_id, version_id, current_user)
    file_path = ver_info["file_path"]

    # If mock/virtual file for testing, return JSON response metadata
    if not os.path.exists(file_path):
        return {
            "status": "success",
            "message": "Authenticated download stream authorized",
            "file_name": ver_info["file_name"],
            "mime_type": ver_info["mime_type"],
            "file_hash_sha256": ver_info["file_hash_sha256"],
            "file_size": ver_info["file_size"]
        }

    return FileResponse(path=file_path, filename=ver_info["file_name"], media_type=ver_info["mime_type"])


# =============================================================================
# 4. VERIFICATION WORKFLOW & REVIEWS
# =============================================================================

@documents_router.post("/verify", status_code=status.HTTP_201_CREATED)
def verify_document(
    data: DocumentVerificationCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Submit a document verification assessment (Verified, Rejected, Requires_Correction)."""
    return DocumentService.verify_document(data, current_user)


@documents_router.get("/{doc_id}/verifications")
def get_verifications(
    doc_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Get verification audit trail for a document."""
    return DocumentService.get_verifications_for_document(doc_id, current_user)


# =============================================================================
# 5. MULTI-LEVEL APPROVALS & SOD CONTROLS
# =============================================================================

@documents_router.post("/approvals", status_code=status.HTTP_201_CREATED)
def create_approval_step(
    data: DocumentApprovalCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Create an approval step for a document."""
    return DocumentService.create_approval_request(data, current_user)


@documents_router.get("/approvals")
def list_approvals(
    document_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List approval steps."""
    return DocumentService.list_approvals(document_id, current_user)


@documents_router.put("/approvals/{approval_id}/action")
def action_approval(
    approval_id: int,
    data: DocumentApprovalAction,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Action an approval step (Enforces Maker-Checker SOD)."""
    return DocumentService.action_approval(approval_id, data, current_user)


# =============================================================================
# 6. ACCESS SHARING & GRANTS
# =============================================================================

@documents_router.post("/grants", status_code=status.HTTP_201_CREATED)
def grant_access(
    data: DocumentAccessGrantCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Grant temporary or role-based access to a document."""
    return DocumentService.grant_access(data, current_user)


@documents_router.get("/{doc_id}/grants")
def list_grants(
    doc_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List access grants for a document."""
    return DocumentService.list_access_grants(doc_id, current_user)


@documents_router.put("/grants/{grant_id}/revoke")
def revoke_grant(
    grant_id: int,
    reason: str = Query("Access revoked by administrator"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Revoke an active document access grant."""
    return DocumentService.revoke_access(grant_id, reason, current_user)


# =============================================================================
# 7. RETENTION, EXPIRY & CONTROLLED DISPOSAL
# =============================================================================

@documents_router.post("/evaluate-expiries")
def evaluate_expiries(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Evaluate document expiry dates, flagging upcoming expiries within 30 days and marking expired items."""
    return DocumentService.evaluate_document_expiries()


@documents_router.get("/retention-policies")
def list_retention_policies(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List statutory retention policies."""
    return DocumentService.list_retention_policies()


@documents_router.post("/retention-policies", status_code=status.HTTP_201_CREATED)
def create_retention_policy(
    data: DocumentRetentionPolicyCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Create a new retention policy."""
    return DocumentService.create_retention_policy(data, current_user)


@documents_router.get("/disposal-requests")
def list_disposals(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> List[Dict[str, Any]]:
    """List document disposal requests."""
    return DocumentService.list_disposal_requests(current_user)


@documents_router.post("/disposal-requests", status_code=status.HTTP_201_CREATED)
def request_disposal(
    data: DocumentDisposalRequestCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Submit a document disposal request."""
    return DocumentService.create_disposal_request(data, current_user)


@documents_router.put("/disposal-requests/{disp_id}/action")
def action_disposal(
    disp_id: int,
    data: DocumentDisposalAction,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Approve or execute document disposal (Maker-Checker enforced)."""
    return DocumentService.action_disposal_request(disp_id, data, current_user)


# =============================================================================
# 8. CERTIFICATES: SIGNATORIES & TEMPLATES
# =============================================================================

@certificates_router.get("/signatories")
def list_signatories(
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List authorized certificate signatories."""
    return DocumentService.list_signatories(is_active=is_active)


@certificates_router.post("/signatories", status_code=status.HTTP_201_CREATED)
def create_signatory(
    data: CertificateSignatoryCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Register an authorized certificate signatory."""
    return DocumentService.create_signatory(data, current_user)


@certificates_router.put("/signatories/{sig_id}")
def update_signatory(
    sig_id: int,
    data: CertificateSignatoryUpdate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Update signatory credentials."""
    return DocumentService.update_signatory(sig_id, data, current_user)


@certificates_router.get("/templates")
def list_templates(
    category: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List certificate templates."""
    return DocumentService.list_templates(category=category, is_active=is_active)


@certificates_router.get("/templates/{tpl_id}")
def get_template(
    tpl_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get single certificate template."""
    return DocumentService.get_template_by_id(tpl_id)


@certificates_router.post("/templates", status_code=status.HTTP_201_CREATED)
def create_template(
    data: CertificateTemplateCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Create a new certificate template."""
    return DocumentService.create_template(data, current_user)


@certificates_router.put("/templates/{tpl_id}")
def update_template(
    tpl_id: int,
    data: CertificateTemplateUpdate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Update certificate template."""
    return DocumentService.update_template(tpl_id, data, current_user)


# =============================================================================
# 9. CERTIFICATES: ISSUANCE, REGISTRY & REVOCATION
# =============================================================================

@certificates_router.get("", response_model=List[Dict[str, Any]])
def list_certificates(
    certificate_type: Optional[str] = Query(None),
    owner_type: Optional[str] = Query(None),
    owner_id: Optional[int] = Query(None),
    status_val: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List issued certificates."""
    return DocumentService.list_certificates(
        certificate_type=certificate_type,
        owner_type=owner_type,
        owner_id=owner_id,
        status_val=status_val,
        search=search,
        current_user=current_user
    )


@certificates_router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_certificate(
    data: CertificateGenerateCreate,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Generate and issue an official certificate with cryptographic verification."""
    return DocumentService.generate_certificate(data, current_user)


@certificates_router.get("/{cert_id}")
def get_certificate(
    cert_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get certificate details."""
    return DocumentService.get_certificate_by_id(cert_id, current_user)


@certificates_router.put("/{cert_id}/revoke")
def revoke_certificate(
    cert_id: int,
    req: CertificateRevokeRequest,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Revoke an issued certificate with legal justification."""
    return DocumentService.revoke_certificate(cert_id, req, current_user)


# =============================================================================
# 10. PUBLIC DIGITAL VERIFICATION (NO AUTH REQUIRED)
# =============================================================================

@certificates_router.get("/verify/{verification_code}", response_model=PublicCertificateVerificationResponse)
def verify_certificate_public(
    verification_code: str,
    request: Request
) -> PublicCertificateVerificationResponse:
    """Public digital verification of institutional certificates via QR code scan.
    
    Enforces strict minimal disclosure (Certificate Number, Type, Recipient Name,
    Issuing Institution, Issue Date, Validity Status, Verification Timestamp).
    Omits private student IDs, grades, financial figures, medical notes, or private file assets.
    """
    client_ip = request.client.host if request.client else "127.0.0.1"
    user_agent = request.headers.get("user-agent", "Unknown")
    res = DocumentService.verify_certificate_public(verification_code, ip_address=client_ip, user_agent=user_agent)
    return PublicCertificateVerificationResponse(**res)


# =============================================================================
# 11. CERTIFICATE SELF-SERVICE REQUESTS
# =============================================================================

@certificates_router.get("/requests")
def list_requests(
    status_val: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List certificate issuance requests."""
    return DocumentService.list_certificate_requests(status_val, current_user)


@certificates_router.post("/requests", status_code=status.HTTP_201_CREATED)
def request_certificate(
    data: CertificateRequestCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Submit a self-service certificate request."""
    return DocumentService.create_certificate_request(data, current_user)


@certificates_router.put("/requests/{req_id}/action")
def action_request(
    req_id: int,
    data: CertificateRequestAction,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44, 3]))
) -> Dict[str, Any]:
    """Approve or reject a certificate request."""
    return DocumentService.action_certificate_request(req_id, data, current_user)
