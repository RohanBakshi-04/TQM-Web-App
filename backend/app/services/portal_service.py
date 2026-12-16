"""Service Layer for Module 4.11: Student & Parent/Guardian Self-Service Portals.
Provides business logic for student dashboards, profile self-service, attendance disputes,
room service requests, guardian registration & KYC verification, secure student-guardian linking,
granular access consent scopes, guardian inquiry tickets, multi-student dashboard switching,
and comprehensive audit logging.
"""

import sqlite3
import logging
import random
import time
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, status

from backend.app.models.portal_dto import (
    StudentPreferencesDTO,
    ProfileUpdateRequestCreateDTO,
    ProfileUpdateRequestReviewDTO,
    AttendanceDisputeCreateDTO,
    AttendanceDisputeReviewDTO,
    StudentServiceRequestCreateDTO,
    StudentServiceRequestReviewDTO,
    GuardianRegistrationDTO,
    GuardianVerificationSubmitDTO,
    GuardianVerificationReviewDTO,
    StudentGuardianLinkCreateDTO,
    GuardianAccessScopesUpdateDTO,
    RelationshipRevocationDTO,
    GuardianRequestCreateDTO,
    GuardianRequestResponseDTO,
    PortalNotificationPreferencesDTO,
)

logger = logging.getLogger("hms_app")


class PortalService:
    """Enterprise service orchestrator for student and parent/guardian self-service portals."""

    # -------------------------------------------------------------------------
    # Helper: Code Generators
    # -------------------------------------------------------------------------
    @staticmethod
    def _gen_code(prefix: str) -> str:
        ts = int(time.time())
        rand = random.randint(1000, 9999)
        return f"{prefix}-{ts}-{rand}"

    # -------------------------------------------------------------------------
    # Audit & Security Logging
    # -------------------------------------------------------------------------
    @staticmethod
    def log_portal_access(
        conn: sqlite3.Connection,
        user_id: int,
        role: str,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        student_id: Optional[int] = None,
        status: str = "Success",
        ip_address: str = "127.0.0.1",
        user_agent: Optional[str] = None,
        details: Optional[str] = None
    ) -> None:
        try:
            cursor = conn.cursor()
            log_code = f"LOG-{int(time.time()*1000)}-{random.randint(100, 999)}"
            cursor.execute("""
                INSERT INTO portal_access_logs (
                    log_code, user_id, role, action, resource_type, resource_id,
                    student_id, status, ip_address, user_agent, details
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (log_code, user_id, role, action, resource_type, resource_id, student_id, status, ip_address, user_agent, details))
            conn.commit()
        except Exception as e:
            logger.warning(f"Could not record portal access log: {e}")

    # =========================================================================
    # 1. Student Portal Services
    # =========================================================================

    @classmethod
    def get_student_dashboard(cls, conn: sqlite3.Connection, student_id: int) -> Dict[str, Any]:
        """Aggregate comprehensive real-time telemetry for the authenticated student dashboard."""
        cursor = conn.cursor()

        # 1. Student Profile
        cursor.execute("""
            SELECT s.id, s.student_id, s.first_name, s.last_name, s.email, s.phone,
                   s.date_of_birth, s.gender, s.blood_group, s.branch, s.academic_year,
                   s.semester, s.status, s.admission_date, s.address, s.current_address,
                   s.institution_id, s.campus_id
            FROM students s
            WHERE s.id = ?;
        """, (student_id,))
        stu_row = cursor.fetchone()
        if not stu_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Student record with ID {student_id} not found."
            )

        student_info = {
            "id": stu_row[0],
            "student_id": stu_row[1],
            "first_name": stu_row[2],
            "last_name": stu_row[3],
            "full_name": f"{stu_row[2]} {stu_row[3]}",
            "email": stu_row[4],
            "phone": stu_row[5],
            "date_of_birth": stu_row[6],
            "gender": stu_row[7],
            "blood_group": stu_row[8],
            "branch": stu_row[9],
            "academic_year": stu_row[10],
            "semester": stu_row[11],
            "status": stu_row[12],
            "admission_date": stu_row[13],
            "address": stu_row[14],
            "current_address": stu_row[15] or stu_row[14],
            "institution_id": stu_row[16],
            "campus_id": stu_row[17],
        }

        # 2. Room & Bed Allocation
        cursor.execute("""
            SELECT a.id, a.room_id, a.bed_id, a.start_date, a.allocation_status,
                   r.room_number, fl.floor_number, r.room_type,
                   b.bed_number,
                   h.name as hostel_name, h.hostel_type,
                   bld.name as building_name
            FROM room_allocations a
            JOIN rooms r ON a.room_id = r.id
            JOIN beds b ON a.bed_id = b.id
            LEFT JOIN floors fl ON r.floor_id = fl.id
            LEFT JOIN buildings bld ON fl.building_id = bld.id
            LEFT JOIN hostels h ON bld.hostel_id = h.id
            WHERE a.student_id = ? AND a.allocation_status = 'Active'
            ORDER BY a.id DESC LIMIT 1;
        """, (student_id,))
        alloc_row = cursor.fetchone()
        allocation_info = None
        roommates: List[Dict[str, Any]] = []

        if alloc_row:
            allocation_info = {
                "allocation_id": alloc_row[0],
                "room_id": alloc_row[1],
                "bed_id": alloc_row[2],
                "allocation_date": alloc_row[3],
                "status": alloc_row[4],
                "room_number": alloc_row[5],
                "floor_number": alloc_row[6],
                "room_type": alloc_row[7],
                "bed_number": alloc_row[8],
                "hostel_name": alloc_row[9],
                "hostel_type": alloc_row[10],
                "building_name": alloc_row[11]
            }

            # Fetch Roommates
            cursor.execute("""
                SELECT s.id, s.student_id, s.first_name, s.last_name, s.branch, b.bed_number
                FROM room_allocations a
                JOIN students s ON a.student_id = s.id
                JOIN beds b ON a.bed_id = b.id
                WHERE a.room_id = ? AND a.student_id != ? AND a.allocation_status = 'Active';
            """, (alloc_row[1], student_id))
            for rm in cursor.fetchall():
                roommates.append({
                    "id": rm[0],
                    "student_id": rm[1],
                    "name": f"{rm[2]} {rm[3]}",
                    "branch": rm[4],
                    "bed_number": rm[5]
                })

        # 3. Attendance Summary
        cursor.execute("""
            SELECT
                count(1) as total_days,
                sum(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present_days,
                sum(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent_days,
                sum(CASE WHEN status = 'On_Leave' OR status = 'Leave' THEN 1 ELSE 0 END) as leave_days
            FROM attendance
            WHERE student_id = ?;
        """, (student_id,))
        att_row = cursor.fetchone()
        total_att = att_row[0] or 0
        present_att = att_row[1] or 0
        absent_att = att_row[2] or 0
        leave_att = att_row[3] or 0
        att_pct = round((present_att / total_att * 100.0), 1) if total_att > 0 else 100.0

        attendance_summary = {
            "total_marked": total_att,
            "present_count": present_att,
            "absent_count": absent_att,
            "leave_count": leave_att,
            "attendance_percentage": att_pct
        }

        # Recent 5 Attendance Records
        cursor.execute("""
            SELECT id, date, status, session, remarks
            FROM attendance
            WHERE student_id = ?
            ORDER BY date DESC, id DESC LIMIT 5;
        """, (student_id,))
        recent_attendance = [
            {"id": r[0], "date": r[1], "status": r[2], "session": r[3], "remarks": r[4]}
            for r in cursor.fetchall()
        ]

        # 4. Pending Leave & Outpass Requests
        cursor.execute("""
            SELECT id, leave_type, start_date, end_date, reason, status, destination, created_at
            FROM leave_requests
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_leaves = [
            {
                "id": r[0], "leave_type": r[1], "start_date": r[2], "end_date": r[3],
                "reason": r[4], "status": r[5], "destination": r[6], "created_at": r[7]
            }
            for r in cursor.fetchall()
        ]

        cursor.execute("""
            SELECT id, outpass_number, status, expected_exit_time, expected_return_time, created_at
            FROM outpasses
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_outpasses = [
            {
                "id": r[0], "outpass_number": r[1], "status": r[2],
                "expected_exit_time": r[3], "expected_return_time": r[4], "created_at": r[5]
            }
            for r in cursor.fetchall()
        ]

        # 5. Fee Summary & Outstanding Dues (Integer Paise)
        cursor.execute("""
            SELECT
                count(1) as total_invoices,
                coalesce(sum(total_amount_paise), 0) as total_billed_paise,
                coalesce(sum(paid_amount_paise), 0) as total_paid_paise,
                coalesce(sum(total_amount_paise - paid_amount_paise), 0) as outstanding_dues_paise
            FROM invoices
            WHERE student_id = ? AND status != 'Cancelled';
        """, (student_id,))
        fee_row = cursor.fetchone()
        fee_summary = {
            "total_invoices": fee_row[0] or 0,
            "total_billed_paise": fee_row[1] or 0,
            "total_paid_paise": fee_row[2] or 0,
            "outstanding_dues_paise": fee_row[3] or 0,
            "total_billed_inr": (fee_row[1] or 0) / 100.0,
            "total_paid_inr": (fee_row[2] or 0) / 100.0,
            "outstanding_dues_inr": (fee_row[3] or 0) / 100.0,
        }

        # Recent Invoices
        cursor.execute("""
            SELECT id, invoice_number, issue_date, due_date, total_amount_paise, paid_amount_paise, status
            FROM invoices
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_invoices = [
            {
                "id": r[0], "invoice_number": r[1], "issue_date": r[2], "due_date": r[3],
                "total_amount_paise": r[4], "paid_amount_paise": r[5], "status": r[6],
                "due_paise": r[4] - r[5]
            }
            for r in cursor.fetchall()
        ]

        # 6. Today's Mess Menu
        cursor.execute("""
            SELECT id, meal_type, title, items, start_time, end_time, status
            FROM mess_menus
            WHERE menu_date = CURRENT_DATE
            ORDER BY id ASC;
        """)
        today_mess = [
            {
                "id": r[0], "meal_type": r[1], "title": r[2], "items": r[3],
                "start_time": r[4], "end_time": r[5], "status": r[6]
            }
            for r in cursor.fetchall()
        ]

        # 7. Active Laundry Orders
        cursor.execute("""
            SELECT id, order_number, status, total_items_count, qr_identifier, submitted_at, expected_completion_date
            FROM laundry_orders
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_laundry = [
            {
                "id": r[0], "order_number": r[1], "status": r[2], "items_count": r[3],
                "qr_identifier": r[4], "submitted_at": r[5], "expected_completion": r[6]
            }
            for r in cursor.fetchall()
        ]

        # 8. Transport Allocation
        cursor.execute("""
            SELECT tsa.id, tsa.allocation_code, tsa.pass_number, tsa.allocation_status,
                   ts.service_name, tr.route_name, tr.route_code,
                   tsp.stop_name as pickup_stop
            FROM transport_student_allocations tsa
            JOIN transport_services ts ON tsa.service_id = ts.id
            JOIN transport_fleet_routes tr ON tsa.route_id = tr.id
            LEFT JOIN transport_route_stops tsp ON tsa.pickup_stop_id = tsp.id
            WHERE tsa.student_id = ? AND tsa.allocation_status = 'Active'
            ORDER BY tsa.id DESC LIMIT 1;
        """, (student_id,))
        trans_row = cursor.fetchone()
        transport_info = None
        if trans_row:
            transport_info = {
                "allocation_id": trans_row[0],
                "allocation_code": trans_row[1],
                "pass_number": trans_row[2],
                "status": trans_row[3],
                "service_name": trans_row[4],
                "route_name": trans_row[5],
                "route_code": trans_row[6],
                "pickup_stop": trans_row[7]
            }

        # 9. Maintenance / Housekeeping Complaints
        cursor.execute("""
            SELECT id, complaint_id, category, title, severity, status, created_at, resolved_at
            FROM complaints
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_complaints = [
            {
                "id": r[0], "complaint_id": r[1], "category": r[2], "title": r[3],
                "severity": r[4], "status": r[5], "created_at": r[6], "resolved_at": r[7]
            }
            for r in cursor.fetchall()
        ]

        # 10. Student Service Requests
        cursor.execute("""
            SELECT id, request_code, request_type, subject, priority, status, created_at
            FROM portal_student_service_requests
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_service_requests = [
            {
                "id": r[0], "request_code": r[1], "request_type": r[2],
                "subject": r[3], "priority": r[4], "status": r[5], "created_at": r[6]
            }
            for r in cursor.fetchall()
        ]

        # 11. Profile Update Requests
        cursor.execute("""
            SELECT id, request_code, field_name, old_value, new_value, status, created_at
            FROM portal_student_profile_update_requests
            WHERE student_id = ?
            ORDER BY id DESC LIMIT 5;
        """, (student_id,))
        recent_profile_requests = [
            {
                "id": r[0], "request_code": r[1], "field_name": r[2],
                "old_value": r[3], "new_value": r[4], "status": r[5], "created_at": r[6]
            }
            for r in cursor.fetchall()
        ]

        # 12. Institutional Announcements
        cursor.execute("""
            SELECT id, title, content, category, priority, published_at
            FROM announcements
            WHERE is_active = 1
            ORDER BY id DESC LIMIT 5;
        """)
        announcements = [
            {
                "id": r[0], "title": r[1], "content": r[2],
                "category": r[3], "priority": r[4], "published_at": r[5]
            }
            for r in cursor.fetchall()
        ]

        return {
            "student": student_info,
            "allocation": allocation_info,
            "roommates": roommates,
            "attendance_summary": attendance_summary,
            "recent_attendance": recent_attendance,
            "leaves": recent_leaves,
            "outpasses": recent_outpasses,
            "fee_summary": fee_summary,
            "recent_invoices": recent_invoices,
            "mess_menu": today_mess,
            "laundry_orders": recent_laundry,
            "transport": transport_info,
            "complaints": recent_complaints,
            "service_requests": recent_service_requests,
            "profile_update_requests": recent_profile_requests,
            "announcements": announcements
        }

    # -------------------------------------------------------------------------
    # Profile & Preferences Self-Service
    # -------------------------------------------------------------------------
    @classmethod
    def get_student_preferences(cls, conn: sqlite3.Connection, student_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT theme, dashboard_layout, preferred_language
            FROM portal_student_preferences
            WHERE student_id = ?;
        """, (student_id,))
        row = cursor.fetchone()
        if not row:
            return {"theme": "system", "dashboard_layout": "standard", "preferred_language": "en"}
        return {"theme": row[0], "dashboard_layout": row[1], "preferred_language": row[2]}

    @classmethod
    def update_student_preferences(cls, conn: sqlite3.Connection, student_id: int, dto: StudentPreferencesDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO portal_student_preferences (student_id, theme, dashboard_layout, preferred_language, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(student_id) DO UPDATE SET
                theme = excluded.theme,
                dashboard_layout = excluded.dashboard_layout,
                preferred_language = excluded.preferred_language,
                updated_at = CURRENT_TIMESTAMP;
        """, (student_id, dto.theme, dto.dashboard_layout, dto.preferred_language))
        conn.commit()
        return {"status": "success", "preferences": dto.model_dump()}

    @classmethod
    def create_profile_update_request(cls, conn: sqlite3.Connection, student_id: int, dto: ProfileUpdateRequestCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        # Fetch old value from student master table
        cursor.execute(f"SELECT {dto.field_name} FROM students WHERE id = ?;", (student_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student not found.")
        old_val = str(row[0]) if row[0] is not None else ""

        req_code = cls._gen_code("SPUR")
        cursor.execute("""
            INSERT INTO portal_student_profile_update_requests (
                request_code, student_id, field_name, old_value, new_value, reason, supporting_document_url, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending');
        """, (req_code, student_id, dto.field_name, old_val, dto.new_value, dto.reason, dto.supporting_document_url))
        req_id = cursor.lastrowid
        conn.commit()
        return {
            "id": req_id,
            "request_code": req_code,
            "student_id": student_id,
            "field_name": dto.field_name,
            "old_value": old_val,
            "new_value": dto.new_value,
            "status": "Pending"
        }

    @classmethod
    def review_profile_update_request(cls, conn: sqlite3.Connection, request_id: int, reviewer_id: int, dto: ProfileUpdateRequestReviewDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, student_id, field_name, new_value, status
            FROM portal_student_profile_update_requests
            WHERE id = ?;
        """, (request_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Profile update request not found.")
        if row[4] != "Pending":
            raise HTTPException(status_code=400, detail=f"Request is already resolved with status: {row[4]}")

        student_id, field_name, new_val = row[1], row[2], row[3]

        if dto.action == "Approved":
            # Apply to master student record
            cursor.execute(f"UPDATE students SET {field_name} = ? WHERE id = ?;", (new_val, student_id))

        cursor.execute("""
            UPDATE portal_student_profile_update_requests
            SET status = ?, reviewed_by = ?, reviewed_at = CURRENT_TIMESTAMP, review_notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (dto.action, reviewer_id, dto.review_notes, request_id))
        conn.commit()
        return {"id": request_id, "status": dto.action, "review_notes": dto.review_notes}

    # -------------------------------------------------------------------------
    # Attendance Disputes
    # -------------------------------------------------------------------------
    @classmethod
    def create_attendance_dispute(cls, conn: sqlite3.Connection, student_id: int, dto: AttendanceDisputeCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        dispute_code = cls._gen_code("SAD")
        cursor.execute("""
            INSERT INTO portal_student_attendance_disputes (
                dispute_code, student_id, attendance_id, attendance_date, recorded_status, claimed_status,
                reason, supporting_document_url, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending');
        """, (dispute_code, student_id, dto.attendance_id, dto.attendance_date, dto.recorded_status, dto.claimed_status, dto.reason, dto.supporting_document_url))
        dispute_id = cursor.lastrowid
        conn.commit()
        return {
            "id": dispute_id,
            "dispute_code": dispute_code,
            "student_id": student_id,
            "attendance_date": dto.attendance_date,
            "claimed_status": dto.claimed_status,
            "status": "Pending"
        }

    @classmethod
    def review_attendance_dispute(cls, conn: sqlite3.Connection, dispute_id: int, reviewer_id: int, dto: AttendanceDisputeReviewDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, student_id, attendance_id, claimed_status, status
            FROM portal_student_attendance_disputes
            WHERE id = ?;
        """, (dispute_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Attendance dispute record not found.")

        student_id, att_id, claimed_status = row[1], row[2], row[3]

        if dto.action == "Approved" and att_id:
            cursor.execute("""
                UPDATE attendance
                SET status = ?, remarks = coalesce(remarks, '') || ' [Dispute resolved]'
                WHERE id = ? AND student_id = ?;
            """, (claimed_status, att_id, student_id))

        cursor.execute("""
            UPDATE portal_student_attendance_disputes
            SET status = ?, reviewed_by = ?, reviewed_at = CURRENT_TIMESTAMP, resolution_remarks = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (dto.action, reviewer_id, dto.resolution_remarks, dispute_id))
        conn.commit()
        return {"id": dispute_id, "status": dto.action, "resolution_remarks": dto.resolution_remarks}

    # -------------------------------------------------------------------------
    # Student Service Requests (Room change, mess, general)
    # -------------------------------------------------------------------------
    @classmethod
    def create_student_service_request(cls, conn: sqlite3.Connection, student_id: int, dto: StudentServiceRequestCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        req_code = cls._gen_code("SSR")
        cursor.execute("""
            INSERT INTO portal_student_service_requests (
                request_code, student_id, request_type, category, subject, description, priority, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted');
        """, (req_code, student_id, dto.request_type, dto.category, dto.subject, dto.description, dto.priority))
        req_id = cursor.lastrowid
        conn.commit()
        return {
            "id": req_id,
            "request_code": req_code,
            "student_id": student_id,
            "request_type": dto.request_type,
            "subject": dto.subject,
            "status": "Submitted"
        }

    @classmethod
    def review_student_service_request(cls, conn: sqlite3.Connection, request_id: int, reviewer_id: int, dto: StudentServiceRequestReviewDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM portal_student_service_requests WHERE id = ?;", (request_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Student service request not found.")

        resolved_at = "CURRENT_TIMESTAMP" if dto.status in ("Resolved", "Rejected") else "NULL"
        cursor.execute(f"""
            UPDATE portal_student_service_requests
            SET status = ?, resolution_notes = ?, assigned_department = COALESCE(?, assigned_department),
                assigned_to = COALESCE(?, assigned_to), resolved_at = {resolved_at}, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (dto.status, dto.resolution_notes, dto.assigned_department, dto.assigned_to, request_id))
        conn.commit()
        return {"id": request_id, "status": dto.status, "notes": dto.resolution_notes}

    # =========================================================================
    # 2. Parent/Guardian Registration, KYC & Linking Services
    # =========================================================================

    @classmethod
    def register_guardian(cls, conn: sqlite3.Connection, guardian_user_id: int, dto: GuardianRegistrationDTO) -> Dict[str, Any]:
        """Register guardian account details and link with initial ward under Pending_Verification."""
        cursor = conn.cursor()

        # Find ward student record
        ward_id_raw = dto.ward_identifier.strip()
        cursor.execute("""
            SELECT id, first_name, last_name, student_id
            FROM students
            WHERE id = ? OR UPPER(TRIM(student_id)) = UPPER(?) OR UPPER(TRIM(email)) = UPPER(?);
        """, (ward_id_raw if ward_id_raw.isdigit() else -1, ward_id_raw, ward_id_raw))
        ward_row = cursor.fetchone()
        if not ward_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Specified ward '{dto.ward_identifier}' does not match any enrolled student record."
            )
        target_student_id = ward_row[0]

        # Upsert guardian_accounts
        cursor.execute("""
            INSERT INTO guardian_accounts (
                user_id, full_name, relationship_to_ward, phone, email, occupation, residential_address, account_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending_Verification')
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                relationship_to_ward = excluded.relationship_to_ward,
                phone = excluded.phone,
                email = excluded.email,
                occupation = excluded.occupation,
                residential_address = excluded.residential_address,
                updated_at = CURRENT_TIMESTAMP;
        """, (guardian_user_id, dto.full_name, dto.relationship_to_ward, dto.phone, dto.email, dto.occupation, dto.residential_address))

        # Check existing relationship
        cursor.execute("""
            SELECT id, status FROM student_guardian_relationships
            WHERE student_id = ? AND guardian_user_id = ?;
        """, (target_student_id, guardian_user_id))
        rel_row = cursor.fetchone()

        if not rel_row:
            rel_code = cls._gen_code("SGR")
            cursor.execute("""
                INSERT INTO student_guardian_relationships (
                    relationship_code, student_id, guardian_user_id, relationship_type, is_primary, is_emergency_contact, status, student_consent_granted
                ) VALUES (?, ?, ?, ?, 1, 1, 'Pending_Verification', 1);
            """, (rel_code, target_student_id, guardian_user_id, dto.relationship_to_ward))
            rel_id = cursor.lastrowid

            # Create default access scopes
            cursor.execute("""
                INSERT INTO guardian_access_scopes (
                    relationship_id, scope_basic_profile, scope_hostel_room, scope_attendance, scope_fee_finances,
                    scope_leave_outpass, scope_transport, scope_announcements, scope_documents, scope_medical_summary
                ) VALUES (?, 1, 1, 1, 1, 1, 1, 1, 1, 0);
            """, (rel_id,))
        else:
            rel_id = rel_row[0]

        conn.commit()
        return {
            "status": "Pending_Verification",
            "relationship_id": rel_id,
            "student_id": target_student_id,
            "ward_name": f"{ward_row[1]} {ward_row[2]}"
        }

    @classmethod
    def submit_guardian_verification(cls, conn: sqlite3.Connection, guardian_user_id: int, dto: GuardianVerificationSubmitDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        v_code = cls._gen_code("GVR")
        cursor.execute("""
            INSERT INTO guardian_verifications (
                verification_code, guardian_user_id, government_id_type, id_document_masked,
                document_proof_url, verification_status
            ) VALUES (?, ?, ?, ?, ?, 'Pending');
        """, (v_code, guardian_user_id, dto.government_id_type, dto.id_document_masked, dto.document_proof_url))
        v_id = cursor.lastrowid
        conn.commit()
        return {
            "id": v_id,
            "verification_code": v_code,
            "guardian_user_id": guardian_user_id,
            "government_id_type": dto.government_id_type,
            "status": "Pending"
        }

    @classmethod
    def review_guardian_verification(cls, conn: sqlite3.Connection, verification_id: int, reviewer_id: int, dto: GuardianVerificationReviewDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT id, guardian_user_id, verification_status FROM guardian_verifications WHERE id = ?;", (verification_id,))
        v_row = cursor.fetchone()
        if not v_row:
            raise HTTPException(status_code=404, detail="Guardian verification record not found.")

        guardian_user_id = v_row[1]

        cursor.execute("""
            UPDATE guardian_verifications
            SET verification_status = ?, verified_by = ?, verified_at = CURRENT_TIMESTAMP, rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (dto.action, reviewer_id, dto.rejection_reason, verification_id))

        if dto.action == "Verified":
            # Activate guardian account
            cursor.execute("""
                UPDATE guardian_accounts
                SET account_status = 'Active', verified_by = ?, verified_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?;
            """, (reviewer_id, guardian_user_id))

            # Activate student relationships
            cursor.execute("""
                UPDATE student_guardian_relationships
                SET status = 'Active', approved_by = ?, approved_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE guardian_user_id = ? AND status = 'Pending_Verification';
            """, (reviewer_id, guardian_user_id))

            # Keep parent_student_links in sync for backward compatibility
            cursor.execute("""
                INSERT OR IGNORE INTO parent_student_links (parent_user_id, student_id, relationship, status, approved_by, verified_at)
                SELECT guardian_user_id, student_id, relationship_type, 'Active', ?, CURRENT_TIMESTAMP
                FROM student_guardian_relationships
                WHERE guardian_user_id = ?;
            """, (reviewer_id, guardian_user_id))

        conn.commit()
        return {"id": verification_id, "guardian_user_id": guardian_user_id, "status": dto.action}

    @classmethod
    def link_student_guardian(cls, conn: sqlite3.Connection, admin_id: int, dto: StudentGuardianLinkCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        # Verify student exists
        cursor.execute("SELECT id FROM students WHERE id = ?;", (dto.student_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Student record not found.")

        # Verify guardian user exists
        cursor.execute("SELECT id FROM users WHERE id = ?;", (dto.guardian_user_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Guardian user record not found.")

        rel_code = cls._gen_code("SGR")
        cursor.execute("""
            INSERT INTO student_guardian_relationships (
                relationship_code, student_id, guardian_user_id, relationship_type,
                is_primary, is_emergency_contact, status, student_consent_granted,
                approved_by, approved_at, valid_until
            ) VALUES (?, ?, ?, ?, ?, ?, 'Active', 1, ?, CURRENT_TIMESTAMP, ?)
            ON CONFLICT(student_id, guardian_user_id) DO UPDATE SET
                relationship_type = excluded.relationship_type,
                status = 'Active',
                approved_by = excluded.approved_by,
                approved_at = CURRENT_TIMESTAMP,
                valid_until = excluded.valid_until,
                updated_at = CURRENT_TIMESTAMP;
        """, (rel_code, dto.student_id, dto.guardian_user_id, dto.relationship_type, int(dto.is_primary), int(dto.is_emergency_contact), admin_id, dto.valid_until))

        cursor.execute("SELECT id FROM student_guardian_relationships WHERE student_id = ? AND guardian_user_id = ?;", (dto.student_id, dto.guardian_user_id))
        rel_id = cursor.fetchone()[0]

        # Upsert scopes
        cursor.execute("""
            INSERT INTO guardian_access_scopes (
                relationship_id, scope_basic_profile, scope_hostel_room, scope_attendance, scope_fee_finances,
                scope_leave_outpass, scope_transport, scope_announcements, scope_documents, scope_medical_summary
            ) VALUES (?, 1, 1, 1, 1, 1, 1, 1, 1, 0)
            ON CONFLICT(relationship_id) DO NOTHING;
        """, (rel_id,))

        # Sync parent_student_links
        cursor.execute("""
            INSERT OR REPLACE INTO parent_student_links (parent_user_id, student_id, relationship, status, approved_by, verified_at)
            VALUES (?, ?, ?, 'Active', ?, CURRENT_TIMESTAMP);
        """, (dto.guardian_user_id, dto.student_id, dto.relationship_type, admin_id))

        conn.commit()
        return {"relationship_id": rel_id, "student_id": dto.student_id, "guardian_user_id": dto.guardian_user_id, "status": "Active"}

    @classmethod
    def revoke_student_guardian_link(cls, conn: sqlite3.Connection, relationship_id: int, actor_id: int, dto: RelationshipRevocationDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, student_id, guardian_user_id, status
            FROM student_guardian_relationships
            WHERE id = ?;
        """, (relationship_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student-guardian relationship not found.")

        student_id, guardian_user_id = row[1], row[2]

        cursor.execute("""
            UPDATE student_guardian_relationships
            SET status = 'Revoked', revoked_by = ?, revocation_reason = ?, revoked_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (actor_id, dto.reason, relationship_id))

        # Sync parent_student_links
        cursor.execute("""
            UPDATE parent_student_links
            SET status = 'Inactive', updated_at = CURRENT_TIMESTAMP
            WHERE parent_user_id = ? AND student_id = ?;
        """, (guardian_user_id, student_id))

        conn.commit()
        return {"relationship_id": relationship_id, "status": "Revoked", "reason": dto.reason}

    @classmethod
    def update_guardian_access_scopes(cls, conn: sqlite3.Connection, relationship_id: int, admin_id: int, dto: GuardianAccessScopesUpdateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM guardian_access_scopes WHERE relationship_id = ?;", (relationship_id,))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO guardian_access_scopes (relationship_id) VALUES (?);", (relationship_id,))

        updates = []
        params = []
        for field, val in dto.model_dump(exclude_unset=True).items():
            if val is not None:
                updates.append(f"{field} = ?")
                params.append(1 if val else 0)

        if updates:
            updates.append("last_updated_by = ?")
            params.append(admin_id)
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(relationship_id)
            sql = f"UPDATE guardian_access_scopes SET {', '.join(updates)} WHERE relationship_id = ?;"
            cursor.execute(sql, tuple(params))
            conn.commit()

        cursor.execute("""
            SELECT scope_basic_profile, scope_hostel_room, scope_attendance, scope_fee_finances,
                   scope_leave_outpass, scope_transport, scope_announcements, scope_documents, scope_medical_summary
            FROM guardian_access_scopes
            WHERE relationship_id = ?;
        """, (relationship_id,))
        r = cursor.fetchone()
        return {
            "relationship_id": relationship_id,
            "scopes": {
                "basic_profile": bool(r[0]),
                "hostel_room": bool(r[1]),
                "attendance": bool(r[2]),
                "fee_finances": bool(r[3]),
                "leave_outpass": bool(r[4]),
                "transport": bool(r[5]),
                "announcements": bool(r[6]),
                "documents": bool(r[7]),
                "medical_summary": bool(r[8]),
            }
        }

    # =========================================================================
    # 3. Parent/Guardian Dashboard & Scope-Gated Telemetry
    # =========================================================================

    @classmethod
    def get_guardian_dashboard(cls, conn: sqlite3.Connection, guardian_user_id: int, selected_student_id: Optional[int] = None) -> Dict[str, Any]:
        """Guardian dashboard with multi-student support and strict scope filtering."""
        cursor = conn.cursor()

        # 1. Fetch all active authorized linked students for this guardian
        cursor.execute("""
            SELECT sgr.id as rel_id, sgr.student_id, sgr.relationship_type, sgr.is_primary,
                   s.first_name, s.last_name, s.student_id as roll_no, s.branch, s.academic_year,
                   sgr.status as rel_status,
                   gas.scope_basic_profile, gas.scope_hostel_room, gas.scope_attendance,
                   gas.scope_fee_finances, gas.scope_leave_outpass, gas.scope_transport,
                   gas.scope_announcements, gas.scope_documents, gas.scope_medical_summary
            FROM student_guardian_relationships sgr
            JOIN students s ON sgr.student_id = s.id
            LEFT JOIN guardian_access_scopes gas ON sgr.id = gas.relationship_id
            WHERE sgr.guardian_user_id = ? AND sgr.status = 'Active';
        """, (guardian_user_id,))
        rows = cursor.fetchall()

        if not rows:
            # Check if guardian has any pending relationships
            cursor.execute("""
                SELECT count(1) FROM student_guardian_relationships
                WHERE guardian_user_id = ? AND status = 'Pending_Verification';
            """, (guardian_user_id,))
            pending_count = cursor.fetchone()[0] or 0
            return {
                "linked_students": [],
                "selected_student_id": None,
                "account_status": "Pending_Verification" if pending_count > 0 else "Unlinked",
                "message": "No active linked student relationships found. Account verification is pending." if pending_count > 0 else "No linked wards found."
            }

        linked_students = []
        rel_map = {}
        for r in rows:
            st_data = {
                "relationship_id": r[0],
                "student_id": r[1],
                "relationship_type": r[2],
                "is_primary": bool(r[3]),
                "full_name": f"{r[4]} {r[5]}",
                "roll_number": r[6],
                "branch": r[7],
                "academic_year": r[8],
                "relationship_status": r[9],
                "scopes": {
                    "basic_profile": bool(r[10] if r[10] is not None else 1),
                    "hostel_room": bool(r[11] if r[11] is not None else 1),
                    "attendance": bool(r[12] if r[12] is not None else 1),
                    "fee_finances": bool(r[13] if r[13] is not None else 1),
                    "leave_outpass": bool(r[14] if r[14] is not None else 1),
                    "transport": bool(r[15] if r[15] is not None else 1),
                    "announcements": bool(r[16] if r[16] is not None else 1),
                    "documents": bool(r[17] if r[17] is not None else 1),
                    "medical_summary": bool(r[18] if r[18] is not None else 0),
                }
            }
            linked_students.append(st_data)
            rel_map[r[1]] = st_data

        # Determine target student
        target_id = selected_student_id
        if target_id is None or target_id not in rel_map:
            target_id = linked_students[0]["student_id"]

        active_ward = rel_map[target_id]
        scopes = active_ward["scopes"]

        # Scope-gated telemetry compilation
        ward_telemetry: Dict[str, Any] = {
            "student_id": target_id,
            "relationship_id": active_ward["relationship_id"],
            "scopes": scopes
        }

        # 1. Basic Profile (if permitted)
        if scopes["basic_profile"]:
            cursor.execute("""
                SELECT s.id, s.student_id, s.first_name, s.last_name, s.email, s.phone,
                       s.date_of_birth, s.gender, s.blood_group, s.branch, s.academic_year,
                       s.semester, s.status, s.admission_date
                FROM students s WHERE s.id = ?;
            """, (target_id,))
            stu = cursor.fetchone()
            ward_telemetry["basic_profile"] = {
                "id": stu[0], "roll_number": stu[1], "name": f"{stu[2]} {stu[3]}",
                "email": stu[4], "phone": stu[5], "dob": stu[6], "gender": stu[7],
                "blood_group": stu[8], "branch": stu[9], "academic_year": stu[10],
                "semester": stu[11], "status": stu[12]
            }
        else:
            ward_telemetry["basic_profile"] = {"name": active_ward["full_name"], "scope_restricted": True}

        # 2. Hostel & Room Allocation (if permitted)
        if scopes["hostel_room"]:
            cursor.execute("""
                SELECT h.name as hostel_name, bld.name as building_name,
                       r.room_number, fl.floor_number, b.bed_number, a.allocation_status
                FROM room_allocations a
                JOIN rooms r ON a.room_id = r.id
                JOIN beds b ON a.bed_id = b.id
                LEFT JOIN floors fl ON r.floor_id = fl.id
                LEFT JOIN buildings bld ON fl.building_id = bld.id
                LEFT JOIN hostels h ON bld.hostel_id = h.id
                WHERE a.student_id = ? AND a.allocation_status = 'Active';
            """, (target_id,))
            alloc = cursor.fetchone()
            ward_telemetry["hostel_room"] = {
                "hostel_name": alloc[0] if alloc else "Not Allocated",
                "building_name": alloc[1] if alloc else "",
                "room_number": alloc[2] if alloc else "",
                "floor_number": alloc[3] if alloc else "",
                "bed_number": alloc[4] if alloc else "",
                "status": alloc[5] if alloc else "Inactive"
            } if alloc else None
        else:
            ward_telemetry["hostel_room"] = {"scope_restricted": True}

        # 3. Attendance Summary (if permitted)
        if scopes["attendance"]:
            cursor.execute("""
                SELECT
                    count(1) as total,
                    sum(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present,
                    sum(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent,
                    sum(CASE WHEN status IN ('On_Leave', 'Leave') THEN 1 ELSE 0 END) as leave
                FROM attendance WHERE student_id = ?;
            """, (target_id,))
            att = cursor.fetchone()
            tot = att[0] or 0
            prs = att[1] or 0
            ward_telemetry["attendance"] = {
                "total_days": tot,
                "present_days": prs,
                "absent_days": att[2] or 0,
                "leave_days": att[3] or 0,
                "percentage": round(prs / tot * 100.0, 1) if tot > 0 else 100.0
            }
        else:
            ward_telemetry["attendance"] = {"scope_restricted": True}

        # 4. Fee & Financials Summary (if permitted)
        if scopes["fee_finances"]:
            cursor.execute("""
                SELECT
                    count(1),
                    coalesce(sum(total_amount_paise), 0),
                    coalesce(sum(paid_amount_paise), 0),
                    coalesce(sum(total_amount_paise - paid_amount_paise), 0)
                FROM invoices WHERE student_id = ? AND status != 'Cancelled';
            """, (target_id,))
            fin = cursor.fetchone()
            ward_telemetry["finance"] = {
                "total_invoices": fin[0] or 0,
                "total_billed_paise": fin[1] or 0,
                "total_paid_paise": fin[2] or 0,
                "outstanding_dues_paise": fin[3] or 0,
                "outstanding_dues_inr": (fin[3] or 0) / 100.0
            }
        else:
            ward_telemetry["finance"] = {"scope_restricted": True}

        # 5. Leave & Outpasses (if permitted)
        if scopes["leave_outpass"]:
            cursor.execute("""
                SELECT id, leave_type, start_date, end_date, destination, status
                FROM leave_requests WHERE student_id = ?
                ORDER BY id DESC LIMIT 5;
            """, (target_id,))
            ward_telemetry["leaves"] = [
                {"id": r[0], "type": r[1], "start": r[2], "end": r[3], "dest": r[4], "status": r[5]}
                for r in cursor.fetchall()
            ]
        else:
            ward_telemetry["leaves"] = {"scope_restricted": True}

        # 6. Transport Info (if permitted)
        if scopes["transport"]:
            cursor.execute("""
                SELECT tsa.allocation_code, ts.service_name, tr.route_name, tsp.stop_name
                FROM transport_student_allocations tsa
                JOIN transport_services ts ON tsa.service_id = ts.id
                JOIN transport_fleet_routes tr ON tsa.route_id = tr.id
                LEFT JOIN transport_route_stops tsp ON tsa.pickup_stop_id = tsp.id
                WHERE tsa.student_id = ? AND tsa.allocation_status = 'Active';
            """, (target_id,))
            tr_row = cursor.fetchone()
            ward_telemetry["transport"] = {
                "service": tr_row[1], "route": tr_row[2], "stop": tr_row[3]
            } if tr_row else None
        else:
            ward_telemetry["transport"] = {"scope_restricted": True}

        # 7. Announcements (if permitted)
        if scopes["announcements"]:
            cursor.execute("""
                SELECT id, title, content, published_at FROM announcements
                WHERE is_active = 1 ORDER BY id DESC LIMIT 5;
            """)
            ward_telemetry["announcements"] = [
                {"id": r[0], "title": r[1], "content": r[2], "published_at": r[3]}
                for r in cursor.fetchall()
            ]
        else:
            ward_telemetry["announcements"] = {"scope_restricted": True}

        # 8. Documents (if permitted)
        if scopes["documents"]:
            cursor.execute("""
                SELECT id, title, document_type, verification_status FROM student_documents
                WHERE student_id = ?;
            """, (target_id,))
            ward_telemetry["documents"] = [
                {"id": r[0], "title": r[1], "type": r[2], "status": r[3]}
                for r in cursor.fetchall()
            ]
        else:
            ward_telemetry["documents"] = {"scope_restricted": True}

        # 9. Medical Summary (strictly hidden unless scope is explicitly 1)
        if scopes.get("medical_summary", False):
            cursor.execute("""
                SELECT visit_date, symptoms, diagnosis, doctor_notes FROM clinic_opd_visits
                WHERE student_id = ? ORDER BY id DESC LIMIT 3;
            """, (target_id,))
            ward_telemetry["medical"] = [
                {"date": r[0], "symptoms": r[1], "diagnosis": r[2], "notes": r[3]}
                for r in cursor.fetchall()
            ]
        else:
            ward_telemetry["medical"] = None

        return {
            "linked_students": linked_students,
            "selected_student_id": target_id,
            "ward_telemetry": ward_telemetry
        }

    # -------------------------------------------------------------------------
    # Guardian Requests & Communication
    # -------------------------------------------------------------------------
    @classmethod
    def create_guardian_request(cls, conn: sqlite3.Connection, guardian_user_id: int, dto: GuardianRequestCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        # Verify active relationship exists
        cursor.execute("""
            SELECT id FROM student_guardian_relationships
            WHERE guardian_user_id = ? AND student_id = ? AND status = 'Active';
        """, (guardian_user_id, dto.student_id))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Security Violation: You can only submit requests for active verified linked students."
            )

        req_code = cls._gen_code("GIR")
        cursor.execute("""
            INSERT INTO guardian_requests (
                request_code, guardian_user_id, student_id, category, department, subject, description, priority, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Submitted');
        """, (req_code, guardian_user_id, dto.student_id, dto.category, dto.department, dto.subject, dto.description, dto.priority))
        req_id = cursor.lastrowid
        conn.commit()
        return {
            "id": req_id,
            "request_code": req_code,
            "guardian_user_id": guardian_user_id,
            "student_id": dto.student_id,
            "category": dto.category,
            "department": dto.department,
            "status": "Submitted"
        }

    @classmethod
    def respond_guardian_request(cls, conn: sqlite3.Connection, request_id: int, responder_id: int, dto: GuardianRequestResponseDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM guardian_requests WHERE id = ?;", (request_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Guardian inquiry record not found.")

        cursor.execute("""
            UPDATE guardian_requests
            SET response_text = ?, status = ?, responded_by = ?, responded_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (dto.response_text, dto.status, responder_id, request_id))
        conn.commit()
        return {"id": request_id, "status": dto.status, "response_text": dto.response_text}

    @classmethod
    def list_guardian_requests(cls, conn: sqlite3.Connection, guardian_user_id: Optional[int] = None, student_id: Optional[int] = None) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        query = """
            SELECT gr.id, gr.request_code, gr.guardian_user_id, gr.student_id,
                   gr.category, gr.department, gr.subject, gr.description, gr.priority,
                   gr.status, gr.response_text, gr.responded_at, gr.created_at,
                   s.first_name, s.last_name, ga.full_name as guardian_name
            FROM guardian_requests gr
            JOIN students s ON gr.student_id = s.id
            JOIN guardian_accounts ga ON gr.guardian_user_id = ga.user_id
        """
        clauses = []
        params = []
        if guardian_user_id:
            clauses.append("gr.guardian_user_id = ?")
            params.append(guardian_user_id)
        if student_id:
            clauses.append("gr.student_id = ?")
            params.append(student_id)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY gr.id DESC LIMIT 50;"

        cursor.execute(query, tuple(params))
        return [
            {
                "id": r[0], "request_code": r[1], "guardian_user_id": r[2], "student_id": r[3],
                "category": r[4], "department": r[5], "subject": r[6], "description": r[7],
                "priority": r[8], "status": r[9], "response_text": r[10], "responded_at": r[11],
                "created_at": r[12], "ward_name": f"{r[13]} {r[14]}", "guardian_name": r[15]
            }
            for r in cursor.fetchall()
        ]

    # =========================================================================
    # 4. Portal Notification Preferences
    # =========================================================================

    @classmethod
    def get_notification_preferences(cls, conn: sqlite3.Connection, user_id: int, user_type: str) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT email_enabled, sms_enabled, in_app_enabled, push_enabled,
                   leave_alerts, attendance_alerts, fee_reminders, transport_updates, announcements
            FROM portal_notification_preferences
            WHERE user_id = ?;
        """, (user_id,))
        row = cursor.fetchone()
        if not row:
            return {
                "user_id": user_id, "user_type": user_type,
                "email_enabled": True, "sms_enabled": True, "in_app_enabled": True, "push_enabled": False,
                "leave_alerts": True, "attendance_alerts": True, "fee_reminders": True,
                "transport_updates": True, "announcements": True
            }
        return {
            "user_id": user_id, "user_type": user_type,
            "email_enabled": bool(row[0]), "sms_enabled": bool(row[1]),
            "in_app_enabled": bool(row[2]), "push_enabled": bool(row[3]),
            "leave_alerts": bool(row[4]), "attendance_alerts": bool(row[5]),
            "fee_reminders": bool(row[6]), "transport_updates": bool(row[7]),
            "announcements": bool(row[8])
        }

    @classmethod
    def update_notification_preferences(cls, conn: sqlite3.Connection, user_id: int, user_type: str, dto: PortalNotificationPreferencesDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        current = cls.get_notification_preferences(conn, user_id, user_type)
        dump = dto.model_dump(exclude_unset=True)
        for k, v in dump.items():
            if v is not None:
                current[k] = v

        cursor.execute("""
            INSERT INTO portal_notification_preferences (
                user_id, user_type, email_enabled, sms_enabled, in_app_enabled, push_enabled,
                leave_alerts, attendance_alerts, fee_reminders, transport_updates, announcements, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                email_enabled = excluded.email_enabled,
                sms_enabled = excluded.sms_enabled,
                in_app_enabled = excluded.in_app_enabled,
                push_enabled = excluded.push_enabled,
                leave_alerts = excluded.leave_alerts,
                attendance_alerts = excluded.attendance_alerts,
                fee_reminders = excluded.fee_reminders,
                transport_updates = excluded.transport_updates,
                announcements = excluded.announcements,
                updated_at = CURRENT_TIMESTAMP;
        """, (
            user_id, user_type,
            1 if current["email_enabled"] else 0,
            1 if current["sms_enabled"] else 0,
            1 if current["in_app_enabled"] else 0,
            1 if current["push_enabled"] else 0,
            1 if current["leave_alerts"] else 0,
            1 if current["attendance_alerts"] else 0,
            1 if current["fee_reminders"] else 0,
            1 if current["transport_updates"] else 0,
            1 if current["announcements"] else 0
        ))
        conn.commit()
        return current
