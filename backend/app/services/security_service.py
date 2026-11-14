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
    def create_emergency_broadcast(payload: EmergencyBroadcastCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Issue campus-wide or hostel-specific emergency broadcast."""
        with get_db_connection() as conn:
            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM emergency_broadcasts").fetchone()[0] + 1
            code = f"BRD-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO emergency_broadcasts (
                    broadcast_code, title, message, severity, target_scope,
                    target_hostel_id, broadcast_channels, issued_by_user_id,
                    is_active, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    code, payload.title, payload.message, payload.severity, payload.target_scope,
                    payload.target_hostel_id, payload.broadcast_channels, current_user["id"], payload.expires_at
                )
            )
            brd_id = cursor.lastrowid
            conn.commit()

            logger.warning(f"EMERGENCY BROADCAST ISSUED: {code} [{payload.severity}] {payload.title}")

            row = conn.execute("SELECT * FROM emergency_broadcasts WHERE id = ?", (brd_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_emergency_broadcasts(is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        """List active or all emergency broadcasts."""
        query = "SELECT * FROM emergency_broadcasts WHERE 1=1"
        params = []
        if is_active is not None:
            query += " AND is_active = ?"
            params.append(1 if is_active else 0)
        query += " ORDER BY id DESC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
