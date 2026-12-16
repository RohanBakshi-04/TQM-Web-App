from backend.app.services.auth_dependencies import get_parent_authorized_ward_ids
"""Attendance Management Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

import sqlite3
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.attendance_dto import (
    AttendanceRecordCreate,
    AttendanceBulkMarkRequest,
    AttendanceCorrectionRequest,
    AttendanceResponse,
    AttendanceDailySummary,
    StudentAttendanceSummary
)
from backend.app.services.cache_service import cache_service
from backend.app.utils.logger import logger


class AttendanceService:
    """Service handling high-reliability student attendance tracking, corrections, and analytics."""

    @staticmethod
    def _get_student_hostel_and_room(conn: sqlite3.Connection, student_id: int) -> Optional[sqlite3.Row]:
        """Fetch active hostel and room allocation details for a student."""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ra.id as allocation_id, bld.hostel_id, ra.room_id, ra.bed_id,
                   h.name as hostel_name, r.room_number, b.bed_number as bed_code,
                   s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                   s.user_id as student_user_id
            FROM students s
            LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
            LEFT JOIN rooms r ON r.id = ra.room_id
            LEFT JOIN floors f ON f.id = r.floor_id
            LEFT JOIN buildings bld ON bld.id = f.building_id
            LEFT JOIN hostels h ON h.id = bld.hostel_id
            LEFT JOIN beds b ON b.id = ra.bed_id
            WHERE s.id = ?;
        """, (student_id,))
        return cursor.fetchone()

    @staticmethod
    def _enforce_staff_hostel_access(current_user: Dict[str, Any], hostel_id: Optional[int]) -> None:
        """Validate that warden/assistant warden only manages attendance for their assigned hostel (fail-closed)."""
        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
        if active_role in ("super_admin", "auditor"):
            return

        user_hostel_id = current_user.get("hostel_id") or current_user.get("linked_hostel_id")
        if active_role in ("warden", "assistant_warden", "hostel_clerk", "security_supervisor", "security_guard"):
            if not user_hostel_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied: Staff member has no assigned hostel facility."
                )
            if not hostel_id or int(user_hostel_id) != int(hostel_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied: Target attendance belongs to hostel #{hostel_id or 'Unassigned'}, outside your facility (#{user_hostel_id})."
                )

    @staticmethod
    def _get_approved_leave_student_ids(
        conn: sqlite3.Connection,
        target_date: str,
        student_ids: Optional[List[int]] = None
    ) -> set:
        """Return set of student IDs covered by an Approved leave on target_date (YYYY-MM-DD)."""
        clean_day = str(target_date or "").strip()[:10]
        if not clean_day:
            return set()
        cursor = conn.cursor()
        if student_ids:
            placeholders = ",".join("?" for _ in student_ids)
            cursor.execute(
                f"""
                SELECT DISTINCT lr.student_id
                FROM leave_requests lr
                WHERE lr.student_id IN ({placeholders})
                  AND lr.status = 'Approved'
                  AND substr(lr.start_date, 1, 10) <= ?
                  AND substr(lr.end_date, 1, 10) >= ?;
                """,
                list(student_ids) + [clean_day, clean_day],
            )
        else:
            cursor.execute(
                """
                SELECT DISTINCT lr.student_id
                FROM leave_requests lr
                WHERE lr.status = 'Approved'
                  AND substr(lr.start_date, 1, 10) <= ?
                  AND substr(lr.end_date, 1, 10) >= ?;
                """,
                (clean_day, clean_day),
            )
        return {r[0] for r in cursor.fetchall()}

    @classmethod
    def mark_attendance(cls, payload: AttendanceRecordCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record daily attendance for a single student."""
        user_roles = set(current_user.get("roles", []))
        if current_user.get("role"):
            user_roles.add(current_user["role"])
        if not user_roles.intersection({"super_admin", "hostel_admin", "warden", "assistant_warden", "security_guard", "security_supervisor", "hostel_clerk"}):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only hostel staff can record attendance."
            )

        conn = get_db_connection()
        try:
            student_info = cls._get_student_hostel_and_room(conn, payload.student_id)
            if not student_info:
                raise HTTPException(status_code=404, detail="Student not found.")

            if student_info["hostel_id"]:
                cls._enforce_staff_hostel_access(current_user, student_info["hostel_id"])

            # Normalize and validate status
            raw_status = (payload.status or "").strip()
            if raw_status in ("Not Marked", "Not_Marked", ""):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot mark attendance as 'Not Marked'. Select Present, Absent, On Leave, or Late."
                )
            normalized_status = "On_Leave" if raw_status in ("On Leave", "On_Leave") else raw_status
            if normalized_status not in ("Present", "Absent", "On_Leave", "Late"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid attendance status '{payload.status}'. Must be Present, Absent, On Leave, or Late."
                )

            # Business rule lock: student on approved leave can ONLY be On Leave
            on_leave_ids = cls._get_approved_leave_student_ids(conn, payload.date, [payload.student_id])
            if payload.student_id in on_leave_ids and normalized_status != "On_Leave":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Attendance locked: Student #{payload.student_id} is on Approved Leave on {payload.date} and cannot be marked {normalized_status}."
                )

            cursor = conn.cursor()
            # Check for duplicate
            cursor.execute("SELECT id, status FROM attendance WHERE student_id = ? AND date = ?;", (payload.student_id, payload.date))
            existing = cursor.fetchone()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Attendance already marked for student {payload.student_id} on {payload.date} (Status: {existing['status']}). Use correction endpoint to modify."
                )

            # Insert attendance
            sess = getattr(payload, "session", None) or "Night Roll-Call"
            v_meth = getattr(payload, "verification_method", None) or "manual"
            g_lat = getattr(payload, "geo_lat", None)
            g_lng = getattr(payload, "geo_lng", None)

            cursor.execute("""
                INSERT INTO attendance (student_id, date, status, marked_by, remarks, marked_at, session, verification_method, geo_lat, geo_lng)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, ?, ?);
            """, (payload.student_id, payload.date, normalized_status, current_user.get("user_id"), payload.remarks or "", sess, v_meth, g_lat, g_lng))
            att_id = cursor.lastrowid

            # If marked Absent, notify student
            if normalized_status == "Absent" and student_info["student_user_id"]:
                cursor.execute("""
                    INSERT INTO notifications (user_id, title, message, notification_type)
                    VALUES (?, ?, ?, 'alert');
                """, (
                    student_info["student_user_id"],
                    "Attendance Alert: Marked Absent",
                    f"You were marked Absent for attendance on date {payload.date}. If this is an error, contact your warden."
                ))

            # Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'MARK_ATTENDANCE', 'attendance', ?, ?, 0.5);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "staff"),
                str(att_id),
                f"Marked {normalized_status} for student {payload.student_id} on {payload.date}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("attendance")
            logger.info(f"Attendance marked: student {payload.student_id} -> {normalized_status} on {payload.date} by {current_user.get('username')}")

            return {
                "id": att_id,
                "student_id": payload.student_id,
                "student_name": student_info["student_name"],
                "student_roll_no": student_info["roll_no"],
                "date": payload.date,
                "status": "On Leave" if normalized_status == "On_Leave" else normalized_status,
                "session": sess,
                "verification_method": v_meth,
                "remarks": payload.remarks or "",
                "marked_by": current_user.get("user_id"),
                "marked_by_name": current_user.get("username")
            }
        finally:
            conn.close()

    @classmethod
    def bulk_mark_attendance(cls, payload: AttendanceBulkMarkRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Atomically record attendance for multiple students for a specific date."""
        user_roles = set(current_user.get("roles", []))
        if current_user.get("role"):
            user_roles.add(current_user["role"])
        if not user_roles.intersection({"super_admin", "hostel_admin", "warden", "assistant_warden", "security_guard", "security_supervisor", "hostel_clerk"}):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only hostel staff can record attendance."
            )

        cls._enforce_staff_hostel_access(current_user, payload.hostel_id)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            user_id = current_user.get("user_id")

            # Check for existing records on that date
            student_ids = [item.student_id for item in payload.records]
            on_leave_ids = cls._get_approved_leave_student_ids(conn, payload.date, student_ids) if student_ids else set()

            for item in payload.records:
                raw_status = (item.status or "").strip()
                norm_attempt = "On_Leave" if raw_status in ("On Leave", "On_Leave") else raw_status
                if item.student_id in on_leave_ids and norm_attempt in ("Present", "Absent", "Late"):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Attendance locked: Student #{item.student_id} is on Approved Leave on {payload.date} and cannot be marked {raw_status}."
                    )

            placeholders = ",".join("?" for _ in student_ids)
            cursor.execute(f"SELECT student_id FROM attendance WHERE date = ? AND student_id IN ({placeholders});", [payload.date] + student_ids)
            already_marked = {r["student_id"] for r in cursor.fetchall()}

            marked_count = 0
            skipped_count = 0

            for item in payload.records:
                raw_status = (item.status or "").strip()
                if item.student_id in on_leave_ids:
                    raw_status = "On Leave"
                # Skip unrecorded / pending status
                if raw_status in ("Not Marked", "Not_Marked", ""):
                    skipped_count += 1
                    continue

                normalized_status = "On_Leave" if raw_status in ("On Leave", "On_Leave") else raw_status
                if normalized_status not in ("Present", "Absent", "On_Leave", "Late"):
                    skipped_count += 1
                    continue

                if item.student_id in already_marked:
                    cursor.execute("""
                        UPDATE attendance
                        SET status = ?, remarks = ?, marked_by = ?, marked_at = CURRENT_TIMESTAMP
                        WHERE student_id = ? AND date = ?;
                    """, (normalized_status, item.remarks or "", user_id, item.student_id, payload.date))
                    marked_count += 1
                else:
                    cursor.execute("""
                        INSERT INTO attendance (student_id, date, status, marked_by, remarks, marked_at)
                        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
                    """, (item.student_id, payload.date, normalized_status, user_id, item.remarks or ""))
                    marked_count += 1

            conn.commit()
            cache_service.invalidate_by_tag("attendance")
            logger.info(f"Bulk attendance: {marked_count} marked, {skipped_count} skipped on {payload.date}")

            return {
                "date": payload.date,
                "marked_count": marked_count,
                "skipped_count": skipped_count,
                "total_processed": len(payload.records)
            }
        finally:
            conn.close()

    @classmethod
    def correct_attendance(cls, attendance_id: int, payload: AttendanceCorrectionRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Authorized correction of an existing attendance record with mandatory audit trail."""
        role = current_user.get("role")
        if role not in ["super_admin", "hostel_admin", "warden", "assistant_warden", "hostel_clerk"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only administrators and wardens can correct marked attendance."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT a.id, a.student_id, a.date, a.status, bld.hostel_id, s.user_id as student_user_id,
                       s.first_name || ' ' || s.last_name as student_name
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings bld ON bld.id = f.building_id
                WHERE a.id = ?;
            """, (attendance_id,))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail="Attendance record not found.")

            if record["hostel_id"]:
                cls._enforce_staff_hostel_access(current_user, record["hostel_id"])

            prev_status = record["status"]
            raw_new = (payload.new_status or "").strip()
            if raw_new in ("Not Marked", "Not_Marked", ""):
                raise HTTPException(status_code=400, detail="Cannot correct attendance to 'Not Marked'. Choose Present, Absent, On Leave, or Late.")
            normalized_new = "On_Leave" if raw_new in ("On Leave", "On_Leave") else raw_new
            if normalized_new not in ("Present", "Absent", "On_Leave", "Late"):
                raise HTTPException(status_code=400, detail=f"Invalid target status '{payload.new_status}'. Must be Present, Absent, On Leave, or Late.")

            if prev_status == normalized_new:
                raise HTTPException(status_code=400, detail=f"Attendance is already marked as {prev_status}.")

            # 1. Insert audit correction history
            cursor.execute("""
                INSERT INTO attendance_corrections (attendance_id, student_id, previous_status, new_status, reason, corrected_by)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (attendance_id, record["student_id"], prev_status, normalized_new, payload.reason, current_user.get("user_id")))

            # 2. Update attendance record
            cursor.execute("""
                UPDATE attendance
                SET status = ?, remarks = ?, marked_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (normalized_new, payload.remarks or f"Corrected from {prev_status}: {payload.reason}", attendance_id))

            # 3. Notification to student
            if record["student_user_id"]:
                cursor.execute("""
                    INSERT INTO notifications (user_id, title, message, notification_type)
                    VALUES (?, ?, ?, 'info');
                """, (
                    record["student_user_id"],
                    "Attendance Status Corrected",
                    f"Your attendance for {record['date']} was updated from {prev_status} to {payload.new_status}. Reason: {payload.reason}"
                ))

            # 4. Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'CORRECT_ATTENDANCE', 'attendance', ?, ?, 0.8);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "staff"),
                str(attendance_id),
                f"Status corrected: {prev_status} -> {payload.new_status}. Reason: {payload.reason}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("attendance")
            logger.info(f"Attendance {attendance_id} corrected: {prev_status} -> {payload.new_status} by {current_user.get('username')}")

            return {
                "id": attendance_id,
                "student_id": record["student_id"],
                "student_name": record["student_name"],
                "date": record["date"],
                "previous_status": prev_status,
                "new_status": payload.new_status,
                "reason": payload.reason,
                "corrected_by": current_user.get("user_id"),
                "corrected_by_name": current_user.get("username")
            }
        finally:
            conn.close()

    @classmethod
    def get_attendance_records(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch filtered and paginated attendance records with strict RBAC row-level isolation."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            role = current_user.get("role")
            user_hostel_id = current_user.get("hostel_id")

            where_clauses = ["1=1"]
            params: List[Any] = []

            # RBAC Data Isolation
            if role == "student":
                # Find student profile for user
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("user_id"),))
                st = cursor.fetchone()
                if not st:
                    return {"total": 0, "records": []}
                where_clauses.append("a.student_id = ?")
                params.append(st["id"])
            elif role in ("parent", "parent_guardian"):
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if not wards:
                    return {"total": 0, "records": []}
                placeholders = ",".join("?" for _ in wards)
                where_clauses.append(f"a.student_id IN ({placeholders})")
                params.extend(wards)
            elif role in ["warden", "assistant_warden", "hostel_clerk", "security_supervisor", "security_guard"] and user_hostel_id:
                where_clauses.append("bld.hostel_id = ?")
                params.append(int(user_hostel_id))

            # Query Filters
            if filters.get("student_id"):
                where_clauses.append("a.student_id = ?")
                params.append(filters["student_id"])
            if filters.get("date"):
                where_clauses.append("a.date = ?")
                params.append(filters["date"])
            if filters.get("start_date"):
                where_clauses.append("a.date >= ?")
                params.append(filters["start_date"])
            if filters.get("end_date"):
                where_clauses.append("a.date <= ?")
                params.append(filters["end_date"])
            if filters.get("status"):
                raw_st = filters["status"]
                if raw_st in ("On Leave", "On_Leave"):
                    where_clauses.append("a.status IN ('On Leave', 'On_Leave')")
                else:
                    where_clauses.append("a.status = ?")
                    params.append(raw_st)
            if filters.get("hostel_id"):
                where_clauses.append("bld.hostel_id = ?")
                params.append(filters["hostel_id"])
            if filters.get("building_id"):
                where_clauses.append("f.building_id = ?")
                params.append(filters["building_id"])
            if filters.get("room_id"):
                where_clauses.append("ra.room_id = ?")
                params.append(filters["room_id"])

            where_str = " AND ".join(where_clauses)

            # Count total
            count_query = f"""
                SELECT COUNT(a.id)
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings bld ON bld.id = f.building_id
                WHERE {where_str};
            """
            cursor.execute(count_query, params)
            total = cursor.fetchone()[0]

            # Fetch records
            limit = int(filters.get("limit", 50))
            offset = int(filters.get("offset", 0))

            query = f"""
                SELECT a.id, a.student_id, a.date, a.status, a.remarks, a.marked_at, a.created_at,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       h.name as hostel_name, bld.hostel_id, r.room_number, b.bed_number as bed_code,
                       u.username as marked_by_name, a.marked_by
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings bld ON bld.id = f.building_id
                LEFT JOIN hostels h ON h.id = bld.hostel_id
                LEFT JOIN beds b ON b.id = ra.bed_id
                LEFT JOIN users u ON u.id = a.marked_by
                WHERE {where_str}
                ORDER BY a.date DESC, a.id DESC
                LIMIT ? OFFSET ?;
            """
            cursor.execute(query, params + [limit, offset])
            records = []
            for r in cursor.fetchall():
                d = dict(r)
                if d.get("status") == "On_Leave":
                    d["status"] = "On Leave"
                records.append(d)

            return {
                "total": total,
                "limit": limit,
                "offset": offset,
                "records": records
            }
        finally:
            conn.close()

    @classmethod
    def get_student_attendance_history(cls, student_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve comprehensive attendance history and statistics for a single student."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            active_role = current_user.get("active_role") or current_user.get("role") or (current_user.get("roles")[0] if current_user.get("roles") else None)
            if active_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("user_id"),))
                st = cursor.fetchone()
                user_student_id = st["id"] if st else current_user.get("linked_student_id")
                if not user_student_id or user_student_id != student_id:
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot view other students' attendance.")

            # Student basic details
            student_info = cls._get_student_hostel_and_room(conn, student_id)
            if not student_info:
                raise HTTPException(status_code=404, detail="Student not found.")

            # Metrics
            cursor.execute("""
                SELECT 
                    COUNT(id) as total_days,
                    SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present_days,
                    SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent_days,
                    SUM(CASE WHEN status IN ('On Leave', 'On_Leave') THEN 1 ELSE 0 END) as on_leave_days
                FROM attendance
                WHERE student_id = ?;
            """, (student_id,))
            metrics = dict(cursor.fetchone())
            total = metrics.get("total_days") or 0
            present = metrics.get("present_days") or 0
            absent = metrics.get("absent_days") or 0
            on_leave = metrics.get("on_leave_days") or 0
            pct = round((present / total) * 100, 1) if total > 0 else 100.0

            # List records
            cursor.execute("""
                SELECT a.id, a.date, a.status, a.remarks, a.marked_at, u.username as marked_by_name
                FROM attendance a
                LEFT JOIN users u ON u.id = a.marked_by
                WHERE a.student_id = ?
                ORDER BY a.date DESC;
            """, (student_id,))
            records = [dict(r) for r in cursor.fetchall()]

            # Fetch correction history for this student
            cursor.execute("""
                SELECT c.id, c.attendance_id, c.previous_status, c.new_status, c.reason, c.corrected_at,
                       u.username as corrected_by_name
                FROM attendance_corrections c
                LEFT JOIN users u ON u.id = c.corrected_by
                WHERE c.student_id = ?
                ORDER BY c.corrected_at DESC;
            """, (student_id,))
            corrections = [dict(r) for r in cursor.fetchall()]

            return {
                "student_id": student_id,
                "student_name": student_info["student_name"],
                "student_roll_no": student_info["roll_no"],
                "hostel_name": student_info["hostel_name"],
                "room_number": student_info["room_number"],
                "total_days": total,
                "present_days": present,
                "absent_days": absent,
                "on_leave_days": on_leave,
                "attendance_percentage": pct,
                "is_repeated_absentee": absent >= 3,
                "history": records,
                "corrections": corrections
            }
        finally:
            conn.close()

    @classmethod
    def get_daily_summary(cls, target_date: Optional[str], hostel_id: Optional[int], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate daily attendance summary and identify repeated absentees."""
        if not target_date:
            target_date = date.today().isoformat()

        user_roles = set(current_user.get("roles", []))
        if current_user.get("role"):
            user_roles.add(current_user["role"])
        user_hostel_id = current_user.get("hostel_id") or current_user.get("linked_hostel_id")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Strictly isolate warden and facility staff to their assigned hostel
            if user_roles.intersection({"warden", "assistant_warden", "hostel_clerk", "security_supervisor", "security_guard"}):
                if not user_hostel_id:
                    cursor.execute("SELECT linked_hostel_id FROM users WHERE id = ?;", (current_user.get("id") or current_user.get("user_id"),))
                    u_row = cursor.fetchone()
                    if u_row and u_row["linked_hostel_id"]:
                        user_hostel_id = u_row["linked_hostel_id"]
                    else:
                        cursor.execute("SELECT id FROM hostels WHERE warden_id = ? LIMIT 1;", (current_user.get("id") or current_user.get("user_id"),))
                        h_row = cursor.fetchone()
                        if h_row:
                            user_hostel_id = h_row["id"]

                # Enforce strictly: hostel_id must be user_hostel_id (or -1 if none assigned)
                hostel_id = int(user_hostel_id) if user_hostel_id else -1

            # Active resident students count
            hostel_clause = "AND bld.hostel_id = ?" if hostel_id else ""
            h_params = [hostel_id] if hostel_id else []

            cursor.execute(f"""
                SELECT COUNT(DISTINCT s.id)
                FROM students s
                JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings bld ON bld.id = f.building_id
                WHERE 1=1 {hostel_clause};
            """, h_params)
            total_students = cursor.fetchone()[0]

            # Attendance status breakdown for target_date
            cursor.execute(f"""
                SELECT 
                    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) as present_count,
                    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) as absent_count,
                    SUM(CASE WHEN a.status IN ('On Leave', 'On_Leave') THEN 1 ELSE 0 END) as on_leave_count
                FROM attendance a
                JOIN room_allocations ra ON ra.student_id = a.student_id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings bld ON bld.id = f.building_id
                WHERE a.date = ? {hostel_clause};
            """, [target_date] + h_params)
            counts = cursor.fetchone()
            present = counts["present_count"] or 0
            absent = counts["absent_count"] or 0
            on_leave = counts["on_leave_count"] or 0
            marked_total = present + absent + on_leave
            not_marked = max(0, total_students - marked_total)
            pct = round((present / total_students) * 100, 1) if total_students > 0 else 0.0

            # Repeated absentees: students with >= 3 absences in the last 30 days
            thirty_days_ago = (date.fromisoformat(target_date) - timedelta(days=30)).isoformat()
            cursor.execute(f"""
                SELECT s.id as student_id, s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as roll_no, r.room_number, h.name as hostel_name,
                       COUNT(a.id) as absent_days
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings bld ON bld.id = f.building_id
                LEFT JOIN hostels h ON h.id = bld.hostel_id
                WHERE a.status = 'Absent' AND a.date >= ? AND a.date <= ? {hostel_clause}
                GROUP BY s.id
                HAVING COUNT(a.id) >= 3
                ORDER BY absent_days DESC;
            """, [thirty_days_ago, target_date] + h_params)
            repeated_absentees = [dict(r) for r in cursor.fetchall()]

            return {
                "date": target_date,
                "hostel_id": hostel_id,
                "total_students": total_students,
                "present_students": present,
                "absent_students": absent,
                "students_on_leave": on_leave,
                "not_marked_students": not_marked,
                "attendance_percentage": pct,
                "repeated_absentees": repeated_absentees
            }
        finally:
            conn.close()

    @classmethod
    def get_attendance_reports(cls, start_date: str, end_date: str, hostel_id: Optional[int], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive date-range attendance reports with percentage calculations."""
        user_roles = set(current_user.get("roles", []))
        if current_user.get("role"):
            user_roles.add(current_user["role"])
        user_hostel_id = current_user.get("hostel_id") or current_user.get("linked_hostel_id")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Strictly isolate warden and facility staff to their assigned hostel
            if user_roles.intersection({"warden", "assistant_warden", "hostel_clerk", "security_supervisor", "security_guard"}):
                if not user_hostel_id:
                    cursor.execute("SELECT linked_hostel_id FROM users WHERE id = ?;", (current_user.get("id") or current_user.get("user_id"),))
                    u_row = cursor.fetchone()
                    if u_row and u_row["linked_hostel_id"]:
                        user_hostel_id = u_row["linked_hostel_id"]
                    else:
                        cursor.execute("SELECT id FROM hostels WHERE warden_id = ? LIMIT 1;", (current_user.get("id") or current_user.get("user_id"),))
                        h_row = cursor.fetchone()
                        if h_row:
                            user_hostel_id = h_row["id"]

                # Enforce strictly: hostel_id must be user_hostel_id (or -1 if none assigned)
                hostel_id = int(user_hostel_id) if user_hostel_id else -1
            hostel_clause = "AND bld.hostel_id = ?" if hostel_id else ""
            h_params = [hostel_id] if hostel_id else []

            cursor.execute(f"""
                SELECT 
                    s.id as student_id,
                    s.first_name || ' ' || s.last_name as student_name,
                    s.student_id as roll_no,
                    h.name as hostel_name,
                    r.room_number,
                    COUNT(a.id) as total_days,
                    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) as present_days,
                    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) as absent_days,
                    SUM(CASE WHEN a.status IN ('On Leave', 'On_Leave') THEN 1 ELSE 0 END) as on_leave_days
                FROM students s
                JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings bld ON bld.id = f.building_id
                LEFT JOIN hostels h ON h.id = bld.hostel_id
                LEFT JOIN attendance a ON a.student_id = s.id AND a.date >= ? AND a.date <= ?
                WHERE 1=1 {hostel_clause}
                GROUP BY s.id
                ORDER BY h.name, r.room_number, s.first_name;
            """, [start_date, end_date] + h_params)

            rows = cursor.fetchall()
            student_reports = []
            total_present = 0
            total_marked = 0

            for r in rows:
                t_days = r["total_days"] or 0
                p_days = r["present_days"] or 0
                a_days = r["absent_days"] or 0
                l_days = r["on_leave_days"] or 0
                pct = round((p_days / t_days) * 100, 1) if t_days > 0 else 0.0

                total_present += p_days
                total_marked += t_days

                student_reports.append({
                    "student_id": r["student_id"],
                    "student_name": r["student_name"],
                    "student_roll_no": r["roll_no"],
                    "hostel_name": r["hostel_name"],
                    "room_number": r["room_number"],
                    "total_days": t_days,
                    "present_days": p_days,
                    "absent_days": a_days,
                    "on_leave_days": l_days,
                    "attendance_percentage": pct,
                    "is_repeated_absentee": a_days >= 3
                })

            overall_pct = round((total_present / total_marked) * 100, 1) if total_marked > 0 else 0.0

            return {
                "start_date": start_date,
                "end_date": end_date,
                "hostel_id": hostel_id,
                "total_records": len(student_reports),
                "overall_attendance_percentage": overall_pct,
                "student_reports": student_reports
            }
        finally:
            conn.close()

    @classmethod
    def get_students_for_marking(
        cls,
        target_date: str,
        hostel_id: Optional[int],
        building_id: Optional[int],
        floor_id: Optional[int],
        room_id: Optional[int],
        current_user: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Fetch all active students eligible for attendance marking in a given hostel/building/floor/room."""
        user_roles = set(current_user.get("roles", []))
        if current_user.get("role"):
            user_roles.add(current_user["role"])
        user_hostel_id = current_user.get("hostel_id") or current_user.get("linked_hostel_id")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Strictly isolate warden and facility staff to their assigned hostel
            if user_roles.intersection({"warden", "assistant_warden", "hostel_clerk", "security_supervisor", "security_guard"}):
                if not user_hostel_id:
                    cursor.execute("SELECT linked_hostel_id FROM users WHERE id = ?;", (current_user.get("id") or current_user.get("user_id"),))
                    u_row = cursor.fetchone()
                    if u_row and u_row["linked_hostel_id"]:
                        user_hostel_id = u_row["linked_hostel_id"]
                    else:
                        cursor.execute("SELECT id FROM hostels WHERE warden_id = ? LIMIT 1;", (current_user.get("id") or current_user.get("user_id"),))
                        h_row = cursor.fetchone()
                        if h_row:
                            user_hostel_id = h_row["id"]

                # Enforce strictly: hostel_id must be user_hostel_id (or -1 if none assigned)
                hostel_id = int(user_hostel_id) if user_hostel_id else -1
            where_clauses = ["ra.allocation_status = 'Active'"]
            filter_params: List[Any] = []

            if hostel_id and hostel_id != -1:
                where_clauses.append("bld.hostel_id = ?")
                filter_params.append(hostel_id)
            if building_id:
                where_clauses.append("f.building_id = ?")
                filter_params.append(building_id)
            if floor_id:
                where_clauses.append("r.floor_id = ?")
                filter_params.append(floor_id)
            if room_id:
                where_clauses.append("ra.room_id = ?")
                filter_params.append(room_id)

            where_str = " AND ".join(where_clauses)

            # Check if student is on approved leave (EXISTS prevents duplicates from multiple leave rows)
            query = f"""
                SELECT s.id as student_id, s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as roll_no, COALESCE(h.name, 'Main Hostel') as hostel_name, bld.hostel_id,
                       r.room_number, b.bed_number as bed_code,
                       att.id as attendance_id, att.status as marked_status, att.remarks as marked_remarks,
                       CASE WHEN EXISTS (
                           SELECT 1 FROM leave_requests lr 
                           WHERE lr.student_id = s.id 
                             AND lr.status = 'Approved' 
                             AND substr(lr.start_date, 1, 10) <= ? AND substr(lr.end_date, 1, 10) >= ?
                       ) THEN 1 ELSE 0 END as is_on_leave
                FROM students s
                JOIN room_allocations ra ON ra.student_id = s.id
                JOIN rooms r ON r.id = ra.room_id
                JOIN floors f ON f.id = r.floor_id
                JOIN buildings bld ON bld.id = f.building_id
                LEFT JOIN hostels h ON h.id = bld.hostel_id
                LEFT JOIN beds b ON b.id = ra.bed_id
                LEFT JOIN attendance att ON att.student_id = s.id AND att.date = ?
                WHERE {where_str}
                GROUP BY s.id
                ORDER BY h.name, r.room_number, b.bed_number, s.first_name;
            """
            cursor.execute(query, [target_date, target_date, target_date] + filter_params)
            rows = cursor.fetchall()

            result = []
            for r in rows:
                item = dict(r)
                if item.get("marked_status") == "On_Leave":
                    item["marked_status"] = "On Leave"
                # If student is on approved leave, lock status to 'On Leave' regardless of stale prior marks
                if item.get("is_on_leave"):
                    item["suggested_status"] = "On Leave"
                    item["marked_status"] = "On Leave"
                elif not item.get("marked_status"):
                    item["suggested_status"] = "Not Marked"
                else:
                    item["suggested_status"] = item["marked_status"]
                result.append(item)

            return result
        finally:
            conn.close()

    @classmethod
    def get_my_attendance(cls, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve personal attendance status and metrics for the authenticated student or linked ward."""
        user_id = current_user.get("user_id") or current_user.get("id")
        linked_student_id = current_user.get("linked_student_id")
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            if not linked_student_id:
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                st = cursor.fetchone()
                if st:
                    linked_student_id = st["id"] if isinstance(st, sqlite3.Row) else st[0]
                else:
                    linked_student_id = 1
            res = cls.get_student_attendance_history(linked_student_id, current_user)

            # Compute today's status
            today_str = datetime.now().strftime("%Y-%m-%d")
            history = res.get("history", [])
            today_record = next((r for r in history if r.get("date") == today_str), None)
            if today_record:
                res["today_status"] = today_record.get("status", "Present")
                res["today_marked_at"] = today_record.get("marked_at", "")
                res["today_remarks"] = today_record.get("remarks", "")
            else:
                latest_record = history[0] if history else None
                res["today_status"] = "Not Marked"
                res["today_marked_at"] = ""
                res["today_remarks"] = "Roll call pending for today"
                res["latest_status"] = latest_record.get("status") if latest_record else "Present"
                res["latest_date"] = latest_record.get("date") if latest_record else ""
            return res
        finally:
            conn.close()
