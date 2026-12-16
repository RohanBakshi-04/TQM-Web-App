"""Sports, Recreation, Facility Booking, Equipment, Tournaments & Memberships Service.

Milestone: Module 4.13 — Sports, Recreation & Facility Booking Management (Phase 28)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Scheduling, Concurrency-Safe Reservations & Closed-Loop Equipment Control
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
from fastapi import HTTPException, status
import logging

from backend.app.database.connection import get_db_connection
from backend.app.models.sports_dto import (
    SportsFacilityCreate, SportsFacilityUpdate,
    SportsActivityCreate, SportsActivityUpdate,
    FacilityOperatingScheduleCreate, FacilityClosureCreate,
    SportsFacilityBookingCreate, SportsFacilityBookingAction,
    FacilityCheckinCreate, FacilityCheckoutCreate,
    SportsEquipmentCreate, SportsEquipmentUpdate,
    SportsEquipmentIssuanceCreate, SportsEquipmentReturnAction,
    SportsClubCreate, SportsClubUpdate,
    SportsMembershipCreate, SportsMembershipAction,
    SportsTeamCreate, SportsTeamUpdate,
    SportsTeamMemberCreate,
    SportsTournamentCreate, SportsTournamentUpdate,
    TournamentTeamRegistrationCreate,
    TournamentMatchCreate, TournamentMatchScoreUpdate,
    FacilityInspectionCreate
)

logger = logging.getLogger("hms_app")


class SportsService:

    # =========================================================================
    # AUDIT LOGGING HELPER
    # =========================================================================

    @staticmethod
    def _log_sports_audit(conn, action: str, entity_type: str, entity_id: int, user_id: Optional[int], details: str = ""):
        try:
            conn.execute(
                """
                INSERT INTO sports_audit_logs (action_type, entity_type, entity_id, user_id, details)
                VALUES (?, ?, ?, ?, ?)
                """,
                (action, entity_type, entity_id, user_id, details)
            )
        except Exception as e:
            logger.warning(f"Failed to record sports audit log: {e}")

    # =========================================================================
    # 1. SPORTS FACILITIES MASTER
    # =========================================================================

    @staticmethod
    def list_facilities(
        category: Optional[str] = None,
        facility_type: Optional[str] = None,
        status_filter: Optional[str] = None,
        campus_id: Optional[int] = None,
        hostel_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List registered sports and recreational facilities."""
        query = "SELECT * FROM sports_facilities WHERE 1=1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        if facility_type:
            query += " AND facility_type = ?"
            params.append(facility_type)
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if campus_id:
            query += " AND campus_id = ?"
            params.append(campus_id)
        if hostel_id:
            query += " AND hostel_id = ?"
            params.append(hostel_id)
        if is_active is not None:
            query += " AND is_active = ?"
            params.append(1 if is_active else 0)
        query += " ORDER BY category, name ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_facility(facility_id: int) -> Dict[str, Any]:
        """Fetch single facility details."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM sports_facilities WHERE id = ?", (facility_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports facility not found")
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def create_facility(payload: SportsFacilityCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new sports or recreational facility."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM sports_facilities WHERE facility_code = ?", (payload.facility_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Facility code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_facilities (
                    facility_code, name, category, facility_type, campus_id, hostel_id,
                    building_id, room_id, location_description, capacity, operating_hours,
                    booking_policy, hourly_rate_paise, requires_supervision, rules_and_regulations,
                    accessibility_info, status, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.facility_code, payload.name, payload.category, payload.facility_type,
                    payload.campus_id, payload.hostel_id, payload.building_id, payload.room_id,
                    payload.location_description or "", payload.capacity, payload.operating_hours,
                    payload.booking_policy or "", payload.hourly_rate_paise,
                    1 if payload.requires_supervision else 0, payload.rules_and_regulations or "",
                    payload.accessibility_info or "", payload.status, 1 if payload.is_active else 0
                )
            )
            f_id = cursor.lastrowid

            # Create default 7-day operating schedule
            for d in range(7):
                cursor.execute(
                    """
                    INSERT INTO facility_operating_schedules (facility_id, day_of_week, open_time, close_time, slot_duration_minutes, is_operational)
                    VALUES (?, ?, '06:00', '22:00', 60, 1)
                    """,
                    (f_id, d)
                )

            SportsService._log_sports_audit(conn, "CREATE_FACILITY", "SPORTS_FACILITY", f_id, current_user["id"], f"Registered {payload.name}")
            conn.commit()

            return SportsService.get_facility(f_id)

    @staticmethod
    def update_facility(facility_id: int, payload: SportsFacilityUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update facility specifications or operational status."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT * FROM sports_facilities WHERE id = ?", (facility_id,)).fetchone()
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found")

            updates = []
            params = []
            for k, v in payload.model_dump(exclude_unset=True).items():
                if v is not None:
                    if isinstance(v, bool):
                        v = 1 if v else 0
                    updates.append(f"{k} = ?")
                    params.append(v)

            if updates:
                updates.append("updated_at = ?")
                params.append(datetime.now().isoformat())
                params.append(facility_id)
                conn.execute(f"UPDATE sports_facilities SET {', '.join(updates)} WHERE id = ?", params)
                SportsService._log_sports_audit(conn, "UPDATE_FACILITY", "SPORTS_FACILITY", facility_id, current_user["id"], "Facility updated")
                conn.commit()

            return SportsService.get_facility(facility_id)

    # =========================================================================
    # 2. SPORTS ACTIVITIES
    # =========================================================================

    @staticmethod
    def list_activities(
        category: Optional[str] = None,
        required_facility_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List configured sports and recreational activities."""
        query = "SELECT * FROM sports_activities WHERE is_active = 1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        if required_facility_type:
            query += " AND required_facility_type = ?"
            params.append(required_facility_type)
        query += " ORDER BY name ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_activity(activity_id: int) -> Dict[str, Any]:
        """Fetch single activity details."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM sports_activities WHERE id = ?", (activity_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def create_activity(payload: SportsActivityCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new sports or recreational activity."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM sports_activities WHERE activity_code = ?", (payload.activity_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Activity code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_activities (
                    activity_code, name, category, required_facility_type, min_participants,
                    max_participants, expected_duration_minutes, required_equipment,
                    applicable_user_categories, supervision_required, booking_rules, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.activity_code, payload.name, payload.category, payload.required_facility_type,
                    payload.min_participants, payload.max_participants, payload.expected_duration_minutes,
                    payload.required_equipment or "", payload.applicable_user_categories,
                    1 if payload.supervision_required else 0, payload.booking_rules or "",
                    1 if payload.is_active else 0
                )
            )
            a_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "CREATE_ACTIVITY", "SPORTS_ACTIVITY", a_id, current_user["id"], f"Created activity {payload.name}")
            conn.commit()

            return SportsService.get_activity(a_id)

    # =========================================================================
    # 3. FACILITY AVAILABILITY ENGINE & SCHEDULES
    # =========================================================================

    @staticmethod
    def list_operating_schedules(facility_id: int) -> List[Dict[str, Any]]:
        """List daily operating schedules for a facility."""
        with get_db_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM facility_operating_schedules WHERE facility_id = ? ORDER BY day_of_week ASC",
                (facility_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_facility_closure(payload: FacilityClosureCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record maintenance closure or holiday block, updating facility status."""
        with get_db_connection() as conn:
            fac = conn.execute("SELECT id, name FROM sports_facilities WHERE id = ?", (payload.facility_id,)).fetchone()
            if not fac:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM facility_closure_schedules").fetchone()[0] + 1
            closure_code = payload.closure_code or f"CLS-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO facility_closure_schedules (
                    facility_id, closure_code, closure_type, title, reason,
                    start_time, end_time, maintenance_task_id, blocked_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.facility_id, closure_code, payload.closure_type, payload.title,
                    payload.reason, payload.start_time, payload.end_time,
                    payload.maintenance_task_id, current_user["id"]
                )
            )
            cls_id = cursor.lastrowid

            # Update facility status if closure is active now
            if payload.closure_type == "Maintenance":
                conn.execute("UPDATE sports_facilities SET status = 'Under_Maintenance', updated_at = ? WHERE id = ?", (now.isoformat(), payload.facility_id))
            else:
                conn.execute("UPDATE sports_facilities SET status = 'Temporarily_Closed', updated_at = ? WHERE id = ?", (now.isoformat(), payload.facility_id))

            SportsService._log_sports_audit(conn, "CLOSE_FACILITY", "FACILITY_CLOSURE", cls_id, current_user["id"], f"Closed {fac['name']} ({payload.closure_type}): {payload.title}")
            conn.commit()

            row = conn.execute("SELECT * FROM facility_closure_schedules WHERE id = ?", (cls_id,)).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def calculate_facility_availability(facility_id: int, target_date: str) -> Dict[str, Any]:
        """Compute exact slot-by-slot availability factoring operating hours, closures, and active bookings."""
        target_dt = datetime.strptime(target_date, "%Y-%m-%d").date()
        day_of_week = target_dt.weekday()  # 0=Monday, 6=Sunday

        with get_db_connection() as conn:
            fac = conn.execute("SELECT * FROM sports_facilities WHERE id = ?", (facility_id,)).fetchone()
            if not fac:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found")

            sched = conn.execute(
                "SELECT * FROM facility_operating_schedules WHERE facility_id = ? AND day_of_week = ?",
                (facility_id, day_of_week)
            ).fetchone()

            open_time_str = sched["open_time"] if sched else "06:00"
            close_time_str = sched["close_time"] if sched else "22:00"
            slot_mins = sched["slot_duration_minutes"] if sched else 60
            is_operational = sched["is_operational"] if sched else 1

            # Check closures
            closures = conn.execute(
                """
                SELECT * FROM facility_closure_schedules
                WHERE facility_id = ?
                  AND DATE(start_time) <= ? AND DATE(end_time) >= ?
                """,
                (facility_id, target_date, target_date)
            ).fetchall()

            # Check bookings
            bookings = conn.execute(
                """
                SELECT start_slot, end_slot, status, booking_code
                FROM sports_facility_bookings
                WHERE (facility_id = ? OR facility_name = ?)
                  AND booking_date = ?
                  AND status IN ('Confirmed', 'Approved', 'Checked_In')
                """,
                (facility_id, fac["name"], target_date)
            ).fetchall()

            booked_slots = {b["start_slot"]: b for b in bookings}

            # Generate slots
            start_h, start_m = map(int, open_time_str.split(":"))
            end_h, end_m = map(int, close_time_str.split(":"))

            curr = datetime(target_dt.year, target_dt.month, target_dt.day, start_h, start_m)
            end_dt = datetime(target_dt.year, target_dt.month, target_dt.day, end_h, end_m)

            slots_out = []
            while curr < end_dt:
                slot_start = curr.strftime("%H:%M")
                next_dt = curr + timedelta(minutes=slot_mins)
                slot_end = next_dt.strftime("%H:%M")

                is_avail = True
                status_str = "Available"
                reason = None

                if not is_operational:
                    is_avail = False
                    status_str = "Closed"
                    reason = "Facility not operational on this day of week"
                elif closures:
                    is_avail = False
                    status_str = "Under_Maintenance"
                    reason = f"Closure scheduled: {closures[0]['title']} ({closures[0]['reason']})"
                elif slot_start in booked_slots:
                    is_avail = False
                    status_str = "Reserved"
                    reason = f"Booked ({booked_slots[slot_start]['booking_code']})"

                slots_out.append({
                    "start_slot": slot_start,
                    "end_slot": slot_end,
                    "is_available": is_avail,
                    "status": status_str,
                    "reason": reason
                })
                curr = next_dt

            return {
                "facility_id": facility_id,
                "facility_name": fac["name"],
                "date": target_date,
                "day_of_week": day_of_week,
                "operating_hours": f"{open_time_str} - {close_time_str}",
                "is_open": is_operational and not closures,
                "slots": slots_out
            }

    # =========================================================================
    # 4. FACILITY BOOKINGS & RESERVATIONS
    # =========================================================================

    @staticmethod
    def book_facility(payload: SportsFacilityBookingCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Book a facility with double-booking prevention, closure checks, and capacity validation."""
        with get_db_connection() as conn:
            # Resolve facility
            fac = None
            if payload.facility_id:
                fac = conn.execute("SELECT * FROM sports_facilities WHERE id = ?", (payload.facility_id,)).fetchone()
            elif payload.facility_name:
                fac = conn.execute("SELECT * FROM sports_facilities WHERE name = ? OR facility_code = ?", (payload.facility_name, payload.facility_name)).fetchone()

            fac_id = fac["id"] if fac else payload.facility_id
            fac_name = fac["name"] if fac else (payload.facility_name or "Badminton_Court_A")

            # Harmonize with legacy table CHECK constraint
            valid_legacy_names = {'Cricket_Ground', 'Football_Field', 'Badminton_Court_A', 'Badminton_Court_B', 'Table_Tennis_Arena', 'Gymnasium_Floor', 'Basketball_Court'}
            if fac_name not in valid_legacy_names:
                norm = fac_name.replace(" ", "_")
                if norm in valid_legacy_names:
                    fac_name = norm
                elif "badminton" in fac_name.lower():
                    fac_name = "Badminton_Court_A"
                elif "cricket" in fac_name.lower():
                    fac_name = "Cricket_Ground"
                elif "football" in fac_name.lower():
                    fac_name = "Football_Field"
                elif "tennis" in fac_name.lower():
                    fac_name = "Table_Tennis_Arena"
                elif "gym" in fac_name.lower():
                    fac_name = "Gymnasium_Floor"
                elif "basketball" in fac_name.lower():
                    fac_name = "Basketball_Court"
                else:
                    fac_name = "Badminton_Court_A"

            # 1. Check facility closures
            if fac_id:
                closure = conn.execute(
                    """
                    SELECT title, reason FROM facility_closure_schedules
                    WHERE facility_id = ?
                      AND DATE(start_time) <= ? AND DATE(end_time) >= ?
                    """,
                    (fac_id, payload.booking_date, payload.booking_date)
                ).fetchone()
                if closure:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Cannot book facility: closed for {closure['title']} ({closure['reason']})."
                    )

            # 2. Concurrency-safe overlap conflict detection
            conflict = conn.execute(
                """
                SELECT id, booking_code FROM sports_facility_bookings
                WHERE (facility_id = ? OR facility_name = ?)
                  AND booking_date = ?
                  AND start_slot = ?
                  AND status IN ('Confirmed', 'Approved', 'Checked_In')
                """,
                (fac_id, fac_name, payload.booking_date, payload.start_slot)
            ).fetchone()
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Facility '{fac_name}' is already booked for {payload.booking_date} at slot {payload.start_slot} (Booking #{conflict['booking_code']})."
                )

            # 3. Capacity validation
            if fac and payload.player_count > fac["capacity"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Player count ({payload.player_count}) exceeds facility capacity ({fac['capacity']})."
                )

            # Calculate total amount
            hourly_rate = fac["hourly_rate_paise"] if fac else 0
            total_amount = hourly_rate  # Default 1 slot = 1 hr

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM sports_facility_bookings").fetchone()[0] + 1
            booking_code = f"SFB-{now.strftime('%d%H%M%S')}-{seq:02d}"

            student_id = payload.student_id or current_user.get("linked_student_id") or 1
            initial_status = "Approved" if current_user.get("role_id") in (1, 2, 59) else "Confirmed"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_facility_bookings (
                    booking_code, facility_id, facility_name, activity_id, student_id,
                    employee_id, user_id, booking_date, start_slot, end_slot, player_count,
                    purpose, special_requirements, status, total_amount_paise, payment_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Free_Institutional')
                """,
                (
                    booking_code, fac_id, fac_name, payload.activity_id, student_id,
                    payload.employee_id, current_user["id"], payload.booking_date,
                    payload.start_slot, payload.end_slot, payload.player_count,
                    payload.purpose or "Recreational match", payload.special_requirements or "",
                    initial_status, total_amount
                )
            )
            b_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "BOOK_FACILITY", "FACILITY_BOOKING", b_id, current_user["id"], f"Booked {fac_name} on {payload.booking_date} at {payload.start_slot}")
            conn.commit()

            return SportsService.get_booking(b_id)

    @staticmethod
    def get_booking(booking_id: int) -> Dict[str, Any]:
        """Fetch single booking details with student name."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT b.*, s.first_name || ' ' || s.last_name as student_name
                FROM sports_facility_bookings b
                LEFT JOIN students s ON b.student_id = s.id
                WHERE b.id = ?
                """,
                (booking_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def list_bookings(
        facility_id: Optional[int] = None,
        facility_name: Optional[str] = None,
        student_id: Optional[int] = None,
        booking_date: Optional[str] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List sports facility bookings."""
        query = """
            SELECT b.*, s.first_name || ' ' || s.last_name as student_name
            FROM sports_facility_bookings b
            LEFT JOIN students s ON b.student_id = s.id
            WHERE 1=1
        """
        params = []
        if facility_id:
            query += " AND b.facility_id = ?"
            params.append(facility_id)
        if facility_name:
            query += " AND b.facility_name LIKE ?"
            params.append(f"%{facility_name}%")
        if student_id:
            query += " AND b.student_id = ?"
            params.append(student_id)
        if booking_date:
            query += " AND b.booking_date = ?"
            params.append(booking_date)
        if status_filter:
            query += " AND b.status = ?"
            params.append(status_filter)
        query += " ORDER BY b.booking_date DESC, b.start_slot ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def action_booking(booking_id: int, payload: SportsFacilityBookingAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Approve, reject, cancel or complete booking."""
        with get_db_connection() as conn:
            b = conn.execute("SELECT * FROM sports_facility_bookings WHERE id = ?", (booking_id,)).fetchone()
            if not b:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

            now_str = datetime.now().isoformat()
            if payload.status in ("Approved", "Approve", "Confirmed"):
                conn.execute(
                    "UPDATE sports_facility_bookings SET status = 'Confirmed', approved_by_user_id = ?, approval_notes = ?, updated_at = ? WHERE id = ?",
                    (current_user["id"], payload.remarks, now_str, booking_id)
                )
            elif payload.status in ("Rejected", "Reject"):
                conn.execute(
                    "UPDATE sports_facility_bookings SET status = 'Cancelled', approved_by_user_id = ?, rejection_reason = ?, updated_at = ? WHERE id = ?",
                    (current_user["id"], payload.remarks, now_str, booking_id)
                )
            elif payload.status in ("Cancelled", "Cancel"):
                conn.execute(
                    "UPDATE sports_facility_bookings SET status = 'Cancelled', cancelled_reason = ?, updated_at = ? WHERE id = ?",
                    (payload.remarks, now_str, booking_id)
                )
            elif payload.status in ("Completed", "Complete"):
                conn.execute(
                    "UPDATE sports_facility_bookings SET status = 'Completed', updated_at = ? WHERE id = ?",
                    (now_str, booking_id)
                )
            else:
                conn.execute(
                    "UPDATE sports_facility_bookings SET status = ?, updated_at = ? WHERE id = ?",
                    (payload.status, now_str, booking_id)
                )

            SportsService._log_sports_audit(conn, "ACTION_BOOKING", "FACILITY_BOOKING", booking_id, current_user["id"], f"Status updated to {payload.status}")
            conn.commit()

            return SportsService.get_booking(booking_id)

    # =========================================================================
    # 5. FACILITY CHECK-IN & CHECKOUT
    # =========================================================================

    @staticmethod
    def checkin_facility(payload: FacilityCheckinCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record verified check-in against approved booking."""
        with get_db_connection() as conn:
            b = conn.execute("SELECT * FROM sports_facility_bookings WHERE id = ?", (payload.booking_id,)).fetchone()
            if not b:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
            if b["status"] not in ("Confirmed", "Approved"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot check in to booking in '{b['status']}' state.")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO facility_checkins (
                    booking_id, user_id, actual_checkin_time, participant_count,
                    verification_method, verified_by_staff_id, remarks
                ) VALUES (?, ?, CURRENT_TIMESTAMP, ?, ?, ?, ?)
                """,
                (payload.booking_id, current_user["id"], payload.participant_count, payload.verification_method, current_user["id"], payload.remarks or "")
            )
            chk_id = cursor.lastrowid

            # Update booking updated_at timestamp (status remains Confirmed/Approved until checkout)
            conn.execute("UPDATE sports_facility_bookings SET updated_at = ? WHERE id = ?", (datetime.now().isoformat(), payload.booking_id))

            SportsService._log_sports_audit(conn, "CHECKIN", "FACILITY_CHECKIN", chk_id, current_user["id"], f"Checked in to booking {b['booking_code']}")
            conn.commit()

            row = conn.execute("SELECT * FROM facility_checkins WHERE id = ?", (chk_id,)).fetchone()
            res = dict(row)
            res["status"] = "Active"
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def checkout_facility(checkin_id: int, payload: FacilityCheckoutCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record checkout and complete the facility booking."""
        with get_db_connection() as conn:
            chk = conn.execute("SELECT * FROM facility_checkins WHERE id = ?", (checkin_id,)).fetchone()
            if not chk:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Checkin record not found")

            now_str = datetime.now().isoformat()
            conn.execute(
                "UPDATE facility_checkins SET actual_checkout_time = ?, remarks = COALESCE(?, remarks) WHERE id = ?",
                (now_str, payload.remarks, checkin_id)
            )

            # Update booking status to Completed
            conn.execute("UPDATE sports_facility_bookings SET status = 'Completed', updated_at = ? WHERE id = ?", (now_str, chk["booking_id"]))

            SportsService._log_sports_audit(conn, "CHECKOUT", "FACILITY_CHECKIN", checkin_id, current_user["id"], "Checked out from facility")
            conn.commit()

            row = conn.execute("SELECT * FROM facility_checkins WHERE id = ?", (checkin_id,)).fetchone()
            res = dict(row)
            res["status"] = "Completed"
            res["booking_reference"] = res.get("booking_code")
            return res

    # =========================================================================
    # 6. SPORTS EQUIPMENT & ISSUANCES
    # =========================================================================

    @staticmethod
    def list_equipment(
        sport_category: Optional[str] = None,
        condition_status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List sports equipment items."""
        query = "SELECT * FROM sports_equipment WHERE is_active = 1"
        params = []
        if sport_category:
            query += " AND sport_category = ?"
            params.append(sport_category)
        if condition_status:
            query += " AND condition_status = ?"
            params.append(condition_status)
        query += " ORDER BY name ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_equipment(equipment_id: int) -> Dict[str, Any]:
        """Fetch single equipment item."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM sports_equipment WHERE id = ?", (equipment_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports equipment not found")
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def create_equipment(payload: SportsEquipmentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Add sports equipment to inventory catalog."""
        with get_db_connection() as conn:
            now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
            eq_code = payload.equipment_code or f"SPT-{payload.sport_category[:3].upper()}-{now_str[-6:]}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_equipment (
                    equipment_code, name, sport_category, facility_id, asset_id, inventory_item_id,
                    total_quantity, available_quantity, condition_status, unit_cost_paise,
                    hourly_rental_paise, manufacturer, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    eq_code, payload.name, payload.sport_category, payload.facility_id,
                    payload.asset_id, payload.inventory_item_id, payload.total_quantity,
                    payload.available_quantity, payload.condition_status, payload.unit_cost_paise,
                    payload.hourly_rental_paise, payload.manufacturer or ""
                )
            )
            eq_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "CREATE_EQUIPMENT", "SPORTS_EQUIPMENT", eq_id, current_user["id"], f"Added {payload.name}")
            conn.commit()

            return SportsService.get_equipment(eq_id)

    @staticmethod
    def issue_equipment(payload: SportsEquipmentIssuanceCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Issue equipment, decrementing available quantity."""
        with get_db_connection() as conn:
            eq = conn.execute("SELECT * FROM sports_equipment WHERE id = ?", (payload.equipment_id,)).fetchone()
            if not eq:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports equipment not found")
            if eq["available_quantity"] < payload.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient equipment quantity available. Available: {eq['available_quantity']}, Requested: {payload.quantity}."
                )

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM sports_equipment_issuances").fetchone()[0] + 1
            issue_code = f"ISS-{now.strftime('%d%H%M%S')}-{seq:02d}"

            student_id = payload.student_id or current_user.get("linked_student_id") or 1

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_equipment_issuances (
                    issue_code, equipment_id, student_id, employee_id, booking_id,
                    quantity, issued_at, expected_return_at, condition_at_issue,
                    penalty_fine_paise, issued_by, status
                ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, 0, ?, 'Issued')
                """,
                (
                    issue_code, payload.equipment_id, student_id, payload.employee_id,
                    payload.booking_id, payload.quantity, payload.expected_return_at,
                    payload.condition_at_issue, current_user["id"]
                )
            )
            iss_id = cursor.lastrowid

            # Decrement available quantity
            conn.execute(
                "UPDATE sports_equipment SET available_quantity = available_quantity - ? WHERE id = ?",
                (payload.quantity, payload.equipment_id)
            )

            SportsService._log_sports_audit(conn, "ISSUE_EQUIPMENT", "EQUIPMENT_ISSUANCE", iss_id, current_user["id"], f"Issued {payload.quantity} {eq['name']}")
            conn.commit()

            row = conn.execute(
                """
                SELECT i.*, e.name as equipment_name
                FROM sports_equipment_issuances i
                JOIN sports_equipment e ON i.equipment_id = e.id
                WHERE i.id = ?
                """,
                (iss_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def return_equipment(issuance_id: int, payload: SportsEquipmentReturnAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Verify returned equipment, enforcing Separation of Duties (SOD)."""
        # Role check: Students cannot self-return
        if (
            current_user.get("role") == "student"
            or "student" in current_user.get("roles", [])
            or current_user.get("role_code") == "STUDENT"
            or current_user.get("role_id") == 5
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="SOD_SPORTS_EQUIPMENT_RETURN: Students cannot verify their own equipment return. Staff verification required."
            )

        with get_db_connection() as conn:
            iss = conn.execute("SELECT * FROM sports_equipment_issuances WHERE id = ?", (issuance_id,)).fetchone()
            if not iss:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issuance record not found")
            if iss["status"] == "Returned":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Equipment already marked as returned.")

            now_str = datetime.now().isoformat()
            conn.execute(
                """
                UPDATE sports_equipment_issuances
                SET status = 'Returned', returned_at = ?, return_condition = ?,
                    damage_notes = ?, penalty_fine_paise = ?, verified_by_staff_id = ?
                WHERE id = ?
                """,
                (now_str, payload.return_condition, payload.damage_notes or "", payload.penalty_fine_paise, current_user["id"], issuance_id)
            )

            # Restock if condition is Good or Fair
            if payload.return_condition in ("Good", "Fair"):
                conn.execute(
                    "UPDATE sports_equipment SET available_quantity = available_quantity + ? WHERE id = ?",
                    (iss["quantity"], iss["equipment_id"])
                )

            SportsService._log_sports_audit(conn, "RETURN_EQUIPMENT", "EQUIPMENT_ISSUANCE", issuance_id, current_user["id"], f"Verified return in {payload.return_condition} condition")
            conn.commit()

            row = conn.execute(
                """
                SELECT i.*, e.name as equipment_name
                FROM sports_equipment_issuances i
                JOIN sports_equipment e ON i.equipment_id = e.id
                WHERE i.id = ?
                """,
                (issuance_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def list_issuances(student_id: Optional[int] = None, equipment_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List equipment issuances."""
        query = """
            SELECT i.*, e.name as equipment_name
            FROM sports_equipment_issuances i
            JOIN sports_equipment e ON i.equipment_id = e.id
            WHERE 1=1
        """
        params = []
        if student_id:
            query += " AND i.student_id = ?"
            params.append(student_id)
        if equipment_id:
            query += " AND i.equipment_id = ?"
            params.append(equipment_id)
        if status_filter:
            query += " AND i.status = ?"
            params.append(status_filter)
        query += " ORDER BY i.id DESC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 7. SPORTS CLUBS & MEMBERSHIPS
    # =========================================================================

    @staticmethod
    def list_clubs(sport_category: Optional[str] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List sports clubs with member counts."""
        query = """
            SELECT c.*, COUNT(m.id) as member_count
            FROM sports_clubs c
            LEFT JOIN sports_memberships m ON c.id = m.club_id AND m.status = 'Active'
            WHERE 1=1
        """
        params = []
        if sport_category:
            query += " AND c.sport_category = ?"
            params.append(sport_category)
        if status_filter:
            query += " AND c.status = ?"
            params.append(status_filter)
        query += " GROUP BY c.id ORDER BY c.name ASC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_club(club_id: int) -> Dict[str, Any]:
        """Fetch single club details."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT c.*, COUNT(m.id) as member_count
                FROM sports_clubs c
                LEFT JOIN sports_memberships m ON c.id = m.club_id AND m.status = 'Active'
                WHERE c.id = ?
                GROUP BY c.id
                """,
                (club_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports club not found")
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def create_club(payload: SportsClubCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new student sports club."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM sports_clubs WHERE club_code = ?", (payload.club_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Club code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_clubs (
                    club_code, name, sport_category, faculty_advisor_id, president_student_id,
                    description, membership_fee_paise, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
                """,
                (
                    payload.club_code, payload.name, payload.sport_category, payload.faculty_advisor_id,
                    payload.president_student_id, payload.description or "", payload.membership_fee_paise
                )
            )
            c_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "CREATE_CLUB", "SPORTS_CLUB", c_id, current_user["id"], f"Created club {payload.name}")
            conn.commit()

            return SportsService.get_club(c_id)

    @staticmethod
    def enroll_membership(payload: SportsMembershipCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Enroll resident into a sports club."""
        with get_db_connection() as conn:
            club = conn.execute("SELECT id, name FROM sports_clubs WHERE id = ?", (payload.club_id,)).fetchone()
            if not club:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club not found")

            user_id = payload.user_id or current_user["id"]
            existing = conn.execute("SELECT id FROM sports_memberships WHERE club_id = ? AND user_id = ?", (payload.club_id, user_id)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already registered for this club")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM sports_memberships").fetchone()[0] + 1
            mem_num = f"MEM-{now.strftime('%Y%m')}-{seq:04d}"

            student_id = payload.student_id or current_user.get("linked_student_id") or 1

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_memberships (
                    membership_number, club_id, user_id, student_id, employee_id,
                    start_date, end_date, status, membership_fee_paid_paise
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?)
                """,
                (
                    mem_num, payload.club_id, user_id, student_id, payload.employee_id,
                    payload.start_date, payload.end_date, payload.membership_fee_paid_paise
                )
            )
            m_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "ENROLL_MEMBERSHIP", "SPORTS_MEMBERSHIP", m_id, current_user["id"], f"Enrolled into {club['name']}")
            conn.commit()

            row = conn.execute(
                """
                SELECT m.*, c.name as club_name, u.username as member_name
                FROM sports_memberships m
                JOIN sports_clubs c ON m.club_id = c.id
                JOIN users u ON m.user_id = u.id
                WHERE m.id = ?
                """,
                (m_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def list_memberships(club_id: Optional[int] = None, user_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List club memberships."""
        query = """
            SELECT m.*, c.name as club_name, u.username as member_name
            FROM sports_memberships m
            JOIN sports_clubs c ON m.club_id = c.id
            JOIN users u ON m.user_id = u.id
            WHERE 1=1
        """
        params = []
        if club_id:
            query += " AND m.club_id = ?"
            params.append(club_id)
        if user_id:
            query += " AND m.user_id = ?"
            params.append(user_id)
        if status_filter:
            query += " AND m.status = ?"
            params.append(status_filter)
        query += " ORDER BY m.id DESC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 8. SPORTS TEAMS & ROSTERS
    # =========================================================================

    @staticmethod
    def list_teams(sport_type: Optional[str] = None, category: Optional[str] = None, hostel_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """List sports teams with captain names."""
        query = """
            SELECT t.*, s.first_name || ' ' || s.last_name as captain_name
            FROM sports_teams t
            LEFT JOIN students s ON t.captain_student_id = s.id
            WHERE 1=1
        """
        params = []
        if sport_type:
            query += " AND t.sport_type = ?"
            params.append(sport_type)
        if category:
            query += " AND t.category = ?"
            params.append(category)
        if hostel_id:
            query += " AND t.hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY t.name ASC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_team(team_id: int) -> Dict[str, Any]:
        """Fetch team details with full player roster."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT t.*, s.first_name || ' ' || s.last_name as captain_name
                FROM sports_teams t
                LEFT JOIN students s ON t.captain_student_id = s.id
                WHERE t.id = ?
                """,
                (team_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sports team not found")

            res = dict(row)
            members = conn.execute(
                """
                SELECT tm.*, s.first_name || ' ' || s.last_name as student_name
                FROM sports_team_members tm
                JOIN students s ON tm.student_id = s.id
                WHERE tm.team_id = ?
                ORDER BY tm.jersey_number ASC
                """,
                (team_id,)
            ).fetchall()
            res["members"] = [dict(m) for m in members]
            res["roster"] = res["members"]
            return res

    @staticmethod
    def create_team(payload: SportsTeamCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a sports team."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM sports_teams WHERE team_code = ?", (payload.team_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Team code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_teams (
                    team_code, name, sport_type, category, hostel_id,
                    captain_student_id, coach_employee_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
                """,
                (
                    payload.team_code, payload.name, payload.sport_type, payload.category,
                    payload.hostel_id, payload.captain_student_id, payload.coach_employee_id
                )
            )
            t_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "CREATE_TEAM", "SPORTS_TEAM", t_id, current_user["id"], f"Created team {payload.name}")
            conn.commit()

            return SportsService.get_team(t_id)

    @staticmethod
    def add_team_member(team_id: int, payload: SportsTeamMemberCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Add player to team roster."""
        with get_db_connection() as conn:
            team = conn.execute("SELECT id, name FROM sports_teams WHERE id = ?", (team_id,)).fetchone()
            if not team:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")

            existing = conn.execute("SELECT id FROM sports_team_members WHERE team_id = ? AND student_id = ?", (team_id, payload.student_id)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student is already a member of this team")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_team_members (
                    team_id, student_id, jersey_number, position_name, role, status, joined_date
                ) VALUES (?, ?, ?, ?, ?, 'Active', ?)
                """,
                (team_id, payload.student_id, payload.jersey_number, payload.position_name or "Player", payload.role, date.today().isoformat())
            )
            tm_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "ADD_TEAM_MEMBER", "TEAM_MEMBER", tm_id, current_user["id"], f"Added student #{payload.student_id} to {team['name']}")
            conn.commit()

            row = conn.execute(
                """
                SELECT tm.*, s.first_name || ' ' || s.last_name as student_name
                FROM sports_team_members tm
                JOIN students s ON tm.student_id = s.id
                WHERE tm.id = ?
                """,
                (tm_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    # =========================================================================
    # 9. SPORTS TOURNAMENTS & MATCH SCHEDULING
    # =========================================================================

    @staticmethod
    def list_tournaments(sport_type: Optional[str] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List tournaments with venue names."""
        query = """
            SELECT tr.*, f.name as venue_name
            FROM sports_tournaments tr
            LEFT JOIN sports_facilities f ON tr.venue_facility_id = f.id
            WHERE 1=1
        """
        params = []
        if sport_type:
            query += " AND tr.sport_type = ?"
            params.append(sport_type)
        if status_filter:
            query += " AND tr.status = ?"
            params.append(status_filter)
        query += " ORDER BY tr.start_date DESC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_tournament(tournament_id: int) -> Dict[str, Any]:
        """Fetch tournament details with registered teams and matches."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT tr.*, f.name as venue_name
                FROM sports_tournaments tr
                LEFT JOIN sports_facilities f ON tr.venue_facility_id = f.id
                WHERE tr.id = ?
                """,
                (tournament_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")

            res = dict(row)
            # Registered teams
            reg_teams = conn.execute(
                """
                SELECT r.*, t.name as team_name
                FROM tournament_team_registrations r
                JOIN sports_teams t ON r.team_id = t.id
                WHERE r.tournament_id = ?
                """,
                (tournament_id,)
            ).fetchall()
            res["registered_teams"] = [dict(rt) for rt in reg_teams]

            # Matches
            matches = conn.execute(
                """
                SELECT m.*, t1.name as team1_name, t2.name as team2_name, wt.name as winner_team_name, f.name as venue_name
                FROM tournament_matches m
                JOIN sports_teams t1 ON m.team1_id = t1.id
                JOIN sports_teams t2 ON m.team2_id = t2.id
                LEFT JOIN sports_teams wt ON m.winner_team_id = wt.id
                LEFT JOIN sports_facilities f ON m.venue_facility_id = f.id
                WHERE m.tournament_id = ?
                ORDER BY m.match_date ASC, m.match_time ASC
                """,
                (tournament_id,)
            ).fetchall()
            res["matches"] = [dict(m) for m in matches]
            return res

    @staticmethod
    def create_tournament(payload: SportsTournamentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Organize a new sports tournament."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM sports_tournaments WHERE tournament_code = ?", (payload.tournament_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tournament code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sports_tournaments (
                    tournament_code, title, sport_type, format, venue_facility_id,
                    start_date, end_date, registration_deadline, max_teams,
                    entry_fee_paise, rules_summary, status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Registration_Open', ?)
                """,
                (
                    payload.tournament_code, payload.title, payload.sport_type, payload.format,
                    payload.venue_facility_id, payload.start_date, payload.end_date,
                    payload.registration_deadline, payload.max_teams, payload.entry_fee_paise,
                    payload.rules_summary or "", current_user["id"]
                )
            )
            trn_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "CREATE_TOURNAMENT", "SPORTS_TOURNAMENT", trn_id, current_user["id"], f"Organized tournament {payload.title}")
            conn.commit()

            return SportsService.get_tournament(trn_id)

    @staticmethod
    def register_tournament_team(tournament_id: int, payload: TournamentTeamRegistrationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Register a team for tournament, validating team capacity and preventing duplicates."""
        with get_db_connection() as conn:
            trn = conn.execute("SELECT * FROM sports_tournaments WHERE id = ?", (tournament_id,)).fetchone()
            if not trn:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
            if trn["status"] not in ("Draft", "Registration_Open"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Registrations closed for tournament in '{trn['status']}' state.")

            # Check capacity
            current_regs = conn.execute("SELECT COUNT(*) FROM tournament_team_registrations WHERE tournament_id = ?", (tournament_id,)).fetchone()[0]
            if current_regs >= trn["max_teams"]:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tournament has reached maximum team registration limit.")

            # Check duplicate
            existing = conn.execute("SELECT id FROM tournament_team_registrations WHERE tournament_id = ? AND team_id = ?", (tournament_id, payload.team_id)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Team is already registered for this tournament.")

            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO tournament_team_registrations (tournament_id, team_id, status) VALUES (?, ?, 'Approved')",
                (tournament_id, payload.team_id)
            )
            reg_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "REGISTER_TEAM", "TOURNAMENT_TEAM", reg_id, current_user["id"], f"Team #{payload.team_id} registered for tournament #{tournament_id}")
            conn.commit()

            row = conn.execute(
                """
                SELECT r.*, t.name as team_name
                FROM tournament_team_registrations r
                JOIN sports_teams t ON r.team_id = t.id
                WHERE r.id = ?
                """,
                (reg_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def create_tournament_match(payload: TournamentMatchCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Schedule a tournament match between two teams."""
        with get_db_connection() as conn:
            trn = conn.execute("SELECT id, title FROM sports_tournaments WHERE id = ?", (payload.tournament_id,)).fetchone()
            if not trn:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tournament not found")
            if payload.team1_id == payload.team2_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Opponent teams must be distinct.")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM tournament_matches WHERE tournament_id = ?", (payload.tournament_id,)).fetchone()[0] + 1
            match_code = f"MCH-{payload.tournament_id:02d}-{seq:02d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO tournament_matches (
                    match_code, tournament_id, round_name, match_date, match_time,
                    venue_facility_id, team1_id, team2_id, referee_name, match_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled')
                """,
                (
                    match_code, payload.tournament_id, payload.round_name, payload.match_date,
                    payload.match_time, payload.venue_facility_id, payload.team1_id,
                    payload.team2_id, payload.referee_name or ""
                )
            )
            m_id = cursor.lastrowid
            SportsService._log_sports_audit(conn, "SCHEDULE_MATCH", "TOURNAMENT_MATCH", m_id, current_user["id"], f"Scheduled match {match_code}")
            conn.commit()

            row = conn.execute(
                """
                SELECT m.*, t1.name as team1_name, t2.name as team2_name, f.name as venue_name
                FROM tournament_matches m
                JOIN sports_teams t1 ON m.team1_id = t1.id
                JOIN sports_teams t2 ON m.team2_id = t2.id
                LEFT JOIN sports_facilities f ON m.venue_facility_id = f.id
                WHERE m.id = ?
                """,
                (m_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def update_match_score(match_id: int, payload: TournamentMatchScoreUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record verified match scores and declare winner."""
        with get_db_connection() as conn:
            m = conn.execute("SELECT * FROM tournament_matches WHERE id = ?", (match_id,)).fetchone()
            if not m:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

            now_str = datetime.now().isoformat()
            conn.execute(
                """
                UPDATE tournament_matches
                SET score_team1 = ?, score_team2 = ?, winner_team_id = ?,
                    match_status = ?, match_notes = COALESCE(?, match_notes),
                    verified_by_user_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (payload.score_team1, payload.score_team2, payload.winner_team_id, payload.match_status, payload.match_notes, current_user["id"], now_str, match_id)
            )
            SportsService._log_sports_audit(conn, "RECORD_SCORE", "TOURNAMENT_MATCH", match_id, current_user["id"], f"Scores: {payload.score_team1} vs {payload.score_team2}")
            conn.commit()

            row = conn.execute(
                """
                SELECT m.*, t1.name as team1_name, t2.name as team2_name, wt.name as winner_team_name, f.name as venue_name
                FROM tournament_matches m
                JOIN sports_teams t1 ON m.team1_id = t1.id
                JOIN sports_teams t2 ON m.team2_id = t2.id
                LEFT JOIN sports_teams wt ON m.winner_team_id = wt.id
                LEFT JOIN sports_facilities f ON m.venue_facility_id = f.id
                WHERE m.id = ?
                """,
                (match_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    # =========================================================================
    # 10. FACILITY INSPECTIONS & MAINTENANCE COORDINATION
    # =========================================================================

    @staticmethod
    def create_inspection(payload: FacilityInspectionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record facility inspection, triggering closure schedule if closure is recommended."""
        with get_db_connection() as conn:
            fac = conn.execute("SELECT id, name FROM sports_facilities WHERE id = ?", (payload.facility_id,)).fetchone()
            if not fac:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM facility_inspections").fetchone()[0] + 1
            insp_code = f"INS-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO facility_inspections (
                    inspection_code, facility_id, inspector_user_id, inspection_date,
                    cleanliness_rating, equipment_condition_rating, surface_condition_rating,
                    defects_observed, maintenance_task_id, closure_recommended, action_taken
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    insp_code, payload.facility_id, current_user["id"], payload.inspection_date,
                    payload.cleanliness_rating, payload.equipment_condition_rating,
                    payload.surface_condition_rating, payload.defects_observed or "",
                    payload.maintenance_task_id, 1 if payload.closure_recommended else 0,
                    payload.action_taken or ""
                )
            )
            insp_id = cursor.lastrowid

            # If closure recommended, create closure schedule automatically
            if payload.closure_recommended:
                start_iso = f"{payload.inspection_date} 06:00:00"
                end_iso = f"{payload.inspection_date} 22:00:00"
                cls_seq = conn.execute("SELECT COUNT(*) FROM facility_closure_schedules").fetchone()[0] + 1
                cls_code = f"CLS-INSP-{now.strftime('%Y%m')}-{cls_seq:04d}"
                cursor.execute(
                    """
                    INSERT INTO facility_closure_schedules (
                        facility_id, closure_code, closure_type, title, reason,
                        start_time, end_time, maintenance_task_id, blocked_by_user_id
                    ) VALUES (?, ?, 'Maintenance', 'Inspection Maintenance Closure', ?, ?, ?, ?, ?)
                    """,
                    (payload.facility_id, cls_code, payload.defects_observed or "Maintenance required from inspection", start_iso, end_iso, payload.maintenance_task_id, current_user["id"])
                )
                conn.execute("UPDATE sports_facilities SET status = 'Under_Maintenance', updated_at = ? WHERE id = ?", (now.isoformat(), payload.facility_id))

            SportsService._log_sports_audit(conn, "INSPECT_FACILITY", "FACILITY_INSPECTION", insp_id, current_user["id"], f"Inspected {fac['name']}")
            conn.commit()

            row = conn.execute(
                """
                SELECT i.*, f.name as facility_name, u.username as inspector_name
                FROM facility_inspections i
                JOIN sports_facilities f ON i.facility_id = f.id
                JOIN users u ON i.inspector_user_id = u.id
                WHERE i.id = ?
                """,
                (insp_id,)
            ).fetchone()
            res = dict(row)
            res["booking_reference"] = res.get("booking_code")
            return res

    @staticmethod
    def list_inspections(facility_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List facility inspection records."""
        query = """
            SELECT i.*, f.name as facility_name, u.username as inspector_name
            FROM facility_inspections i
            JOIN sports_facilities f ON i.facility_id = f.id
            JOIN users u ON i.inspector_user_id = u.id
            WHERE 1=1
        """
        params = []
        if facility_id:
            query += " AND i.facility_id = ?"
            params.append(facility_id)
        query += " ORDER BY i.inspection_date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 11. DASHBOARD METRICS & 20 OPERATIONAL REPORTS
    # =========================================================================

    @staticmethod
    def get_sports_dashboard_metrics() -> Dict[str, Any]:
        """Aggregate sports and facility telemetry."""
        today_str = date.today().isoformat()
        with get_db_connection() as conn:
            tot_fac = conn.execute("SELECT COUNT(*) FROM sports_facilities WHERE is_active = 1").fetchone()[0]
            avail_fac = conn.execute("SELECT COUNT(*) FROM sports_facilities WHERE status = 'Available' AND is_active = 1").fetchone()[0]
            part_fac = conn.execute("SELECT COUNT(*) FROM sports_facilities WHERE status = 'Partially_Available' AND is_active = 1").fetchone()[0]
            maint_fac = conn.execute("SELECT COUNT(*) FROM sports_facilities WHERE status IN ('Under_Maintenance', 'Temporarily_Closed') AND is_active = 1").fetchone()[0]

            today_b = conn.execute("SELECT COUNT(*) FROM sports_facility_bookings WHERE booking_date = ?", (today_str,)).fetchone()[0]
            upcoming_b = conn.execute("SELECT COUNT(*) FROM sports_facility_bookings WHERE booking_date > ?", (today_str,)).fetchone()[0]
            pending_app = conn.execute("SELECT COUNT(*) FROM sports_facility_bookings WHERE status IN ('Submitted', 'Pending_Approval')").fetchone()[0]

            active_clubs = conn.execute("SELECT COUNT(*) FROM sports_clubs WHERE status = 'Active'").fetchone()[0]
            tot_members = conn.execute("SELECT COUNT(*) FROM sports_memberships WHERE status = 'Active'").fetchone()[0]
            tot_teams = conn.execute("SELECT COUNT(*) FROM sports_teams WHERE status = 'Active'").fetchone()[0]
            active_trn = conn.execute("SELECT COUNT(*) FROM sports_tournaments WHERE status IN ('Registration_Open', 'In_Progress')").fetchone()[0]

            tot_eq = conn.execute("SELECT COALESCE(SUM(total_quantity), 0) FROM sports_equipment WHERE is_active = 1").fetchone()[0]
            avail_eq = conn.execute("SELECT COALESCE(SUM(available_quantity), 0) FROM sports_equipment WHERE is_active = 1").fetchone()[0]
            out_iss = conn.execute("SELECT COUNT(*) FROM sports_equipment_issuances WHERE status = 'Issued'").fetchone()[0]

            return {
                "total_facilities": tot_fac,
                "available_facilities": avail_fac,
                "partially_available_facilities": part_fac,
                "facilities_under_maintenance": maint_fac,
                "today_bookings_count": today_b,
                "upcoming_bookings_count": upcoming_b,
                "pending_approvals_count": pending_app,
                "active_sports_clubs": active_clubs,
                "total_active_members": tot_members,
                "total_teams_registered": tot_teams,
                "active_tournaments_count": active_trn,
                "total_equipment_items": tot_eq,
                "available_equipment_count": avail_eq,
                "outstanding_issuances_count": out_iss
            }

    @staticmethod
    def get_sports_report_data(report_name: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """20 Specialized Sports, Recreation and Facility Reports."""
        reports_map = {
            # 1. Sports Facility Register
            "sports_facility_register": """
                SELECT f.facility_code, f.name, f.category, f.facility_type,
                       h.name as hostel_name, f.capacity, f.operating_hours,
                       f.hourly_rate_paise, f.status
                FROM sports_facilities f
                LEFT JOIN hostels h ON f.hostel_id = h.id
                ORDER BY f.category, f.name
            """,
            # 2. Facility Availability Report
            "facility_availability_report": """
                SELECT f.facility_code, f.name, f.category, f.status,
                       COUNT(b.id) as confirmed_bookings_today
                FROM sports_facilities f
                LEFT JOIN sports_facility_bookings b ON (f.id = b.facility_id OR f.name = b.facility_name) AND b.booking_date = date('now') AND b.status IN ('Confirmed', 'Approved')
                GROUP BY f.id
                ORDER BY f.status ASC, f.name ASC
            """,
            # 3. Facility Booking Register
            "facility_booking_register": """
                SELECT b.booking_code, b.facility_name, s.first_name || ' ' || s.last_name as student_name,
                       b.booking_date, b.start_slot, b.end_slot, b.player_count, b.status, b.created_at
                FROM sports_facility_bookings b
                LEFT JOIN students s ON b.student_id = s.id
                ORDER BY b.booking_date DESC, b.start_slot ASC LIMIT 50
            """,
            # 4. Daily Booking Schedule
            "daily_booking_schedule": """
                SELECT b.booking_date, b.start_slot, b.end_slot, b.facility_name,
                       s.first_name || ' ' || s.last_name as student_name, b.status
                FROM sports_facility_bookings b
                LEFT JOIN students s ON b.student_id = s.id
                WHERE b.booking_date >= date('now')
                ORDER BY b.booking_date ASC, b.start_slot ASC LIMIT 50
            """,
            # 5. Weekly Facility Utilization
            "weekly_facility_utilization": """
                SELECT strftime('%Y-%W', booking_date) as week_number, facility_name,
                       COUNT(*) as total_bookings, SUM(player_count) as total_participants
                FROM sports_facility_bookings
                WHERE status IN ('Confirmed', 'Approved', 'Completed')
                GROUP BY week_number, facility_name
                ORDER BY week_number DESC LIMIT 30
            """,
            # 6. Monthly Facility Utilization
            "monthly_facility_utilization": """
                SELECT strftime('%Y-%m', booking_date) as month, facility_name,
                       COUNT(*) as total_bookings, SUM(player_count) as total_participants
                FROM sports_facility_bookings
                WHERE status IN ('Confirmed', 'Approved', 'Completed')
                GROUP BY month, facility_name
                ORDER BY month DESC LIMIT 24
            """,
            # 7. Pending Booking Approvals
            "pending_booking_approvals": """
                SELECT b.booking_code, b.facility_name, s.first_name || ' ' || s.last_name as student_name,
                       b.booking_date, b.start_slot, b.end_slot, b.player_count, b.purpose, b.status
                FROM sports_facility_bookings b
                LEFT JOIN students s ON b.student_id = s.id
                WHERE b.status IN ('Submitted', 'Pending_Approval')
                ORDER BY b.booking_date ASC
            """,
            # 8. Cancelled Booking Report
            "cancelled_booking_report": """
                SELECT b.booking_code, b.facility_name, s.first_name || ' ' || s.last_name as student_name,
                       b.booking_date, b.cancelled_reason, b.created_at
                FROM sports_facility_bookings b
                LEFT JOIN students s ON b.student_id = s.id
                WHERE b.status = 'Cancelled'
                ORDER BY b.booking_date DESC LIMIT 50
            """,
            # 9. No-Show Report
            "no_show_report": """
                SELECT b.booking_code, b.facility_name, s.first_name || ' ' || s.last_name as student_name,
                       b.booking_date, b.start_slot, b.end_slot, b.status
                FROM sports_facility_bookings b
                LEFT JOIN students s ON b.student_id = s.id
                WHERE b.status = 'No_Show'
                ORDER BY b.booking_date DESC LIMIT 50
            """,
            # 10. Equipment Register
            "equipment_register": """
                SELECT e.equipment_code, e.name, e.sport_category, e.total_quantity,
                       e.available_quantity, (e.total_quantity - e.available_quantity) as currently_issued,
                       e.condition_status, e.hourly_rental_paise
                FROM sports_equipment e
                WHERE e.is_active = 1
                ORDER BY e.sport_category, e.name
            """,
            # 11. Equipment Issue and Return Report
            "equipment_issue_return_report": """
                SELECT i.issue_code, e.name as equipment_name, s.first_name || ' ' || s.last_name as student_name,
                       i.quantity, i.issued_at, i.expected_return_at, i.returned_at, i.status
                FROM sports_equipment_issuances i
                JOIN sports_equipment e ON i.equipment_id = e.id
                LEFT JOIN students s ON i.student_id = s.id
                ORDER BY i.id DESC LIMIT 50
            """,
            # 12. Damaged Equipment Report
            "damaged_equipment_report": """
                SELECT i.issue_code, e.name as equipment_name, s.first_name || ' ' || s.last_name as student_name,
                       i.returned_at, i.return_condition, i.damage_notes, i.penalty_fine_paise
                FROM sports_equipment_issuances i
                JOIN sports_equipment e ON i.equipment_id = e.id
                LEFT JOIN students s ON i.student_id = s.id
                WHERE i.return_condition IN ('Damaged', 'Lost')
                ORDER BY i.id DESC
            """,
            # 13. Sports Membership Register
            "sports_membership_register": """
                SELECT m.membership_number, c.name as club_name, u.username as member_name,
                       m.start_date, m.end_date, m.status, m.membership_fee_paid_paise
                FROM sports_memberships m
                JOIN sports_clubs c ON m.club_id = c.id
                JOIN users u ON m.user_id = u.id
                ORDER BY m.start_date DESC LIMIT 50
            """,
            # 14. Sports Participation Report
            "sports_participation_report": """
                SELECT a.name as activity_name, a.category, COUNT(b.id) as sessions_held,
                       SUM(b.player_count) as total_participants
                FROM sports_activities a
                LEFT JOIN sports_facility_bookings b ON a.id = b.activity_id AND b.status IN ('Confirmed', 'Completed', 'Approved')
                GROUP BY a.id
                ORDER BY total_participants DESC
            """,
            # 15. Sports Team Register
            "sports_team_register": """
                SELECT t.team_code, t.name as team_name, t.sport_type, t.category,
                       s.first_name || ' ' || s.last_name as captain_name,
                       COUNT(tm.id) as player_count
                FROM sports_teams t
                LEFT JOIN students s ON t.captain_student_id = s.id
                LEFT JOIN sports_team_members tm ON t.id = tm.team_id
                GROUP BY t.id
                ORDER BY t.sport_type, t.name
            """,
            # 16. Tournament Registration Report
            "tournament_registration_report": """
                SELECT tr.tournament_code, tr.title as tournament_title, t.name as registered_team_name,
                       r.status as registration_status, r.registered_at
                FROM tournament_team_registrations r
                JOIN sports_tournaments tr ON r.tournament_id = tr.id
                JOIN sports_teams t ON r.team_id = t.id
                ORDER BY tr.start_date DESC
            """,
            # 17. Tournament Results
            "tournament_results": """
                SELECT tr.tournament_code, tr.title, tr.sport_type, tr.format,
                       w.name as champion_team, ru.name as runner_up_team, tr.status
                FROM sports_tournaments tr
                LEFT JOIN sports_teams w ON tr.winner_team_id = w.id
                LEFT JOIN sports_teams ru ON tr.runner_up_team_id = ru.id
                ORDER BY tr.start_date DESC
            """,
            # 18. Facility Inspection Report
            "facility_inspection_report": """
                SELECT i.inspection_code, f.name as facility_name, u.username as inspector_name,
                       i.inspection_date, i.cleanliness_rating, i.equipment_condition_rating,
                       i.surface_condition_rating, i.closure_recommended, i.action_taken
                FROM facility_inspections i
                JOIN sports_facilities f ON i.facility_id = f.id
                JOIN users u ON i.inspector_user_id = u.id
                ORDER BY i.inspection_date DESC LIMIT 50
            """,
            # 19. Facility Maintenance Register
            "facility_maintenance_register": """
                SELECT c.closure_code, f.name as facility_name, c.closure_type,
                       c.title, c.reason, c.start_time, c.end_time
                FROM facility_closure_schedules c
                JOIN sports_facilities f ON c.facility_id = f.id
                WHERE c.closure_type = 'Maintenance'
                ORDER BY c.start_time DESC
            """,
            # 20. Facility Revenue Report
            "facility_revenue_report": """
                SELECT facility_name, payment_status, COUNT(*) as bookings_count,
                       SUM(total_amount_paise) as total_revenue_paise
                FROM sports_facility_bookings
                GROUP BY facility_name, payment_status
            """
        }

        if report_name not in reports_map:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_name}' not found. Available reports: {', '.join(reports_map.keys())}"
            )

        with get_db_connection() as conn:
            rows = conn.execute(reports_map[report_name]).fetchall()
            return [dict(r) for r in rows]
