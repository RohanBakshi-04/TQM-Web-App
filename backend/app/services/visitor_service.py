"""Visitor Management Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

import os
import json
import uuid
import random
import socket
import sqlite3
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.services.auth_dependencies import get_parent_authorized_ward_ids, verify_student_isolation
from backend.app.models.visitor_dto import (
    VisitorRegistrationRequest,
    VisitorApprovalRequest,
    VisitorRejectionRequest,
    VisitorCheckInRequest,
    VisitorCheckOutRequest,
    VisitorResponse,
    VisitorCategoryCreate,
    CampusGateCreate,
    VisitorPreRegistrationCreate,
    VisitorPreRegistrationApproval,
    VisitorPreRegistrationReject,
    VisitorPassIssueRequest,
    VisitorPassVerifyRequest,
    VisitorIdVerificationCreate,
    GateMovementRecord,
    ParkingZoneCreate,
    ParkingSlotCreate,
    GateVehicleCreate,
    ParkingAllocateRequest,
    ParkingReleaseRequest,
    ContractorOrgCreate,
    ContractorPersonnelCreate,
    ContractorPermitCreate,
    ContractorAttendanceRecord,
    DeliveryRecordCreate,
    DeliveryCollectRequest,
    VisitorRestrictionCreate,
    GroupVisitCreate,
    EmergencySnapshotTrigger
)
from backend.app.services.cache_service import cache_service
from backend.app.utils.logger import logger

class VisitorService:
    """Service handling campus visitor registration, warden approvals, security ingress/egress, and overdue tracking."""

    @staticmethod
    def _mask_id_proof(id_proof_number: str) -> str:
        """Securely mask sensitive identification numbers for privacy protection."""
        if not id_proof_number:
            return ""
        if len(id_proof_number) <= 4:
            return "****"
        return "X" * (len(id_proof_number) - 4) + id_proof_number[-4:]

    @staticmethod
    def _mask_phone(phone: str) -> str:
        """Securely mask phone numbers for privacy protection."""
        if not phone:
            return ""
        p = str(phone).strip()
        if len(p) <= 4:
            return "****"
        return "*" * (len(p) - 4) + p[-4:]

    @classmethod
    def verify_resident_student(
        cls,
        conn: sqlite3.Connection,
        student_ref: Any,
        expected_hostel_id: Optional[int] = None,
        current_user: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Strictly verify that a resident Student ID exists, is active/eligible, and matches hostel scope."""
        clean_ref = str(student_ref or "").strip()
        if not clean_ref or clean_ref.lower() in ("none", "null", "undefined"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verified Resident Student ID is required before registering a visitor."
            )

        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.id as student_id, s.student_id as student_roll_no, s.user_id as student_user_id,
                   s.first_name || ' ' || s.last_name as student_name, s.status as student_status,
                   u.is_active as user_is_active, u.account_status as user_account_status,
                   bld.hostel_id, ra.room_id, h.name as hostel_name, r.room_number
            FROM students s
            LEFT JOIN users u ON u.id = s.user_id
            LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
            LEFT JOIN rooms r ON r.id = ra.room_id
            LEFT JOIN floors f ON f.id = r.floor_id
            LEFT JOIN buildings bld ON bld.id = f.building_id
            LEFT JOIN hostels h ON h.id = bld.hostel_id
            WHERE upper(trim(s.student_id)) = upper(?) OR CAST(s.id AS TEXT) = ?
            ORDER BY CASE WHEN ra.allocation_status = 'Active' THEN 0 ELSE 1 END
            LIMIT 1;
        """, (clean_ref, clean_ref))
        student_info = cursor.fetchone()
        if not student_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invalid Resident Student ID '{clean_ref}': student record not found. Gate pass rejected."
            )

        info = dict(student_info)
        st_status = (info.get("student_status") or "").strip()
        if st_status != "Active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Ineligible resident student '{clean_ref}': account status is '{st_status}' and cannot receive visitors."
            )

        if info.get("student_user_id") is not None:
            u_active = info.get("user_is_active")
            u_acc = info.get("user_account_status") or ("Active" if u_active else "Inactive")
            if not u_active or u_acc in ("Inactive", "Deactivated", "Archived", "Suspended"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Ineligible resident student '{clean_ref}': linked user account is {u_acc}."
                )

        if expected_hostel_id and info.get("hostel_id") and int(expected_hostel_id) != int(info["hostel_id"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Hostel mismatch: Student '{info['student_roll_no']}' resides in hostel #{info['hostel_id']} ({info.get('hostel_name')}), not #{expected_hostel_id}."
            )

        if current_user:
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role in ("warden", "assistant_warden", "hostel_clerk", "security_supervisor"):
                staff_hid = current_user.get("hostel_id") or current_user.get("linked_hostel_id")
                if staff_hid and info.get("hostel_id") and int(staff_hid) != int(info["hostel_id"]):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Hostel boundary violation: Student belongs to {info.get('hostel_name') or 'another hostel'}, outside your assigned facility."
                    )

        return {
            "id": info["student_id"],
            "student_id": info["student_id"],
            "student_roll_no": info["student_roll_no"],
            "student_user_id": info["student_user_id"],
            "student_name": info["student_name"],
            "hostel_id": info["hostel_id"],
            "hostel_name": info["hostel_name"],
            "room_id": info["room_id"],
            "room_number": info["room_number"],
            "status": st_status,
            "eligible": True,
        }

    @classmethod
    def register_visitor(cls, payload: VisitorRegistrationRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Register a visitor and log their visit pass, preventing active duplicate entries."""
        role = current_user.get("role") or current_user.get("active_role")
        user_roles = set(current_user.get("roles", []))
        allowed_reg_roles = {"super_admin", "hostel_admin", "security_guard", "security_supervisor", "warden", "assistant_warden", "hostel_clerk"}
        if role not in allowed_reg_roles and not user_roles.intersection(allowed_reg_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only security guards and hostel staff can register visitors."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # 1. Verify resident student BEFORE creating visitor record or issuing pass
            student_info = cls.verify_resident_student(
                conn,
                payload.student_id,
                expected_hostel_id=payload.hostel_id,
                current_user=current_user,
            )

            # 2. Prevent duplicate active visit for the same visitor contact number
            cursor.execute("""
                SELECT vl.id, vl.pass_number, vl.check_in_time
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                WHERE v.phone = ? AND vl.check_in_time IS NOT NULL AND vl.check_out_time IS NULL;
            """, (payload.phone,))
            active_visit = cursor.fetchone()
            if active_visit:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Active Visit Conflict: Visitor with phone {payload.phone} is currently checked in under Pass #{active_visit['pass_number']} (Entry: {active_visit['check_in_time']}). Check out first."
                )

            # 3. Get or create master visitor record (only after student verification succeeded)
            cursor.execute("SELECT id FROM visitors WHERE phone = ?;", (payload.phone,))
            v_row = cursor.fetchone()
            if v_row:
                visitor_id = v_row["id"]
                cursor.execute("""
                    UPDATE visitors SET name = ?, id_proof_type = ?, id_proof_number = ?, address = ?
                    WHERE id = ?;
                """, (payload.name, payload.id_proof_type, payload.id_proof_number, payload.address or "", visitor_id))
            else:
                cursor.execute("""
                    INSERT INTO visitors (name, phone, id_proof_type, id_proof_number, address)
                    VALUES (?, ?, ?, ?, ?);
                """, (payload.name, payload.phone, payload.id_proof_type, payload.id_proof_number, payload.address or ""))
                visitor_id = cursor.lastrowid

            hostel_id = payload.hostel_id or student_info["hostel_id"]
            room_id = payload.room_id or student_info["room_id"]

            # 4. Generate unique pass number: VP-YYYYMM-XXXX
            today_prefix = date.today().strftime("%Y%m")
            cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM visitor_logs;")
            seq = cursor.fetchone()[0] or 1
            while True:
                candidate_pass = f"VP-{today_prefix}-{seq:04d}"
                cursor.execute("SELECT 1 FROM visitor_logs WHERE pass_number = ?;", (candidate_pass,))
                if not cursor.fetchone():
                    pass_number = candidate_pass
                    break
                seq += 1

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            expected_exit = payload.expected_exit_time or (datetime.now() + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")

            if payload.immediate_checkin:
                check_in_time = now_str
                initial_status = "Checked_In"
                approval_status = "Approved"
            else:
                check_in_time = None
                initial_status = "Pending"
                approval_status = "Pending"

            # 5. Insert visitor log
            cursor.execute("""
                INSERT INTO visitor_logs (
                    pass_number, visitor_id, student_id, hostel_id, room_id,
                    check_in_time, expected_exit_time, purpose, approval_status,
                    status, approved_by, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                pass_number, visitor_id, student_info['student_id'], hostel_id, room_id,
                check_in_time, expected_exit, payload.purpose, approval_status,
                initial_status, current_user.get("user_id"), payload.address or ""
            ))
            log_id = cursor.lastrowid

            # 6. Notify student
            if student_info["student_user_id"]:
                cursor.execute("""
                    INSERT INTO notifications (user_id, title, message, notification_type)
                    VALUES (?, ?, ?, 'info');
                """, (
                    student_info["student_user_id"],
                    "Visitor Arrival Notification",
                    f"{payload.name} ({payload.purpose}) has registered at the campus gate to visit you. Pass #{pass_number}."
                ))

            # 7. Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'REGISTER_VISITOR', 'visitor_logs', ?, ?, 0.6);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "security"),
                str(log_id),
                f"Registered visitor {payload.name} for student {payload.student_id}. Pass #{pass_number}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("visitors")
            logger.info(f"Visitor registered: {payload.name} -> Student {payload.student_id} under Pass {pass_number}")

            return cls.get_visitor_log(log_id, current_user)
        finally:
            conn.close()

    @classmethod
    def get_visitor_log(cls, log_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch details of a single visitor entry pass, masking identity proof for unauthorized users."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT vl.*, v.name, v.phone, v.id_proof_type, v.id_proof_number,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       s.user_id as student_user_id, h.name as hostel_name, r.room_number,
                       u.username as approved_by_name
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                JOIN students s ON s.id = vl.student_id
                LEFT JOIN hostels h ON h.id = vl.hostel_id
                LEFT JOIN rooms r ON r.id = vl.room_id
                LEFT JOIN users u ON u.id = vl.approved_by
                WHERE vl.id = ?;
            """, (log_id,))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail="Visitor pass not found.")

            res = dict(record)
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()

            # Strict Active-Role Scoping
            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if res.get("student_id") != my_sid and res.get("student_user_id") != current_user.get("user_id"):
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot view other students' visitors.")
            elif active_role in ("parent_guardian", "parent"):
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if res.get("student_id") not in wards:
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot view visitors of unlinked students.")
            elif active_role in ("warden", "assistant_warden", "hostel_clerk"):
                linked_hid = current_user.get("linked_hostel_id") or current_user.get("hostel_id")
                if not linked_hid:
                    raise HTTPException(status_code=403, detail="Access Denied: Staff member has no assigned hostel facility.")
                if not res.get("hostel_id") or int(res["hostel_id"]) != int(linked_hid):
                    raise HTTPException(status_code=403, detail="Forbidden: Visitor pass belongs to another hostel facility.")
            elif active_role not in ("security_guard", "security_supervisor", "super_admin", "hostel_admin", "auditor"):
                raise HTTPException(status_code=403, detail="Forbidden: Unauthorized active role for visitor log access.")

            # Overdue calculation
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if res["status"] == "Checked_In" and not res["check_out_time"] and res["expected_exit_time"]:
                res["is_overdue"] = res["expected_exit_time"] < now_str
            else:
                res["is_overdue"] = res["status"] == "Overdue"

            # Privacy masking for resident and parent queries
            if active_role in ["student", "parent", "parent_guardian"]:
                res["id_proof_number"] = cls._mask_id_proof(res.get("id_proof_number", ""))
                res["phone"] = cls._mask_phone(res.get("phone", ""))

            return res
        finally:
            conn.close()

    @classmethod
    def approve_visitor(cls, log_id: int, payload: VisitorApprovalRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Warden approval for a pending visitor entry request."""
        role = current_user.get("role") or current_user.get("active_role")
        user_roles = set(current_user.get("roles", []))
        allowed_approvers = {"super_admin", "hostel_admin", "warden", "assistant_warden", "security_supervisor", "hostel_clerk"}
        if role not in allowed_approvers and not user_roles.intersection(allowed_approvers):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only hostel wardens and administrators can approve visitor entry requests."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM visitor_logs WHERE id = ?;", (log_id,))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail="Visitor pass not found.")

            cursor.execute("""
                UPDATE visitor_logs
                SET approval_status = 'Approved', status = 'Approved', approved_by = ?, remarks = ?
                WHERE id = ?;
            """, (current_user.get("user_id"), payload.remarks or "Approved by Warden", log_id))

            conn.commit()
            cache_service.invalidate_by_tag("visitors")
            logger.info(f"Visitor pass #{log_id} approved by user {current_user.get('user_id')}")

            return cls.get_visitor_log(log_id, current_user)
        finally:
            conn.close()

    @classmethod
    def reject_visitor(cls, log_id: int, payload: VisitorRejectionRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Reject a visitor pass with mandatory justification reason."""
        role = current_user.get("role") or current_user.get("active_role")
        user_roles = set(current_user.get("roles", []))
        allowed_approvers = {"super_admin", "hostel_admin", "warden", "assistant_warden", "security_supervisor", "hostel_clerk"}
        if role not in allowed_approvers and not user_roles.intersection(allowed_approvers):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Only hostel wardens and administrators can reject visitor entry requests."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM visitor_logs WHERE id = ?;", (log_id,))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail="Visitor pass not found.")

            if record["status"] in ["Checked_In", "Checked_Out"]:
                raise HTTPException(status_code=400, detail=f"Cannot reject visitor in '{record['status']}' state.")

            cursor.execute("""
                UPDATE visitor_logs
                SET approval_status = 'Rejected', status = 'Rejected', rejection_reason = ?, approved_by = ?
                WHERE id = ?;
            """, (payload.reason, current_user.get("user_id"), log_id))

            conn.commit()
            cache_service.invalidate_by_tag("visitors")
            logger.info(f"Visitor pass #{log_id} rejected by user {current_user.get('user_id')}. Reason: {payload.reason}")

            return cls.get_visitor_log(log_id, current_user)
        finally:
            conn.close()

    @classmethod
    def check_in_visitor(cls, log_id: int, payload: VisitorCheckInRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Log visitor ingress into hostel campus."""
        role = current_user.get("role") or current_user.get("active_role")
        user_roles = set(current_user.get("roles", []))
        allowed_gate_staff = {"super_admin", "hostel_admin", "security_guard", "security_supervisor", "warden", "assistant_warden", "hostel_clerk"}
        if role not in allowed_gate_staff and not user_roles.intersection(allowed_gate_staff):
            raise HTTPException(status_code=403, detail="Unauthorized: Only security guards and authorized staff can log check-ins.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM visitor_logs WHERE id = ?;", (log_id,))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail="Visitor pass not found.")

            if record["check_in_time"] is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate Ingress Error: Visitor was already checked in at {record['check_in_time']}."
                )

            if record["approval_status"] == "Rejected":
                raise HTTPException(status_code=400, detail="Cannot check in: Visitor pass has been Rejected.")

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            updates = ["check_in_time = ?", "status = 'Checked_In'"]
            params = [now_str]

            if payload.expected_exit_time:
                updates.append("expected_exit_time = ?")
                params.append(payload.expected_exit_time)
            if payload.remarks:
                updates.append("remarks = ?")
                params.append(payload.remarks)

            cursor.execute(f"UPDATE visitor_logs SET {', '.join(updates)} WHERE id = ?;", params + [log_id])

            # Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'VISITOR_CHECK_IN', 'visitor_logs', ?, ?, 0.5);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "guard"),
                str(log_id),
                f"Logged check-in for visitor pass #{record['pass_number']}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("visitors")
            logger.info(f"Visitor pass #{log_id} checked in by {current_user.get('username')}")

            return cls.get_visitor_log(log_id, current_user)
        finally:
            conn.close()

    @classmethod
    def check_out_visitor(cls, log_id: int, payload: VisitorCheckOutRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Log visitor departure and campus egress."""
        role = current_user.get("role") or current_user.get("active_role")
        user_roles = set(current_user.get("roles", []))
        allowed_gate_staff = {"super_admin", "hostel_admin", "security_guard", "security_supervisor", "warden", "assistant_warden", "hostel_clerk"}
        if role not in allowed_gate_staff and not user_roles.intersection(allowed_gate_staff):
            raise HTTPException(status_code=403, detail="Unauthorized: Only security guards and authorized staff can log check-outs.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM visitor_logs WHERE id = ?;", (log_id,))
            record = cursor.fetchone()
            if not record:
                raise HTTPException(status_code=404, detail="Visitor pass not found.")

            if record["check_in_time"] is None:
                raise HTTPException(status_code=400, detail="Cannot check out: Visitor was never checked in.")

            if record["check_out_time"] is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate Egress Error: Visitor was already checked out at {record['check_out_time']}."
                )

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE visitor_logs
                SET check_out_time = ?, status = 'Checked_Out', remarks = ?
                WHERE id = ?;
            """, (now_str, payload.remarks or record["remarks"] or "", log_id))

            # Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'VISITOR_CHECK_OUT', 'visitor_logs', ?, ?, 0.5);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "guard"),
                str(log_id),
                f"Logged check-out for visitor pass #{record['pass_number']}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("visitors")
            logger.info(f"Visitor pass #{log_id} checked out by {current_user.get('username')}")

            return cls.get_visitor_log(log_id, current_user)
        finally:
            conn.close()

    @classmethod
    def get_active_visitors(cls, hostel_id: Optional[int], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List all visitors currently on campus premises (checked in without check out)."""
        active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
        linked_hid = current_user.get("linked_hostel_id") or current_user.get("hostel_id")

        if active_role in ("warden", "assistant_warden", "hostel_clerk"):
            if not linked_hid:
                return []
            hostel_id = int(linked_hid)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            where_clauses = ["vl.check_in_time IS NOT NULL", "vl.check_out_time IS NULL"]
            params: List[Any] = []

            if hostel_id:
                where_clauses.append("vl.hostel_id = ?")
                params.append(hostel_id)

            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if not my_sid:
                    cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("user_id"),))
                    st = cursor.fetchone()
                    my_sid = st["id"] if st else None
                if not my_sid:
                    return []
                where_clauses.append("vl.student_id = ?")
                params.append(my_sid)
            elif active_role in ("parent_guardian", "parent"):
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if not wards:
                    return []
                where_clauses.append(f"vl.student_id IN ({','.join('?' for _ in wards)})")
                params.extend(wards)

            where_str = " AND ".join(where_clauses)
            query = f"""
                SELECT vl.*, v.name, v.phone, v.id_proof_type, v.id_proof_number,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       h.name as hostel_name, r.room_number
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                JOIN students s ON s.id = vl.student_id
                LEFT JOIN hostels h ON h.id = vl.hostel_id
                LEFT JOIN rooms r ON r.id = vl.room_id
                WHERE {where_str}
                ORDER BY vl.check_in_time DESC;
            """
            cursor.execute(query, params)
            rows = cursor.fetchall()

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            records = []
            for r in rows:
                item = dict(r)
                if item["expected_exit_time"] and item["expected_exit_time"] < now_str:
                    item["is_overdue"] = True
                else:
                    item["is_overdue"] = False

                active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
                if active_role in ["student", "parent", "parent_guardian"]:
                    item["id_proof_number"] = cls._mask_id_proof(item.get("id_proof_number", ""))
                    item["phone"] = cls._mask_phone(item.get("phone", ""))
                records.append(item)

            return records
        finally:
            conn.close()

    @classmethod
    def get_visitor_logs(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch filtered and paginated visitor history logs with RBAC isolation and privacy masking."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            linked_hid = current_user.get("linked_hostel_id") or current_user.get("hostel_id")

            where_clauses = ["1=1"]
            params: List[Any] = []

            # Active-Role RBAC Isolation
            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if not my_sid:
                    cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("user_id"),))
                    st = cursor.fetchone()
                    my_sid = st["id"] if st else None
                if not my_sid:
                    return {"total": 0, "records": []}
                where_clauses.append("vl.student_id = ?")
                params.append(my_sid)
            elif active_role in ("parent_guardian", "parent"):
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if not wards:
                    return {"total": 0, "records": []}
                where_clauses.append(f"vl.student_id IN ({','.join('?' for _ in wards)})")
                params.extend(wards)
            elif active_role in ("warden", "assistant_warden", "hostel_clerk"):
                if not linked_hid:
                    return {"total": 0, "records": []}
                where_clauses.append("vl.hostel_id = ?")
                params.append(int(linked_hid))
            elif active_role not in ("security_guard", "security_supervisor", "super_admin", "hostel_admin", "auditor"):
                return {"total": 0, "records": []}

            # Query Filters
            if filters.get("status"):
                where_clauses.append("vl.status = ?")
                params.append(filters["status"])
            if filters.get("hostel_id"):
                where_clauses.append("vl.hostel_id = ?")
                params.append(filters["hostel_id"])
            if filters.get("date"):
                where_clauses.append("DATE(vl.created_at) = ?")
                params.append(filters["date"])
            if filters.get("search"):
                q = f"%{filters['search']}%"
                where_clauses.append("(vl.pass_number LIKE ? OR v.name LIKE ? OR v.phone LIKE ?)")
                params.extend([q, q, q])

            where_str = " AND ".join(where_clauses)

            # Count total
            cursor.execute(f"""
                SELECT COUNT(vl.id)
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                WHERE {where_str};
            """, params)
            total = cursor.fetchone()[0]

            limit = int(filters.get("limit", 50))
            offset = int(filters.get("offset", 0))

            query = f"""
                SELECT vl.*, v.name, v.phone, v.id_proof_type, v.id_proof_number,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       h.name as hostel_name, r.room_number, u.username as approved_by_name
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                JOIN students s ON s.id = vl.student_id
                LEFT JOIN hostels h ON h.id = vl.hostel_id
                LEFT JOIN rooms r ON r.id = vl.room_id
                LEFT JOIN users u ON u.id = vl.approved_by
                WHERE {where_str}
                ORDER BY vl.id DESC
                LIMIT ? OFFSET ?;
            """
            cursor.execute(query, params + [limit, offset])
            rows = cursor.fetchall()

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            records = []
            for r in rows:
                item = dict(r)
                if item["status"] == "Checked_In" and not item["check_out_time"] and item["expected_exit_time"]:
                    item["is_overdue"] = item["expected_exit_time"] < now_str
                else:
                    item["is_overdue"] = item["status"] == "Overdue"

                active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
                if active_role in ["student", "parent", "parent_guardian"]:
                    item["id_proof_number"] = cls._mask_id_proof(item.get("id_proof_number", ""))
                    item["phone"] = cls._mask_phone(item.get("phone", ""))
                records.append(item)

            return {
                "total": total,
                "limit": limit,
                "offset": offset,
                "records": records
            }
        finally:
            conn.close()

    @classmethod
    def get_visitor_reports(cls, start_date: str, end_date: str, hostel_id: Optional[int], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate statistical reports for visitor visits over a date range."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            hostel_clause = "AND vl.hostel_id = ?" if hostel_id else ""
            h_params = [hostel_id] if hostel_id else []

            query = f"""
                SELECT 
                    COUNT(vl.id) as total_visits,
                    SUM(CASE WHEN vl.status = 'Checked_In' THEN 1 ELSE 0 END) as active_now,
                    SUM(CASE WHEN vl.status = 'Checked_Out' THEN 1 ELSE 0 END) as completed_visits,
                    SUM(CASE WHEN vl.status = 'Rejected' THEN 1 ELSE 0 END) as rejected_visits
                FROM visitor_logs vl
                WHERE DATE(vl.created_at) >= ? AND DATE(vl.created_at) <= ? {hostel_clause};
            """
            cursor.execute(query, [start_date, end_date] + h_params)
            metrics = dict(cursor.fetchone())

            return {
                "start_date": start_date,
                "end_date": end_date,
                "hostel_id": hostel_id,
                "total_visits": metrics.get("total_visits") or 0,
                "active_now": metrics.get("active_now") or 0,
                "completed_visits": metrics.get("completed_visits") or 0,
                "rejected_visits": metrics.get("rejected_visits") or 0
            }
        finally:
            conn.close()

    @classmethod
    def acquire_job_lease(cls, conn: sqlite3.Connection, job_name: str, owner_id: str, lease_duration_seconds: int = 60) -> bool:
        """Acquire an atomic distributed lease for multi-worker background job execution."""
        from datetime import timedelta
        now_dt = datetime.now()
        now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
        expires_str = (now_dt + timedelta(seconds=lease_duration_seconds)).strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO background_job_leases (job_name, owner_id, acquired_at, expires_at, heartbeat_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(job_name) DO UPDATE SET
                    owner_id = excluded.owner_id,
                    acquired_at = excluded.acquired_at,
                    expires_at = excluded.expires_at,
                    heartbeat_at = excluded.heartbeat_at
                WHERE expires_at < excluded.acquired_at OR owner_id = excluded.owner_id;
            """, (job_name, owner_id, now_str, expires_str, now_str))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.OperationalError:
            return True

    @classmethod
    def release_job_lease(cls, conn: sqlite3.Connection, job_name: str, owner_id: str) -> None:
        """Release an acquired background job lease upon execution completion."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE background_job_leases
                SET last_completed_at = ?, expires_at = ?
                WHERE job_name = ? AND owner_id = ?;
            """, (now_str, now_str, job_name, owner_id))
            conn.commit()
        except sqlite3.OperationalError:
            pass

    @classmethod
    def check_visitor_curfew(cls, conn: Optional[sqlite3.Connection] = None, worker_id: Optional[str] = None, bypass_lease: bool = False) -> Dict[str, Any]:
        """Automated curfew monitor with atomic status transitions, distributed multi-worker lease, and alert deduplication."""
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True
        try:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            effective_worker = worker_id or str(os.getpid())

            # 1. Distributed multi-worker lease coordination
            if not bypass_lease:
                acquired = cls.acquire_job_lease(conn, "visitor_curfew_monitor", effective_worker, lease_duration_seconds=120)
                if not acquired:
                    logger.debug(f"Curfew monitor lease currently held by another worker. Skipping worker {effective_worker}.")
                    return {
                        "checked_at": now_str,
                        "status": "Skipped_Lease_Held",
                        "overdue_count": 0,
                        "overdue_visitors": []
                    }

            cursor = conn.cursor()
            cursor.execute("""
                SELECT vl.id, vl.pass_number, vl.student_id, vl.hostel_id, vl.expected_exit_time,
                       v.name as visitor_name, s.first_name || ' ' || s.last_name as student_name
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                JOIN students s ON s.id = vl.student_id
                WHERE vl.status = 'Checked_In'
                  AND vl.check_out_time IS NULL
                  AND vl.expected_exit_time IS NOT NULL
                  AND vl.expected_exit_time < ?;
            """, (now_str,))
            overdue_list = [dict(r) for r in cursor.fetchall()]

            updated_count = 0
            if overdue_list:
                for ov in overdue_list:
                    # 2. Atomic conditional state transition (checked_in -> overdue)
                    cursor.execute("""
                        UPDATE visitor_logs
                        SET status = 'Overdue'
                        WHERE id = ? AND status = 'Checked_In';
                    """, (ov["id"],))
                    if cursor.rowcount == 1:
                        updated_count += 1
                        event_k = f"visitor_curfew:{ov['id']}"

                        # 3. Notification deduplication and facility-scoped recipients
                        cursor.execute("""
                            INSERT INTO notifications (user_id, title, message, category, priority, is_read, event_key, delivery_channel)
                            SELECT u.id, 'Visitor Curfew Violation Alert', ?, 'security', 'Urgent', 0, ?, 'in_app'
                            FROM users u
                            JOIN user_roles ur ON u.id = ur.user_id
                            JOIN roles r ON ur.role_id = r.id
                            WHERE (
                                (r.name IN ('security_guard', 'warden') AND u.linked_hostel_id = ?)
                                OR
                                (? IS NULL AND r.name = 'super_admin')
                            )
                            AND NOT EXISTS (
                                SELECT 1 FROM notifications n WHERE n.user_id = u.id AND n.event_key = ?
                            );
                        """, (
                            f"Visitor {ov['visitor_name']} (Pass #{ov['pass_number']}) visiting student {ov['student_name']} has exceeded curfew time {ov['expected_exit_time']}.",
                            event_k,
                            ov.get("hostel_id"),
                            ov.get("hostel_id"),
                            event_k
                        ))

                conn.commit()
                cache_service.invalidate_by_tag("visitors")
                logger.warning(f"Visitor curfew monitor detected and updated {updated_count} overdue visitors.")

            if not bypass_lease:
                cls.release_job_lease(conn, "visitor_curfew_monitor", effective_worker)

            return {
                "checked_at": now_str,
                "overdue_count": updated_count,
                "overdue_visitors": overdue_list
            }
        finally:
            if should_close:
                conn.close()


    # =========================================================================
    # PHASE 31: VISITOR, GATE, VEHICLE & CONTRACTOR ENTERPRISE METHODS
    # =========================================================================

    @staticmethod
    def _gen_ref(prefix: str) -> str:
        d = datetime.utcnow().strftime("%Y%m%d")
        r = f"{random.randint(100000, 999999)}{uuid.uuid4().hex[:4].upper()}"
        return f"{prefix}-{d}-{r}"

    @classmethod
    def _log_visitor_audit(cls, conn, event_type: str, entity_type: str, entity_id: int, description: str, actor_user_id: Optional[int], ip_address: Optional[str] = None):
        try:
            conn.execute("""
                INSERT INTO visitor_audit_logs (event_type, entity_type, entity_id, description, actor_user_id, ip_address)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (event_type, entity_type, entity_id, description, actor_user_id, ip_address))
        except Exception as e:
            logger.warning(f"Failed to record visitor audit log: {e}")

    # --- 1. Visitor Categories ---
    @classmethod
    def list_categories(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM visitor_categories"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY id ASC;"
            cursor.execute(query)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_category(cls, payload: VisitorCategoryCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO visitor_categories (
                    category_code, name, description, requires_host_approval,
                    requires_id_verification, max_stay_hours, allowed_start_time, allowed_end_time, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.category_code, payload.name, payload.description or "",
                1 if payload.requires_host_approval else 0,
                1 if payload.requires_id_verification else 0,
                payload.max_stay_hours, payload.allowed_start_time, payload.allowed_end_time
            ))
            cat_id = cursor.lastrowid
            cls._log_visitor_audit(conn, "CATEGORY_CREATED", "visitor_categories", cat_id, f"Created category {payload.category_code}", current_user.get("id"))
            conn.commit()
            return {"id": cat_id, "category_code": payload.category_code, "status": "created"}
        finally:
            conn.close()

    # --- 2. Campus Gates ---
    @classmethod
    def list_gates(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM campus_gates"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY gate_code ASC;"
            cursor.execute(query)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_gate(cls, payload: CampusGateCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO campus_gates (
                    gate_code, gate_name, gate_type, institution_id, campus_id, hostel_id, is_vehicle_accessible, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.gate_code, payload.gate_name, payload.gate_type,
                payload.institution_id, payload.campus_id, payload.hostel_id,
                1 if payload.is_vehicle_accessible else 0
            ))
            gate_id = cursor.lastrowid
            cls._log_visitor_audit(conn, "GATE_CREATED", "campus_gates", gate_id, f"Created gate {payload.gate_code}", current_user.get("id"))
            conn.commit()
            return {"id": gate_id, "gate_code": payload.gate_code, "status": "created"}
        finally:
            conn.close()

    # --- 3. Visitor Pre-Registration ---
    @classmethod
    def pre_register_visitor(cls, payload: VisitorPreRegistrationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            verified_host_id = payload.host_id
            if payload.host_type == "Student":
                st = cls.verify_resident_student(conn, payload.host_id, current_user=current_user)
                verified_host_id = st["student_id"]

            # Check watchlist / restrictions
            cursor.execute("""
                SELECT id, reason_for_restriction, severity FROM visitor_restrictions
                WHERE phone = ? AND is_active = 1 AND severity IN ('Temporary_Denial', 'Indefinite_Bar');
            """, (payload.visitor_phone,))
            restr = cursor.fetchone()
            if restr:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Denied Entry: Visitor phone {payload.visitor_phone} is under active {restr['severity']}. Reason: {restr['reason_for_restriction']}"
                )

            req_ref = cls._gen_ref("REF-VIS")
            # Determine initial status: Auto-approved if created by Warden/Admin or self-host
            auto_approve = False
            user_roles = set(current_user.get("roles", []))
            active_role = current_user.get("role") or current_user.get("active_role")
            if active_role in ("super_admin", "hostel_admin", "warden", "assistant_warden") or user_roles.intersection({"super_admin", "hostel_admin", "warden"}):
                auto_approve = True

            init_status = "Approved" if auto_approve else "Pre_Registered"
            appr_uid = current_user.get("id") if auto_approve else None
            appr_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S") if auto_approve else None

            cursor.execute("""
                INSERT INTO visitor_pre_registrations (
                    request_reference, host_type, host_id, visitor_name, visitor_phone, visitor_email,
                    visitor_category_id, organization, visit_purpose, expected_arrival_time, expected_departure_time,
                    visitor_count, vehicle_number, special_requirements, status, approval_user_id, approved_at,
                    created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                req_ref, payload.host_type, payload.host_id, payload.visitor_name, payload.visitor_phone,
                payload.visitor_email, payload.visitor_category_id, payload.organization, payload.visit_purpose,
                payload.expected_arrival_time, payload.expected_departure_time, payload.visitor_count,
                payload.vehicle_number, payload.special_requirements, init_status, appr_uid, appr_at,
                current_user.get("id")
            ))
            pr_id = cursor.lastrowid
            cls._log_visitor_audit(conn, "PRE_REGISTRATION_CREATED", "visitor_pre_registrations", pr_id, f"Pre-registered visitor {payload.visitor_name} with ref {req_ref}", current_user.get("id"))
            conn.commit()
            return {
                "id": pr_id,
                "request_reference": req_ref,
                "status": init_status,
                "visitor_name": payload.visitor_name,
                "host_type": payload.host_type,
                "host_id": payload.host_id
            }
        finally:
            conn.close()

    @classmethod
    def list_pre_registrations(cls, status_filter: Optional[str] = None, host_type: Optional[str] = None, host_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM visitor_pre_registrations WHERE 1=1"
            params = []
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            if host_type:
                query += " AND host_type = ?"
                params.append(host_type)
            if host_id:
                query += " AND host_id = ?"
                params.append(host_id)
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def approve_pre_registration(cls, pre_reg_id: int, payload: VisitorPreRegistrationApproval, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE visitor_pre_registrations
                SET status = 'Approved', approval_user_id = ?, approved_at = ?, updated_at = ?
                WHERE id = ? AND status = 'Pre_Registered';
            """, (current_user.get("id"), now_str, now_str, pre_reg_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pre-registration record not found or not in Pre_Registered status.")
            cls._log_visitor_audit(conn, "PRE_REGISTRATION_APPROVED", "visitor_pre_registrations", pre_reg_id, f"Approved pre-registration {pre_reg_id}", current_user.get("id"))
            conn.commit()
            return {"id": pre_reg_id, "status": "Approved", "approved_at": now_str}
        finally:
            conn.close()

    @classmethod
    def reject_pre_registration(cls, pre_reg_id: int, payload: VisitorPreRegistrationReject, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE visitor_pre_registrations
                SET status = 'Rejected', rejection_reason = ?, approval_user_id = ?, updated_at = ?
                WHERE id = ? AND status = 'Pre_Registered';
            """, (payload.reason, current_user.get("id"), now_str, pre_reg_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pre-registration record not found or not in Pre_Registered status.")
            cls._log_visitor_audit(conn, "PRE_REGISTRATION_REJECTED", "visitor_pre_registrations", pre_reg_id, f"Rejected pre-registration {pre_reg_id}: {payload.reason}", current_user.get("id"))
            conn.commit()
            return {"id": pre_reg_id, "status": "Rejected", "reason": payload.reason}
        finally:
            conn.close()

    # --- 4. Visitor Pass Issuance & QR Verification ---
    @classmethod
    def issue_visitor_pass(cls, payload: VisitorPassIssueRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            verified_host_id = payload.host_id
            verified_hostel_id = payload.hostel_id
            if payload.host_type == "Student":
                st = cls.verify_resident_student(conn, payload.host_id, expected_hostel_id=payload.hostel_id, current_user=current_user)
                verified_host_id = st["student_id"]
                verified_hostel_id = verified_hostel_id or st["hostel_id"]

            visitor_id = payload.visitor_id
            # If visitor details provided, create/update visitor
            if not visitor_id and payload.visitor_name and payload.visitor_phone:
                cursor.execute("SELECT id FROM visitors WHERE phone = ?;", (payload.visitor_phone,))
                v_row = cursor.fetchone()
                if v_row:
                    visitor_id = v_row["id"]
                else:
                    cursor.execute("""
                        INSERT INTO visitors (name, phone, id_proof_type, id_proof_number)
                        VALUES (?, ?, ?, ?);
                    """, (payload.visitor_name, payload.visitor_phone, payload.id_proof_type or "Aadhaar", payload.id_proof_number or "UNVERIFIED"))
                    visitor_id = cursor.lastrowid

            pass_number = cls._gen_ref("PASS-VIS")
            qr_token = f"QR-{uuid.uuid4().hex[:16].upper()}"
            valid_from = datetime.utcnow()
            valid_until = valid_from + timedelta(hours=payload.valid_hours)
            valid_from_str = valid_from.strftime("%Y-%m-%d %H:%M:%S")
            valid_until_str = valid_until.strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                INSERT INTO visitor_passes (
                    pass_number, qr_token, visitor_id, pre_reg_id, host_type, host_id,
                    category_id, hostel_id, allowed_zone, valid_from, valid_until,
                    is_single_entry, has_entered, pass_status, approved_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Active', ?);
            """, (
                pass_number, qr_token, visitor_id, payload.pre_reg_id, payload.host_type, verified_host_id,
                payload.category_id, verified_hostel_id, payload.allowed_zone, valid_from_str, valid_until_str,
                1 if payload.is_single_entry else 0, current_user.get("id")
            ))
            pass_id = cursor.lastrowid

            # Also create legacy visitor_log if student host, for backward compatibility
            if payload.host_type == "Student" and visitor_id:
                try:
                    cursor.execute("""
                        INSERT INTO visitor_logs (
                            visitor_id, student_id, hostel_id, purpose, expected_exit_time,
                            status, approval_status, pass_number, approved_by
                        ) VALUES (?, ?, ?, ?, ?, 'Approved', 'Approved', ?, ?);
                    """, (visitor_id, payload.host_id, payload.hostel_id, payload.purpose or "Visit", valid_until_str, pass_number, current_user.get("id")))
                except Exception as ex:
                    logger.debug(f"Legacy visitor_log mirror non-fatal error: {ex}")

            cls._log_visitor_audit(conn, "PASS_ISSUED", "visitor_passes", pass_id, f"Issued pass {pass_number}", current_user.get("id"))
            conn.commit()
            return {
                "id": pass_id,
                "pass_number": pass_number,
                "qr_token": qr_token,
                "visitor_id": visitor_id,
                "valid_from": valid_from_str,
                "valid_until": valid_until_str,
                "allowed_zone": payload.allowed_zone,
                "pass_status": "Active"
            }
        finally:
            conn.close()

    @classmethod
    def verify_visitor_pass_qr(cls, payload: VisitorPassVerifyRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            if payload.qr_token:
                cursor.execute("SELECT * FROM visitor_passes WHERE qr_token = ?;", (payload.qr_token,))
            elif payload.pass_number:
                cursor.execute("SELECT * FROM visitor_passes WHERE pass_number = ?;", (payload.pass_number,))
            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="qr_token or pass_number required.")

            pass_row = cursor.fetchone()
            if not pass_row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visitor pass not found.")

            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            # Expiration check
            if pass_row["valid_until"] < now_str and payload.direction == "Entry":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Pass Expired: Valid until {pass_row['valid_until']}.")

            # Single entry check
            if payload.direction == "Entry" and pass_row["is_single_entry"] and pass_row["has_entered"]:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Entry: Single-entry pass has already been used.")

            new_status = "Checked_In" if payload.direction == "Entry" else "Completed"
            cursor.execute("""
                UPDATE visitor_passes
                SET pass_status = ?, has_entered = 1, updated_at = ?
                WHERE id = ?;
            """, (new_status, now_str, pass_row["id"]))

            # Record gate movement
            mov_ref = cls._gen_ref("MOV")
            cursor.execute("""
                INSERT INTO gate_movements (
                    movement_reference, gate_id, entity_type, entity_reference_id, direction,
                    security_officer_id, verification_method, pass_id, entry_decision
                ) VALUES (?, ?, 'Visitor', ?, ?, ?, ?, ?, 'Allowed');
            """, (
                mov_ref, payload.gate_id, pass_row["visitor_id"] or pass_row["id"], payload.direction,
                current_user.get("id"), payload.verification_method, pass_row["id"]
            ))

            # Mirror legacy visitor_log checkin/checkout if exists
            try:
                if payload.direction == "Entry":
                    cursor.execute("""
                        UPDATE visitor_logs SET check_in_time = ?, status = 'Checked_In'
                        WHERE pass_number = ? AND check_in_time IS NULL;
                    """, (now_str, pass_row["pass_number"]))
                else:
                    cursor.execute("""
                        UPDATE visitor_logs SET check_out_time = ?, status = 'Checked_Out'
                        WHERE pass_number = ? AND check_out_time IS NULL;
                    """, (now_str, pass_row["pass_number"]))
            except Exception as ex:
                logger.debug(f"Legacy mirror error: {ex}")

            cls._log_visitor_audit(conn, f"PASS_{payload.direction.upper()}", "visitor_passes", pass_row["id"], f"Pass {pass_row['pass_number']} {payload.direction} verified at gate {payload.gate_id}", current_user.get("id"))
            conn.commit()
            return {
                "pass_number": pass_row["pass_number"],
                "direction": payload.direction,
                "status": new_status,
                "movement_reference": mov_ref,
                "timestamp": now_str,
                "allowed_zone": pass_row["allowed_zone"]
            }
        finally:
            conn.close()

    @classmethod
    def list_visitor_passes(cls, pass_status: Optional[str] = None, hostel_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM visitor_passes WHERE 1=1"
            params = []
            if pass_status:
                query += " AND pass_status = ?"
                params.append(pass_status)
            if hostel_id:
                query += " AND hostel_id = ?"
                params.append(hostel_id)
            query += " ORDER BY id DESC LIMIT ? OFFSET ?;"
            params.extend([limit, offset])
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- 5. ID Verifications ---
    @classmethod
    def record_id_verification(cls, payload: VisitorIdVerificationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            masked_ref = cls._mask_id_proof(payload.id_document_number)
            cursor.execute("""
                INSERT INTO visitor_id_verifications (
                    visitor_id, pass_id, id_document_type, masked_id_reference,
                    verification_status, verified_by_user_id, verification_remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.visitor_id, payload.pass_id, payload.id_document_type, masked_ref,
                payload.verification_status, current_user.get("id"), payload.verification_remarks
            ))
            vid = cursor.lastrowid
            cls._log_visitor_audit(conn, "ID_VERIFIED", "visitor_id_verifications", vid, f"Verified ID for visitor {payload.visitor_id} status {payload.verification_status}", current_user.get("id"))
            conn.commit()
            return {"id": vid, "visitor_id": payload.visitor_id, "masked_id_reference": masked_ref, "status": payload.verification_status}
        finally:
            conn.close()

    @classmethod
    def list_id_verifications(cls, visitor_id: Optional[int] = None, pass_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM visitor_id_verifications WHERE 1=1"
            params = []
            if visitor_id:
                query += " AND visitor_id = ?"
                params.append(visitor_id)
            if pass_id:
                query += " AND pass_id = ?"
                params.append(pass_id)
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- 6. Gate Movements ---
    @classmethod
    def record_gate_movement(cls, payload: GateMovementRecord, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            mov_ref = cls._gen_ref("MOV")
            cursor.execute("""
                INSERT INTO gate_movements (
                    movement_reference, gate_id, entity_type, entity_reference_id, direction,
                    security_officer_id, verification_method, pass_id, entry_decision, denial_reason, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                mov_ref, payload.gate_id, payload.entity_type, payload.entity_reference_id, payload.direction,
                current_user.get("id"), payload.verification_method, payload.pass_id,
                payload.entry_decision, payload.denial_reason, payload.remarks
            ))
            mid = cursor.lastrowid
            cls._log_visitor_audit(conn, f"GATE_{payload.direction.upper()}", "gate_movements", mid, f"Movement {mov_ref} {payload.entity_type} {payload.direction} at gate {payload.gate_id}", current_user.get("id"))
            conn.commit()
            return {"id": mid, "movement_reference": mov_ref, "direction": payload.direction, "decision": payload.entry_decision}
        finally:
            conn.close()

    @classmethod
    def list_gate_movements(cls, gate_id: Optional[int] = None, entity_type: Optional[str] = None, direction: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM gate_movements WHERE 1=1"
            params = []
            if gate_id:
                query += " AND gate_id = ?"
                params.append(gate_id)
            if entity_type:
                query += " AND entity_type = ?"
                params.append(entity_type)
            if direction:
                query += " AND direction = ?"
                params.append(direction)
            query += " ORDER BY id DESC LIMIT ? OFFSET ?;"
            params.extend([limit, offset])
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- 7. Vehicles & Parking Management ---
    @classmethod
    def list_parking_zones(cls) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM parking_zones WHERE is_active = 1 ORDER BY zone_code ASC;")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_parking_zone(cls, payload: ParkingZoneCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO parking_zones (zone_code, zone_name, zone_type, total_slots, hostel_id, is_active)
                VALUES (?, ?, ?, ?, ?, 1);
            """, (payload.zone_code, payload.zone_name, payload.zone_type, payload.total_slots, payload.hostel_id))
            zid = cursor.lastrowid
            conn.commit()
            return {"id": zid, "zone_code": payload.zone_code, "status": "created"}
        finally:
            conn.close()

    @classmethod
    def list_parking_slots(cls, parking_zone_id: Optional[int] = None, available_only: bool = False) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM parking_slots WHERE 1=1"
            params = []
            if parking_zone_id:
                query += " AND parking_zone_id = ?"
                params.append(parking_zone_id)
            if available_only:
                query += " AND is_occupied = 0"
            query += " ORDER BY slot_code ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_parking_slot(cls, payload: ParkingSlotCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO parking_slots (slot_code, parking_zone_id, slot_type, is_occupied)
                VALUES (?, ?, ?, 0);
            """, (payload.slot_code, payload.parking_zone_id, payload.slot_type))
            sid = cursor.lastrowid
            conn.commit()
            return {"id": sid, "slot_code": payload.slot_code, "status": "created"}
        finally:
            conn.close()

    @classmethod
    def register_gate_vehicle(cls, payload: GateVehicleCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            masked_dl = cls._mask_id_proof(payload.driver_license_number) if payload.driver_license_number else None
            cursor.execute("""
                INSERT INTO gate_vehicles (
                    registration_number, vehicle_category, make_model, colour,
                    driver_name, driver_phone, driver_license_masked, visitor_id,
                    employee_id, pass_id, purpose, entry_gate_id, parking_slot_id, authorization_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Authorized');
            """, (
                payload.registration_number, payload.vehicle_category, payload.make_model, payload.colour,
                payload.driver_name, payload.driver_phone, masked_dl, payload.visitor_id,
                payload.employee_id, payload.pass_id, payload.purpose, payload.entry_gate_id,
                payload.parking_slot_id
            ))
            vid = cursor.lastrowid

            # If parking slot assigned, occupy it
            if payload.parking_slot_id:
                cursor.execute("UPDATE parking_slots SET is_occupied = 1, current_vehicle_id = ? WHERE id = ?;", (vid, payload.parking_slot_id))
                cursor.execute("""
                    UPDATE parking_zones SET occupied_slots = occupied_slots + 1
                    WHERE id = (SELECT parking_zone_id FROM parking_slots WHERE id = ?);
                """, (payload.parking_slot_id,))
                alloc_ref = cls._gen_ref("PARK")
                cursor.execute("""
                    INSERT INTO parking_allocations (allocation_reference, parking_slot_id, vehicle_id, allocated_by_user_id)
                    VALUES (?, ?, ?, ?);
                """, (alloc_ref, payload.parking_slot_id, vid, current_user.get("id")))

            # Record gate movement
            mov_ref = cls._gen_ref("MOV")
            cursor.execute("""
                INSERT INTO gate_movements (
                    movement_reference, gate_id, entity_type, entity_reference_id, direction,
                    security_officer_id, verification_method, entry_decision
                ) VALUES (?, ?, 'Vehicle', ?, 'Entry', ?, 'Manual_Desk', 'Allowed');
            """, (mov_ref, payload.entry_gate_id, vid, current_user.get("id")))

            cls._log_visitor_audit(conn, "VEHICLE_ENTRY", "gate_vehicles", vid, f"Registered vehicle {payload.registration_number}", current_user.get("id"))
            conn.commit()
            return {"id": vid, "registration_number": payload.registration_number, "status": "Authorized"}
        finally:
            conn.close()

    @classmethod
    def list_gate_vehicles(cls, status_filter: Optional[str] = None, vehicle_category: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM gate_vehicles WHERE 1=1"
            params = []
            if status_filter:
                query += " AND authorization_status = ?"
                params.append(status_filter)
            if vehicle_category:
                query += " AND vehicle_category = ?"
                params.append(vehicle_category)
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def record_vehicle_exit(cls, vehicle_id: int, exit_gate_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("SELECT * FROM gate_vehicles WHERE id = ?;", (vehicle_id,))
            veh = cursor.fetchone()
            if not veh:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle record not found.")

            cursor.execute("""
                UPDATE gate_vehicles
                SET exit_time = ?, exit_gate_id = ?, authorization_status = 'Exited', updated_at = ?
                WHERE id = ?;
            """, (now_str, exit_gate_id, now_str, vehicle_id))

            # Release parking slot if allocated
            if veh["parking_slot_id"]:
                cursor.execute("UPDATE parking_slots SET is_occupied = 0, current_vehicle_id = NULL WHERE id = ?;", (veh["parking_slot_id"],))
                cursor.execute("""
                    UPDATE parking_zones SET occupied_slots = MAX(0, occupied_slots - 1)
                    WHERE id = (SELECT parking_zone_id FROM parking_slots WHERE id = ?);
                """, (veh["parking_slot_id"],))
                cursor.execute("""
                    UPDATE parking_allocations SET status = 'Released', released_at = ?
                    WHERE vehicle_id = ? AND status = 'Active';
                """, (now_str, vehicle_id))

            # Record gate movement
            mov_ref = cls._gen_ref("MOV")
            cursor.execute("""
                INSERT INTO gate_movements (
                    movement_reference, gate_id, entity_type, entity_reference_id, direction,
                    security_officer_id, verification_method, entry_decision
                ) VALUES (?, ?, 'Vehicle', ?, 'Exit', ?, 'Manual_Desk', 'Allowed');
            """, (mov_ref, exit_gate_id, vehicle_id, current_user.get("id")))

            cls._log_visitor_audit(conn, "VEHICLE_EXIT", "gate_vehicles", vehicle_id, f"Vehicle {veh['registration_number']} exited via gate {exit_gate_id}", current_user.get("id"))
            conn.commit()
            return {"id": vehicle_id, "status": "Exited", "exit_time": now_str}
        finally:
            conn.close()

    @classmethod
    def allocate_parking_slot(cls, payload: ParkingAllocateRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT is_occupied FROM parking_slots WHERE id = ?;", (payload.parking_slot_id,))
            sl = cursor.fetchone()
            if not sl:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parking slot not found.")
            if sl["is_occupied"]:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Parking slot is already occupied.")

            cursor.execute("UPDATE parking_slots SET is_occupied = 1, current_vehicle_id = ? WHERE id = ?;", (payload.vehicle_id, payload.parking_slot_id))
            cursor.execute("""
                UPDATE parking_zones SET occupied_slots = occupied_slots + 1
                WHERE id = (SELECT parking_zone_id FROM parking_slots WHERE id = ?);
            """, (payload.parking_slot_id,))
            cursor.execute("UPDATE gate_vehicles SET parking_slot_id = ? WHERE id = ?;", (payload.parking_slot_id, payload.vehicle_id))

            alloc_ref = cls._gen_ref("PARK")
            cursor.execute("""
                INSERT INTO parking_allocations (allocation_reference, parking_slot_id, vehicle_id, allocated_by_user_id)
                VALUES (?, ?, ?, ?);
            """, (alloc_ref, payload.parking_slot_id, payload.vehicle_id, current_user.get("id")))
            conn.commit()
            return {"status": "Allocated", "allocation_reference": alloc_ref}
        finally:
            conn.close()

    @classmethod
    def release_parking_slot(cls, payload: ParkingReleaseRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("SELECT * FROM parking_allocations WHERE id = ?;", (payload.allocation_id,))
            alloc = cursor.fetchone()
            if not alloc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parking allocation not found.")

            cursor.execute("UPDATE parking_allocations SET status = 'Released', released_at = ? WHERE id = ?;", (now_str, payload.allocation_id))
            cursor.execute("UPDATE parking_slots SET is_occupied = 0, current_vehicle_id = NULL WHERE id = ?;", (alloc["parking_slot_id"],))
            cursor.execute("""
                UPDATE parking_zones SET occupied_slots = MAX(0, occupied_slots - 1)
                WHERE id = (SELECT parking_zone_id FROM parking_slots WHERE id = ?);
            """, (alloc["parking_slot_id"],))
            conn.commit()
            return {"status": "Released", "allocation_id": payload.allocation_id}
        finally:
            conn.close()

    # --- 8. Contractor & Personnel Management ---
    @classmethod
    def create_contractor_org(cls, payload: ContractorOrgCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO contractor_organizations (
                    org_code, name, trade_category, contact_person, contact_phone, contact_email,
                    license_number, contract_reference, contract_start_date, contract_end_date, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.org_code, payload.name, payload.trade_category, payload.contact_person,
                payload.contact_phone, payload.contact_email, payload.license_number,
                payload.contract_reference, payload.contract_start_date, payload.contract_end_date
            ))
            cid = cursor.lastrowid
            cls._log_visitor_audit(conn, "CONTRACTOR_ORG_CREATED", "contractor_organizations", cid, f"Created contractor org {payload.name}", current_user.get("id"))
            conn.commit()
            return {"id": cid, "org_code": payload.org_code, "status": "created"}
        finally:
            conn.close()

    @classmethod
    def list_contractor_orgs(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM contractor_organizations"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY name ASC;"
            cursor.execute(query)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_contractor_personnel(cls, payload: ContractorPersonnelCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            masked_id = cls._mask_id_proof(payload.id_document_number)
            cursor.execute("""
                INSERT INTO contractor_personnel (
                    badge_number, contractor_org_id, full_name, phone, id_document_type,
                    masked_id_number, trade_skill, safety_briefing_date, police_verification_status, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                payload.badge_number, payload.contractor_org_id, payload.full_name, payload.phone,
                payload.id_document_type, masked_id, payload.trade_skill,
                payload.safety_briefing_date, payload.police_verification_status
            ))
            pid = cursor.lastrowid
            cls._log_visitor_audit(conn, "CONTRACTOR_PERSONNEL_CREATED", "contractor_personnel", pid, f"Added personnel {payload.full_name}", current_user.get("id"))
            conn.commit()
            return {"id": pid, "badge_number": payload.badge_number, "status": "created"}
        finally:
            conn.close()

    @classmethod
    def list_contractor_personnel(cls, org_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM contractor_personnel WHERE is_active = 1"
            params = []
            if org_id:
                query += " AND contractor_org_id = ?"
                params.append(org_id)
            query += " ORDER BY full_name ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def create_contractor_permit(cls, payload: ContractorPermitCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            pref = cls._gen_ref("PERMIT-CON")
            cursor.execute("""
                INSERT INTO contractor_access_permits (
                    permit_reference, contractor_org_id, personnel_id, work_order_id,
                    authorized_areas, supervising_employee_id, valid_from, valid_until,
                    is_hazardous_work, safety_permit_reference, approval_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active');
            """, (
                pref, payload.contractor_org_id, payload.personnel_id, payload.work_order_id,
                payload.authorized_areas, payload.supervising_employee_id, payload.valid_from, payload.valid_until,
                1 if payload.is_hazardous_work else 0, payload.safety_permit_reference, current_user.get("id")
            ))
            pid = cursor.lastrowid
            cls._log_visitor_audit(conn, "CONTRACTOR_PERMIT_CREATED", "contractor_access_permits", pid, f"Issued permit {pref}", current_user.get("id"))
            conn.commit()
            return {"id": pid, "permit_reference": pref, "status": "Active"}
        finally:
            conn.close()

    @classmethod
    def list_contractor_permits(cls, org_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM contractor_access_permits WHERE 1=1"
            params = []
            if org_id:
                query += " AND contractor_org_id = ?"
                params.append(org_id)
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def record_contractor_attendance(cls, payload: ContractorAttendanceRecord, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            if payload.direction == "Entry":
                cursor.execute("""
                    INSERT INTO contractor_attendance (
                        personnel_id, permit_id, gate_id, entry_time, security_officer_id
                    ) VALUES (?, ?, ?, ?, ?);
                """, (payload.personnel_id, payload.permit_id, payload.gate_id, now_str, current_user.get("id")))
                att_id = cursor.lastrowid
                # Record gate movement
                mov_ref = cls._gen_ref("MOV")
                cursor.execute("""
                    INSERT INTO gate_movements (
                        movement_reference, gate_id, entity_type, entity_reference_id, direction,
                        security_officer_id, verification_method, entry_decision
                    ) VALUES (?, ?, 'Contractor', ?, 'Entry', ?, 'Manual_Desk', 'Allowed');
                """, (mov_ref, payload.gate_id, payload.personnel_id, current_user.get("id")))
                cls._log_visitor_audit(conn, "CONTRACTOR_ENTRY", "contractor_attendance", att_id, f"Contractor personnel {payload.personnel_id} entry logged", current_user.get("id"))
                conn.commit()
                return {"id": att_id, "direction": "Entry", "entry_time": now_str}
            else:
                cursor.execute("""
                    SELECT id, entry_time FROM contractor_attendance
                    WHERE personnel_id = ? AND permit_id = ? AND exit_time IS NULL
                    ORDER BY id DESC LIMIT 1;
                """, (payload.personnel_id, payload.permit_id))
                rec = cursor.fetchone()
                if not rec:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active open contractor attendance entry found.")

                # Calculate hours
                hours = 0.0
                try:
                    t1 = datetime.strptime(rec["entry_time"], "%Y-%m-%d %H:%M:%S")
                    t2 = datetime.strptime(now_str, "%Y-%m-%d %H:%M:%S")
                    hours = round((t2 - t1).total_seconds() / 3600.0, 2)
                except Exception:
                    hours = 1.0

                cursor.execute("""
                    UPDATE contractor_attendance
                    SET exit_time = ?, total_hours_worked = ?, supervisor_signoff_user_id = ?
                    WHERE id = ?;
                """, (now_str, hours, payload.supervisor_signoff_user_id or current_user.get("id"), rec["id"]))

                # Record gate movement
                mov_ref = cls._gen_ref("MOV")
                cursor.execute("""
                    INSERT INTO gate_movements (
                        movement_reference, gate_id, entity_type, entity_reference_id, direction,
                        security_officer_id, verification_method, entry_decision
                    ) VALUES (?, ?, 'Contractor', ?, 'Exit', ?, 'Manual_Desk', 'Allowed');
                """, (mov_ref, payload.gate_id, payload.personnel_id, current_user.get("id")))

                cls._log_visitor_audit(conn, "CONTRACTOR_EXIT", "contractor_attendance", rec["id"], f"Contractor personnel {payload.personnel_id} exit logged", current_user.get("id"))
                conn.commit()
                return {"id": rec["id"], "direction": "Exit", "exit_time": now_str, "total_hours": hours}
        finally:
            conn.close()

    @classmethod
    def list_contractor_attendance(cls, personnel_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM contractor_attendance WHERE 1=1"
            params = []
            if personnel_id:
                query += " AND personnel_id = ?"
                params.append(personnel_id)
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- 9. Delivery & Courier Management ---
    @classmethod
    def receive_delivery(cls, payload: DeliveryRecordCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            dref = cls._gen_ref("DEL")
            cursor.execute("""
                INSERT INTO delivery_records (
                    delivery_reference, courier_agency, tracking_number, delivery_person_name,
                    delivery_person_phone, recipient_type, recipient_student_id, recipient_user_id,
                    package_category, entry_gate_id, receiving_security_officer_id, storage_location, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Received_At_Gate');
            """, (
                dref, payload.courier_agency, payload.tracking_number, payload.delivery_person_name,
                payload.delivery_person_phone, payload.recipient_type, payload.recipient_student_id,
                payload.recipient_user_id, payload.package_category, payload.entry_gate_id,
                current_user.get("id"), payload.storage_location
            ))
            did = cursor.lastrowid

            # Gate movement
            mov_ref = cls._gen_ref("MOV")
            cursor.execute("""
                INSERT INTO gate_movements (
                    movement_reference, gate_id, entity_type, entity_reference_id, direction,
                    security_officer_id, verification_method, entry_decision
                ) VALUES (?, ?, 'Delivery', ?, 'Entry', ?, 'Manual_Desk', 'Allowed');
            """, (mov_ref, payload.entry_gate_id, did, current_user.get("id")))

            cls._log_visitor_audit(conn, "DELIVERY_RECEIVED", "delivery_records", did, f"Received parcel {dref} from {payload.courier_agency}", current_user.get("id"))
            conn.commit()
            return {"id": did, "delivery_reference": dref, "status": "Received_At_Gate"}
        finally:
            conn.close()

    @classmethod
    def list_deliveries(cls, status_filter: Optional[str] = None, recipient_student_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM delivery_records WHERE 1=1"
            params = []
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            if recipient_student_id:
                query += " AND recipient_student_id = ?"
                params.append(recipient_student_id)
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def collect_delivery(cls, delivery_id: int, payload: DeliveryCollectRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE delivery_records
                SET status = 'Collected', collected_at = ?, collected_by_name = ?,
                    collection_id_verified = ?
                WHERE id = ? AND status IN ('Received_At_Gate', 'Notified_Recipient');
            """, (now_str, payload.collected_by_name, 1 if payload.collection_id_verified else 0, delivery_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Delivery record not found or already collected.")
            cls._log_visitor_audit(conn, "DELIVERY_COLLECTED", "delivery_records", delivery_id, f"Collected delivery {delivery_id} by {payload.collected_by_name}", current_user.get("id"))
            conn.commit()
            return {"id": delivery_id, "status": "Collected", "collected_at": now_str}
        finally:
            conn.close()

    # --- 10. Visitor Restrictions & Denied Entry ---
    @classmethod
    def create_visitor_restriction(cls, payload: VisitorRestrictionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            rref = cls._gen_ref("RESTRICT")
            masked_id = cls._mask_id_proof(payload.id_number) if payload.id_number else None
            cursor.execute("""
                INSERT INTO visitor_restrictions (
                    restriction_reference, visitor_name, phone, masked_id_number, restriction_scope,
                    hostel_id, reason_for_restriction, severity, start_date, end_date, review_date,
                    authorized_by_user_id, appeal_status, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'None', 1);
            """, (
                rref, payload.visitor_name, payload.phone, masked_id, payload.restriction_scope,
                payload.hostel_id, payload.reason_for_restriction, payload.severity,
                payload.start_date, payload.end_date, payload.review_date, current_user.get("id")
            ))
            rid = cursor.lastrowid
            cls._log_visitor_audit(conn, "RESTRICTION_CREATED", "visitor_restrictions", rid, f"Placed restriction {rref} on {payload.visitor_name}", current_user.get("id"))
            conn.commit()
            return {"id": rid, "restriction_reference": rref, "severity": payload.severity, "status": "Active"}
        finally:
            conn.close()

    @classmethod
    def list_visitor_restrictions(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM visitor_restrictions"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY id DESC LIMIT 100;"
            cursor.execute(query)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def revoke_visitor_restriction(cls, restriction_id: int, revocation_reason: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE visitor_restrictions
                SET is_active = 0, appeal_status = 'Revoked', revocation_reason = ?, updated_at = ?
                WHERE id = ?;
            """, (revocation_reason, now_str, restriction_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restriction record not found.")
            cls._log_visitor_audit(conn, "RESTRICTION_REVOKED", "visitor_restrictions", restriction_id, f"Revoked restriction {restriction_id}: {revocation_reason}", current_user.get("id"))
            conn.commit()
            return {"id": restriction_id, "status": "Revoked"}
        finally:
            conn.close()

    # --- 11. Group Visits & Event Access ---
    @classmethod
    def create_group_visit(cls, payload: GroupVisitCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            gref = cls._gen_ref("GRP")
            cursor.execute("""
                INSERT INTO group_visits (
                    group_reference, event_title, organizing_body, lead_visitor_name,
                    lead_contact_phone, host_user_id, venue_location, scheduled_arrival,
                    scheduled_departure, approved_headcount, actual_headcount, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 'Scheduled');
            """, (
                gref, payload.event_title, payload.organizing_body, payload.lead_visitor_name,
                payload.lead_contact_phone, current_user.get("id"), payload.venue_location,
                payload.scheduled_arrival, payload.scheduled_departure, payload.approved_headcount
            ))
            gid = cursor.lastrowid

            if payload.attendees:
                for att in payload.attendees:
                    cursor.execute("""
                        INSERT INTO group_visit_attendees (group_visit_id, attendee_name, phone, institution_or_org, is_checked_in)
                        VALUES (?, ?, ?, ?, 0);
                    """, (gid, att.get("name", "Guest"), att.get("phone", ""), att.get("org", "")))

            cls._log_visitor_audit(conn, "GROUP_VISIT_SCHEDULED", "group_visits", gid, f"Scheduled group visit {gref}", current_user.get("id"))
            conn.commit()
            return {"id": gid, "group_reference": gref, "status": "Scheduled"}
        finally:
            conn.close()

    @classmethod
    def list_group_visits(cls, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM group_visits WHERE 1=1"
            params = []
            if status_filter:
                query += " AND status = ?"
                params.append(status_filter)
            query += " ORDER BY id DESC LIMIT 50;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def checkin_group_attendee(cls, attendee_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("SELECT * FROM group_visit_attendees WHERE id = ?;", (attendee_id,))
            att = cursor.fetchone()
            if not att:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group attendee not found.")

            cursor.execute("""
                UPDATE group_visit_attendees
                SET is_checked_in = 1, check_in_time = ?
                WHERE id = ?;
            """, (now_str, attendee_id))

            cursor.execute("""
                UPDATE group_visits
                SET actual_headcount = actual_headcount + 1, status = 'Active_Inside'
                WHERE id = ?;
            """, (att["group_visit_id"],))

            # Gate movement
            mov_ref = cls._gen_ref("MOV")
            cursor.execute("""
                INSERT INTO gate_movements (
                    movement_reference, gate_id, entity_type, entity_reference_id, direction,
                    security_officer_id, verification_method, entry_decision
                ) VALUES (?, 1, 'Group_Attendee', ?, 'Entry', ?, 'Manual_Desk', 'Allowed');
            """, (mov_ref, attendee_id, current_user.get("id")))

            cls._log_visitor_audit(conn, "GROUP_ATTENDEE_CHECKIN", "group_visit_attendees", attendee_id, f"Checked in attendee {att['attendee_name']}", current_user.get("id"))
            conn.commit()
            return {"id": attendee_id, "status": "Checked_In", "check_in_time": now_str}
        finally:
            conn.close()

    # --- 12. Emergency Visitor Accountability Snapshot ---
    @classmethod
    def capture_emergency_snapshot(cls, payload: EmergencySnapshotTrigger, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

            # 1. Count active visitors inside
            cursor.execute("SELECT COUNT(*) as c FROM visitor_passes WHERE pass_status = 'Checked_In';")
            v_cnt = cursor.fetchone()["c"]
            # Fallback legacy check
            cursor.execute("SELECT COUNT(*) as c FROM visitor_logs WHERE status = 'Checked_In' AND check_out_time IS NULL;")
            v_cnt_legacy = cursor.fetchone()["c"]
            total_visitors = max(v_cnt, v_cnt_legacy)

            # 2. Count contractors inside
            cursor.execute("SELECT COUNT(*) as c FROM contractor_attendance WHERE exit_time IS NULL;")
            total_contractors = cursor.fetchone()["c"]

            # 3. Count uncollected delivery personnel / packages at gate
            cursor.execute("SELECT COUNT(*) as c FROM delivery_records WHERE status = 'Received_At_Gate';")
            total_delivery = cursor.fetchone()["c"]

            # 4. Count group attendees inside
            cursor.execute("SELECT COUNT(*) as c FROM group_visit_attendees WHERE is_checked_in = 1 AND check_out_time IS NULL;")
            total_group = cursor.fetchone()["c"]

            grand_total = total_visitors + total_contractors + total_delivery + total_group
            sref = cls._gen_ref("EMG-VIS")

            details = {
                "visitors_inside": total_visitors,
                "contractors_inside": total_contractors,
                "delivery_personnel_inside": total_delivery,
                "group_attendees_inside": total_group,
                "grand_total_inside": grand_total,
                "trigger_reason": payload.reason or "Routine Safety Audit",
                "triggered_by": current_user.get("username", "Security"),
                "captured_at": now_str
            }

            cursor.execute("""
                INSERT INTO emergency_visitor_snapshots (
                    snapshot_reference, captured_at, triggered_by_user_id,
                    total_visitors_inside, total_contractors_inside, total_delivery_inside,
                    total_group_attendees_inside, grand_total_inside, data_completeness_rating, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Complete_Verified', ?);
            """, (
                sref, now_str, current_user.get("id"),
                total_visitors, total_contractors, total_delivery, total_group, grand_total, json.dumps(details)
            ))
            sid = cursor.lastrowid
            cls._log_visitor_audit(conn, "EMERGENCY_SNAPSHOT", "emergency_visitor_snapshots", sid, f"Captured snapshot {sref} with {grand_total} persons", current_user.get("id"))
            conn.commit()
            return {
                "id": sid,
                "snapshot_reference": sref,
                "captured_at": now_str,
                "grand_total_inside": grand_total,
                "data_completeness_rating": "Complete_Verified",
                "details": details
            }
        finally:
            conn.close()

    @classmethod
    def list_emergency_snapshots(cls, limit: int = 20) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM emergency_visitor_snapshots ORDER BY id DESC LIMIT ?;", (limit,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # =========================================================================
    # 20 ANALYTICAL REPORTS
    # =========================================================================

    @classmethod
    def report_daily_visitor_log(cls, start_date: str, end_date: str) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DATE(created_at) as visit_date, COUNT(*) as total_visits,
                       SUM(CASE WHEN pass_status = 'Checked_In' THEN 1 ELSE 0 END) as checked_in_count,
                       SUM(CASE WHEN pass_status = 'Completed' THEN 1 ELSE 0 END) as completed_count
                FROM visitor_passes
                WHERE DATE(created_at) BETWEEN ? AND ?
                GROUP BY DATE(created_at) ORDER BY visit_date ASC;
            """, (start_date, end_date))
            rows = [dict(r) for r in cursor.fetchall()]
            return {"report": "Daily Visitor Log Report", "start_date": start_date, "end_date": end_date, "data": rows}
        finally:
            conn.close()

    @classmethod
    def report_host_wise_distribution(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT host_type, COUNT(*) as pass_count
                FROM visitor_passes
                GROUP BY host_type;
            """)
            return {"report": "Host-Wise Visitor Distribution", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_overdue_curfew_violations(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT vp.id, vp.pass_number, vp.valid_until, v.name as visitor_name, v.phone
                FROM visitor_passes vp
                LEFT JOIN visitors v ON v.id = vp.visitor_id
                WHERE vp.pass_status = 'Checked_In' AND vp.valid_until < datetime('now');
            """)
            return {"report": "Overdue & Curfew Violation Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_peak_hours(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT strftime('%H', timestamp) as hour_of_day, direction, COUNT(*) as movement_count
                FROM gate_movements
                GROUP BY hour_of_day, direction
                ORDER BY hour_of_day ASC;
            """)
            return {"report": "Peak Entry/Exit Hours Analysis", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_category_breakdown(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT vc.name as category_name, COUNT(vp.id) as pass_count
                FROM visitor_categories vc
                LEFT JOIN visitor_passes vp ON vp.category_id = vc.id
                GROUP BY vc.id;
            """)
            return {"report": "Visitor Category Breakdown", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_gate_volume(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT cg.gate_code, cg.gate_name, gm.direction, COUNT(gm.id) as movement_count
                FROM campus_gates cg
                LEFT JOIN gate_movements gm ON gm.gate_id = cg.id
                GROUP BY cg.id, gm.direction;
            """)
            return {"report": "Gate-Wise Movement Volume", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_vehicle_parking_utilization(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT pz.zone_code, pz.zone_name, pz.total_slots, pz.occupied_slots,
                       ROUND((pz.occupied_slots * 100.0 / MAX(pz.total_slots, 1)), 2) as utilization_pct
                FROM parking_zones pz;
            """)
            return {"report": "Vehicle Entry & Parking Utilization Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_overnight_stays(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT vp.pass_number, vp.valid_from, vp.valid_until, v.name as visitor_name
                FROM visitor_passes vp
                LEFT JOIN visitors v ON v.id = vp.visitor_id
                WHERE (strftime('%s', vp.valid_until) - strftime('%s', vp.valid_from)) > 86400;
            """)
            return {"report": "Overnight / Extended Stay Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_contractor_attendance(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT co.name as contractor_name, cp.full_name as personnel_name,
                       COUNT(ca.id) as total_visits, SUM(COALESCE(ca.total_hours_worked, 0)) as total_hours
                FROM contractor_personnel cp
                JOIN contractor_organizations co ON co.id = cp.contractor_org_id
                LEFT JOIN contractor_attendance ca ON ca.personnel_id = cp.id
                GROUP BY cp.id;
            """)
            return {"report": "Contractor Daily Attendance Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_contractor_permits(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT cap.permit_reference, cap.status, cap.valid_until, co.name as contractor_name, cp.full_name
                FROM contractor_access_permits cap
                JOIN contractor_organizations co ON co.id = cap.contractor_org_id
                JOIN contractor_personnel cp ON cp.id = cap.personnel_id;
            """)
            return {"report": "Contractor Active Permits & Expiry Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_delivery_throughput(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT courier_agency, package_category, COUNT(*) as package_count,
                       SUM(CASE WHEN status = 'Collected' THEN 1 ELSE 0 END) as collected_count
                FROM delivery_records
                GROUP BY courier_agency, package_category;
            """)
            return {"report": "Delivery & Courier Throughput Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_uncollected_parcels(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT delivery_reference, courier_agency, package_category, arrival_time, storage_location
                FROM delivery_records
                WHERE status = 'Received_At_Gate';
            """)
            return {"report": "Uncollected Parcel Ageing Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_denied_entries(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT movement_reference, entity_type, denial_reason, timestamp, remarks
                FROM gate_movements
                WHERE entry_decision = 'Denied';
            """)
            return {"report": "Denied Entry & Security Restriction Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_group_visits(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT group_reference, event_title, organizing_body, approved_headcount, actual_headcount, status
                FROM group_visits;
            """)
            return {"report": "Group Visit & Event Headcount Report", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_id_verification_compliance(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id_document_type, verification_status, COUNT(*) as count
                FROM visitor_id_verifications
                GROUP BY id_document_type, verification_status;
            """)
            return {"report": "Identity Verification Compliance & Bypass Audit", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_average_duration(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT vc.name as category_name,
                       AVG(CASE WHEN vl.check_out_time IS NOT NULL THEN (strftime('%s', vl.check_out_time) - strftime('%s', vl.check_in_time)) / 60.0 ELSE NULL END) as avg_duration_minutes
                FROM visitor_logs vl
                JOIN visitors v ON v.id = vl.visitor_id
                LEFT JOIN visitor_passes vp ON vp.visitor_id = v.id
                LEFT JOIN visitor_categories vc ON vc.id = vp.category_id
                GROUP BY vc.id;
            """)
            return {"report": "Average Visit Duration by Category", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_emergency_roll_call(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, snapshot_reference, captured_at, grand_total_inside, data_completeness_rating, details_json
                FROM emergency_visitor_snapshots
                ORDER BY id DESC LIMIT 1;
            """)
            row = cursor.fetchone()
            return {"report": "Emergency Evacuation Visitor Roll-Call", "latest_snapshot": dict(row) if row else None}
        finally:
            conn.close()

    @classmethod
    def report_frequent_visitors(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT v.id, v.name, v.phone, COUNT(vl.id) as visit_count
                FROM visitors v
                JOIN visitor_logs vl ON vl.visitor_id = v.id
                GROUP BY v.id
                ORDER BY visit_count DESC LIMIT 20;
            """)
            return {"report": "Frequent Visitor Pattern Analysis", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_watchlist_matches(cls) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT restriction_reference, visitor_name, phone, severity, reason_for_restriction, is_active
                FROM visitor_restrictions;
            """)
            return {"report": "High-Risk / Watchlist Match Audit", "data": [dict(r) for r in cursor.fetchall()]}
        finally:
            conn.close()

    @classmethod
    def report_monthly_security_summary(cls, month_str: Optional[str] = None) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT
                    (SELECT COUNT(*) FROM visitor_passes) as total_passes_issued,
                    (SELECT COUNT(*) FROM gate_movements) as total_gate_movements,
                    (SELECT COUNT(*) FROM gate_vehicles) as total_vehicles_registered,
                    (SELECT COUNT(*) FROM contractor_attendance) as total_contractor_shifts,
                    (SELECT COUNT(*) FROM delivery_records) as total_deliveries,
                    (SELECT COUNT(*) FROM visitor_restrictions WHERE is_active = 1) as active_restrictions;
            """)
            row = cursor.fetchone()
            return {"report": "Monthly Executive Security & Ingress-Egress Summary", "summary": dict(row) if row else {}}
        finally:
            conn.close()
