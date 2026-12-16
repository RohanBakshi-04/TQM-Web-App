"""
Module 4.36: Centralized API Management, Versioning & External Integration Router

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time Reduction & Standardized Integration Protocols
Phase 51 / Module 4.36: API Management, Versioning & External Integration
"""

import uuid
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Request, status
from fastapi.responses import JSONResponse

from backend.app.models.api_management_dto import (
    APIKeyCreateDTO, APIKeyRevokeDTO, ExternalIntegrationCreateDTO,
    ExternalIntegrationUpdateDTO, IntegrationSyncTriggerDTO, WebhookEndpointCreateDTO,
    WebhookTestTriggerDTO, InboundWebhookReceiveDTO, PaginationParams
)
from backend.app.services.api_management_service import APIManagementService
from backend.app.routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/api-management", tags=["API Management & External Integration"])

_service: Optional[APIManagementService] = None

def get_api_service() -> APIManagementService:
    global _service
    if _service is None:
        _service = APIManagementService()
    return _service


def get_correlation_id(x_correlation_id: Optional[str] = Header(None)) -> str:
    """Extracts or mints an enterprise request correlation ID."""
    if x_correlation_id:
        return x_correlation_id
    return f"REQ-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"


# =============================================================================
# 1. API VERSIONING & METADATA
# =============================================================================

@router.get(
    "/versions",
    summary="Get API Version Catalog & Deprecation Roadmap",
    description="Returns supported API versions, active/deprecated lifecycles, and sunset schedule."
)
def get_version_catalog(
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    data = service.get_version_catalog()
    return {
        "success": True,
        "data": data,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# =============================================================================
# 2. API TELEMETRY & MANAGEMENT DASHBOARD
# =============================================================================

@router.get(
    "/dashboard",
    summary="API Management & Integration Health Dashboard",
    description="Inspects real-time M2M request volumes, integration adapter states, and webhook health."
)
def get_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    stats = service.get_api_analytics_dashboard()
    return {
        "success": True,
        "data": stats,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# =============================================================================
# 3. M2M API KEY MANAGEMENT ENDPOINTS
# =============================================================================

@router.post(
    "/keys",
    status_code=status.HTTP_201_CREATED,
    summary="Generate Machine-to-Machine API Key",
    description="Issues a cryptographically secure API key. Secret is returned ONCE."
)
def create_api_key(
    dto: APIKeyCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    user_id = current_user.get("id")
    result = service.create_api_key(dto, created_by=user_id)
    return {
        "success": True,
        "data": result,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get(
    "/keys",
    summary="List Registered API Keys",
    description="Lists active and revoked M2M API keys with prefix masking and pagination."
)
def list_api_keys(
    institution_id: Optional[int] = Query(None),
    is_active: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=500),
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    keys = service.list_api_keys(institution_id, is_active, page, page_size)
    return {
        "success": True,
        "data": keys["items"],
        "meta": {
            "total": keys["total"],
            "page": keys["page"],
            "page_size": keys["page_size"]
        },
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.post(
    "/keys/{key_id}/revoke",
    summary="Revoke API Key Immediately",
    description="Deactivates an API key with an administrative reason."
)
def revoke_api_key(
    key_id: int,
    dto: APIKeyRevokeDTO,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    try:
        user_id = current_user.get("id")
        res = service.revoke_api_key(key_id, reason=dto.reason, revoked_by=user_id)
        return {
            "success": True,
            "data": res,
            "correlation_id": correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/keys/{key_id}/rotate",
    summary="Rotate API Key",
    description="Revokes the existing key and generates a replacement preserving configuration."
)
def rotate_api_key(
    key_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    try:
        user_id = current_user.get("id")
        res = service.rotate_api_key(key_id, user_id=user_id)
        return {
            "success": True,
            "data": res,
            "correlation_id": correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# 4. EXTERNAL INTEGRATION ADAPTER ENDPOINTS
# =============================================================================

@router.get(
    "/integrations",
    summary="List External Service Integration Adapters",
    description="Retrieves the centralized integration registry across all 5 operational categories."
)
def list_integrations(
    category: Optional[str] = Query(None, pattern="^(Communication|Payments|Identity|Hardware|Institutional)$"),
    connection_status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    items = service.list_integrations(category, connection_status)
    return {
        "success": True,
        "data": items,
        "meta": {"count": len(items)},
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get(
    "/integrations/{code}",
    summary="Get Integration Adapter Details",
    description="Retrieves configuration and health status of a specific integration adapter."
)
def get_integration(
    code: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    try:
        item = service.get_integration(code)
        return {
            "success": True,
            "data": item,
            "correlation_id": correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/integrations/{code}/sync",
    summary="Execute Adapter Operation or Connectivity Test",
    description="Dispatches an on-demand operation to the integration adapter with circuit breaker safety."
)
def sync_integration(
    code: str,
    dto: IntegrationSyncTriggerDTO,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    try:
        res = service.execute_adapter_operation(code, dto.operation, dto.payload, correlation_id)
        return {
            "success": res["success"],
            "data": res,
            "correlation_id": correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# 5. WEBHOOK MANAGEMENT ENDPOINTS
# =============================================================================

@router.get(
    "/webhooks/endpoints",
    summary="List Outbound Webhook Subscriptions",
    description="Lists registered webhook destination endpoints."
)
def list_webhook_endpoints(
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    conn = service._get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM webhook_endpoints ORDER BY id DESC;")
    rows = cur.fetchall()
    conn.close()

    items = []
    import json
    for r in rows:
        items.append({
            "id": r["id"],
            "target_url": r["target_url"],
            "description": r["description"],
            "event_subscriptions": json.loads(r["event_subscriptions"]) if r["event_subscriptions"] else [],
            "status": r["status"],
            "max_retries": r["max_retries"],
            "timeout_seconds": r["timeout_seconds"],
            "failure_count": r["failure_count"],
            "last_delivery_at": r["last_delivery_at"],
            "created_at": r["created_at"]
        })

    return {
        "success": True,
        "data": items,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.post(
    "/webhooks/endpoints",
    status_code=status.HTTP_201_CREATED,
    summary="Register Webhook Endpoint Subscription",
    description="Creates an outbound webhook subscription with HMAC signing."
)
def register_webhook_endpoint(
    dto: WebhookEndpointCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    user_id = current_user.get("id")
    result = service.register_webhook_endpoint(dto, created_by=user_id)
    return {
        "success": True,
        "data": result,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.post(
    "/webhooks/test-dispatch",
    summary="Simulate Outbound Webhook Event Dispatch",
    description="Simulates dispatch of an event to all subscribed endpoints and logs delivery outcome."
)
def test_dispatch_webhook(
    dto: WebhookTestTriggerDTO,
    current_user: Dict[str, Any] = Depends(get_current_user),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    payload = dto.custom_payload or {"event": dto.event_type, "triggered_by": current_user.get("username", "admin")}
    deliveries = service.dispatch_webhook_event(dto.event_type, payload)
    return {
        "success": True,
        "data": {
            "dispatched_count": len(deliveries),
            "deliveries": deliveries
        },
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.post(
    "/webhooks/inbound/{provider}",
    summary="Receive Signed Inbound External Webhook",
    description="Processes and validates incoming webhooks with timestamp freshness and HMAC replay protection."
)
def receive_inbound_webhook(
    provider: str,
    payload: InboundWebhookReceiveDTO,
    x_signature: str = Header(..., description="HMAC-SHA256 signature"),
    x_timestamp: int = Header(..., description="UNIX epoch timestamp"),
    service: APIManagementService = Depends(get_api_service),
    correlation_id: str = Depends(get_correlation_id)
):
    result = service.process_inbound_webhook(
        provider=provider,
        event_id=payload.event_id,
        payload=payload.data,
        signature=x_signature,
        timestamp=x_timestamp
    )
    if not result["accepted"]:
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error": {
                    "code": "WEBHOOK_VALIDATION_FAILED",
                    "message": result["reason"]
                },
                "correlation_id": correlation_id,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )

    return {
        "success": True,
        "data": result,
        "correlation_id": correlation_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
