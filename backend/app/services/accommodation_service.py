"""Accommodation, Reservation, Transfer, Inspection & Occupancy Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Allocation Defects (<10ms Response Time)
Poka-Yoke: Defect-Proof Relational Validation & Overlap Prevention
"""

import csv
import io
import json
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
from fastapi import HTTPException, status
from fastapi.responses import Response

from backend.app.models.accommodation_dto import (
    AvailabilityCheckRequest,
    AvailabilityCheckResponse,
    CheckinConfirmationCreate,
    ReservationCancel,
    ReservationCreate,
    ReservationReview,
    ReservationUpdate,
    TransferRequestCreate,
    TransferReviewAction,
    WaitlistEntryCreate,
    WaitlistOfferAction,
)
from backend.app.models.allocation_dto import AllocationCreate
from backend.app.services.allocation_service import AllocationService
from backend.app.utils.logger import logger


class AccommodationService:
    """Centralized Accommodation Lifecycle Management Service."""

    # =========================================================================
    # 1. RESERVATION MANAGEMENT & CONCURRENCY OVERLAP VALIDATION
    # =========================================================================

    @classmethod
    def create_reservation(
        cls,
        conn: sqlite3.Connection,
        data: ReservationCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Create a new room/bed reservation with concurrency-safe overlap checking."""
        cursor = conn.cursor()

        # 1. Resolve student
        student = cls._resolve_student(cursor, data.student_id)
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Student ID '{data.student_id}' not found."
            )

        # 2. Resolve bed and physical hierarchy
        bed = cursor.execute("""
            SELECT b.id AS bed_id, b.bed_number, b.status AS bed_status,
                   r.id AS room_id, r.room_number, r.capacity AS room_capacity,
                   r.status AS room_status, f.id AS floor_id, bl.id AS building_id,
                   h.id AS hostel_id, h.name AS hostel_name, h.campus_id, c.institution_id
            FROM beds b
            JOIN rooms r ON b.room_id = r.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            LEFT JOIN campuses c ON h.campus_id = c.id
            WHERE b.id = ?;
        """, (data.bed_id,)).fetchone()

        if not bed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Bed #{data.bed_id} not found."
            )

        if bed["hostel_id"] != data.hostel_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Bed #{data.bed_id} belongs to hostel #{bed['hostel_id']}, not #{data.hostel_id}."
            )

        if bed["room_id"] != data.room_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Bed #{data.bed_id} belongs to room #{bed['room_id']}, not #{data.room_id}."
            )

        # 3. Bed operational status check (Cannot reserve Blocked or Out of Service beds)
        if bed["bed_status"] in ("Blocked", "Out of Service", "Decommissioned"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Violation: Cannot reserve Bed #{data.bed_id}; bed is currently '{bed['bed_status']}'."
            )

        # 4. Check active allocation conflict on target bed
        active_alloc = cursor.execute("""
            SELECT ra.id, ra.student_id, ra.start_date, ra.end_date, s.first_name, s.last_name
            FROM room_allocations ra
            JOIN students s ON ra.student_id = s.id
            WHERE ra.bed_id = ? AND ra.allocation_status = 'Active';
        """, (data.bed_id,)).fetchone()

        if active_alloc:
            # If active allocation has no end date, or requested reservation start is before allocation end date
            if not active_alloc["end_date"] or data.start_date <= active_alloc["end_date"]:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Poka-Yoke Conflict: Bed #{data.bed_id} is currently actively occupied by "
                        f"{active_alloc['first_name']} {active_alloc['last_name']} (Allocation #{active_alloc['id']}). "
                        f"Reservation from {data.start_date} conflicts with current active tenure."
                    )
                )

        # 5. Overlapping reservation validation (Transactional Concurrency Guard)
        # Check if another pending/approved/confirmed reservation overlaps this date window
        req_start = data.start_date
        req_end = data.end_date or "9999-12-31"

        overlapping = cursor.execute("""
            SELECT id, reservation_code, start_date, end_date, status
            FROM room_reservations
            WHERE bed_id = ?
              AND status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed')
              AND start_date <= ?
              AND (end_date IS NULL OR end_date >= ?);
        """, (data.bed_id, req_end, req_start)).fetchone()

        if overlapping:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Poka-Yoke Conflict: Bed #{data.bed_id} already has an overlapping active reservation "
                    f"'{overlapping['reservation_code']}' ({overlapping['status']}) from "
                    f"{overlapping['start_date']} to {overlapping['end_date'] or 'Open'}."
                )
            )

        # 6. Default expiration date if not provided (e.g., 7 days from now)
        exp_date = data.expiration_date
        if not exp_date:
            exp_date = (date.today() + timedelta(days=7)).strftime("%Y-%m-%d")

        # 7. Generate unique reservation code
        reservation_code = f"HMS-RES-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

        cursor.execute("""
            INSERT INTO room_reservations (
                reservation_code, student_id, institution_id, campus_id, hostel_id,
                building_id, floor_id, room_id, bed_id, reservation_category,
                start_date, end_date, expiration_date, status, priority,
                created_by_user_id, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Draft', ?, ?, ?);
        """, (
            reservation_code, student["id"], bed["institution_id"], bed["campus_id"], bed["hostel_id"],
            bed["building_id"], bed["floor_id"], bed["room_id"], bed["bed_id"], data.reservation_category,
            data.start_date, data.end_date, exp_date, data.priority,
            actor_user_id, data.notes
        ))
        res_id = cursor.lastrowid

        # Record initial status history
        cursor.execute("""
            INSERT INTO reservation_status_history (
                reservation_id, previous_status, new_status, reason, changed_by_user_id
            ) VALUES (?, NULL, 'Draft', 'Reservation created in Draft status', ?);
        """, (res_id, actor_user_id))

        conn.commit()
        return cls.get_reservation_by_id(conn, res_id)

    @classmethod
    def get_reservation_by_id(cls, conn: sqlite3.Connection, reservation_id: int) -> Dict[str, Any]:
        """Fetch full reservation details."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT r.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name,
                   rm.room_number,
                   b.bed_number
            FROM room_reservations r
            JOIN students s ON r.student_id = s.id
            JOIN hostels h ON r.hostel_id = h.id
            JOIN rooms rm ON r.room_id = rm.id
            JOIN beds b ON r.bed_id = b.id
            WHERE r.id = ?;
        """, (reservation_id,)).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail=f"Reservation #{reservation_id} not found.")

        return dict(row)

    @classmethod
    def list_reservations(
        cls,
        conn: sqlite3.Connection,
        hostel_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        student_id: Optional[Union[int, str]] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List reservations with optional filtering."""
        cursor = conn.cursor()
        query = """
            SELECT r.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name,
                   rm.room_number,
                   b.bed_number
            FROM room_reservations r
            JOIN students s ON r.student_id = s.id
            JOIN hostels h ON r.hostel_id = h.id
            JOIN rooms rm ON r.room_id = rm.id
            JOIN beds b ON r.bed_id = b.id
            WHERE 1=1
        """
        params: List[Any] = []

        if hostel_id:
            query += " AND r.hostel_id = ?"
            params.append(hostel_id)
        if status_filter:
            query += " AND r.status = ?"
            params.append(status_filter)
        if student_id:
            stu = cls._resolve_student(cursor, student_id)
            if stu:
                query += " AND r.student_id = ?"
                params.append(stu["id"])

        query += " ORDER BY r.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    @classmethod
    def submit_reservation(cls, conn: sqlite3.Connection, reservation_id: int, actor_user_id: int) -> Dict[str, Any]:
        """Submit a draft reservation for approval."""
        cursor = conn.cursor()
        res = cls.get_reservation_by_id(conn, reservation_id)

        if res["status"] != "Draft":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only 'Draft' reservations can be submitted (Current status: '{res['status']}')."
            )

        cursor.execute("""
            UPDATE room_reservations
            SET status = 'Pending Approval', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reservation_id,))

        cursor.execute("""
            INSERT INTO reservation_status_history (
                reservation_id, previous_status, new_status, reason, changed_by_user_id
            ) VALUES (?, 'Draft', 'Pending Approval', 'Submitted for administrative approval', ?);
        """, (reservation_id, actor_user_id))

        conn.commit()
        return cls.get_reservation_by_id(conn, reservation_id)

    @classmethod
    def review_reservation(
        cls,
        conn: sqlite3.Connection,
        reservation_id: int,
        review: ReservationReview,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Approve, Confirm, or Reject a pending reservation."""
        cursor = conn.cursor()
        res = cls.get_reservation_by_id(conn, reservation_id)

        if res["status"] not in ("Pending Approval", "Approved"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot review reservation with status '{res['status']}'. Reservation must be in 'Pending Approval' status."
            )

        new_status = review.decision
        if new_status == "Approve":
            new_status = "Approved"

        if new_status == "Reject":
            new_status = "Rejected"
            if not review.rejection_reason:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Rejection reason is mandatory when rejecting a reservation."
                )

        cursor.execute("""
            UPDATE room_reservations
            SET status = ?,
                reviewed_by_user_id = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                review_remarks = ?,
                rejection_reason = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_status, actor_user_id, review.remarks, review.rejection_reason, reservation_id))

        # If approved or confirmed, update bed operational state to 'Reserved' if it's currently Available
        if new_status in ("Approved", "Confirmed"):
            cursor.execute("""
                UPDATE beds SET status = 'Reserved', updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'Available';
            """, (res["bed_id"],))

        cursor.execute("""
            INSERT INTO reservation_status_history (
                reservation_id, previous_status, new_status, reason, changed_by_user_id
            ) VALUES (?, ?, ?, ?, ?);
        """, (reservation_id, res["status"], new_status, review.remarks or f"Decision: {new_status}", actor_user_id))

        conn.commit()
        return cls.get_reservation_by_id(conn, reservation_id)

    @classmethod
    def confirm_reservation(cls, conn: sqlite3.Connection, reservation_id: int, actor_user_id: int) -> Dict[str, Any]:
        """Confirm an approved reservation."""
        cursor = conn.cursor()
        res = cls.get_reservation_by_id(conn, reservation_id)

        if res["status"] != "Approved":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only 'Approved' reservations can be confirmed (Current status: '{res['status']}')."
            )

        cursor.execute("""
            UPDATE room_reservations
            SET status = 'Confirmed', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reservation_id,))

        cursor.execute("""
            UPDATE beds SET status = 'Reserved', updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'Available';
        """, (res["bed_id"],))

        cursor.execute("""
            INSERT INTO reservation_status_history (
                reservation_id, previous_status, new_status, reason, changed_by_user_id
            ) VALUES (?, 'Approved', 'Confirmed', 'Reservation confirmed by administrative action', ?);
        """, (reservation_id, actor_user_id))

        conn.commit()
        return cls.get_reservation_by_id(conn, reservation_id)

    @classmethod
    def cancel_reservation(
        cls,
        conn: sqlite3.Connection,
        reservation_id: int,
        data: ReservationCancel,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Cancel an active or pending reservation."""
        cursor = conn.cursor()
        res = cls.get_reservation_by_id(conn, reservation_id)

        if res["status"] in ("Converted to Allocation", "Cancelled", "Expired"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel reservation in terminal status '{res['status']}'."
            )

        cursor.execute("""
            UPDATE room_reservations
            SET status = 'Cancelled',
                cancellation_reason = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (data.cancellation_reason, reservation_id))

        # If bed was marked Reserved, release it back to Available if no other active reservations exist
        active_res_count = cursor.execute("""
            SELECT count(*) as cnt FROM room_reservations
            WHERE bed_id = ? AND status IN ('Approved', 'Confirmed') AND id != ?;
        """, (res["bed_id"], reservation_id)).fetchone()["cnt"]

        if active_res_count == 0:
            cursor.execute("""
                UPDATE beds SET status = 'Available', updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'Reserved';
            """, (res["bed_id"],))

        cursor.execute("""
            INSERT INTO reservation_status_history (
                reservation_id, previous_status, new_status, reason, changed_by_user_id
            ) VALUES (?, ?, 'Cancelled', ?, ?);
        """, (reservation_id, res["status"], data.cancellation_reason, actor_user_id))

        conn.commit()
        return cls.get_reservation_by_id(conn, reservation_id)

    @classmethod
    def expire_past_due_reservations(cls, conn: sqlite3.Connection, actor_user_id: int = 1) -> Dict[str, Any]:
        """Sweep and transition past-due reservations to Expired."""
        cursor = conn.cursor()
        today_str = date.today().strftime("%Y-%m-%d")

        expired_rows = cursor.execute("""
            SELECT id, bed_id, status FROM room_reservations
            WHERE status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed', 'Waitlisted')
              AND expiration_date < ?;
        """, (today_str,)).fetchall()

        count = 0
        for r in expired_rows:
            cursor.execute("""
                UPDATE room_reservations
                SET status = 'Expired', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (r["id"],))

            # Release reserved bed if no other reservations exist
            cursor.execute("""
                UPDATE beds SET status = 'Available', updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'Reserved';
            """, (r["bed_id"],))

            cursor.execute("""
                INSERT INTO reservation_status_history (
                    reservation_id, previous_status, new_status, reason, changed_by_user_id
                ) VALUES (?, ?, 'Expired', 'Batch automated reservation expiry sweep', ?);
            """, (r["id"], r["status"], actor_user_id))
            count += 1

        conn.commit()
        return {"status": "success", "expired_count": count, "sweep_date": today_str}

    @classmethod
    def convert_reservation_to_allocation(
        cls,
        conn: sqlite3.Connection,
        reservation_id: int,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Safely convert an approved reservation into an authoritative room allocation."""
        cursor = conn.cursor()
        res = cls.get_reservation_by_id(conn, reservation_id)

        # 1. Status validation
        if res["status"] not in ("Approved", "Confirmed"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only 'Approved' or 'Confirmed' reservations can be converted (Current status: '{res['status']}')."
            )

        # 2. Expiry check
        today_str = date.today().strftime("%Y-%m-%d")
        if res["expiration_date"] < today_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Reservation has expired on {res['expiration_date']}. Expired reservations cannot be converted."
            )

        # 3. Temporarily set bed status from Reserved to Available so authoritative engine can claim it
        cursor.execute("UPDATE beds SET status = 'Available' WHERE id = ?;", (res["bed_id"],))

        # 4. Invoke authoritative AllocationService
        alloc_payload = AllocationCreate(
            student_id=res["student_id"],
            bed_id=res["bed_id"],
            start_date=res["start_date"],
            end_date=res["end_date"],
            remarks=f"Converted from Reservation {res['reservation_code']}"
        )

        try:
            # Create allocation using authoritative engine
            allocation = AllocationService.create_allocation(conn, alloc_payload, allocated_by_user_id=actor_user_id)
        except HTTPException as e:
            conn.rollback()
            raise e
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Allocation conversion failed: {str(e)}")

        alloc_id = allocation["id"]

        # 5. Update reservation status to 'Converted to Allocation'
        cursor.execute("""
            UPDATE room_reservations
            SET status = 'Converted to Allocation',
                allocation_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (alloc_id, reservation_id))

        cursor.execute("""
            INSERT INTO reservation_status_history (
                reservation_id, previous_status, new_status, reason, changed_by_user_id
            ) VALUES (?, ?, 'Converted to Allocation', ?, ?);
        """, (reservation_id, res["status"], f"Converted to Allocation #{alloc_id} ({allocation['confirmation_number']})", actor_user_id))

        conn.commit()

        updated_res = cls.get_reservation_by_id(conn, reservation_id)
        return {
            "reservation": updated_res,
            "allocation": allocation,
            "confirmation_number": allocation["confirmation_number"],
            "verification_hash": allocation["verification_hash"]
        }

    # =========================================================================
    # 2. AVAILABILITY & VACANCY DISCOVERY ENGINE
    # =========================================================================

    @classmethod
    def validate_availability(
        cls,
        conn: sqlite3.Connection,
        bed_id: Optional[int] = None,
        room_id: Optional[int] = None,
        start_date_str: str = "",
        end_date_str: Optional[str] = None
    ) -> AvailabilityCheckResponse:
        """Validate whether a bed or room is available for a date window."""
        cursor = conn.cursor()
        details: List[str] = []
        is_avail = True
        op_status = "Available"
        conf_alloc = 0
        conf_res = 0

        req_start = start_date_str or date.today().strftime("%Y-%m-%d")
        req_end = end_date_str or "9999-12-31"

        if bed_id:
            bed = cursor.execute("SELECT id, room_id, status FROM beds WHERE id = ?;", (bed_id,)).fetchone()
            if not bed:
                raise HTTPException(status_code=404, detail=f"Bed #{bed_id} not found.")

            op_status = bed["status"]
            if op_status in ("Occupied", "Reserved", "Blocked", "Out of Service", "Under Maintenance", "Decommissioned"):
                is_avail = False
                details.append(f"Bed is physically unavailable (Status: '{op_status}').")

            # Check active allocation
            alloc = cursor.execute("""
                SELECT id, start_date, end_date FROM room_allocations
                WHERE bed_id = ? AND allocation_status = 'Active';
            """, (bed_id,)).fetchone()
            if alloc:
                if not alloc["end_date"] or req_start <= alloc["end_date"]:
                    is_avail = False
                    conf_alloc += 1
                    details.append(f"Bed has an active allocation #{alloc['id']} ending {alloc['end_date'] or 'Indefinite'}.")

            # Check overlapping reservations
            overlap_count = cursor.execute("""
                SELECT count(*) as cnt FROM room_reservations
                WHERE bed_id = ?
                  AND status IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed')
                  AND start_date <= ?
                  AND (end_date IS NULL OR end_date >= ?);
            """, (bed_id, req_end, req_start)).fetchone()["cnt"]

            if overlap_count > 0:
                is_avail = False
                conf_res += overlap_count
                details.append(f"Bed has {overlap_count} overlapping reservation(s) during this period.")

            room_id = bed["room_id"]

        if is_avail:
            details.append("Bed is fully available and unobstructed for the specified date window.")

        return AvailabilityCheckResponse(
            is_available=is_avail,
            bed_id=bed_id,
            room_id=room_id,
            operational_status=op_status,
            conflicting_allocations=conf_alloc,
            conflicting_reservations=conf_res,
            details=details
        )

    @classmethod
    def discover_vacancies(
        cls,
        conn: sqlite3.Connection,
        hostel_id: Optional[int] = None,
        room_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Discover vacant rooms and beds across hostels."""
        cursor = conn.cursor()

        # Find all available beds
        query_beds = """
            SELECT b.id AS bed_id, b.bed_number, b.status AS bed_status,
                   r.id AS room_id, r.room_number, r.room_type, r.capacity,
                   h.id AS hostel_id, h.name AS hostel_name
            FROM beds b
            JOIN rooms r ON b.room_id = r.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            WHERE b.status = 'Available'
              AND b.id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active')
        """
        params: List[Any] = []
        if hostel_id:
            query_beds += " AND h.id = ?"
            params.append(hostel_id)
        if room_type:
            query_beds += " AND r.room_type = ?"
            params.append(room_type)

        query_beds += " ORDER BY h.id, r.room_number, b.bed_number;"
        available_beds = [dict(r) for r in cursor.execute(query_beds, params).fetchall()]

        # Compute vacant and partially occupied rooms
        rooms_query = """
            SELECT r.id AS room_id, r.room_number, r.room_type, r.capacity, r.status AS room_status,
                   h.id AS hostel_id, h.name AS hostel_name,
                   COUNT(DISTINCT ra.id) AS occupied_beds_count,
                   (r.capacity - COUNT(DISTINCT ra.id)) AS available_beds_count
            FROM rooms r
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            LEFT JOIN room_allocations ra ON r.id = ra.room_id AND ra.allocation_status = 'Active'
            WHERE 1=1
        """
        r_params: List[Any] = []
        if hostel_id:
            rooms_query += " AND h.id = ?"
            r_params.append(hostel_id)
        if room_type:
            rooms_query += " AND r.room_type = ?"
            r_params.append(room_type)

        rooms_query += " GROUP BY r.id HAVING available_beds_count > 0 ORDER BY available_beds_count DESC;"
        vacant_rooms = [dict(r) for r in cursor.execute(rooms_query, r_params).fetchall()]

        return {
            "total_available_beds": len(available_beds),
            "total_partially_or_fully_vacant_rooms": len(vacant_rooms),
            "available_beds": available_beds,
            "vacant_rooms": vacant_rooms
        }

    # =========================================================================
    # 3. ACCOMMODATION TRANSFERS & ATOMIC EXECUTION
    # =========================================================================

    @classmethod
    def request_transfer(
        cls,
        conn: sqlite3.Connection,
        data: TransferRequestCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Submit an accommodation transfer request with Poka-Yoke validation."""
        cursor = conn.cursor()
        student = cls._resolve_student(cursor, data.student_id)
        if not student:
            raise HTTPException(status_code=404, detail=f"Student ID '{data.student_id}' not found.")

        # 1. Find active allocation for this student
        active_alloc = cursor.execute("""
            SELECT ra.id, ra.bed_id, ra.room_id, r.room_number, b.bed_number, h.id AS hostel_id, h.name AS hostel_name
            FROM room_allocations ra
            JOIN rooms r ON ra.room_id = r.id
            JOIN beds b ON ra.bed_id = b.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            WHERE ra.student_id = ? AND ra.allocation_status = 'Active';
        """, (student["id"],)).fetchone()

        if not active_alloc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Poka-Yoke Violation: Student '{student['first_name']} {student['last_name']}' has no active room allocation to transfer from."
            )

        if active_alloc["bed_id"] == data.to_bed_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Poka-Yoke Violation: Cannot transfer to the exact same bed currently occupied."
            )

        # 2. Check target bed availability
        target_bed = cursor.execute("""
            SELECT b.id AS bed_id, b.status AS bed_status, r.id AS room_id, r.room_number, h.id AS hostel_id, h.name AS hostel_name
            FROM beds b
            JOIN rooms r ON b.room_id = r.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            WHERE b.id = ?;
        """, (data.to_bed_id,)).fetchone()

        if not target_bed:
            raise HTTPException(status_code=404, detail=f"Destination Bed #{data.to_bed_id} not found.")

        if target_bed["bed_status"] != "Available":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Destination Bed #{data.to_bed_id} is not Available (Current status: '{target_bed['bed_status']}')."
            )

        # 3. Check pending transfer requests
        pending_trf = cursor.execute("""
            SELECT id FROM room_transfers
            WHERE student_id = ? AND status = 'Pending';
        """, (student["id"],)).fetchone()

        if pending_trf:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student already has an existing pending transfer request (#{pending_trf['id']})."
            )

        transfer_code = f"HMS-TRF-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

        cursor.execute("""
            INSERT INTO room_transfers (
                transfer_code, allocation_id, student_id, from_bed_id, to_bed_id,
                transfer_type, category, priority, reason, requested_effective_date,
                supporting_documents, destination_hostel_id, destination_room_id,
                status, requested_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', CURRENT_TIMESTAMP);
        """, (
            transfer_code, active_alloc["id"], student["id"], active_alloc["bed_id"], data.to_bed_id,
            data.transfer_type, data.category, data.priority, data.reason, data.requested_effective_date,
            data.supporting_documents, target_bed["hostel_id"], target_bed["room_id"]
        ))
        trf_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO transfer_approval_history (
                transfer_id, stage, action, reviewed_by_user_id, remarks
            ) VALUES (?, 'Submission', 'Submitted', ?, ?);
        """, (trf_id, actor_user_id, f"Transfer request submitted: {data.reason}"))

        conn.commit()
        return cls.get_transfer_by_id(conn, trf_id)

    @classmethod
    def get_transfer_by_id(cls, conn: sqlite3.Connection, transfer_id: int) -> Dict[str, Any]:
        """Fetch transfer request details."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT rt.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   b1.bed_number AS from_bed_number,
                   r1.room_number AS from_room_number,
                   h1.name AS from_hostel_name,
                   b2.bed_number AS to_bed_number,
                   r2.room_number AS to_room_number,
                   h2.name AS to_hostel_name
            FROM room_transfers rt
            JOIN students s ON rt.student_id = s.id
            JOIN beds b1 ON rt.from_bed_id = b1.id
            JOIN rooms r1 ON b1.room_id = r1.id
            JOIN floors f1 ON r1.floor_id = f1.id
            JOIN buildings bl1 ON f1.building_id = bl1.id
            JOIN hostels h1 ON bl1.hostel_id = h1.id
            JOIN beds b2 ON rt.to_bed_id = b2.id
            JOIN rooms r2 ON b2.room_id = r2.id
            JOIN floors f2 ON r2.floor_id = f2.id
            JOIN buildings bl2 ON f2.building_id = bl2.id
            JOIN hostels h2 ON bl2.hostel_id = h2.id
            WHERE rt.id = ?;
        """, (transfer_id,)).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail=f"Transfer request #{transfer_id} not found.")

        return dict(row)

    @classmethod
    def list_transfers(
        cls,
        conn: sqlite3.Connection,
        status_filter: Optional[str] = None,
        hostel_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List transfer requests."""
        cursor = conn.cursor()
        query = """
            SELECT rt.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   b1.bed_number AS from_bed_number,
                   r1.room_number AS from_room_number,
                   b2.bed_number AS to_bed_number,
                   r2.room_number AS to_room_number
            FROM room_transfers rt
            JOIN students s ON rt.student_id = s.id
            JOIN beds b1 ON rt.from_bed_id = b1.id
            JOIN rooms r1 ON b1.room_id = r1.id
            JOIN beds b2 ON rt.to_bed_id = b2.id
            JOIN rooms r2 ON b2.room_id = r2.id
            WHERE 1=1
        """
        params: List[Any] = []
        if status_filter:
            query += " AND rt.status = ?"
            params.append(status_filter)
        if hostel_id:
            query += " AND (rt.destination_hostel_id = ? OR r1.floor_id IN (SELECT f.id FROM floors f JOIN buildings b ON f.building_id = b.id WHERE b.hostel_id = ?))"
            params.extend([hostel_id, hostel_id])

        query += " ORDER BY rt.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    @classmethod
    def review_transfer_request(
        cls,
        conn: sqlite3.Connection,
        transfer_id: int,
        review: TransferReviewAction,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Approve or Reject a transfer request."""
        cursor = conn.cursor()
        trf = cls.get_transfer_by_id(conn, transfer_id)

        if trf["status"] != "Pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot review transfer request in status '{trf['status']}'."
            )

        if review.action == "Reject":
            cursor.execute("""
                UPDATE room_transfers
                SET status = 'Rejected',
                    reviewed_by = ?,
                    reviewed_at = CURRENT_TIMESTAMP,
                    remarks = ?
                WHERE id = ?;
            """, (actor_user_id, review.remarks or "Rejected by administration", transfer_id))

            cursor.execute("""
                INSERT INTO transfer_approval_history (
                    transfer_id, stage, action, reviewed_by_user_id, remarks
                ) VALUES (?, 'Administrative Review', 'Rejected', ?, ?);
            """, (transfer_id, actor_user_id, review.remarks or "Rejected"))

            conn.commit()
            return cls.get_transfer_by_id(conn, transfer_id)

        # If Approve, transition to Approved
        cursor.execute("""
            UPDATE room_transfers
            SET status = 'Approved',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                remarks = ?
            WHERE id = ?;
        """, (actor_user_id, review.remarks or "Approved for execution", transfer_id))

        cursor.execute("""
            INSERT INTO transfer_approval_history (
                transfer_id, stage, action, reviewed_by_user_id, remarks
            ) VALUES (?, 'Administrative Review', 'Approved', ?, ?);
        """, (transfer_id, actor_user_id, review.remarks or "Approved"))

        conn.commit()
        return cls.get_transfer_by_id(conn, transfer_id)

    @classmethod
    def execute_transfer(
        cls,
        conn: sqlite3.Connection,
        transfer_id: int,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Atomically execute an approved room transfer using authoritative AllocationService."""
        trf = cls.get_transfer_by_id(conn, transfer_id)

        if trf["status"] not in ("Approved", "Pending"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot execute transfer with status '{trf['status']}'. Must be 'Approved'."
            )

        # Retrieve old allocation and target bed rows for authoritative execution
        cursor = conn.cursor()
        alloc = cursor.execute("""
            SELECT ra.id, ra.student_id, ra.bed_id, ra.room_id, ra.allocation_status,
                   s.student_id AS enrollment, s.gender, s.first_name || ' ' || s.last_name AS student_name
            FROM room_allocations ra
            JOIN students s ON ra.student_id = s.id
            WHERE ra.id = ?;
        """, (trf["allocation_id"],)).fetchone()

        if not alloc:
            raise HTTPException(status_code=404, detail="Original allocation record not found.")

        if alloc["allocation_status"] != "Active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot execute transfer: Current allocation #{alloc['id']} is in '{alloc['allocation_status']}' status (must be 'Active')."
            )

        target_bed = cursor.execute("""
            SELECT 
                bd.id, bd.bed_number, bd.status AS bed_status,
                r.id AS room_id, r.room_number, r.capacity, r.status AS room_status, r.is_active AS room_active,
                h.id AS hostel_id, h.name AS hostel_name, h.hostel_type, h.is_active AS hostel_active
            FROM beds bd
            JOIN rooms r ON bd.room_id = r.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings b ON f.building_id = b.id
            JOIN hostels h ON b.hostel_id = h.id
            WHERE bd.id = ?;
        """, (trf["to_bed_id"],)).fetchone()

        if not target_bed or target_bed["bed_status"] != "Available":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Target bed #{trf['to_bed_id']} is no longer available (Status: {target_bed['bed_status'] if target_bed else 'Not Found'})."
            )

        # Call existing authoritative _execute_atomic_transfer
        result = AllocationService._execute_atomic_transfer(
            conn=conn,
            old_allocation=alloc,
            target_bed_info=target_bed,
            reason=trf["reason"],
            reviewed_by_user_id=actor_user_id,
            transfer_record_id=transfer_id
        )

        new_alloc_id = result.get("new_allocation_id") or result.get("id")

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO transfer_approval_history (
                transfer_id, stage, action, reviewed_by_user_id, remarks
            ) VALUES (?, 'Execution', 'Executed', ?, ?);
        """, (transfer_id, actor_user_id, f"Transfer executed atomically. New allocation #{new_alloc_id}"))

        conn.commit()
        return {
            "status": "success",
            "message": "Accommodation transfer executed atomically with zero dual-allocation window.",
            "transfer_id": transfer_id,
            "old_allocation_id": trf["allocation_id"],
            "new_allocation_id": new_alloc_id,
            "new_bed_id": trf["to_bed_id"],
            "confirmation_number": result.get("confirmation_number"),
            "verification_hash": result.get("verification_hash")
        }

    # =========================================================================
    # 4. OCCUPANCY & PRIVACY-SAFE ROOMMATE VISIBILITY
    # =========================================================================

    @classmethod
    def get_occupancy_overview(cls, conn: sqlite3.Connection) -> Dict[str, Any]:
        """Compute live database-driven occupancy metrics across all hierarchies."""
        cursor = conn.cursor()

        # Physical bed stats
        beds_stats = cursor.execute("""
            SELECT 
                COUNT(*) AS total_beds,
                SUM(CASE WHEN status != 'Decommissioned' THEN 1 ELSE 0 END) AS operational_beds,
                SUM(CASE WHEN status = 'Occupied' THEN 1 ELSE 0 END) AS occupied_beds,
                SUM(CASE WHEN status = 'Available' THEN 1 ELSE 0 END) AS available_beds,
                SUM(CASE WHEN status = 'Reserved' THEN 1 ELSE 0 END) AS reserved_beds,
                SUM(CASE WHEN status = 'Blocked' THEN 1 ELSE 0 END) AS blocked_beds,
                SUM(CASE WHEN status = 'Under Maintenance' THEN 1 ELSE 0 END) AS under_maintenance_beds
            FROM beds;
        """).fetchone()

        rooms_count = cursor.execute("SELECT count(*) as cnt FROM rooms;").fetchone()["cnt"]

        # Active allocations count (Ground truth of occupancy)
        active_alloc_count = cursor.execute("""
            SELECT count(*) as cnt FROM room_allocations WHERE allocation_status = 'Active';
        """).fetchone()["cnt"]

        total_beds = beds_stats["total_beds"] or 0
        operational_beds = beds_stats["operational_beds"] or 0
        occupied_beds = beds_stats["occupied_beds"] or 0
        available_beds = beds_stats["available_beds"] or 0
        reserved_beds = beds_stats["reserved_beds"] or 0
        blocked_beds = beds_stats["blocked_beds"] or 0
        maint_beds = beds_stats["under_maintenance_beds"] or 0

        occ_rate = round((occupied_beds / total_beds * 100.0), 2) if total_beds > 0 else 0.0

        # Hostel breakdowns
        hostels_data = cursor.execute("""
            SELECT h.id, h.name, h.hostel_type,
                   COUNT(DISTINCT r.id) AS total_rooms,
                   COUNT(b.id) AS total_beds,
                   SUM(CASE WHEN b.status = 'Occupied' THEN 1 ELSE 0 END) AS occupied_beds,
                   SUM(CASE WHEN b.status = 'Available' THEN 1 ELSE 0 END) AS available_beds,
                   SUM(CASE WHEN b.status = 'Reserved' THEN 1 ELSE 0 END) AS reserved_beds
            FROM hostels h
            JOIN buildings bl ON bl.hostel_id = h.id
            JOIN floors f ON f.building_id = bl.id
            JOIN rooms r ON r.floor_id = f.id
            LEFT JOIN beds b ON b.room_id = r.id
            GROUP BY h.id;
        """).fetchall()

        hostel_breakdowns = []
        for h in hostels_data:
            h_tot = h["total_beds"] or 0
            h_occ = h["occupied_beds"] or 0
            h_rate = round((h_occ / h_tot * 100.0), 2) if h_tot > 0 else 0.0
            hostel_breakdowns.append({
                "hostel_id": h["id"],
                "name": h["name"],
                "hostel_type": h["hostel_type"],
                "total_rooms": h["total_rooms"],
                "total_beds": h_tot,
                "occupied_beds": h_occ,
                "available_beds": h["available_beds"] or 0,
                "reserved_beds": h["reserved_beds"] or 0,
                "occupancy_rate_pct": h_rate
            })

        return {
            "total_rooms": rooms_count,
            "total_beds": total_beds,
            "operational_beds": operational_beds,
            "occupied_beds": occupied_beds,
            "active_allocations_count": active_alloc_count,
            "available_beds": available_beds,
            "reserved_beds": reserved_beds,
            "blocked_beds": blocked_beds,
            "under_maintenance_beds": maint_beds,
            "occupancy_rate_pct": occ_rate,
            "utilization_rate_pct": occ_rate,
            "hostel_breakdowns": hostel_breakdowns
        }

    @classmethod
    def get_roommates_safe(cls, conn: sqlite3.Connection, room_id: int) -> Dict[str, Any]:
        """Retrieve privacy-safe roommate and occupancy info for a specific room."""
        cursor = conn.cursor()
        room = cursor.execute("""
            SELECT r.id, r.room_number, r.room_type, r.capacity, r.status,
                   h.name AS hostel_name
            FROM rooms r
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bl ON f.building_id = bl.id
            JOIN hostels h ON bl.hostel_id = h.id
            WHERE r.id = ?;
        """, (room_id,)).fetchone()

        if not room:
            raise HTTPException(status_code=404, detail=f"Room #{room_id} not found.")

        # Get active occupants with privacy filtering (exclude phone, email, password hashes)
        occupants_data = cursor.execute("""
            SELECT s.id AS student_id,
                   s.student_id AS enrollment_number,
                   s.first_name || ' ' || s.last_name AS student_name,
                   s.branch,
                   s.academic_year,
                   b.bed_number,
                   ra.start_date AS allocation_start,
                   ra.checkin_date
            FROM room_allocations ra
            JOIN students s ON ra.student_id = s.id
            JOIN beds b ON ra.bed_id = b.id
            WHERE ra.room_id = ? AND ra.allocation_status = 'Active';
        """, (room_id,)).fetchall()

        occupants = [dict(r) for r in occupants_data]
        occupied_count = len(occupants)
        available_count = max(0, room["capacity"] - occupied_count)

        return {
            "room_id": room["id"],
            "room_number": room["room_number"],
            "hostel_name": room["hostel_name"],
            "room_type": room["room_type"],
            "capacity": room["capacity"],
            "occupied_beds": occupied_count,
            "available_beds": available_count,
            "occupancy_rate_pct": round((occupied_count / room["capacity"] * 100.0), 2) if room["capacity"] > 0 else 0.0,
            "roommates": occupants
        }

    # =========================================================================
    # 5. WAITLIST MANAGEMENT
    # =========================================================================

    @classmethod
    def add_to_waitlist(
        cls,
        conn: sqlite3.Connection,
        data: WaitlistEntryCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Enqueue student onto accommodation waitlist."""
        cursor = conn.cursor()
        student = cls._resolve_student(cursor, data.student_id)
        if not student:
            raise HTTPException(status_code=404, detail=f"Student ID '{data.student_id}' not found.")

        # Check existing active waitlist entry
        existing = cursor.execute("""
            SELECT id FROM accommodation_waitlist
            WHERE student_id = ? AND status = 'Active';
        """, (student["id"],)).fetchone()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Student is already active on the waitlist (Entry #{existing['id']})."
            )

        # Calculate position based on current active queue
        pos = cursor.execute("""
            SELECT count(*) as cnt FROM accommodation_waitlist
            WHERE hostel_id = ? AND status = 'Active';
        """, (data.hostel_id,)).fetchone()["cnt"] + 1

        waitlist_code = f"HMS-WTL-{date.today().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        today_str = date.today().strftime("%Y-%m-%d")

        cursor.execute("""
            INSERT INTO accommodation_waitlist (
                waitlist_code, student_id, hostel_id, preferred_room_type,
                priority, request_date, position, status, decision_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?);
        """, (
            waitlist_code, student["id"], data.hostel_id, data.preferred_room_type,
            data.priority, today_str, pos, data.notes
        ))
        wtl_id = cursor.lastrowid
        conn.commit()

        row = cursor.execute("""
            SELECT w.*, s.student_id AS student_enrollment, s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name
            FROM accommodation_waitlist w
            JOIN students s ON w.student_id = s.id
            JOIN hostels h ON w.hostel_id = h.id
            WHERE w.id = ?;
        """, (wtl_id,)).fetchone()
        return dict(row)

    @classmethod
    def list_waitlist(
        cls,
        conn: sqlite3.Connection,
        hostel_id: Optional[int] = None,
        status_filter: Optional[str] = "Active"
    ) -> List[Dict[str, Any]]:
        """List waitlist entries ordered by priority and request date."""
        cursor = conn.cursor()
        query = """
            SELECT w.*,
                   s.student_id AS student_enrollment,
                   s.first_name || ' ' || s.last_name AS student_name,
                   h.name AS hostel_name,
                   b.bed_number AS offered_bed_number
            FROM accommodation_waitlist w
            JOIN students s ON w.student_id = s.id
            JOIN hostels h ON w.hostel_id = h.id
            LEFT JOIN beds b ON w.offered_bed_id = b.id
            WHERE 1=1
        """
        params: List[Any] = []
        if hostel_id:
            query += " AND w.hostel_id = ?"
            params.append(hostel_id)
        if status_filter:
            query += " AND w.status = ?"
            params.append(status_filter)

        query += " ORDER BY w.priority ASC, w.position ASC, w.id ASC;"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    @classmethod
    def offer_waitlist_bed(
        cls,
        conn: sqlite3.Connection,
        waitlist_id: int,
        data: WaitlistOfferAction,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Offer an available bed to a waitlisted student."""
        cursor = conn.cursor()
        entry = cursor.execute("SELECT * FROM accommodation_waitlist WHERE id = ?;", (waitlist_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail=f"Waitlist entry #{waitlist_id} not found.")

        if entry["status"] != "Active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot offer bed to waitlist entry in status '{entry['status']}'."
            )

        # Verify offered bed is Available
        bed = cursor.execute("SELECT id, status FROM beds WHERE id = ?;", (data.offered_bed_id,)).fetchone()
        if not bed or bed["status"] != "Available":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Bed #{data.offered_bed_id} is not Available."
            )

        cursor.execute("""
            UPDATE accommodation_waitlist
            SET status = 'Offered',
                offered_bed_id = ?,
                offer_expires_at = ?,
                decision_notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (data.offered_bed_id, data.offer_expires_at, data.decision_notes, waitlist_id))

        conn.commit()
        return dict(cursor.execute("SELECT * FROM accommodation_waitlist WHERE id = ?;", (waitlist_id,)).fetchone())

    @classmethod
    def cancel_waitlist_entry(
        cls,
        conn: sqlite3.Connection,
        waitlist_id: int,
        reason: str = "Cancelled by user or administrator"
    ) -> Dict[str, Any]:
        """Cancel a waitlist entry."""
        cursor = conn.cursor()
        entry = cursor.execute("SELECT * FROM accommodation_waitlist WHERE id = ?;", (waitlist_id,)).fetchone()
        if not entry:
            raise HTTPException(status_code=404, detail=f"Waitlist entry #{waitlist_id} not found.")

        cursor.execute("""
            UPDATE accommodation_waitlist
            SET status = 'Cancelled',
                decision_notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reason, waitlist_id))

        conn.commit()
        return {"status": "success", "waitlist_id": waitlist_id, "message": "Waitlist entry cancelled."}

    # =========================================================================
    # 6. PHYSICAL CHECK-IN & OCCUPANCY ACTIVATION
    # =========================================================================

    @classmethod
    def confirm_checkin(
        cls,
        conn: sqlite3.Connection,
        data: CheckinConfirmationCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Confirm student physical check-in and record occupancy confirmation."""
        cursor = conn.cursor()
        alloc = cursor.execute("SELECT * FROM room_allocations WHERE id = ?;", (data.allocation_id,)).fetchone()
        if not alloc:
            raise HTTPException(status_code=404, detail=f"Allocation #{data.allocation_id} not found.")

        if alloc["allocation_status"] != "Active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot confirm check-in for inactive allocation ({alloc['allocation_status']})."
            )

        checkin_date_str = data.actual_checkin_date or date.today().strftime("%Y-%m-%d")

        cursor.execute("""
            INSERT INTO checkin_confirmations (
                allocation_id, student_id, expected_checkin_date, actual_checkin_date,
                status, verified_by_user_id, inspection_id, remarks
            ) VALUES (?, ?, ?, ?, 'Checked In', ?, ?, ?);
        """, (
            data.allocation_id, alloc["student_id"], alloc["start_date"], checkin_date_str,
            actor_user_id, data.inspection_id, data.remarks
        ))
        conf_id = cursor.lastrowid

        # Update allocation checkin_date
        cursor.execute("""
            UPDATE room_allocations
            SET checkin_date = COALESCE(checkin_date, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (checkin_date_str, data.allocation_id))

        conn.commit()
        return {
            "status": "success",
            "confirmation_id": conf_id,
            "allocation_id": data.allocation_id,
            "checkin_date": checkin_date_str,
            "message": "Student physical check-in confirmed and occupancy activated."
        }

    # =========================================================================
    # 7. STANDARD ACCOMMODATION REPORTS SUITE (14 REPORTS)
    # =========================================================================

    @classmethod
    def generate_report(
        cls,
        conn: sqlite3.Connection,
        report_type: str,
        export_format: str = "json"
    ) -> Any:
        """Generate one of 14 standard accommodation reports in JSON or CSV."""
        cursor = conn.cursor()
        report_key = report_type.lower().strip()

        if report_key == "reservations_master":
            rows = cursor.execute("""
                SELECT r.id, r.reservation_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel, rm.room_number, b.bed_number, r.reservation_category,
                       r.start_date, r.end_date, r.expiration_date, r.status, r.created_at
                FROM room_reservations r
                JOIN students s ON r.student_id = s.id
                JOIN hostels h ON r.hostel_id = h.id
                JOIN rooms rm ON r.room_id = rm.id
                JOIN beds b ON r.bed_id = b.id
                ORDER BY r.id DESC;
            """).fetchall()

        elif report_key == "pending_reservations":
            rows = cursor.execute("""
                SELECT r.id, r.reservation_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel, rm.room_number, b.bed_number, r.start_date, r.expiration_date, r.priority
                FROM room_reservations r
                JOIN students s ON r.student_id = s.id
                JOIN hostels h ON r.hostel_id = h.id
                JOIN rooms rm ON r.room_id = rm.id
                JOIN beds b ON r.bed_id = b.id
                WHERE r.status = 'Pending Approval'
                ORDER BY r.priority ASC, r.id ASC;
            """).fetchall()

        elif report_key == "confirmed_reservations":
            rows = cursor.execute("""
                SELECT r.id, r.reservation_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel, rm.room_number, b.bed_number, r.start_date, r.expiration_date, r.status
                FROM room_reservations r
                JOIN students s ON r.student_id = s.id
                JOIN hostels h ON r.hostel_id = h.id
                JOIN rooms rm ON r.room_id = rm.id
                JOIN beds b ON r.bed_id = b.id
                WHERE r.status IN ('Approved', 'Confirmed')
                ORDER BY r.start_date ASC;
            """).fetchall()

        elif report_key == "expiring_reservations":
            seven_days = (date.today() + timedelta(days=7)).strftime("%Y-%m-%d")
            rows = cursor.execute("""
                SELECT r.id, r.reservation_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel, rm.room_number, b.bed_number, r.expiration_date, r.status
                FROM room_reservations r
                JOIN students s ON r.student_id = s.id
                JOIN hostels h ON r.hostel_id = h.id
                JOIN rooms rm ON r.room_id = rm.id
                JOIN beds b ON r.bed_id = b.id
                WHERE r.status IN ('Pending Approval', 'Approved', 'Confirmed')
                  AND r.expiration_date <= ?
                ORDER BY r.expiration_date ASC;
            """, (seven_days,)).fetchall()

        elif report_key == "transfers_master":
            rows = cursor.execute("""
                SELECT rt.id, rt.transfer_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       rt.transfer_type, rt.category, rt.reason, rt.status, rt.requested_at
                FROM room_transfers rt
                JOIN students s ON rt.student_id = s.id
                ORDER BY rt.id DESC;
            """).fetchall()

        elif report_key == "pending_transfers":
            rows = cursor.execute("""
                SELECT rt.id, rt.transfer_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       rt.transfer_type, rt.category, rt.reason, rt.priority, rt.requested_at
                FROM room_transfers rt
                JOIN students s ON rt.student_id = s.id
                WHERE rt.status = 'Pending'
                ORDER BY rt.priority ASC, rt.id ASC;
            """).fetchall()

        elif report_key == "completed_transfers":
            rows = cursor.execute("""
                SELECT rt.id, rt.transfer_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       rt.from_bed_id, rt.to_bed_id, rt.reviewed_at, rt.status
                FROM room_transfers rt
                JOIN students s ON rt.student_id = s.id
                WHERE rt.status = 'Completed'
                ORDER BY rt.id DESC;
            """).fetchall()

        elif report_key == "occupancy_summary":
            overview = cls.get_occupancy_overview(conn)
            data = overview["hostel_breakdowns"]
            if export_format == "csv":
                return cls._to_csv(data, ["hostel_id", "name", "hostel_type", "total_rooms", "total_beds", "occupied_beds", "available_beds", "reserved_beds", "occupancy_rate_pct"])
            return {"report_type": report_type, "summary": overview, "data": data}

        elif report_key == "vacancy_roster":
            vacancies = cls.discover_vacancies(conn)
            data = vacancies["available_beds"]
            if export_format == "csv":
                return cls._to_csv(data, ["bed_id", "bed_number", "bed_status", "room_number", "room_type", "hostel_name"])
            return {"report_type": report_type, "data": data}

        elif report_key == "roommate_directory":
            rows = cursor.execute("""
                SELECT rm.room_number, h.name AS hostel, b.bed_number,
                       s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       s.branch, s.academic_year, ra.checkin_date
                FROM room_allocations ra
                JOIN rooms rm ON ra.room_id = rm.id
                JOIN beds b ON ra.bed_id = b.id
                JOIN students s ON ra.student_id = s.id
                JOIN floors f ON rm.floor_id = f.id
                JOIN buildings bl ON f.building_id = bl.id
                JOIN hostels h ON bl.hostel_id = h.id
                WHERE ra.allocation_status = 'Active'
                ORDER BY h.name, rm.room_number, b.bed_number;
            """).fetchall()

        elif report_key == "waitlist_roster":
            rows = cursor.execute("""
                SELECT w.id, w.waitlist_code, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel, w.preferred_room_type, w.priority, w.position, w.status, w.request_date
                FROM accommodation_waitlist w
                JOIN students s ON w.student_id = s.id
                JOIN hostels h ON w.hostel_id = h.id
                ORDER BY w.priority ASC, w.position ASC;
            """).fetchall()

        elif report_key == "checkin_status":
            rows = cursor.execute("""
                SELECT c.id, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       c.actual_checkin_date, c.status, c.remarks, c.created_at
                FROM checkin_confirmations c
                JOIN students s ON c.student_id = s.id
                ORDER BY c.id DESC;
            """).fetchall()

        elif report_key == "overstay_discrepancy":
            today_str = date.today().strftime("%Y-%m-%d")
            rows = cursor.execute("""
                SELECT ra.id AS allocation_id, s.student_id, s.first_name || ' ' || s.last_name AS student_name,
                       h.name AS hostel, rm.room_number, b.bed_number, ra.start_date, ra.end_date
                FROM room_allocations ra
                JOIN students s ON ra.student_id = s.id
                JOIN rooms rm ON ra.room_id = rm.id
                JOIN beds b ON ra.bed_id = b.id
                JOIN floors f ON rm.floor_id = f.id
                JOIN buildings bl ON f.building_id = bl.id
                JOIN hostels h ON bl.hostel_id = h.id
                WHERE ra.allocation_status = 'Active'
                  AND ra.end_date IS NOT NULL
                  AND ra.end_date < ?;
            """, (today_str,)).fetchall()

        elif report_key == "utilization_trends":
            rows = cursor.execute("""
                SELECT snapshot_date, total_rooms, total_beds, occupied_beds, available_beds,
                       reserved_beds, occupancy_rate_pct, utilization_rate_pct
                FROM occupancy_snapshots
                ORDER BY snapshot_date DESC LIMIT 30;
            """).fetchall()
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown report type '{report_type}'. Supported: reservations_master, pending_reservations, confirmed_reservations, expiring_reservations, transfers_master, pending_transfers, completed_transfers, occupancy_summary, vacancy_roster, roommate_directory, waitlist_roster, checkin_status, overstay_discrepancy, utilization_trends."
            )

        data = [dict(r) for r in rows]
        if export_format == "csv":
            fieldnames = data[0].keys() if data else ["id"]
            return cls._to_csv(data, list(fieldnames))

        return {"report_type": report_type, "count": len(data), "data": data}

    # =========================================================================
    # HELPER UTILITIES
    # =========================================================================

    @classmethod
    def _resolve_student(cls, cursor: sqlite3.Cursor, student_identifier: Union[int, str]) -> Optional[sqlite3.Row]:
        """Resolve student by primary key ID or unique enrollment number."""
        raw_key = str(student_identifier).strip()
        row = cursor.execute("""
            SELECT id, student_id, first_name, last_name, status, gender, branch, academic_year
            FROM students
            WHERE UPPER(TRIM(student_id)) = UPPER(?);
        """, (raw_key,)).fetchone()

        if not row and raw_key.isdigit():
            row = cursor.execute("""
                SELECT id, student_id, first_name, last_name, status, gender, branch, academic_year
                FROM students
                WHERE id = ?;
            """, (int(raw_key),)).fetchone()

        return row

    @staticmethod
    def _to_csv(data: List[Dict[str, Any]], fieldnames: List[str]) -> Response:
        """Convert a list of dicts to CSV response."""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in data:
            writer.writerow(row)
        content = output.getvalue()
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=report.csv"}
        )
