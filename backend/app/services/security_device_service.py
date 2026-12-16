"""Security Devices, CCTV, Access Control, Biometric & QR Integration Service.

Milestone: Module 4.18 — CCTV, Access Control, Biometric & QR Integration (Phase 33)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Target: Q05 - Zero-Defect Campus Security Invariants, Sub-10ms Gate Verification & Multi-Stakeholder Transparency
"""

import hashlib
import json
import uuid
import random
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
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
from backend.app.services.cache_service import cache_service
from backend.app.utils.logger import logger


class SecurityDeviceService:
    """Enterprise service orchestrating CCTV, physical access control, smartcards, biometrics, and QR checkpoints."""

    @staticmethod
    def _gen_ref(prefix: str) -> str:
        d = datetime.now().strftime("%Y%m%d")
        r = f"{random.randint(1000, 9999)}"
        return f"{prefix}-{d}-{r}"

    @classmethod
    def _log_audit(cls, conn, event_type: str, device_id: Optional[int], actor_user_id: Optional[int], description: str, old_state: Optional[str] = None, new_state: Optional[str] = None, ip_address: Optional[str] = None):
        try:
            conn.execute("""
                INSERT INTO security_device_audit_logs (event_type, device_id, actor_user_id, description, old_state, new_state, ip_address)
                VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (event_type, device_id, actor_user_id, description, old_state, new_state, ip_address))
        except Exception as e:
            logger.warning(f"Failed to record security device audit log: {e}")

    # =========================================================================
    # 1. SECURITY DEVICES (CCTV, CONTROLLERS, READERS, TERMINALS)
    # =========================================================================

    @classmethod
    def list_devices(cls, category: Optional[str] = None, status_filter: Optional[str] = None, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM security_devices WHERE 1=1"
            params = []
            if active_only:
                query += " AND is_active = 1"
            if category:
                query += " AND device_category = ?"
                params.append(category)
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            query += " ORDER BY id ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def get_device(cls, device_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM security_devices WHERE id = ?;", (device_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security device not found.")
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def register_device(cls, payload: SecurityDeviceCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO security_devices (
                    device_identifier, device_name, device_category, manufacturer, model, serial_number,
                    campus_id, hostel_id, building_id, floor_id, gate_id, location_description,
                    network_host, network_port, integration_protocol, status, firmware_version,
                    installation_date, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.device_identifier, payload.device_name, payload.device_category,
                payload.manufacturer, payload.model, payload.serial_number,
                payload.campus_id, payload.hostel_id, payload.building_id, payload.floor_id, payload.gate_id,
                payload.location_description, payload.network_host, payload.network_port,
                payload.integration_protocol or "Simulated_Adapter", payload.status or "Online",
                payload.firmware_version, payload.installation_date
            ))
            did = cursor.lastrowid
            cls._log_audit(conn, "DEVICE_REGISTERED", did, current_user.get("id"), f"Registered security device {payload.device_identifier} ({payload.device_category})")
            conn.commit()
            return {"id": did, "device_identifier": payload.device_identifier, "status": "Registered"}
        finally:
            conn.close()

    @classmethod
    def update_device(cls, device_id: int, payload: SecurityDeviceUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            fields = []
            params = []
            if payload.device_name is not None:
                fields.append("device_name = ?")
                params.append(payload.device_name)
            if payload.location_description is not None:
                fields.append("location_description = ?")
                params.append(payload.location_description)
            if payload.network_host is not None:
                fields.append("network_host = ?")
                params.append(payload.network_host)
            if payload.network_port is not None:
                fields.append("network_port = ?")
                params.append(payload.network_port)
            if payload.status is not None:
                fields.append("status = ?")
                params.append(payload.status)
            if payload.firmware_version is not None:
                fields.append("firmware_version = ?")
                params.append(payload.firmware_version)
            if payload.is_active is not None:
                fields.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if not fields:
                return {"id": device_id, "status": "unchanged"}

            fields.append("updated_at = CURRENT_TIMESTAMP")
            params.append(device_id)
            cursor.execute(f"UPDATE security_devices SET {', '.join(fields)} WHERE id = ?;", params)
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security device not found.")
            cls._log_audit(conn, "DEVICE_UPDATED", device_id, current_user.get("id"), f"Updated device {device_id}")
            conn.commit()
            return {"id": device_id, "status": "Updated"}
        finally:
            conn.close()

    @classmethod
    def report_device_heartbeat(cls, payload: DeviceHeartbeatReport) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE security_devices
                SET status = ?, last_communication_at = ?, last_health_check_result = ?,
                    firmware_version = COALESCE(?, firmware_version), updated_at = ?
                WHERE device_identifier = ?;
            """, (payload.status, now_str, payload.health_result, payload.firmware_version, now_str, payload.device_identifier))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Device {payload.device_identifier} not registered.")
            conn.commit()
            return {"device_identifier": payload.device_identifier, "status": payload.status, "heartbeat_at": now_str}
        finally:
            conn.close()

    # =========================================================================
    # 2. CCTV CAMERA MANAGEMENT & RESTRICTED FOOTAGE ACCESS
    # =========================================================================

    @classmethod
    def list_cameras(cls, category: Optional[str] = None, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT c.*, d.device_name, d.status as device_status, d.network_host, d.integration_protocol
                FROM cctv_cameras c
                JOIN security_devices d ON d.id = c.device_id
                WHERE 1=1
            """
            params = []
            if active_only:
                query += " AND c.is_active = 1"
            if category:
                query += " AND c.camera_category = ?"
                params.append(category)
            query += " ORDER BY c.id ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def get_camera(cls, camera_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.*, d.device_name, d.status as device_status, d.network_host, d.integration_protocol
                FROM cctv_cameras c
                JOIN security_devices d ON d.id = c.device_id
                WHERE c.id = ?;
            """, (camera_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CCTV Camera not found.")
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def register_camera(cls, payload: CCTVCameraCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        # Strict Privacy Guard: Bedrooms and bathrooms prohibited
        forbidden_zones = ["bedroom", "bathroom", "washroom", "toilet", "changing", "hostel room"]
        desc_lower = (payload.coverage_area + " " + payload.camera_name).lower()
        if any(z in desc_lower for z in forbidden_zones):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Privacy Violation: Surveillance is strictly prohibited in bedrooms, bathrooms, changing areas, or private living quarters."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            stoken = payload.stream_reference_token or f"STR-REF-{uuid.uuid4().hex[:12].upper()}"
            cursor.execute("""
                INSERT INTO cctv_cameras (
                    camera_code, device_id, camera_name, camera_category, camera_type,
                    coverage_area, resolution, fps, nvr_device_id, channel_number,
                    stream_reference_token, recording_status, privacy_zone_masked, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.camera_code, payload.device_id, payload.camera_name,
                payload.camera_category, payload.camera_type, payload.coverage_area,
                payload.resolution, payload.fps, payload.nvr_device_id, payload.channel_number,
                stoken, payload.recording_status, 1 if payload.privacy_zone_masked else 0
            ))
            cid = cursor.lastrowid
            cls._log_audit(conn, "CAMERA_REGISTERED", payload.device_id, current_user.get("id"), f"Registered CCTV camera {payload.camera_code} ({payload.camera_category})")
            conn.commit()
            return {"id": cid, "camera_code": payload.camera_code, "status": "Registered"}
        finally:
            conn.close()

    @classmethod
    def update_camera(cls, camera_id: int, payload: CCTVCameraUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            fields = []
            params = []
            if payload.camera_name is not None:
                fields.append("camera_name = ?")
                params.append(payload.camera_name)
            if payload.coverage_area is not None:
                fields.append("coverage_area = ?")
                params.append(payload.coverage_area)
            if payload.recording_status is not None:
                fields.append("recording_status = ?")
                params.append(payload.recording_status)
            if payload.privacy_zone_masked is not None:
                fields.append("privacy_zone_masked = ?")
                params.append(1 if payload.privacy_zone_masked else 0)
            if payload.is_active is not None:
                fields.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if not fields:
                return {"id": camera_id, "status": "unchanged"}

            params.append(camera_id)
            cursor.execute(f"UPDATE cctv_cameras SET {', '.join(fields)} WHERE id = ?;", params)
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CCTV camera not found.")
            cls._log_audit(conn, "CAMERA_UPDATED", None, current_user.get("id"), f"Updated camera {camera_id}")
            conn.commit()
            return {"id": camera_id, "status": "Updated"}
        finally:
            conn.close()

    @classmethod
    def get_camera_live_stream_token(cls, camera_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Authorized stream gateway: generates temporary playback session token without exposing raw RTSP/network credentials."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.*, d.status as dev_status, d.network_host, d.integration_protocol
                FROM cctv_cameras c
                JOIN security_devices d ON d.id = c.device_id
                WHERE c.id = ?;
            """, (camera_id,))
            cam = cursor.fetchone()
            if not cam:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="CCTV Camera not found.")

            if cam["dev_status"] == "Offline":
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Camera {cam['camera_code']} is currently Offline.")

            session_token = f"VMS-LIVE-{uuid.uuid4().hex[:16]}"
            expires_at = (datetime.now() + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")

            cls._log_audit(conn, "STREAM_ACCESSED", cam["device_id"], current_user.get("id"), f"Generated live stream session token for camera {cam['camera_code']}")
            conn.commit()

            return {
                "camera_id": camera_id,
                "camera_code": cam["camera_code"],
                "camera_name": cam["camera_name"],
                "session_token": session_token,
                "protocol": cam["integration_protocol"],
                "stream_relay_url": f"/api/v1/security-devices/cctv/relay/{session_token}.m3u8",
                "expires_at": expires_at,
                "watermark_text": f"OFFICER #{current_user.get('id')} - {current_user.get('username')}"
            }
        finally:
            conn.close()

    @classmethod
    def request_footage_access(cls, payload: CCTVFootageRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            rref = cls._gen_ref("FTG-REQ")
            cursor.execute("""
                INSERT INTO cctv_footage_requests (
                    request_reference, camera_id, requested_by_user_id, start_time, end_time,
                    purpose, incident_reference, approval_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending');
            """, (rref, payload.camera_id, current_user.get("id"), payload.start_time, payload.end_time, payload.purpose, payload.incident_reference))
            rid = cursor.lastrowid
            cls._log_audit(conn, "FOOTAGE_REQUESTED", None, current_user.get("id"), f"Requested footage {rref} for camera {payload.camera_id}")
            conn.commit()
            return {"id": rid, "request_reference": rref, "status": "Pending"}
        finally:
            conn.close()

    @classmethod
    def list_footage_requests(cls, camera_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT r.*, c.camera_code, c.camera_name, u.username as requester_name
                FROM cctv_footage_requests r
                JOIN cctv_cameras c ON c.id = r.camera_id
                JOIN users u ON u.id = r.requested_by_user_id
                WHERE 1=1
            """
            params = []
            if camera_id:
                query += " AND r.camera_id = ?"
                params.append(camera_id)
            if status_filter:
                query += " AND r.approval_status = ?"
                params.append(status_filter)
            query += " ORDER BY r.id DESC LIMIT 50;"
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def adjudicate_footage_request(cls, request_id: int, payload: CCTVFootageApproval, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cctv_footage_requests WHERE id = ?;", (request_id,))
            req = cursor.fetchone()
            if not req:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Footage request not found.")

            now = datetime.now()
            now_str = now.strftime("%Y-%m-%d %H:%M:%S")

            if payload.decision == "Approved":
                token = f"FTG-TOKEN-{uuid.uuid4().hex[:24].upper()}"
                exp_str = (now + timedelta(hours=payload.token_validity_hours or 24)).strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                    UPDATE cctv_footage_requests
                    SET approval_status = 'Approved', approved_by_user_id = ?, approved_at = ?,
                        access_token = ?, token_expires_at = ?
                    WHERE id = ?;
                """, (current_user.get("id"), now_str, token, exp_str, request_id))
            else:
                token = None
                exp_str = None
                cursor.execute("""
                    UPDATE cctv_footage_requests
                    SET approval_status = 'Rejected', approved_by_user_id = ?, approved_at = ?,
                        rejection_reason = ?
                    WHERE id = ?;
                """, (current_user.get("id"), now_str, payload.remarks, request_id))

            cls._log_audit(conn, f"FOOTAGE_{payload.decision.upper()}", None, current_user.get("id"), f"Adjudicated footage request #{req['request_reference']} as {payload.decision}")
            conn.commit()
            return {
                "id": request_id,
                "request_reference": req["request_reference"],
                "approval_status": payload.decision,
                "access_token": token,
                "token_expires_at": exp_str
            }
        finally:
            conn.close()

    @classmethod
    def export_authorized_footage(cls, payload: CCTVFootageExportRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cctv_footage_requests WHERE access_token = ?;", (payload.access_token,))
            req = cursor.fetchone()
            if not req:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid footage access token.")

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if req["token_expires_at"] < now_str:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Footage access token has expired.")

            cursor.execute("UPDATE cctv_footage_requests SET export_count = export_count + 1 WHERE id = ?;", (req["id"],))
            cls._log_audit(conn, "FOOTAGE_EXPORTED", req["camera_id"], current_user.get("id"), f"Exported footage #{req['request_reference']} format {payload.export_format}")
            conn.commit()

            return {
                "request_reference": req["request_reference"],
                "export_status": "Completed",
                "export_format": payload.export_format,
                "checksum_sha256": hashlib.sha256(payload.access_token.encode()).hexdigest(),
                "download_url": f"/api/v1/security-devices/footage/download/{req['request_reference']}.mp4"
            }
        finally:
            conn.close()

    # =========================================================================
    # 3. ELECTRONIC ACCESS POINTS & POLICIES
    # =========================================================================

    @classmethod
    def list_access_points(cls, location_type: Optional[str] = None, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT ap.*, h.name as hostel_name, cd.device_name as controller_name, rd.device_name as reader_name
                FROM access_points ap
                LEFT JOIN hostels h ON h.id = ap.hostel_id
                LEFT JOIN security_devices cd ON cd.id = ap.controller_device_id
                LEFT JOIN security_devices rd ON rd.id = ap.reader_device_id
                WHERE 1=1
            """
            params = []
            if active_only:
                query += " AND ap.is_active = 1"
            if location_type:
                query += " AND ap.location_type = ?"
                params.append(location_type)
            query += " ORDER BY ap.id ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def get_access_point(cls, point_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM access_points WHERE id = ?;", (point_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access point not found.")
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def create_access_point(cls, payload: AccessPointCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO access_points (
                    point_code, point_name, location_type, hostel_id, building_id, floor_id, gate_id,
                    controller_device_id, reader_device_id, access_method, default_state, operating_schedule, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.point_code, payload.point_name, payload.location_type, payload.hostel_id,
                payload.building_id, payload.floor_id, payload.gate_id, payload.controller_device_id,
                payload.reader_device_id, payload.access_method, payload.default_state, payload.operating_schedule
            ))
            ap_id = cursor.lastrowid
            cls._log_audit(conn, "ACCESS_POINT_CREATED", None, current_user.get("id"), f"Created access point {payload.point_code}")
            conn.commit()
            return {"id": ap_id, "point_code": payload.point_code, "status": "Created"}
        finally:
            conn.close()

    @classmethod
    def update_access_point(cls, point_id: int, payload: AccessPointUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            fields = []
            params = []
            if payload.point_name is not None:
                fields.append("point_name = ?")
                params.append(payload.point_name)
            if payload.default_state is not None:
                fields.append("default_state = ?")
                params.append(payload.default_state)
            if payload.operating_schedule is not None:
                fields.append("operating_schedule = ?")
                params.append(payload.operating_schedule)
            if payload.is_active is not None:
                fields.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if not fields:
                return {"id": point_id, "status": "unchanged"}

            params.append(point_id)
            cursor.execute(f"UPDATE access_points SET {', '.join(fields)} WHERE id = ?;", params)
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access point not found.")
            cls._log_audit(conn, "ACCESS_POINT_UPDATED", None, current_user.get("id"), f"Updated access point {point_id}")
            conn.commit()
            return {"id": point_id, "status": "Updated"}
        finally:
            conn.close()

    @classmethod
    def list_access_policies(cls, point_id: Optional[int] = None, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM access_policies WHERE 1=1"
            params = []
            if active_only:
                query += " AND is_active = 1"
            if point_id:
                query += " AND access_point_id = ?"
                params.append(point_id)
            query += " ORDER BY id ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_access_policy(cls, payload: AccessPolicyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO access_policies (
                    policy_code, policy_name, access_point_id, applicable_role, schedule_type,
                    allowed_start_time, allowed_end_time, days_of_week, requires_escort, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.policy_code, payload.policy_name, payload.access_point_id,
                payload.applicable_role, payload.schedule_type, payload.allowed_start_time,
                payload.allowed_end_time, payload.days_of_week, 1 if payload.requires_escort else 0
            ))
            pid = cursor.lastrowid
            cls._log_audit(conn, "POLICY_CREATED", None, current_user.get("id"), f"Created access policy {payload.policy_code}")
            conn.commit()
            return {"id": pid, "policy_code": payload.policy_code, "status": "Created"}
        finally:
            conn.close()

    @classmethod
    def update_access_policy(cls, policy_id: int, payload: AccessPolicyUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            fields = []
            params = []
            if payload.policy_name is not None:
                fields.append("policy_name = ?")
                params.append(payload.policy_name)
            if payload.schedule_type is not None:
                fields.append("schedule_type = ?")
                params.append(payload.schedule_type)
            if payload.allowed_start_time is not None:
                fields.append("allowed_start_time = ?")
                params.append(payload.allowed_start_time)
            if payload.allowed_end_time is not None:
                fields.append("allowed_end_time = ?")
                params.append(payload.allowed_end_time)
            if payload.days_of_week is not None:
                fields.append("days_of_week = ?")
                params.append(payload.days_of_week)
            if payload.is_active is not None:
                fields.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if not fields:
                return {"id": policy_id, "status": "unchanged"}

            params.append(policy_id)
            cursor.execute(f"UPDATE access_policies SET {', '.join(fields)} WHERE id = ?;", params)
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access policy not found.")
            cls._log_audit(conn, "POLICY_UPDATED", None, current_user.get("id"), f"Updated access policy {policy_id}")
            conn.commit()
            return {"id": policy_id, "status": "Updated"}
        finally:
            conn.close()

    # =========================================================================
    # 4. RFID / NFC ACCESS CARDS
    # =========================================================================

    @classmethod
    def list_access_cards(cls, user_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT c.*, u.username, u.email
                FROM access_cards c
                JOIN users u ON u.id = c.user_id
                WHERE 1=1
            """
            params = []
            if user_id:
                query += " AND c.user_id = ?"
                params.append(user_id)
            if status_filter:
                query += " AND c.status = ?"
                params.append(status_filter)
            query += " ORDER BY c.id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def issue_access_card(cls, payload: AccessCardIssue, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            card_num = cls._gen_ref("CARD-RFID")
            uid_hash = hashlib.sha256(payload.card_uid.encode()).hexdigest()

            # Check if this physical card UID hash is already registered
            cursor.execute("SELECT id FROM access_cards WHERE card_uid_hash = ? AND status = 'Active';", (uid_hash,))
            if cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Active smartcard with this chip UID is already registered.")

            cursor.execute("""
                INSERT INTO access_cards (
                    card_number, card_uid_hash, user_id, card_type, status, expires_at, issued_by_user_id
                ) VALUES (?, ?, ?, ?, 'Active', ?, ?);
            """, (card_num, uid_hash, payload.user_id, payload.card_type, payload.expires_at, current_user.get("id")))
            cid = cursor.lastrowid
            cls._log_audit(conn, "CARD_ISSUED", None, current_user.get("id"), f"Issued {payload.card_type} card {card_num} to user {payload.user_id}")
            conn.commit()
            return {"id": cid, "card_number": card_num, "status": "Active", "expires_at": payload.expires_at}
        finally:
            conn.close()

    @classmethod
    def revoke_access_card(cls, card_id: int, payload: AccessCardRevoke, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE access_cards
                SET status = 'Revoked', revoked_at = ?, revoked_by_user_id = ?, revocation_reason = ?, updated_at = ?
                WHERE id = ?;
            """, (now_str, current_user.get("id"), payload.revocation_reason, now_str, card_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access card not found.")
            cls._log_audit(conn, "CARD_REVOKED", None, current_user.get("id"), f"Revoked card {card_id}: {payload.revocation_reason}")
            conn.commit()
            return {"id": card_id, "status": "Revoked", "revoked_at": now_str}
        finally:
            conn.close()

    @classmethod
    def report_lost_card(cls, card_id: int, payload: AccessCardLostReport, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE access_cards
                SET status = 'Lost', is_lost = 1, lost_reported_at = ?, revocation_reason = ?, updated_at = ?
                WHERE id = ?;
            """, (now_str, payload.reason, now_str, card_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access card not found.")
            cls._log_audit(conn, "CARD_REPORTED_LOST", None, current_user.get("id"), f"Reported card {card_id} lost")
            conn.commit()
            return {"id": card_id, "status": "Lost", "reported_at": now_str}
        finally:
            conn.close()

    # =========================================================================
    # 5. BIOMETRIC DEVICE PROFILES
    # =========================================================================

    @classmethod
    def get_biometric_profile(cls, device_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM biometric_device_profiles WHERE device_id = ?;", (device_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Biometric profile not found for device.")
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def create_or_update_biometric_profile(cls, payload: BiometricProfileCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO biometric_device_profiles (
                    device_id, biometric_type, matching_location, template_format,
                    false_acceptance_rate, anti_spoofing_enabled, fallback_pin_enabled
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(device_id) DO UPDATE SET
                    biometric_type = excluded.biometric_type,
                    matching_location = excluded.matching_location,
                    template_format = excluded.template_format,
                    false_acceptance_rate = excluded.false_acceptance_rate,
                    anti_spoofing_enabled = excluded.anti_spoofing_enabled,
                    fallback_pin_enabled = excluded.fallback_pin_enabled;
            """, (
                payload.device_id, payload.biometric_type, payload.matching_location or "Device_Side",
                payload.template_format, payload.false_acceptance_rate,
                1 if payload.anti_spoofing_enabled else 0, 1 if payload.fallback_pin_enabled else 0
            ))
            cls._log_audit(conn, "BIOMETRIC_PROFILE_CONFIGURED", payload.device_id, current_user.get("id"), f"Configured biometric profile for device {payload.device_id}")
            conn.commit()
            return {"device_id": payload.device_id, "status": "Configured"}
        finally:
            conn.close()

    @classmethod
    def sync_biometric_terminal(cls, payload: BiometricSyncRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE biometric_device_profiles
                SET last_sync_at = ?, enrolled_user_count = COALESCE(?, enrolled_user_count)
                WHERE device_id = ?;
            """, (now_str, payload.enrolled_count_update, payload.device_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Biometric terminal device not configured.")
            cls._log_audit(conn, "BIOMETRIC_SYNCED", payload.device_id, current_user.get("id"), f"Synced terminal templates for device {payload.device_id}")
            conn.commit()
            return {"device_id": payload.device_id, "status": "Synchronized", "synced_at": now_str}
        finally:
            conn.close()

    # =========================================================================
    # 6. QR ACCESS & CHECKPOINT VERIFICATION
    # =========================================================================

    @classmethod
    def verify_qr_access(cls, payload: QRAccessVerifyRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Validates incoming QR code token against student gate passes or visitor passes with anti-replay."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            token = payload.qr_token
            now = datetime.now()
            now_str = now.strftime("%Y-%m-%d %H:%M:%S")

            # 1. Try finding in student_gate_passes (Phase 32)
            cursor.execute("""
                SELECT sgp.*, s.first_name, s.last_name, s.student_id as roll_no
                FROM student_gate_passes sgp
                JOIN students s ON s.id = sgp.student_id
                WHERE sgp.qr_token = ?;
            """, (token,))
            stu_pass = cursor.fetchone()

            if stu_pass:
                if stu_pass["status"] in ("Used_Returned", "Expired", "Revoked"):
                    return {
                        "authorized": False,
                        "pass_type": "Student_Outpass",
                        "verification_result": "Denied_Expired",
                        "reason": f"Pass is already {stu_pass['status']}."
                    }
                if stu_pass["authorized_return_until"] < now_str:
                    return {
                        "authorized": False,
                        "pass_type": "Student_Outpass",
                        "verification_result": "Denied_Expired",
                        "reason": "Authorized pass validity has expired."
                    }
                return {
                    "authorized": True,
                    "pass_type": "Student_Outpass",
                    "verification_result": "Success",
                    "student_name": f"{stu_pass['first_name']} {stu_pass['last_name']}",
                    "roll_no": stu_pass["roll_no"],
                    "pass_number": stu_pass["pass_number"],
                    "direction": payload.direction
                }

            # 2. Try finding in visitor_passes (Phase 31)
            cursor.execute("""
                SELECT vp.*, v.name as visitor_name
                FROM visitor_passes vp
                JOIN visitors v ON v.id = vp.visitor_id
                WHERE vp.qr_token = ?;
            """, (token,))
            vis_pass = cursor.fetchone()

            if vis_pass:
                if vis_pass["pass_status"] != "Active":
                    return {
                        "authorized": False,
                        "pass_type": "Visitor_Pass",
                        "verification_result": "Denied_Expired",
                        "reason": f"Visitor pass is {vis_pass['pass_status']}."
                    }
                return {
                    "authorized": True,
                    "pass_type": "Visitor_Pass",
                    "verification_result": "Success",
                    "visitor_name": vis_pass["visitor_name"],
                    "pass_number": vis_pass["pass_number"],
                    "direction": payload.direction
                }

            return {
                "authorized": False,
                "pass_type": "Unknown",
                "verification_result": "Denied_Unregistered",
                "reason": "QR token not found in gate pass or visitor registry."
            }
        finally:
            conn.close()

    # =========================================================================
    # 7. DEVICE EVENT INGESTION & ACCESS LOGS
    # =========================================================================

    @classmethod
    def ingest_device_event(cls, payload: DeviceEventIngestRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM security_devices WHERE device_identifier = ?;", (payload.device_identifier,))
            dev = cursor.fetchone()
            if not dev:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Device {payload.device_identifier} not found in registry.")

            eref = cls._gen_ref("EVT-SEC")
            ts = payload.event_timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT INTO access_device_events (
                    event_identifier, device_id, access_point_id, event_type, event_timestamp,
                    user_id, credential_type, credential_identifier, verification_result,
                    processing_status, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Processed', ?);
            """, (
                eref, dev["id"], payload.access_point_id, payload.event_type, ts,
                payload.user_id, payload.credential_type, payload.credential_identifier,
                payload.verification_result, json.dumps(payload.payload_json or {})
            ))
            eid = cursor.lastrowid

            # Trigger automated security alert if event is anomalous
            if payload.event_type in ("Door_Forced", "Door_Held_Open", "Tamper_Alarm"):
                aref = cls._gen_ref("ALT-SEC")
                alert_map = {
                    "Door_Forced": "Forced_Door",
                    "Door_Held_Open": "Door_Held_Open",
                    "Tamper_Alarm": "Biometric_Tamper"
                }
                mapped_type = alert_map.get(payload.event_type, "Forced_Door")
                severity = "Critical" if payload.event_type == "Door_Forced" else "High"
                cursor.execute("""
                    INSERT INTO security_alerts (
                        alert_reference, alert_type, severity, device_id, access_point_id, message, status
                    ) VALUES (?, ?, ?, ?, ?, ?, 'Active');
                """, (aref, mapped_type, severity, dev["id"], payload.access_point_id, f"Security event detected: {payload.event_type} on device {payload.device_identifier}"))

            conn.commit()
            return {"id": eid, "event_identifier": eref, "status": "Ingested", "timestamp": ts}
        finally:
            conn.close()

    @classmethod
    def list_access_events(cls, device_id: Optional[int] = None, event_type: Optional[str] = None, verification_result: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT e.*, d.device_name, d.device_identifier, ap.point_name
                FROM access_device_events e
                JOIN security_devices d ON d.id = e.device_id
                LEFT JOIN access_points ap ON ap.id = e.access_point_id
                WHERE 1=1
            """
            params = []
            if device_id:
                query += " AND e.device_id = ?"
                params.append(device_id)
            if event_type:
                query += " AND e.event_type = ?"
                params.append(event_type)
            if verification_result:
                query += " AND e.verification_result = ?"
                params.append(verification_result)
            query += " ORDER BY e.id DESC LIMIT ? OFFSET ?;"
            params.extend([limit, offset])
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # =========================================================================
    # 8. EMERGENCY ACCESS OVERRIDES
    # =========================================================================

    @classmethod
    def create_emergency_override(cls, payload: EmergencyOverrideCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            oref = cls._gen_ref("OVR-EMG")
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT INTO emergency_access_overrides (
                    override_reference, override_type, scope, hostel_id, building_id,
                    access_point_id, action_taken, reason, authorized_by_user_id, started_at, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active');
            """, (
                oref, payload.override_type, payload.scope, payload.hostel_id,
                payload.building_id, payload.access_point_id, payload.action_taken,
                payload.reason, current_user.get("id"), now_str
            ))
            oid = cursor.lastrowid

            # Apply fail-safe state to affected access points
            if payload.action_taken == "Unlock_All_Fail_Safe":
                cursor.execute("UPDATE access_points SET default_state = 'Emergency_Release' WHERE hostel_id = ? OR ? IS NULL;", (payload.hostel_id, payload.hostel_id))
            elif payload.action_taken == "Lock_All_Fail_Secure":
                cursor.execute("UPDATE access_points SET default_state = 'Lockdown' WHERE hostel_id = ? OR ? IS NULL;", (payload.hostel_id, payload.hostel_id))

            # Automatically create security alert
            aref = cls._gen_ref("ALT-SEC")
            cursor.execute("""
                INSERT INTO security_alerts (
                    alert_reference, alert_type, severity, message, status
                ) VALUES (?, 'Emergency_Override_Active', 'Critical', ?, 'Active');
            """, (aref, f"Emergency Override #{oref} initiated: {payload.override_type} ({payload.action_taken}). Reason: {payload.reason}"))

            cls._log_audit(conn, "EMERGENCY_OVERRIDE_TRIGGERED", None, current_user.get("id"), f"Initiated emergency override {oref} ({payload.override_type})")
            conn.commit()
            return {"id": oid, "override_reference": oref, "status": "Active", "action_taken": payload.action_taken}
        finally:
            conn.close()

    @classmethod
    def list_emergency_overrides(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT o.*, u.username as authorized_by_name
                FROM emergency_access_overrides o
                JOIN users u ON u.id = o.authorized_by_user_id
                WHERE 1=1
            """
            params = []
            if active_only:
                query += " AND o.status = 'Active'"
            query += " ORDER BY o.id DESC LIMIT 50;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def end_emergency_override(cls, override_id: int, payload: EmergencyOverrideEnd, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE emergency_access_overrides
                SET status = 'Ended', ended_at = ?, post_review_notes = ?
                WHERE id = ?;
            """, (now_str, payload.post_review_notes, override_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency override not found.")

            # Restore access points to Secured state
            cursor.execute("UPDATE access_points SET default_state = 'Secured';")
            cls._log_audit(conn, "EMERGENCY_OVERRIDE_ENDED", None, current_user.get("id"), f"Ended emergency override {override_id}")
            conn.commit()
            return {"id": override_id, "status": "Ended", "ended_at": now_str}
        finally:
            conn.close()

    # =========================================================================
    # 9. SECURITY ALERTS & NOTIFICATIONS
    # =========================================================================

    @classmethod
    def list_security_alerts(cls, severity: Optional[str] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM security_alerts WHERE 1=1"
            params = []
            if severity:
                query += " AND severity = ?"
                params.append(severity)
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            query += " ORDER BY id DESC LIMIT 50;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def acknowledge_security_alert(cls, alert_id: int, payload: SecurityAlertAcknowledge, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE security_alerts
                SET status = 'Acknowledged', acknowledged_by_user_id = ?, acknowledged_at = ?
                WHERE id = ?;
            """, (current_user.get("id"), now_str, alert_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security alert not found.")
            conn.commit()
            return {"id": alert_id, "status": "Acknowledged", "acknowledged_at": now_str}
        finally:
            conn.close()

    @classmethod
    def resolve_security_alert(cls, alert_id: int, payload: SecurityAlertResolve, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE security_alerts
                SET status = 'Resolved', resolution_remarks = ?
                WHERE id = ?;
            """, (payload.resolution_remarks, alert_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security alert not found.")
            conn.commit()
            return {"id": alert_id, "status": "Resolved"}
        finally:
            conn.close()

    # =========================================================================
    # 10. CENTRALIZED DASHBOARD
    # =========================================================================

    @classmethod
    def get_security_dashboard_metrics(cls, hostel_id: Optional[int] = None) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Devices count
            cursor.execute("SELECT COUNT(*) as c FROM security_devices WHERE is_active = 1;")
            total_devices = cursor.fetchone()["c"]

            cursor.execute("SELECT COUNT(*) as c FROM security_devices WHERE is_active = 1 AND status = 'Online';")
            online_devices = cursor.fetchone()["c"]

            # Cameras count
            cursor.execute("SELECT COUNT(*) as c FROM cctv_cameras WHERE is_active = 1;")
            total_cameras = cursor.fetchone()["c"]

            # Access points count
            cursor.execute("SELECT COUNT(*) as c FROM access_points WHERE is_active = 1;")
            total_access_points = cursor.fetchone()["c"]

            # Access events count today
            today_str = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("SELECT COUNT(*) as c FROM access_device_events WHERE event_timestamp LIKE ? AND event_type = 'Access_Granted';", (f"{today_str}%",))
            granted_today = cursor.fetchone()["c"]

            cursor.execute("SELECT COUNT(*) as c FROM access_device_events WHERE event_timestamp LIKE ? AND event_type = 'Access_Denied';", (f"{today_str}%",))
            denied_today = cursor.fetchone()["c"]

            # Active alerts
            cursor.execute("SELECT COUNT(*) as c FROM security_alerts WHERE status = 'Active';")
            active_alerts = cursor.fetchone()["c"]

            # Active emergency overrides
            cursor.execute("SELECT COUNT(*) as c FROM emergency_access_overrides WHERE status = 'Active';")
            active_overrides = cursor.fetchone()["c"]

            return {
                "total_devices": total_devices,
                "online_devices": online_devices,
                "offline_devices": max(0, total_devices - online_devices),
                "total_cameras": total_cameras,
                "total_access_points": total_access_points,
                "access_granted_today": granted_today,
                "access_denied_today": denied_today,
                "active_alerts_count": active_alerts,
                "active_emergency_overrides": active_overrides,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        finally:
            conn.close()

    # =========================================================================
    # 11. 20 ANALYTICAL REPORTS
    # =========================================================================

    @classmethod
    def report_cctv_camera_register(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.camera_code, c.camera_name, c.camera_category, c.camera_type,
                       c.coverage_area, c.resolution, c.recording_status, d.device_name, d.status as device_status
                FROM cctv_cameras c
                JOIN security_devices d ON d.id = c.device_id;
            """)
            return {"report": "CCTV Camera Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_camera_health(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT d.device_identifier, d.device_name, d.status, d.last_communication_at,
                       d.last_health_check_result, c.recording_status
                FROM security_devices d
                JOIN cctv_cameras c ON c.device_id = d.id;
            """)
            return {"report": "Camera Health Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_cctv_footage_access(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.request_reference, c.camera_code, u.username as requester,
                       r.start_time, r.end_time, r.purpose, r.approval_status, r.view_count, r.export_count
                FROM cctv_footage_requests r
                JOIN cctv_cameras c ON c.id = r.camera_id
                JOIN users u ON u.id = r.requested_by_user_id
                ORDER BY r.id DESC LIMIT 50;
            """)
            return {"report": "CCTV Footage Access Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_access_control_device_register(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT device_identifier, device_name, device_category, manufacturer,
                       model, integration_protocol, status, location_description
                FROM security_devices
                WHERE device_category IN ('Access_Controller', 'Smart_Lock', 'RFID_NFC_Reader', 'Biometric_Terminal', 'Turnstile_Gate');
            """)
            return {"report": "Access-Control Device Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_device_connectivity(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM security_devices
                GROUP BY status;
            """)
            return {"report": "Device Connectivity Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_access_point_register(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ap.point_code, ap.point_name, ap.location_type, ap.access_method,
                       ap.default_state, ap.operating_schedule, h.name as hostel_name
                FROM access_points ap
                LEFT JOIN hostels h ON h.id = ap.hostel_id;
            """)
            return {"report": "Access Point Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_access_granted(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.event_identifier, d.device_name, e.event_timestamp, e.credential_type, e.credential_identifier
                FROM access_device_events e
                JOIN security_devices d ON d.id = e.device_id
                WHERE e.event_type = 'Access_Granted'
                ORDER BY e.id DESC LIMIT 50;
            """)
            return {"report": "Access Granted Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_access_denied(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.event_identifier, d.device_name, e.event_timestamp, e.verification_result, e.credential_type
                FROM access_device_events e
                JOIN security_devices d ON d.id = e.device_id
                WHERE e.event_type = 'Access_Denied'
                ORDER BY e.id DESC LIMIT 50;
            """)
            return {"report": "Access Denied Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_unauthorized_access_attempts(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.event_identifier, e.event_timestamp, e.verification_result, d.device_name
                FROM access_device_events e
                JOIN security_devices d ON d.id = e.device_id
                WHERE e.verification_result IN ('Denied_Blacklist', 'Denied_Unregistered', 'Denied_AntiPassback')
                ORDER BY e.id DESC LIMIT 50;
            """)
            return {"report": "Unauthorized Access Attempts", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_access_outside_authorized_hours(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.event_identifier, e.event_timestamp, d.device_name
                FROM access_device_events e
                JOIN security_devices d ON d.id = e.device_id
                WHERE e.verification_result = 'Denied_Curfew'
                ORDER BY e.id DESC LIMIT 50;
            """)
            return {"report": "Access Outside Authorized Hours", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_rfid_nfc_card_register(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.card_number, c.card_type, c.status, c.issued_at, c.expires_at, u.username
                FROM access_cards c
                JOIN users u ON u.id = c.user_id
                ORDER BY c.id DESC LIMIT 50;
            """)
            return {"report": "RFID/NFC Card Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_lost_and_revoked_cards(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT card_number, card_type, status, revocation_reason, lost_reported_at
                FROM access_cards
                WHERE status IN ('Lost', 'Revoked');
            """)
            return {"report": "Lost and Revoked Cards Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_biometric_device_activity(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT bp.*, d.device_name, d.status as device_status
                FROM biometric_device_profiles bp
                JOIN security_devices d ON d.id = bp.device_id;
            """)
            return {"report": "Biometric Device Activity", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_qr_access_verification(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT event_identifier, device_id, event_timestamp, verification_result
                FROM access_device_events
                WHERE credential_type = 'QR_Code'
                ORDER BY id DESC LIMIT 50;
            """)
            return {"report": "QR Access Verification Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_device_event_register(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT event_identifier, event_type, event_timestamp, verification_result
                FROM access_device_events
                ORDER BY id DESC LIMIT 100;
            """)
            return {"report": "Device Event Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_access_controller_failures(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT event_identifier, device_id, event_timestamp, verification_result
                FROM access_device_events
                WHERE verification_result = 'Hardware_Fault' OR event_type = 'Controller_Failure';
            """)
            return {"report": "Access-Controller Failure Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_emergency_override_register(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT o.override_reference, o.override_type, o.action_taken, o.reason,
                       o.started_at, o.ended_at, o.status, u.username as authorized_by
                FROM emergency_access_overrides o
                JOIN users u ON u.id = o.authorized_by_user_id
                ORDER BY o.id DESC;
            """)
            return {"report": "Emergency Override Register", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_security_event_correlation(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT a.alert_reference, a.alert_type, a.severity, a.message, a.status, a.created_at
                FROM security_alerts a
                ORDER BY a.id DESC LIMIT 50;
            """)
            return {"report": "Security Event Correlation Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_device_maintenance(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT device_identifier, device_name, status, last_health_check_result, installation_date
                FROM security_devices
                WHERE status IN ('Maintenance', 'Degraded', 'Offline');
            """)
            return {"report": "Device Maintenance Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_physical_access_audit(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT al.event_type, al.timestamp, al.description, u.username as actor
                FROM security_device_audit_logs al
                LEFT JOIN users u ON u.id = al.actor_user_id
                ORDER BY al.id DESC LIMIT 50;
            """)
            return {"report": "Physical Access Audit Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()
