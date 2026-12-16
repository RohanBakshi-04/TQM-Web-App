"""
Enterprise Centralized Audit Trail, Activity History & Data Governance Service
Phase 45: M4.30 Centralized Audit Trail, Activity History & Data Governance
"""

import io
import csv
import json
import uuid
import hashlib
import datetime
from typing import Optional, List, Dict, Any

from backend.app.database.connection import get_db_connection
from backend.app.models.audit_governance_dto import (
    AuditEventCreateDTO, AuditQueryFilterDTO, AuditExportRequestDTO,
    DataClassificationDTO, DataQualityRuleDTO, DataRetentionPolicyDTO
)

GENESIS_PREV_HASH = "0" * 64


class EnterpriseAuditService:
    """
    Centralized, append-only, cryptographically hash-chained enterprise audit service.
    """

    @classmethod
    def _compute_hash(cls, event_ref: str, category: str, event_type: str,
                      actor_id: Optional[int], module: str, action: str,
                      entity_type: Optional[str], entity_id: Optional[str],
                      outcome: str, prev_hash: str) -> str:
        payload = f"{event_ref}|{category}|{event_type}|{actor_id}|{module}|{action}|{entity_type}|{entity_id}|{outcome}|{prev_hash}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @classmethod
    def log_event(cls, event: AuditEventCreateDTO, conn=None) -> Dict[str, Any]:
        """
        Record a centralized enterprise audit event with cryptographic hash chaining,
        maintaining backward compatibility with the legacy audit_logs table.
        """
        close_conn = False
        if conn is None:
            conn = get_db_connection()
            close_conn = True

        cur = conn.cursor()
        try:
            # 1. Fetch latest event hash for chaining
            cur.execute("SELECT event_hash FROM enterprise_audit_events ORDER BY id DESC LIMIT 1;")
            row = cur.fetchone()
            prev_hash = row[0] if row and row[0] else GENESIS_PREV_HASH

            # 2. Generate unique event reference
            now = datetime.datetime.utcnow()
            ref_id = f"AUD-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:8].upper()}"

            # 3. Compute SHA-256 event hash
            evt_hash = cls._compute_hash(
                event_ref=ref_id,
                category=event.event_category,
                event_type=event.event_type,
                actor_id=event.actor_user_id,
                module=event.module,
                action=event.action,
                entity_type=event.affected_entity_type,
                entity_id=event.affected_entity_id,
                outcome=event.outcome,
                prev_hash=prev_hash
            )

            before_json = json.dumps(event.before_state) if event.before_state else None
            after_json = json.dumps(event.after_state) if event.after_state else None
            meta_json = json.dumps(event.metadata) if event.metadata else None

            # 4. Insert into enterprise_audit_events
            cur.execute("""
                INSERT INTO enterprise_audit_events (
                    event_reference, event_category, event_type, actor_user_id, actor_username,
                    actor_role, institution_id, campus_id, module, action, affected_entity_type,
                    affected_entity_id, record_reference, outcome, reason, ip_address, user_agent,
                    source_interface, correlation_id, workflow_id, transaction_reference,
                    before_state_json, after_state_json, metadata_json, previous_event_hash, event_hash
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                );
            """, (
                ref_id, event.event_category, event.event_type, event.actor_user_id,
                event.actor_username, event.actor_role, event.institution_id or 1,
                event.campus_id or 1, event.module, event.action, event.affected_entity_type,
                event.affected_entity_id, event.record_reference, event.outcome, event.reason,
                event.ip_address, event.user_agent, event.source_interface, event.correlation_id,
                event.workflow_id, event.transaction_reference, before_json, after_json,
                meta_json, prev_hash, evt_hash
            ))
            event_id = cur.lastrowid

            # 5. Insert structured field changes if provided
            if event.field_changes:
                for chg in event.field_changes:
                    old_v = chg.old_value
                    new_v = chg.new_value
                    if chg.is_sensitive or chg.is_masked:
                        old_v = "******" if old_v else None
                        new_v = "******" if new_v else None

                    cur.execute("""
                        INSERT INTO audit_change_history (
                            audit_event_id, entity_type, entity_id, field_name, old_value,
                            new_value, is_sensitive, is_masked, changed_by_user_id, change_reason
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """, (
                        event_id, event.affected_entity_type or "unknown",
                        event.affected_entity_id or "0", chg.field_name,
                        old_v, new_v, 1 if chg.is_sensitive else 0,
                        1 if chg.is_masked else 0, event.actor_user_id,
                        chg.change_reason or event.reason
                    ))

            # 6. Backward-compatibility: Log into legacy audit_logs
            legacy_details = f"[{event.event_category}] {event.action} on {event.affected_entity_type or event.module}:{event.affected_entity_id or ''} - Outcome: {event.outcome}"
            if event.reason:
                legacy_details += f" (Reason: {event.reason})"
            cur.execute("""
                INSERT INTO audit_logs (
                    user_id, username, action, entity_name, entity_id, details, ip_address, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                event.actor_user_id, event.actor_username or "system", event.action,
                event.affected_entity_type or event.module, event.affected_entity_id or "0",
                legacy_details, event.ip_address or "", 0.1
            ))

            if close_conn:
                conn.commit()

            return {
                "id": event_id,
                "event_reference": ref_id,
                "event_hash": evt_hash,
                "previous_event_hash": prev_hash,
                "outcome": event.outcome,
                "timestamp": now.isoformat()
            }
        except Exception as e:
            if close_conn:
                conn.rollback()
            raise e
        finally:
            if close_conn:
                conn.close()

    @classmethod
    def query_events(cls, f: AuditQueryFilterDTO, user_role: str = "Super Admin") -> Dict[str, Any]:
        """
        Query enterprise audit events with multi-predicate filtering and server-side pagination.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        where_clauses = ["1=1"]
        params = []

        if f.event_reference:
            where_clauses.append("event_reference = ?")
            params.append(f.event_reference)
        if f.category:
            where_clauses.append("event_category = ?")
            params.append(f.category)
        if f.event_type:
            where_clauses.append("event_type = ?")
            params.append(f.event_type)
        if f.module:
            where_clauses.append("module = ?")
            params.append(f.module)
        if f.actor_id:
            where_clauses.append("actor_user_id = ?")
            params.append(f.actor_id)
        if f.actor_role:
            where_clauses.append("actor_role = ?")
            params.append(f.actor_role)
        if f.entity_type:
            where_clauses.append("affected_entity_type = ?")
            params.append(f.entity_type)
        if f.entity_id:
            where_clauses.append("affected_entity_id = ?")
            params.append(f.entity_id)
        if f.record_reference:
            where_clauses.append("record_reference = ?")
            params.append(f.record_reference)
        if f.outcome:
            where_clauses.append("outcome = ?")
            params.append(f.outcome)
        if f.start_date:
            where_clauses.append("created_at >= ?")
            params.append(f.start_date)
        if f.end_date:
            where_clauses.append("created_at <= ?")
            params.append(f.end_date)
        if f.correlation_id:
            where_clauses.append("correlation_id = ?")
            params.append(f.correlation_id)

        where_sql = " AND ".join(where_clauses)

        # 1. Count query
        cur.execute(f"SELECT COUNT(*) FROM enterprise_audit_events WHERE {where_sql};", params)
        total_records = cur.fetchone()[0]

        # 2. Windowed data query
        offset = (f.page - 1) * f.page_size
        data_params = params + [f.page_size, offset]
        data_sql = f"""
            SELECT * FROM enterprise_audit_events
            WHERE {where_sql}
            ORDER BY id DESC
            LIMIT ? OFFSET ?;
        """
        cur.execute(data_sql, data_params)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        # Sensitive masking if not Super Admin or privileged auditor
        is_privileged = user_role in ("Super Admin", "Director", "Auditor", "Compliance Officer")
        for r in rows:
            if not is_privileged:
                if r.get("before_state_json"):
                    r["before_state_json"] = "[RESTRICTED_DATA_MASKED]"
                if r.get("after_state_json"):
                    r["after_state_json"] = "[RESTRICTED_DATA_MASKED]"

        total_pages = (total_records + f.page_size - 1) // f.page_size if total_records > 0 else 1

        return {
            "records": rows,
            "total_records": total_records,
            "page": f.page,
            "page_size": f.page_size,
            "total_pages": total_pages
        }

    @classmethod
    def get_event_detail(cls, event_id: int, user_role: str = "Super Admin") -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM enterprise_audit_events WHERE id = ?;", (event_id,))
        evt_row = cur.fetchone()
        if not evt_row:
            conn.close()
            return None

        event = dict(evt_row)

        # Fetch field changes
        cur.execute("SELECT * FROM audit_change_history WHERE audit_event_id = ? ORDER BY id ASC;", (event_id,))
        changes = [dict(r) for r in cur.fetchall()]
        conn.close()

        is_privileged = user_role in ("Super Admin", "Director", "Auditor", "Compliance Officer")
        if not is_privileged:
            if event.get("before_state_json"):
                event["before_state_json"] = "[RESTRICTED_DATA_MASKED]"
            if event.get("after_state_json"):
                event["after_state_json"] = "[RESTRICTED_DATA_MASKED]"
            for c in changes:
                if c.get("is_sensitive"):
                    c["old_value"] = "******"
                    c["new_value"] = "******"

        event["changes"] = changes
        return event

    @classmethod
    def get_record_timeline(cls, entity_type: str, entity_id: str, user_role: str = "Super Admin") -> List[Dict[str, Any]]:
        """
        Chronological activity timeline for a specific business record.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT id, event_reference, event_category, event_type, actor_username,
                   actor_role, action, outcome, reason, created_at
            FROM enterprise_audit_events
            WHERE affected_entity_type = ? AND affected_entity_id = ?
            ORDER BY id ASC;
        """, (entity_type, str(entity_id)))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @classmethod
    def get_user_activity(cls, user_id: int, days: int = 30, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Activity summary for a specific user within the lookback window.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        since_date = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            SELECT id, event_reference, event_category, event_type, module, action,
                   affected_entity_type, affected_entity_id, outcome, ip_address, created_at
            FROM enterprise_audit_events
            WHERE actor_user_id = ? AND created_at >= ?
            ORDER BY id DESC
            LIMIT ?;
        """, (user_id, since_date, limit))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @classmethod
    def verify_audit_chain(cls) -> Dict[str, Any]:
        """
        Traverse the enterprise audit log from Genesis block to latest block,
        verifying that every SHA-256 event hash and previous_event_hash match.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT id, event_reference, event_category, event_type, actor_user_id,
                   module, action, affected_entity_type, affected_entity_id, outcome,
                   previous_event_hash, event_hash
            FROM enterprise_audit_events
            ORDER BY id ASC;
        """)
        events = cur.fetchall()
        conn.close()

        total = len(events)
        broken = []
        expected_prev = GENESIS_PREV_HASH

        for idx, row in enumerate(events):
            (e_id, ref, cat, etype, actor_id, mod, act, ent_type, ent_id, outcome, prev_h, stored_h) = row

            # If not first event, prev_hash must match the previous event's stored_h
            if idx > 0 and prev_h != expected_prev:
                broken.append(f"{ref} (previous hash mismatch)")

            computed_h = cls._compute_hash(
                event_ref=ref, category=cat, event_type=etype, actor_id=actor_id,
                module=mod, action=act, entity_type=ent_type, entity_id=ent_id,
                outcome=outcome, prev_hash=prev_h
            )
            if computed_h != stored_h:
                broken.append(f"{ref} (content hash mismatch)")

            expected_prev = stored_h

        status = "VERIFIED" if not broken else "TAMPER_DETECTED"
        return {
            "total_events_checked": total,
            "valid_chain_length": total - len(broken),
            "integrity_status": status,
            "broken_event_references": broken,
            "checked_at": datetime.datetime.utcnow().isoformat()
        }

    @classmethod
    def export_audit_trail(cls, f: AuditQueryFilterDTO, fmt: str = "csv", user_role: str = "Super Admin") -> Dict[str, Any]:
        """
        Export filtered audit trail in CSV, Printable HTML, or JSON format.
        """
        res = cls.query_events(f, user_role=user_role)
        records = res["records"]
        timestamp_str = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        if fmt == "csv":
            output = io.StringIO()
            headers = ["Event Reference", "Category", "Event Type", "Actor", "Role", "Module", "Action", "Entity", "Entity ID", "Outcome", "Timestamp"]
            writer = csv.writer(output)
            writer.writerow(headers)
            for r in records:
                writer.writerow([
                    r["event_reference"], r["event_category"], r["event_type"],
                    r.get("actor_username", ""), r.get("actor_role", ""),
                    r["module"], r["action"], r.get("affected_entity_type", ""),
                    r.get("affected_entity_id", ""), r["outcome"], r["created_at"]
                ])
            return {
                "format": "csv",
                "filename": f"audit_trail_export_{timestamp_str}.csv",
                "content_type": "text/csv; charset=utf-8",
                "data": output.getvalue(),
                "row_count": len(records),
                "generated_at": datetime.datetime.utcnow().isoformat()
            }
        elif fmt == "html":
            rows_html = "".join([
                f"<tr><td>{r['event_reference']}</td><td>{r['event_category']}</td><td>{r['event_type']}</td><td>{r.get('actor_username','')}</td><td>{r['module']}</td><td>{r['action']}</td><td>{r['outcome']}</td><td>{r['created_at']}</td></tr>"
                for r in records
            ])
            html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Enterprise Audit Trail Export</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 30px; color: #1e293b; }}
h1 {{ font-size: 20px; color: #0f172a; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; }}
.meta {{ color: #64748b; font-size: 13px; margin-bottom: 16px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th {{ background: #f8fafc; text-align: left; padding: 10px; border-bottom: 2px solid #cbd5e1; }}
td {{ padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
tr:nth-child(even) {{ background: #f8fafc; }}
</style>
</head>
<body>
<h1>Hostel Management System — Centralized Audit Trail</h1>
<div class="meta">Exported At: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')} | Total Records: {len(records)}</div>
<table>
<thead><tr><th>Event Ref</th><th>Category</th><th>Type</th><th>Actor</th><th>Module</th><th>Action</th><th>Outcome</th><th>Timestamp</th></tr></thead>
<tbody>{rows_html}</tbody>
</table>
</body>
</html>"""
            return {
                "format": "html",
                "filename": f"audit_trail_export_{timestamp_str}.html",
                "content_type": "text/html; charset=utf-8",
                "data": html_content,
                "row_count": len(records),
                "generated_at": datetime.datetime.utcnow().isoformat()
            }
        else:
            return {
                "format": "json",
                "filename": f"audit_trail_export_{timestamp_str}.json",
                "content_type": "application/json",
                "data": json.dumps(records, indent=2),
                "row_count": len(records),
                "generated_at": datetime.datetime.utcnow().isoformat()
            }


class DataGovernanceService:
    """
    Centralized data governance: classifications, quality scans, and retention management.
    """

    @classmethod
    def list_classifications(cls, entity_type: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        if entity_type:
            cur.execute("SELECT * FROM data_classification_catalog WHERE entity_type = ? ORDER BY field_name ASC;", (entity_type,))
        else:
            cur.execute("SELECT * FROM data_classification_catalog ORDER BY entity_type ASC, field_name ASC;")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @classmethod
    def set_classification(cls, dto: DataClassificationDTO) -> Dict[str, Any]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO data_classification_catalog (
                entity_type, field_name, classification_tier, data_category,
                masking_rule, is_encrypted_at_rest, owner_department, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(entity_type, field_name) DO UPDATE SET
                classification_tier = excluded.classification_tier,
                data_category = excluded.data_category,
                masking_rule = excluded.masking_rule,
                is_encrypted_at_rest = excluded.is_encrypted_at_rest,
                owner_department = excluded.owner_department,
                description = excluded.description;
        """, (
            dto.entity_type, dto.field_name, dto.classification_tier,
            dto.data_category, dto.masking_rule, 1 if dto.is_encrypted_at_rest else 0,
            dto.owner_department, dto.description
        ))
        conn.commit()
        conn.close()
        return {"status": "SUCCESS", "entity_type": dto.entity_type, "field_name": dto.field_name}

    @classmethod
    def list_quality_rules(cls, module: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        if module:
            cur.execute("SELECT * FROM data_quality_rules WHERE target_module = ? ORDER BY id ASC;", (module,))
        else:
            cur.execute("SELECT * FROM data_quality_rules ORDER BY id ASC;")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @classmethod
    def run_quality_checks(cls) -> Dict[str, Any]:
        """
        Execute automated data quality scans against live operational records.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        detected = []

        # 1. Check student email validity
        cur.execute("""
            SELECT id, student_id, email FROM students
            WHERE email IS NULL OR email NOT LIKE '%@%.%';
        """)
        bad_emails = cur.fetchall()
        for r in bad_emails:
            ref = f"DQ-STUD-{r[0]}"
            cur.execute("""
                INSERT OR IGNORE INTO data_quality_issues (
                    issue_reference, target_module, target_entity, record_id,
                    record_reference, issue_type, severity, description, detected_value
                ) VALUES (?, 'students', 'students', ?, ?, 'INVALID_FORMAT', 'HIGH',
                          'Student record contains invalid or null email address', ?);
            """, (ref, str(r[0]), r[1] or str(r[0]), str(r[2])))
            detected.append(ref)

        # 2. Check room capacity consistency (allocated beds > room capacity)
        cur.execute("""
            SELECT r.id, r.room_number, r.capacity, COUNT(b.id) as bed_count
            FROM rooms r
            JOIN beds b ON b.room_id = r.id
            GROUP BY r.id
            HAVING COUNT(b.id) > r.capacity;
        """)
        over_allocated = cur.fetchall()
        for r in over_allocated:
            ref = f"DQ-ROOM-OVER-{r[0]}"
            cur.execute("""
                INSERT OR IGNORE INTO data_quality_issues (
                    issue_reference, target_module, target_entity, record_id,
                    record_reference, issue_type, severity, description, detected_value
                ) VALUES (?, 'accommodation', 'rooms', ?, ?, 'INVALID_TRANSITION', 'CRITICAL',
                          'Total beds exceed room designated physical capacity', ?);
            """, (ref, str(r[0]), r[1], f"Capacity: {r[2]}, Beds: {r[3]}"))
            detected.append(ref)

        # 3. Check invoice status vs paid amount consistency (status='PAID' but paid < total)
        cur.execute("""
            SELECT id, invoice_number, total_amount, paid_amount, status
            FROM invoices
            WHERE status = 'PAID' AND paid_amount < total_amount;
        """)
        bad_invoices = cur.fetchall()
        for r in bad_invoices:
            ref = f"DQ-INV-PAID-{r[0]}"
            cur.execute("""
                INSERT OR IGNORE INTO data_quality_issues (
                    issue_reference, target_module, target_entity, record_id,
                    record_reference, issue_type, severity, description, detected_value
                ) VALUES (?, 'finance', 'invoices', ?, ?, 'INVALID_TRANSITION', 'HIGH',
                          'Invoice marked as PAID but paid_amount is less than total_amount', ?);
            """, (ref, str(r[0]), r[1], f"Total: {r[2]}, Paid: {r[3]}, Status: {r[4]}"))
            detected.append(ref)

        conn.commit()
        conn.close()

        return {
            "status": "COMPLETED",
            "new_issues_detected": len(detected),
            "issue_references": detected,
            "scanned_at": datetime.datetime.utcnow().isoformat()
        }

    @classmethod
    def list_quality_issues(cls, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        if status:
            cur.execute("SELECT * FROM data_quality_issues WHERE resolution_status = ? ORDER BY id DESC;", (status,))
        else:
            cur.execute("SELECT * FROM data_quality_issues ORDER BY id DESC;")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @classmethod
    def resolve_quality_issue(cls, issue_id: int, resolution_status: str, notes: str, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cur = conn.cursor()
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE data_quality_issues
            SET resolution_status = ?, resolution_notes = ?, resolved_by_user_id = ?, resolved_at = ?
            WHERE id = ?;
        """, (resolution_status, notes, user_id, now, issue_id))
        conn.commit()
        conn.close()
        return {"status": "SUCCESS", "issue_id": issue_id, "resolution_status": resolution_status}

    @classmethod
    def list_retention_policies(cls) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM data_retention_policies ORDER BY id ASC;")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @classmethod
    def set_legal_hold(cls, policy_id: int, active: bool, reason: str, user_id: int) -> Dict[str, Any]:
        """
        Place or release a legal hold on a data category.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            UPDATE data_retention_policies
            SET legal_hold_active = ?, legal_hold_reason = ?
            WHERE id = ?;
        """, (1 if active else 0, reason if active else None, policy_id))

        action_type = "LEGAL_HOLD_APPLIED" if active else "LEGAL_HOLD_RELEASED"
        cur.execute("""
            INSERT INTO data_retention_action_logs (
                policy_id, action_type, affected_records_count, performed_by_user_id, details
            ) VALUES (?, ?, 0, ?, ?);
        """, (policy_id, action_type, user_id, reason))

        conn.commit()
        conn.close()
        return {"status": "SUCCESS", "policy_id": policy_id, "legal_hold_active": active}

    @classmethod
    def get_governance_dashboard(cls) -> Dict[str, Any]:
        """
        Compile governance KPIs: audit activity, quality score, legal holds, and integrity check.
        """
        conn = get_db_connection()
        cur = conn.cursor()

        # 1. Total events
        cur.execute("SELECT COUNT(*) FROM enterprise_audit_events;")
        total_events = cur.fetchone()[0]

        # 2. Events last 24h & 7d
        cur.execute("SELECT COUNT(*) FROM enterprise_audit_events WHERE created_at >= datetime('now', '-1 day');")
        events_24h = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM enterprise_audit_events WHERE created_at >= datetime('now', '-7 day');")
        events_7d = cur.fetchone()[0]

        # 3. Failed auth
        cur.execute("SELECT COUNT(*) FROM enterprise_audit_events WHERE event_category = 'AUTHENTICATION' AND outcome = 'FAILURE';")
        failed_auth = cur.fetchone()[0]

        # 4. Sensitive access
        cur.execute("SELECT COUNT(*) FROM audit_change_history WHERE is_sensitive = 1;")
        sensitive_chgs = cur.fetchone()[0]

        # 5. By category
        cur.execute("SELECT event_category, COUNT(*) FROM enterprise_audit_events GROUP BY event_category;")
        by_cat = {r[0]: r[1] for r in cur.fetchall()}

        # 6. By outcome
        cur.execute("SELECT outcome, COUNT(*) FROM enterprise_audit_events GROUP BY outcome;")
        by_out = {r[0]: r[1] for r in cur.fetchall()}

        # 7. Quality issues
        cur.execute("SELECT COUNT(*) FROM data_quality_issues WHERE resolution_status = 'OPEN';")
        open_dq = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM data_quality_issues;")
        total_dq = cur.fetchone()[0]
        dq_score = max(0.0, round(100.0 - (open_dq * 5.0), 1)) if total_dq > 0 else 98.5

        # 8. Active retention policies & legal holds
        cur.execute("SELECT COUNT(*) FROM data_retention_policies WHERE is_active = 1;")
        active_ret = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM data_retention_policies WHERE legal_hold_active = 1;")
        holds = cur.fetchone()[0]

        conn.close()

        # Integrity status
        chain_audit = cls.verify_audit_chain_cached()

        return {
            "total_audit_events": total_events,
            "events_last_24h": events_24h,
            "events_last_7d": events_7d,
            "failed_auth_events": failed_auth,
            "sensitive_data_access_events": sensitive_chgs,
            "events_by_category": by_cat,
            "events_by_outcome": by_out,
            "data_quality_score": dq_score,
            "open_data_quality_issues": open_dq,
            "active_retention_policies": active_ret,
            "records_under_legal_hold": holds,
            "audit_integrity_status": chain_audit["integrity_status"],
            "last_integrity_check": chain_audit["checked_at"]
        }

    @classmethod
    def verify_audit_chain_cached(cls) -> Dict[str, Any]:
        return EnterpriseAuditService.verify_audit_chain()
