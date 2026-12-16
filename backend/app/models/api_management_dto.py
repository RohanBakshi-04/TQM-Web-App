"""
Module 4.36: API Management, Versioning & External Integration DTOs

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time Reduction & Standardized Integration Protocols
Phase 51 / Module 4.36: API Management, Versioning & External Integration
"""

from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime


# =============================================================================
# 1. STANDARD API RESPONSE & ERROR ENVELOPES
# =============================================================================

class APIResponseEnvelope(BaseModel):
    """Universal standard JSON response structure for HMS API endpoints."""
    success: bool = Field(True, description="Indicates whether the request was successful")
    data: Optional[Any] = Field(None, description="Response payload")
    meta: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Pagination and filter metadata")
    correlation_id: str = Field(..., description="Unique request tracing correlation ID")
    timestamp: str = Field(..., description="UTC ISO-8601 response timestamp")


class APIErrorDetail(BaseModel):
    """Detailed error object inside standard error responses."""
    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error explanation")
    field: Optional[str] = Field(None, description="Payload field associated with error")


class APIErrorEnvelope(BaseModel):
    """Standard JSON error structure for HMS API responses."""
    success: bool = Field(False, description="Always false for error responses")
    error: APIErrorDetail = Field(..., description="Error details")
    request_id: str = Field(..., description="Request tracking correlation ID")
    timestamp: str = Field(..., description="UTC ISO-8601 error timestamp")


class PaginationParams(BaseModel):
    """Standard pagination and sorting parameters."""
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(25, ge=1, le=500, description="Items per page")
    sort_by: Optional[str] = Field(None, description="Field name to sort by")
    sort_order: Optional[str] = Field("asc", pattern="^(asc|desc)$", description="Sort direction")
    search: Optional[str] = Field(None, description="Global search query string")


# =============================================================================
# 2. API KEY MANAGEMENT DTOs
# =============================================================================

class APIKeyCreateDTO(BaseModel):
    """Request payload to generate a new M2M API key."""
    key_name: str = Field(..., min_length=3, max_length=100, description="Human descriptive name for the API key")
    client_type: str = Field(
        "External_Service",
        pattern="^(External_Service|Mobile_App|Integration_Partner|Hardware_Agent|Institutional_System)$",
        description="Type of API consumer"
    )
    institution_id: Optional[int] = Field(None, description="Optional target institution boundary")
    scopes: List[str] = Field(default_factory=lambda: ["api.read"], description="Allowed permission scopes")
    rate_limit_per_minute: int = Field(60, ge=1, le=10000, description="Max requests permitted per minute")
    ip_whitelist: Optional[str] = Field(None, description="Comma-separated IPv4/IPv6 addresses permitted to use key")
    expires_in_days: Optional[int] = Field(365, ge=1, le=1825, description="Key validity period in days")


class APIKeyResponseDTO(BaseModel):
    """Public representation of an active API key (without plaintext secret)."""
    id: int
    key_name: str
    client_type: str
    key_prefix: str
    institution_id: Optional[int]
    scopes: List[str]
    rate_limit_per_minute: int
    ip_whitelist: Optional[str]
    is_active: bool
    expires_at: Optional[str]
    revoked_at: Optional[str]
    revocation_reason: Optional[str]
    last_used_at: Optional[str]
    last_used_ip: Optional[str]
    created_at: str


class APIKeyCreatedResultDTO(BaseModel):
    """Initial generation response returning the plaintext API secret (returned ONCE)."""
    api_key_id: int
    key_name: str
    key_prefix: str
    raw_api_key: str = Field(..., description="Plaintext API key secret. Shown ONCE upon generation.")
    scopes: List[str]
    expires_at: Optional[str]
    warning: str = "Please securely store this key now. It will never be displayed again."


class APIKeyRevokeDTO(BaseModel):
    """Request payload to revoke an active API key."""
    reason: str = Field(..., min_length=5, max_length=255, description="Administrative justification for revocation")


class APIKeyRotateResultDTO(BaseModel):
    """Rotation response returning the new plaintext API key."""
    old_key_id: int
    new_key_id: int
    key_name: str
    key_prefix: str
    raw_api_key: str
    expires_at: Optional[str]


# =============================================================================
# 3. EXTERNAL INTEGRATION DTOs
# =============================================================================

class ExternalIntegrationCreateDTO(BaseModel):
    """Register a new external service integration adapter."""
    integration_code: str = Field(..., min_length=3, max_length=50, pattern="^[A-Z0-9_-]+$")
    name: str = Field(..., min_length=3, max_length=150)
    category: str = Field(..., pattern="^(Communication|Payments|Identity|Hardware|Institutional)$")
    provider_name: str = Field(..., min_length=2, max_length=100)
    purpose: str = Field(..., min_length=5, max_length=255)
    connection_status: str = Field("Unconfigured", pattern="^(Configured|Unconfigured|Connected|Disconnected|Error)$")
    config_status: str = Field("Draft", pattern="^(Active|Draft|Disabled)$")
    auth_method: str = Field("None", pattern="^(API_Key|OAuth2|HMAC_Signature|Basic|None)$")
    endpoint_url: Optional[str] = Field(None, max_length=500)
    config_payload: Optional[Dict[str, Any]] = Field(default_factory=dict)
    supported_operations: List[str] = Field(default_factory=list)


class ExternalIntegrationUpdateDTO(BaseModel):
    """Update configuration or state of an existing integration adapter."""
    name: Optional[str] = None
    purpose: Optional[str] = None
    connection_status: Optional[str] = None
    config_status: Optional[str] = None
    auth_method: Optional[str] = None
    endpoint_url: Optional[str] = None
    config_payload: Optional[Dict[str, Any]] = None
    supported_operations: Optional[List[str]] = None
    health_status: Optional[str] = None


class ExternalIntegrationResponseDTO(BaseModel):
    """Public details of an external integration adapter."""
    id: int
    integration_code: str
    name: str
    category: str
    provider_name: str
    purpose: str
    connection_status: str
    config_status: str
    auth_method: str
    endpoint_url: Optional[str]
    supported_operations: List[str]
    last_successful_sync: Optional[str]
    last_failure_reason: Optional[str]
    health_status: str
    circuit_breaker_state: str
    failure_count: int
    created_at: str
    updated_at: str


class IntegrationSyncTriggerDTO(BaseModel):
    """Trigger an on-demand operation against an integration adapter."""
    operation: str = Field(..., description="Action to execute, e.g., 'test_connection', 'sync_roster'")
    payload: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Parameters for operation")


# =============================================================================
# 4. WEBHOOK MANAGEMENT DTOs
# =============================================================================

class WebhookEndpointCreateDTO(BaseModel):
    """Register an outbound webhook subscription."""
    target_url: str = Field(..., description="Destination HTTPS URL receiving webhooks")
    description: Optional[str] = Field("", max_length=255)
    event_subscriptions: List[str] = Field(
        ...,
        min_length=1,
        description="Event types to subscribe to, e.g. ['student.admitted', 'payment.received']"
    )
    secret_key: Optional[str] = Field(None, min_length=16, description="Optional custom HMAC secret key")
    max_retries: int = Field(3, ge=0, le=10)
    timeout_seconds: int = Field(5, ge=1, le=30)


class WebhookEndpointResponseDTO(BaseModel):
    """Details of a registered outbound webhook endpoint."""
    id: int
    target_url: str
    description: str
    event_subscriptions: List[str]
    secret_key_preview: str
    status: str
    max_retries: int
    timeout_seconds: int
    failure_count: int
    last_delivery_at: Optional[str]
    created_at: str


class WebhookTestTriggerDTO(BaseModel):
    """Simulate an outbound event delivery to an active webhook."""
    event_type: str = Field("test.ping", description="Event name to simulate")
    custom_payload: Optional[Dict[str, Any]] = Field(default_factory=dict)


class InboundWebhookReceiveDTO(BaseModel):
    """Inbound webhook event receipt model."""
    event_id: str = Field(..., description="Unique event identifier from external provider")
    event_type: str = Field(..., description="Provider event classification")
    timestamp: int = Field(..., description="UNIX epoch timestamp from provider")
    data: Dict[str, Any] = Field(default_factory=dict, description="Raw event payload")


# =============================================================================
# 5. API VERSIONING & METADATA DTOs
# =============================================================================

class APIVersionInfoDTO(BaseModel):
    """Version metadata and lifecycle status."""
    version: str
    status: str = Field(..., pattern="^(ACTIVE|DEPRECATED|SUNSET|PLANNED)$")
    release_date: str
    deprecation_date: Optional[str] = None
    sunset_date: Optional[str] = None
    documentation_url: str
    migration_guide_url: Optional[str] = None
    supported_protocols: List[str] = ["REST", "OpenAPI 3.1"]


class APIVersionCatalogDTO(BaseModel):
    """Complete version catalog of HMS APIs."""
    current_version: str = "v1"
    available_versions: List[APIVersionInfoDTO]
    deprecation_policy_summary: str
