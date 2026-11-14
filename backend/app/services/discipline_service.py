"""Disciplinary Management Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

import sqlite3
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.discipline_dto import (
    DisciplinaryIncidentCreate,
    DisciplinaryIncidentUpdate,
    DisciplinaryIncidentResponse,
    DisciplinaryActionCreate,
    DisciplinaryActionResponse,
    DisciplinaryAppealRequest,
    DisciplinaryAppealDecisionRequest
)
from backend.app.utils.logger import logger


class DisciplineService:
    """Service handling student conduct incidents, hearings, sanctions, and Maker-Checker appeals."""

    @staticmethod
    def _generate_incident_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM disciplinary_incidents;")
        count = (cursor.fetchone()[0] or 0) + 1
        return f"INC-{year}-{count:04d}"

    @staticmethod
    def _generate_action_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM disciplinary_actions;")
        count = (cursor.fetchone()[0] or 0) + 1
        return f"DISC-{year}-{count:04d}"

    @staticmethod
    def report_incident(payload: DisciplinaryIncidentCreate, current_user: Dict[str, Any]) -> DisciplinaryIncidentResponse:
        """Report a new disciplinary incident against a resident student."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Verify student exists
            cursor.execute("""
                SELECT s.id, s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       h.name as hostel_name, r.room_number
                FROM students s
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings b ON b.id = f.building_id
                LEFT JOIN hostels h ON h.id = b.hostel_id
                WHERE s.id = ?;
            """, (payload.student_id,))
            student = cursor.fetchone()
            if not student:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Student ID {payload.student_id} not found.")

            incident_num = DisciplineService._generate_incident_number(conn)
            cursor.execute("""
                INSERT INTO disciplinary_incidents (
                    incident_number, student_id, reported_by, category, severity,
                    title, description, incident_date, incident_time, location,
                    witness_statements, evidence_urls, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Reported');
            """, (
                incident_num, payload.student_id, user_id, payload.category, payload.severity,
                payload.title, payload.description, payload.incident_date, payload.incident_time,
                payload.location, payload.witness_statements or "", payload.evidence_urls or ""
            ))
            incident_id = cursor.lastrowid
            conn.commit()

            return DisciplineService.get_incident_details(incident_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def update_incident(incident_id: int, payload: DisciplinaryIncidentUpdate, current_user: Dict[str, Any]) -> DisciplinaryIncidentResponse:
        """Update incident investigation findings and status."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM disciplinary_incidents WHERE id = ?;", (incident_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident ID {incident_id} not found.")

            updates = []
            params = []
            if payload.status:
                updates.append("status = ?")
                params.append(payload.status)
            if payload.investigating_officer_id:
                updates.append("investigating_officer_id = ?")
                params.append(payload.investigating_officer_id)
            if payload.findings is not None:
                updates.append("findings = ?")
                params.append(payload.findings)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(incident_id)
                cursor.execute(f"UPDATE disciplinary_incidents SET {', '.join(updates)} WHERE id = ?;", tuple(params))
                conn.commit()

            return DisciplineService.get_incident_details(incident_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def get_incidents(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[DisciplinaryIncidentResponse]:
        """Query disciplinary incidents with role-scoped filtering."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT di.id, di.incident_number, di.student_id,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       r.room_number, h.name as hostel_name,
                       di.reported_by, u.username as reported_by_name,
                       di.category, di.severity, di.title, di.description,
                       di.incident_date, di.incident_time, di.location,
                       di.witness_statements, di.evidence_urls, di.status,
                       di.investigating_officer_id, inv.username as investigating_officer_name,
                       di.findings, di.created_at
                FROM disciplinary_incidents di
                JOIN students s ON s.id = di.student_id
                JOIN users u ON u.id = di.reported_by
                LEFT JOIN users inv ON inv.id = di.investigating_officer_id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings b ON b.id = f.building_id
                LEFT JOIN hostels h ON h.id = b.hostel_id
                WHERE 1=1
            """
            params = []

            # Student scope: students can only see incidents involving themselves
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("id"),))
                st_row = cursor.fetchone()
                student_id = st_row[0] if st_row else -1
                query += " AND di.student_id = ?"
                params.append(student_id)
            elif filters.get("student_id"):
                query += " AND di.student_id = ?"
                params.append(filters["student_id"])

            if filters.get("status"):
                query += " AND di.status = ?"
                params.append(filters["status"])
            if filters.get("category"):
                query += " AND di.category = ?"
                params.append(filters["category"])
            if filters.get("severity"):
                query += " AND di.severity = ?"
                params.append(filters["severity"])
            if filters.get("hostel_id"):
                query += " AND b.hostel_id = ?"
                params.append(filters["hostel_id"])

            query += " ORDER BY di.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()

            results = []
            for row in rows:
                results.append(DisciplinaryIncidentResponse(
                    id=row[0],
                    incident_number=row[1],
                    student_id=row[2],
                    student_name=row[3],
                    student_roll_no=row[4],
                    room_number=row[5],
                    hostel_name=row[6],
                    reported_by=row[7],
                    reported_by_name=row[8],
                    category=row[9],
                    severity=row[10],
                    title=row[11],
                    description=row[12],
                    incident_date=row[13],
                    incident_time=row[14],
                    location=row[15],
                    witness_statements=row[16] or "",
                    evidence_urls=row[17] or "",
                    status=row[18],
                    investigating_officer_id=row[19],
                    investigating_officer_name=row[20],
                    findings=row[21] or "",
                    created_at=str(row[22])
                ))
            return results
        finally:
            conn.close()

    @staticmethod
    def get_incident_details(incident_id: int, current_user: Dict[str, Any]) -> DisciplinaryIncidentResponse:
        """Fetch complete incident dossier including associated disciplinary actions."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT di.id, di.incident_number, di.student_id,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       r.room_number, h.name as hostel_name,
                       di.reported_by, u.username as reported_by_name,
                       di.category, di.severity, di.title, di.description,
                       di.incident_date, di.incident_time, di.location,
                       di.witness_statements, di.evidence_urls, di.status,
                       di.investigating_officer_id, inv.username as investigating_officer_name,
                       di.findings, di.created_at
                FROM disciplinary_incidents di
                JOIN students s ON s.id = di.student_id
                JOIN users u ON u.id = di.reported_by
                LEFT JOIN users inv ON inv.id = di.investigating_officer_id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings b ON b.id = f.building_id
                LEFT JOIN hostels h ON h.id = b.hostel_id
                WHERE di.id = ?;
            """, (incident_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident ID {incident_id} not found.")

            # Fetch linked actions
            cursor.execute("""
                SELECT da.id, da.action_number, da.action_type, da.description,
                       da.fine_amount_paise, da.status, da.appeal_status, da.issued_at
                FROM disciplinary_actions da
                WHERE da.incident_id = ?
                ORDER BY da.id ASC;
            """, (incident_id,))
            actions = [
                {
                    "id": a[0], "action_number": a[1], "action_type": a[2],
                    "description": a[3], "fine_amount_inr": (a[4] or 0) / 100.0,
                    "status": a[5], "appeal_status": a[6], "issued_at": str(a[7])
                }
                for a in cursor.fetchall()
            ]

            return DisciplinaryIncidentResponse(
                id=row[0],
                incident_number=row[1],
                student_id=row[2],
                student_name=row[3],
                student_roll_no=row[4],
                room_number=row[5],
                hostel_name=row[6],
                reported_by=row[7],
                reported_by_name=row[8],
                category=row[9],
                severity=row[10],
                title=row[11],
                description=row[12],
                incident_date=row[13],
                incident_time=row[14],
                location=row[15],
                witness_statements=row[16] or "",
                evidence_urls=row[17] or "",
                status=row[18],
                investigating_officer_id=row[19],
                investigating_officer_name=row[20],
                findings=row[21] or "",
                created_at=str(row[22]),
                actions=actions
            )
        finally:
            conn.close()

    @staticmethod
    def issue_action(payload: DisciplinaryActionCreate, current_user: Dict[str, Any]) -> DisciplinaryActionResponse:
        """Issue a formal disciplinary action against a student for an incident."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Verify incident
            cursor.execute("SELECT id, student_id FROM disciplinary_incidents WHERE id = ?;", (payload.incident_id,))
            inc = cursor.fetchone()
            if not inc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident ID {payload.incident_id} not found.")
            if inc[1] != payload.student_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student ID does not match the incident.")

            action_num = DisciplineService._generate_action_number(conn)
            cursor.execute("""
                INSERT INTO disciplinary_actions (
                    action_number, incident_id, student_id, action_type, description,
                    fine_amount_paise, suspension_start_date, suspension_end_date,
                    issued_by, hearing_date, defense_statement, appeal_status, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'None', 'Active');
            """, (
                action_num, payload.incident_id, payload.student_id, payload.action_type,
                payload.description, payload.fine_amount_paise, payload.suspension_start_date,
                payload.suspension_end_date, user_id, payload.hearing_date,
                payload.defense_statement or ""
            ))
            action_id = cursor.lastrowid

            # Update incident status to Action_Taken
            cursor.execute("UPDATE disciplinary_incidents SET status = 'Action_Taken', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (payload.incident_id,))
            conn.commit()

            return DisciplineService.get_action_details(action_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def get_action_details(action_id: int, current_user: Dict[str, Any]) -> DisciplinaryActionResponse:
        """Fetch disciplinary action details by ID."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT da.id, da.action_number, da.incident_id, di.incident_number, di.title as incident_title,
                       da.student_id, s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       da.action_type, da.description, da.fine_amount_paise,
                       da.suspension_start_date, da.suspension_end_date,
                       da.issued_by, u.username as issued_by_name, da.issued_at,
                       da.hearing_date, da.defense_statement, da.appeal_status, da.appeal_reason,
                       da.appeal_reviewed_by, rev.username as appeal_reviewed_by_name,
                       da.appeal_decision_at, da.appeal_remarks, da.status
                FROM disciplinary_actions da
                JOIN disciplinary_incidents di ON di.id = da.incident_id
                JOIN students s ON s.id = da.student_id
                JOIN users u ON u.id = da.issued_by
                LEFT JOIN users rev ON rev.id = da.appeal_reviewed_by
                WHERE da.id = ?;
            """, (action_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Disciplinary Action ID {action_id} not found.")

            return DisciplinaryActionResponse(
                id=row[0],
                action_number=row[1],
                incident_id=row[2],
                incident_number=row[3],
                incident_title=row[4],
                student_id=row[5],
                student_name=row[6],
                student_roll_no=row[7],
                action_type=row[8],
                description=row[9],
                fine_amount_paise=row[10] or 0,
                fine_amount_inr=(row[10] or 0) / 100.0,
                suspension_start_date=row[11],
                suspension_end_date=row[12],
                issued_by=row[13],
                issued_by_name=row[14],
                issued_at=str(row[15]),
                hearing_date=row[16],
                defense_statement=row[17] or "",
                appeal_status=row[18] or "None",
                appeal_reason=row[19] or "",
                appeal_reviewed_by=row[20],
                appeal_reviewed_by_name=row[21],
                appeal_decision_at=str(row[22]) if row[22] else None,
                appeal_remarks=row[23] or "",
                status=row[24]
            )
        finally:
            conn.close()

    @staticmethod
    def get_actions(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[DisciplinaryActionResponse]:
        """List disciplinary actions with filters."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT da.id, da.action_number, da.incident_id, di.incident_number, di.title as incident_title,
                       da.student_id, s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       da.action_type, da.description, da.fine_amount_paise,
                       da.suspension_start_date, da.suspension_end_date,
                       da.issued_by, u.username as issued_by_name, da.issued_at,
                       da.hearing_date, da.defense_statement, da.appeal_status, da.appeal_reason,
                       da.appeal_reviewed_by, rev.username as appeal_reviewed_by_name,
                       da.appeal_decision_at, da.appeal_remarks, da.status
                FROM disciplinary_actions da
                JOIN disciplinary_incidents di ON di.id = da.incident_id
                JOIN students s ON s.id = da.student_id
                JOIN users u ON u.id = da.issued_by
                LEFT JOIN users rev ON rev.id = da.appeal_reviewed_by
                WHERE 1=1
            """
            params = []
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("id"),))
                st_row = cursor.fetchone()
                student_id = st_row[0] if st_row else -1
                query += " AND da.student_id = ?"
                params.append(student_id)
            elif filters.get("student_id"):
                query += " AND da.student_id = ?"
                params.append(filters["student_id"])

            if filters.get("incident_id"):
                query += " AND da.incident_id = ?"
                params.append(filters["incident_id"])
            if filters.get("action_type"):
                query += " AND da.action_type = ?"
                params.append(filters["action_type"])
            if filters.get("status"):
                query += " AND da.status = ?"
                params.append(filters["status"])

            query += " ORDER BY da.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            return [
                DisciplinaryActionResponse(
                    id=row[0],
                    action_number=row[1],
                    incident_id=row[2],
                    incident_number=row[3],
                    incident_title=row[4],
                    student_id=row[5],
                    student_name=row[6],
                    student_roll_no=row[7],
                    action_type=row[8],
                    description=row[9],
                    fine_amount_paise=row[10] or 0,
                    fine_amount_inr=(row[10] or 0) / 100.0,
                    suspension_start_date=row[11],
                    suspension_end_date=row[12],
                    issued_by=row[13],
                    issued_by_name=row[14],
                    issued_at=str(row[15]),
                    hearing_date=row[16],
                    defense_statement=row[17] or "",
                    appeal_status=row[18] or "None",
                    appeal_reason=row[19] or "",
                    appeal_reviewed_by=row[20],
                    appeal_reviewed_by_name=row[21],
                    appeal_decision_at=str(row[22]) if row[22] else None,
                    appeal_remarks=row[23] or "",
                    status=row[24]
                )
                for row in rows
            ]
        finally:
            conn.close()

    @staticmethod
    def submit_appeal(action_id: int, payload: DisciplinaryAppealRequest, current_user: Dict[str, Any]) -> DisciplinaryActionResponse:
        """Submit a formal appeal against a disciplinary action."""
        user_id = current_user.get("id")
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, student_id, appeal_status, status FROM disciplinary_actions WHERE id = ?;", (action_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Disciplinary Action ID {action_id} not found.")

            if row[2] in ["Upheld", "Overturned"]:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Appeal already resolved with status '{row[2]}'.")

            cursor.execute("""
                UPDATE disciplinary_actions
                SET appeal_status = 'Appealed', appeal_reason = ?
                WHERE id = ?;
            """, (payload.appeal_reason, action_id))
            conn.commit()

            return DisciplineService.get_action_details(action_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def decide_appeal(action_id: int, payload: DisciplinaryAppealDecisionRequest, current_user: Dict[str, Any]) -> DisciplinaryActionResponse:
        """Rule on a disciplinary appeal with Maker-Checker SoD enforcement."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, issued_by, appeal_status, status FROM disciplinary_actions WHERE id = ?;", (action_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Disciplinary Action ID {action_id} not found.")

            issued_by = row[1]
            # Poka-Yoke / Maker-Checker SoD Enforcement:
            if user_id == issued_by:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Separation of Duties violation (SOD_DISCIPLINE_HEARING_APPEAL): The officer who issued this sanction cannot decide the appeal."
                )

            new_status = "Overturned" if payload.appeal_decision == "Overturned" else "Active"
            cursor.execute("""
                UPDATE disciplinary_actions
                SET appeal_status = ?, appeal_reviewed_by = ?, appeal_decision_at = CURRENT_TIMESTAMP,
                    appeal_remarks = ?, status = ?
                WHERE id = ?;
            """, (payload.appeal_decision, user_id, payload.appeal_remarks, new_status, action_id))
            conn.commit()

            return DisciplineService.get_action_details(action_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def log_curfew_breach(student_id: int, outpass_id: int, outpass_number: str, expected_return: str, actual_return: str, guard_id: int, conn: Optional[sqlite3.Connection] = None) -> int:
        """Automated system logging of curfew violations upon gate check-in."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            cursor = conn.cursor()
            incident_num = DisciplineService._generate_incident_number(conn)
            title = f"Curfew Breach - Outpass {outpass_number}"
            description = (
                f"Student failed to return by the approved curfew time.\n"
                f"Expected return: {expected_return}\n"
                f"Actual return recorded at gate: {actual_return}\n"
                f"Logged automatically by Gate Security Guard ID {guard_id}."
            )
            today_str = date.today().isoformat()
            cursor.execute("""
                INSERT INTO disciplinary_incidents (
                    incident_number, student_id, reported_by, category, severity,
                    title, description, incident_date, incident_time, location,
                    witness_statements, status
                ) VALUES (?, ?, ?, 'Curfew Breach', 'Medium', ?, ?, ?, ?, 'Hostel Main Gate', 'Gate Security Automated Sensor Log', 'Reported');
            """, (
                incident_num, student_id, guard_id, title, description, today_str,
                datetime.now().strftime("%H:%M:%S")
            ))
            incident_id = cursor.lastrowid

            # Link incident to outpass
            cursor.execute("UPDATE outpasses SET is_curfew_violation = 1, infraction_id = ? WHERE id = ?;", (incident_id, outpass_id))
            if should_close:
                conn.commit()
            return incident_id
        finally:
            if should_close:
                conn.close()
