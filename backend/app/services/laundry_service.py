"""Enterprise Laundry Management and QR-Based Tracking Service (Module 4.8 / Phase 23).
Provides business logic for laundry services, orders, garment tracking, cryptographic
QR code generation and scanning, processing batches, quality inspections with rework
poka-yoke, delivery workflows, lost/damaged exception resolution, invoice generation,
machinery integration (Prompt 20 & 21), inventory consumables, SLA tracking, and KPIs.
"""

import sqlite3
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any, Tuple
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.laundry_dto import (
    LaundryServiceCreateDTO, LaundryServiceUpdateDTO,
    LaundryOrderItemCreateDTO, LaundryOrderCreateDTO, LaundryOrderIntakeDTO, LaundryOrderUpdateDTO,
    LaundryQRGenerateDTO, LaundryScanEventDTO,
    LaundryBatchCreateDTO, LaundryBatchUpdateDTO,
    LaundryQualityInspectionDTO,
    LaundryDeliveryCreateDTO, LaundryDeliveryItemDTO,
    LaundryExceptionCaseCreateDTO, LaundryExceptionCaseUpdateDTO,
    LaundryInvoiceCreateDTO, LaundryInvoiceUpdateDTO,
    LaundryEquipmentAssignmentCreateDTO, LaundryEquipmentCheckinDTO,
    LaundryMaterialRequestDTO, LaundryMaterialIssueDTO, LaundryMaterialReturnDTO,
    LaundrySLAPolicyCreateDTO, LaundrySLAPolicyUpdateDTO
)


# =============================================================================
# Helper Utilities
# =============================================================================

def _generate_code(prefix: str, conn: sqlite3.Connection, table: str, col: str = "order_number") -> str:
    """Generates a sequential or timestamped unique business identifier."""
    cursor = conn.cursor()
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE ?", (f"{prefix}-{today_str}%",))
    count = cursor.fetchone()[0] + 1
    return f"{prefix}-{today_str}-{count:04d}"


def _log_audit(
    conn: sqlite3.Connection,
    event_type: str,
    entity_type: str,
    entity_id: int,
    action: str,
    performed_by: Optional[int],
    old_val: Optional[Any] = None,
    new_val: Optional[Any] = None,
    justification: Optional[str] = None
):
    """Appends an immutable entry to laundry_audit_logs."""
    cursor = conn.cursor()
    old_str = json.dumps(old_val) if old_val is not None else None
    new_str = json.dumps(new_val) if new_val is not None else None
    cursor.execute("""
        INSERT INTO laundry_audit_logs (
            event_type, entity_type, entity_id, action, performed_by_user_id,
            old_values, new_values, justification
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (event_type, entity_type, entity_id, action, performed_by, old_str, new_str, justification))


# =============================================================================
# 1. Laundry Services & Pricing
# =============================================================================

def list_services(category: Optional[str] = None, active_only: bool = True) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM laundry_services WHERE 1=1"
        params = []
        if active_only:
            query += " AND is_active = 1"
        if category:
            query += " AND service_category = ?"
            params.append(category)
        query += " ORDER BY id ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        col_names = [desc[0] for desc in cursor.description]
        return [dict(zip(col_names, row)) for row in rows]


def get_service(service_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM laundry_services WHERE id = ?", (service_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Laundry service not found")
        col_names = [desc[0] for desc in cursor.description]
        return dict(zip(col_names, row))


def create_service(dto: LaundryServiceCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM laundry_services WHERE service_code = ?", (dto.service_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Service code '{dto.service_code}' already exists")

        cursor.execute("""
            INSERT INTO laundry_services (
                service_code, service_name, service_category, pricing_method,
                unit_price_paise, estimated_hours, description, applicable_item_types
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.service_code, dto.service_name, dto.service_category, dto.pricing_method,
            dto.unit_price_paise, dto.estimated_hours, dto.description, dto.applicable_item_types
        ))
        service_id = cursor.lastrowid
        _log_audit(conn, "Service_Created", "Laundry_Service", service_id, "Created service", user_id, new_val=dto.model_dump())
        conn.commit()
        return get_service(service_id)


def update_service(service_id: int, dto: LaundryServiceUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        old_serv = cursor.execute("SELECT * FROM laundry_services WHERE id = ?", (service_id,)).fetchone()
        if not old_serv:
            raise HTTPException(status_code=404, detail="Laundry service not found")

        updates = []
        params = []
        if dto.service_name is not None:
            updates.append("service_name = ?")
            params.append(dto.service_name)
        if dto.unit_price_paise is not None:
            updates.append("unit_price_paise = ?")
            params.append(dto.unit_price_paise)
        if dto.estimated_hours is not None:
            updates.append("estimated_hours = ?")
            params.append(dto.estimated_hours)
        if dto.description is not None:
            updates.append("description = ?")
            params.append(dto.description)
        if dto.applicable_item_types is not None:
            updates.append("applicable_item_types = ?")
            params.append(dto.applicable_item_types)
        if dto.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if dto.is_active else 0)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(service_id)
            cursor.execute(f"UPDATE laundry_services SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Service_Updated", "Laundry_Service", service_id, "Updated service", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_service(service_id)


# =============================================================================
# 2. Laundry Orders & Garments
# =============================================================================

def create_order(dto: LaundryOrderCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Validate student
        student = cursor.execute("SELECT id FROM students WHERE id = ?", (dto.student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        hostel_id = dto.hostel_id
        room_id = dto.room_id
        if not room_id or not hostel_id:
            alloc = cursor.execute("""
                SELECT ra.room_id, b.hostel_id
                FROM room_allocations ra
                JOIN rooms r ON ra.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings b ON f.building_id = b.id
                WHERE ra.student_id = ? AND ra.allocation_status = 'Active'
                LIMIT 1
            """, (dto.student_id,)).fetchone()
            if alloc:
                room_id = room_id or alloc[0]
                hostel_id = hostel_id or alloc[1]

        order_number = _generate_code("LND", conn, "laundry_orders", "order_number")
        
        # Calculate turnaround from SLA
        turnaround_hours = 24.0
        if dto.priority == "Express":
            turnaround_hours = 12.0
        expected_completion = (datetime.now(timezone.utc) + timedelta(hours=turnaround_hours)).strftime("%Y-%m-%d %H:%M:%S")

        # Create Order QR token
        order_qr_token = f"QR-LND-{uuid.uuid4().hex[:12].upper()}"

        cursor.execute("""
            INSERT INTO laundry_orders (
                order_number, student_id, hostel_id, room_id, status,
                priority, total_items_count, estimated_cost_paise,
                payment_status, expected_completion_date, special_instructions, qr_identifier
            ) VALUES (?, ?, ?, ?, 'Created', ?, ?, 0, 'Pending', ?, ?, ?)
        """, (
            order_number, dto.student_id, hostel_id, room_id,
            dto.priority, len(dto.items), expected_completion,
            dto.special_instructions, order_qr_token
        ))
        order_id = cursor.lastrowid

        # Register Order QR
        cursor.execute("""
            INSERT INTO laundry_qr_identifiers (qr_token, entity_type, entity_id, label_text, generated_by_user_id)
            VALUES (?, 'Order', ?, ?, ?)
        """, (order_qr_token, order_id, f"Order {order_number} ({dto.priority})", user_id))

        total_cost_paise = 0
        total_items_count = 0

        # Insert Items
        for idx, itm in enumerate(dto.items, 1):
            item_code = f"ITM-{order_number[4:]}-{idx:02d}"
            item_qr_token = f"QR-ITM-{uuid.uuid4().hex[:12].upper()}"

            # Fetch service price if not overridden
            serv = cursor.execute("SELECT unit_price_paise FROM laundry_services WHERE id = ?", (itm.service_id,)).fetchone()
            unit_price = itm.unit_price_paise or (serv[0] if serv else 0)
            item_total = unit_price * itm.quantity

            cursor.execute("""
                INSERT INTO laundry_order_items (
                    item_code, order_id, item_category, description, quantity,
                    color, brand, condition_at_intake, damage_notes, service_id,
                    unit_price_paise, total_price_paise, status, qr_identifier
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Received', ?)
            """, (
                item_code, order_id, itm.item_category, itm.description, itm.quantity,
                itm.color, itm.brand, itm.condition_at_intake, itm.damage_notes, itm.service_id,
                unit_price, item_total, item_qr_token
            ))
            item_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO laundry_qr_identifiers (qr_token, entity_type, entity_id, label_text, generated_by_user_id)
                VALUES (?, 'Item', ?, ?, ?)
            """, (item_qr_token, item_id, f"Item {item_code} - {itm.description[:20]}", user_id))

            total_cost_paise += item_total
            total_items_count += itm.quantity

        # Update order totals
        cursor.execute("""
            UPDATE laundry_orders
            SET total_items_count = ?, estimated_cost_paise = ?, final_cost_paise = ?
            WHERE id = ?
        """, (total_items_count, total_cost_paise, total_cost_paise, order_id))

        _log_audit(conn, "Order_Created", "Laundry_Order", order_id, f"Created laundry order {order_number} with {total_items_count} items", user_id, new_val={"order_number": order_number, "items_count": total_items_count, "cost_paise": total_cost_paise})
        conn.commit()

        return get_order_details(order_id)


def list_orders(
    student_id: Optional[int] = None,
    status: Optional[str] = None,
    hostel_id: Optional[int] = None,
    priority: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT o.*, s.first_name, s.last_name, s.student_id as student_identifier FROM laundry_orders o JOIN students s ON o.student_id = s.id WHERE 1=1"
        count_query = "SELECT COUNT(*) FROM laundry_orders o WHERE 1=1"
        params = []

        if student_id:
            query += " AND o.student_id = ?"
            count_query += " AND o.student_id = ?"
            params.append(student_id)
        if status:
            query += " AND o.status = ?"
            count_query += " AND o.status = ?"
            params.append(status)
        if hostel_id:
            query += " AND o.hostel_id = ?"
            count_query += " AND o.hostel_id = ?"
            params.append(hostel_id)
        if priority:
            query += " AND o.priority = ?"
            count_query += " AND o.priority = ?"
            params.append(priority)

        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]

        query += " ORDER BY o.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        col_names = [desc[0] for desc in cursor.description]

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "orders": [dict(zip(col_names, row)) for row in rows]
        }


def get_order_details(order_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT o.*, s.first_name, s.last_name, s.student_id as student_identifier,
                   h.name as hostel_name, r.room_number
            FROM laundry_orders o
            JOIN students s ON o.student_id = s.id
            LEFT JOIN hostels h ON o.hostel_id = h.id
            LEFT JOIN rooms r ON o.room_id = r.id
            WHERE o.id = ?
        """, (order_id,))
        order_row = cursor.fetchone()
        if not order_row:
            raise HTTPException(status_code=404, detail="Laundry order not found")
        order_cols = [desc[0] for desc in cursor.description]
        order = dict(zip(order_cols, order_row))

        # Items
        cursor.execute("""
            SELECT i.*, s.service_name, s.service_category
            FROM laundry_order_items i
            JOIN laundry_services s ON i.service_id = s.id
            WHERE i.order_id = ?
            ORDER BY i.id ASC
        """, (order_id,))
        item_rows = cursor.fetchall()
        item_cols = [desc[0] for desc in cursor.description]
        order["items"] = [dict(zip(item_cols, r)) for r in item_rows]

        # Scan events
        cursor.execute("""
            SELECT e.*, u.username as scanned_by_username
            FROM laundry_scan_events e
            LEFT JOIN users u ON e.scanned_by_user_id = u.id
            WHERE (e.entity_type = 'Order' AND e.entity_id = ?)
               OR (e.entity_type = 'Item' AND e.entity_id IN (SELECT id FROM laundry_order_items WHERE order_id = ?))
            ORDER BY e.scan_timestamp ASC
        """, (order_id, order_id))
        scan_rows = cursor.fetchall()
        scan_cols = [desc[0] for desc in cursor.description]
        order["scan_history"] = [dict(zip(scan_cols, r)) for r in scan_rows]

        # Inspections
        cursor.execute("SELECT * FROM laundry_quality_inspections WHERE order_id = ? ORDER BY inspected_at DESC", (order_id,))
        insp_rows = cursor.fetchall()
        insp_cols = [desc[0] for desc in cursor.description]
        order["inspections"] = [dict(zip(insp_cols, r)) for r in insp_rows]

        # Invoices
        cursor.execute("SELECT * FROM laundry_invoices WHERE order_id = ?", (order_id,))
        inv_row = cursor.fetchone()
        if inv_row:
            inv_cols = [desc[0] for desc in cursor.description]
            order["invoice"] = dict(zip(inv_cols, inv_row))
        else:
            order["invoice"] = None

        return order


def intake_order(order_id: int, dto: LaundryOrderIntakeDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT * FROM laundry_orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        cursor.execute("""
            UPDATE laundry_orders
            SET status = 'Received',
                received_at = CURRENT_TIMESTAMP,
                total_weight_kg = ?,
                intake_notes = ?,
                received_by_staff_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.received_weight_kg, dto.intake_notes, staff_id, order_id))

        # Log intake scan event
        cursor.execute("SELECT qr_identifier FROM laundry_orders WHERE id = ?", (order_id,))
        order_qr = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO laundry_scan_events (
                qr_token, entity_type, entity_id, scanned_by_user_id,
                station, action_taken, previous_status, new_status
            ) VALUES (?, 'Order', ?, ?, 'Intake', 'Intake weigh-in and verification', 'Created', 'Received')
        """, (order_qr, order_id, staff_id))

        # Update items status to 'Received'
        cursor.execute("UPDATE laundry_order_items SET status = 'Received', updated_at = CURRENT_TIMESTAMP WHERE order_id = ?", (order_id,))

        _log_audit(conn, "Order_Intake", "Laundry_Order", order_id, f"Intake verified: {dto.received_weight_kg}kg", staff_id, new_val=dto.model_dump())
        conn.commit()

        return get_order_details(order_id)


def update_order_status(order_id: int, new_status: str, staff_id: int, notes: Optional[str] = None) -> Dict[str, Any]:
    allowed_statuses = {'Created', 'Received', 'Verified', 'Sorting', 'Washing', 'Drying', 'Ironing', 'Folding', 'Quality_Check', 'Ready_For_Delivery', 'Delivered', 'Partial_Delivered', 'Cancelled'}
    if new_status not in allowed_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status '{new_status}'. Must be one of {allowed_statuses}")

    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT status, qr_identifier FROM laundry_orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        prev_status, qr_identifier = order

        extra_fields = []
        extra_params = []
        if new_status == 'Ready_For_Delivery':
            extra_fields.append("completed_at = CURRENT_TIMESTAMP")
        elif new_status == 'Delivered':
            extra_fields.append("delivered_at = CURRENT_TIMESTAMP")
            extra_fields.append("delivered_by_staff_id = ?")
            extra_params.append(staff_id)

        update_sql = f"UPDATE laundry_orders SET status = ?, updated_at = CURRENT_TIMESTAMP"
        if extra_fields:
            update_sql += ", " + ", ".join(extra_fields)
        update_sql += " WHERE id = ?"
        extra_params.insert(0, new_status)
        extra_params.append(order_id)

        cursor.execute(update_sql, extra_params)

        # Update items if transitioning to washing, drying, ironing, folding, etc.
        item_status_map = {
            'Sorting': 'Sorting',
            'Washing': 'Washing',
            'Drying': 'Drying',
            'Ironing': 'Ironing',
            'Folding': 'Folding',
            'Quality_Check': 'Quality_Check',
            'Ready_For_Delivery': 'Ready_For_Delivery',
            'Delivered': 'Delivered'
        }
        if new_status in item_status_map:
            cursor.execute("UPDATE laundry_order_items SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE order_id = ? AND status != 'Rework_Required'", (item_status_map[new_status], order_id))

        # Log scan event
        station_map = {
            'Sorting': 'Sorting',
            'Washing': 'Washing',
            'Drying': 'Drying',
            'Ironing': 'Ironing',
            'Folding': 'Folding',
            'Quality_Check': 'Quality_Check',
            'Ready_For_Delivery': 'Dispatch',
            'Delivered': 'Delivery'
        }
        station = station_map.get(new_status, 'Sorting')
        cursor.execute("""
            INSERT INTO laundry_scan_events (
                qr_token, entity_type, entity_id, scanned_by_user_id,
                station, action_taken, previous_status, new_status
            ) VALUES (?, 'Order', ?, ?, ?, ?, ?, ?)
        """, (qr_identifier, order_id, staff_id, station, f"Status updated to {new_status}" + (f" ({notes})" if notes else ""), prev_status, new_status))

        _log_audit(conn, "Order_Status_Changed", "Laundry_Order", order_id, f"Status: {prev_status} -> {new_status}", staff_id, old_val={"status": prev_status}, new_val={"status": new_status, "notes": notes})
        conn.commit()

        return get_order_details(order_id)


def cancel_order(order_id: int, user_id: int, reason: Optional[str] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT status FROM laundry_orders WHERE id = ?", (order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        if order[0] in ('Delivered', 'Cancelled'):
            raise HTTPException(status_code=400, detail=f"Cannot cancel order in status '{order[0]}'")

        cursor.execute("UPDATE laundry_orders SET status = 'Cancelled', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (order_id,))
        _log_audit(conn, "Order_Cancelled", "Laundry_Order", order_id, f"Order cancelled: {reason}", user_id, justification=reason)
        conn.commit()
        return get_order_details(order_id)


# =============================================================================
# 3. QR Generation & Scanning Engine
# =============================================================================

def generate_qr_token(entity_type: str, entity_id: int, label_text: Optional[str] = None, user_id: Optional[int] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        token = f"QR-{entity_type[:3].upper()}-{uuid.uuid4().hex[:12].upper()}"
        label = label_text or f"{entity_type} #{entity_id}"
        cursor.execute("""
            INSERT INTO laundry_qr_identifiers (qr_token, entity_type, entity_id, label_text, generated_by_user_id)
            VALUES (?, ?, ?, ?, ?)
        """, (token, entity_type, entity_id, label, user_id))
        qr_id = cursor.lastrowid
        conn.commit()

        return {
            "id": qr_id,
            "qr_token": token,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "label_text": label,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }


def get_qr_info(qr_token: str) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM laundry_qr_identifiers WHERE qr_token = ?", (qr_token,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="QR code identifier not recognized")
        cols = [desc[0] for desc in cursor.description]
        qr_data = dict(zip(cols, row))

        # Fetch linked entity summary
        entity_type = qr_data["entity_type"]
        entity_id = qr_data["entity_id"]
        if entity_type == "Order":
            cursor.execute("SELECT id, order_number, status, priority, total_items_count, student_id FROM laundry_orders WHERE id = ?", (entity_id,))
            e_row = cursor.fetchone()
            if e_row:
                qr_data["entity_details"] = {"order_id": e_row[0], "order_number": e_row[1], "status": e_row[2], "priority": e_row[3], "items": e_row[4]}
        elif entity_type == "Item":
            cursor.execute("SELECT id, item_code, order_id, item_category, description, status, condition_at_intake FROM laundry_order_items WHERE id = ?", (entity_id,))
            e_row = cursor.fetchone()
            if e_row:
                qr_data["entity_details"] = {"item_id": e_row[0], "item_code": e_row[1], "order_id": e_row[2], "category": e_row[3], "description": e_row[4], "status": e_row[5], "condition": e_row[6]}
        elif entity_type == "Batch":
            cursor.execute("SELECT id, batch_code, batch_name, current_station, status, total_items_count FROM laundry_processing_batches WHERE id = ?", (entity_id,))
            e_row = cursor.fetchone()
            if e_row:
                qr_data["entity_details"] = {"batch_id": e_row[0], "batch_code": e_row[1], "batch_name": e_row[2], "station": e_row[3], "status": e_row[4], "items": e_row[5]}

        # Scan history
        cursor.execute("SELECT * FROM laundry_scan_events WHERE qr_token = ? ORDER BY scan_timestamp DESC LIMIT 10", (qr_token,))
        scans = cursor.fetchall()
        scan_cols = [desc[0] for desc in cursor.description]
        qr_data["recent_scans"] = [dict(zip(scan_cols, s)) for s in scans]

        return qr_data


def process_scan_event(dto: LaundryScanEventDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        qr_row = cursor.execute("SELECT entity_type, entity_id FROM laundry_qr_identifiers WHERE qr_token = ? AND is_active = 1", (dto.qr_token,)).fetchone()
        if not qr_row:
            raise HTTPException(status_code=404, detail="Valid active QR token not found")

        entity_type, entity_id = qr_row
        prev_status = None
        new_status = None

        station_order_status_map = {
            'Intake': 'Received',
            'Sorting': 'Sorting',
            'Washing': 'Washing',
            'Drying': 'Drying',
            'Ironing': 'Ironing',
            'Folding': 'Folding',
            'Quality_Check': 'Quality_Check',
            'Dispatch': 'Ready_For_Delivery',
            'Delivery': 'Delivered'
        }

        station_item_status_map = {
            'Intake': 'Received',
            'Sorting': 'Sorting',
            'Washing': 'Washing',
            'Drying': 'Drying',
            'Ironing': 'Ironing',
            'Folding': 'Folding',
            'Quality_Check': 'Quality_Check',
            'Dispatch': 'Ready_For_Delivery',
            'Delivery': 'Delivered'
        }

        if entity_type == 'Order':
            cursor.execute("SELECT status FROM laundry_orders WHERE id = ?", (entity_id,))
            curr = cursor.fetchone()
            if curr:
                prev_status = curr[0]
                new_status = station_order_status_map.get(dto.station, prev_status)
                cursor.execute("UPDATE laundry_orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, entity_id))
                cursor.execute("UPDATE laundry_order_items SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE order_id = ? AND status != 'Rework_Required'", (station_item_status_map.get(dto.station, new_status), entity_id))

        elif entity_type == 'Item':
            cursor.execute("SELECT status, order_id FROM laundry_order_items WHERE id = ?", (entity_id,))
            curr = cursor.fetchone()
            if curr:
                prev_status = curr[0]
                new_status = station_item_status_map.get(dto.station, prev_status)
                cursor.execute("UPDATE laundry_order_items SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, entity_id))
                
                # Check if all items in order have reached this status
                order_id = curr[1]
                cursor.execute("SELECT COUNT(DISTINCT status) FROM laundry_order_items WHERE order_id = ?", (order_id,))
                unique_statuses = cursor.fetchone()[0]
                if unique_statuses == 1:
                    cursor.execute("UPDATE laundry_orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, order_id))

        elif entity_type == 'Batch':
            cursor.execute("SELECT current_station, status FROM laundry_processing_batches WHERE id = ?", (entity_id,))
            curr = cursor.fetchone()
            if curr:
                prev_status = curr[0]
                new_status = dto.station
                cursor.execute("UPDATE laundry_processing_batches SET current_station = ?, status = 'In_Processing', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, entity_id))
                # Propagate to items in batch
                cursor.execute("""
                    UPDATE laundry_order_items
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id IN (SELECT item_id FROM laundry_batch_items WHERE batch_id = ?)
                """, (station_item_status_map.get(dto.station, new_status), entity_id))

        cursor.execute("""
            INSERT INTO laundry_scan_events (
                qr_token, entity_type, entity_id, scanned_by_user_id,
                station, action_taken, previous_status, new_status, device_info
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.qr_token, entity_type, entity_id, user_id,
            dto.station, dto.action_taken, prev_status, new_status, dto.device_info
        ))
        scan_id = cursor.lastrowid
        conn.commit()

        return {
            "scan_id": scan_id,
            "qr_token": dto.qr_token,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "station": dto.station,
            "previous_status": prev_status,
            "new_status": new_status,
            "scanned_at": datetime.now(timezone.utc).isoformat()
        }


# =============================================================================
# 4. Processing Batches & Workstations
# =============================================================================

def create_batch(dto: LaundryBatchCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        batch_code = _generate_code("BAT", conn, "laundry_processing_batches", "batch_code")

        cursor.execute("""
            INSERT INTO laundry_processing_batches (
                batch_code, batch_name, service_category, current_station,
                status, assigned_staff_id, machine_asset_id, remarks, created_by_user_id
            ) VALUES (?, ?, ?, 'Sorting', 'Formed', ?, ?, ?, ?)
        """, (
            batch_code, dto.batch_name, dto.service_category,
            dto.assigned_staff_id, dto.machine_asset_id, dto.remarks, user_id
        ))
        batch_id = cursor.lastrowid

        # Generate batch QR
        batch_qr = f"QR-BAT-{uuid.uuid4().hex[:12].upper()}"
        cursor.execute("""
            INSERT INTO laundry_qr_identifiers (qr_token, entity_type, entity_id, label_text, generated_by_user_id)
            VALUES (?, 'Batch', ?, ?, ?)
        """, (batch_qr, batch_id, f"Batch {batch_code} - {dto.batch_name}", user_id))

        item_count = 0
        if dto.item_ids:
            for item_id in dto.item_ids:
                ord_row = cursor.execute("SELECT order_id FROM laundry_order_items WHERE id = ?", (item_id,)).fetchone()
                if ord_row:
                    cursor.execute("""
                        INSERT OR IGNORE INTO laundry_batch_items (batch_id, item_id, order_id)
                        VALUES (?, ?, ?)
                    """, (batch_id, item_id, ord_row[0]))
                    item_count += 1
            cursor.execute("UPDATE laundry_processing_batches SET total_items_count = ? WHERE id = ?", (item_count, batch_id))

        _log_audit(conn, "Batch_Created", "Laundry_Batch", batch_id, f"Created batch {batch_code} with {item_count} items", user_id, new_val=dto.model_dump())
        conn.commit()

        return get_batch_details(batch_id)


def list_batches(station: Optional[str] = None, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT b.*, u.username as assigned_staff_name, fa.name as machine_name FROM laundry_processing_batches b LEFT JOIN users u ON b.assigned_staff_id = u.id LEFT JOIN fixed_assets fa ON b.machine_asset_id = fa.id WHERE 1=1"
        count_query = "SELECT COUNT(*) FROM laundry_processing_batches WHERE 1=1"
        params = []

        if station:
            query += " AND b.current_station = ?"
            count_query += " AND current_station = ?"
            params.append(station)
        if status:
            query += " AND b.status = ?"
            count_query += " AND status = ?"
            params.append(status)

        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]

        query += " ORDER BY b.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "batches": [dict(zip(cols, r)) for r in rows]
        }


def get_batch_details(batch_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT b.*, u.username as assigned_staff_name, fa.name as machine_name
            FROM laundry_processing_batches b
            LEFT JOIN users u ON b.assigned_staff_id = u.id
            LEFT JOIN fixed_assets fa ON b.machine_asset_id = fa.id
            WHERE b.id = ?
        """, (batch_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Batch not found")
        cols = [desc[0] for desc in cursor.description]
        batch = dict(zip(cols, row))

        # Items in batch
        cursor.execute("""
            SELECT bi.*, oi.item_code, oi.description, oi.item_category, oi.status as item_status, o.order_number
            FROM laundry_batch_items bi
            JOIN laundry_order_items oi ON bi.item_id = oi.id
            JOIN laundry_orders o ON bi.order_id = o.id
            WHERE bi.batch_id = ?
        """, (batch_id,))
        item_rows = cursor.fetchall()
        item_cols = [desc[0] for desc in cursor.description]
        batch["items"] = [dict(zip(item_cols, r)) for r in item_rows]

        return batch


def update_batch(batch_id: int, dto: LaundryBatchUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        batch = cursor.execute("SELECT * FROM laundry_processing_batches WHERE id = ?", (batch_id,)).fetchone()
        if not batch:
            raise HTTPException(status_code=404, detail="Batch not found")

        updates = []
        params = []
        if dto.current_station is not None:
            updates.append("current_station = ?")
            params.append(dto.current_station)
        if dto.status is not None:
            updates.append("status = ?")
            params.append(dto.status)
        if dto.assigned_staff_id is not None:
            updates.append("assigned_staff_id = ?")
            params.append(dto.assigned_staff_id)
        if dto.machine_asset_id is not None:
            updates.append("machine_asset_id = ?")
            params.append(dto.machine_asset_id)
        if dto.remarks is not None:
            updates.append("remarks = ?")
            params.append(dto.remarks)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(batch_id)
            cursor.execute(f"UPDATE laundry_processing_batches SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Batch_Updated", "Laundry_Batch", batch_id, "Updated batch", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_batch_details(batch_id)


# =============================================================================
# 5. Quality Control & Inspection (Poka-Yoke Rework Rerouting)
# =============================================================================

def create_quality_inspection(dto: LaundryQualityInspectionDTO, inspector_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT order_number, status FROM laundry_orders WHERE id = ?", (dto.order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        insp_code = _generate_code("INSP", conn, "laundry_quality_inspections", "inspection_code")

        cursor.execute("""
            INSERT INTO laundry_quality_inspections (
                inspection_code, order_id, item_id, inspector_id,
                cleanliness_check, dryness_check, ironing_check, folding_check, packaging_check,
                overall_result, rework_stage, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            insp_code, dto.order_id, dto.item_id, inspector_id,
            dto.cleanliness_check, dto.dryness_check, dto.ironing_check,
            dto.folding_check, dto.packaging_check, dto.overall_result,
            dto.rework_stage, dto.remarks
        ))
        insp_id = cursor.lastrowid

        # Poka-Yoke routing:
        if dto.overall_result in ('Fail', 'Rework_Required'):
            target_rework_stage = dto.rework_stage or 'Washing'
            # If specific item, mark item for rework
            if dto.item_id:
                cursor.execute("UPDATE laundry_order_items SET status = 'Rework_Required', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.item_id,))
            else:
                cursor.execute("UPDATE laundry_order_items SET status = 'Rework_Required', updated_at = CURRENT_TIMESTAMP WHERE order_id = ?", (dto.order_id,))

            # Route order back to rework stage
            cursor.execute("UPDATE laundry_orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (target_rework_stage, dto.order_id))
            _log_audit(conn, "Quality_Rework_Triggered", "Laundry_Order", dto.order_id, f"Inspection failed, routed back to {target_rework_stage}", inspector_id, new_val=dto.model_dump())
        else:
            # Inspection Passed
            if dto.item_id:
                cursor.execute("UPDATE laundry_order_items SET status = 'Ready_For_Delivery', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.item_id,))
            else:
                cursor.execute("UPDATE laundry_order_items SET status = 'Ready_For_Delivery', updated_at = CURRENT_TIMESTAMP WHERE order_id = ?", (dto.order_id,))
            cursor.execute("UPDATE laundry_orders SET status = 'Ready_For_Delivery', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.order_id,))
            _log_audit(conn, "Quality_Passed", "Laundry_Order", dto.order_id, "Inspection passed, marked Ready_For_Delivery", inspector_id, new_val=dto.model_dump())

        conn.commit()

        cursor.execute("SELECT * FROM laundry_quality_inspections WHERE id = ?", (insp_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_inspections(order_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT qi.*, u.username as inspector_name, o.order_number FROM laundry_quality_inspections qi JOIN laundry_orders o ON qi.order_id = o.id LEFT JOIN users u ON qi.inspector_id = u.id WHERE 1=1"
        params = []
        if order_id:
            query += " AND qi.order_id = ?"
            params.append(order_id)
        query += " ORDER BY qi.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 6. Deliveries & Handover
# =============================================================================

def create_delivery(dto: LaundryDeliveryCreateDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT student_id, status, total_items_count FROM laundry_orders WHERE id = ?", (dto.order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        student_id, order_status, total_items = order
        if order_status in ('Created', 'Sorting', 'Washing', 'Drying', 'Ironing'):
            raise HTTPException(status_code=400, detail=f"Cannot deliver order in processing stage '{order_status}'")

        delivery_code = _generate_code("DEL", conn, "laundry_deliveries", "delivery_code")
        delivered_count = len([it for it in dto.items if it.delivered_status == 'Delivered'])
        pending_count = total_items - delivered_count

        cursor.execute("""
            INSERT INTO laundry_deliveries (
                delivery_code, order_id, student_id, delivered_by_staff_id,
                delivery_type, items_delivered_count, items_pending_count,
                student_acknowledgement, student_signature_pin, delivery_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            delivery_code, dto.order_id, student_id, staff_id,
            dto.delivery_type, delivered_count, max(0, pending_count),
            dto.student_acknowledgement, dto.student_signature_pin, dto.delivery_notes
        ))
        delivery_id = cursor.lastrowid

        for ditm in dto.items:
            cursor.execute("""
                INSERT INTO laundry_delivery_items (delivery_id, item_id, delivered_status, notes)
                VALUES (?, ?, ?, ?)
            """, (delivery_id, ditm.item_id, ditm.delivered_status, ditm.notes))
            if ditm.delivered_status == 'Delivered':
                cursor.execute("UPDATE laundry_order_items SET status = 'Delivered', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (ditm.item_id,))

        # Update order status based on remaining undelivered items in order
        cursor.execute("SELECT COUNT(*) FROM laundry_order_items WHERE order_id = ? AND status != 'Delivered'", (dto.order_id,))
        undelivered = cursor.fetchone()[0]
        new_order_status = 'Delivered' if undelivered == 0 else 'Partial_Delivered'
        cursor.execute("""
            UPDATE laundry_orders
            SET status = ?, delivered_at = CURRENT_TIMESTAMP, delivered_by_staff_id = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_order_status, staff_id, dto.order_id))

        _log_audit(conn, "Order_Delivered", "Laundry_Delivery", delivery_id, f"Handover {delivery_code}: {delivered_count} items delivered ({new_order_status})", staff_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_deliveries WHERE id = ?", (delivery_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_deliveries(student_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT d.*, o.order_number, s.first_name, s.last_name, u.username as delivered_by_staff FROM laundry_deliveries d JOIN laundry_orders o ON d.order_id = o.id JOIN students s ON d.student_id = s.id LEFT JOIN users u ON d.delivered_by_staff_id = u.id WHERE 1=1"
        params = []
        if student_id:
            query += " AND d.student_id = ?"
            params.append(student_id)
        query += " ORDER BY d.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 7. Exception Cases & Lost/Damaged Items
# =============================================================================

def create_exception_case(dto: LaundryExceptionCaseCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT id, student_id FROM laundry_orders WHERE id = ?", (dto.order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        target_student_id = order[1]
        case_number = _generate_code("EXC", conn, "laundry_exception_cases", "case_number")

        cursor.execute("""
            INSERT INTO laundry_exception_cases (
                case_number, order_id, item_id, student_id,
                incident_category, severity, description, evidence_photo_url, resolution_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open')
        """, (
            case_number, dto.order_id, dto.item_id, target_student_id,
            dto.incident_category, dto.severity, dto.description, dto.evidence_photo_url
        ))
        case_id = cursor.lastrowid

        # Update item status if specified
        if dto.item_id:
            if dto.incident_category == 'Missing_Item':
                cursor.execute("UPDATE laundry_order_items SET status = 'Lost', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.item_id,))
            elif dto.incident_category in ('Damaged_Garment', 'Color_Bleed'):
                cursor.execute("UPDATE laundry_order_items SET status = 'Damaged', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.item_id,))

        _log_audit(conn, "Exception_Logged", "Laundry_Exception", case_id, f"Case {case_number} created for {dto.incident_category}", user_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_exception_cases WHERE id = ?", (case_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def update_exception_case(case_id: int, dto: LaundryExceptionCaseUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        case = cursor.execute("SELECT * FROM laundry_exception_cases WHERE id = ?", (case_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Exception case not found")

        updates = []
        params = []
        if dto.resolution_status is not None:
            updates.append("resolution_status = ?")
            params.append(dto.resolution_status)
            if dto.resolution_status in ('Resolved_Found', 'Resolved_Repaired', 'Compensation_Approved', 'Closed'):
                updates.append("resolved_at = CURRENT_TIMESTAMP")
        if dto.assigned_staff_id is not None:
            updates.append("assigned_staff_id = ?")
            params.append(dto.assigned_staff_id)
        if dto.investigation_notes is not None:
            updates.append("investigation_notes = ?")
            params.append(dto.investigation_notes)
        if dto.compensation_paise is not None:
            updates.append("compensation_paise = ?")
            params.append(dto.compensation_paise)
        if dto.resolution_notes is not None:
            updates.append("resolution_notes = ?")
            params.append(dto.resolution_notes)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(case_id)
            cursor.execute(f"UPDATE laundry_exception_cases SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Exception_Updated", "Laundry_Exception", case_id, "Updated exception case", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        cursor.execute("SELECT * FROM laundry_exception_cases WHERE id = ?", (case_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_exceptions(status: Optional[str] = None, student_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT e.*, o.order_number, s.first_name, s.last_name, u.username as assigned_staff FROM laundry_exception_cases e JOIN laundry_orders o ON e.order_id = o.id JOIN students s ON e.student_id = s.id LEFT JOIN users u ON e.assigned_staff_id = u.id WHERE 1=1"
        params = []
        if status:
            query += " AND e.resolution_status = ?"
            params.append(status)
        if student_id:
            query += " AND e.student_id = ?"
            params.append(student_id)
        query += " ORDER BY e.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 8. Invoices & Billing
# =============================================================================

def create_invoice(dto: LaundryInvoiceCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        order = cursor.execute("SELECT student_id, final_cost_paise, estimated_cost_paise FROM laundry_orders WHERE id = ?", (dto.order_id,)).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")

        student_id, final_cost, est_cost = order
        subtotal = final_cost or est_cost
        total_paise = max(0, subtotal - dto.discount_paise + dto.tax_paise)

        inv_num = _generate_code("LINV", conn, "laundry_invoices", "invoice_number")

        cursor.execute("""
            INSERT INTO laundry_invoices (
                invoice_number, order_id, student_id,
                subtotal_paise, discount_paise, tax_paise, total_paise,
                payment_status, payment_reference
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            inv_num, dto.order_id, student_id,
            subtotal, dto.discount_paise, dto.tax_paise, total_paise,
            dto.payment_status, dto.payment_reference
        ))
        inv_id = cursor.lastrowid

        # Update order payment status
        cursor.execute("UPDATE laundry_orders SET payment_status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.payment_status, dto.order_id))

        _log_audit(conn, "Invoice_Generated", "Laundry_Invoice", inv_id, f"Invoice {inv_num} for {total_paise} paise", user_id, new_val={"total_paise": total_paise, "status": dto.payment_status})
        conn.commit()

        cursor.execute("SELECT * FROM laundry_invoices WHERE id = ?", (inv_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_invoices(student_id: Optional[int] = None, payment_status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT i.*, o.order_number, s.first_name, s.last_name FROM laundry_invoices i JOIN laundry_orders o ON i.order_id = o.id JOIN students s ON i.student_id = s.id WHERE 1=1"
        params = []
        if student_id:
            query += " AND i.student_id = ?"
            params.append(student_id)
        if payment_status:
            query += " AND i.payment_status = ?"
            params.append(payment_status)
        query += " ORDER BY i.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def get_invoice(invoice_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT i.*, o.order_number, s.first_name, s.last_name FROM laundry_invoices i JOIN laundry_orders o ON i.order_id = o.id JOIN students s ON i.student_id = s.id WHERE i.id = ?", (invoice_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Invoice not found")
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, row))


def update_invoice_payment(invoice_id: int, dto: LaundryInvoiceUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        inv = cursor.execute("SELECT order_id FROM laundry_invoices WHERE id = ?", (invoice_id,)).fetchone()
        if not inv:
            raise HTTPException(status_code=404, detail="Invoice not found")

        updates = []
        params = []
        if dto.payment_status is not None:
            updates.append("payment_status = ?")
            params.append(dto.payment_status)
            cursor.execute("UPDATE laundry_orders SET payment_status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.payment_status, inv[0]))
        if dto.payment_reference is not None:
            updates.append("payment_reference = ?")
            params.append(dto.payment_reference)
        if dto.payment_date is not None:
            updates.append("payment_date = ?")
            params.append(dto.payment_date)
        else:
            updates.append("payment_date = CURRENT_TIMESTAMP")

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(invoice_id)
            cursor.execute(f"UPDATE laundry_invoices SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Invoice_Paid", "Laundry_Invoice", invoice_id, "Updated invoice payment status", user_id, new_val=dto.model_dump(exclude_unset=True))
            conn.commit()

        return get_invoice(invoice_id)


# =============================================================================
# 9. Machinery & Equipment Assignments (Prompt 20 Fixed Assets & Prompt 21 Work Orders)
# =============================================================================

def assign_equipment(dto: LaundryEquipmentAssignmentCreateDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        asset = cursor.execute("SELECT id, name FROM fixed_assets WHERE id = ?", (dto.asset_id,)).fetchone()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")

        code = _generate_code("LEQ", conn, "laundry_equipment_assignments", "assignment_code")

        cursor.execute("""
            INSERT INTO laundry_equipment_assignments (
                assignment_code, asset_id, batch_id, assigned_staff_id,
                condition_at_checkout, status, notes
            ) VALUES (?, ?, ?, ?, ?, 'In_Use', ?)
        """, (
            code, dto.asset_id, dto.batch_id, staff_id,
            dto.condition_at_checkout, dto.notes
        ))
        assign_id = cursor.lastrowid
        _log_audit(conn, "Equipment_Checkout", "Equipment_Assignment", assign_id, f"Asset {asset[1]} assigned to staff #{staff_id}", staff_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_equipment_assignments WHERE id = ?", (assign_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def checkin_equipment(assignment_id: int, dto: LaundryEquipmentCheckinDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        asgn = cursor.execute("SELECT asset_id, assignment_code FROM laundry_equipment_assignments WHERE id = ?", (assignment_id,)).fetchone()
        if not asgn:
            raise HTTPException(status_code=404, detail="Equipment assignment not found")

        asset_id, assignment_code = asgn
        new_status = 'Fault_Reported' if dto.report_fault else 'Returned'
        wo_id = None

        if dto.report_fault:
            # Update asset condition
            cursor.execute("UPDATE fixed_assets SET asset_condition = 'Under_Repair', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (asset_id,))
            # Create corrective work order in Prompt 21 table
            today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
            cursor.execute("SELECT COUNT(*) FROM work_orders WHERE work_order_number LIKE ?", (f"WO-{today_str}%",))
            wcount = cursor.fetchone()[0] + 1
            wo_number = f"WO-{today_str}-{wcount:04d}"

            wo_severity = 'Equipment_Breakdown'
            wo_priority = 'High' if dto.fault_severity in ('High', 'Critical') else 'Medium'
            cursor.execute("""
                INSERT INTO work_orders (
                    work_order_number, title, work_type, priority, severity,
                    description, status, asset_id, assigned_technician_id, created_by_user_id
                ) VALUES (?, ?, 'Corrective', ?, ?, ?, 'Assigned', ?, ?, ?)
            """, (
                wo_number, f"Fault on Laundry Equipment #{asset_id} ({assignment_code})",
                wo_priority,
                wo_severity,
                dto.fault_description or 'Reported fault during laundry check-in',
                asset_id, staff_id, staff_id
            ))
            wo_id = cursor.lastrowid

        cursor.execute("""
            UPDATE laundry_equipment_assignments
            SET checkin_time = CURRENT_TIMESTAMP,
                condition_at_checkin = ?,
                status = ?,
                maintenance_work_order_id = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.condition_at_checkin, new_status, wo_id, dto.notes, assignment_id))

        _log_audit(conn, "Equipment_Checkin", "Equipment_Assignment", assignment_id, f"Equipment checked in: status={new_status}, work_order_id={wo_id}", staff_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_equipment_assignments WHERE id = ?", (assignment_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_equipment_assignments(status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT lea.*, fa.name as asset_name, fa.asset_tag as asset_code, u.username as staff_name FROM laundry_equipment_assignments lea JOIN fixed_assets fa ON lea.asset_id = fa.id LEFT JOIN users u ON lea.assigned_staff_id = u.id WHERE 1=1"
        params = []
        if status:
            query += " AND lea.status = ?"
            params.append(status)
        query += " ORDER BY lea.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 10. Store Inventory & Consumables (Stock-Out / Stock-In Integration)
# =============================================================================

def request_material(dto: LaundryMaterialRequestDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        item = cursor.execute("SELECT name, unit_price, quantity_in_stock FROM inventory_items WHERE id = ?", (dto.inventory_item_id,)).fetchone()
        if not item:
            raise HTTPException(status_code=404, detail="Inventory item not found")

        unit_cost = int((item[1] or 0) * 100)
        total_cost = int(unit_cost * dto.quantity_requested)

        cursor.execute("""
            INSERT INTO laundry_task_materials (
                batch_id, order_id, inventory_item_id,
                quantity_requested, unit_cost_paise, total_cost_paise, status
            ) VALUES (?, ?, ?, ?, ?, ?, 'Requested')
        """, (
            dto.batch_id, dto.order_id, dto.inventory_item_id,
            dto.quantity_requested, unit_cost, total_cost
        ))
        mat_id = cursor.lastrowid
        _log_audit(conn, "Material_Requested", "Task_Material", mat_id, f"Requested {dto.quantity_requested} of {item[0]}", staff_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_task_materials WHERE id = ?", (mat_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def issue_material(material_id: int, dto: LaundryMaterialIssueDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        mat = cursor.execute("SELECT inventory_item_id, unit_cost_paise FROM laundry_task_materials WHERE id = ?", (material_id,)).fetchone()
        if not mat:
            raise HTTPException(status_code=404, detail="Material request not found")

        inv_item_id, u_cost = mat
        unit_cost = dto.unit_cost_paise or u_cost or 0
        total_cost = int(unit_cost * dto.quantity_issued)

        # Check stock and deduct
        inv = cursor.execute("SELECT quantity_in_stock, name FROM inventory_items WHERE id = ?", (inv_item_id,)).fetchone()
        if not inv or inv[0] < dto.quantity_issued:
            raise HTTPException(status_code=400, detail="Insufficient stock in inventory")

        new_stock = inv[0] - dto.quantity_issued
        cursor.execute("UPDATE inventory_items SET quantity_in_stock = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_stock, inv_item_id))

        # Record stock out transaction
        txn_ref = f"TXN-OUT-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{material_id}"
        cursor.execute("""
            INSERT INTO inventory_transactions (
                transaction_reference, item_id, transaction_type,
                quantity, unit_price, total_amount, performed_by, notes
            ) VALUES (?, ?, 'Stock_Out', ?, ?, ?, ?, 'Issued for laundry processing')
        """, (txn_ref, inv_item_id, dto.quantity_issued, unit_cost / 100.0, total_cost / 100.0, staff_id))

        cursor.execute("""
            UPDATE laundry_task_materials
            SET quantity_issued = ?, unit_cost_paise = ?, total_cost_paise = ?, status = 'Issued', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.quantity_issued, unit_cost, total_cost, material_id))

        _log_audit(conn, "Material_Issued", "Task_Material", material_id, f"Issued {dto.quantity_issued} of {inv[1]}", staff_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_task_materials WHERE id = ?", (material_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def return_material(material_id: int, dto: LaundryMaterialReturnDTO, staff_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        mat = cursor.execute("SELECT inventory_item_id, quantity_issued, unit_cost_paise FROM laundry_task_materials WHERE id = ?", (material_id,)).fetchone()
        if not mat:
            raise HTTPException(status_code=404, detail="Material record not found")

        inv_item_id, qty_issued, unit_cost = mat

        if dto.quantity_returned > 0:
            cursor.execute("UPDATE inventory_items SET quantity_in_stock = quantity_in_stock + ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (dto.quantity_returned, inv_item_id))
            txn_ref = f"TXN-IN-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{material_id}"
            cursor.execute("""
                INSERT INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type,
                    quantity, unit_price, total_amount, performed_by, notes
                ) VALUES (?, ?, 'Stock_In', ?, ?, ?, ?, 'Unused return from laundry processing')
            """, (txn_ref, inv_item_id, dto.quantity_returned, unit_cost / 100.0, (unit_cost * dto.quantity_returned) / 100.0, staff_id))

        new_status = 'Returned' if dto.quantity_returned > 0 else 'Consumed'
        cursor.execute("""
            UPDATE laundry_task_materials
            SET quantity_used = ?, quantity_returned = ?, status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.quantity_used, dto.quantity_returned, new_status, material_id))

        _log_audit(conn, "Material_Returned", "Task_Material", material_id, f"Returned {dto.quantity_returned}, used {dto.quantity_used}", staff_id, new_val=dto.model_dump())
        conn.commit()

        cursor.execute("SELECT * FROM laundry_task_materials WHERE id = ?", (material_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def list_materials(order_id: Optional[int] = None, batch_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT ltm.*, ii.name as item_name, ii.item_code as sku FROM laundry_task_materials ltm JOIN inventory_items ii ON ltm.inventory_item_id = ii.id WHERE 1=1"
        params = []
        if order_id:
            query += " AND ltm.order_id = ?"
            params.append(order_id)
        if batch_id:
            query += " AND ltm.batch_id = ?"
            params.append(batch_id)
        query += " ORDER BY ltm.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]
        return [dict(zip(cols, r)) for r in rows]


# =============================================================================
# 11. SLA Policies
# =============================================================================

def list_sla_policies() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM laundry_sla_policies ORDER BY id ASC")
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        return [dict(zip(cols, r)) for r in rows]


def create_sla_policy(dto: LaundrySLAPolicyCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO laundry_sla_policies (
                service_category, priority, standard_turnaround_hours,
                express_turnaround_hours, escalation_threshold_hours
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            dto.service_category, dto.priority, dto.standard_turnaround_hours,
            dto.express_turnaround_hours, dto.escalation_threshold_hours
        ))
        sla_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM laundry_sla_policies WHERE id = ?", (sla_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


def update_sla_policy(sla_id: int, dto: LaundrySLAPolicyUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        updates = []
        params = []
        if dto.standard_turnaround_hours is not None:
            updates.append("standard_turnaround_hours = ?")
            params.append(dto.standard_turnaround_hours)
        if dto.express_turnaround_hours is not None:
            updates.append("express_turnaround_hours = ?")
            params.append(dto.express_turnaround_hours)
        if dto.escalation_threshold_hours is not None:
            updates.append("escalation_threshold_hours = ?")
            params.append(dto.escalation_threshold_hours)
        if dto.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if dto.is_active else 0)

        if updates:
            params.append(sla_id)
            cursor.execute(f"UPDATE laundry_sla_policies SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()

        cursor.execute("SELECT * FROM laundry_sla_policies WHERE id = ?", (sla_id,))
        cols = [desc[0] for desc in cursor.description]
        return dict(zip(cols, cursor.fetchone()))


# =============================================================================
# 12. Executive Dashboard & Operational KPIs
# =============================================================================

def get_laundry_dashboard_kpis() -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Orders metrics
        cursor.execute("SELECT COUNT(*) FROM laundry_orders")
        total_orders = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM laundry_orders WHERE status IN ('Created', 'Received', 'Verified', 'Sorting', 'Washing', 'Drying', 'Ironing', 'Folding', 'Quality_Check')")
        active_orders = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM laundry_orders WHERE status = 'Ready_For_Delivery'")
        ready_for_delivery = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM laundry_orders WHERE status = 'Delivered'")
        delivered_orders = cursor.fetchone()[0]

        # Garments count & weight
        cursor.execute("SELECT SUM(total_items_count), SUM(total_weight_kg) FROM laundry_orders")
        g_row = cursor.fetchone()
        total_garments = g_row[0] or 0
        total_weight = round(g_row[1] or 0.0, 2)

        # Quality inspection pass rate
        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN overall_result = 'Pass' THEN 1 ELSE 0 END) FROM laundry_quality_inspections")
        qi_row = cursor.fetchone()
        total_inspections = qi_row[0] or 0
        passed_inspections = qi_row[1] or 0
        quality_pass_rate = round((passed_inspections / total_inspections * 100), 1) if total_inspections > 0 else 100.0

        # Overdue SLA count
        cursor.execute("SELECT COUNT(*) FROM laundry_orders WHERE status NOT IN ('Delivered', 'Cancelled') AND expected_completion_date < datetime('now')")
        sla_breaches = cursor.fetchone()[0]

        # Exceptions
        cursor.execute("SELECT COUNT(*) FROM laundry_exception_cases WHERE resolution_status IN ('Open', 'Investigating')")
        active_exceptions = cursor.fetchone()[0]

        # Financials
        cursor.execute("SELECT SUM(total_paise) FROM laundry_invoices WHERE payment_status = 'Paid'")
        rev_row = cursor.fetchone()
        revenue_collected_paise = rev_row[0] or 0

        cursor.execute("SELECT SUM(total_paise) FROM laundry_invoices WHERE payment_status = 'Pending'")
        pend_row = cursor.fetchone()
        pending_revenue_paise = pend_row[0] or 0

        # Workstation distribution
        cursor.execute("SELECT status, COUNT(*) FROM laundry_orders GROUP BY status")
        workstation_distribution = dict(cursor.fetchall())

        return {
            "total_orders": total_orders,
            "active_orders": active_orders,
            "ready_for_delivery": ready_for_delivery,
            "delivered_orders": delivered_orders,
            "total_garments_processed": total_garments,
            "total_weight_kg": total_weight,
            "total_inspections": total_inspections,
            "quality_pass_rate_percent": quality_pass_rate,
            "sla_breaches_count": sla_breaches,
            "active_exceptions_count": active_exceptions,
            "revenue_collected_paise": revenue_collected_paise,
            "pending_revenue_paise": pending_revenue_paise,
            "workstation_distribution": workstation_distribution
        }
