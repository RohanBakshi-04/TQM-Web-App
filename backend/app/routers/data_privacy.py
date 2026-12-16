"""Module 4.33: Data Privacy, Consent, Retention & Personal Data Management Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q46 - Zero-Defect Privacy Governance, Consent Tracking & Personal Data Management
Phase: Phase 48 / 60 - Module 4.33
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Request, HTTPException, status
from pydantic import BaseModel

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.models.data_privacy_dto import (
    DataInventoryCreateDTO,
    ProcessingPurposeCreateDTO,
    ConsentCreateDTO,
    ConsentWithdrawDTO,
    PrivacyNoticeCreateDTO,
    NoticeAcknowledgeDTO,
    PrivacyRequestCreateDTO,
    PrivacyRequestReviewDTO,
    PrivacyRequestFulfillDTO,
    DataCorrectionCreateDTO,
    DataCorrectionReviewDTO,
    PrivacyIncidentCreateDTO,
    PrivacyIncidentUpdateDTO,
    ExportAuthorizationRequestDTO,
    ExportAuthorizationReviewDTO
)
from backend.app.services.data_privacy_service import DataPrivacyService

router = APIRouter(prefix="/api/v1/privacy", tags=["Data Privacy, Consent & Governance"])


# =============================================================================
# 1. PRIVACY DASHBOARD & INVENTORY
# =============================================================================

@router.get("/dashboard", response_model=Dict[str, Any])
def get_privacy_dashboard(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """Retrieve institutional privacy governance metrics and dashboard indicators."""
    return DataPrivacyService.get_privacy_dashboard_metrics()


@router.get("/inventory", response_model=List[Dict[str, Any]])
def list_personal_data_inventory(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """List registered personal data categories, processing bases, and classifications."""
    return DataPrivacyService.list_inventory()


@router.post("/inventory", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_personal_data_inventory_item(
    dto: DataInventoryCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
):
    """Register a new personal data category in the institutional inventory."""
    return DataPrivacyService.create_inventory_item(dto, current_user["id"])


@router.get("/purposes", response_model=List[Dict[str, Any]])
def list_processing_purposes(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve documented processing purposes."""
    return DataPrivacyService.list_purposes()


@router.post("/purposes", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_processing_purpose(
    dto: ProcessingPurposeCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
):
    """Register a new processing purpose."""
    return DataPrivacyService.create_purpose(dto, current_user["id"])


# =============================================================================
# 2. CONSENT MANAGEMENT
# =============================================================================

@router.get("/consents", response_model=List[Dict[str, Any]])
def list_consents(
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List consents. Non-admins may only view their own consent records."""
    is_admin = current_user.get("role_id") in (1, 2, 44)
    target_user_id = user_id if is_admin else current_user["id"]
    return DataPrivacyService.list_consents(user_id=target_user_id, status_filter=status_filter)


@router.get("/consents/me", response_model=List[Dict[str, Any]])
def get_my_consents(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve all consent records for the currently authenticated user."""
    return DataPrivacyService.list_consents(user_id=current_user["id"])


@router.post("/consents", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def record_consent(
    dto: ConsentCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a processing consent on behalf of self or ward."""
    return DataPrivacyService.create_consent(dto, current_user["id"])


@router.post("/consents/{consent_code}/withdraw", response_model=Dict[str, Any])
def withdraw_consent(
    consent_code: str,
    dto: ConsentWithdrawDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Withdraw an active processing consent."""
    is_admin = current_user.get("role_id") in (1, 2, 44)
    return DataPrivacyService.withdraw_consent(consent_code, current_user["id"], dto.withdrawal_reason, is_admin=is_admin)


@router.get("/consents/{consent_id}/history", response_model=List[Dict[str, Any]])
def get_consent_lifecycle_history(
    consent_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """View historical modifications and lifecycle events of a consent record."""
    return DataPrivacyService.get_consent_history(consent_id)


# =============================================================================
# 3. PRIVACY NOTICE MANAGEMENT
# =============================================================================

@router.get("/notices/active", response_model=Optional[Dict[str, Any]])
def get_active_privacy_notice():
    """Retrieve the active institutional privacy notice (publicly accessible)."""
    notice = DataPrivacyService.get_active_notice()
    if not notice:
        raise HTTPException(status_code=404, detail="No active privacy notice found.")
    return notice


@router.get("/notices", response_model=List[Dict[str, Any]])
def list_privacy_notices(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """List all registered privacy notice versions."""
    return DataPrivacyService.list_notices()


@router.post("/notices", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def publish_privacy_notice(
    dto: PrivacyNoticeCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
):
    """Publish a new institutional privacy notice version."""
    return DataPrivacyService.create_notice(dto, current_user["id"])


@router.post("/notices/{notice_id}/acknowledge", response_model=Dict[str, Any])
def acknowledge_privacy_notice(
    notice_id: int,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record resident acknowledgment of a privacy notice."""
    ip = request.client.host if request.client else "127.0.0.1"
    ua = request.headers.get("user-agent", "")
    return DataPrivacyService.acknowledge_notice(notice_id, current_user["id"], ip, ua)


# =============================================================================
# 4. PERSONAL DATA REQUESTS (DSR / DSAR)
# =============================================================================

@router.post("/requests", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def submit_personal_data_request(
    dto: PrivacyRequestCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a Data Subject Request (DSR) for Access, Rectification, Portability, or Erasure."""
    role_name = current_user.get("role_name", "student")
    email = current_user.get("email")
    return DataPrivacyService.submit_privacy_request(dto, current_user["id"], role_name, email)


@router.get("/requests", response_model=List[Dict[str, Any]])
def list_privacy_requests(
    status_filter: Optional[str] = Query(None, alias="status"),
    request_type: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """List privacy requests (Privacy Officer / Admin view)."""
    return DataPrivacyService.list_privacy_requests(status_filter=status_filter, request_type=request_type)


@router.get("/requests/me", response_model=List[Dict[str, Any]])
def get_my_privacy_requests(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List privacy requests submitted by the current user."""
    return DataPrivacyService.list_privacy_requests(requester_id=current_user["id"])


@router.get("/requests/{request_code}", response_model=Dict[str, Any])
def get_privacy_request_detail(
    request_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Fetch details of a single privacy request."""
    req = DataPrivacyService.get_privacy_request(request_code)
    # Validate access: requester or admin
    is_admin = current_user.get("role_id") in (1, 2, 22, 44)
    if not is_admin and req["requester_user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Forbidden: You cannot view another user's privacy request.")
    return req


@router.post("/requests/{request_code}/review", response_model=Dict[str, Any])
def review_privacy_request(
    request_code: str,
    dto: PrivacyRequestReviewDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Review and issue an authorized institutional decision on a privacy request."""
    return DataPrivacyService.review_privacy_request(request_code, dto, current_user["id"])


@router.post("/requests/{request_code}/fulfill", response_model=Dict[str, Any])
def fulfill_privacy_request(
    request_code: str,
    dto: PrivacyRequestFulfillDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Mark an approved privacy request as fulfilled with completion evidence."""
    return DataPrivacyService.fulfill_privacy_request(request_code, dto, current_user["id"])


# =============================================================================
# 5. DATA CORRECTION WORKFLOW
# =============================================================================

@router.post("/corrections", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def submit_data_correction(
    dto: DataCorrectionCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a structured personal data correction request."""
    return DataPrivacyService.submit_correction(dto, current_user["id"])


@router.post("/corrections/{correction_code}/review", response_model=Dict[str, Any])
def review_data_correction(
    correction_code: str,
    dto: DataCorrectionReviewDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Review and apply an authorized personal data correction with full audit logging."""
    return DataPrivacyService.review_and_apply_correction(correction_code, dto, current_user["id"])


# =========================================================================
# 6. PRIVACY INCIDENT MANAGEMENT
# =========================================================================

@router.post("/incidents", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def report_privacy_incident(
    dto: PrivacyIncidentCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 20, 22, 44]))
):
    """Report a potential personal data disclosure or privacy incident."""
    return DataPrivacyService.report_privacy_incident(dto, current_user["id"])


@router.get("/incidents", response_model=List[Dict[str, Any]])
def list_privacy_incidents(
    status_filter: Optional[str] = Query(None, alias="status"),
    scope_filter: Optional[str] = Query(None, alias="scope"),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """List recorded privacy incidents."""
    return DataPrivacyService.list_privacy_incidents(status_filter=status_filter, scope_filter=scope_filter)


@router.put("/incidents/{incident_code}", response_model=Dict[str, Any])
def update_privacy_incident(
    incident_code: str,
    dto: PrivacyIncidentUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Update containment, investigation, and status of a privacy incident."""
    return DataPrivacyService.update_privacy_incident(incident_code, dto, current_user["id"])


# =========================================================================
# 7. EXPORT GOVERNANCE & PORTABILITY
# =========================================================================

@router.post("/exports/request", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def request_export_authorization(
    dto: ExportAuthorizationRequestDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 6, 10, 44]))
):
    """Request authorization for bulk personal data export."""
    return DataPrivacyService.request_export_authorization(dto, current_user["id"])


@router.post("/exports/{export_code}/review", response_model=Dict[str, Any])
def review_export_authorization(
    export_code: str,
    dto: ExportAuthorizationReviewDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
):
    """Review and grant/reject export authorization."""
    return DataPrivacyService.review_export_authorization(export_code, dto, current_user["id"])


@router.get("/export-data/me", response_model=Dict[str, Any])
def export_my_personal_data(
    mask_sensitive: bool = Query(False, description="Whether to mask sensitive fields in export"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Generate a portable JSON export bundle of all personal data held for the authenticated user."""
    return DataPrivacyService.export_subject_portable_data(current_user["id"], mask_sensitive=mask_sensitive)
