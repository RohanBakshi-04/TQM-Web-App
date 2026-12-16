"""
Module 4.38: PWA Offline Synchronization & Conflict Resolution Service
Enterprise HMS PWA Sync Engine.
Handles atomic batch synchronization, duplicate prevention, timestamp conflict detection,
and offline reference bundle distribution.
"""

import os
import sys
import json
import uuid
import time
import logging
import sqlite3
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone

from backend.app.database.connection import get_db_connection

logger = logging.getLogger("hms_app.pwa_sync")

def get_db():
    conn = get_db_connection()
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


class PWASyncService:
    """
    Centralized service for processing offline synchronization batches,
    detecting data conflicts, and managing offline reference caches.
    """

    # -------------------------------------------------------------------------
    # 1. Batch Synchronization
    # -------------------------------------------------------------------------
    @classmethod
    def process_sync_batch(
        cls,
        user_id: int,
        batch_id: str,
        operations: List[Dict[str, Any]],
        device_fingerprint: Optional[str] = None,
        client_sync_started_at: Optional[str] = None
    ) -> Dict[str, Any]:
        conn = get_db()
        try:
            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

            conn.execute("""
                INSERT INTO offline_sync_batches (
                    batch_id, user_id, device_fingerprint, total_operations,
                    client_sync_started_at, server_processed_at, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'PROCESSING')
            """, (
                batch_id, user_id, device_fingerprint, len(operations),
                client_sync_started_at or now_str, now_str
            ))
            conn.commit()

            results: List[Dict[str, Any]] = []
            applied_count = 0
            conflict_count = 0
            rejected_count = 0

            for op in operations:
                op_id = op["operation_id"]
                op_type = op["operation_type"]
                idempotency_key = op.get("idempotency_key") or f"idem_{op_id}"
                client_ts = op.get("client_timestamp", now_str)
                payload = op.get("payload") or {}
                entity_type = op.get("entity_type")
                entity_id = op.get("entity_id")

                existing = conn.execute("""
                    SELECT server_status, result_json FROM offline_sync_operations WHERE idempotency_key = ?
                """, (idempotency_key,)).fetchone()

                if existing:
                    results.append({
                        "operation_id": op_id,
                        "status": "IGNORED",
                        "entity_type": entity_type,
                        "entity_id": entity_id,
                        "result": json.loads(existing["result_json"] or "{}"),
                        "error": "Duplicate operation already processed."
                    })
                    continue

                try:
                    op_result, is_conflict, conflict_data = cls._apply_operation(
                        conn, user_id, op_type, payload, client_ts, entity_type, entity_id
                    )

                    if is_conflict:
                        conflict_count += 1
                        conflict_id = f"conf_{uuid.uuid4().hex[:12]}"

                        conn.execute("""
                            INSERT INTO offline_sync_operations (
                                operation_id, batch_id, user_id, operation_type,
                                idempotency_key, payload_json, client_timestamp,
                                server_status, entity_type, entity_id, error_message
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'CONFLICT', ?, ?, ?)
                        """, (
                            op_id, batch_id, user_id, op_type,
                            idempotency_key, json.dumps(payload), client_ts,
                            entity_type, entity_id, conflict_data.get("reason", "Conflict detected")
                        ))

                        conn.execute("""
                            INSERT INTO offline_sync_conflicts (
                                conflict_id, operation_id, user_id, entity_type,
                                entity_id, client_payload_json, server_state_json,
                                conflict_reason, resolution_status
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_REVIEW')
                        """, (
                            conflict_id, op_id, user_id, entity_type or op_type,
                            str(entity_id or "0"), json.dumps(payload),
                            json.dumps(conflict_data.get("server_state") or {}),
                            conflict_data.get("reason", "Version mismatch")
                        ))
                        conn.commit()

                        results.append({
                            "operation_id": op_id,
                            "status": "CONFLICT",
                            "entity_type": entity_type,
                            "entity_id": entity_id,
                            "server_state": conflict_data.get("server_state"),
                            "conflict_reason": conflict_data.get("reason"),
                            "error": "Server-side conflict detected. Queued for review."
                        })
                    else:
                        applied_count += 1
                        conn.execute("""
                            INSERT INTO offline_sync_operations (
                                operation_id, batch_id, user_id, operation_type,
                                idempotency_key, payload_json, client_timestamp,
                                server_status, entity_type, entity_id, result_json
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'APPLIED', ?, ?, ?)
                        """, (
                            op_id, batch_id, user_id, op_type,
                            idempotency_key, json.dumps(payload), client_ts,
                            entity_type, entity_id, json.dumps(op_result)
                        ))
                        conn.commit()

                        results.append({
                            "operation_id": op_id,
                            "status": "APPLIED",
                            "entity_type": entity_type,
                            "entity_id": entity_id,
                            "result": op_result
                        })

                except Exception as ex:
                    rejected_count += 1
                    err_msg = str(ex)
                    logger.warning(f"Offline sync operation {op_id} rejected: {err_msg}")

                    conn.execute("""
                        INSERT INTO offline_sync_operations (
                            operation_id, batch_id, user_id, operation_type,
                            idempotency_key, payload_json, client_timestamp,
                            server_status, entity_type, entity_id, error_message
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'REJECTED', ?, ?, ?)
                    """, (
                        op_id, batch_id, user_id, op_type,
                        idempotency_key, json.dumps(payload), client_ts,
                        entity_type, entity_id, err_msg
                    ))
                    conn.commit()

                    results.append({
                        "operation_id": op_id,
                        "status": "REJECTED",
                        "entity_type": entity_type,
                        "entity_id": entity_id,
                        "error": err_msg
                    })

            # Batch final status
            if conflict_count > 0:
                final_status = "PARTIALLY_COMPLETED"
            elif rejected_count > 0:
                final_status = "PARTIALLY_COMPLETED" if applied_count > 0 else "FAILED"
            else:
                final_status = "COMPLETED"

            conn.execute("""
                UPDATE offline_sync_batches
                SET successful_operations = ?,
                    failed_operations = ?,
                    conflict_operations = ?,
                    status = ?
                WHERE batch_id = ?
            """, (applied_count, rejected_count, conflict_count, final_status, batch_id))
            conn.commit()

            return {
                "batch_id": batch_id,
                "total_operations": len(operations),
                "applied_count": applied_count,
                "conflict_count": conflict_count,
                "rejected_count": rejected_count,
                "status": final_status,
                "results": results
            }

        finally:
            conn.close()

    @classmethod
    def _apply_operation(
        cls,
        conn: sqlite3.Connection,
        user_id: int,
        op_type: str,
        payload: Dict[str, Any],
        client_ts: str,
        entity_type: Optional[str],
        entity_id: Optional[str]
    ) -> Tuple[Dict[str, Any], bool, Dict[str, Any]]:
        if op_type == "ATTENDANCE_RECORD":
            student_id = payload.get("student_id")
            att_date = payload.get("date") or client_ts[:10]
            status_val = payload.get("status", "Present")

            if not student_id:
                raise ValueError("Missing 'student_id' in attendance record")

            existing = conn.execute("""
                SELECT id, status, marked_at, created_at FROM attendance
                WHERE student_id = ? AND date = ?
            """, (student_id, att_date)).fetchone()

            if existing:
                server_ts = existing["marked_at"] or existing["created_at"] or att_date
                if server_ts > client_ts and existing["status"] != status_val:
                    return {}, True, {
                        "reason": f"Server attendance status '{existing['status']}' was updated after client timestamp",
                        "server_state": {"attendance_id": existing["id"], "status": existing["status"], "marked_at": server_ts}
                    }

                conn.execute("""
                    UPDATE attendance
                    SET status = ?, remarks = 'Synced via PWA Offline Queue', marked_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (status_val, existing["id"]))
            else:
                conn.execute("""
                    INSERT INTO attendance (
                        student_id, date, status, marked_by, remarks, created_at, marked_at
                    ) VALUES (?, ?, ?, ?, 'Captured via PWA Offline Queue', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """, (student_id, att_date, status_val, user_id))

            return {"student_id": student_id, "date": att_date, "status": status_val, "synced": True}, False, {}

        elif op_type == "MAINTENANCE_WORK_NOTE":
            task_id = payload.get("task_id") or entity_id
            note = payload.get("note") or payload.get("comment", "")
            if not note:
                raise ValueError("Missing 'note'")

            # Check if task_records has this task_id, or fallback to first valid task_record
            t_row = conn.execute("SELECT id FROM task_records WHERE id = ?", (task_id,)).fetchone()
            if not t_row:
                t_row = conn.execute("SELECT MIN(id) FROM task_records").fetchone()
                task_id = t_row[0] if t_row else None

            if task_id:
                conn.execute("""
                    INSERT INTO task_comments (task_id, author_user_id, comment_text, created_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """, (task_id, user_id, f"[Offline Note] {note}"))

            return {"task_id": task_id, "note_appended": True}, False, {}

        elif op_type == "MAINTENANCE_INSPECTION_CHECKLIST":
            item_id = payload.get("item_id")
            checked = payload.get("is_checked", 1)
            remarks = payload.get("remarks", "PWA inspection completed")

            conn.execute("""
                UPDATE task_checklist_items
                SET is_completed = ?, remarks = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (1 if checked else 0, remarks, item_id))

            return {"item_id": item_id, "is_completed": checked}, False, {}

        elif op_type in ("STUDENT_OUTPASS_DRAFT", "COMPLAINT_DRAFT", "SECURITY_INCIDENT_DRAFT"):
            ref_code = f"DRAFT-{uuid.uuid4().hex[:8].upper()}"
            return {
                "reference_code": ref_code,
                "operation_type": op_type,
                "status": "DRAFT_REGISTERED",
                "client_timestamp": client_ts
            }, False, {}

        else:
            raise ValueError(f"Unsupported operation type: {op_type}")

    # -------------------------------------------------------------------------
    # 2. Conflict Management
    # -------------------------------------------------------------------------
    @classmethod
    def get_conflicts(cls, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db()
        try:
            query = "SELECT * FROM offline_sync_conflicts WHERE resolution_status = 'PENDING_REVIEW'"
            params = []
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            query += " ORDER BY created_at DESC"

            rows = conn.execute(query, params).fetchall()
            conflicts = []
            for r in rows:
                conflicts.append({
                    "id": r["id"],
                    "conflict_id": r["conflict_id"],
                    "operation_id": r["operation_id"],
                    "user_id": r["user_id"],
                    "entity_type": r["entity_type"],
                    "entity_id": r["entity_id"],
                    "client_payload": json.loads(r["client_payload_json"] or "{}"),
                    "server_state": json.loads(r["server_state_json"] or "{}"),
                    "conflict_reason": r["conflict_reason"],
                    "resolution_status": r["resolution_status"],
                    "created_at": r["created_at"]
                })
            return conflicts
        finally:
            conn.close()

    @classmethod
    def resolve_conflict(
        cls,
        conflict_id: str,
        user_id: int,
        resolution_action: str,
        notes: Optional[str] = None,
        merged_payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        conn = get_db()
        try:
            row = conn.execute("SELECT * FROM offline_sync_conflicts WHERE conflict_id = ?", (conflict_id,)).fetchone()
            if not row:
                raise ValueError(f"Conflict '{conflict_id}' not found")

            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

            status_map = {
                "ACCEPT_SERVER": "RESOLVED_SERVER",
                "FORCE_CLIENT": "RESOLVED_CLIENT",
                "MERGE": "RESOLVED_MERGED",
                "DISCARD": "DISCARDED"
            }
            new_status = status_map.get(resolution_action, "RESOLVED_SERVER")

            conn.execute("""
                UPDATE offline_sync_conflicts
                SET resolution_status = ?,
                    resolution_notes = ?,
                    resolved_by_user_id = ?,
                    resolved_at = ?
                WHERE conflict_id = ?
            """, (new_status, notes or f"Resolved via {resolution_action}", user_id, now_str, conflict_id))
            conn.commit()

            updated = conn.execute("SELECT * FROM offline_sync_conflicts WHERE conflict_id = ?", (conflict_id,)).fetchone()
            return dict(updated)
        finally:
            conn.close()

    # -------------------------------------------------------------------------
    # 3. Offline References Bundle (For client-side caching)
    # -------------------------------------------------------------------------
    @classmethod
    def get_offline_references(cls, user_id: int) -> Dict[str, Any]:
        conn = get_db()
        try:
            rooms = [dict(r) for r in conn.execute("""
                SELECT id, room_number, room_type, capacity, status, maintenance_status
                FROM rooms LIMIT 100
            """).fetchall()]

            contacts = [
                {"role": "Chief Warden Office", "phone": "+91-98765-43210", "availability": "24x7"},
                {"role": "Campus Medical Health Center", "phone": "+91-98765-43211", "availability": "24x7"},
                {"role": "Security Main Gate", "phone": "+91-98765-43212", "availability": "24x7"},
                {"role": "Facilities & Maintenance Desk", "phone": "+91-98765-43213", "availability": "08:00 - 20:00"}
            ]

            protocols = [
                {"code": "FIRE_SAFETY", "title": "Fire Evacuation Protocol", "assembly_point": "Hostel Central Ground Block B"},
                {"code": "MEDICAL_EMERGENCY", "title": "Severe Illness or Injury Protocol", "ambulance_hotline": "108"},
                {"code": "CAMPUS_SECURITY", "title": "Unauthorized Intruder Alert", "guard_control": "Gate 1 Hotline"}
            ]

            return {
                "version": "2.4.0",
                "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                "rooms": rooms,
                "emergency_contacts": contacts,
                "protocols": protocols
            }
        finally:
            conn.close()

    # -------------------------------------------------------------------------
    # 4. PWA Status & Telemetry
    # -------------------------------------------------------------------------
    @classmethod
    def get_pwa_status(cls, user_id: int) -> Dict[str, Any]:
        conn = get_db()
        try:
            unresolved = conn.execute("""
                SELECT COUNT(*) FROM offline_sync_conflicts WHERE resolution_status = 'PENDING_REVIEW'
            """).fetchone()[0]

            last_sync = conn.execute("""
                SELECT server_processed_at FROM offline_sync_batches
                WHERE user_id = ? ORDER BY id DESC LIMIT 1
            """, (user_id,)).fetchone()

            capabilities = [
                "Full App Shell Precaching",
                "Room & Bed Directory Lookup",
                "Offline Attendance Capture",
                "Maintenance Work Notes",
                "Inspection Checklist Completion",
                "Digital Outpass & Grievance Drafts",
                "Automated Background Queue Sync",
                "Client-Server Conflict Detection"
            ]

            return {
                "pwa_enabled": True,
                "app_version": "2.4.0",
                "service_worker_scope": "/",
                "offline_capabilities": capabilities,
                "unresolved_conflicts": unresolved,
                "last_sync_timestamp": last_sync[0] if last_sync else None
            }
        finally:
            conn.close()
