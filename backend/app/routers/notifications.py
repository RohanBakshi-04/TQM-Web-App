"""Notification REST API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Delivery, Multi-Channel Auditing & Sub-10ms In-App SLA
Milestone: Module 4.21 — Centralized Notification Engine: Email, SMS, Push & In-App (Phase 36)
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, Path, status

from backend.app.models.notification_dto import (
    NotificationResponse,
    NotificationListResponse,
    NotificationPreferenceDTO,
    NotificationPreferenceResponse,
    NotificationEventRegisterCreate,
    NotificationTemplateCreate,
    NotificationTemplatePreviewRequest,
    RecipientResolutionRequest,
    UnifiedNotificationDispatch,
    UserNotificationPreferenceV2DTO,
    BulkBroadcastCreate,
    BulkBroadcastApprovalRequest,
    NotificationAcknowledgmentRequest,
    ScheduledNotificationJobCreate,
    NotificationProviderConfigDTO
)
from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.notification_service import NotificationService

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications"])


# =========================================================================
# 1. IN-APP NOTIFICATIONS & LEGACY PREFERENCES (BACKWARD COMPATIBLE)
# =========================================================================
@router.get("", response_model=NotificationListResponse)
def list_notifications(
    category: Optional[str] = Query(None, description="Filter by notification category"),
    priority: Optional[str] = Query(None, description="Filter by notification priority"),
    is_read: Optional[bool] = Query(None, description="Filter read or unread notifications"),
    search: Optional[str] = Query(None, description="Search in title or message text"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> NotificationListResponse:
    """Retrieve paginated notifications for the authenticated user with Q05 < 10ms SLA."""
    user_id = current_user.get("user_id") or current_user.get("id")
    return NotificationService.get_user_notifications(
        user_id=user_id,
        category=category,
        priority=priority,
        is_read=is_read,
        search=search,
        page=page,
        page_size=page_size
    )


@router.get("/unread-count")
def get_unread_notification_count(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Retrieve ultra-fast unread notification badge count."""
    user_id = current_user.get("user_id") or current_user.get("id")
    count = NotificationService.get_unread_count(user_id=user_id)
    return {"unread_count": count}


@router.post("/{notification_id}/read")
def mark_notification_as_read(
    notification_id: int = Path(..., ge=1, description="Notification ID to mark as read"),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Mark a notification as read with strict user isolation."""
    user_id = current_user.get("user_id") or current_user.get("id")
    success = NotificationService.mark_as_read(notification_id=notification_id, user_id=user_id)
    return {"success": success, "notification_id": notification_id}


@router.post("/read-all")
def mark_all_notifications_as_read(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Mark all unread notifications as read for the authenticated user."""
    user_id = current_user.get("user_id") or current_user.get("id")
    affected = NotificationService.mark_all_read(user_id=user_id)
    return {"success": True, "marked_read_count": affected}


@router.get("/preferences", response_model=NotificationPreferenceResponse)
def get_notification_preferences(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> NotificationPreferenceResponse:
    """Retrieve notification delivery preferences for the authenticated user."""
    user_id = current_user.get("user_id") or current_user.get("id")
    return NotificationService.get_preferences(user_id=user_id)


@router.put("/preferences", response_model=NotificationPreferenceResponse)
def update_notification_preferences(
    payload: NotificationPreferenceDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> NotificationPreferenceResponse:
    """Update notification delivery preferences for the authenticated user."""
    user_id = current_user.get("user_id") or current_user.get("id")
    return NotificationService.update_preferences(user_id=user_id, payload=payload)


# =========================================================================
# 2. PHASE 36: NOTIFICATION EVENT REGISTRY
# =========================================================================
@router.post("/events", status_code=status.HTTP_201_CREATED)
def register_event(
    payload: NotificationEventRegisterCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register a new institutional notification event type."""
    return NotificationService.register_event(payload, current_user)


@router.get("/events")
def list_events(
    source_module: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List registered notification events across modules."""
    return NotificationService.list_events(source_module)


# =========================================================================
# 3. PHASE 36: TEMPLATE MANAGEMENT (MULTILINGUAL EN/HI)
# =========================================================================
@router.post("/templates", status_code=status.HTTP_201_CREATED)
def create_template(
    payload: NotificationTemplateCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a new versioned multilingual template."""
    return NotificationService.create_template(payload, current_user)


@router.get("/templates")
def list_templates(
    event_code: Optional[str] = Query(None),
    language: Optional[str] = Query(None),
    channel: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List approved notification templates."""
    return NotificationService.list_templates(event_code, language, channel)


@router.post("/templates/preview")
def preview_template(
    payload: NotificationTemplatePreviewRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Safely render template preview substituting {{variables}}."""
    return NotificationService.preview_template(payload)


# =========================================================================
# 4. PHASE 36: RECIPIENT RESOLUTION & UNIFIED DISPATCH
# =========================================================================
@router.post("/recipients/resolve")
def resolve_recipients(
    payload: RecipientResolutionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Resolve recipients based on scope, boundary, and active status."""
    return NotificationService.resolve_recipients(payload)


@router.post("/dispatch", status_code=status.HTTP_202_ACCEPTED)
def dispatch_notification(
    payload: UnifiedNotificationDispatch,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Unified dispatch: resolve templates, validate preferences, and enqueue notifications."""
    return NotificationService.dispatch_notification(payload, current_user)


@router.post("/queue/process")
def process_queued_notifications(
    limit: int = Query(50, ge=1, le=500),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Trigger background delivery worker to process queued notifications."""
    return NotificationService.process_queued_notifications(limit)


@router.post("/queue/{queue_id}/retry")
def retry_failed_notification(
    queue_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Manually re-arm a failed or dead-letter notification for retry."""
    return NotificationService.retry_failed_notification(queue_id, current_user)


@router.delete("/queue/{queue_id}")
def cancel_queued_notification(
    queue_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Cancel a pending notification in queue."""
    return NotificationService.cancel_queued_notification(queue_id, current_user)


# =========================================================================
# 5. PHASE 36: USER PREFERENCES V2 (LANGUAGE & QUIET HOURS)
# =========================================================================
@router.get("/preferences/v2")
def get_user_preferences_v2(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get rich preferences including preferred language and quiet hours."""
    user_id = current_user.get("user_id") or current_user.get("id")
    return NotificationService.get_user_preferences_v2(user_id)


@router.put("/preferences/v2")
def update_user_preferences_v2(
    payload: UserNotificationPreferenceV2DTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update rich preferences v2 for authenticated user."""
    user_id = current_user.get("user_id") or current_user.get("id")
    return NotificationService.update_user_preferences_v2(user_id, payload)


# =========================================================================
# 6. PHASE 36: BULK BROADCAST CAMPAIGNS
# =========================================================================
@router.post("/campaigns", status_code=status.HTTP_201_CREATED)
def create_bulk_broadcast(
    payload: BulkBroadcastCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create mass messaging campaign with approval gates for batches > 100."""
    return NotificationService.create_bulk_broadcast(payload, current_user)


@router.post("/campaigns/{campaign_id}/approval")
def approve_bulk_broadcast(
    campaign_id: int = Path(..., ge=1),
    payload: BulkBroadcastApprovalRequest = ...,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Approve or reject a pending mass broadcast campaign."""
    return NotificationService.approve_bulk_broadcast(campaign_id, payload, current_user)


# =========================================================================
# 7. PHASE 36: ACKNOWLEDGMENT TRACKING
# =========================================================================
@router.post("/acknowledge")
def acknowledge_notification(
    payload: NotificationAcknowledgmentRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Confirm user receipt acknowledgment for critical alerts."""
    return NotificationService.acknowledge_notification(payload, current_user)


# =========================================================================
# 8. PHASE 36: SCHEDULED NOTIFICATION JOBS
# =========================================================================
@router.post("/scheduled-jobs", status_code=status.HTTP_201_CREATED)
def schedule_notification_job(
    payload: ScheduledNotificationJobCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register an automated reminder job."""
    return NotificationService.schedule_notification_job(payload, current_user)


@router.post("/scheduled-jobs/{job_id}/execute")
def execute_scheduled_job(
    job_id: int = Path(..., ge=1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Trigger immediate execution of a scheduled job."""
    return NotificationService.execute_scheduled_job(job_id, current_user)


# =========================================================================
# 9. PHASE 36: PROVIDER MANAGEMENT
# =========================================================================
@router.post("/providers", status_code=status.HTTP_201_CREATED)
def configure_provider(
    payload: NotificationProviderConfigDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Configure external communication provider with masked secret protection."""
    return NotificationService.configure_provider(payload, current_user)


@router.get("/providers")
def list_providers(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List communication providers and health statuses."""
    return NotificationService.list_providers()


# =========================================================================
# 10. PHASE 36: DASHBOARD & ANALYTICAL REPORTS
# =========================================================================
@router.get("/dashboard/metrics")
def get_notification_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve measured administrative notification metrics."""
    return NotificationService.get_notification_dashboard_metrics()


@router.get("/reports/{report_name}")
def get_analytics_report(
    report_name: str = Path(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve one of the 18 pre-built notification analytical reports."""
    return NotificationService.get_analytics_report(report_name)
