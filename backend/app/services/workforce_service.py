"""
Workforce & Attendance Service for Phase 17: Module 4.2
Employee Attendance, Shift Scheduling, Duty Rosters, Timesheet, and Leave Management.
"""

import hashlib
import json
import logging
import random
from datetime import datetime, date, time, timedelta
from typing import Optional, List, Dict, Any, Tuple
import sqlite3

from backend.app.database.connection import get_db_connection
from backend.app.models.workforce_dto import (
    ShiftCreate, ShiftUpdate,
    DutyRosterCreate, RosterAssignmentCreate, DutyRosterPublish,
    ShiftSwapRequestCreate, ShiftSwapReview,
    CheckInRequest, CheckOutRequest, ManualAttendanceCreate,
    AttendanceRegularizationCreate, AttendanceRegularizationReview,
    LeaveTypeCreate, LeaveBalanceAdjustRequest, LeaveApplicationCreate, LeaveApplicationReview,
    OvertimeRequestCreate, OvertimeReview,
    DeviceRegisterRequest, DeviceEventIngestRequest,
    StaffingRequirementCreate
)

logger = logging.getLogger("hms_workforce")


class WorkforceService:

    @staticmethod
    def _gen_ref(prefix: str, conn: sqlite3.Connection, table: str, col: str) -> str:
        now = datetime.now()
        period = now.strftime("%Y%m")
        for _ in range(10):
            rand_suffix = f"{random.randint(100000, 999999)}"
            ref = f"HMS-{prefix}-{period}-{rand_suffix}"
            exists = conn.execute(f"SELECT 1 FROM {table} WHERE {col} = ?", (ref,)).fetchone()
            if not exists:
                return ref
        return f"HMS-{prefix}-{period}-{random.randint(100000, 999999)}"

    # =====================================================================
    # 1. Shifts Management
    # =====================================================================
    @classmethod
    def create_shift(cls, data: ShiftCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO employee_shifts (
                    shift_code, shift_name, shift_type, start_time, end_time, is_overnight,
                    break_duration_minutes, grace_period_minutes, expected_working_hours,
                    applicable_days_json, overtime_eligible, department_id, campus_id, hostel_id, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.shift_code, data.shift_name, data.shift_type, data.start_time, data.end_time,
                1 if data.is_overnight else 0, data.break_duration_minutes, data.grace_period_minutes,
                data.expected_working_hours, data.applicable_days_json, 1 if data.overtime_eligible else 0,
                data.department_id, data.campus_id, data.hostel_id, 1 if data.is_active else 0
            ))
            shift_id = cursor.lastrowid
            conn.commit()
            return cls.get_shift(shift_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_shift(cls, shift_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM employee_shifts WHERE id = ?", (shift_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["is_overnight"] = bool(d.get("is_overnight", 0))
            d["overtime_eligible"] = bool(d.get("overtime_eligible", 1))
            d["is_active"] = bool(d.get("is_active", 1))
            return d
        finally:
            if should_close:
                conn.close()

    @classmethod
    def list_shifts(cls, department_id: Optional[int] = None, campus_id: Optional[int] = None,
                    hostel_id: Optional[int] = None, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = "SELECT * FROM employee_shifts WHERE 1=1"
            params = []
            if active_only:
                query += " AND is_active = 1"
            if department_id:
                query += " AND (department_id = ? OR department_id IS NULL)"
                params.append(department_id)
            if campus_id:
                query += " AND (campus_id = ? OR campus_id IS NULL)"
                params.append(campus_id)
            if hostel_id:
                query += " AND (hostel_id = ? OR hostel_id IS NULL)"
                params.append(hostel_id)
            query += " ORDER BY start_time ASC"

            rows = conn.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["is_overnight"] = bool(d.get("is_overnight", 0))
                d["overtime_eligible"] = bool(d.get("overtime_eligible", 1))
                d["is_active"] = bool(d.get("is_active", 1))
                result.append(d)
            return result
        finally:
            conn.close()

    # =====================================================================
    # 2. Duty Rosters & Assignments
    # =====================================================================
    @classmethod
    def create_roster(cls, data: DutyRosterCreate, creator_user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            roster_ref = cls._gen_ref("RST", conn, "employee_duty_rosters", "roster_reference")
            cursor.execute("""
                INSERT INTO employee_duty_rosters (
                    roster_reference, roster_name, period_start, period_end,
                    department_id, hostel_id, campus_id, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Draft', ?)
            """, (
                roster_ref, data.roster_name, data.period_start, data.period_end,
                data.department_id, data.hostel_id, data.campus_id, data.notes
            ))
            roster_id = cursor.lastrowid

            for asgn in data.assignments:
                existing_asgn = cursor.execute(
                    "SELECT id FROM employee_roster_assignments WHERE employee_id = ? AND duty_date = ?",
                    (asgn.employee_id, asgn.duty_date)
                ).fetchone()
                if existing_asgn:
                    cursor.execute("""
                        UPDATE employee_roster_assignments
                        SET roster_id = ?, shift_id = ?, hostel_id = ?, department_id = ?,
                            assigned_role = ?, is_weekly_off = ?, is_holiday_duty = ?, notes = ?
                        WHERE id = ?
                    """, (
                        roster_id, asgn.shift_id, asgn.hostel_id or data.hostel_id,
                        asgn.department_id or data.department_id, asgn.assigned_role,
                        1 if asgn.is_weekly_off else 0, 1 if asgn.is_holiday_duty else 0,
                        asgn.notes, existing_asgn[0]
                    ))
                else:
                    cursor.execute("""
                        INSERT INTO employee_roster_assignments (
                            roster_id, employee_id, shift_id, duty_date, hostel_id,
                            department_id, assigned_role, is_weekly_off, is_holiday_duty, notes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        roster_id, asgn.employee_id, asgn.shift_id, asgn.duty_date,
                        asgn.hostel_id or data.hostel_id, asgn.department_id or data.department_id,
                        asgn.assigned_role, 1 if asgn.is_weekly_off else 0,
                        1 if asgn.is_holiday_duty else 0, asgn.notes
                    ))

            conn.commit()
            return cls.get_roster(roster_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_roster(cls, roster_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM employee_duty_rosters WHERE id = ?", (roster_id,)).fetchone()
            if not row:
                return None
            roster = dict(row)

            # fetch assignments
            asgns = conn.execute("""
                SELECT 
                    ra.*,
                    ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                    es.shift_code, es.shift_name, es.start_time, es.end_time, es.is_overnight,
                    h.name AS hostel_name, d.name AS department_name
                FROM employee_roster_assignments ra
                JOIN employee_profiles ep ON ra.employee_id = ep.id
                LEFT JOIN employee_shifts es ON ra.shift_id = es.id
                LEFT JOIN hostels h ON ra.hostel_id = h.id
                LEFT JOIN departments d ON ra.department_id = d.id
                WHERE ra.roster_id = ?
                ORDER BY ra.duty_date ASC, ra.employee_id ASC
            """, (roster_id,)).fetchall()
            roster["assignments"] = [dict(a) for a in asgns]
            roster["total_assignments"] = len(roster["assignments"])
            return roster
        finally:
            if should_close:
                conn.close()

    @classmethod
    def publish_roster(cls, roster_id: int, published_by_user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_iso = datetime.now().isoformat()
            cursor.execute("""
                UPDATE employee_duty_rosters
                SET status = 'Published', published_by_user_id = ?, published_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (published_by_user_id, now_iso, roster_id))
            conn.commit()
            return cls.get_roster(roster_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def list_rosters(cls, period_start: Optional[str] = None, period_end: Optional[str] = None,
                     hostel_id: Optional[int] = None, department_id: Optional[int] = None,
                     status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT r.*, 
                       h.name AS hostel_name, d.name AS department_name,
                       (SELECT COUNT(*) FROM employee_roster_assignments WHERE roster_id = r.id) AS assignment_count
                FROM employee_duty_rosters r
                LEFT JOIN hostels h ON r.hostel_id = h.id
                LEFT JOIN departments d ON r.department_id = d.id
                WHERE 1=1
            """
            params = []
            if status:
                query += " AND r.status = ?"
                params.append(status)
            if hostel_id:
                query += " AND r.hostel_id = ?"
                params.append(hostel_id)
            if department_id:
                query += " AND r.department_id = ?"
                params.append(department_id)
            if period_start:
                query += " AND r.period_end >= ?"
                params.append(period_start)
            if period_end:
                query += " AND r.period_start <= ?"
                params.append(period_end)
            query += " ORDER BY r.period_start DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def detect_roster_conflicts(cls, roster_id: int) -> Dict[str, Any]:
        """
        Validates roster assignments:
        - Detects employees assigned to multiple shifts on same date.
        - Compares roster coverage against workforce_staffing_requirements.
        """
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            conflicts = []
            warnings = []

            # Check double assignments
            double_asgns = conn.execute("""
                SELECT employee_id, duty_date, COUNT(*) AS cnt
                FROM employee_roster_assignments
                WHERE roster_id = ?
                GROUP BY employee_id, duty_date
                HAVING cnt > 1
            """, (roster_id,)).fetchall()
            for da in double_asgns:
                conflicts.append({
                    "type": "Double_Booking",
                    "employee_id": da["employee_id"],
                    "duty_date": da["duty_date"],
                    "message": f"Employee {da['employee_id']} has {da['cnt']} assignments on {da['duty_date']}"
                })

            # Check staffing requirements
            roster = conn.execute("SELECT * FROM employee_duty_rosters WHERE id = ?", (roster_id,)).fetchone()
            if roster and roster["hostel_id"]:
                reqs = conn.execute("""
                    SELECT * FROM workforce_staffing_requirements
                    WHERE hostel_id = ? AND is_active = 1
                """, (roster["hostel_id"],)).fetchall()
                for req in reqs:
                    # check actual assignments on dates within period
                    counts = conn.execute("""
                        SELECT duty_date, COUNT(*) as actual_count
                        FROM employee_roster_assignments
                        WHERE roster_id = ? AND shift_id = ? AND is_weekly_off = 0
                        GROUP BY duty_date
                    """, (roster_id, req["shift_id"])).fetchall()
                    for c in counts:
                        if c["actual_count"] < req["min_staff_count"]:
                            warnings.append({
                                "type": "Staffing_Shortage",
                                "duty_date": c["duty_date"],
                                "shift_id": req["shift_id"],
                                "required_min": req["min_staff_count"],
                                "actual_assigned": c["actual_count"],
                                "message": f"Shortage on {c['duty_date']}: {c['actual_count']} assigned vs {req['min_staff_count']} required."
                            })

            return {
                "roster_id": roster_id,
                "is_valid": len(conflicts) == 0,
                "conflicts_count": len(conflicts),
                "conflicts": conflicts,
                "warnings_count": len(warnings),
                "warnings": warnings
            }
        finally:
            conn.close()

    # =====================================================================
    # 3. Shift Swap Workflow
    # =====================================================================
    @classmethod
    def request_shift_swap(cls, data: ShiftSwapRequestCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Verify assignments exist
            src = conn.execute("SELECT * FROM employee_roster_assignments WHERE id = ?", (data.source_assignment_id,)).fetchone()
            tgt = conn.execute("SELECT * FROM employee_roster_assignments WHERE id = ?", (data.target_assignment_id,)).fetchone()
            if not src or not tgt:
                raise ValueError("Source or target roster assignment not found")

            swap_ref = cls._gen_ref("SWP", conn, "employee_shift_swap_requests", "swap_reference")
            cursor.execute("""
                INSERT INTO employee_shift_swap_requests (
                    swap_reference, requesting_employee_id, proposed_employee_id,
                    source_assignment_id, target_assignment_id, reason, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'Requested')
            """, (
                swap_ref, data.requesting_employee_id, data.proposed_employee_id,
                data.source_assignment_id, data.target_assignment_id, data.reason
            ))
            swap_id = cursor.lastrowid
            conn.commit()
            return cls.get_shift_swap(swap_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_shift_swap(cls, swap_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT sw.*,
                       ep1.first_name || ' ' || ep1.last_name AS requesting_employee_name,
                       ep2.first_name || ' ' || ep2.last_name AS proposed_employee_name,
                       ra1.duty_date AS source_duty_date, ra2.duty_date AS target_duty_date
                FROM employee_shift_swap_requests sw
                JOIN employee_profiles ep1 ON sw.requesting_employee_id = ep1.id
                JOIN employee_profiles ep2 ON sw.proposed_employee_id = ep2.id
                JOIN employee_roster_assignments ra1 ON sw.source_assignment_id = ra1.id
                JOIN employee_roster_assignments ra2 ON sw.target_assignment_id = ra2.id
                WHERE sw.id = ?
            """, (swap_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    @classmethod
    def review_shift_swap(cls, swap_id: int, review: ShiftSwapReview) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            swap = cls.get_shift_swap(swap_id, conn=conn)
            if not swap:
                raise ValueError("Shift swap request not found")

            now_iso = datetime.now().isoformat()
            if review.status == "Approved":
                # Execute swap atomically: exchange employees between the two assignments
                src_id = swap["source_assignment_id"]
                tgt_id = swap["target_assignment_id"]

                src_emp = swap["requesting_employee_id"]
                tgt_emp = swap["proposed_employee_id"]

                # Perform swap
                cursor.execute("UPDATE employee_roster_assignments SET employee_id = ? WHERE id = ?", (tgt_emp, src_id))
                cursor.execute("UPDATE employee_roster_assignments SET employee_id = ? WHERE id = ?", (src_emp, tgt_id))

                cursor.execute("""
                    UPDATE employee_shift_swap_requests
                    SET status = 'Executed', approved_by_user_id = ?, approved_at = ?,
                        approval_remarks = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.approved_by_user_id, now_iso, review.approval_remarks, swap_id))
            else:
                cursor.execute("""
                    UPDATE employee_shift_swap_requests
                    SET status = ?, approved_by_user_id = ?, approved_at = ?,
                        rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.status, review.approved_by_user_id, now_iso, review.rejection_reason, swap_id))

            conn.commit()
            return cls.get_shift_swap(swap_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def list_shift_swaps(cls, employee_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT sw.*,
                       ep1.first_name || ' ' || ep1.last_name AS requesting_employee_name,
                       ep2.first_name || ' ' || ep2.last_name AS proposed_employee_name,
                       ra1.duty_date AS source_duty_date, ra2.duty_date AS target_duty_date
                FROM employee_shift_swap_requests sw
                JOIN employee_profiles ep1 ON sw.requesting_employee_id = ep1.id
                JOIN employee_profiles ep2 ON sw.proposed_employee_id = ep2.id
                JOIN employee_roster_assignments ra1 ON sw.source_assignment_id = ra1.id
                JOIN employee_roster_assignments ra2 ON sw.target_assignment_id = ra2.id
                WHERE 1=1
            """
            params = []
            if employee_id:
                query += " AND (sw.requesting_employee_id = ? OR sw.proposed_employee_id = ?)"
                params.extend([employee_id, employee_id])
            if status:
                query += " AND sw.status = ?"
                params.append(status)
            query += " ORDER BY sw.created_at DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 4. Check-In & Check-Out Attendance Workflow
    # =====================================================================
    @classmethod
    def check_in(cls, data: CheckInRequest) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            today_str = date.today().isoformat()
            now_dt = datetime.now()
            now_time_str = now_dt.strftime("%H:%M")
            now_iso = now_dt.isoformat()

            # Check for existing punch today
            existing = conn.execute("""
                SELECT * FROM employee_attendance 
                WHERE employee_id = ? AND attendance_date = ?
            """, (data.employee_id, today_str)).fetchone()

            if existing and existing["check_in_time"]:
                raise ValueError("Employee is already checked in for today.")

            # Identify assigned shift (from roster assignment or default general shift)
            asgn = conn.execute("""
                SELECT ra.*, es.start_time, es.end_time, es.grace_period_minutes, es.is_overnight
                FROM employee_roster_assignments ra
                JOIN employee_shifts es ON ra.shift_id = es.id
                WHERE ra.employee_id = ? AND ra.duty_date = ?
            """, (data.employee_id, today_str)).fetchone()

            shift_id = data.shift_id or (asgn["shift_id"] if asgn else 1)
            shift = cls.get_shift(shift_id, conn=conn)

            # Calculate late arrival minutes
            late_minutes = 0
            status = "Present"
            if shift and shift.get("start_time"):
                shift_start_dt = datetime.strptime(f"{today_str} {shift['start_time']}", "%Y-%m-%d %H:%M")
                grace_limit = shift_start_dt + timedelta(minutes=shift.get("grace_period_minutes", 15))
                if now_dt > grace_limit:
                    diff_seconds = (now_dt - shift_start_dt).total_seconds()
                    late_minutes = max(0, int(diff_seconds // 60))
                    status = "Late"

            if existing:
                att_id = existing["id"]
                cursor.execute("""
                    UPDATE employee_attendance
                    SET check_in_time = ?, late_arrival_minutes = ?, status = ?,
                        work_location = coalesce(?, work_location), attendance_source = ?,
                        device_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (now_iso, late_minutes, status, data.work_location, data.attendance_source, data.device_id, att_id))
            else:
                att_ref = cls._gen_ref("ATT", conn, "employee_attendance", "attendance_reference")
                cursor.execute("""
                    INSERT INTO employee_attendance (
                        attendance_reference, employee_id, attendance_date, assigned_shift_id,
                        roster_assignment_id, check_in_time, late_arrival_minutes, status,
                        work_location, hostel_id, attendance_source, device_id, verification_status, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Auto_Verified', ?)
                """, (
                    att_ref, data.employee_id, today_str, shift_id,
                    asgn["id"] if asgn else None, now_iso, late_minutes, status,
                    data.work_location, data.hostel_id, data.attendance_source, data.device_id, data.notes
                ))
                att_id = cursor.lastrowid

            # Record punch
            cursor.execute("""
                INSERT INTO employee_attendance_punches (
                    attendance_id, employee_id, punch_time, punch_type, source, device_id, geo_lat, geo_lng, ip_address
                ) VALUES (?, ?, ?, 'Check_In', ?, ?, ?, ?, ?)
            """, (att_id, data.employee_id, now_iso, data.attendance_source, data.device_id, data.geo_lat, data.geo_lng, data.ip_address))

            conn.commit()
            return cls.get_attendance(att_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def check_out(cls, data: CheckOutRequest) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            target_date = data.attendance_date or date.today().isoformat()
            now_dt = datetime.now()
            now_iso = now_dt.isoformat()

            # Locate today's or target date's attendance record
            row = conn.execute("""
                SELECT ea.*, es.start_time, es.end_time, es.grace_period_minutes, es.is_overnight, es.break_duration_minutes
                FROM employee_attendance ea
                LEFT JOIN employee_shifts es ON ea.assigned_shift_id = es.id
                WHERE ea.employee_id = ? AND ea.attendance_date = ?
            """, (data.employee_id, target_date)).fetchone()

            if not row or not row["check_in_time"]:
                raise ValueError(f"No check-in record found for employee on {target_date}.")

            att = dict(row)

            check_in_dt = datetime.fromisoformat(att["check_in_time"])
            total_duration_minutes = max(0, int((now_dt - check_in_dt).total_seconds() // 60))
            break_mins = att.get("break_duration_minutes") or 0
            working_minutes = max(0, total_duration_minutes - break_mins)

            # Early departure calculation
            early_minutes = 0
            status = att["status"]
            if att.get("end_time"):
                shift_date = date.fromisoformat(target_date)
                if att.get("is_overnight"):
                    shift_date = shift_date + timedelta(days=1)
                shift_end_dt = datetime.strptime(f"{shift_date.isoformat()} {att['end_time']}", "%Y-%m-%d %H:%M")
                grace_limit = shift_end_dt - timedelta(minutes=att.get("grace_period_minutes", 15))
                if now_dt < grace_limit:
                    early_minutes = max(0, int((shift_end_dt - now_dt).total_seconds() // 60))
                    if status == "Present":
                        status = "Early_Departure"

            cursor.execute("""
                UPDATE employee_attendance
                SET check_out_time = ?, total_working_minutes = ?, total_break_minutes = ?,
                    early_departure_minutes = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (now_iso, working_minutes, break_mins, early_minutes, status, att["id"]))

            # Log check-out punch
            cursor.execute("""
                INSERT INTO employee_attendance_punches (
                    attendance_id, employee_id, punch_time, punch_type, source, device_id, geo_lat, geo_lng, ip_address
                ) VALUES (?, ?, ?, 'Check_Out', ?, ?, ?, ?, ?)
            """, (att["id"], data.employee_id, now_iso, data.attendance_source, data.device_id, data.geo_lat, data.geo_lng, data.ip_address))

            conn.commit()
            return cls.get_attendance(att["id"], conn=conn)
        finally:
            conn.close()

    @classmethod
    def record_manual_attendance(cls, data: ManualAttendanceCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            existing = conn.execute("""
                SELECT id FROM employee_attendance 
                WHERE employee_id = ? AND attendance_date = ?
            """, (data.employee_id, data.attendance_date)).fetchone()

            working_mins = 0
            if data.check_in_time and data.check_out_time:
                try:
                    cin = datetime.fromisoformat(data.check_in_time)
                    cout = datetime.fromisoformat(data.check_out_time)
                    working_mins = max(0, int((cout - cin).total_seconds() // 60))
                except Exception:
                    pass

            if existing:
                att_id = existing["id"]
                cursor.execute("""
                    UPDATE employee_attendance
                    SET assigned_shift_id = coalesce(?, assigned_shift_id),
                        check_in_time = ?, check_out_time = ?, total_working_minutes = ?,
                        status = ?, work_location = ?, hostel_id = ?,
                        attendance_source = ?, verification_status = ?, marked_by_user_id = ?,
                        notes = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (
                    data.assigned_shift_id, data.check_in_time, data.check_out_time,
                    working_mins, data.status, data.work_location, data.hostel_id,
                    data.attendance_source, data.verification_status, data.marked_by_user_id,
                    data.notes, att_id
                ))
            else:
                att_ref = cls._gen_ref("ATT", conn, "employee_attendance", "attendance_reference")
                cursor.execute("""
                    INSERT INTO employee_attendance (
                        attendance_reference, employee_id, attendance_date, assigned_shift_id,
                        check_in_time, check_out_time, total_working_minutes, status,
                        work_location, hostel_id, attendance_source, verification_status,
                        marked_by_user_id, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    att_ref, data.employee_id, data.attendance_date, data.assigned_shift_id,
                    data.check_in_time, data.check_out_time, working_mins, data.status,
                    data.work_location, data.hostel_id, data.attendance_source, data.verification_status,
                    data.marked_by_user_id, data.notes
                ))
                att_id = cursor.lastrowid

            conn.commit()
            return cls.get_attendance(att_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_attendance(cls, attendance_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT ea.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       es.shift_code, es.shift_name, es.start_time AS shift_start, es.end_time AS shift_end,
                       h.name AS hostel_name
                FROM employee_attendance ea
                JOIN employee_profiles ep ON ea.employee_id = ep.id
                LEFT JOIN employee_shifts es ON ea.assigned_shift_id = es.id
                LEFT JOIN hostels h ON ea.hostel_id = h.id
                WHERE ea.id = ?
            """, (attendance_id,)).fetchone()
            if not row:
                return None
            res = dict(row)
            punches = conn.execute("SELECT * FROM employee_attendance_punches WHERE attendance_id = ? ORDER BY punch_time ASC", (attendance_id,)).fetchall()
            res["punches"] = [dict(p) for p in punches]
            return res
        finally:
            if should_close:
                conn.close()

    @classmethod
    def list_attendance(cls, attendance_date: Optional[str] = None, employee_id: Optional[int] = None,
                        hostel_id: Optional[int] = None, department_id: Optional[int] = None,
                        status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT ea.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       es.shift_code, es.shift_name,
                       h.name AS hostel_name, d.name AS department_name
                FROM employee_attendance ea
                JOIN employee_profiles ep ON ea.employee_id = ep.id
                LEFT JOIN employee_shifts es ON ea.assigned_shift_id = es.id
                LEFT JOIN hostels h ON ea.hostel_id = h.id
                LEFT JOIN departments d ON ep.department_id = d.id
                WHERE 1=1
            """
            params = []
            if attendance_date:
                query += " AND ea.attendance_date = ?"
                params.append(attendance_date)
            if employee_id:
                query += " AND ea.employee_id = ?"
                params.append(employee_id)
            if hostel_id:
                query += " AND ea.hostel_id = ?"
                params.append(hostel_id)
            if department_id:
                query += " AND ep.department_id = ?"
                params.append(department_id)
            if status:
                query += " AND ea.status = ?"
                params.append(status)
            query += " ORDER BY ea.attendance_date DESC, ea.id DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 5. Attendance Regularization
    # =====================================================================
    @classmethod
    def create_regularization(cls, data: AttendanceRegularizationCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Fetch existing attendance record if available
            orig = conn.execute("""
                SELECT * FROM employee_attendance
                WHERE employee_id = ? AND attendance_date = ?
            """, (data.employee_id, data.attendance_date)).fetchone()

            orig_in = orig["check_in_time"] if orig else None
            orig_out = orig["check_out_time"] if orig else None
            orig_status = orig["status"] if orig else "Absent"
            att_id = orig["id"] if orig else data.attendance_id

            reg_ref = cls._gen_ref("REG", conn, "employee_attendance_regularizations", "regularization_reference")
            cursor.execute("""
                INSERT INTO employee_attendance_regularizations (
                    regularization_reference, attendance_id, employee_id, attendance_date,
                    correction_type, original_check_in, original_check_out, original_status,
                    requested_check_in, requested_check_out, requested_status, reason,
                    supporting_document_url, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested')
            """, (
                reg_ref, att_id, data.employee_id, data.attendance_date,
                data.correction_type, orig_in, orig_out, orig_status,
                data.requested_check_in, data.requested_check_out, data.requested_status,
                data.reason, data.supporting_document_url
            ))
            reg_id = cursor.lastrowid
            conn.commit()
            return cls.get_regularization(reg_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_regularization(cls, reg_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT reg.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name
                FROM employee_attendance_regularizations reg
                JOIN employee_profiles ep ON reg.employee_id = ep.id
                WHERE reg.id = ?
            """, (reg_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    @classmethod
    def review_regularization(cls, reg_id: int, review: AttendanceRegularizationReview) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            reg = cls.get_regularization(reg_id, conn=conn)
            if not reg:
                raise ValueError("Regularization request not found")

            now_iso = datetime.now().isoformat()
            if review.status in ("Supervisor_Approved", "HR_Approved"):
                # Apply correction to employee_attendance while keeping original values in regularization record
                att_id = reg["attendance_id"]
                emp_id = reg["employee_id"]
                att_date = reg["attendance_date"]

                if att_id:
                    cursor.execute("""
                        UPDATE employee_attendance
                        SET check_in_time = coalesce(?, check_in_time),
                            check_out_time = coalesce(?, check_out_time),
                            status = ?, verification_status = 'HR_Verified',
                            regularization_id = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (reg["requested_check_in"], reg["requested_check_out"], reg["requested_status"], reg_id, att_id))
                else:
                    att_ref = cls._gen_ref("ATT", conn, "employee_attendance", "attendance_reference")
                    cursor.execute("""
                        INSERT INTO employee_attendance (
                            attendance_reference, employee_id, attendance_date, check_in_time,
                            check_out_time, status, verification_status, regularization_id
                        ) VALUES (?, ?, ?, ?, ?, ?, 'HR_Verified', ?)
                    """, (att_ref, emp_id, att_date, reg["requested_check_in"], reg["requested_check_out"], reg["requested_status"], reg_id))

                cursor.execute("""
                    UPDATE employee_attendance_regularizations
                    SET status = ?, reviewed_by_user_id = ?, reviewed_at = ?,
                        review_remarks = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.status, review.reviewed_by_user_id, now_iso, review.review_remarks, reg_id))
            else:
                cursor.execute("""
                    UPDATE employee_attendance_regularizations
                    SET status = 'Rejected', reviewed_by_user_id = ?, reviewed_at = ?,
                        rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.reviewed_by_user_id, now_iso, review.rejection_reason, reg_id))

            conn.commit()
            return cls.get_regularization(reg_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def list_regularizations(cls, employee_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT reg.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name
                FROM employee_attendance_regularizations reg
                JOIN employee_profiles ep ON reg.employee_id = ep.id
                WHERE 1=1
            """
            params = []
            if employee_id:
                query += " AND reg.employee_id = ?"
                params.append(employee_id)
            if status:
                query += " AND reg.status = ?"
                params.append(status)
            query += " ORDER BY reg.created_at DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 6. Leave Management & Accruals
    # =====================================================================
    @classmethod
    def list_leave_types(cls) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM employee_leave_types WHERE is_active = 1 ORDER BY id ASC").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def create_leave_type(cls, data: LeaveTypeCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO employee_leave_types (
                    leave_code, leave_name, description, annual_quota, accrual_frequency,
                    max_consecutive_days, carry_forward_max, encashable, requires_document,
                    half_day_allowed, is_paid, applicable_categories_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.leave_code, data.leave_name, data.description, data.annual_quota,
                data.accrual_frequency, data.max_consecutive_days, data.carry_forward_max,
                1 if data.encashable else 0, 1 if data.requires_document else 0,
                1 if data.half_day_allowed else 0, 1 if data.is_paid else 0,
                data.applicable_categories_json
            ))
            lt_id = cursor.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM employee_leave_types WHERE id = ?", (lt_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def get_employee_leave_balances(cls, employee_id: int, calendar_year: int = 2026) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT elb.*, lt.leave_code, lt.leave_name, lt.annual_quota, lt.is_paid
                FROM employee_leave_balances elb
                JOIN employee_leave_types lt ON elb.leave_type_id = lt.id
                WHERE elb.employee_id = ? AND elb.calendar_year = ?
                ORDER BY lt.id ASC
            """, (employee_id, calendar_year)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def adjust_leave_balance(cls, data: LeaveBalanceAdjustRequest) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cur_year = date.today().year
            bal = conn.execute("""
                SELECT * FROM employee_leave_balances
                WHERE employee_id = ? AND leave_type_id = ? AND calendar_year = ?
            """, (data.employee_id, data.leave_type_id, cur_year)).fetchone()

            if not bal:
                # initialize if missing
                cursor.execute("""
                    INSERT INTO employee_leave_balances (employee_id, leave_type_id, calendar_year, opening_balance, closing_balance)
                    VALUES (?, ?, ?, 0.0, 0.0)
                """, (data.employee_id, data.leave_type_id, cur_year))
                bal = conn.execute("""
                    SELECT * FROM employee_leave_balances
                    WHERE employee_id = ? AND leave_type_id = ? AND calendar_year = ?
                """, (data.employee_id, data.leave_type_id, cur_year)).fetchone()

            before = bal["closing_balance"]
            after = before + data.adjustment_amount_days

            cursor.execute("""
                UPDATE employee_leave_balances
                SET adjusted_days = adjusted_days + ?, closing_balance = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (data.adjustment_amount_days, after, bal["id"]))

            # record transaction
            cursor.execute("""
                INSERT INTO employee_leave_transactions (
                    employee_id, leave_type_id, transaction_type, amount_days,
                    balance_before, balance_after, reason, authorized_by_user_id
                ) VALUES (?, ?, 'Manual_Adjustment', ?, ?, ?, ?, ?)
            """, (data.employee_id, data.leave_type_id, data.adjustment_amount_days, before, after, data.reason, data.authorized_by_user_id))

            conn.commit()
            return {
                "balance_id": bal["id"],
                "employee_id": data.employee_id,
                "leave_type_id": data.leave_type_id,
                "balance_before": before,
                "adjusted_amount": data.adjustment_amount_days,
                "balance_after": after
            }
        finally:
            conn.close()

    @classmethod
    def apply_leave(cls, data: LeaveApplicationCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Calculate duration
            d_start = date.fromisoformat(data.start_date)
            d_end = date.fromisoformat(data.end_date)
            if d_end < d_start:
                raise ValueError("Leave end date cannot be earlier than start date")

            if data.is_half_day:
                duration = 0.5
            else:
                duration = float((d_end - d_start).days + 1)

            # Check overlap with existing active leaves
            overlap = conn.execute("""
                SELECT id FROM employee_leave_applications
                WHERE employee_id = ? AND status IN ('Submitted', 'Manager_Review', 'HR_Review', 'Approved')
                  AND start_date <= ? AND end_date >= ?
            """, (data.employee_id, data.end_date, data.start_date)).fetchone()
            if overlap:
                raise ValueError("Leave dates overlap with an existing approved or pending application.")

            # Check balance
            cur_year = d_start.year
            bal = conn.execute("""
                SELECT * FROM employee_leave_balances
                WHERE employee_id = ? AND leave_type_id = ? AND calendar_year = ?
            """, (data.employee_id, data.leave_type_id, cur_year)).fetchone()

            if bal and (bal["closing_balance"] - bal["pending_approval_days"]) < duration:
                # allow unpaid leave (LWP) to have 0 balance, but reject paid leaves with insufficient balance
                lt = conn.execute("SELECT * FROM employee_leave_types WHERE id = ?", (data.leave_type_id,)).fetchone()
                if lt and lt["is_paid"]:
                    raise ValueError(f"Insufficient leave balance. Available: {bal['closing_balance'] - bal['pending_approval_days']}, Requested: {duration}")

            # Reserve pending days
            if bal:
                cursor.execute("""
                    UPDATE employee_leave_balances
                    SET pending_approval_days = pending_approval_days + ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (duration, bal["id"]))

            app_ref = cls._gen_ref("LAP", conn, "employee_leave_applications", "application_reference")
            cursor.execute("""
                INSERT INTO employee_leave_applications (
                    application_reference, employee_id, leave_type_id, start_date, end_date,
                    duration_days, is_half_day, half_day_session, reason,
                    contact_during_leave, document_url, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
            """, (
                app_ref, data.employee_id, data.leave_type_id, data.start_date, data.end_date,
                duration, 1 if data.is_half_day else 0, data.half_day_session, data.reason,
                data.contact_during_leave, data.document_url
            ))
            app_id = cursor.lastrowid
            conn.commit()
            return cls.get_leave_application(app_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_leave_application(cls, app_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT la.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       lt.leave_code, lt.leave_name
                FROM employee_leave_applications la
                JOIN employee_profiles ep ON la.employee_id = ep.id
                JOIN employee_leave_types lt ON la.leave_type_id = lt.id
                WHERE la.id = ?
            """, (app_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    @classmethod
    def review_leave_application(cls, app_id: int, review: LeaveApplicationReview) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            app = cls.get_leave_application(app_id, conn=conn)
            if not app:
                raise ValueError("Leave application not found")

            emp_id = app["employee_id"]
            lt_id = app["leave_type_id"]
            dur = app["duration_days"]
            cur_year = date.fromisoformat(app["start_date"]).year
            now_iso = datetime.now().isoformat()

            bal = conn.execute("""
                SELECT * FROM employee_leave_balances
                WHERE employee_id = ? AND leave_type_id = ? AND calendar_year = ?
            """, (emp_id, lt_id, cur_year)).fetchone()

            if review.status == "Approved":
                if bal:
                    before = bal["closing_balance"]
                    after = before - dur
                    cursor.execute("""
                        UPDATE employee_leave_balances
                        SET pending_approval_days = max(0, pending_approval_days - ?),
                            consumed_days = consumed_days + ?,
                            closing_balance = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (dur, dur, after, bal["id"]))

                    # Log leave transaction
                    cursor.execute("""
                        INSERT INTO employee_leave_transactions (
                            employee_id, leave_type_id, transaction_type, amount_days,
                            balance_before, balance_after, leave_application_id, reason, authorized_by_user_id
                        ) VALUES (?, ?, 'Deduction', ?, ?, ?, ?, 'Approved Leave Application', ?)
                    """, (emp_id, lt_id, dur, before, after, app_id, review.reviewed_by_user_id))

                # Mark attendance status as On_Leave across the duration
                d_curr = date.fromisoformat(app["start_date"])
                d_end = date.fromisoformat(app["end_date"])
                while d_curr <= d_end:
                    curr_str = d_curr.isoformat()
                    existing_att = conn.execute("""
                        SELECT id FROM employee_attendance WHERE employee_id = ? AND attendance_date = ?
                    """, (emp_id, curr_str)).fetchone()
                    if existing_att:
                        cursor.execute("""
                            UPDATE employee_attendance SET status = 'On_Leave', updated_at = CURRENT_TIMESTAMP WHERE id = ?
                        """, (existing_att["id"],))
                    else:
                        att_ref = cls._gen_ref("ATT", conn, "employee_attendance", "attendance_reference")
                        cursor.execute("""
                            INSERT INTO employee_attendance (
                                attendance_reference, employee_id, attendance_date, status, verification_status, notes
                            ) VALUES (?, ?, ?, 'On_Leave', 'HR_Verified', 'Approved Leave')
                        """, (att_ref, emp_id, curr_str))
                    d_curr += timedelta(days=1)

                cursor.execute("""
                    UPDATE employee_leave_applications
                    SET status = 'Approved', reviewed_by_user_id = ?, reviewed_at = ?,
                        review_remarks = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.reviewed_by_user_id, now_iso, review.review_remarks, app_id))

            else:
                # Restore pending approval days
                if bal:
                    cursor.execute("""
                        UPDATE employee_leave_balances
                        SET pending_approval_days = max(0, pending_approval_days - ?), updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (dur, bal["id"]))

                cursor.execute("""
                    UPDATE employee_leave_applications
                    SET status = 'Rejected', reviewed_by_user_id = ?, reviewed_at = ?,
                        rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.reviewed_by_user_id, now_iso, review.rejection_reason, app_id))

            conn.commit()
            return cls.get_leave_application(app_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def list_leave_applications(cls, employee_id: Optional[int] = None, status: Optional[str] = None,
                                department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT la.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       lt.leave_code, lt.leave_name, d.name AS department_name
                FROM employee_leave_applications la
                JOIN employee_profiles ep ON la.employee_id = ep.id
                JOIN employee_leave_types lt ON la.leave_type_id = lt.id
                LEFT JOIN departments d ON ep.department_id = d.id
                WHERE 1=1
            """
            params = []
            if employee_id:
                query += " AND la.employee_id = ?"
                params.append(employee_id)
            if status:
                query += " AND la.status = ?"
                params.append(status)
            if department_id:
                query += " AND ep.department_id = ?"
                params.append(department_id)
            query += " ORDER BY la.created_at DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 7. Overtime & Additional Duty Management
    # =====================================================================
    @classmethod
    def create_overtime_request(cls, data: OvertimeRequestCreate) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            period = data.duty_date[:7]  # YYYY-MM
            ot_ref = cls._gen_ref("OT", conn, "employee_overtime_records", "overtime_reference")
            cursor.execute("""
                INSERT INTO employee_overtime_records (
                    overtime_reference, employee_id, attendance_id, duty_date, shift_id,
                    overtime_type, actual_extra_minutes, reason, status, payroll_period
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?)
            """, (
                ot_ref, data.employee_id, data.attendance_id, data.duty_date,
                data.shift_id, data.overtime_type, data.actual_extra_minutes, data.reason, period
            ))
            ot_id = cursor.lastrowid
            conn.commit()
            return cls.get_overtime_record(ot_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def get_overtime_record(cls, ot_id: int, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            conn.row_factory = sqlite3.Row
            row = conn.execute("""
                SELECT ot.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       es.shift_name
                FROM employee_overtime_records ot
                JOIN employee_profiles ep ON ot.employee_id = ep.id
                LEFT JOIN employee_shifts es ON ot.shift_id = es.id
                WHERE ot.id = ?
            """, (ot_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    @classmethod
    def review_overtime(cls, ot_id: int, review: OvertimeReview) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            ot = cls.get_overtime_record(ot_id, conn=conn)
            if not ot:
                raise ValueError("Overtime record not found")

            now_iso = datetime.now().isoformat()
            if review.status in ("Verified", "Approved"):
                cursor.execute("""
                    UPDATE employee_overtime_records
                    SET status = ?, approved_payable_minutes = ?, approved_by_user_id = ?,
                        approved_at = ?, approval_remarks = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.status, review.approved_payable_minutes, review.approved_by_user_id, now_iso, review.approval_remarks, ot_id))

                # Update overtime_minutes on attendance record if linked
                if ot.get("attendance_id"):
                    cursor.execute("""
                        UPDATE employee_attendance
                        SET overtime_minutes = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (review.approved_payable_minutes, ot["attendance_id"]))
            else:
                cursor.execute("""
                    UPDATE employee_overtime_records
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = ?,
                        rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (review.approved_by_user_id, now_iso, review.rejection_reason, ot_id))

            conn.commit()
            return cls.get_overtime_record(ot_id, conn=conn)
        finally:
            conn.close()

    @classmethod
    def list_overtime_records(cls, employee_id: Optional[int] = None, status: Optional[str] = None,
                              payroll_period: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            query = """
                SELECT ot.*,
                       ep.employee_code, ep.first_name || ' ' || ep.last_name AS employee_name,
                       es.shift_name
                FROM employee_overtime_records ot
                JOIN employee_profiles ep ON ot.employee_id = ep.id
                LEFT JOIN employee_shifts es ON ot.shift_id = es.id
                WHERE 1=1
            """
            params = []
            if employee_id:
                query += " AND ot.employee_id = ?"
                params.append(employee_id)
            if status:
                query += " AND ot.status = ?"
                params.append(status)
            if payroll_period:
                query += " AND ot.payroll_period = ?"
                params.append(payroll_period)
            query += " ORDER BY ot.duty_date DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =====================================================================
    # 8. Workforce Availability & Dashboards
    # =====================================================================
    @classmethod
    def get_workforce_availability(cls, target_date: Optional[str] = None,
                                  hostel_id: Optional[int] = None,
                                  department_id: Optional[int] = None) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            dt_str = target_date or date.today().isoformat()

            # Base employee count
            q_base = "SELECT COUNT(*) FROM employee_profiles WHERE employment_status = 'Active'"
            p_base = []
            if hostel_id:
                q_base += " AND hostel_id = ?"
                p_base.append(hostel_id)
            if department_id:
                q_base += " AND department_id = ?"
                p_base.append(department_id)
            total_active = conn.execute(q_base, p_base).fetchone()[0]

            # Present count
            q_att = """
                SELECT 
                    COUNT(CASE WHEN status IN ('Present', 'Late', 'Early_Departure') THEN 1 END) AS present_count,
                    COUNT(CASE WHEN status = 'On_Leave' THEN 1 END) AS on_leave_count,
                    COUNT(CASE WHEN status = 'Absent' THEN 1 END) AS absent_count,
                    COUNT(CASE WHEN status = 'Half_Day' THEN 1 END) AS half_day_count,
                    COUNT(CASE WHEN status = 'On_Duty' THEN 1 END) AS on_duty_count
                FROM employee_attendance ea
                JOIN employee_profiles ep ON ea.employee_id = ep.id
                WHERE ea.attendance_date = ?
            """
            p_att = [dt_str]
            if hostel_id:
                q_att += " AND ea.hostel_id = ?"
                p_att.append(hostel_id)
            if department_id:
                q_att += " AND ep.department_id = ?"
                p_att.append(department_id)

            att_row = conn.execute(q_att, p_att).fetchone()

            # Shifts coverage
            shift_counts = conn.execute("""
                SELECT es.shift_name, es.shift_type, COUNT(ra.id) AS assigned_count
                FROM employee_roster_assignments ra
                JOIN employee_shifts es ON ra.shift_id = es.id
                WHERE ra.duty_date = ? AND ra.is_weekly_off = 0
                GROUP BY es.id
            """, (dt_str,)).fetchall()

            return {
                "date": dt_str,
                "total_active_employees": total_active,
                "present_count": att_row["present_count"] if att_row else 0,
                "on_leave_count": att_row["on_leave_count"] if att_row else 0,
                "absent_count": att_row["absent_count"] if att_row else 0,
                "half_day_count": att_row["half_day_count"] if att_row else 0,
                "on_duty_count": att_row["on_duty_count"] if att_row else 0,
                "shift_coverage": [dict(s) for s in shift_counts]
            }
        finally:
            conn.close()

    @classmethod
    def get_employee_ess_dashboard(cls, employee_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            today_str = date.today().isoformat()

            # Employee profile
            emp = conn.execute("SELECT * FROM employee_profiles WHERE id = ?", (employee_id,)).fetchone()
            if not emp:
                raise ValueError("Employee not found")

            # Today's attendance
            today_att = conn.execute("""
                SELECT ea.*, es.shift_name, es.start_time, es.end_time
                FROM employee_attendance ea
                LEFT JOIN employee_shifts es ON ea.assigned_shift_id = es.id
                WHERE ea.employee_id = ? AND ea.attendance_date = ?
            """, (employee_id, today_str)).fetchone()

            # Today's roster assignment
            today_asgn = conn.execute("""
                SELECT ra.*, es.shift_name, es.start_time, es.end_time
                FROM employee_roster_assignments ra
                JOIN employee_shifts es ON ra.shift_id = es.id
                WHERE ra.employee_id = ? AND ra.duty_date = ?
            """, (employee_id, today_str)).fetchone()

            # Leave balances
            balances = cls.get_employee_leave_balances(employee_id, calendar_year=date.today().year)

            # Pending requests
            pending_leaves = conn.execute("""
                SELECT * FROM employee_leave_applications WHERE employee_id = ? AND status = 'Submitted'
            """, (employee_id,)).fetchall()

            pending_regularizations = conn.execute("""
                SELECT * FROM employee_attendance_regularizations WHERE employee_id = ? AND status = 'Requested'
            """, (employee_id,)).fetchall()

            # Upcoming week schedule
            next_week = (date.today() + timedelta(days=7)).isoformat()
            upcoming_schedule = conn.execute("""
                SELECT ra.*, es.shift_name, es.start_time, es.end_time
                FROM employee_roster_assignments ra
                JOIN employee_shifts es ON ra.shift_id = es.id
                WHERE ra.employee_id = ? AND ra.duty_date BETWEEN ? AND ?
                ORDER BY ra.duty_date ASC
            """, (employee_id, today_str, next_week)).fetchall()

            return {
                "employee_id": employee_id,
                "employee_code": emp["employee_code"],
                "name": f"{emp['first_name']} {emp['last_name']}",
                "today_attendance": dict(today_att) if today_att else None,
                "today_assignment": dict(today_asgn) if today_asgn else None,
                "leave_balances": balances,
                "pending_leave_applications_count": len(pending_leaves),
                "pending_regularizations_count": len(pending_regularizations),
                "upcoming_schedule": [dict(s) for s in upcoming_schedule]
            }
        finally:
            conn.close()

    # =====================================================================
    # 9. Attendance Devices & Ingestion Layer
    # =====================================================================
    @classmethod
    def register_device(cls, data: DeviceRegisterRequest) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO attendance_devices (
                    device_code, device_name, device_type, ip_address, mac_address,
                    campus_id, hostel_id, location_description, operational_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.device_code, data.device_name, data.device_type, data.ip_address,
                data.mac_address, data.campus_id, data.hostel_id, data.location_description,
                data.operational_status
            ))
            dev_id = cursor.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM attendance_devices WHERE id = ?", (dev_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def list_devices(cls) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM attendance_devices ORDER BY id ASC").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def ingest_device_event(cls, data: DeviceEventIngestRequest) -> Dict[str, Any]:
        """
        Deduplicates biometric/terminal event and automatically routes to check_in or check_out.
        """
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            dev = conn.execute("SELECT * FROM attendance_devices WHERE device_code = ?", (data.device_code,)).fetchone()
            if not dev:
                raise ValueError(f"Device code {data.device_code} not recognized.")

            # Compute unique hash to prevent duplicate ingestion
            raw_str = f"{data.device_code}_{data.device_employee_code}_{data.event_timestamp}_{data.punch_type}"
            event_hash = hashlib.sha256(raw_str.encode("utf-8")).hexdigest()

            # Check if event already processed
            existing_event = conn.execute("SELECT * FROM attendance_device_events WHERE event_hash = ?", (event_hash,)).fetchone()
            if existing_event:
                return {
                    "event_id": existing_event["id"],
                    "status": "Ignored",
                    "message": "Duplicate event detected and safely skipped."
                }

            # Locate employee
            emp = conn.execute("""
                SELECT * FROM employee_profiles WHERE employee_code = ?
            """, (data.device_employee_code,)).fetchone()
            if not emp:
                # Log unmapped employee event
                cursor.execute("""
                    INSERT INTO attendance_device_events (
                        device_id, event_hash, device_employee_code, event_timestamp, punch_type,
                        raw_payload_json, processing_status, error_message
                    ) VALUES (?, ?, ?, ?, ?, ?, 'Failed', 'Employee code not found')
                """, (dev["id"], event_hash, data.device_employee_code, data.event_timestamp, data.punch_type, data.raw_payload_json))
                conn.commit()
                return {"status": "Failed", "error": "Employee code not found"}

            # Log device event as processed
            cursor.execute("""
                INSERT INTO attendance_device_events (
                    device_id, event_hash, device_employee_code, event_timestamp, punch_type,
                    raw_payload_json, processing_status
                ) VALUES (?, ?, ?, ?, ?, ?, 'Processed')
            """, (dev["id"], event_hash, data.device_employee_code, data.event_timestamp, data.punch_type, data.raw_payload_json))
            ev_id = cursor.lastrowid

            # Update device heartbeat
            cursor.execute("UPDATE attendance_devices SET last_heartbeat = CURRENT_TIMESTAMP WHERE id = ?", (dev["id"],))

            conn.commit()

            # Trigger check-in or check-out
            punch_res = None
            if data.punch_type == "Check_In":
                try:
                    punch_res = cls.check_in(CheckInRequest(
                        employee_id=emp["id"],
                        attendance_source="Biometric_Device",
                        device_id=dev["id"],
                        work_location=dev["location_description"],
                        hostel_id=dev["hostel_id"]
                    ))
                except Exception as e:
                    punch_res = {"status": "Error", "message": str(e)}
            elif data.punch_type == "Check_Out":
                try:
                    punch_res = cls.check_out(CheckOutRequest(
                        employee_id=emp["id"],
                        attendance_source="Biometric_Device",
                        device_id=dev["id"]
                    ))
                except Exception as e:
                    punch_res = {"status": "Error", "message": str(e)}

            return {
                "event_id": ev_id,
                "device_code": data.device_code,
                "employee_code": data.device_employee_code,
                "status": "Processed",
                "punch_result": punch_res
            }
        finally:
            conn.close()

    # =====================================================================
    # 10. Payroll Integration Preparation (Prompt 18 Interface)
    # =====================================================================
    @classmethod
    def generate_payroll_attendance_summary(cls, payroll_period: str, period_start: str, period_end: str) -> List[Dict[str, Any]]:
        """
        Aggregates attendance metrics per active employee for downstream Prompt 18 Payroll processing.
        """
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            employees = conn.execute("SELECT id, employee_code, first_name, last_name FROM employee_profiles WHERE employment_status = 'Active'").fetchall()
            summaries = []

            d_s = date.fromisoformat(period_start)
            d_e = date.fromisoformat(period_end)
            total_calendar_days = (d_e - d_s).days + 1

            for emp in employees:
                emp_id = emp["id"]
                # Count present, half days, absences, leaves
                att_stats = conn.execute("""
                    SELECT 
                        COUNT(CASE WHEN status = 'Present' THEN 1 END) AS present_days,
                        COUNT(CASE WHEN status = 'Half_Day' THEN 1 END) AS half_days,
                        COUNT(CASE WHEN status = 'Absent' THEN 1 END) AS absent_days,
                        COUNT(CASE WHEN status = 'On_Leave' THEN 1 END) AS leave_days,
                        COUNT(CASE WHEN status = 'Weekly_Off' THEN 1 END) AS weekly_off_days,
                        COUNT(CASE WHEN status = 'Holiday' THEN 1 END) AS holiday_days,
                        COUNT(CASE WHEN late_arrival_minutes > 0 THEN 1 END) AS late_arrivals,
                        COUNT(CASE WHEN early_departure_minutes > 0 THEN 1 END) AS early_departures,
                        coalesce(SUM(overtime_minutes), 0) AS total_ot_minutes
                    FROM employee_attendance
                    WHERE employee_id = ? AND attendance_date BETWEEN ? AND ?
                """, (emp_id, period_start, period_end)).fetchone()

                present_days = float(att_stats["present_days"] or 0)
                half_days = float(att_stats["half_days"] or 0)
                absent_days = float(att_stats["absent_days"] or 0)
                leave_days = float(att_stats["leave_days"] or 0)
                weekly_offs = float(att_stats["weekly_off_days"] or 0)
                holidays = float(att_stats["holiday_days"] or 0)
                ot_hours = round(float(att_stats["total_ot_minutes"] or 0) / 60.0, 2)
                late_count = int(att_stats["late_arrivals"] or 0)
                early_count = int(att_stats["early_departures"] or 0)

                # Total payable days = present + (half_days * 0.5) + leave_days + weekly_offs + holidays
                payable_days = present_days + (half_days * 0.5) + leave_days + weekly_offs + holidays

                sum_ref = f"HMS-PRS-{payroll_period.replace('-', '')}-{emp_id:04d}"
                cursor.execute("""
                    INSERT OR REPLACE INTO workforce_payroll_summaries (
                        summary_reference, employee_id, payroll_period, period_start, period_end,
                        total_calendar_days, total_working_days, present_days, half_days, absent_days,
                        paid_leave_days, unpaid_leave_days, weekly_off_days, holiday_days,
                        approved_overtime_hours, late_arrivals_count, early_departures_count, payable_days
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sum_ref, emp_id, payroll_period, period_start, period_end,
                    total_calendar_days, total_calendar_days - int(weekly_offs),
                    present_days, half_days, absent_days, leave_days, 0.0,
                    weekly_offs, holidays, ot_hours, late_count, early_count, payable_days
                ))
                summaries.append({
                    "summary_reference": sum_ref,
                    "employee_id": emp_id,
                    "employee_code": emp["employee_code"],
                    "employee_name": f"{emp['first_name']} {emp['last_name']}",
                    "payroll_period": payroll_period,
                    "payable_days": payable_days,
                    "approved_overtime_hours": ot_hours,
                    "late_arrivals_count": late_count,
                    "early_departures_count": early_count
                })

            conn.commit()
            return summaries
        finally:
            conn.close()

    @classmethod
    def lock_payroll_attendance_summary(cls, payroll_period: str, locked_by_user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_iso = datetime.now().isoformat()
            cursor.execute("""
                UPDATE workforce_payroll_summaries
                SET is_locked = 1, locked_by_user_id = ?, locked_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE payroll_period = ?
            """, (locked_by_user_id, now_iso, payroll_period))
            count = cursor.rowcount
            conn.commit()
            return {
                "payroll_period": payroll_period,
                "locked": True,
                "records_locked": count,
                "locked_at": now_iso
            }
        finally:
            conn.close()
