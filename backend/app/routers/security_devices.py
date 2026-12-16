"""FastAPI Router for CCTV, Access Control, Biometric & QR Integration Module.

Milestone: Module 4.18 — CCTV, Access Control, Biometric & QR Integration (Phase 33)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Campus Security Invariants, Sub-10ms Gate Verification & Multi-Stakeholder Transparency
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Dict, Any, Optional

from backend.app.services.auth_dependencies import get_current_user
from backend.app.services.security_device_service import SecurityDeviceService
from backend.app.models.security_device_dto import (
    SecurityDeviceCreate,
    SecurityDeviceUpdate,
    DeviceHeartbeatReport,
    CCTVCameraCreate,
    CCTVCameraUpdate,
    CCTVFootageRequestCreate,
    CCTVFootageApproval,
    CCTVFootageExportRequest,
    AccessPointCreate,
    AccessPointUpdate,
    AccessPolicyCreate,
    AccessPolicyUpdate,
    AccessCardIssue,
    AccessCardRevoke,
    AccessCardLostReport,
    BiometricProfileCreate,
    BiometricSyncRequest,
    QRAccessVerifyRequest,
    DeviceEventIngestRequest,
    EmergencyOverrideCreate,
    EmergencyOverrideEnd,
    SecurityAlertAcknowledge,
    SecurityAlertResolve
)

router = APIRouter(prefix="/api/v1/security-devices", tags=["CCTV, Access Control & Biometric Devices"])


# =============================================================================
# 1. SECURITY DEVICES REGISTRY
# =============================================================================

@router.get("", status_code=status.HTTP_200_OK)
def list_devices(
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    active_only: bool = True,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return SecurityDeviceService.list_devices(category=category, status_filter=status_filter, active_only=active_only)


@router.post("", status_code=status.HTTP_201_CREATED)
def register_device(payload: SecurityDeviceCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.register_device(payload, current_user)


@router.post("/telemetry/heartbeat", status_code=status.HTTP_200_OK)
def report_device_heartbeat(payload: DeviceHeartbeatReport):
    return SecurityDeviceService.report_device_heartbeat(payload)


# =============================================================================
# 2. CCTV CAMERAS & RESTRICTED FOOTAGE ACCESS
# =============================================================================

@router.get("/cctv/cameras", status_code=status.HTTP_200_OK)
def list_cameras(category: Optional[str] = None, active_only: bool = True, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_cameras(category=category, active_only=active_only)


@router.post("/cctv/cameras", status_code=status.HTTP_201_CREATED)
def register_camera(payload: CCTVCameraCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.register_camera(payload, current_user)


@router.get("/cctv/cameras/{camera_id}", status_code=status.HTTP_200_OK)
def get_camera(camera_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.get_camera(camera_id)


@router.put("/cctv/cameras/{camera_id}", status_code=status.HTTP_200_OK)
def update_camera(camera_id: int, payload: CCTVCameraUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.update_camera(camera_id, payload, current_user)


@router.get("/cctv/cameras/{camera_id}/stream-token", status_code=status.HTTP_200_OK)
def get_camera_live_stream_token(camera_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.get_camera_live_stream_token(camera_id, current_user)


@router.post("/cctv/footage/requests", status_code=status.HTTP_201_CREATED)
def request_footage_access(payload: CCTVFootageRequestCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.request_footage_access(payload, current_user)


@router.get("/cctv/footage/requests", status_code=status.HTTP_200_OK)
def list_footage_requests(camera_id: Optional[int] = None, status_filter: Optional[str] = Query(None, alias="status"), current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_footage_requests(camera_id=camera_id, status_filter=status_filter)


@router.post("/cctv/footage/requests/{request_id}/adjudicate", status_code=status.HTTP_200_OK)
def adjudicate_footage_request(request_id: int, payload: CCTVFootageApproval, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.adjudicate_footage_request(request_id, payload, current_user)


@router.post("/cctv/footage/export", status_code=status.HTTP_200_OK)
def export_authorized_footage(payload: CCTVFootageExportRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.export_authorized_footage(payload, current_user)


# =============================================================================
# 3. ELECTRONIC ACCESS POINTS & POLICIES
# =============================================================================

@router.get("/access-points", status_code=status.HTTP_200_OK)
def list_access_points(location_type: Optional[str] = None, active_only: bool = True, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_access_points(location_type=location_type, active_only=active_only)


@router.post("/access-points", status_code=status.HTTP_201_CREATED)
def create_access_point(payload: AccessPointCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.create_access_point(payload, current_user)


@router.get("/access-points/{point_id}", status_code=status.HTTP_200_OK)
def get_access_point(point_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.get_access_point(point_id)


@router.put("/access-points/{point_id}", status_code=status.HTTP_200_OK)
def update_access_point(point_id: int, payload: AccessPointUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.update_access_point(point_id, payload, current_user)


@router.get("/access-policies", status_code=status.HTTP_200_OK)
def list_access_policies(point_id: Optional[int] = None, active_only: bool = True, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_access_policies(point_id=point_id, active_only=active_only)


@router.post("/access-policies", status_code=status.HTTP_201_CREATED)
def create_access_policy(payload: AccessPolicyCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.create_access_policy(payload, current_user)


@router.put("/access-policies/{policy_id}", status_code=status.HTTP_200_OK)
def update_access_policy(policy_id: int, payload: AccessPolicyUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.update_access_policy(policy_id, payload, current_user)


# =============================================================================
# 4. RFID / NFC ACCESS CARDS
# =============================================================================

@router.get("/cards", status_code=status.HTTP_200_OK)
def list_access_cards(user_id: Optional[int] = None, status_filter: Optional[str] = Query(None, alias="status"), current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_access_cards(user_id=user_id, status_filter=status_filter)


@router.post("/cards/issue", status_code=status.HTTP_201_CREATED)
def issue_access_card(payload: AccessCardIssue, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.issue_access_card(payload, current_user)


@router.post("/cards/{card_id}/revoke", status_code=status.HTTP_200_OK)
def revoke_access_card(card_id: int, payload: AccessCardRevoke, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.revoke_access_card(card_id, payload, current_user)


@router.post("/cards/{card_id}/report-lost", status_code=status.HTTP_200_OK)
def report_lost_card(card_id: int, payload: AccessCardLostReport, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_lost_card(card_id, payload, current_user)


# =============================================================================
# 5. BIOMETRIC TERMINAL PROFILES
# =============================================================================

@router.get("/biometric/{device_id}", status_code=status.HTTP_200_OK)
def get_biometric_profile(device_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.get_biometric_profile(device_id)


@router.post("/biometric/configure", status_code=status.HTTP_200_OK)
def create_or_update_biometric_profile(payload: BiometricProfileCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.create_or_update_biometric_profile(payload, current_user)


@router.post("/biometric/sync", status_code=status.HTTP_200_OK)
def sync_biometric_terminal(payload: BiometricSyncRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.sync_biometric_terminal(payload, current_user)


# =============================================================================
# 6. QR ACCESS & CHECKPOINT VERIFICATION
# =============================================================================

@router.post("/qr/verify", status_code=status.HTTP_200_OK)
def verify_qr_access(payload: QRAccessVerifyRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.verify_qr_access(payload, current_user)


# =============================================================================
# 7. DEVICE EVENT INGESTION & ACCESS LOGS
# =============================================================================

@router.post("/events/ingest", status_code=status.HTTP_201_CREATED)
def ingest_device_event(payload: DeviceEventIngestRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.ingest_device_event(payload, current_user)


@router.get("/events", status_code=status.HTTP_200_OK)
def list_access_events(
    device_id: Optional[int] = None,
    event_type: Optional[str] = None,
    verification_result: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return SecurityDeviceService.list_access_events(
        device_id=device_id, event_type=event_type, verification_result=verification_result, limit=limit, offset=offset
    )


# =============================================================================
# 8. EMERGENCY ACCESS OVERRIDES
# =============================================================================

@router.post("/emergency/overrides", status_code=status.HTTP_201_CREATED)
def create_emergency_override(payload: EmergencyOverrideCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.create_emergency_override(payload, current_user)


@router.get("/emergency/overrides", status_code=status.HTTP_200_OK)
def list_emergency_overrides(active_only: bool = True, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_emergency_overrides(active_only=active_only)


@router.post("/emergency/overrides/{override_id}/end", status_code=status.HTTP_200_OK)
def end_emergency_override(override_id: int, payload: EmergencyOverrideEnd, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.end_emergency_override(override_id, payload, current_user)


# =============================================================================
# 9. SECURITY ALERTS
# =============================================================================

@router.get("/alerts", status_code=status.HTTP_200_OK)
def list_security_alerts(severity: Optional[str] = None, status_filter: Optional[str] = Query(None, alias="status"), current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.list_security_alerts(severity=severity, status_filter=status_filter)


@router.post("/alerts/{alert_id}/acknowledge", status_code=status.HTTP_200_OK)
def acknowledge_security_alert(alert_id: int, payload: SecurityAlertAcknowledge, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.acknowledge_security_alert(alert_id, payload, current_user)


@router.post("/alerts/{alert_id}/resolve", status_code=status.HTTP_200_OK)
def resolve_security_alert(alert_id: int, payload: SecurityAlertResolve, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.resolve_security_alert(alert_id, payload, current_user)


# =============================================================================
# 10. CENTRALIZED SECURITY DASHBOARD
# =============================================================================

@router.get("/dashboard/metrics", status_code=status.HTTP_200_OK)
def get_security_dashboard_metrics(hostel_id: Optional[int] = None, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.get_security_dashboard_metrics(hostel_id=hostel_id)


# =============================================================================
# 11. 20 ANALYTICAL REPORTS
# =============================================================================

@router.get("/analytics/cctv-cameras", status_code=status.HTTP_200_OK)
def report_cctv_camera_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_cctv_camera_register()


@router.get("/analytics/camera-health", status_code=status.HTTP_200_OK)
def report_camera_health(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_camera_health()


@router.get("/analytics/cctv-footage-access", status_code=status.HTTP_200_OK)
def report_cctv_footage_access(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_cctv_footage_access()


@router.get("/analytics/access-control-devices", status_code=status.HTTP_200_OK)
def report_access_control_device_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_access_control_device_register()


@router.get("/analytics/device-connectivity", status_code=status.HTTP_200_OK)
def report_device_connectivity(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_device_connectivity()


@router.get("/analytics/access-points", status_code=status.HTTP_200_OK)
def report_access_point_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_access_point_register()


@router.get("/analytics/access-granted", status_code=status.HTTP_200_OK)
def report_access_granted(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_access_granted()


@router.get("/analytics/access-denied", status_code=status.HTTP_200_OK)
def report_access_denied(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_access_denied()


@router.get("/analytics/unauthorized-access", status_code=status.HTTP_200_OK)
def report_unauthorized_access_attempts(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_unauthorized_access_attempts()


@router.get("/analytics/access-outside-hours", status_code=status.HTTP_200_OK)
def report_access_outside_authorized_hours(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_access_outside_authorized_hours()


@router.get("/analytics/rfid-nfc-cards", status_code=status.HTTP_200_OK)
def report_rfid_nfc_card_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_rfid_nfc_card_register()


@router.get("/analytics/lost-revoked-cards", status_code=status.HTTP_200_OK)
def report_lost_and_revoked_cards(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_lost_and_revoked_cards()


@router.get("/analytics/biometric-activity", status_code=status.HTTP_200_OK)
def report_biometric_device_activity(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_biometric_device_activity()


@router.get("/analytics/qr-verification", status_code=status.HTTP_200_OK)
def report_qr_access_verification(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_qr_access_verification()


@router.get("/analytics/device-events", status_code=status.HTTP_200_OK)
def report_device_event_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_device_event_register()


@router.get("/analytics/controller-failures", status_code=status.HTTP_200_OK)
def report_access_controller_failures(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_access_controller_failures()


@router.get("/analytics/emergency-overrides", status_code=status.HTTP_200_OK)
def report_emergency_override_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_emergency_override_register()


@router.get("/analytics/security-event-correlation", status_code=status.HTTP_200_OK)
def report_security_event_correlation(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_security_event_correlation()


@router.get("/analytics/device-maintenance", status_code=status.HTTP_200_OK)
def report_device_maintenance(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_device_maintenance()


@router.get("/analytics/physical-access-audit", status_code=status.HTTP_200_OK)
def report_physical_access_audit(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.report_physical_access_audit()


@router.get("/{device_id}", status_code=status.HTTP_200_OK)
def get_device(device_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.get_device(device_id)


@router.put("/{device_id}", status_code=status.HTTP_200_OK)
def update_device(device_id: int, payload: SecurityDeviceUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return SecurityDeviceService.update_device(device_id, payload, current_user)
