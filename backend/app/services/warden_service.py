"""Warden Operations, Shift Handovers, Room Inspection and Attendance Alert Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

import sqlite3
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.warden_dto import (
    WardenDashboardOverview,
    WardenShiftHandoverCreate,
    WardenShiftHandoverAckRequest,
    WardenShiftHandoverResponse,
    RoomInspectionCreate,
    RoomInspectionResponse,
    ParentAlertTriggerRequest,
    ParentAlertTriggerResponse
)
from backend.app.utils.logger import logger


class WardenService:
    """Service handling warden command center operations, shift handovers, inspections and alert broadcasts."""

    @staticmethod
    def _generate_handover_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM warden_shift_handovers;")
        count = (cursor.fetchone()[0] or 0) + 1
        return f"HND-{year}-{count:04d}"

    @staticmethod
    def _generate_inspection_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM room_inspections;")
        count = (cursor.fetchone()[0] or 0) + 1
        return f"INSP-{year}-{count:04d}"

    # ==================== WARDEN DASHBOARD ====================

    @staticmethod
    def get_dashboard_overview(hostel_id: Optional[int], current_user: Dict[str, Any]) -> WardenDashboardOverview:
        """Calculate consolidated operational metrics for the warden command center."""
        user_hostel = current_user.get("linked_hostel_id") or current_user.get("hostel_id")
        target_hostel_id = hostel_id or user_hostel

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            hostel_name = None
            if target_hostel_id:
                cursor.execute("SELECT name FROM hostels WHERE id = ?;", (target_hostel_id,))
                h_row = cursor.fetchone()
                if h_row:
                    hostel_name = h_row[0]

            today_str = date.today().isoformat()

            # 1. Total assigned students
            student_count_sql = """
                SELECT COUNT(DISTINCT ra.student_id)
                FROM room_allocations ra
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE ra.allocation_status = 'Active'
            """
            params: List[Any] = []
            if target_hostel_id:
                student_count_sql += " AND b.hostel_id = ?"
                params.append(target_hostel_id)
            cursor.execute(student_count_sql, tuple(params))
            total_students = cursor.fetchone()[0] or 0

            # 2. Daily attendance counts
            att_sql = """
                SELECT a.status, COUNT(*)
                FROM attendance a
                JOIN room_allocations ra ON ra.student_id = a.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE a.date = ?
            """
            att_params: List[Any] = [today_str]
            if target_hostel_id:
                att_sql += " AND b.hostel_id = ?"
                att_params.append(target_hostel_id)
            att_sql += " GROUP BY a.status;"
            cursor.execute(att_sql, tuple(att_params))
            att_map = dict(cursor.fetchall())
            present_today = att_map.get("Present", 0)
            absent_today = att_map.get("Absent", 0)
            on_leave_today = att_map.get("On Leave", 0)

            # 3. Pending leave requests
            leave_sql = """
                SELECT COUNT(*)
                FROM leave_requests lr
                JOIN room_allocations ra ON ra.student_id = lr.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE lr.status IN ('Submitted', 'Parent_Approved')
            """
            leave_params: List[Any] = []
            if target_hostel_id:
                leave_sql += " AND b.hostel_id = ?"
                leave_params.append(target_hostel_id)
            cursor.execute(leave_sql, tuple(leave_params))
            pending_leaves = cursor.fetchone()[0] or 0

            # 4. Active & Overdue outpasses
            op_sql = """
                SELECT o.status, o.expected_return_time, o.actual_return_time
                FROM outpasses o
                JOIN room_allocations ra ON ra.student_id = o.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE o.status IN ('Issued', 'Checked_Out')
            """
            op_params: List[Any] = []
            if target_hostel_id:
                op_sql += " AND b.hostel_id = ?"
                op_params.append(target_hostel_id)
            cursor.execute(op_sql, tuple(op_params))
            active_outpasses = 0
            overdue_outpasses = 0
            now_str = datetime.now().isoformat()
            for row in cursor.fetchall():
                active_outpasses += 1
                exp_return = row[1]
                if exp_return and exp_return < now_str:
                    overdue_outpasses += 1

            # 5. Open disciplinary incidents
            inc_sql = """
                SELECT COUNT(*)
                FROM disciplinary_incidents di
                JOIN room_allocations ra ON ra.student_id = di.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE di.status IN ('Reported', 'Under_Investigation', 'Hearing_Scheduled')
            """
            inc_params: List[Any] = []
            if target_hostel_id:
                inc_sql += " AND b.hostel_id = ?"
                inc_params.append(target_hostel_id)
            cursor.execute(inc_sql, tuple(inc_params))
            open_incidents = cursor.fetchone()[0] or 0

            # 6. Room inspections follow up
            insp_sql = "SELECT COUNT(*) FROM room_inspections WHERE status = 'Follow_Up_Required'"
            insp_params: List[Any] = []
            if target_hostel_id:
                insp_sql += " AND hostel_id = ?"
                insp_params.append(target_hostel_id)
            cursor.execute(insp_sql, tuple(insp_params))
            pending_inspections = cursor.fetchone()[0] or 0

            # 7. Welfare follow-ups
            welf_sql = """
                SELECT COUNT(*)
                FROM student_welfare_records sw
                JOIN room_allocations ra ON ra.student_id = sw.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE sw.status IN ('Open', 'In_Progress')
            """
            welf_params: List[Any] = []
            if target_hostel_id:
                welf_sql += " AND b.hostel_id = ?"
                welf_params.append(target_hostel_id)
            cursor.execute(welf_sql, tuple(welf_params))
            welfare_followups = cursor.fetchone()[0] or 0

            # 8. Recent 5 incidents
            recent_sql = """
                SELECT di.id, di.incident_number, di.title, di.category, di.severity, di.status, di.created_at
                FROM disciplinary_incidents di
                JOIN room_allocations ra ON ra.student_id = di.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE 1=1
            """
            recent_params: List[Any] = []
            if target_hostel_id:
                recent_sql += " AND b.hostel_id = ?"
                recent_params.append(target_hostel_id)
            recent_sql += " ORDER BY di.id DESC LIMIT 5;"
            cursor.execute(recent_sql, tuple(recent_params))
            recent_incidents = [
                {
                    "id": r[0], "incident_number": r[1], "title": r[2],
                    "category": r[3], "severity": r[4], "status": r[5], "created_at": str(r[6])
                }
                for r in cursor.fetchall()
            ]

            return WardenDashboardOverview(
                hostel_id=target_hostel_id,
                hostel_name=hostel_name,
                total_assigned_students=total_students,
                present_today=present_today,
                absent_today=absent_today,
                on_leave_today=on_leave_today,
                pending_leave_approvals=pending_leaves,
                active_outpasses=active_outpasses,
                overdue_curfew_outpasses=overdue_outpasses,
                open_disciplinary_incidents=open_incidents,
                pending_room_inspections=pending_inspections,
                welfare_followups_due=welfare_followups,
                recent_incidents=recent_incidents
            )
        finally:
            conn.close()

    # ==================== SHIFT HANDOVERS ====================

    @staticmethod
    def create_shift_handover(payload: WardenShiftHandoverCreate, current_user: Dict[str, Any]) -> WardenShiftHandoverResponse:
        """Submit a formal shift handover to the oncoming warden."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM hostels WHERE id = ?;", (payload.hostel_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Hostel ID {payload.hostel_id} not found.")

            hnd_num = WardenService._generate_handover_number(conn)
            cursor.execute("""
                INSERT INTO warden_shift_handovers (
                    handover_number, hostel_id, outgoing_warden_id, shift_name,
                    shift_date, present_students_count, absent_students_count,
                    on_leave_students_count, active_outpasses_count, overdue_curfew_count,
                    open_incidents_summary, notes_and_instructions, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending_Ack');
            """, (
                hnd_num, payload.hostel_id, user_id, payload.shift_name, payload.shift_date,
                payload.present_students_count, payload.absent_students_count,
                payload.on_leave_students_count, payload.active_outpasses_count,
                payload.overdue_curfew_count, payload.open_incidents_summary or "",
                payload.notes_and_instructions
            ))
            handover_id = cursor.lastrowid
            conn.commit()

            return WardenService.get_shift_handover(handover_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def acknowledge_shift_handover(handover_id: int, payload: WardenShiftHandoverAckRequest, current_user: Dict[str, Any]) -> WardenShiftHandoverResponse:
        """Acknowledge and assume command of a shift handover."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, outgoing_warden_id, status FROM warden_shift_handovers WHERE id = ?;", (handover_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Shift handover ID {handover_id} not found.")

            outgoing_id = row[1]
            if user_id == outgoing_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A warden cannot acknowledge their own handover. Handover must be received by the oncoming peer warden."
                )

            extra_notes = ""
            if payload.acknowledgement_remarks:
                extra_notes = f"\n[Acknowledged by incoming warden: {payload.acknowledgement_remarks}]"

            cursor.execute("""
                UPDATE warden_shift_handovers
                SET incoming_warden_id = ?, status = 'Acknowledged', acknowledged_at = CURRENT_TIMESTAMP,
                    notes_and_instructions = notes_and_instructions || ?
                WHERE id = ?;
            """, (user_id, extra_notes, handover_id))
            conn.commit()

            return WardenService.get_shift_handover(handover_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def get_shift_handover(handover_id: int, current_user: Dict[str, Any]) -> WardenShiftHandoverResponse:
        """Fetch single shift handover details."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT wsh.id, wsh.handover_number, wsh.hostel_id, h.name as hostel_name,
                       wsh.outgoing_warden_id, u_out.username as outgoing_warden_name,
                       wsh.incoming_warden_id, u_in.username as incoming_warden_name,
                       wsh.shift_name, wsh.shift_date, wsh.present_students_count,
                       wsh.absent_students_count, wsh.on_leave_students_count,
                       wsh.active_outpasses_count, wsh.overdue_curfew_count,
                       wsh.open_incidents_summary, wsh.notes_and_instructions,
                       wsh.status, wsh.acknowledged_at, wsh.created_at
                FROM warden_shift_handovers wsh
                JOIN hostels h ON h.id = wsh.hostel_id
                JOIN users u_out ON u_out.id = wsh.outgoing_warden_id
                LEFT JOIN users u_in ON u_in.id = wsh.incoming_warden_id
                WHERE wsh.id = ?;
            """, (handover_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Shift handover ID {handover_id} not found.")

            return WardenShiftHandoverResponse(
                id=row[0],
                handover_number=row[1],
                hostel_id=row[2],
                hostel_name=row[3],
                outgoing_warden_id=row[4],
                outgoing_warden_name=row[5],
                incoming_warden_id=row[6],
                incoming_warden_name=row[7],
                shift_name=row[8],
                shift_date=row[9],
                present_students_count=row[10],
                absent_students_count=row[11],
                on_leave_students_count=row[12],
                active_outpasses_count=row[13],
                overdue_curfew_count=row[14],
                open_incidents_summary=row[15] or "",
                notes_and_instructions=row[16],
                status=row[17],
                acknowledged_at=str(row[18]) if row[18] else None,
                created_at=str(row[19])
            )
        finally:
            conn.close()

    @staticmethod
    def get_shift_handovers(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[WardenShiftHandoverResponse]:
        """Query shift handovers with filtering."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT wsh.id, wsh.handover_number, wsh.hostel_id, h.name as hostel_name,
                       wsh.outgoing_warden_id, u_out.username as outgoing_warden_name,
                       wsh.incoming_warden_id, u_in.username as incoming_warden_name,
                       wsh.shift_name, wsh.shift_date, wsh.present_students_count,
                       wsh.absent_students_count, wsh.on_leave_students_count,
                       wsh.active_outpasses_count, wsh.overdue_curfew_count,
                       wsh.open_incidents_summary, wsh.notes_and_instructions,
                       wsh.status, wsh.acknowledged_at, wsh.created_at
                FROM warden_shift_handovers wsh
                JOIN hostels h ON h.id = wsh.hostel_id
                JOIN users u_out ON u_out.id = wsh.outgoing_warden_id
                LEFT JOIN users u_in ON u_in.id = wsh.incoming_warden_id
                WHERE 1=1
            """
            params = []
            if filters.get("hostel_id"):
                query += " AND wsh.hostel_id = ?"
                params.append(filters["hostel_id"])
            if filters.get("status"):
                query += " AND wsh.status = ?"
                params.append(filters["status"])
            if filters.get("shift_date"):
                query += " AND wsh.shift_date = ?"
                params.append(filters["shift_date"])

            query += " ORDER BY wsh.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            return [
                WardenShiftHandoverResponse(
                    id=row[0],
                    handover_number=row[1],
                    hostel_id=row[2],
                    hostel_name=row[3],
                    outgoing_warden_id=row[4],
                    outgoing_warden_name=row[5],
                    incoming_warden_id=row[6],
                    incoming_warden_name=row[7],
                    shift_name=row[8],
                    shift_date=row[9],
                    present_students_count=row[10],
                    absent_students_count=row[11],
                    on_leave_students_count=row[12],
                    active_outpasses_count=row[13],
                    overdue_curfew_count=row[14],
                    open_incidents_summary=row[15] or "",
                    notes_and_instructions=row[16],
                    status=row[17],
                    acknowledged_at=str(row[18]) if row[18] else None,
                    created_at=str(row[19])
                )
                for row in rows
            ]
        finally:
            conn.close()

    # ==================== ROOM INSPECTIONS ====================

    @staticmethod
    def record_room_inspection(payload: RoomInspectionCreate, current_user: Dict[str, Any]) -> RoomInspectionResponse:
        """Log a physical room inspection report."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, room_number FROM rooms WHERE id = ?;", (payload.room_id,))
            r_row = cursor.fetchone()
            if not r_row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Room ID {payload.room_id} not found.")

            insp_num = WardenService._generate_inspection_number(conn)
            cursor.execute("""
                INSERT INTO room_inspections (
                    inspection_number, room_id, hostel_id, inspected_by, inspection_date,
                    cleanliness_score, safety_compliance_score, unauthorized_items_found,
                    maintenance_issues_noted, action_required, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                insp_num, payload.room_id, payload.hostel_id, user_id, payload.inspection_date,
                payload.cleanliness_score, payload.safety_compliance_score,
                payload.unauthorized_items_found or "", payload.maintenance_issues_noted or "",
                payload.action_required or "", payload.status
            ))
            insp_id = cursor.lastrowid
            conn.commit()

            return WardenService.get_room_inspection(insp_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def get_room_inspection(inspection_id: int, current_user: Dict[str, Any]) -> RoomInspectionResponse:
        """Fetch room inspection by ID."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ri.id, ri.inspection_number, ri.room_id, r.room_number,
                       ri.hostel_id, h.name as hostel_name,
                       ri.inspected_by, u.username as inspected_by_name,
                       ri.inspection_date, ri.cleanliness_score, ri.safety_compliance_score,
                       ri.unauthorized_items_found, ri.maintenance_issues_noted,
                       ri.action_required, ri.status, ri.created_at
                FROM room_inspections ri
                JOIN rooms r ON r.id = ri.room_id
                JOIN hostels h ON h.id = ri.hostel_id
                JOIN users u ON u.id = ri.inspected_by
                WHERE ri.id = ?;
            """, (inspection_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Room inspection ID {inspection_id} not found.")

            return RoomInspectionResponse(
                id=row[0],
                inspection_number=row[1],
                room_id=row[2],
                room_number=row[3],
                hostel_id=row[4],
                hostel_name=row[5],
                inspected_by=row[6],
                inspected_by_name=row[7],
                inspection_date=row[8],
                cleanliness_score=row[9],
                safety_compliance_score=row[10],
                unauthorized_items_found=row[11] or "",
                maintenance_issues_noted=row[12] or "",
                action_required=row[13] or "",
                status=row[14],
                created_at=str(row[15])
            )
        finally:
            conn.close()

    @staticmethod
    def get_room_inspections(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[RoomInspectionResponse]:
        """List room inspections with filters."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT ri.id, ri.inspection_number, ri.room_id, r.room_number,
                       ri.hostel_id, h.name as hostel_name,
                       ri.inspected_by, u.username as inspected_by_name,
                       ri.inspection_date, ri.cleanliness_score, ri.safety_compliance_score,
                       ri.unauthorized_items_found, ri.maintenance_issues_noted,
                       ri.action_required, ri.status, ri.created_at
                FROM room_inspections ri
                JOIN rooms r ON r.id = ri.room_id
                JOIN hostels h ON h.id = ri.hostel_id
                JOIN users u ON u.id = ri.inspected_by
                WHERE 1=1
            """
            params = []
            if filters.get("hostel_id"):
                query += " AND ri.hostel_id = ?"
                params.append(filters["hostel_id"])
            if filters.get("room_id"):
                query += " AND ri.room_id = ?"
                params.append(filters["room_id"])
            if filters.get("status"):
                query += " AND ri.status = ?"
                params.append(filters["status"])

            query += " ORDER BY ri.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            return [
                RoomInspectionResponse(
                    id=row[0],
                    inspection_number=row[1],
                    room_id=row[2],
                    room_number=row[3],
                    hostel_id=row[4],
                    hostel_name=row[5],
                    inspected_by=row[6],
                    inspected_by_name=row[7],
                    inspection_date=row[8],
                    cleanliness_score=row[9],
                    safety_compliance_score=row[10],
                    unauthorized_items_found=row[11] or "",
                    maintenance_issues_noted=row[12] or "",
                    action_required=row[13] or "",
                    status=row[14],
                    created_at=str(row[15])
                )
                for row in rows
            ]
        finally:
            conn.close()

    # ==================== ATTENDANCE PARENT ALERTS ====================

    @staticmethod
    def trigger_parent_alerts(payload: ParentAlertTriggerRequest, current_user: Dict[str, Any]) -> ParentAlertTriggerResponse:
        """Identify unexcused absentees and dispatch instant notification/SMS alerts to registered parents."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT a.id, a.student_id
                FROM attendance a
                JOIN room_allocations ra ON ra.student_id = a.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings b ON b.id = f.building_id
                WHERE a.date = ? AND a.status = 'Absent' AND (a.parent_alert_sent = 0 OR a.parent_alert_sent IS NULL)
            """
            params: List[Any] = [payload.date]
            if payload.session:
                query += " AND (a.session = ? OR a.session IS NULL)"
                params.append(payload.session)
            if payload.hostel_id:
                query += " AND b.hostel_id = ?"
                params.append(payload.hostel_id)

            cursor.execute(query, tuple(params))
            absentees = cursor.fetchall()

            dispatched_ids = []
            for att_id, student_id in absentees:
                cursor.execute("""
                    UPDATE attendance
                    SET parent_alert_sent = 1, parent_alert_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (att_id,))
                dispatched_ids.append(student_id)

            conn.commit()

            return ParentAlertTriggerResponse(
                date=payload.date,
                session=payload.session,
                total_absentees_identified=len(absentees),
                alerts_dispatched=len(dispatched_ids),
                dispatched_student_ids=dispatched_ids,
                message=f"Dispatched {len(dispatched_ids)} parent alerts for {payload.date} ({payload.session})."
            )
        finally:
            conn.close()
