"""Checkin, Checkout, Departmental Clearance & No-Dues Management Service.

Enterprise Phase 10 Subsystem:
- Pre-checkin validation & 11-point verification checklist.
- Digital physical check-in confirmation & occupancy activation.
- 10-state check-out lifecycle with Poka-Yoke clearance gating.
- Multi-department clearance engine (Hostel, Finance, Inventory, Library, IT, Security).
- Live financial dues calculation & invoice integration.
- Post-departure room/bed exit inspection & damage assessment.
- Atomic bed release via authoritative AllocationService.checkout_allocation.
- Cryptographic No-Dues certificate generation (SHA-256 verification hash).
- Temporary departure vs permanent checkout isolation.
- 15 Standard operational reports (JSON & CSV).
"""

import io
import csv
import json
import uuid
import hashlib
import logging
import sqlite3
from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Any, Union
from fastapi import HTTPException, status

from backend.app.models.checkin_checkout_dto import (
    CheckinCreate, CheckinVerificationItemUpdate, CheckinConfirmRequest,
    CheckoutCreate, CheckoutReviewAction, ClearanceItemUpdate,
    ExitInspectionCreate, FinalCheckoutExecution,
    TemporaryDepartureCreate, TemporaryReturnConfirm
)
from backend.app.services.allocation_service import AllocationService

logger = logging.getLogger("hms_app")


class CheckinCheckoutService:

    CHECKLIST_TEMPLATE = [
        ("student_identity", "Student Identity & Biometric Verification", 1),
        ("photograph", "Photograph & Profile Verification", 1),
        ("admission_confirmation", "Admission & Enrollment Confirmation", 1),
        ("student_id_card", "Student ID Card Verification", 1),
        ("guardian_info", "Guardian & Emergency Contact Verification", 1),
        ("allocation_verification", "Room & Bed Allotment Order Verification", 1),
        ("required_documents", "Mandatory Institutional Document Verification", 1),
        ("fee_payment", "Hostel Fee & Security Deposit Payment Verification", 1),
        ("room_readiness", "Room Operational & Cleanliness Confirmation", 1),
        ("bed_readiness", "Bed Frame & Mattress Readiness Confirmation", 1),
        ("inventory_handover", "Room Key & Fixtures Handover", 1),
    ]

    DEPARTMENTS_TEMPLATE = [
        "Hostel Administration",
        "Finance and Accounts",
        "Inventory and Assets",
        "Library",
        "IT Administration",
        "Security",
    ]

    @staticmethod
    def _resolve_student(cursor: sqlite3.Cursor, identifier: Union[int, str]) -> sqlite3.Row:
        """Resolve a student record by numeric ID or student_id string."""
        if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
            row = cursor.execute("SELECT * FROM students WHERE id = ?;", (int(identifier),)).fetchone()
            if row:
                return row
        row = cursor.execute("SELECT * FROM students WHERE student_id = ?;", (str(identifier).strip(),)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Student '{identifier}' not found.")
        return row

    # =========================================================================
    # 1. STUDENT CHECK-IN MANAGEMENT
    # =========================================================================

    @classmethod
    def schedule_checkin(
        cls,
        conn: sqlite3.Connection,
        data: CheckinCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Schedule or initiate student check-in with pre-checkin validation."""
        cursor = conn.cursor()
        student = cls._resolve_student(cursor, data.student_id)

        # 1. Validate student is active/admitted
        if student["status"] not in ("Active", "Enrolled", "Admitted"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Pre-Checkin Validation Failed: Student #{student['student_id']} status is '{student['status']}' (Must be Active/Admitted)."
            )

        # 2. Retrieve student's active allocation
        if data.allocation_id:
            alloc = cursor.execute("""
                SELECT ra.*, r.room_number, b.bed_number, b.status AS bed_status,
                       h.id AS hostel_id, h.name AS hostel_name
                FROM room_allocations ra
                JOIN beds b ON ra.bed_id = b.id
                JOIN rooms r ON b.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bl ON f.building_id = bl.id
                JOIN hostels h ON bl.hostel_id = h.id
                WHERE ra.id = ? AND ra.student_id = ? AND ra.allocation_status = 'Active';
            """, (data.allocation_id, student["id"])).fetchone()
        else:
            alloc = cursor.execute("""
                SELECT ra.*, r.room_number, b.bed_number, b.status AS bed_status,
                       h.id AS hostel_id, h.name AS hostel_name
                FROM room_allocations ra
                JOIN beds b ON ra.bed_id = b.id
                JOIN rooms r ON b.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bl ON f.building_id = bl.id
                JOIN hostels h ON bl.hostel_id = h.id
                WHERE ra.student_id = ? AND ra.allocation_status = 'Active'
                ORDER BY ra.id DESC LIMIT 1;
            """, (student["id"],)).fetchone()

        if not alloc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Pre-Checkin Validation Failed: Student #{student['student_id']} does not have an active room allocation."
            )

        # 3. Check for existing active check-in record
        existing = cursor.execute("""
            SELECT id, checkin_code, checkin_status FROM accommodation_checkins
            WHERE student_id = ? AND allocation_id = ? AND checkin_status IN ('Scheduled', 'Arrived', 'Verified');
        """, (student["id"], alloc["id"])).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Active check-in record '{existing['checkin_code']}' already exists for this allocation ({existing['checkin_status']})."
            )

        # 4. Generate check-in code
        code = f"HMS-CHK-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

        cursor.execute("""
            INSERT INTO accommodation_checkins (
                checkin_code, student_id, allocation_id, hostel_id, room_id, bed_id,
                checkin_type, scheduled_date, verification_status, checkin_status,
                remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', 'Scheduled', ?);
        """, (
            code, student["id"], alloc["id"], alloc["hostel_id"], alloc["room_id"], alloc["bed_id"],
            data.checkin_type, data.scheduled_date, data.remarks
        ))
        checkin_id = cursor.lastrowid

        # 5. Initialize verification checklist items
        for key, title, mandatory in cls.CHECKLIST_TEMPLATE:
            cursor.execute("""
                INSERT INTO checkin_verification_items (
                    checkin_id, item_key, title, is_mandatory, status
                ) VALUES (?, ?, ?, ?, 'Pending');
            """, (checkin_id, key, title, mandatory))

        conn.commit()
        return cls.get_checkin_by_id(conn, checkin_id)

    @classmethod
    def get_checkin_by_id(cls, conn: sqlite3.Connection, checkin_id: int) -> Dict[str, Any]:
        """Retrieve complete check-in details with verification checklist."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT c.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   s.branch AS academic_branch,
                   h.name AS hostel_name,
                   r.room_number,
                   b.bed_number,
                   u.username AS verified_by_username
            FROM accommodation_checkins c
            JOIN students s ON c.student_id = s.id
            JOIN hostels h ON c.hostel_id = h.id
            JOIN rooms r ON c.room_id = r.id
            JOIN beds b ON c.bed_id = b.id
            LEFT JOIN users u ON c.verified_by_user_id = u.id
            WHERE c.id = ?;
        """, (checkin_id,)).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail=f"Check-in record #{checkin_id} not found.")

        data = dict(row)
        items = cursor.execute("""
            SELECT v.*, u.username AS verified_by_username
            FROM checkin_verification_items v
            LEFT JOIN users u ON v.verified_by_user_id = u.id
            WHERE v.checkin_id = ?
            ORDER BY v.id ASC;
        """, (checkin_id,)).fetchall()
        data["verification_items"] = [dict(i) for i in items]
        return data

    @classmethod
    def update_verification_item(
        cls,
        conn: sqlite3.Connection,
        checkin_id: int,
        item: CheckinVerificationItemUpdate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Update an individual checklist verification item."""
        cursor = conn.cursor()
        checkin = cls.get_checkin_by_id(conn, checkin_id)

        cursor.execute("""
            UPDATE checkin_verification_items
            SET status = ?, remarks = ?, verified_by_user_id = ?, verified_at = CURRENT_TIMESTAMP
            WHERE checkin_id = ? AND item_key = ?;
        """, (item.status, item.remarks, actor_user_id, checkin_id, item.item_key))

        # Check overall verification status
        items = cursor.execute("""
            SELECT is_mandatory, status FROM checkin_verification_items WHERE checkin_id = ?;
        """, (checkin_id,)).fetchall()

        all_mandatory_verified = all(
            r["status"] in ("Verified", "Not_Applicable") for r in items if r["is_mandatory"] == 1
        )
        any_rejected = any(r["status"] == "Rejected" for r in items)

        new_ver_status = "In_Progress"
        if any_rejected:
            new_ver_status = "Rejected"
        elif all_mandatory_verified:
            new_ver_status = "Verified"

        cursor.execute("""
            UPDATE accommodation_checkins
            SET verification_status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_ver_status, checkin_id))

        conn.commit()
        return cls.get_checkin_by_id(conn, checkin_id)

    @classmethod
    def confirm_checkin(
        cls,
        conn: sqlite3.Connection,
        checkin_id: int,
        req: CheckinConfirmRequest,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Confirm student physical check-in and update occupancy."""
        cursor = conn.cursor()
        checkin = cls.get_checkin_by_id(conn, checkin_id)

        if checkin["checkin_status"] == "Completed":
            raise HTTPException(status_code=400, detail="Check-in has already been completed.")

        # Mandatory Pre-Checkin Verification Guard
        unverified_mandatory = [
            it["title"] for it in checkin["verification_items"]
            if it["is_mandatory"] == 1 and it["status"] not in ("Verified", "Not_Applicable")
        ]
        if unverified_mandatory:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Pre-Checkin Validation Blocked: Pending mandatory verification items: {', '.join(unverified_mandatory)}"
            )

        today_str = date.today().isoformat()
        now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 1. Update check-in record
        cursor.execute("""
            UPDATE accommodation_checkins
            SET checkin_status = 'Completed',
                verification_status = 'Verified',
                actual_checkin_time = ?,
                verified_by_user_id = ?,
                remarks = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (now_dt, actor_user_id, req.remarks, checkin_id))

        # 2. Update room_allocations.checkin_date
        cursor.execute("""
            UPDATE room_allocations
            SET checkin_date = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (today_str, checkin["allocation_id"]))

        # 3. Record in checkin_confirmations table
        cursor.execute("""
            INSERT INTO checkin_confirmations (
                allocation_id, student_id, expected_checkin_date, actual_checkin_date,
                status, verified_by_user_id, remarks
            ) VALUES (?, ?, ?, ?, 'Checked In', ?, ?);
        """, (checkin["allocation_id"], checkin["student_id"], checkin["scheduled_date"], today_str, actor_user_id, req.remarks))

        # 4. Audit Log
        cursor.execute("""
            INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details)
            VALUES (?, 'staff', 'STUDENT_CHECKIN_CONFIRMED', 'accommodation_checkins', ?, ?);
        """, (
            actor_user_id, str(checkin_id),
            f"Physical check-in confirmed for student #{checkin['student_enrollment']} in Bed #{checkin['bed_number']}"
        ))

        conn.commit()
        return cls.get_checkin_by_id(conn, checkin_id)

    @classmethod
    def list_checkins(
        cls,
        conn: sqlite3.Connection,
        hostel_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        student_id: Optional[Union[int, str]] = None,
        date_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List checkin records with filters."""
        cursor = conn.cursor()
        query = """
            SELECT c.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name,
                   r.room_number,
                   b.bed_number
            FROM accommodation_checkins c
            JOIN students s ON c.student_id = s.id
            JOIN hostels h ON c.hostel_id = h.id
            JOIN rooms r ON c.room_id = r.id
            JOIN beds b ON c.bed_id = b.id
            WHERE 1=1
        """
        params: List[Any] = []
        if hostel_id:
            query += " AND c.hostel_id = ?"
            params.append(hostel_id)
        if status_filter:
            query += " AND c.checkin_status = ?"
            params.append(status_filter)
        if date_filter:
            query += " AND c.scheduled_date = ?"
            params.append(date_filter)
        if student_id:
            stu = cls._resolve_student(cursor, student_id)
            query += " AND c.student_id = ?"
            params.append(stu["id"])

        query += " ORDER BY c.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    # =========================================================================
    # 2. STUDENT CHECK-OUT & CLEARANCE MANAGEMENT
    # =========================================================================

    @classmethod
    def initiate_checkout(
        cls,
        conn: sqlite3.Connection,
        data: CheckoutCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Initiate student check-out request with multi-department clearance routing."""
        cursor = conn.cursor()
        student = cls._resolve_student(cursor, data.student_id)

        # 1. Retrieve active allocation
        alloc = cursor.execute("""
            SELECT ra.*, r.room_number, b.bed_number, h.id AS hostel_id, h.name AS hostel_name
            FROM room_allocations ra
            JOIN beds b ON ra.bed_id = b.id
            JOIN rooms r ON b.room_id = r.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            WHERE ra.student_id = ? AND ra.allocation_status = 'Active'
            ORDER BY ra.id DESC LIMIT 1;
        """, (student["id"],)).fetchone()

        if not alloc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Check-Out Initiation Failed: Student #{student['student_id']} does not have an active room allocation."
            )

        # 2. Check for active existing checkout request
        existing = cursor.execute("""
            SELECT id, checkout_code, status FROM accommodation_checkouts
            WHERE student_id = ? AND status NOT IN ('Checked Out', 'Cancelled', 'Rejected');
        """, (student["id"],)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Active checkout request '{existing['checkout_code']}' already in progress (Status: {existing['status']})."
            )

        # 3. Generate checkout code
        checkout_code = f"HMS-OUT-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

        cursor.execute("""
            INSERT INTO accommodation_checkouts (
                checkout_code, student_id, allocation_id, hostel_id, room_id, bed_id,
                checkout_category, requested_departure_date, expected_departure_date,
                initiator_user_id, reason, status, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?);
        """, (
            checkout_code, student["id"], alloc["id"], alloc["hostel_id"], alloc["room_id"], alloc["bed_id"],
            data.checkout_category, data.requested_departure_date, data.expected_departure_date,
            actor_user_id, data.reason, data.remarks
        ))
        checkout_id = cursor.lastrowid

        # 4. Initialize 6 Departmental Clearances
        # Check actual financial dues for Finance & Accounts
        dues_row = cursor.execute("""
            SELECT SUM(total_amount_paise + fine_amount_paise - discount_amount_paise - paid_amount_paise) AS total_unpaid_paise
            FROM invoices
            WHERE student_id = ? AND status IN ('Pending', 'Partially_Paid', 'Overdue');
        """, (student["id"],)).fetchone()
        unpaid_dues_paise = dues_row["total_unpaid_paise"] or 0 if dues_row else 0

        for dept in cls.DEPARTMENTS_TEMPLATE:
            dept_dues = unpaid_dues_paise if dept == "Finance and Accounts" else 0
            dept_status = "Pending"
            obligations = f"Outstanding unpaid fee invoices: ₹{dept_dues / 100:.2f}" if dept_dues > 0 else None
            cursor.execute("""
                INSERT INTO checkout_departmental_clearances (
                    checkout_id, department, is_mandatory, status, pending_obligations, outstanding_dues_paise
                ) VALUES (?, ?, 1, ?, ?, ?);
            """, (checkout_id, dept, dept_status, obligations, dept_dues))

        conn.commit()
        return cls.get_checkout_by_id(conn, checkout_id)

    @classmethod
    def get_checkout_by_id(cls, conn: sqlite3.Connection, checkout_id: int) -> Dict[str, Any]:
        """Fetch complete check-out request, clearances, inspection, and certificate."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT co.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   s.branch AS academic_branch,
                   h.name AS hostel_name,
                   r.room_number,
                   b.bed_number,
                   u.username AS initiator_username,
                   fa.username AS final_approved_by_username
            FROM accommodation_checkouts co
            JOIN students s ON co.student_id = s.id
            JOIN hostels h ON co.hostel_id = h.id
            JOIN rooms r ON co.room_id = r.id
            JOIN beds b ON co.bed_id = b.id
            LEFT JOIN users u ON co.initiator_user_id = u.id
            LEFT JOIN users fa ON co.final_approved_by_user_id = fa.id
            WHERE co.id = ?;
        """, (checkout_id,)).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail=f"Check-out record #{checkout_id} not found.")

        data = dict(row)

        # Departmental clearances
        clearances = cursor.execute("""
            SELECT c.*, u.username AS cleared_by_username, w.username AS waived_by_username
            FROM checkout_departmental_clearances c
            LEFT JOIN users u ON c.cleared_by_user_id = u.id
            LEFT JOIN users w ON c.waived_by_user_id = w.id
            WHERE c.checkout_id = ?
            ORDER BY c.id ASC;
        """, (checkout_id,)).fetchall()
        data["departmental_clearances"] = [dict(c) for c in clearances]

        # Exit inspection
        inspection = cursor.execute("""
            SELECT i.*, u.username AS inspector_username
            FROM checkout_exit_inspections i
            LEFT JOIN users u ON i.inspector_user_id = u.id
            WHERE i.checkout_id = ?
            ORDER BY i.id DESC LIMIT 1;
        """, (checkout_id,)).fetchone()
        data["exit_inspection"] = dict(inspection) if inspection else None

        # No-Dues Certificate
        cert = cursor.execute("""
            SELECT c.*, u.username AS issued_by_username
            FROM no_dues_certificates c
            LEFT JOIN users u ON c.issued_by_user_id = u.id
            WHERE c.checkout_id = ?;
        """, (checkout_id,)).fetchone()
        data["no_dues_certificate"] = dict(cert) if cert else None

        return data

    @classmethod
    def review_checkout_action(
        cls,
        conn: sqlite3.Connection,
        checkout_id: int,
        action_data: CheckoutReviewAction,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Review checkout request (Send to Clearance, Reject, Cancel)."""
        cursor = conn.cursor()
        checkout = cls.get_checkout_by_id(conn, checkout_id)

        if checkout["status"] in ("Checked Out", "Cancelled", "Rejected"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot alter check-out record in terminal status '{checkout['status']}'."
            )

        new_status = checkout["status"]
        if action_data.action in ("Approve_Review", "Send_For_Clearance"):
            new_status = "Clearance Pending"
        elif action_data.action == "Reject":
            if not action_data.remarks:
                raise HTTPException(status_code=400, detail="Rejection reason is required.")
            new_status = "Rejected"
        elif action_data.action == "Cancel":
            new_status = "Cancelled"
        else:
            raise HTTPException(status_code=400, detail=f"Unknown action '{action_data.action}'.")

        cursor.execute("""
            UPDATE accommodation_checkouts
            SET status = ?, rejection_reason = ?, remarks = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_status, action_data.remarks if new_status == "Rejected" else None, action_data.remarks, checkout_id))

        conn.commit()
        return cls.get_checkout_by_id(conn, checkout_id)

    @classmethod
    def update_clearance_item(
        cls,
        conn: sqlite3.Connection,
        checkout_id: int,
        clearance_data: ClearanceItemUpdate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Update departmental clearance status (Cleared, Blocked, Waived, Rejected)."""
        cursor = conn.cursor()
        checkout = cls.get_checkout_by_id(conn, checkout_id)

        if checkout["status"] in ("Checked Out", "Cancelled", "Rejected"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot update clearances for check-out in status '{checkout['status']}'."
            )

        if clearance_data.status == "Waived" and not clearance_data.waiver_justification:
            raise HTTPException(
                status_code=400,
                detail="Mandatory justification is required to waive departmental clearance."
            )

        outstanding_paise = int(round((clearance_data.outstanding_dues or 0.0) * 100))

        cursor.execute("""
            UPDATE checkout_departmental_clearances
            SET status = ?,
                pending_obligations = ?,
                outstanding_dues_paise = ?,
                remarks = ?,
                waiver_justification = ?,
                cleared_by_user_id = ?,
                cleared_at = CURRENT_TIMESTAMP,
                waived_by_user_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE checkout_id = ? AND department = ?;
        """, (
            clearance_data.status,
            clearance_data.pending_obligations,
            outstanding_paise,
            clearance_data.remarks,
            clearance_data.waiver_justification,
            actor_user_id,
            actor_user_id if clearance_data.status == "Waived" else None,
            checkout_id,
            clearance_data.department
        ))

        # Check if all 6 clearances are Cleared or Waived
        all_clear = cursor.execute("""
            SELECT department, status FROM checkout_departmental_clearances WHERE checkout_id = ?;
        """, (checkout_id,)).fetchall()

        all_completed = all(c["status"] in ("Cleared", "Waived") for c in all_clear)
        has_inspection = cursor.execute("""
            SELECT id FROM checkout_exit_inspections WHERE checkout_id = ?;
        """, (checkout_id,)).fetchone()

        if all_completed:
            next_status = "Ready for Final Approval" if has_inspection else "Inspection Pending"
            cursor.execute("""
                UPDATE accommodation_checkouts
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (next_status, checkout_id))

        conn.commit()
        return cls.get_checkout_by_id(conn, checkout_id)

    @classmethod
    def record_exit_inspection(
        cls,
        conn: sqlite3.Connection,
        data: ExitInspectionCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Record post-departure room and bed exit inspection."""
        cursor = conn.cursor()
        checkout = cls.get_checkout_by_id(conn, data.checkout_id)

        if checkout["status"] in ("Checked Out", "Cancelled", "Rejected"):
            raise HTTPException(status_code=400, detail=f"Cannot inspect checkout in '{checkout['status']}' status.")

        code = f"HMS-EXI-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        est_paise = int(round((data.estimated_charge or 0.0) * 100))
        app_paise = int(round((data.approved_charge or 0.0) * 100))
        charge_st = "Approved" if app_paise > 0 else ("Pending_Approval" if est_paise > 0 else "None")

        cursor.execute("""
            INSERT INTO checkout_exit_inspections (
                checkout_id, inspection_code, room_id, bed_id, inspector_user_id,
                inspection_date, condition_assessment, furniture_condition, electrical_condition,
                civil_sanitary_condition, cleanliness_status, keys_returned,
                damage_description, estimated_charge_paise, approved_charge_paise, charge_status, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            data.checkout_id, code, checkout["room_id"], checkout["bed_id"], actor_user_id,
            date.today().isoformat(), data.condition_assessment, data.furniture_condition,
            data.electrical_condition, data.civil_sanitary_condition, data.cleanliness_status,
            1 if data.keys_returned else 0, data.damage_description, est_paise, app_paise, charge_st, data.remarks
        ))

        # Re-evaluate overall checkout status
        clearances = cursor.execute("""
            SELECT status FROM checkout_departmental_clearances WHERE checkout_id = ?;
        """, (data.checkout_id,)).fetchall()
        all_completed = all(c["status"] in ("Cleared", "Waived") for c in clearances)
        if all_completed:
            cursor.execute("""
                UPDATE accommodation_checkouts
                SET status = 'Ready for Final Approval', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.checkout_id,))

        conn.commit()
        return cls.get_checkout_by_id(conn, data.checkout_id)

    # =========================================================================
    # 3. FINAL CHECK-OUT APPROVAL & ATOMIC BED RELEASE
    # =========================================================================

    @classmethod
    def execute_final_checkout(
        cls,
        conn: sqlite3.Connection,
        checkout_id: int,
        req: FinalCheckoutExecution,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Finalize check-out, release bed atomically via AllocationService, and issue No-Dues Certificate."""
        cursor = conn.cursor()
        checkout = cls.get_checkout_by_id(conn, checkout_id)

        # 1. Status Guard
        if checkout["status"] == "Checked Out":
            raise HTTPException(status_code=400, detail="Student has already completed final check-out.")

        # 2. Poka-Yoke Clearance Completion Validation
        pending_clearances = [
            c["department"] for c in checkout["departmental_clearances"]
            if c["status"] not in ("Cleared", "Waived")
        ]
        if pending_clearances:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Final Check-Out Blocked: Mandatory departmental clearances incomplete for: {', '.join(pending_clearances)}."
            )

        # 3. Poka-Yoke Exit Inspection Guard
        if not checkout["exit_inspection"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Final Check-Out Blocked: Room & bed exit inspection has not been completed."
            )

        now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today_str = date.today().isoformat()

        # 4. Authoritative bed release through AllocationService
        AllocationService.checkout_allocation(
            conn=conn,
            allocation_id=checkout["allocation_id"],
            checkout_date=today_str,
            reason=f"Checkout: {checkout['checkout_category']} ({checkout['reason']})",
            user_id=actor_user_id
        )

        # 5. Generate No-Dues Certificate
        cert_num = f"HMS-NDC-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        summary_dict = {
            "checkout_code": checkout["checkout_code"],
            "student_id": checkout["student_id"],
            "student_enrollment": checkout["student_enrollment"],
            "hostel_name": checkout["hostel_name"],
            "room_number": checkout["room_number"],
            "bed_number": checkout["bed_number"],
            "departure_date": today_str,
            "clearances": [
                {"department": c["department"], "status": c["status"], "remarks": c["remarks"]}
                for c in checkout["departmental_clearances"]
            ],
            "inspection": {
                "assessment": checkout["exit_inspection"]["condition_assessment"],
                "keys_returned": bool(checkout["exit_inspection"]["keys_returned"]),
            }
        }
        summary_json = json.dumps(summary_dict)

        hash_payload = f"{cert_num}|{checkout['student_id']}|{checkout['allocation_id']}|{checkout_id}|{today_str}"
        verification_hash = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()

        qr_payload = f"HMS-VERIFY:NDC:{cert_num}:{verification_hash[:16]}"

        cursor.execute("""
            INSERT INTO no_dues_certificates (
                certificate_number, student_id, allocation_id, checkout_id, issue_date,
                verification_hash, clearance_summary_json, financial_clearance_confirmed,
                exit_inspection_confirmed, issued_by_user_id, status, qr_payload
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 1, ?, 'Active', ?);
        """, (
            cert_num, checkout["student_id"], checkout["allocation_id"], checkout_id,
            today_str, verification_hash, summary_json, actor_user_id, qr_payload
        ))
        cert_id = cursor.lastrowid

        # 6. Update checkout record to Checked Out
        cursor.execute("""
            UPDATE accommodation_checkouts
            SET status = 'Checked Out',
                actual_departure_time = ?,
                final_approved_by_user_id = ?,
                final_approved_at = CURRENT_TIMESTAMP,
                certificate_id = ?,
                remarks = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (now_dt, actor_user_id, cert_id, req.remarks, checkout_id))

        # 7. Audit log
        cursor.execute("""
            INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details)
            VALUES (?, 'staff', 'FINAL_CHECKOUT_COMPLETED', 'accommodation_checkouts', ?, ?);
        """, (
            actor_user_id, str(checkout_id),
            f"Final checkout completed for student #{checkout['student_enrollment']}. Bed #{checkout['bed_number']} vacated. Certificate #{cert_num} issued."
        ))

        conn.commit()
        return cls.get_checkout_by_id(conn, checkout_id)

    @classmethod
    def list_checkouts(
        cls,
        conn: sqlite3.Connection,
        hostel_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        student_id: Optional[Union[int, str]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List checkout requests with optional filtering."""
        cursor = conn.cursor()
        query = """
            SELECT co.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name,
                   r.room_number,
                   b.bed_number
            FROM accommodation_checkouts co
            JOIN students s ON co.student_id = s.id
            JOIN hostels h ON co.hostel_id = h.id
            JOIN rooms r ON co.room_id = r.id
            JOIN beds b ON co.bed_id = b.id
            WHERE 1=1
        """
        params: List[Any] = []
        if hostel_id:
            query += " AND co.hostel_id = ?"
            params.append(hostel_id)
        if status_filter:
            query += " AND co.status = ?"
            params.append(status_filter)
        if student_id:
            stu = cls._resolve_student(cursor, student_id)
            query += " AND co.student_id = ?"
            params.append(stu["id"])

        query += " ORDER BY co.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    # =========================================================================
    # 4. NO-DUES CERTIFICATES & AUTHENTICITY VERIFICATION
    # =========================================================================

    @classmethod
    def get_certificate(cls, conn: sqlite3.Connection, certificate_id_or_number: Union[int, str]) -> Dict[str, Any]:
        """Fetch full certificate record."""
        cursor = conn.cursor()
        if isinstance(certificate_id_or_number, int) or (isinstance(certificate_id_or_number, str) and certificate_id_or_number.isdigit()):
            row = cursor.execute("SELECT * FROM no_dues_certificates WHERE id = ?;", (int(certificate_id_or_number),)).fetchone()
            if row:
                return dict(row)
        row = cursor.execute("SELECT * FROM no_dues_certificates WHERE certificate_number = ?;", (str(certificate_id_or_number).strip(),)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="No-Dues Certificate not found.")
        return dict(row)

    @classmethod
    def verify_certificate(cls, conn: sqlite3.Connection, code_or_hash: str) -> Dict[str, Any]:
        """Public authenticity verification endpoint for No-Dues Certificates."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT c.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name,
                   r.room_number,
                   b.bed_number,
                   u.username AS issued_by_username
            FROM no_dues_certificates c
            JOIN students s ON c.student_id = s.id
            JOIN accommodation_checkouts co ON c.checkout_id = co.id
            JOIN hostels h ON co.hostel_id = h.id
            JOIN rooms r ON co.room_id = r.id
            JOIN beds b ON co.bed_id = b.id
            LEFT JOIN users u ON c.issued_by_user_id = u.id
            WHERE c.certificate_number = ? OR c.verification_hash = ?;
        """, (code_or_hash.strip(), code_or_hash.strip())).fetchone()

        if not row:
            return {
                "is_valid": False,
                "message": "Certificate not found or verification hash invalid."
            }

        data = dict(row)
        summary = json.loads(data["clearance_summary_json"]) if data["clearance_summary_json"] else {}
        return {
            "is_valid": True,
            "status": data["status"],
            "certificate_number": data["certificate_number"],
            "verification_hash": data["verification_hash"],
            "student_name": data["student_name"],
            "student_enrollment": data["student_enrollment"],
            "hostel_name": data["hostel_name"],
            "room_number": data["room_number"],
            "bed_number": data["bed_number"],
            "issue_date": data["issue_date"],
            "issued_by": data["issued_by_username"],
            "qr_payload": data["qr_payload"],
            "clearance_summary": summary
        }

    # =========================================================================
    # 5. TEMPORARY CHECK-OUT & RETURN MANAGEMENT
    # =========================================================================

    @classmethod
    def create_temporary_departure(
        cls,
        conn: sqlite3.Connection,
        data: TemporaryDepartureCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Record temporary hostel departure without vacating bed or closing allocation."""
        cursor = conn.cursor()
        student = cls._resolve_student(cursor, data.student_id)

        alloc = cursor.execute("""
            SELECT id FROM room_allocations WHERE student_id = ? AND allocation_status = 'Active';
        """, (student["id"],)).fetchone()
        if not alloc:
            raise HTTPException(status_code=400, detail="Student has no active room allocation.")

        code = f"HMS-TMP-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

        cursor.execute("""
            INSERT INTO temporary_departures (
                departure_code, student_id, allocation_id, departure_type, departure_date,
                expected_return_date, status, leave_request_id, outpass_id, verified_by_user_id, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, 'Departed', ?, ?, ?, ?);
        """, (
            code, student["id"], alloc["id"], data.departure_type, data.departure_date,
            data.expected_return_date, data.leave_request_id, data.outpass_id, actor_user_id, data.remarks
        ))
        dep_id = cursor.lastrowid
        conn.commit()

        row = cursor.execute("SELECT * FROM temporary_departures WHERE id = ?;", (dep_id,)).fetchone()
        return dict(row)

    @classmethod
    def confirm_temporary_return(
        cls,
        conn: sqlite3.Connection,
        departure_id: int,
        data: TemporaryReturnConfirm,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Confirm return from temporary departure."""
        cursor = conn.cursor()
        dep = cursor.execute("SELECT * FROM temporary_departures WHERE id = ?;", (departure_id,)).fetchone()
        if not dep:
            raise HTTPException(status_code=404, detail="Temporary departure record not found.")

        ret_date = data.actual_return_date or date.today().isoformat()
        is_late = ret_date > dep["expected_return_date"]
        new_status = "Late_Return" if is_late else "Returned"

        cursor.execute("""
            UPDATE temporary_departures
            SET actual_return_date = ?, status = ?, verified_by_user_id = ?, remarks = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (ret_date, new_status, actor_user_id, data.remarks, departure_id))

        conn.commit()
        row = cursor.execute("SELECT * FROM temporary_departures WHERE id = ?;", (departure_id,)).fetchone()
        return dict(row)

    # =========================================================================
    # 6. DASHBOARDS & REAL DATABASE METRICS
    # =========================================================================

    @classmethod
    def get_checkin_dashboard(cls, conn: sqlite3.Connection, hostel_id: Optional[int] = None) -> Dict[str, Any]:
        """Real-time operational dashboard for check-in management."""
        cursor = conn.cursor()
        today_str = date.today().isoformat()

        h_filter = "AND hostel_id = ?" if hostel_id else ""
        h_params = [hostel_id] if hostel_id else []

        scheduled_today = cursor.execute(f"SELECT count(*) FROM accommodation_checkins WHERE scheduled_date = ? {h_filter};", [today_str] + h_params).fetchone()[0]
        completed_today = cursor.execute(f"SELECT count(*) FROM accommodation_checkins WHERE checkin_status = 'Completed' AND date(actual_checkin_time) = ? {h_filter};", [today_str] + h_params).fetchone()[0]
        pending_verification = cursor.execute(f"SELECT count(*) FROM accommodation_checkins WHERE verification_status IN ('Pending', 'In_Progress') {h_filter};", h_params).fetchone()[0]
        total_completed = cursor.execute(f"SELECT count(*) FROM accommodation_checkins WHERE checkin_status = 'Completed' {h_filter};", h_params).fetchone()[0]
        delayed = cursor.execute(f"SELECT count(*) FROM accommodation_checkins WHERE checkin_status = 'Scheduled' AND scheduled_date < ? {h_filter};", [today_str] + h_params).fetchone()[0]

        return {
            "scheduled_today": scheduled_today,
            "completed_today": completed_today,
            "pending_verification": pending_verification,
            "total_completed": total_completed,
            "delayed_arrivals": delayed,
            "generated_at": datetime.now().isoformat()
        }

    @classmethod
    def get_checkout_dashboard(cls, conn: sqlite3.Connection, hostel_id: Optional[int] = None) -> Dict[str, Any]:
        """Real-time operational dashboard for check-out and clearances."""
        cursor = conn.cursor()
        h_filter = "AND hostel_id = ?" if hostel_id else ""
        h_params = [hostel_id] if hostel_id else []

        pending_checkouts = cursor.execute(f"SELECT count(*) FROM accommodation_checkouts WHERE status IN ('Requested', 'Under Review', 'Clearance Pending') {h_filter};", h_params).fetchone()[0]
        inspection_pending = cursor.execute(f"SELECT count(*) FROM accommodation_checkouts WHERE status = 'Inspection Pending' {h_filter};", h_params).fetchone()[0]
        ready_for_approval = cursor.execute(f"SELECT count(*) FROM accommodation_checkouts WHERE status = 'Ready for Final Approval' {h_filter};", h_params).fetchone()[0]
        total_checked_out = cursor.execute(f"SELECT count(*) FROM accommodation_checkouts WHERE status = 'Checked Out' {h_filter};", h_params).fetchone()[0]
        certificates_issued = cursor.execute("SELECT count(*) FROM no_dues_certificates WHERE status = 'Active';").fetchone()[0]

        return {
            "pending_checkouts": pending_checkouts,
            "inspection_pending": inspection_pending,
            "ready_for_final_approval": ready_for_approval,
            "total_checked_out": total_checked_out,
            "certificates_issued": certificates_issued,
            "generated_at": datetime.now().isoformat()
        }

    # =========================================================================
    # 7. 15 STANDARD REPORTS SUITE (JSON & CSV)
    # =========================================================================

    @classmethod
    def generate_report(
        cls,
        conn: sqlite3.Connection,
        report_type: str,
        format_type: str = "json",
        hostel_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Any:
        """Generate one of 15 standard accommodation check-in/check-out/clearance reports."""
        cursor = conn.cursor()
        records: List[Dict[str, Any]] = []

        if report_type == "checkin_register":
            rows = cursor.execute("""
                SELECT c.checkin_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, c.checkin_type, c.scheduled_date,
                       c.actual_checkin_time, c.checkin_status, c.verification_status
                FROM accommodation_checkins c
                JOIN students s ON c.student_id = s.id
                JOIN hostels h ON c.hostel_id = h.id
                JOIN rooms r ON c.room_id = r.id
                JOIN beds b ON c.bed_id = b.id
                ORDER BY c.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "expected_arrivals":
            rows = cursor.execute("""
                SELECT c.checkin_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, c.scheduled_date
                FROM accommodation_checkins c
                JOIN students s ON c.student_id = s.id
                JOIN hostels h ON c.hostel_id = h.id
                JOIN rooms r ON c.room_id = r.id
                JOIN beds b ON c.bed_id = b.id
                WHERE c.checkin_status = 'Scheduled'
                ORDER BY c.scheduled_date ASC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "delayed_arrivals":
            today_str = date.today().isoformat()
            rows = cursor.execute("""
                SELECT c.checkin_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, c.scheduled_date
                FROM accommodation_checkins c
                JOIN students s ON c.student_id = s.id
                JOIN hostels h ON c.hostel_id = h.id
                JOIN rooms r ON c.room_id = r.id
                JOIN beds b ON c.bed_id = b.id
                WHERE c.checkin_status = 'Scheduled' AND c.scheduled_date < ?
                ORDER BY c.scheduled_date ASC;
            """, (today_str,)).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "completed_checkins":
            rows = cursor.execute("""
                SELECT c.checkin_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, c.actual_checkin_time
                FROM accommodation_checkins c
                JOIN students s ON c.student_id = s.id
                JOIN hostels h ON c.hostel_id = h.id
                JOIN rooms r ON c.room_id = r.id
                JOIN beds b ON c.bed_id = b.id
                WHERE c.checkin_status = 'Completed'
                ORDER BY c.actual_checkin_time DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "checkout_register":
            rows = cursor.execute("""
                SELECT co.checkout_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, co.checkout_category,
                       co.requested_departure_date, co.actual_departure_time, co.status
                FROM accommodation_checkouts co
                JOIN students s ON co.student_id = s.id
                JOIN hostels h ON co.hostel_id = h.id
                JOIN rooms r ON co.room_id = r.id
                JOIN beds b ON co.bed_id = b.id
                ORDER BY co.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "pending_checkouts":
            rows = cursor.execute("""
                SELECT co.checkout_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, co.checkout_category, co.status
                FROM accommodation_checkouts co
                JOIN students s ON co.student_id = s.id
                JOIN hostels h ON co.hostel_id = h.id
                JOIN rooms r ON co.room_id = r.id
                JOIN beds b ON co.bed_id = b.id
                WHERE co.status NOT IN ('Checked Out', 'Cancelled', 'Rejected')
                ORDER BY co.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "departmental_clearance":
            rows = cursor.execute("""
                SELECT co.checkout_code, s.student_id AS enrollment, cl.department, cl.status,
                       cl.outstanding_dues_paise, cl.remarks
                FROM checkout_departmental_clearances cl
                JOIN accommodation_checkouts co ON cl.checkout_id = co.id
                JOIN students s ON co.student_id = s.id
                ORDER BY cl.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "outstanding_dues":
            rows = cursor.execute("""
                SELECT s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       inv.invoice_number, inv.total_amount_paise, inv.paid_amount_paise,
                       (inv.total_amount_paise + inv.fine_amount_paise - inv.discount_amount_paise - inv.paid_amount_paise) AS balance_paise,
                       inv.status
                FROM invoices inv
                JOIN students s ON inv.student_id = s.id
                WHERE (inv.total_amount_paise + inv.fine_amount_paise - inv.discount_amount_paise - inv.paid_amount_paise) > 0
                ORDER BY balance_paise DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "room_inspections":
            rows = cursor.execute("""
                SELECT i.inspection_code, co.checkout_code, r.room_number, b.bed_number,
                       i.condition_assessment, i.keys_returned, i.approved_charge_paise, i.charge_status
                FROM checkout_exit_inspections i
                JOIN accommodation_checkouts co ON i.checkout_id = co.id
                JOIN rooms r ON i.room_id = r.id
                JOIN beds b ON i.bed_id = b.id
                ORDER BY i.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "damage_recovery":
            rows = cursor.execute("""
                SELECT i.inspection_code, co.checkout_code, s.student_id AS enrollment,
                       i.damage_description, i.estimated_charge_paise, i.approved_charge_paise, i.charge_status
                FROM checkout_exit_inspections i
                JOIN accommodation_checkouts co ON i.checkout_id = co.id
                JOIN students s ON co.student_id = s.id
                WHERE i.approved_charge_paise > 0 OR i.estimated_charge_paise > 0
                ORDER BY i.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "bed_releases":
            rows = cursor.execute("""
                SELECT ra.id AS allocation_id, s.student_id AS enrollment, b.bed_number, r.room_number,
                       h.name AS hostel_name, ra.checkout_date, ra.checkout_reason
                FROM room_allocations ra
                JOIN students s ON ra.student_id = s.id
                JOIN beds b ON ra.bed_id = b.id
                JOIN rooms r ON b.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bl ON f.building_id = bl.id
                JOIN hostels h ON bl.hostel_id = h.id
                WHERE ra.allocation_status = 'Vacated'
                ORDER BY ra.checkout_date DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "no_dues_certificates":
            rows = cursor.execute("""
                SELECT c.certificate_number, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       c.issue_date, c.verification_hash, c.status
                FROM no_dues_certificates c
                JOIN students s ON c.student_id = s.id
                ORDER BY c.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "temporary_departures":
            rows = cursor.execute("""
                SELECT td.departure_code, s.student_id AS enrollment, td.departure_type,
                       td.departure_date, td.expected_return_date, td.actual_return_date, td.status
                FROM temporary_departures td
                JOIN students s ON td.student_id = s.id
                ORDER BY td.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "clearance_processing_time":
            rows = cursor.execute("""
                SELECT co.checkout_code, s.student_id AS enrollment,
                       co.created_at AS initiated_at, co.actual_departure_time AS completed_at, co.status
                FROM accommodation_checkouts co
                JOIN students s ON co.student_id = s.id
                WHERE co.status = 'Checked Out'
                ORDER BY co.id DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        elif report_type == "exit_history":
            rows = cursor.execute("""
                SELECT co.checkout_code, s.student_id AS enrollment, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel_name, r.room_number, b.bed_number, co.checkout_category,
                       co.requested_departure_date, co.actual_departure_time, ndc.certificate_number
                FROM accommodation_checkouts co
                JOIN students s ON co.student_id = s.id
                JOIN hostels h ON co.hostel_id = h.id
                JOIN rooms r ON co.room_id = r.id
                JOIN beds b ON co.bed_id = b.id
                LEFT JOIN no_dues_certificates ndc ON co.id = ndc.checkout_id
                WHERE co.status = 'Checked Out'
                ORDER BY co.actual_departure_time DESC;
            """).fetchall()
            records = [dict(r) for r in rows]

        else:
            raise HTTPException(status_code=400, detail=f"Unknown report type '{report_type}'.")

        if format_type.lower() == "csv":
            output = io.StringIO()
            if records:
                writer = csv.DictWriter(output, fieldnames=records[0].keys())
                writer.writeheader()
                writer.writerows(records)
            return output.getvalue()

        return {
            "report_type": report_type,
            "record_count": len(records),
            "generated_at": datetime.now().isoformat(),
            "records": records
        }
