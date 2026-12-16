"""Notification Data Transfer Objects (DTOs).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Delivery, Multi-Channel Auditing & Sub-10ms In-App SLA
Milestone: Module 4.21 — Centralized Notification Engine: Email, SMS, Push & In-App (Phase 36)
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


# =========================================================================
# 1. LEGACY BACKWARD COMPATIBLE MODELS
# =========================================================================
class NotificationCreate(BaseModel):
    user_id: int
    title: str = Field(..., min_length=2, max_length=150)
    message: str = Field(..., min_length=2, max_length=1000)
    category: str = Field("general", max_length=50)
    priority: str = Field("Normal", pattern="^(Low|Normal|High|Critical)$")
    notification_type: str = Field("info", pattern="^(info|warning|alert|success)$")
    related_entity_type: Optional[str] = Field("", max_length=50)
    related_entity_id: Optional[str] = Field("", max_length=50)
    event_key: Optional[str] = Field("", max_length=150)
    delivery_channel: str = Field("in_app", pattern="^(in_app|email|browser|sms|push)$")


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    category: str
    priority: str
    notification_type: str
    is_read: bool
    read_at: Optional[str] = None
    related_entity_type: Optional[str] = ""
    related_entity_id: Optional[str] = ""
    event_key: Optional[str] = ""
    delivery_channel: str = "in_app"
    created_at: str


class NotificationListResponse(BaseModel):
    items: List[NotificationResponse]
    total: int
    page: int
    page_size: int
    unread_count: int


class NotificationPreferenceDTO(BaseModel):
    in_app_enabled: bool = True
    email_enabled: bool = False
    browser_enabled: bool = False
    disabled_categories: List[str] = Field(default_factory=list)


class NotificationPreferenceResponse(NotificationPreferenceDTO):
    user_id: int
    updated_at: Optional[str] = None


# =========================================================================
# 2. PHASE 36: EVENT REGISTRY MODELS
# =========================================================================
class NotificationEventRegisterCreate(BaseModel):
    event_code: str = Field(..., min_length=3, max_length=80, description="Unique event code (e.g. STUDENT_ADMISSION_APPROVED)")
    event_name: str = Field(..., min_length=3, max_length=120, description="Descriptive event name")
    source_module: str = Field(..., description="Student_Management, Attendance_Movement, Finance, HR_Payroll, Procurement, Facilities, Student_Welfare, Security_Emergency")
    default_priority: Optional[str] = Field("Normal", pattern="^(Critical|High|Normal|Low)$")
    allowed_channels: Optional[str] = Field("in_app,email,sms,push", description="Comma-separated allowed channels")
    default_template_code: Optional[str] = Field(None, description="Linked default template code")
    is_mandatory: Optional[bool] = Field(False, description="Whether this event overrides user quiet hours/category disablement")


# =========================================================================
# 3. PHASE 36: TEMPLATE MANAGEMENT MODELS
# =========================================================================
class NotificationTemplateCreate(BaseModel):
    template_code: str = Field(..., min_length=3, max_length=80, description="Unique template code (e.g. TPL-FEE-INV-EN)")
    event_code: str = Field(..., min_length=3, max_length=80, description="Linked event code")
    channel: str = Field(..., pattern="^(in_app|email|sms|push)$")
    language: Optional[str] = Field("en", pattern="^(en|hi)$", description="Template language: en or hi")
    subject: Optional[str] = Field(None, max_length=200, description="Subject line for email/push")
    body_template: str = Field(..., min_length=5, description="Template body with {{variable}} placeholders")
    supported_variables: Optional[List[str]] = Field(default_factory=list, description="List of recognized placeholder variables")


class NotificationTemplateUpdate(BaseModel):
    subject: Optional[str] = Field(None, max_length=200)
    body_template: Optional[str] = Field(None, min_length=5)
    supported_variables: Optional[List[str]] = None
    status: Optional[str] = Field(None, pattern="^(Draft|Under_Review|Active|Archived)$")


class NotificationTemplatePreviewRequest(BaseModel):
    body_template: str = Field(..., min_length=3)
    subject: Optional[str] = None
    variables: Dict[str, Any] = Field(default_factory=dict)


# =========================================================================
# 4. PHASE 36: RECIPIENT RESOLUTION & UNIFIED DISPATCH MODELS
# =========================================================================
class RecipientResolutionRequest(BaseModel):
    recipient_type: str = Field(..., pattern="^(Single_User|Student_Cohort|Department|Hostel_Residents|Role_Group|Guardian)$")
    target_id: Optional[int] = Field(None, description="User ID, Student ID, Department ID, or Hostel ID")
    target_role: Optional[str] = Field(None, description="Role name if role-group targeting")
    hostel_id: Optional[int] = Field(None, description="Hostel boundary")


class UnifiedNotificationDispatch(BaseModel):
    event_code: str = Field(..., min_length=3, description="Event registry code")
    recipient_user_ids: List[int] = Field(..., min_length=1, description="Resolved target recipient user IDs")
    priority: Optional[str] = Field("Normal", pattern="^(Critical|High|Normal|Low)$")
    channels: Optional[List[str]] = Field(default_factory=lambda: ["in_app"], description="Selected channels")
    context_data: Dict[str, Any] = Field(default_factory=dict, description="Variables for template interpolation")
    idempotency_key: Optional[str] = Field(None, description="Unique idempotency key to prevent duplicate sends")
    requires_acknowledgment: Optional[bool] = Field(False, description="Whether recipient must confirm receipt")
    scheduled_for: Optional[datetime] = Field(None, description="Future timestamp for delayed execution")


# =========================================================================
# 5. PHASE 36: USER PREFERENCES V2 (MULTILINGUAL & QUIET HOURS)
# =========================================================================
class UserNotificationPreferenceV2DTO(BaseModel):
    preferred_language: Optional[str] = Field("en", pattern="^(en|hi)$")
    in_app_enabled: Optional[bool] = True
    email_enabled: Optional[bool] = True
    sms_enabled: Optional[bool] = True
    push_enabled: Optional[bool] = True
    quiet_hours_enabled: Optional[bool] = False
    quiet_hours_start: Optional[str] = Field("22:00", pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    quiet_hours_end: Optional[str] = Field("07:00", pattern="^([01]?[0-9]|2[0-3]):[0-5][0-9]$")
    category_overrides: Optional[Dict[str, bool]] = Field(default_factory=dict)


# =========================================================================
# 6. PHASE 36: BULK BROADCAST & CAMPAIGN MODELS
# =========================================================================
class BulkBroadcastCreate(BaseModel):
    campaign_code: Optional[str] = Field(None, description="Optional unique campaign code")
    title: str = Field(..., min_length=3, max_length=150)
    message_body: str = Field(..., min_length=5, max_length=2000)
    target_audience_type: str = Field(..., pattern="^(All_Students|All_Staff|Hostel_Specific|Floor_Specific|Role_Specific|Custom_List)$")
    target_hostel_id: Optional[int] = Field(None, description="Hostel ID if hostel-specific")
    target_role: Optional[str] = Field(None, description="Role name if role-specific")
    channels: Optional[List[str]] = Field(default_factory=lambda: ["in_app"])
    priority: Optional[str] = Field("Normal", pattern="^(Critical|High|Normal|Low)$")
    scheduled_at: Optional[datetime] = None


class BulkBroadcastApprovalRequest(BaseModel):
    approval_decision: str = Field(..., pattern="^(Approved|Rejected)$")
    rejection_reason: Optional[str] = None


# =========================================================================
# 7. PHASE 36: ACKNOWLEDGMENT & SCHEDULED JOB MODELS
# =========================================================================
class NotificationAcknowledgmentRequest(BaseModel):
    queue_id: Optional[int] = None
    notification_id: Optional[int] = None
    acknowledgment_method: Optional[str] = Field("In_App_Button", pattern="^(In_App_Button|Web_Portal|SMS_Reply|Warden_Confirmed)$")
    notes: Optional[str] = None


class ScheduledNotificationJobCreate(BaseModel):
    job_code: str = Field(..., min_length=3, max_length=80)
    job_title: str = Field(..., min_length=3, max_length=120)
    event_code: str = Field(..., min_length=3)
    recipient_filter: Dict[str, Any] = Field(default_factory=dict)
    schedule_type: Optional[str] = Field("One_Time", pattern="^(One_Time|Daily|Weekly|Monthly)$")
    execute_at: datetime = Field(..., description="Timestamp for job trigger")


# =========================================================================
# 8. PHASE 36: PROVIDER CONFIGURATION & QUEUE MANAGEMENT
# =========================================================================
class NotificationProviderConfigDTO(BaseModel):
    provider_type: str = Field(..., pattern="^(smtp|sms_gateway|web_push)$")
    provider_name: str = Field(..., min_length=3, max_length=80)
    endpoint_url: Optional[str] = None
    sender_identity: Optional[str] = None
    credentials: Dict[str, Any] = Field(default_factory=dict, description="Credentials to be securely masked before persistence")
    rate_limit_per_minute: Optional[int] = Field(120, ge=1)
    timeout_seconds: Optional[int] = Field(10, ge=1, le=60)
    is_active: Optional[bool] = True


class NotificationQueueRetryRequest(BaseModel):
    max_retries: Optional[int] = Field(3, ge=1, le=10)
    force_immediate: Optional[bool] = False
