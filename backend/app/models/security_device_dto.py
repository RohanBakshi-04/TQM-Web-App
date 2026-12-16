"""Pydantic DTOs for CCTV, Access Control, Biometric & QR Integration Module.

Milestone: Module 4.18 — CCTV, Access Control, Biometric & QR Integration (Phase 33)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Campus Security Invariants, Sub-10ms Gate Verification & Multi-Stakeholder Transparency
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date


# =============================================================================
# 1. SECURITY DEVICES (CCTV, CONTROLLERS, BIOMETRIC, QR)
# =============================================================================

class SecurityDeviceCreate(BaseModel):
    device_identifier: str = Field(..., description="Unique device reference (e.g. DEV-CCTV-001)")
    device_name: str = Field(..., description="Human readable device name")
    device_category: str = Field(
        ...,
        description="Category: CCTV_Camera, NVR_DVR_VMS, Access_Controller, Smart_Lock, RFID_NFC_Reader, Biometric_Terminal, QR_Terminal, Turnstile_Gate, Gateway_Bridge"
    )
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    campus_id: Optional[int] = 1
    hostel_id: Optional[int] = 1
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    gate_id: Optional[int] = None
    location_description: str = Field(..., description="Physical installation point")
    network_host: Optional[str] = Field(None, description="IP address or host name")
    network_port: Optional[int] = None
    integration_protocol: Optional[str] = Field("Simulated_Adapter", description="ONVIF, RTSP, Wiegand, OSDP, MQTT, REST_API, WebSockets, TCP_IP, Proprietary_SDK, Simulated_Adapter")
    status: Optional[str] = Field("Online", description="Online, Offline, Degraded, Maintenance, Unconfigured, Unknown")
    firmware_version: Optional[str] = None
    installation_date: Optional[str] = None


class SecurityDeviceUpdate(BaseModel):
    device_name: Optional[str] = None
    location_description: Optional[str] = None
    network_host: Optional[str] = None
    network_port: Optional[int] = None
    status: Optional[str] = None
    firmware_version: Optional[str] = None
    is_active: Optional[bool] = None


class DeviceHeartbeatReport(BaseModel):
    device_identifier: str
    status: str = Field("Online", description="Online, Offline, Degraded, Maintenance")
    health_result: Optional[str] = "Normal Operating Parameters"
    firmware_version: Optional[str] = None


# =============================================================================
# 2. CCTV CAMERAS & FOOTAGE REQUESTS
# =============================================================================

class CCTVCameraCreate(BaseModel):
    camera_code: str = Field(..., description="Unique camera identifier (e.g. CAM-GATE-01)")
    device_id: int = Field(..., description="Security device registry foreign key")
    camera_name: str = Field(..., description="Display name for CCTV viewer")
    camera_category: str = Field(
        ...,
        description="Main_Gate, Hostel_Entrance, Building_Entrance, Corridor, Parking, Reception, Common_Area, Perimeter_Fence, Server_Room, Restricted_Area"
    )
    camera_type: Optional[str] = Field("Dome", description="Dome, Bullet, PTZ, Panoramic, Thermal, Fisheye")
    coverage_area: str = Field(..., description="Detailed description of coverage boundary")
    resolution: Optional[str] = "1080p"
    fps: Optional[int] = 25
    nvr_device_id: Optional[int] = None
    channel_number: Optional[int] = 1
    stream_reference_token: Optional[str] = None
    recording_status: Optional[str] = Field("Recording", description="Recording, Idle, Motion_Only, Error, Disabled")
    privacy_zone_masked: Optional[bool] = True


class CCTVCameraUpdate(BaseModel):
    camera_name: Optional[str] = None
    coverage_area: Optional[str] = None
    recording_status: Optional[str] = None
    privacy_zone_masked: Optional[bool] = None
    is_active: Optional[bool] = None


class CCTVFootageRequestCreate(BaseModel):
    camera_id: int = Field(..., description="Target CCTV camera ID")
    start_time: str = Field(..., description="Start timestamp (YYYY-MM-DD HH:MM:SS)")
    end_time: str = Field(..., description="End timestamp (YYYY-MM-DD HH:MM:SS)")
    purpose: str = Field(..., description="Formal justification for accessing surveillance footage")
    incident_reference: Optional[str] = Field(None, description="Linked incident or security event ID")


class CCTVFootageApproval(BaseModel):
    decision: str = Field(..., description="Approved or Rejected")
    remarks: Optional[str] = None
    token_validity_hours: Optional[int] = 24


class CCTVFootageExportRequest(BaseModel):
    access_token: str = Field(..., description="Approved authorization token")
    export_format: Optional[str] = "MP4_Encrypted"
    watermark_label: Optional[str] = "CONFIDENTIAL_INSTITUTIONAL_RECORD"


# =============================================================================
# 3. ACCESS POINTS & POLICIES
# =============================================================================

class AccessPointCreate(BaseModel):
    point_code: str = Field(..., description="Unique point code (e.g. AP-GATE-01)")
    point_name: str = Field(..., description="Access control point name")
    location_type: str = Field(
        ...,
        description="Main_Gate, Hostel_Entrance, Floor_Turnstile, Server_Room, Admin_Office, Laboratory, Storage_Room, Restricted_Area"
    )
    hostel_id: Optional[int] = 1
    building_id: Optional[int] = None
    floor_id: Optional[int] = None
    gate_id: Optional[int] = None
    controller_device_id: Optional[int] = None
    reader_device_id: Optional[int] = None
    access_method: str = Field("RFID_Card", description="RFID_Card, Biometric, QR_Code, Multi_Factor, Manual_Guard, PIN")
    default_state: Optional[str] = Field("Secured", description="Secured, Unlocked, Lockdown, Emergency_Release")
    operating_schedule: Optional[str] = "24x7"


class AccessPointUpdate(BaseModel):
    point_name: Optional[str] = None
    default_state: Optional[str] = None
    operating_schedule: Optional[str] = None
    is_active: Optional[bool] = None


class AccessPolicyCreate(BaseModel):
    policy_code: str = Field(..., description="Unique policy identifier")
    policy_name: str = Field(..., description="Policy title")
    access_point_id: int = Field(..., description="Target access control point")
    applicable_role: Optional[str] = Field("student", description="student, security_guard, warden, staff, visitor, contractor, all")
    schedule_type: Optional[str] = Field("24x7", description="24x7, Curfew_Hours, Business_Hours, Custom_Schedule")
    allowed_start_time: Optional[str] = "00:00:00"
    allowed_end_time: Optional[str] = "23:59:59"
    days_of_week: Optional[str] = "All"
    requires_escort: Optional[bool] = False


class AccessPolicyUpdate(BaseModel):
    policy_name: Optional[str] = None
    schedule_type: Optional[str] = None
    allowed_start_time: Optional[str] = None
    allowed_end_time: Optional[str] = None
    days_of_week: Optional[str] = None
    is_active: Optional[bool] = None


# =============================================================================
# 4. RFID & NFC ACCESS CARDS
# =============================================================================

class AccessCardIssue(BaseModel):
    user_id: int = Field(..., description="System user ID receiving card")
    card_uid: str = Field(..., description="Physical card chip UID (will be hashed on storage)")
    card_type: Optional[str] = Field("RFID_Mifare", description="RFID_Mifare, NFC_Desfire, HID_Prox, Virtual_Mobile_NFC")
    expires_at: str = Field(..., description="Expiry timestamp (YYYY-MM-DD HH:MM:SS)")


class AccessCardRevoke(BaseModel):
    revocation_reason: str = Field(..., description="Reason for card revocation")


class AccessCardLostReport(BaseModel):
    reason: Optional[str] = "Card reported misplaced or stolen by cardholder"


# =============================================================================
# 5. BIOMETRIC PROFILES
# =============================================================================

class BiometricProfileCreate(BaseModel):
    device_id: int = Field(..., description="Biometric terminal device ID")
    biometric_type: str = Field("Facial_Authentication", description="Fingerprint, Facial_Authentication, Iris_Scan, Multi_Biometric")
    matching_location: Optional[str] = Field("Device_Side", description="Device_Side, Secure_Server_Enclave")
    template_format: Optional[str] = "ISO_19794"
    false_acceptance_rate: Optional[str] = "0.001%"
    anti_spoofing_enabled: Optional[bool] = True
    fallback_pin_enabled: Optional[bool] = True


class BiometricSyncRequest(BaseModel):
    device_id: int
    enrolled_count_update: Optional[int] = None


# =============================================================================
# 6. QR ACCESS & EVENT INGESTION
# =============================================================================

class QRAccessVerifyRequest(BaseModel):
    qr_token: str = Field(..., description="Cryptographic QR token (visitor, student outpass, contractor)")
    access_point_id: int = Field(..., description="Target access control point")
    device_identifier: Optional[str] = None
    direction: Optional[str] = Field("Ingress", description="Ingress or Egress")


class DeviceEventIngestRequest(BaseModel):
    device_identifier: str = Field(..., description="Originating controller/reader device ID")
    access_point_id: Optional[int] = None
    event_type: str = Field(
        ...,
        description="Access_Granted, Access_Denied, Door_Opened, Door_Closed, Door_Forced, Door_Held_Open, Credential_Expired, Credential_Revoked, Biometric_Failed, Device_Offline, Device_Online, Camera_Unavailable, Controller_Failure, Tamper_Alarm, Emergency_Release"
    )
    event_timestamp: Optional[str] = None
    user_id: Optional[int] = None
    credential_type: Optional[str] = Field("RFID_Card", description="RFID_Card, Biometric, QR_Code, Manual_Override, None")
    credential_identifier: Optional[str] = None
    verification_result: str = Field("Success", description="Success, Denied_Unregistered, Denied_Expired, Denied_Curfew, Denied_Blacklist, Denied_AntiPassback, Hardware_Fault")
    payload_json: Optional[Dict[str, Any]] = None


# =============================================================================
# 7. EMERGENCY OVERRIDES & SECURITY ALERTS
# =============================================================================

class EmergencyOverrideCreate(BaseModel):
    override_type: str = Field(..., description="Fire_Evacuation, Security_Lockdown, Medical_Emergency, Power_Failure, System_Maintenance")
    scope: str = Field("Hostel_Specific", description="Campus_Wide, Hostel_Specific, Building_Specific, Single_Access_Point")
    hostel_id: Optional[int] = 1
    building_id: Optional[int] = None
    access_point_id: Optional[int] = None
    action_taken: str = Field("Unlock_All_Fail_Safe", description="Unlock_All_Fail_Safe, Lock_All_Fail_Secure, Manual_Release")
    reason: str = Field(..., description="Emergency trigger justification")


class EmergencyOverrideEnd(BaseModel):
    post_review_notes: Optional[str] = "Normal operational parameters restored after drill/incident"


class SecurityAlertAcknowledge(BaseModel):
    remarks: Optional[str] = "Acknowledged by campus security dispatch"


class SecurityAlertResolve(BaseModel):
    resolution_remarks: str = Field(..., description="Details of security intervention and root cause resolution")
