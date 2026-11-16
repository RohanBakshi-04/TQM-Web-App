"""Enterprise Facility, Infrastructure & Accommodation Management Service (Module M3.1).

Covers complete physical hierarchy: Institution -> Campus -> Hostel -> Building -> Floor -> Room -> Bed.
Implements facility blocking, inspections, room amenities, capacity protections, and real-time analytics.
"""

import csv
import io
import json
import os
import sqlite3
import time
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status

from backend.app.models.facility_management_dto import (
    BedConfigurationUpdate,
    FacilityBlockCreate,
    FacilityBlockResolve,
    InfrastructureCategoryCreate,
    InfrastructureCategoryUpdate,
    InfrastructureInspectionCreate,
    InfrastructureInspectionUpdate,
    RoomAmenityCreate,
    RoomAmenityUpdate,
    RoomConfigurationUpdate,
)


class FacilityManagementService:
    """Service layer managing physical infrastructure, condition tracking, amenities, and operational availability."""

    # -------------------------------------------------------------
    # 1. Infrastructure Categories
    # -------------------------------------------------------------

    @classmethod
    def list_categories(cls, conn: sqlite3.Connection) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT id, code, name, description, is_active, created_at
            FROM infrastructure_categories
            ORDER BY id ASC;
        """).fetchall()
        return [
            {
                "id": r["id"],
                "code": r["code"],
                "name": r["name"],
                "description": r["description"],
                "is_active": bool(r["is_active"]),
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]

    @classmethod
    def create_category(cls, conn: sqlite3.Connection, data: InfrastructureCategoryCreate) -> Dict[str, Any]:
        cursor = conn.cursor()
        code_upper = data.code.strip().upper()
        existing = cursor.execute("SELECT id FROM infrastructure_categories WHERE code = ?;", (code_upper,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Category code '{code_upper}' already exists.")

        cursor.execute("""
            INSERT INTO infrastructure_categories (code, name, description, is_active)
            VALUES (?, ?, ?, ?);
        """, (code_upper, data.name.strip(), data.description, 1 if data.is_active else 0))
        cat_id = cursor.lastrowid
        conn.commit()

        row = cursor.execute("SELECT * FROM infrastructure_categories WHERE id = ?;", (cat_id,)).fetchone()
        return {
            "id": row["id"],
            "code": row["code"],
            "name": row["name"],
            "description": row["description"],
            "is_active": bool(row["is_active"]),
            "created_at": str(row["created_at"]),
        }

    @classmethod
    def update_category(cls, conn: sqlite3.Connection, category_id: int, data: InfrastructureCategoryUpdate) -> Dict[str, Any]:
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM infrastructure_categories WHERE id = ?;", (category_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Category not found.")

        name = data.name.strip() if data.name is not None else row["name"]
        description = data.description if data.description is not None else row["description"]
        is_active = (1 if data.is_active else 0) if data.is_active is not None else row["is_active"]

        cursor.execute("""
            UPDATE infrastructure_categories
            SET name = ?, description = ?, is_active = ?
            WHERE id = ?;
        """, (name, description, is_active, category_id))
        conn.commit()

        updated = cursor.execute("SELECT * FROM infrastructure_categories WHERE id = ?;", (category_id,)).fetchone()
        return {
            "id": updated["id"],
            "code": updated["code"],
            "name": updated["name"],
            "description": updated["description"],
            "is_active": bool(updated["is_active"]),
            "created_at": str(updated["created_at"]),
        }

    # -------------------------------------------------------------
    # 2. Facility Operational Status & Facility Blocking
    # -------------------------------------------------------------

    @classmethod
    def _verify_entity_exists(cls, conn: sqlite3.Connection, entity_type: str, entity_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        table_map = {
            "hostel": "hostels",
            "building": "buildings",
            "floor": "floors",
            "room": "rooms",
            "bed": "beds",
        }
        tbl = table_map.get(entity_type.lower())
        if not tbl:
            raise HTTPException(status_code=400, detail=f"Invalid entity type '{entity_type}'. Must be hostel, building, floor, room, or bed.")

        row = cursor.execute(f"SELECT * FROM {tbl} WHERE id = ?;", (entity_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Target {entity_type} with ID {entity_id} not found.")
        return dict(row)

    @classmethod
    def block_facility(
        cls,
        conn: sqlite3.Connection,
        data: FacilityBlockCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Block a room, bed, or infrastructure facility with Poka-Yoke occupant protection."""
        cursor = conn.cursor()
        entity_type = data.entity_type.lower().strip()
        entity = cls._verify_entity_exists(conn, entity_type, data.entity_id)

        # Check if already active block exists
        active_blk = cursor.execute("""
            SELECT id, block_reference FROM facility_blocks
            WHERE entity_type = ? AND entity_id = ? AND status = 'Active';
        """, (entity_type, data.entity_id)).fetchone()
        if active_blk:
            raise HTTPException(
                status_code=400,
                detail=f"Facility {entity_type} #{data.entity_id} is already blocked under reference {active_blk['block_reference']}."
            )

        # Detect active occupants impact
        affected_count = 0
        if entity_type == "bed":
            active_alloc = cursor.execute("""
                SELECT student_id FROM room_allocations
                WHERE bed_id = ? AND allocation_status = 'Active';
            """, (data.entity_id,)).fetchone()
            if active_alloc:
                affected_count = 1
        elif entity_type == "room":
            affected_count = cursor.execute("""
                SELECT COUNT(*) FROM room_allocations
                WHERE room_id = ? AND allocation_status = 'Active';
            """, (data.entity_id,)).fetchone()[0]
        elif entity_type == "floor":
            affected_count = cursor.execute("""
                SELECT COUNT(*) FROM room_allocations ra
                JOIN rooms r ON ra.room_id = r.id
                WHERE r.floor_id = ? AND ra.allocation_status = 'Active';
            """, (data.entity_id,)).fetchone()[0]
        elif entity_type == "building":
            affected_count = cursor.execute("""
                SELECT COUNT(*) FROM room_allocations ra
                JOIN rooms r ON ra.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                WHERE f.building_id = ? AND ra.allocation_status = 'Active';
            """, (data.entity_id,)).fetchone()[0]
        elif entity_type == "hostel":
            affected_count = cursor.execute("""
                SELECT COUNT(*) FROM room_allocations ra
                JOIN rooms r ON ra.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings b ON f.building_id = b.id
                WHERE b.hostel_id = ? AND ra.allocation_status = 'Active';
            """, (data.entity_id,)).fetchone()[0]

        ref = f"BLK-{datetime.now().strftime('%Y%m')}-{os.urandom(3).hex().upper()}"
        has_impact = 1 if affected_count > 0 else 0

        # Mutate status on target entity
        prev_status = entity.get("status") or "Available"
        if entity_type == "bed":
            cursor.execute("UPDATE beds SET status = 'Blocked', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.entity_id,))
        elif entity_type == "room":
            cursor.execute("UPDATE rooms SET status = 'Blocked', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.entity_id,))
            # Also block unallocated beds in the room
            cursor.execute("""
                UPDATE beds SET status = 'Blocked', updated_at = CURRENT_TIMESTAMP
                WHERE room_id = ? AND id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active');
            """, (data.entity_id,))

        # Record block
        cursor.execute("""
            INSERT INTO facility_blocks (
                block_reference, entity_type, entity_id, reason, block_type,
                effective_date, expected_restoration_date, status,
                blocked_by_user_id, has_active_allocations_impact, affected_students_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?, ?);
        """, (
            ref, entity_type, data.entity_id, data.reason, data.block_type,
            data.effective_date, data.expected_restoration_date,
            actor_user_id, has_impact, affected_count
        ))
        blk_id = cursor.lastrowid

        # Record operational status transition history
        cursor.execute("""
            INSERT INTO facility_operational_status_history (
                entity_type, entity_id, previous_status, new_status, reason, remarks, changed_by_user_id
            ) VALUES (?, ?, ?, 'Blocked', ?, ?, ?);
        """, (entity_type, data.entity_id, prev_status, f"Facility blocked: {data.reason}", f"Reference: {ref}", actor_user_id))

        conn.commit()

        row = cursor.execute("SELECT * FROM facility_blocks WHERE id = ?;", (blk_id,)).fetchone()
        return cls._format_block_row(row)

    @classmethod
    def unblock_facility(
        cls,
        conn: sqlite3.Connection,
        block_id: int,
        data: FacilityBlockResolve,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Unblock a facility and restore it to operational status."""
        cursor = conn.cursor()
        blk = cursor.execute("SELECT * FROM facility_blocks WHERE id = ?;", (block_id,)).fetchone()
        if not blk:
            raise HTTPException(status_code=404, detail="Facility block record not found.")
        if blk["status"] != "Active":
            raise HTTPException(status_code=400, detail=f"Block record is already {blk['status']}.")

        entity_type = blk["entity_type"]
        entity_id = blk["entity_id"]
        today_str = date.today().isoformat()

        # Determine restored status
        restored_status = "Available"
        if entity_type == "bed":
            active_alloc = cursor.execute("SELECT id FROM room_allocations WHERE bed_id = ? AND allocation_status = 'Active';", (entity_id,)).fetchone()
            restored_status = "Occupied" if active_alloc else "Available"
            cursor.execute("UPDATE beds SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (restored_status, entity_id))
        elif entity_type == "room":
            cur_occ = cursor.execute("SELECT COUNT(*) FROM room_allocations WHERE room_id = ? AND allocation_status = 'Active';", (entity_id,)).fetchone()[0]
            room_cap = cursor.execute("SELECT capacity FROM rooms WHERE id = ?;", (entity_id,)).fetchone()[0]
            if cur_occ >= room_cap:
                restored_status = "Full"
            elif cur_occ > 0:
                restored_status = "Partially_Occupied"
            else:
                restored_status = "Available"
            cursor.execute("UPDATE rooms SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (restored_status, entity_id))
            # Restore beds that were blocked
            cursor.execute("""
                UPDATE beds SET status = 'Available', updated_at = CURRENT_TIMESTAMP
                WHERE room_id = ? AND status = 'Blocked' AND id NOT IN (SELECT bed_id FROM room_allocations WHERE allocation_status = 'Active');
            """, (entity_id,))

        # Update block record
        cursor.execute("""
            UPDATE facility_blocks
            SET status = 'Resolved',
                actual_restoration_date = ?,
                unblocked_by_user_id = ?,
                unblock_remarks = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (today_str, actor_user_id, data.unblock_remarks or "Facility unblocked and returned to operational service.", block_id))

        # Log status transition
        cursor.execute("""
            INSERT INTO facility_operational_status_history (
                entity_type, entity_id, previous_status, new_status, reason, remarks, changed_by_user_id
            ) VALUES (?, ?, 'Blocked', ?, ?, ?, ?);
        """, (entity_type, entity_id, restored_status, "Facility unblocked and operational", data.unblock_remarks, actor_user_id))

        conn.commit()

        updated = cursor.execute("SELECT * FROM facility_blocks WHERE id = ?;", (block_id,)).fetchone()
        return cls._format_block_row(updated)

    @classmethod
    def list_facility_blocks(
        cls,
        conn: sqlite3.Connection,
        entity_type: Optional[str] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        query = "SELECT * FROM facility_blocks WHERE 1=1"
        params: List[Any] = []
        if entity_type:
            query += " AND entity_type = ?"
            params.append(entity_type.lower().strip())
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter.strip())
        query += " ORDER BY id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, tuple(params)).fetchall()
        return [cls._format_block_row(r) for r in rows]

    @classmethod
    def get_facility_status_history(
        cls,
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: int,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT id, entity_type, entity_id, previous_status, new_status, reason, remarks, changed_by_user_id, created_at
            FROM facility_operational_status_history
            WHERE entity_type = ? AND entity_id = ?
            ORDER BY id DESC
            LIMIT ?;
        """, (entity_type.lower().strip(), entity_id, limit)).fetchall()
        return [
            {
                "id": r["id"],
                "entity_type": r["entity_type"],
                "entity_id": r["entity_id"],
                "previous_status": r["previous_status"],
                "new_status": r["new_status"],
                "reason": r["reason"],
                "remarks": r["remarks"],
                "changed_by_user_id": r["changed_by_user_id"],
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]

    @classmethod
    def _format_block_row(cls, r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "block_reference": r["block_reference"],
            "entity_type": r["entity_type"],
            "entity_id": r["entity_id"],
            "reason": r["reason"],
            "block_type": r["block_type"],
            "effective_date": str(r["effective_date"]),
            "expected_restoration_date": str(r["expected_restoration_date"]) if r["expected_restoration_date"] else None,
            "actual_restoration_date": str(r["actual_restoration_date"]) if r["actual_restoration_date"] else None,
            "status": r["status"],
            "blocked_by_user_id": r["blocked_by_user_id"],
            "unblocked_by_user_id": r["unblocked_by_user_id"],
            "unblock_remarks": r["unblock_remarks"],
            "has_active_allocations_impact": bool(r["has_active_allocations_impact"]),
            "affected_students_count": r["affected_students_count"],
            "created_at": str(r["created_at"]),
            "updated_at": str(r["updated_at"]),
        }

    # -------------------------------------------------------------
    # 3. Infrastructure Inspections
    # -------------------------------------------------------------

    @classmethod
    def create_inspection(
        cls,
        conn: sqlite3.Connection,
        data: InfrastructureInspectionCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Record an infrastructure condition inspection and trigger maintenance if critical."""
        cursor = conn.cursor()
        entity_type = data.entity_type.lower().strip()
        if entity_type != "common_area":
            cls._verify_entity_exists(conn, entity_type, data.entity_id)

        code = f"INSP-{datetime.now().strftime('%Y%m')}-{os.urandom(3).hex().upper()}"
        check_json = json.dumps(data.checklist)
        evidence_json = json.dumps(data.evidence_urls)

        # Update condition rating on target entity
        if entity_type == "room":
            cursor.execute("UPDATE rooms SET condition_rating = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.condition_rating, data.entity_id))
        elif entity_type == "bed":
            cursor.execute("UPDATE beds SET bed_condition = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.condition_rating, data.entity_id))
        elif entity_type == "building":
            cursor.execute("UPDATE buildings SET condition_rating = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.condition_rating, data.entity_id))

        # Automatic maintenance task generation for high/critical risks
        maint_task_id = None
        if data.risk_level in ("High", "Critical") or data.condition_rating in ("Poor", "Critical"):
            task_code = f"TASK-INSP-{os.urandom(3).hex().upper()}"
            title = f"Remediate {data.risk_level} Risk Defect on {entity_type.capitalize()} #{data.entity_id}"
            desc = f"Identified during inspection {code}: {data.defects_identified or data.findings or 'Severe defect noted'}. Recommended: {data.recommended_action or 'Urgent inspection and repair'}"
            priority = "Critical" if data.risk_level == "Critical" else "High"
            r_id = data.entity_id if entity_type == "room" else None
            b_id = data.entity_id if entity_type == "bed" else None

            cursor.execute("""
                INSERT INTO maintenance_tasks (
                    task_code, title, description, category, priority, status,
                    room_id, bed_id, scheduled_date
                ) VALUES (?, ?, ?, 'Structural', ?, 'Open', ?, ?, ?);
            """, (task_code, title, desc, priority, r_id, b_id, data.inspection_date))
            maint_task_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO infrastructure_inspections (
                inspection_code, entity_type, entity_id, inspection_date, inspector_user_id,
                condition_rating, risk_level, cleanliness_score, safety_compliance_score,
                findings, defects_identified, recommended_action, checklist_json,
                evidence_urls_json, maintenance_task_id, next_inspection_date, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Completed');
        """, (
            code, entity_type, data.entity_id, data.inspection_date, actor_user_id,
            data.condition_rating, data.risk_level, data.cleanliness_score, data.safety_compliance_score,
            data.findings, data.defects_identified, data.recommended_action,
            check_json, evidence_json, maint_task_id, data.next_inspection_date
        ))
        insp_id = cursor.lastrowid
        conn.commit()

        row = cursor.execute("SELECT * FROM infrastructure_inspections WHERE id = ?;", (insp_id,)).fetchone()
        return cls._format_inspection_row(row)

    @classmethod
    def list_inspections(
        cls,
        conn: sqlite3.Connection,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        condition_rating: Optional[str] = None,
        risk_level: Optional[str] = None,
        status_filter: Optional[str] = None,
        overdue_only: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        query = "SELECT * FROM infrastructure_inspections WHERE 1=1"
        params: List[Any] = []
        if entity_type:
            query += " AND entity_type = ?"
            params.append(entity_type.lower().strip())
        if entity_id:
            query += " AND entity_id = ?"
            params.append(entity_id)
        if condition_rating:
            query += " AND condition_rating = ?"
            params.append(condition_rating)
        if risk_level:
            query += " AND risk_level = ?"
            params.append(risk_level)
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if overdue_only:
            query += " AND next_inspection_date IS NOT NULL AND next_inspection_date < CURRENT_DATE AND status != 'Closed'"

        query += " ORDER BY id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, tuple(params)).fetchall()
        return [cls._format_inspection_row(r) for r in rows]

    @classmethod
    def get_inspection_details(cls, conn: sqlite3.Connection, inspection_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM infrastructure_inspections WHERE id = ?;", (inspection_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Inspection not found.")
        return cls._format_inspection_row(row)

    @classmethod
    def update_inspection(
        cls,
        conn: sqlite3.Connection,
        inspection_id: int,
        data: InfrastructureInspectionUpdate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM infrastructure_inspections WHERE id = ?;", (inspection_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Inspection not found.")

        new_status = data.status or row["status"]
        recommended_action = data.recommended_action if data.recommended_action is not None else row["recommended_action"]
        findings = data.findings if data.findings is not None else row["findings"]
        next_date = data.next_inspection_date if data.next_inspection_date is not None else row["next_inspection_date"]

        cursor.execute("""
            UPDATE infrastructure_inspections
            SET status = ?, recommended_action = ?, findings = ?, next_inspection_date = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_status, recommended_action, findings, next_date, inspection_id))
        conn.commit()

        updated = cursor.execute("SELECT * FROM infrastructure_inspections WHERE id = ?;", (inspection_id,)).fetchone()
        return cls._format_inspection_row(updated)

    @classmethod
    def _format_inspection_row(cls, r: sqlite3.Row) -> Dict[str, Any]:
        try:
            chk = json.loads(r["checklist_json"] or "[]")
        except Exception:
            chk = []
        try:
            evid = json.loads(r["evidence_urls_json"] or "[]")
        except Exception:
            evid = []

        return {
            "id": r["id"],
            "inspection_code": r["inspection_code"],
            "entity_type": r["entity_type"],
            "entity_id": r["entity_id"],
            "inspection_date": str(r["inspection_date"]),
            "inspector_user_id": r["inspector_user_id"],
            "condition_rating": r["condition_rating"],
            "risk_level": r["risk_level"],
            "cleanliness_score": r["cleanliness_score"],
            "safety_compliance_score": r["safety_compliance_score"],
            "findings": r["findings"],
            "defects_identified": r["defects_identified"],
            "recommended_action": r["recommended_action"],
            "checklist": chk,
            "evidence_urls": evid,
            "maintenance_task_id": r["maintenance_task_id"],
            "next_inspection_date": str(r["next_inspection_date"]) if r["next_inspection_date"] else None,
            "status": r["status"],
            "created_at": str(r["created_at"]),
            "updated_at": str(r["updated_at"]),
        }

    # -------------------------------------------------------------
    # 4. Room Amenities & Equipment Inventory
    # -------------------------------------------------------------

    @classmethod
    def list_room_amenities(cls, conn: sqlite3.Connection, room_id: int) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        # Verify room exists
        rm = cursor.execute("SELECT id FROM rooms WHERE id = ?;", (room_id,)).fetchone()
        if not rm:
            raise HTTPException(status_code=404, detail="Room not found.")

        rows = cursor.execute("""
            SELECT * FROM room_amenities_inventory
            WHERE room_id = ?
            ORDER BY category ASC, item_name ASC;
        """, (room_id,)).fetchall()
        return [cls._format_amenity_row(r) for r in rows]

    @classmethod
    def add_room_amenity(
        cls,
        conn: sqlite3.Connection,
        room_id: int,
        data: RoomAmenityCreate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        cursor = conn.cursor()
        rm = cursor.execute("SELECT id FROM rooms WHERE id = ?;", (room_id,)).fetchone()
        if not rm:
            raise HTTPException(status_code=404, detail="Room not found.")

        code = data.item_code.strip().upper()
        existing = cursor.execute("SELECT id FROM room_amenities_inventory WHERE room_id = ? AND item_code = ?;", (room_id, code)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Amenity with code '{code}' already exists in this room.")

        cursor.execute("""
            INSERT INTO room_amenities_inventory (
                room_id, item_code, item_name, category, quantity, condition_rating,
                installation_date, responsible_department, asset_tag, maintenance_status, notes, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
        """, (
            room_id, code, data.item_name.strip(), data.category, data.quantity,
            data.condition_rating, data.installation_date, data.responsible_department,
            data.asset_tag, data.maintenance_status, data.notes
        ))
        amenity_id = cursor.lastrowid
        conn.commit()

        row = cursor.execute("SELECT * FROM room_amenities_inventory WHERE id = ?;", (amenity_id,)).fetchone()
        return cls._format_amenity_row(row)

    @classmethod
    def update_room_amenity(
        cls,
        conn: sqlite3.Connection,
        amenity_id: int,
        data: RoomAmenityUpdate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM room_amenities_inventory WHERE id = ?;", (amenity_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Amenity item not found.")

        qty = data.quantity if data.quantity is not None else row["quantity"]
        cond = data.condition_rating or row["condition_rating"]
        maint = data.maintenance_status or row["maintenance_status"]
        notes = data.notes if data.notes is not None else row["notes"]
        act = (1 if data.is_active else 0) if data.is_active is not None else row["is_active"]

        cursor.execute("""
            UPDATE room_amenities_inventory
            SET quantity = ?, condition_rating = ?, maintenance_status = ?, notes = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (qty, cond, maint, notes, act, amenity_id))
        conn.commit()

        updated = cursor.execute("SELECT * FROM room_amenities_inventory WHERE id = ?;", (amenity_id,)).fetchone()
        return cls._format_amenity_row(updated)

    @classmethod
    def delete_room_amenity(cls, conn: sqlite3.Connection, amenity_id: int, actor_user_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM room_amenities_inventory WHERE id = ?;", (amenity_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Amenity item not found.")

        cursor.execute("DELETE FROM room_amenities_inventory WHERE id = ?;", (amenity_id,))
        conn.commit()
        return {"status": "success", "deleted": True, "id": amenity_id, "item_code": row["item_code"]}

    @classmethod
    def _format_amenity_row(cls, r: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": r["id"],
            "room_id": r["room_id"],
            "item_code": r["item_code"],
            "item_name": r["item_name"],
            "category": r["category"],
            "quantity": r["quantity"],
            "condition_rating": r["condition_rating"],
            "installation_date": str(r["installation_date"]) if r["installation_date"] else None,
            "responsible_department": r["responsible_department"],
            "asset_tag": r["asset_tag"],
            "maintenance_status": r["maintenance_status"],
            "notes": r["notes"],
            "is_active": bool(r["is_active"]),
            "created_at": str(r["created_at"]),
            "updated_at": str(r["updated_at"]),
        }

    # -------------------------------------------------------------
    # 5. Advanced Room & Bed Configuration Engine
    # -------------------------------------------------------------

    @classmethod
    def configure_room(
        cls,
        conn: sqlite3.Connection,
        room_id: int,
        data: RoomConfigurationUpdate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Configure room parameters with Poka-Yoke capacity and allocation protections."""
        cursor = conn.cursor()
        rm = cursor.execute("SELECT * FROM rooms WHERE id = ?;", (room_id,)).fetchone()
        if not rm:
            raise HTTPException(status_code=404, detail="Room not found.")

        # Poka-Yoke: Check capacity against current active occupants
        new_capacity = data.capacity if data.capacity is not None else rm["capacity"]
        if data.capacity is not None:
            active_occupants = cursor.execute("""
                SELECT COUNT(*) FROM room_allocations
                WHERE room_id = ? AND allocation_status = 'Active';
            """, (room_id,)).fetchone()[0]
            if new_capacity < active_occupants:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot reduce capacity to {new_capacity}. Room currently has {active_occupants} active occupants. Relocate occupants before reducing capacity."
                )

        room_type = data.room_type or rm["room_type"]
        base_fee = data.base_fee if data.base_fee is not None else rm["base_fee"]
        access_type = data.accessibility_type or rm["accessibility_type"] or "Standard"
        occ_type = data.occupancy_type or rm["occupancy_type"] or "General"
        spec_purpose = data.special_purpose if data.special_purpose is not None else rm["special_purpose"]
        is_ac = (1 if data.is_ac else 0) if data.is_ac is not None else rm["is_ac"]
        attached_washroom = (1 if data.attached_washroom else 0) if data.attached_washroom is not None else rm["attached_washroom"]
        condition = data.condition_rating or rm["condition_rating"] or "Good"

        cursor.execute("""
            UPDATE rooms
            SET room_type = ?, capacity = ?, base_fee = ?,
                accessibility_type = ?, occupancy_type = ?, special_purpose = ?,
                is_ac = ?, attached_washroom = ?, condition_rating = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (room_type, new_capacity, base_fee, access_type, occ_type, spec_purpose, is_ac, attached_washroom, condition, room_id))
        conn.commit()

        updated = cursor.execute("SELECT * FROM rooms WHERE id = ?;", (room_id,)).fetchone()
        return dict(updated)

    @classmethod
    def configure_bed(
        cls,
        conn: sqlite3.Connection,
        bed_id: int,
        data: BedConfigurationUpdate,
        actor_user_id: int
    ) -> Dict[str, Any]:
        """Configure bed parameters and operational states safely."""
        cursor = conn.cursor()
        b = cursor.execute("SELECT * FROM beds WHERE id = ?;", (bed_id,)).fetchone()
        if not b:
            raise HTTPException(status_code=404, detail="Bed not found.")

        new_status = data.status or b["status"]
        if data.status and data.status != b["status"]:
            VALID_BED_STATUSES = {
                'Available', 'Occupied', 'Maintenance', 'Under Maintenance',
                'Reserved', 'Blocked', 'Out of Service', 'Temporarily Unavailable'
            }
            if data.status not in VALID_BED_STATUSES:
                raise HTTPException(status_code=400, detail=f"Invalid bed status '{data.status}'.")

            # Guard 1: Cannot mark an actively allocated bed as 'Available' without vacating through allocation engine
            if data.status == "Available":
                active_alloc = cursor.execute("""
                    SELECT id FROM room_allocations WHERE bed_id = ? AND allocation_status = 'Active';
                """, (bed_id,)).fetchone()
                if active_alloc:
                    raise HTTPException(
                        status_code=400,
                        detail="Cannot mark bed as Available directly while an active student allocation exists. Check-out student through allocation engine first."
                    )
            # Guard 2: Cannot mark blocked bed as Occupied without an allocation
            if data.status == "Occupied" and b["status"] == "Blocked":
                raise HTTPException(status_code=400, detail="Cannot change Blocked bed to Occupied directly. Unblock the facility first.")

            # Log status change
            cursor.execute("""
                INSERT INTO facility_operational_status_history (
                    entity_type, entity_id, previous_status, new_status, reason, remarks, changed_by_user_id
                ) VALUES ('bed', ?, ?, ?, 'Direct bed operational configuration update', NULL, ?);
            """, (bed_id, b["status"], new_status, actor_user_id))

        bed_num = data.bed_number.strip() if data.bed_number else b["bed_number"]
        bed_cat = data.bed_category or b["bed_category"] or "Standard"
        bed_cond = data.bed_condition or b["bed_condition"] or "Good"
        rate = data.monthly_rate if data.monthly_rate is not None else b["monthly_rate"]

        cursor.execute("""
            UPDATE beds
            SET bed_number = ?, bed_category = ?, bed_condition = ?,
                monthly_rate = ?, status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (bed_num, bed_cat, bed_cond, rate, new_status, bed_id))
        conn.commit()

        updated = cursor.execute("SELECT * FROM beds WHERE id = ?;", (bed_id,)).fetchone()
        return dict(updated)

    # -------------------------------------------------------------
    # 6. Real-time Infrastructure Analytics Engine
    # -------------------------------------------------------------

    @classmethod
    def get_infrastructure_analytics(
        cls,
        conn: sqlite3.Connection,
        institution_id: Optional[int] = None,
        campus_id: Optional[int] = None,
        hostel_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Compute authoritative database-driven capacity, occupancy, and condition analytics."""
        cursor = conn.cursor()

        # Base counts
        tot_inst = cursor.execute("SELECT COUNT(*) FROM institutions;").fetchone()[0]
        tot_camp = cursor.execute("SELECT COUNT(*) FROM campuses;").fetchone()[0]
        tot_hostels = cursor.execute("SELECT COUNT(*) FROM hostels;").fetchone()[0]
        tot_buildings = cursor.execute("SELECT COUNT(*) FROM buildings;").fetchone()[0]
        tot_floors = cursor.execute("SELECT COUNT(*) FROM floors;").fetchone()[0]
        tot_rooms = cursor.execute("SELECT COUNT(*) FROM rooms;").fetchone()[0]
        tot_beds = cursor.execute("SELECT COUNT(*) FROM beds;").fetchone()[0]

        # Beds state breakdown
        occupied_beds = cursor.execute("SELECT COUNT(*) FROM beds WHERE status = 'Occupied';").fetchone()[0]
        available_beds = cursor.execute("SELECT COUNT(*) FROM beds WHERE status = 'Available';").fetchone()[0]
        blocked_beds = cursor.execute("SELECT COUNT(*) FROM beds WHERE status = 'Blocked';").fetchone()[0]
        maint_beds = cursor.execute("SELECT COUNT(*) FROM beds WHERE status IN ('Maintenance', 'Under Maintenance');").fetchone()[0]

        # Approved capacity is sum of rooms.capacity
        appr_cap = cursor.execute("SELECT COALESCE(SUM(capacity), 0) FROM rooms;").fetchone()[0]

        occ_rate = round((occupied_beds / max(1, tot_beds)) * 100, 2)
        util_rate = round((occupied_beds / max(1, appr_cap)) * 100, 2)

        # Condition breakdown
        cond_rows = cursor.execute("SELECT COALESCE(condition_rating, 'Good') as cond, COUNT(*) FROM rooms GROUP BY cond;").fetchall()
        cond_dist = {r["cond"]: r[1] for r in cond_rows}
        for k in ["Excellent", "Good", "Fair", "Poor", "Critical"]:
            cond_dist.setdefault(k, 0)

        # Active blocks & affected students
        blk_stats = cursor.execute("""
            SELECT COUNT(*), COALESCE(SUM(affected_students_count), 0)
            FROM facility_blocks WHERE status = 'Active';
        """).fetchone()
        active_blks = blk_stats[0]
        affected_studs = blk_stats[1]

        # Overdue inspections
        overdue_insps = cursor.execute("""
            SELECT COUNT(*) FROM infrastructure_inspections
            WHERE next_inspection_date IS NOT NULL AND next_inspection_date < CURRENT_DATE AND status != 'Closed';
        """).fetchone()[0]

        # Hostel breakdowns
        hostel_rows = cursor.execute("""
            SELECT h.id, h.name, h.code, h.hostel_type,
                   COUNT(DISTINCT bld.id) as buildings_count,
                   COUNT(DISTINCT r.id) as rooms_count,
                   COALESCE(SUM(r.capacity), 0) as capacity,
                   COUNT(DISTINCT bd.id) as total_beds,
                   COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) as occupied_beds,
                   COUNT(DISTINCT CASE WHEN bd.status = 'Available' THEN bd.id END) as available_beds
            FROM hostels h
            LEFT JOIN buildings bld ON h.id = bld.hostel_id
            LEFT JOIN floors f ON bld.id = f.building_id
            LEFT JOIN rooms r ON f.id = r.floor_id
            LEFT JOIN beds bd ON r.id = bd.room_id
            GROUP BY h.id;
        """).fetchall()
        hostel_breakdowns = [
            {
                "hostel_id": r["id"],
                "name": r["name"],
                "code": r["code"],
                "type": r["hostel_type"],
                "buildings_count": r["buildings_count"],
                "rooms_count": r["rooms_count"],
                "capacity": r["capacity"],
                "total_beds": r["total_beds"],
                "occupied_beds": r["occupied_beds"],
                "available_beds": r["available_beds"],
                "occupancy_rate_pct": round((r["occupied_beds"] / max(1, r["total_beds"])) * 100, 2),
            }
            for r in hostel_rows
        ]

        # Campus breakdowns
        campus_rows = cursor.execute("""
            SELECT c.id, c.name, c.code,
                   COUNT(DISTINCT h.id) as hostels_count,
                   COUNT(DISTINCT bld.id) as buildings_count,
                   COUNT(DISTINCT bd.id) as total_beds,
                   COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) as occupied_beds
            FROM campuses c
            LEFT JOIN hostels h ON c.id = h.campus_id
            LEFT JOIN buildings bld ON h.id = bld.hostel_id
            LEFT JOIN floors f ON bld.id = f.building_id
            LEFT JOIN rooms r ON f.id = r.floor_id
            LEFT JOIN beds bd ON r.id = bd.room_id
            GROUP BY c.id;
        """).fetchall()
        campus_breakdowns = [
            {
                "campus_id": r["id"],
                "name": r["name"],
                "code": r["code"],
                "hostels_count": r["hostels_count"],
                "buildings_count": r["buildings_count"],
                "total_beds": r["total_beds"],
                "occupied_beds": r["occupied_beds"],
                "occupancy_rate_pct": round((r["occupied_beds"] / max(1, r["total_beds"])) * 100, 2),
            }
            for r in campus_rows
        ]

        return {
            "total_institutions": tot_inst,
            "total_campuses": tot_camp,
            "total_hostels": tot_hostels,
            "total_buildings": tot_buildings,
            "total_floors": tot_floors,
            "total_rooms": tot_rooms,
            "total_beds": tot_beds,
            "approved_bed_capacity": appr_cap,
            "occupied_beds": occupied_beds,
            "available_beds": available_beds,
            "blocked_beds": blocked_beds,
            "maintenance_beds": maint_beds,
            "occupancy_rate_pct": occ_rate,
            "utilization_rate_pct": util_rate,
            "condition_distribution": cond_dist,
            "active_facility_blocks_count": active_blks,
            "affected_students_by_blocks": affected_studs,
            "overdue_inspections_count": overdue_insps,
            "hostel_breakdowns": hostel_breakdowns,
            "campus_breakdowns": campus_breakdowns,
        }

    # -------------------------------------------------------------
    # 7. 14 Standard Infrastructure Reports Engine
    # -------------------------------------------------------------

    @classmethod
    def generate_report(
        cls,
        conn: sqlite3.Connection,
        report_type: str,
        export_format: str = "json"
    ) -> Any:
        """Generate one of the 14 standardized infrastructure operational reports in JSON or CSV format."""
        cursor = conn.cursor()
        rep = report_type.lower().strip()

        data: List[Dict[str, Any]] = []

        if rep == "institutional_inventory":
            rows = cursor.execute("""
                SELECT inst.name as institution_name, c.name as campus_name, h.name as hostel_name,
                       bld.name as building_name, f.floor_name, r.room_number, r.room_type, r.capacity
                FROM rooms r
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bld ON f.building_id = bld.id
                JOIN hostels h ON bld.hostel_id = h.id
                LEFT JOIN campuses c ON h.campus_id = c.id
                LEFT JOIN institutions inst ON h.institution_id = inst.id
                ORDER BY r.id ASC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "campus_infrastructure":
            rows = cursor.execute("""
                SELECT c.id, c.code, c.name, c.city, c.state, c.capacity as declared_capacity,
                       COUNT(DISTINCT h.id) as hostels_count,
                       COUNT(DISTINCT bld.id) as buildings_count,
                       COUNT(DISTINCT r.id) as rooms_count
                FROM campuses c
                LEFT JOIN hostels h ON c.id = h.campus_id
                LEFT JOIN buildings bld ON h.id = bld.hostel_id
                LEFT JOIN floors f ON bld.id = f.building_id
                LEFT JOIN rooms r ON f.id = r.floor_id
                GROUP BY c.id;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "hostel_capacity":
            rows = cursor.execute("""
                SELECT h.id, h.code, h.name, h.hostel_type,
                       COALESCE(SUM(r.capacity), 0) as approved_capacity,
                       COUNT(DISTINCT bd.id) as configured_beds,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) as occupied_beds,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Available' THEN bd.id END) as available_beds
                FROM hostels h
                LEFT JOIN buildings bld ON h.id = bld.hostel_id
                LEFT JOIN floors f ON bld.id = f.building_id
                LEFT JOIN rooms r ON f.id = r.floor_id
                LEFT JOIN beds bd ON r.id = bd.room_id
                GROUP BY h.id;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "building_floor":
            rows = cursor.execute("""
                SELECT bld.id as building_id, bld.name as building_name, bld.code as building_code,
                       bld.construction_year, bld.condition_rating,
                       f.id as floor_id, f.floor_number, f.floor_name,
                       COUNT(DISTINCT r.id) as rooms_count,
                       COALESCE(SUM(r.capacity), 0) as floor_capacity
                FROM buildings bld
                JOIN floors f ON bld.id = f.building_id
                LEFT JOIN rooms r ON f.id = r.floor_id
                GROUP BY f.id
                ORDER BY bld.id, f.floor_number;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "room_master":
            rows = cursor.execute("""
                SELECT r.id, r.room_number, r.code as room_code, r.room_type, r.capacity,
                       r.base_fee, r.status, r.accessibility_type, r.occupancy_type,
                       r.condition_rating, r.is_ac, r.attached_washroom,
                       f.floor_name, bld.name as building_name, h.name as hostel_name
                FROM rooms r
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bld ON f.building_id = bld.id
                JOIN hostels h ON bld.hostel_id = h.id
                ORDER BY r.id ASC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "bed_inventory":
            rows = cursor.execute("""
                SELECT bd.id, bd.bed_number, bd.bed_code, bd.status, bd.bed_category,
                       bd.bed_condition, bd.monthly_rate, r.room_number, h.name as hostel_name
                FROM beds bd
                JOIN rooms r ON bd.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bld ON f.building_id = bld.id
                JOIN hostels h ON bld.hostel_id = h.id
                ORDER BY bd.id ASC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "occupancy_availability":
            rows = cursor.execute("""
                SELECT r.id as room_id, r.room_number, r.capacity,
                       COUNT(DISTINCT bd.id) as configured_beds,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) as occupied_beds,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Available' THEN bd.id END) as available_beds,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Blocked' THEN bd.id END) as blocked_beds
                FROM rooms r
                JOIN beds bd ON r.id = bd.room_id
                GROUP BY r.id
                ORDER BY r.id ASC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "room_utilization":
            rows = cursor.execute("""
                SELECT r.id, r.room_number, r.room_type, r.capacity,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) as occupied_beds,
                       ROUND(CAST(COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) AS FLOAT) / MAX(1, r.capacity) * 100, 2) as utilization_pct
                FROM rooms r
                LEFT JOIN beds bd ON r.id = bd.room_id
                GROUP BY r.id
                ORDER BY utilization_pct DESC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "hostel_utilization":
            rows = cursor.execute("""
                SELECT h.id, h.name, h.hostel_type,
                       COALESCE(SUM(r.capacity), 0) as capacity,
                       COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) as occupied_beds,
                       ROUND(CAST(COUNT(DISTINCT CASE WHEN bd.status = 'Occupied' THEN bd.id END) AS FLOAT) / MAX(1, COALESCE(SUM(r.capacity), 0)) * 100, 2) as utilization_pct
                FROM hostels h
                LEFT JOIN buildings bld ON h.id = bld.hostel_id
                LEFT JOIN floors f ON bld.id = f.building_id
                LEFT JOIN rooms r ON f.id = r.floor_id
                LEFT JOIN beds bd ON r.id = bd.room_id
                GROUP BY h.id;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "blocked_unavailable":
            rows = cursor.execute("""
                SELECT id, block_reference, entity_type, entity_id, block_type, reason,
                       effective_date, expected_restoration_date, status, affected_students_count
                FROM facility_blocks
                ORDER BY id DESC;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "infrastructure_condition":
            rows = cursor.execute("""
                SELECT r.id as room_id, r.room_number, r.condition_rating, r.status,
                       h.name as hostel_name, bld.name as building_name
                FROM rooms r
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bld ON f.building_id = bld.id
                JOIN hostels h ON bld.hostel_id = h.id
                WHERE r.condition_rating IN ('Fair', 'Poor', 'Critical')
                ORDER BY r.condition_rating ASC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "inspection_history":
            rows = cursor.execute("""
                SELECT id, inspection_code, entity_type, entity_id, inspection_date,
                       condition_rating, risk_level, findings, status, next_inspection_date
                FROM infrastructure_inspections
                ORDER BY id DESC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "room_amenities":
            rows = cursor.execute("""
                SELECT a.id, r.room_number, a.item_code, a.item_name, a.category,
                       a.quantity, a.condition_rating, a.maintenance_status
                FROM room_amenities_inventory a
                JOIN rooms r ON a.room_id = r.id
                ORDER BY a.id ASC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        elif rep == "capacity_discrepancies":
            # Discrepancies: rooms where capacity does not match count of configured beds
            rows = cursor.execute("""
                SELECT r.id as room_id, r.room_number, r.capacity as approved_capacity,
                       COUNT(bd.id) as configured_beds,
                       (r.capacity - COUNT(bd.id)) as delta_beds
                FROM rooms r
                LEFT JOIN beds bd ON r.id = bd.room_id
                GROUP BY r.id
                HAVING r.capacity != COUNT(bd.id)
                ORDER BY delta_beds DESC LIMIT 200;
            """).fetchall()
            data = [dict(r) for r in rows]

        else:
            raise HTTPException(status_code=400, detail=f"Unknown report type '{report_type}'.")

        if export_format == "csv":
            if not data:
                return ""
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=list(data[0].keys()))
            writer.writeheader()
            writer.writerows(data)
            return output.getvalue()

        return data
