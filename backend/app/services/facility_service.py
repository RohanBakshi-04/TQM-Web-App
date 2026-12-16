import sqlite3
import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.facility_dto import (
    PMScheduleCreateDTO, PMScheduleUpdateDTO, PMScheduleResponseDTO,
    RoomAssetAuditCreateDTO, RoomAssetAuditUpdateDTO, RoomAssetAuditResponseDTO,
    SparePartCreateDTO, SparePartResponseDTO,
    PartConsumptionCreateDTO, PartConsumptionResponseDTO,
    HousekeepingLogCreateDTO, HousekeepingInspectDTO, HousekeepingLogResponseDTO,
    RoomTurnaroundUpdateDTO, RoomTurnaroundResponseDTO,
    LaundryBatchCreateDTO, LaundryBatchUpdateStatusDTO, LaundryBatchResponseDTO,
    LinenInventoryUpdateDTO, LinenInventoryResponseDTO,
    CampusVehicleCreateDTO, CampusVehicleResponseDTO,
    TransportRouteCreateDTO, TransportRouteResponseDTO,
    TransportRequisitionCreateDTO, TransportRequisitionActionDTO, TransportRequisitionResponseDTO,
    SportsEquipmentCreateDTO, SportsEquipmentResponseDTO,
    SportsIssuanceCreateDTO, SportsIssuanceReturnDTO, SportsIssuanceResponseDTO,
    SportsBookingCreateDTO, SportsBookingResponseDTO
)

logger = logging.getLogger("hms_app")

# ============================================================================
# 1. MAINTENANCE & PREVENTIVE SCHEDULES
# ============================================================================

def create_pm_schedule(dto: PMScheduleCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        schedule_code = f"PM-{now_str[-6:]}{uuid.uuid4().hex[:4].upper()}"

        cursor.execute("""
            INSERT INTO preventive_maintenance_schedules (
                schedule_code, title, category, frequency, hostel_id, next_due_date, assigned_specialist_id, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
        """, (schedule_code, dto.title, dto.category, dto.frequency, dto.hostel_id, dto.next_due_date, dto.assigned_specialist_id))
        conn.commit()
        sched_id = cursor.lastrowid
        row = cursor.execute("SELECT * FROM preventive_maintenance_schedules WHERE id = ?", (sched_id,)).fetchone()
        return dict(row)

def update_pm_schedule(schedule_id: int, dto: PMScheduleUpdateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT * FROM preventive_maintenance_schedules WHERE id = ?", (schedule_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="PM Schedule not found")

        updates = []
        params = []
        if dto.last_run_date is not None:
            updates.append("last_run_date = ?")
            params.append(dto.last_run_date)
        if dto.next_due_date is not None:
            updates.append("next_due_date = ?")
            params.append(dto.next_due_date)
        if dto.status is not None:
            updates.append("status = ?")
            params.append(dto.status)
        if dto.assigned_specialist_id is not None:
            updates.append("assigned_specialist_id = ?")
            params.append(dto.assigned_specialist_id)

        if updates:
            params.append(schedule_id)
            cursor.execute(f"UPDATE preventive_maintenance_schedules SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()

        row = cursor.execute("SELECT * FROM preventive_maintenance_schedules WHERE id = ?", (schedule_id,)).fetchone()
        return dict(row)

def list_pm_schedules(category: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM preventive_maintenance_schedules WHERE 1=1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY next_due_date ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def _ensure_room_asset_audit_columns(cursor: sqlite3.Cursor) -> None:
    """Safely ensure audit edit and soft-deletion archival columns exist on room_asset_audits."""
    existing = {row[1] for row in cursor.execute("PRAGMA table_info(room_asset_audits)").fetchall()}
    additions = {
        "updated_by": "INTEGER",
        "updated_at": "TEXT",
        "is_deleted": "INTEGER DEFAULT 0",
        "deleted_by": "INTEGER",
        "deleted_at": "TEXT",
    }
    for col, ddl in additions.items():
        if col not in existing:
            cursor.execute(f"ALTER TABLE room_asset_audits ADD COLUMN {col} {ddl}")


def _fetch_room_asset_audit_row(cursor: sqlite3.Cursor, audit_id: int) -> Optional[Dict[str, Any]]:
    row = cursor.execute("""
        SELECT raa.*, r.room_number, h.name as hostel_name,
               u.username as auditor_name, uu.username as updated_by_name
        FROM room_asset_audits raa
        JOIN rooms r ON raa.room_id = r.id
        LEFT JOIN floors f ON r.floor_id = f.id
        LEFT JOIN buildings b ON f.building_id = b.id
        LEFT JOIN hostels h ON b.hostel_id = h.id
        LEFT JOIN users u ON raa.audited_by = u.id
        LEFT JOIN users uu ON raa.updated_by = uu.id
        WHERE raa.id = ? AND COALESCE(raa.is_deleted, 0) = 0
    """, (audit_id,)).fetchone()
    return dict(row) if row else None


def record_room_asset_audit(dto: RoomAssetAuditCreateDTO, auditor_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_room_asset_audit_columns(cursor)
        room = cursor.execute("SELECT * FROM rooms WHERE id = ?", (dto.room_id,)).fetchone()
        if not room:
            raise HTTPException(status_code=404, detail="Room not found")

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        audit_code = f"RAA-{now_str[-6:]}-{uuid.uuid4().hex[:4].upper()}"

        cursor.execute("""
            INSERT INTO room_asset_audits (
                audit_code, room_id, audited_by, audit_date,
                fan_condition, lights_condition, switches_condition, furniture_condition, plumbing_condition,
                overall_rating, repair_job_created, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            audit_code, dto.room_id, auditor_id, dto.audit_date,
            dto.fan_condition, dto.lights_condition, dto.switches_condition, dto.furniture_condition, dto.plumbing_condition,
            dto.overall_rating, 1 if dto.repair_job_created else 0, dto.notes or ""
        ))
        audit_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), 'RECORD_ROOM_ASSET_AUDIT', 'room_asset_audits', ?, ?, 0.5)",
            (auditor_id, auditor_id, str(audit_id), f"Recorded room asset audit {audit_code} for room {dto.room_id}")
        )
        conn.commit()
        return _fetch_room_asset_audit_row(cursor, audit_id)

def list_room_asset_audits(room_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_room_asset_audit_columns(cursor)
        query = """
            SELECT raa.*, r.room_number, h.name as hostel_name,
                   u.username as auditor_name, uu.username as updated_by_name
            FROM room_asset_audits raa
            JOIN rooms r ON raa.room_id = r.id
            LEFT JOIN floors f ON r.floor_id = f.id
            LEFT JOIN buildings b ON f.building_id = b.id
            LEFT JOIN hostels h ON b.hostel_id = h.id
            LEFT JOIN users u ON raa.audited_by = u.id
            LEFT JOIN users uu ON raa.updated_by = uu.id
            WHERE COALESCE(raa.is_deleted, 0) = 0
        """
        params = []
        if room_id:
            query += " AND raa.room_id = ?"
            params.append(room_id)
        query += " ORDER BY raa.audit_date DESC, raa.id DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_room_asset_audit(audit_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_room_asset_audit_columns(cursor)
        row = _fetch_room_asset_audit_row(cursor, audit_id)
        if not row:
            raise HTTPException(status_code=404, detail="Room asset audit not found")
        return row


def update_room_asset_audit(audit_id: int, dto: RoomAssetAuditUpdateDTO, editor_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_room_asset_audit_columns(cursor)
        existing = cursor.execute(
            "SELECT * FROM room_asset_audits WHERE id = ? AND COALESCE(is_deleted, 0) = 0",
            (audit_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Room asset audit not found")

        if dto.room_id is not None:
            room = cursor.execute("SELECT id FROM rooms WHERE id = ?", (dto.room_id,)).fetchone()
            if not room:
                raise HTTPException(status_code=404, detail="Target room not found")

        updates = []
        params: List[Any] = []
        for field_name in ("room_id", "audit_date", "fan_condition", "lights_condition", "switches_condition", "furniture_condition", "plumbing_condition", "overall_rating", "notes"):
            val = getattr(dto, field_name)
            if val is not None:
                updates.append(f"{field_name} = ?")
                params.append(val)
        if dto.repair_job_created is not None:
            updates.append("repair_job_created = ?")
            params.append(1 if dto.repair_job_created else 0)

        if not updates:
            raise HTTPException(status_code=400, detail="No valid fields provided for asset audit update")

        now_iso = datetime.utcnow().isoformat()
        updates.extend(["updated_by = ?", "updated_at = ?"])
        params.extend([editor_id, now_iso, audit_id])

        cursor.execute(f"UPDATE room_asset_audits SET {', '.join(updates)} WHERE id = ?", params)
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), 'UPDATE_ROOM_ASSET_AUDIT', 'room_asset_audits', ?, ?, 0.5)",
            (editor_id, editor_id, str(audit_id), f"Updated room asset audit {existing['audit_code']}")
        )
        conn.commit()
        return _fetch_room_asset_audit_row(cursor, audit_id)


def delete_room_asset_audit(audit_id: int, deleter_id: int, user_roles: List[str]) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_room_asset_audit_columns(cursor)
        existing = cursor.execute(
            "SELECT * FROM room_asset_audits WHERE id = ? AND COALESCE(is_deleted, 0) = 0",
            (audit_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Room asset audit not found")

        allowed_deleters = {"super_admin", "hostel_admin", "institutional_admin", "warden", "maintenance_manager", "auditor"}
        role_set = {str(r).strip().lower() for r in (user_roles or [])}
        if not role_set.intersection(allowed_deleters) and existing["audited_by"] != deleter_id:
            raise HTTPException(
                status_code=403,
                detail="Unauthorized: Only authorized supervisors or the recording auditor can archive this asset audit"
            )

        now_iso = datetime.utcnow().isoformat()
        cursor.execute(
            "UPDATE room_asset_audits SET is_deleted = 1, deleted_by = ?, deleted_at = ? WHERE id = ?",
            (deleter_id, now_iso, audit_id)
        )
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), 'ARCHIVE_ROOM_ASSET_AUDIT', 'room_asset_audits', ?, ?, 0.5)",
            (deleter_id, deleter_id, str(audit_id), f"Archived (soft-deleted) room asset audit {existing['audit_code']} preserving audit trail")
        )
        conn.commit()
        return {"status": "archived", "id": audit_id, "audit_code": existing["audit_code"], "deleted_at": now_iso}

def add_spare_part(dto: SparePartCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        part_code = f"SP-{dto.trade_category[:3].upper()}-{now_str[-6:]}"

        cursor.execute("""
            INSERT INTO spare_parts_inventory (
                part_code, part_name, trade_category, stock_quantity, unit_cost_paise, reorder_level, unit_of_measure, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        """, (part_code, dto.part_name, dto.trade_category, dto.stock_quantity, dto.unit_cost_paise, dto.reorder_level, dto.unit_of_measure))
        conn.commit()
        part_id = cursor.lastrowid
        row = cursor.execute("SELECT * FROM spare_parts_inventory WHERE id = ?", (part_id,)).fetchone()
        return dict(row)

def list_spare_parts(trade_category: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM spare_parts_inventory WHERE is_active = 1"
        params = []
        if trade_category:
            query += " AND trade_category = ?"
            params.append(trade_category)
        query += " ORDER BY part_name ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def record_part_consumption(dto: PartConsumptionCreateDTO, recorded_by: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        part = cursor.execute("SELECT * FROM spare_parts_inventory WHERE id = ?", (dto.part_id,)).fetchone()
        if not part:
            raise HTTPException(status_code=404, detail="Spare part not found")

        if part["stock_quantity"] < dto.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for {part['part_name']}. Available: {part['stock_quantity']}, Requested: {dto.quantity}"
            )

        task = cursor.execute("SELECT * FROM maintenance_tasks WHERE id = ?", (dto.task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Maintenance task not found")

        unit_cost = part["unit_cost_paise"]
        total_cost = unit_cost * dto.quantity

        cursor.execute("""
            INSERT INTO maintenance_parts_consumed (
                task_id, part_id, quantity, unit_cost_paise, total_cost_paise, recorded_by
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (dto.task_id, dto.part_id, dto.quantity, unit_cost, total_cost, recorded_by))

        # Decrement stock
        cursor.execute("UPDATE spare_parts_inventory SET stock_quantity = stock_quantity - ? WHERE id = ?", (dto.quantity, dto.part_id))

        # Update task actual cost if column exists
        cost_rupees = total_cost / 100.0
        cursor.execute("UPDATE maintenance_tasks SET actual_cost = actual_cost + ? WHERE id = ?", (cost_rupees, dto.task_id))

        conn.commit()
        consumed_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT mpc.*, spi.part_name
            FROM maintenance_parts_consumed mpc
            JOIN spare_parts_inventory spi ON mpc.part_id = spi.id
            WHERE mpc.id = ?
        """, (consumed_id,)).fetchone()
        return dict(row)

# ============================================================================
# 2. HOUSEKEEPING & ROOM TURNAROUND
# ============================================================================

def create_housekeeping_log(dto: HousekeepingLogCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        log_code = f"HK-{now_str[-8:]}"

        cursor.execute("""
            INSERT INTO housekeeping_cleaning_logs (
                log_code, hostel_id, area_type, room_id, area_name, assigned_cleaner_id,
                cleaning_date, cleaning_shift, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled')
        """, (
            log_code, dto.hostel_id, dto.area_type, dto.room_id, dto.area_name, dto.assigned_cleaner_id,
            dto.cleaning_date, dto.cleaning_shift
        ))
        conn.commit()
        hk_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT hkl.*, u.username as cleaner_name, s.username as supervisor_name
            FROM housekeeping_cleaning_logs hkl
            LEFT JOIN users u ON hkl.assigned_cleaner_id = u.id
            LEFT JOIN users s ON hkl.supervisor_id = s.id
            WHERE hkl.id = ?
        """, (hk_id,)).fetchone()
        return dict(row)

def inspect_housekeeping_log(log_id: int, dto: HousekeepingInspectDTO, supervisor_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        log = cursor.execute("SELECT * FROM housekeeping_cleaning_logs WHERE id = ?", (log_id,)).fetchone()
        if not log:
            raise HTTPException(status_code=404, detail="Housekeeping log not found")

        # SoD Enforcement: SOD_HOUSEKEEPING_SELF_INSPECTION
        if log["assigned_cleaner_id"] is not None and log["assigned_cleaner_id"] == supervisor_id:
            raise HTTPException(
                status_code=403,
                detail="SoD Violation (SOD_HOUSEKEEPING_SELF_INSPECTION): Staff member who cleaned this area cannot act as the inspector"
            )

        now_iso = datetime.utcnow().isoformat()
        cursor.execute("""
            UPDATE housekeeping_cleaning_logs
            SET cleanliness_rating = ?, status = ?, supervisor_id = ?, inspection_notes = ?, completed_at = ?
            WHERE id = ?
        """, (dto.cleanliness_rating, dto.status, supervisor_id, dto.inspection_notes or "", now_iso, log_id))
        conn.commit()

        row = cursor.execute("""
            SELECT hkl.*, u.username as cleaner_name, s.username as supervisor_name
            FROM housekeeping_cleaning_logs hkl
            LEFT JOIN users u ON hkl.assigned_cleaner_id = u.id
            LEFT JOIN users s ON hkl.supervisor_id = s.id
            WHERE hkl.id = ?
        """, (log_id,)).fetchone()
        return dict(row)

def list_housekeeping_logs(date: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT hkl.*, u.username as cleaner_name, s.username as supervisor_name
            FROM housekeeping_cleaning_logs hkl
            LEFT JOIN users u ON hkl.assigned_cleaner_id = u.id
            LEFT JOIN users s ON hkl.supervisor_id = s.id
            WHERE 1=1
        """
        params = []
        if date:
            query += " AND hkl.cleaning_date = ?"
            params.append(date)
        if status:
            query += " AND hkl.status = ?"
            params.append(status)
        query += " ORDER BY hkl.cleaning_date DESC, hkl.id DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def update_room_turnaround(dto: RoomTurnaroundUpdateDTO, certified_by: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT * FROM room_turnaround_logs WHERE room_id = ?", (dto.room_id,)).fetchone()

        if existing:
            cursor.execute("""
                UPDATE room_turnaround_logs
                SET turnaround_stage = ?, is_sanitized = ?, readiness_date = ?, certified_by = ?, updated_at = CURRENT_TIMESTAMP
                WHERE room_id = ?
            """, (dto.turnaround_stage, 1 if dto.is_sanitized else 0, dto.readiness_date, certified_by, dto.room_id))
        else:
            cursor.execute("""
                INSERT INTO room_turnaround_logs (room_id, turnaround_stage, is_sanitized, readiness_date, certified_by)
                VALUES (?, ?, ?, ?, ?)
            """, (dto.room_id, dto.turnaround_stage, 1 if dto.is_sanitized else 0, dto.readiness_date, certified_by))

        conn.commit()
        row = cursor.execute("""
            SELECT rtl.*, r.room_number, h.name as hostel_name
            FROM room_turnaround_logs rtl
            JOIN rooms r ON rtl.room_id = r.id
            LEFT JOIN floors f ON r.floor_id = f.id
            LEFT JOIN blocks b ON f.block_id = b.id
            LEFT JOIN hostels h ON b.hostel_id = h.id
            WHERE rtl.room_id = ?
        """, (dto.room_id,)).fetchone()
        return dict(row)

def list_room_turnarounds() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT rtl.*, r.room_number, h.name as hostel_name
            FROM room_turnaround_logs rtl
            JOIN rooms r ON rtl.room_id = r.id
            LEFT JOIN floors f ON r.floor_id = f.id
            LEFT JOIN blocks b ON f.block_id = b.id
            LEFT JOIN hostels h ON b.hostel_id = h.id
            ORDER BY rtl.updated_at DESC
        """).fetchall()
        return [dict(r) for r in rows]

# ============================================================================
# 3. LAUNDRY & LINEN
# ============================================================================

def create_laundry_batch(dto: LaundryBatchCreateDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        student = cursor.execute("SELECT * FROM students WHERE id = ?", (dto.student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        batch_number = f"LB-{now_str[-8:]}"

        cursor.execute("""
            INSERT INTO laundry_batches (
                batch_number, student_id, hostel_id, piece_count, weight_kg, special_care_items, status, intake_staff_id
            ) VALUES (?, ?, ?, ?, ?, ?, 'Received', ?)
        """, (batch_number, dto.student_id, dto.hostel_id, dto.piece_count, dto.weight_kg, dto.special_care_items or "", staff_id))
        conn.commit()
        batch_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT lb.*, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM laundry_batches lb
            JOIN students s ON lb.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE lb.id = ?
        """, (batch_id,)).fetchone()
        return dict(row)

def update_laundry_batch_status(batch_id: int, dto: LaundryBatchUpdateStatusDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        batch = cursor.execute("SELECT * FROM laundry_batches WHERE id = ?", (batch_id,)).fetchone()
        if not batch:
            raise HTTPException(status_code=404, detail="Laundry batch not found")

        delivered_at = datetime.utcnow().isoformat() if dto.status == "Delivered" else None
        delivered_staff_id = staff_id if dto.status == "Delivered" else batch["delivered_staff_id"]

        cursor.execute("""
            UPDATE laundry_batches
            SET status = ?, delivered_at = ?, delivered_staff_id = ?
            WHERE id = ?
        """, (dto.status, delivered_at, delivered_staff_id, batch_id))
        conn.commit()

        row = cursor.execute("""
            SELECT lb.*, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM laundry_batches lb
            JOIN students s ON lb.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE lb.id = ?
        """, (batch_id,)).fetchone()
        return dict(row)

def list_laundry_batches(student_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT lb.*, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM laundry_batches lb
            JOIN students s ON lb.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE 1=1
        """
        params = []
        if student_id:
            query += " AND lb.student_id = ?"
            params.append(student_id)
        if status:
            query += " AND lb.status = ?"
            params.append(status)
        query += " ORDER BY lb.received_at DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def upsert_linen_inventory(dto: LinenInventoryUpdateDTO, auditor_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute(
            "SELECT * FROM linen_inventory_logs WHERE hostel_id = ? AND linen_type = ?",
            (dto.hostel_id, dto.linen_type)
        ).fetchone()

        if existing:
            cursor.execute("""
                UPDATE linen_inventory_logs
                SET total_stock = ?, issued_to_students = ?, in_laundry = ?, condemned_damaged = ?, last_audited_by = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dto.total_stock, dto.issued_to_students, dto.in_laundry, dto.condemned_damaged, auditor_id, existing["id"]))
        else:
            cursor.execute("""
                INSERT INTO linen_inventory_logs (
                    hostel_id, linen_type, total_stock, issued_to_students, in_laundry, condemned_damaged, last_audited_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (dto.hostel_id, dto.linen_type, dto.total_stock, dto.issued_to_students, dto.in_laundry, dto.condemned_damaged, auditor_id))

        conn.commit()
        row = cursor.execute("""
            SELECT lil.*, h.name as hostel_name
            FROM linen_inventory_logs lil
            JOIN hostels h ON lil.hostel_id = h.id
            WHERE lil.hostel_id = ? AND lil.linen_type = ?
        """, (dto.hostel_id, dto.linen_type)).fetchone()
        return dict(row)

def list_linen_inventory(hostel_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT lil.*, h.name as hostel_name
            FROM linen_inventory_logs lil
            JOIN hostels h ON lil.hostel_id = h.id
            WHERE 1=1
        """
        params = []
        if hostel_id:
            query += " AND lil.hostel_id = ?"
            params.append(hostel_id)
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

# ============================================================================
# 4. TRANSPORT OPERATIONS
# ============================================================================

def create_campus_vehicle(dto: CampusVehicleCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO campus_vehicles (
                vehicle_number, vehicle_model, vehicle_type, seating_capacity, fuel_type, assigned_driver_id,
                fitness_expiry_date, insurance_expiry_date, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Available')
        """, (
            dto.vehicle_number, dto.vehicle_model, dto.vehicle_type, dto.seating_capacity, dto.fuel_type,
            dto.assigned_driver_id, dto.fitness_expiry_date, dto.insurance_expiry_date
        ))
        conn.commit()
        veh_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT cv.*, u.username as driver_name
            FROM campus_vehicles cv
            LEFT JOIN users u ON cv.assigned_driver_id = u.id
            WHERE cv.id = ?
        """, (veh_id,)).fetchone()
        return dict(row)

def list_campus_vehicles() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT cv.*, u.username as driver_name
            FROM campus_vehicles cv
            LEFT JOIN users u ON cv.assigned_driver_id = u.id
            ORDER BY cv.vehicle_number ASC
        """).fetchall()
        return [dict(r) for r in rows]

def create_transport_route(dto: TransportRouteCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        route_code = f"TR-{now_str[-6:]}"

        cursor.execute("""
            INSERT INTO transport_routes (
                route_code, route_name, origin, destination, scheduled_departure, frequency, assigned_vehicle_id, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        """, (route_code, dto.route_name, dto.origin, dto.destination, dto.scheduled_departure, dto.frequency, dto.assigned_vehicle_id))
        conn.commit()
        route_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT tr.*, cv.vehicle_number
            FROM transport_routes tr
            LEFT JOIN campus_vehicles cv ON tr.assigned_vehicle_id = cv.id
            WHERE tr.id = ?
        """, (route_id,)).fetchone()
        return dict(row)

def list_transport_routes() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT tr.*, cv.vehicle_number
            FROM transport_routes tr
            LEFT JOIN campus_vehicles cv ON tr.assigned_vehicle_id = cv.id
            WHERE tr.is_active = 1
            ORDER BY tr.scheduled_departure ASC
        """).fetchall()
        return [dict(r) for r in rows]

def submit_transport_requisition(dto: TransportRequisitionCreateDTO, requested_by: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        requisition_code = f"TREQ-{now_str[-8:]}"

        cursor.execute("""
            INSERT INTO transport_requisitions (
                requisition_code, requested_by, purpose_or_event, destination, travel_date,
                departure_time, estimated_return_time, passenger_count, assigned_vehicle_id, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
        """, (
            requisition_code, requested_by, dto.purpose_or_event, dto.destination, dto.travel_date,
            dto.departure_time, dto.estimated_return_time, dto.passenger_count, dto.assigned_vehicle_id
        ))
        conn.commit()
        req_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT treq.*, u.username as requester_name, cv.vehicle_number
            FROM transport_requisitions treq
            LEFT JOIN users u ON treq.requested_by = u.id
            LEFT JOIN campus_vehicles cv ON treq.assigned_vehicle_id = cv.id
            WHERE treq.id = ?
        """, (req_id,)).fetchone()
        return dict(row)

def action_transport_requisition(req_id: int, dto: TransportRequisitionActionDTO, approver_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        req = cursor.execute("SELECT * FROM transport_requisitions WHERE id = ?", (req_id,)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="Transport requisition not found")

        # Maker-Checker SoD: Requester cannot approve their own trip
        if req["requested_by"] == approver_id:
            raise HTTPException(status_code=403, detail="SoD Violation: Requester cannot approve their own transport booking")

        veh_id = dto.assigned_vehicle_id or req["assigned_vehicle_id"]
        cursor.execute("""
            UPDATE transport_requisitions
            SET status = ?, assigned_vehicle_id = ?, approved_by = ?, approval_remarks = ?
            WHERE id = ?
        """, (dto.status, veh_id, approver_id, dto.approval_remarks or "", req_id))
        conn.commit()

        row = cursor.execute("""
            SELECT treq.*, u.username as requester_name, cv.vehicle_number
            FROM transport_requisitions treq
            LEFT JOIN users u ON treq.requested_by = u.id
            LEFT JOIN campus_vehicles cv ON treq.assigned_vehicle_id = cv.id
            WHERE treq.id = ?
        """, (req_id,)).fetchone()
        return dict(row)

def list_transport_requisitions() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT treq.*, u.username as requester_name, cv.vehicle_number
            FROM transport_requisitions treq
            LEFT JOIN users u ON treq.requested_by = u.id
            LEFT JOIN campus_vehicles cv ON treq.assigned_vehicle_id = cv.id
            ORDER BY treq.travel_date DESC
        """).fetchall()
        return [dict(r) for r in rows]

# ============================================================================
# 5. SPORTS & RECREATION
# ============================================================================

def create_sports_equipment(dto: SportsEquipmentCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        equipment_code = f"SPT-{dto.sport_category[:3].upper()}-{now_str[-6:]}"

        cursor.execute("""
            INSERT INTO sports_equipment (
                equipment_code, name, sport_category, total_quantity, available_quantity, condition_status, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, 1)
        """, (equipment_code, dto.name, dto.sport_category, dto.total_quantity, dto.available_quantity, dto.condition_status))
        conn.commit()
        eq_id = cursor.lastrowid
        row = cursor.execute("SELECT * FROM sports_equipment WHERE id = ?", (eq_id,)).fetchone()
        return dict(row)

def list_sports_equipment(category: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM sports_equipment WHERE is_active = 1"
        params = []
        if category:
            query += " AND sport_category = ?"
            params.append(category)
        query += " ORDER BY name ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def issue_sports_equipment(dto: SportsIssuanceCreateDTO, issued_by: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        eq = cursor.execute("SELECT * FROM sports_equipment WHERE id = ?", (dto.equipment_id,)).fetchone()
        if not eq:
            raise HTTPException(status_code=404, detail="Sports equipment not found")

        if eq["available_quantity"] < dto.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient equipment available. Available: {eq['available_quantity']}, Requested: {dto.quantity}"
            )

        student = cursor.execute("SELECT * FROM students WHERE id = ?", (dto.student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        issue_code = f"EQI-{now_str[-8:]}"

        cursor.execute("""
            INSERT INTO sports_equipment_issuances (
                issue_code, equipment_id, student_id, quantity, expected_return_at, issued_by, status
            ) VALUES (?, ?, ?, ?, ?, ?, 'Issued')
        """, (issue_code, dto.equipment_id, dto.student_id, dto.quantity, dto.expected_return_at, issued_by))

        # Decrement available count
        cursor.execute("UPDATE sports_equipment SET available_quantity = available_quantity - ? WHERE id = ?", (dto.quantity, dto.equipment_id))
        conn.commit()

        issuance_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT sei.*, se.name as equipment_name, se.sport_category, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM sports_equipment_issuances sei
            JOIN sports_equipment se ON sei.equipment_id = se.id
            JOIN students s ON sei.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE sei.id = ?
        """, (issuance_id,)).fetchone()
        return dict(row)

def return_sports_equipment(issuance_id: int, dto: SportsIssuanceReturnDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        issuance = cursor.execute("SELECT * FROM sports_equipment_issuances WHERE id = ?", (issuance_id,)).fetchone()
        if not issuance:
            raise HTTPException(status_code=404, detail="Issuance record not found")

        # SoD Enforcement: Borrowing student cannot assess return condition/fine
        student = cursor.execute("SELECT * FROM students WHERE id = ?", (issuance["student_id"],)).fetchone()
        if student and student["user_id"] == staff_id:
            raise HTTPException(
                status_code=403,
                detail="SoD Violation (SOD_SPORTS_EQUIPMENT_RETURN_PENALTY): Borrowing student cannot self-inspect returned equipment or waive fines"
            )

        now_iso = datetime.utcnow().isoformat()
        status = "Returned" if dto.return_condition in ("Good", "Fair") else "Lost_or_Damaged"

        cursor.execute("""
            UPDATE sports_equipment_issuances
            SET returned_at = ?, return_condition = ?, penalty_fine_paise = ?, status = ?
            WHERE id = ?
        """, (now_iso, dto.return_condition, dto.penalty_fine_paise, status, issuance_id))

        # If returned, restore available stock
        if dto.return_condition in ("Good", "Fair"):
            cursor.execute("UPDATE sports_equipment SET available_quantity = available_quantity + ? WHERE id = ?", (issuance["quantity"], issuance["equipment_id"]))

        conn.commit()
        row = cursor.execute("""
            SELECT sei.*, se.name as equipment_name, se.sport_category, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM sports_equipment_issuances sei
            JOIN sports_equipment se ON sei.equipment_id = se.id
            JOIN students s ON sei.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE sei.id = ?
        """, (issuance_id,)).fetchone()
        return dict(row)

def list_sports_issuances(student_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT sei.*, se.name as equipment_name, se.sport_category, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM sports_equipment_issuances sei
            JOIN sports_equipment se ON sei.equipment_id = se.id
            JOIN students s ON sei.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE 1=1
        """
        params = []
        if student_id:
            query += " AND sei.student_id = ?"
            params.append(student_id)
        query += " ORDER BY sei.issued_at DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def book_sports_facility(dto: SportsBookingCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        student = cursor.execute("SELECT * FROM students WHERE id = ?", (dto.student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        # Conflict check for facility slot
        conflict = cursor.execute("""
            SELECT * FROM sports_facility_bookings
            WHERE facility_name = ? AND booking_date = ? AND start_slot = ? AND status = 'Confirmed'
        """, (dto.facility_name, dto.booking_date, dto.start_slot)).fetchone()
        if conflict:
            raise HTTPException(
                status_code=409,
                detail=f"Facility {dto.facility_name} is already booked on {dto.booking_date} at slot {dto.start_slot}"
            )

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        booking_code = f"SFB-{now_str[-8:]}"

        cursor.execute("""
            INSERT INTO sports_facility_bookings (
                booking_code, facility_name, student_id, booking_date, start_slot, end_slot, player_count, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Confirmed')
        """, (booking_code, dto.facility_name, dto.student_id, dto.booking_date, dto.start_slot, dto.end_slot, dto.player_count))
        conn.commit()

        booking_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT sfb.*, (u.first_name || ' ' || u.last_name) as student_name
            FROM sports_facility_bookings sfb
            JOIN students s ON sfb.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE sfb.id = ?
        """, (booking_id,)).fetchone()
        return dict(row)

def list_sports_facility_bookings(facility_name: Optional[str] = None, date: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT sfb.*, (u.first_name || ' ' || u.last_name) as student_name
            FROM sports_facility_bookings sfb
            JOIN students s ON sfb.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE 1=1
        """
        params = []
        if facility_name:
            query += " AND sfb.facility_name = ?"
            params.append(facility_name)
        if date:
            query += " AND sfb.booking_date = ?"
            params.append(date)
        query += " ORDER BY sfb.booking_date DESC, sfb.start_slot ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]
