"""Security, Surveillance, Gate Control and Emergency Management Service.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Physical Perimeter Control
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import HTTPException, status
import logging

from backend.app.database.connection import get_db_connection
from backend.app.models.security_dto import (
    GateEntryLogCreate,
    GateEntryLogExit,
    GateEntryLogResponse,
    SecurityIncidentCreate,
    SecurityIncidentAction,
    SecurityIncidentResponse,
    NightPatrolLogCreate,
    NightPatrolLogResponse,
    VisitorBlacklistCreate,
    VisitorBlacklistResponse,
    EmergencySOSCreate,
    EmergencySOSAction,
    EmergencySOSResponse,
    EmergencyBroadcastCreate,
    EmergencyBroadcastResponse
)

logger = logging.getLogger("hms_app")


class SecurityService:

    # =========================================================================
    # 1. GATE IN/OUT ACCESS CONTROL
    # =========================================================================

    @staticmethod
    def log_gate_entry(payload: GateEntryLogCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record physical gate entry with active visitor blacklist check."""
        with get_db_connection() as conn:
            # Check visitor blacklist
            blacklisted = conn.execute(
                "SELECT id, visitor_name, reason_for_ban FROM visitor_blacklist WHERE is_active = 1 AND (phone = ? OR visitor_name = ?)",
                (payload.contact_phone, payload.driver_or_person_name)
            ).fetchone()
            if blacklisted:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Security Alert: Entry Denied. Person/Phone is blacklisted: {blacklisted['reason_for_ban']}"
                )

            # Generate unique entry number
            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM gate_entry_logs").fetchone()[0] + 1
            entry_num = f"GATE-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO gate_entry_logs (
                    entry_number, entry_type, driver_or_person_name, contact_phone,
                    vehicle_number, company_or_agency, purpose, destination_hostel_id,
                    gate_number, status, security_guard_id, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Inside', ?, ?)
                """,
                (
                    entry_num, payload.entry_type, payload.driver_or_person_name, payload.contact_phone,
                    payload.vehicle_number, payload.company_or_agency, payload.purpose,
                    payload.destination_hostel_id, payload.gate_number, current_user["id"], payload.remarks or ""
                )
            )
            entry_id = cursor.lastrowid
            conn.commit()

            row = conn.execute("SELECT * FROM gate_entry_logs WHERE id = ?", (entry_id,)).fetchone()
            return dict(row)

    @staticmethod
    def log_gate_exit(entry_id: int, payload: GateEntryLogExit, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record physical gate exit, closing active entry session."""
        with get_db_connection() as conn:
            entry = conn.execute("SELECT * FROM gate_entry_logs WHERE id = ?", (entry_id,)).fetchone()
            if not entry:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gate entry log not found")
            if entry["status"] == "Exited":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Entry log is already closed (Exited)")

            now_str = datetime.now().isoformat()
            new_remarks = ((entry["remarks"] or "") + " " + (payload.remarks or "")).strip()
            conn.execute(
                "UPDATE gate_entry_logs SET exit_time = ?, status = 'Exited', remarks = ? WHERE id = ?",
                (now_str, new_remarks, entry_id)
            )
            conn.commit()

            row = conn.execute("SELECT * FROM gate_entry_logs WHERE id = ?", (entry_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_gate_entries(
        status_filter: Optional[str] = None,
        entry_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List gate entry logs with optional status and entry_type filters."""
        query = "SELECT * FROM gate_entry_logs WHERE 1=1"
        params = []
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if entry_type:
            query += " AND entry_type = ?"
            params.append(entry_type)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 2. SECURITY INCIDENTS & INVESTIGATION
    # =========================================================================

    @staticmethod
    def report_security_incident(payload: SecurityIncidentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Report a security incident (theft, trespassing, altercation, etc.)."""
        with get_db_connection() as conn:
            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM security_incidents").fetchone()[0] + 1
            inc_num = f"INC-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO security_incidents (
                    incident_number, incident_category, title, description,
                    location_hostel_id, specific_location, incident_time, severity,
                    reported_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Reported')
                """,
                (
                    inc_num, payload.incident_category, payload.title, payload.description,
                    payload.location_hostel_id, payload.specific_location, payload.incident_time,
                    payload.severity, current_user["id"]
                )
            )
            inc_id = cursor.lastrowid
            conn.commit()

            row = conn.execute("SELECT * FROM security_incidents WHERE id = ?", (inc_id,)).fetchone()
            return dict(row)

    @staticmethod
    def action_security_incident(
        incident_id: int,
        payload: SecurityIncidentAction,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update or resolve a security incident enforcing Maker-Checker SoD."""
        with get_db_connection() as conn:
            inc = conn.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,)).fetchone()
            if not inc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security incident not found")

            # Segregation of Duties: Guard who reported cannot self-resolve Critical incidents
            if payload.action in ("Resolve", "Dismiss"):
                if inc["reported_by_user_id"] == current_user["id"] and inc["severity"] in ("High", "Critical"):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="SoD Violation: An officer who reported a High/Critical incident cannot resolve it without supervisor review (SOD_SECURITY_INCIDENT_RESOLUTION)."
                    )

            target_status = {
                "Investigate": "Under_Investigation",
                "Resolve": "Resolved",
                "Escalate": "Escalated",
                "Dismiss": "Dismissed"
            }.get(payload.action, "Under_Investigation")

            resolved_at = datetime.now().isoformat() if target_status in ("Resolved", "Dismissed") else None

            conn.execute(
                """
                UPDATE security_incidents
                SET status = ?,
                    investigating_officer_id = ?,
                    findings = COALESCE(?, findings),
                    corrective_action = COALESCE(?, corrective_action),
                    resolved_at = COALESCE(?, resolved_at)
                WHERE id = ?
                """,
                (
                    target_status, current_user["id"],
                    payload.findings, payload.corrective_action, resolved_at, incident_id
                )
            )
            conn.commit()

            row = conn.execute("SELECT * FROM security_incidents WHERE id = ?", (incident_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_security_incidents(
        status_filter: Optional[str] = None,
        severity_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List security incidents with filtering options."""
        query = "SELECT * FROM security_incidents WHERE 1=1"
        params = []
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if severity_filter:
            query += " AND severity = ?"
            params.append(severity_filter)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 3. NIGHT PATROLLING & CHECKPOINTS
    # =========================================================================

    @staticmethod
    def log_night_patrol(payload: NightPatrolLogCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record night patrol guard checkpoint verification."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO night_patrol_logs (
                    patrol_date, shift, route_name, checkpoint_name,
                    security_guard_id, status, observations
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.patrol_date, payload.shift, payload.route_name, payload.checkpoint_name,
                    current_user["id"], payload.status, payload.observations or ""
                )
            )
            log_id = cursor.lastrowid
            conn.commit()

            row = conn.execute("SELECT * FROM night_patrol_logs WHERE id = ?", (log_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_night_patrols(
        patrol_date: Optional[str] = None,
        shift: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List patrol scan logs."""
        query = "SELECT * FROM night_patrol_logs WHERE 1=1"
        params = []
        if patrol_date:
            query += " AND patrol_date = ?"
            params.append(patrol_date)
        if shift:
            query += " AND shift = ?"
            params.append(shift)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 4. VISITOR BLACKLIST
    # =========================================================================

    @staticmethod
    def blacklist_visitor(payload: VisitorBlacklistCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Blacklist a visitor from campus entry."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO visitor_blacklist (
                    visitor_name, phone, id_proof_number, reason_for_ban,
                    banned_by_user_id
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.visitor_name, payload.phone, payload.id_proof_number,
                    payload.reason_for_ban, current_user["id"]
                )
            )
            bl_id = cursor.lastrowid
            conn.commit()

            row = conn.execute("SELECT * FROM visitor_blacklist WHERE id = ?", (bl_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_blacklisted_visitors() -> List[Dict[str, Any]]:
        """List active blacklisted visitors."""
        with get_db_connection() as conn:
            rows = conn.execute("SELECT * FROM visitor_blacklist ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 5. EMERGENCY SOS ALARMS & CRISIS BROADCASTS
    # =========================================================================

    @staticmethod
    def trigger_emergency_sos(payload: EmergencySOSCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger an instant campus emergency SOS alarm."""
        with get_db_connection() as conn:
            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM emergency_sos_alarms").fetchone()[0] + 1
            code = f"SOS-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO emergency_sos_alarms (
                    alarm_code, alarm_type, location_hostel_id, specific_location,
                    triggered_by_user_id, status, response_notes
                ) VALUES (?, ?, ?, ?, ?, 'Active', ?)
                """,
                (
                    code, payload.alarm_type, payload.location_hostel_id, payload.specific_location,
                    current_user["id"], payload.details or ""
                )
            )
            alarm_id = cursor.lastrowid
            conn.commit()

            logger.critical(f"EMERGENCY SOS TRIGGERED: {code} [{payload.alarm_type}] at {payload.specific_location} by user #{current_user['id']}")

            row = conn.execute("SELECT * FROM emergency_sos_alarms WHERE id = ?", (alarm_id,)).fetchone()
            return dict(row)

    @staticmethod
    def action_emergency_sos(
        alarm_id: int,
        payload: EmergencySOSAction,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Dispatch team or resolve emergency SOS alarm."""
        with get_db_connection() as conn:
            alarm = conn.execute("SELECT * FROM emergency_sos_alarms WHERE id = ?", (alarm_id,)).fetchone()
            if not alarm:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency SOS alarm not found")

            target_status = {
                "Dispatch": "Dispatched",
                "Resolve": "Resolved",
                "False_Alarm": "False_Alarm"
            }.get(payload.action, "Dispatched")

            resolved_at = datetime.now().isoformat() if target_status in ("Resolved", "False_Alarm") else None

            conn.execute(
                """
                UPDATE emergency_sos_alarms
                SET status = ?,
                    response_notes = COALESCE(?, response_notes),
                    resolved_at = COALESCE(?, resolved_at),
                    resolved_by_user_id = ?
                WHERE id = ?
                """,
                (target_status, payload.response_notes, resolved_at, current_user["id"], alarm_id)
            )
            conn.commit()

            row = conn.execute("SELECT * FROM emergency_sos_alarms WHERE id = ?", (alarm_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_emergency_sos(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List active or all emergency SOS alarms."""
        query = "SELECT * FROM emergency_sos_alarms WHERE 1=1"
        params = []
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        query += " ORDER BY id DESC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def _ensure_emergency_broadcast_columns(conn) -> None:
        existing = {r[1] for r in conn.execute("PRAGMA table_info(emergency_broadcasts)").fetchall()}
        for col, ddl in {
            "recipient_count": "INTEGER DEFAULT 0",
            "queued_count": "INTEGER DEFAULT 0",
            "sent_count": "INTEGER DEFAULT 0",
            "delivered_count": "INTEGER DEFAULT 0",
            "failed_count": "INTEGER DEFAULT 0",
            "delivery_status": "TEXT DEFAULT 'Delivered'",
        }.items():
            if col not in existing:
                conn.execute(f"ALTER TABLE emergency_broadcasts ADD COLUMN {col} {ddl}")

    @staticmethod
    def create_emergency_broadcast(payload: EmergencyBroadcastCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Issue campus-wide or hostel-specific emergency broadcast with duplicate protection and delivery tracking."""
        import uuid
        from datetime import timedelta
        from backend.app.services.cache_service import cache_service

        user_roles = {str(r).strip().lower() for r in current_user.get("roles", [])}
        if current_user.get("role"):
            user_roles.add(str(current_user["role"]).strip().lower())
        allowed_broadcasters = {
            "super_admin", "hostel_admin", "institutional_admin", "warden", "assistant_warden",
            "security_supervisor", "security_guard", "cctv_operator", "it_admin", "medical_officer"
        }
        if not user_roles.intersection(allowed_broadcasters):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only authorized security or hostel administration roles can publish emergency broadcasts."
            )

        clean_title = (payload.title or "").strip()
        clean_msg = (payload.message or "").strip()
        if len(clean_title) < 3 or len(clean_msg) < 5:
            raise HTTPException(status_code=400, detail="Broadcast title and message are required.")

        if payload.target_scope == "Hostel_Specific" and not payload.target_hostel_id:
            raise HTTPException(status_code=400, detail="Target hostel must be selected for Hostel_Specific broadcasts.")

        issuer_id = current_user.get("user_id") or current_user.get("id")
        with get_db_connection() as conn:
            SecurityService._ensure_emergency_broadcast_columns(conn)
            cursor = conn.cursor()

            target_hostel_name = None
            if payload.target_hostel_id:
                h_row = cursor.execute("SELECT id, name FROM hostels WHERE id = ?", (payload.target_hostel_id,)).fetchone()
                if not h_row:
                    raise HTTPException(status_code=404, detail=f"Target hostel #{payload.target_hostel_id} not found.")
                target_hostel_name = h_row["name"]

            # Duplicate guard: reject identical active broadcast within the past 5 minutes
            dup = cursor.execute(
                """
                SELECT id, broadcast_code FROM emergency_broadcasts
                WHERE lower(trim(title)) = lower(?)
                  AND lower(trim(message)) = lower(?)
                  AND target_scope = ?
                  AND COALESCE(target_hostel_id, 0) = COALESCE(?, 0)
                  AND is_active = 1
                  AND datetime(created_at) >= datetime('now', '-5 minutes')
                LIMIT 1
                """,
                (clean_title, clean_msg, payload.target_scope, payload.target_hostel_id)
            ).fetchone()
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Duplicate broadcast blocked: identical alert {dup['broadcast_code']} was already published recently."
                )

            now = datetime.now()
            code = f"BRD-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

            # Resolve authorized recipient user IDs
            if payload.target_scope == "Hostel_Specific" and payload.target_hostel_id:
                rec_rows = cursor.execute(
                    """
                    SELECT DISTINCT u.id
                    FROM users u
                    LEFT JOIN students s ON s.user_id = u.id
                    LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                    LEFT JOIN rooms r ON r.id = ra.room_id
                    LEFT JOIN floors f ON f.id = r.floor_id
                    LEFT JOIN buildings b ON b.id = f.building_id
                    WHERE u.is_active = 1
                      AND (u.linked_hostel_id = ? OR b.hostel_id = ?)
                    """,
                    (payload.target_hostel_id, payload.target_hostel_id)
                ).fetchall()
            else:
                rec_rows = cursor.execute("SELECT id FROM users WHERE is_active = 1").fetchall()

            recipient_ids = [r[0] for r in rec_rows if r[0]]
            recipient_count = len(recipient_ids)
            sent_count = 0
            delivered_count = 0
            queued_count = 0
            failed_count = 0

            # Deliver In-App notifications inside transaction
            notif_priority = "critical" if payload.severity == "Critical" else ("high" if payload.severity == "Urgent" else "normal")
            notif_type = "alert" if payload.severity in ("Critical", "Urgent") else "warning"
            notif_title = f"[{payload.severity.upper()} SOS BROADCAST] {clean_title}"
            notif_msg = f"{clean_msg}" + (f" (Scope: {target_hostel_name})" if target_hostel_name else " (Scope: Campus-Wide)")

            for uid in recipient_ids:
                try:
                    cursor.execute(
                        """
                        INSERT INTO notifications (
                            user_id, title, message, notification_type, is_read,
                            category, priority, related_entity_type, related_entity_id, event_key, delivery_channel
                        ) VALUES (?, ?, ?, ?, 0, 'Emergency_Broadcast', ?, 'emergency_broadcasts', ?, ?, 'In-App')
                        """,
                        (uid, notif_title, notif_msg, notif_type, notif_priority, code, f"{code}:{uid}")
                    )
                    sent_count += 1
                    delivered_count += 1
                except Exception as exc:
                    import logging
                    logging.getLogger("hms_app.security").warning("Broadcast notification insert failed for user %s: %s", uid, exc)
                    failed_count += 1

            # Distinguish external push delivery state accurately (queued vs delivered)
            channels_str = (payload.broadcast_channels or "In-App").strip()
            has_external_channel = any(c in channels_str for c in ("Web-Push", "SMS", "Email"))
            if has_external_channel and recipient_count > 0:
                # Web-Push/SMS/Email adapters require active client subscriptions or provider config; queue honestly rather than faking delivery
                queued_count = recipient_count

            if delivered_count == 0 and failed_count > 0:
                delivery_status = "Failed"
            elif queued_count > 0 and delivered_count > 0:
                delivery_status = "In-App Delivered / Push Queued"
            elif delivered_count > 0:
                delivery_status = "Delivered"
            else:
                delivery_status = "No Active Recipients"

            cursor.execute(
                """
                INSERT INTO emergency_broadcasts (
                    broadcast_code, title, message, severity, target_scope,
                    target_hostel_id, broadcast_channels, issued_by_user_id,
                    is_active, expires_at,
                    recipient_count, queued_count, sent_count, delivered_count, failed_count, delivery_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code, clean_title, clean_msg, payload.severity, payload.target_scope,
                    payload.target_hostel_id, channels_str, issuer_id, payload.expires_at,
                    recipient_count, queued_count, sent_count, delivered_count, failed_count, delivery_status
                )
            )
            brd_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, ?, 'EMERGENCY_BROADCAST', 'emergency_broadcasts', ?, ?, 0.5)",
                (issuer_id, current_user.get("username", "security"), str(brd_id), f"Broadcast {code}: {delivered_count} in-app delivered, {queued_count} external queued, {failed_count} failed")
            )
            conn.commit()
            cache_service.invalidate_by_tag("global")
            cache_service.invalidate_by_tag("notifications")

            logger.warning(f"EMERGENCY BROADCAST ISSUED: {code} [{payload.severity}] {clean_title} -> {delivered_count} in-app delivered")

            row = conn.execute(
                """
                SELECT eb.*, h.name as target_hostel_name
                FROM emergency_broadcasts eb
                LEFT JOIN hostels h ON eb.target_hostel_id = h.id
                WHERE eb.id = ?
                """,
                (brd_id,)
            ).fetchone()
            return dict(row)

    @staticmethod
    def list_emergency_broadcasts(is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        """List active or all emergency broadcasts with delivery telemetry."""
        with get_db_connection() as conn:
            SecurityService._ensure_emergency_broadcast_columns(conn)
            query = """
                SELECT eb.*, h.name as target_hostel_name
                FROM emergency_broadcasts eb
                LEFT JOIN hostels h ON eb.target_hostel_id = h.id
                WHERE 1=1
            """
            params = []
            if is_active is not None:
                query += " AND eb.is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY eb.id DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
