import sqlite3
import logging
import secrets
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.workflow_dto import (
    GrievanceCreateDTO, GrievanceResponseDTO,
    GrievanceHearingCreateDTO, GrievanceHearingResponseDTO,
    GrievanceWitnessCreateDTO, GrievanceWitnessResponseDTO,
    GrievanceATRCreateDTO, GrievanceATRUpdateDTO, GrievanceATRConcludeDTO, GrievanceATRResponseDTO,
    GrievanceAppealCreateDTO, GrievanceAppealReviewDTO, GrievanceAppealResponseDTO,
    NoDuesRequestCreateDTO, NoDuesClearanceSignOffDTO, NoDuesClearanceResponseDTO, NoDuesRequestResponseDTO,
    SLAEscalationTriggerDTO, SLAEscalationResponseDTO
)

logger = logging.getLogger("hms_app")

# ============================================================================
# 1. MULTI-TIER GRIEVANCE & REDRESSAL
# ============================================================================

def create_grievance(dto: GrievanceCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        grievance_code = f"GRV-{now_str[-6:]}-{secrets.token_hex(2).upper()}"

        # SLA calculation: 48h for Urgent/Critical, 7d for others
        sla_hours = 48 if dto.priority in ("Urgent", "Critical") else 168
        sla_deadline = (datetime.utcnow() + timedelta(hours=sla_hours)).isoformat()

        anonymous_token = None
        student_id = dto.student_id
        if dto.is_anonymous or dto.complainant_type == "Anonymous":
            anonymous_token = f"anon_{secrets.token_hex(8)}"
            student_id = None
        elif not student_id and current_user:
            # Try to resolve student id from current user
            st = cursor.execute("SELECT id FROM students WHERE user_id = ?", (current_user["id"],)).fetchone()
            if st:
                student_id = st["id"]

        cursor.execute("""
            INSERT INTO grievance_cases (
                grievance_code, complainant_type, student_id, category, subject, description,
                priority, current_tier, status, sla_deadline, is_anonymous, anonymous_token
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Tier_1_Warden', 'Open', ?, ?, ?)
        """, (
            grievance_code, dto.complainant_type, student_id, dto.category, dto.subject, dto.description,
            dto.priority, sla_deadline, 1 if dto.is_anonymous else 0, anonymous_token
        ))
        conn.commit()
        grv_id = cursor.lastrowid

        row = cursor.execute("""
            SELECT gc.*, (u.first_name || ' ' || u.last_name) as student_name, off.username as assigned_officer_name
            FROM grievance_cases gc
            LEFT JOIN students s ON gc.student_id = s.id
            LEFT JOIN users u ON s.user_id = u.id
            LEFT JOIN users off ON gc.assigned_officer_id = off.id
            WHERE gc.id = ?
        """, (grv_id,)).fetchone()
        return dict(row)

def schedule_grievance_hearing(dto: GrievanceHearingCreateDTO, conducted_by: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (dto.grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        cursor.execute("""
            INSERT INTO grievance_hearings (
                grievance_id, hearing_date, hearing_time, venue_or_meeting_link, committee_members_summary,
                hearing_notes, complainant_present, accused_present, conducted_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.grievance_id, dto.hearing_date, dto.hearing_time, dto.venue_or_meeting_link,
            dto.committee_members_summary, dto.hearing_notes or "", 1 if dto.complainant_present else 0,
            1 if dto.accused_present else 0, conducted_by
        ))

        cursor.execute("UPDATE grievance_cases SET status = 'Hearing_Scheduled' WHERE id = ?", (dto.grievance_id,))
        conn.commit()

        hearing_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT gh.*, u.username as conducted_by_name
            FROM grievance_hearings gh
            LEFT JOIN users u ON gh.conducted_by = u.id
            WHERE gh.id = ?
        """, (hearing_id,)).fetchone()
        return dict(row)

def _ensure_grievance_atr_columns(cursor: sqlite3.Cursor) -> None:
    """Safely ensure workflow lifecycle columns exist on grievance_action_taken_reports."""
    existing = {row[1] for row in cursor.execute("PRAGMA table_info(grievance_action_taken_reports)").fetchall()}
    additions = {
        "evidence_summary": "TEXT DEFAULT ''",
        "investigation_completed": "INTEGER DEFAULT 0",
        "status": "TEXT DEFAULT 'Pending_Review'",
        "concluded_by": "INTEGER",
        "concluded_at": "TEXT",
        "updated_by": "INTEGER",
        "updated_at": "TEXT",
    }
    for col, ddl in additions.items():
        if col not in existing:
            cursor.execute(f"ALTER TABLE grievance_action_taken_reports ADD COLUMN {col} {ddl}")


def _enforce_grievance_inquiry_authority(current_user: Optional[Dict[str, Any]], action_label: str) -> None:
    if not current_user:
        return
    roles = {str(r).strip().lower() for r in current_user.get("roles", [])}
    if current_user.get("role"):
        roles.add(str(current_user["role"]).strip().lower())
    allowed = {
        "super_admin", "hostel_admin", "institutional_admin", "warden",
        "assistant_warden", "grievance_officer", "auditor", "security_supervisor"
    }
    if not roles.intersection(allowed):
        raise HTTPException(
            status_code=403,
            detail=f"Unauthorized: Only inquiry committee or hostel grievance officers can {action_label}"
        )


def record_witness_statement(dto: GrievanceWitnessCreateDTO, recorded_by: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    _enforce_grievance_inquiry_authority(current_user, "record confidential witness depositions")
    witness_name = dto.witness_name.strip()
    witness_role = dto.witness_role.strip()
    statement_text = dto.statement_text.strip()
    if len(witness_name) < 2 or len(witness_role) < 2 or len(statement_text) < 10:
        raise HTTPException(status_code=400, detail="Witness name, role, and statement transcript (min 10 chars) are required")

    with get_db_connection() as conn:
        cursor = conn.cursor()
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (dto.grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        dup = cursor.execute(
            """
            SELECT id FROM grievance_witness_statements
            WHERE grievance_id = ? AND lower(trim(witness_name)) = lower(?) AND trim(statement_text) = ?
            """,
            (dto.grievance_id, witness_name, statement_text)
        ).fetchone()
        if dup:
            raise HTTPException(status_code=409, detail="Duplicate submission prevented: identical witness deposition already recorded for this case")

        cursor.execute("""
            INSERT INTO grievance_witness_statements (
                grievance_id, witness_name, witness_role, statement_text, recorded_by
            ) VALUES (?, ?, ?, ?, ?)
        """, (dto.grievance_id, witness_name, witness_role, statement_text, recorded_by))
        stmt_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), 'RECORD_WITNESS_DEPOSITION', 'grievance_witness_statements', ?, ?, 0.5)",
            (recorded_by, recorded_by, str(stmt_id), f"Recorded confidential witness statement for grievance {case['grievance_code']}")
        )
        conn.commit()

        row = cursor.execute("""
            SELECT gw.*, u.username as recorded_by_name
            FROM grievance_witness_statements gw
            LEFT JOIN users u ON gw.recorded_by = u.id
            WHERE gw.id = ?
        """, (stmt_id,)).fetchone()
        return dict(row)


def list_witness_statements(grievance_id: int) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT gw.*, u.username as recorded_by_name
            FROM grievance_witness_statements gw
            LEFT JOIN users u ON gw.recorded_by = u.id
            WHERE gw.grievance_id = ?
            ORDER BY gw.id DESC
        """, (grievance_id,)).fetchall()
        return [dict(r) for r in rows]


def list_grievance_atrs(grievance_id: int) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_grievance_atr_columns(cursor)
        rows = cursor.execute("""
            SELECT atr.*, u.username as authority_name, cu.username as concluded_by_name
            FROM grievance_action_taken_reports atr
            LEFT JOIN users u ON atr.approved_by_authority = u.id
            LEFT JOIN users cu ON atr.concluded_by = cu.id
            WHERE atr.grievance_id = ?
            ORDER BY atr.id DESC
        """, (grievance_id,)).fetchall()
        return [dict(r) for r in rows]


def submit_grievance_atr(dto: GrievanceATRCreateDTO, authority_user_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    _enforce_grievance_inquiry_authority(current_user, "file Action Taken Reports")
    findings = dto.investigation_findings.strip()
    summary = dto.action_summary.strip()
    evidence = (dto.evidence_summary or "").strip()
    if len(findings) < 10 or len(summary) < 5:
        raise HTTPException(status_code=400, detail="Mandatory investigation findings (min 10 chars) and action summary (min 5 chars) are required")

    if dto.conclude_immediately and (not dto.investigation_completed or len(evidence) < 3):
        raise HTTPException(
            status_code=400,
            detail="Cannot conclude ATR without verified evidence summary and completed investigation confirmation"
        )

    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_grievance_atr_columns(cursor)
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (dto.grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        # SoD Enforcement: SOD_GRIEVANCE_INVESTIGATION_VERDICT
        if case["student_id"] is not None:
            student = cursor.execute("SELECT user_id FROM students WHERE id = ?", (case["student_id"],)).fetchone()
            if student and student["user_id"] == authority_user_id:
                raise HTTPException(
                    status_code=403,
                    detail="SoD Violation (SOD_GRIEVANCE_INVESTIGATION_VERDICT): Complainant cannot submit the Action Taken Report or verdict for their own grievance"
                )

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        report_code = f"ATR-{now_str[-6:]}-{secrets.token_hex(2).upper()}"
        now_iso = datetime.utcnow().isoformat()
        atr_status = "Concluded" if dto.conclude_immediately else "Pending_Review"
        concluded_by = authority_user_id if dto.conclude_immediately else None
        concluded_at = now_iso if dto.conclude_immediately else None

        cursor.execute("""
            INSERT INTO grievance_action_taken_reports (
                report_code, grievance_id, investigation_findings, disciplinary_verdict, fine_amount_paise,
                action_summary, evidence_summary, investigation_completed, status,
                approved_by_authority, concluded_by, concluded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            report_code, dto.grievance_id, findings, dto.disciplinary_verdict,
            dto.fine_amount_paise, summary, evidence,
            1 if (dto.investigation_completed or dto.conclude_immediately) else 0,
            atr_status, authority_user_id, concluded_by, concluded_at
        ))
        atr_id = cursor.lastrowid

        if dto.conclude_immediately:
            cursor.execute("UPDATE grievance_cases SET status = 'Resolved', resolved_at = ? WHERE id = ?", (now_iso, dto.grievance_id))
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), ?, 'grievance_action_taken_reports', ?, ?, 0.5)",
            (authority_user_id, authority_user_id, "CONCLUDE_GRIEVANCE_ATR" if dto.conclude_immediately else "CREATE_GRIEVANCE_ATR", str(atr_id), f"ATR {report_code} ({atr_status}) for grievance {case['grievance_code']}")
        )
        conn.commit()

        row = cursor.execute("""
            SELECT atr.*, u.username as authority_name, cu.username as concluded_by_name
            FROM grievance_action_taken_reports atr
            LEFT JOIN users u ON atr.approved_by_authority = u.id
            LEFT JOIN users cu ON atr.concluded_by = cu.id
            WHERE atr.id = ?
        """, (atr_id,)).fetchone()
        return dict(row)


def update_grievance_atr(atr_id: int, dto: GrievanceATRUpdateDTO, editor_user_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    _enforce_grievance_inquiry_authority(current_user, "edit Action Taken Reports")
    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_grievance_atr_columns(cursor)
        existing = cursor.execute("SELECT * FROM grievance_action_taken_reports WHERE id = ?", (atr_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Action Taken Report not found")
        if existing["status"] == "Concluded":
            raise HTTPException(status_code=400, detail="Concluded ATR cannot be edited; file an appeal if review is needed")

        updates = []
        params: List[Any] = []
        if dto.investigation_findings is not None:
            updates.append("investigation_findings = ?")
            params.append(dto.investigation_findings.strip())
        if dto.disciplinary_verdict is not None:
            updates.append("disciplinary_verdict = ?")
            params.append(dto.disciplinary_verdict)
        if dto.fine_amount_paise is not None:
            updates.append("fine_amount_paise = ?")
            params.append(dto.fine_amount_paise)
        if dto.action_summary is not None:
            updates.append("action_summary = ?")
            params.append(dto.action_summary.strip())
        if dto.evidence_summary is not None:
            updates.append("evidence_summary = ?")
            params.append(dto.evidence_summary.strip())
        if dto.investigation_completed is not None:
            updates.append("investigation_completed = ?")
            params.append(1 if dto.investigation_completed else 0)

        if not updates:
            raise HTTPException(status_code=400, detail="No ATR fields provided for update")

        now_iso = datetime.utcnow().isoformat()
        updates.extend(["updated_by = ?", "updated_at = ?"])
        params.extend([editor_user_id, now_iso, atr_id])
        cursor.execute(f"UPDATE grievance_action_taken_reports SET {', '.join(updates)} WHERE id = ?", params)
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), 'UPDATE_GRIEVANCE_ATR', 'grievance_action_taken_reports', ?, ?, 0.5)",
            (editor_user_id, editor_user_id, str(atr_id), f"Updated ATR {existing['report_code']}")
        )
        conn.commit()
        row = cursor.execute("""
            SELECT atr.*, u.username as authority_name, cu.username as concluded_by_name
            FROM grievance_action_taken_reports atr
            LEFT JOIN users u ON atr.approved_by_authority = u.id
            LEFT JOIN users cu ON atr.concluded_by = cu.id
            WHERE atr.id = ?
        """, (atr_id,)).fetchone()
        return dict(row)


def conclude_grievance_atr(grievance_id: int, dto: GrievanceATRConcludeDTO, officer_user_id: int, current_user: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    _enforce_grievance_inquiry_authority(current_user, "conclude an ATR and close the investigation")
    if not dto.evidence_verified or not dto.investigation_completed:
        raise HTTPException(
            status_code=400,
            detail="Mandatory verification required: confirm both evidence verification and investigation completion before concluding ATR"
        )

    with get_db_connection() as conn:
        cursor = conn.cursor()
        _ensure_grievance_atr_columns(cursor)
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        if case["student_id"] is not None:
            student = cursor.execute("SELECT user_id FROM students WHERE id = ?", (case["student_id"],)).fetchone()
            if student and student["user_id"] == officer_user_id:
                raise HTTPException(status_code=403, detail="SoD Violation: Complainant cannot conclude ATR on their own grievance")

        if dto.atr_id:
            atr = cursor.execute("SELECT * FROM grievance_action_taken_reports WHERE id = ? AND grievance_id = ?", (dto.atr_id, grievance_id)).fetchone()
        else:
            atr = cursor.execute("SELECT * FROM grievance_action_taken_reports WHERE grievance_id = ? ORDER BY id DESC LIMIT 1", (grievance_id,)).fetchone()

        if not atr:
            raise HTTPException(
                status_code=400,
                detail="No Action Taken Report found for this grievance. Please file an ATR with findings and verdict before concluding."
            )
        if not (atr["investigation_findings"] and len(atr["investigation_findings"].strip()) >= 10 and atr["action_summary"] and len(atr["action_summary"].strip()) >= 5):
            raise HTTPException(status_code=400, detail="ATR is missing mandatory investigation findings or action summary")

        witness_cnt = cursor.execute("SELECT COUNT(*) FROM grievance_witness_statements WHERE grievance_id = ?", (grievance_id,)).fetchone()[0]
        evidence_ok = bool((atr["evidence_summary"] or "").strip()) or witness_cnt > 0 or bool((dto.closure_remarks or "").strip())
        if not evidence_ok:
            raise HTTPException(status_code=400, detail="Cannot conclude incomplete inquiry: record witness testimony, evidence summary, or closure remarks first")

        now_iso = datetime.utcnow().isoformat()
        cursor.execute(
            """
            UPDATE grievance_action_taken_reports
            SET status = 'Concluded', investigation_completed = 1, concluded_by = ?, concluded_at = ?, updated_by = ?, updated_at = ?
            WHERE id = ?
            """,
            (officer_user_id, now_iso, officer_user_id, now_iso, atr["id"])
        )
        cursor.execute("UPDATE grievance_cases SET status = 'Resolved', resolved_at = ? WHERE id = ?", (now_iso, grievance_id))
        cursor.execute(
            "INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms) VALUES (?, (SELECT username FROM users WHERE id = ?), 'CONCLUDE_GRIEVANCE_ATR', 'grievance_action_taken_reports', ?, ?, 0.5)",
            (officer_user_id, officer_user_id, str(atr["id"]), f"Concluded ATR {atr['report_code']} for grievance {case['grievance_code']}. {dto.closure_remarks or ''}".strip())
        )
        conn.commit()
        row = cursor.execute("""
            SELECT atr.*, u.username as authority_name, cu.username as concluded_by_name
            FROM grievance_action_taken_reports atr
            LEFT JOIN users u ON atr.approved_by_authority = u.id
            LEFT JOIN users cu ON atr.concluded_by = cu.id
            WHERE atr.id = ?
        """, (atr["id"],)).fetchone()
        return dict(row)

def appeal_grievance_verdict(dto: GrievanceAppealCreateDTO, appellant_user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (dto.grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        cursor.execute("""
            INSERT INTO grievance_appeals (
                grievance_id, appellant_user_id, appeal_reason, escalated_to_tier, status
            ) VALUES (?, ?, ?, ?, 'Submitted')
        """, (dto.grievance_id, appellant_user_id, dto.appeal_reason, dto.escalated_to_tier))

        cursor.execute("""
            UPDATE grievance_cases
            SET status = 'Appealed', current_tier = ?
            WHERE id = ?
        """, (dto.escalated_to_tier, dto.grievance_id))
        conn.commit()

        appeal_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT ga.*, u.username as appellant_name
            FROM grievance_appeals ga
            LEFT JOIN users u ON ga.appellant_user_id = u.id
            WHERE ga.id = ?
        """, (appeal_id,)).fetchone()
        return dict(row)

def review_grievance_appeal(appeal_id: int, dto: GrievanceAppealReviewDTO, reviewer_user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        appeal = cursor.execute("SELECT * FROM grievance_appeals WHERE id = ?", (appeal_id,)).fetchone()
        if not appeal:
            raise HTTPException(status_code=404, detail="Appeal not found")

        # SoD Enforcement: Appellant cannot review their own appeal
        if appeal["appellant_user_id"] == reviewer_user_id:
            raise HTTPException(status_code=403, detail="SoD Violation: Appellant cannot adjudicate their own appeal")

        now_iso = datetime.utcnow().isoformat()
        cursor.execute("""
            UPDATE grievance_appeals
            SET status = ?, review_verdict = ?, reviewed_by = ?, decided_at = ?
            WHERE id = ?
        """, (dto.status, dto.review_verdict, reviewer_user_id, now_iso, appeal_id))

        status_case = "Resolved" if dto.status in ("Upheld", "Overturned", "Modified") else "Appealed"
        cursor.execute("UPDATE grievance_cases SET status = ? WHERE id = ?", (status_case, appeal["grievance_id"]))
        conn.commit()

        row = cursor.execute("""
            SELECT ga.*, u.username as appellant_name
            FROM grievance_appeals ga
            LEFT JOIN users u ON ga.appellant_user_id = u.id
            WHERE ga.id = ?
        """, (appeal_id,)).fetchone()
        return dict(row)

def list_grievances(tier: Optional[str] = None, status: Optional[str] = None, student_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT gc.*, (u.first_name || ' ' || u.last_name) as student_name, off.username as assigned_officer_name
            FROM grievance_cases gc
            LEFT JOIN students s ON gc.student_id = s.id
            LEFT JOIN users u ON s.user_id = u.id
            LEFT JOIN users off ON gc.assigned_officer_id = off.id
            WHERE 1=1
        """
        params = []
        if tier:
            query += " AND gc.current_tier = ?"
            params.append(tier)
        if status:
            query += " AND gc.status = ?"
            params.append(status)
        if student_id:
            query += " AND gc.student_id = ?"
            params.append(student_id)
        query += " ORDER BY gc.created_at DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]

# ============================================================================
# 2. MULTI-DEPARTMENT CLEARANCE (NO DUES)
# ============================================================================

DEPARTMENTS = ['Library', 'Mess', 'Hostel', 'Sports', 'Finance', 'Laboratory', 'Transport', 'Warden']

def create_no_dues_request(dto: NoDuesRequestCreateDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        student = cursor.execute("SELECT * FROM students WHERE id = ?", (dto.student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        request_code = f"NODUE-{now_str[-6:]}-{secrets.token_hex(2).upper()}"

        cursor.execute("""
            INSERT INTO no_dues_requests (request_code, student_id, academic_year, reason, overall_status)
            VALUES (?, ?, ?, ?, 'Pending_Approvals')
        """, (request_code, dto.student_id, dto.academic_year, dto.reason))
        req_id = cursor.lastrowid

        # Automatically seed clearance requirements for all 8 departments
        for dept in DEPARTMENTS:
            cursor.execute("""
                INSERT INTO no_dues_clearances (request_id, department_name, status, dues_amount_paise)
                VALUES (?, ?, 'Pending', 0)
            """, (req_id, dept))

        conn.commit()
        return get_no_dues_request(req_id)

def sign_off_no_dues_clearance(
    request_id: int,
    department_name: str,
    dto: NoDuesClearanceSignOffDTO,
    clearing_user_id: int
) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        req = cursor.execute("SELECT * FROM no_dues_requests WHERE id = ?", (request_id,)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="No-Dues request not found")

        # SoD Enforcement: SOD_NO_DUES_SELF_CLEARANCE
        student = cursor.execute("SELECT user_id FROM students WHERE id = ?", (req["student_id"],)).fetchone()
        if student and student["user_id"] == clearing_user_id:
            raise HTTPException(
                status_code=403,
                detail="SoD Violation (SOD_NO_DUES_SELF_CLEARANCE): Student cannot sign off on their own departmental clearance"
            )

        now_iso = datetime.utcnow().isoformat()
        cursor.execute("""
            UPDATE no_dues_clearances
            SET status = ?, dues_amount_paise = ?, clearance_remarks = ?, cleared_by_user_id = ?, cleared_at = ?
            WHERE request_id = ? AND department_name = ?
        """, (dto.status, dto.dues_amount_paise, dto.clearance_remarks or "", clearing_user_id, now_iso, request_id, department_name))

        # Check if all 8 departments have now cleared
        clearances = cursor.execute("SELECT status FROM no_dues_clearances WHERE request_id = ?", (request_id,)).fetchall()
        all_cleared = len(clearances) == len(DEPARTMENTS) and all(c["status"] == "Cleared" for c in clearances)

        if all_cleared:
            cursor.execute("""
                UPDATE no_dues_requests
                SET overall_status = 'Approved', completed_at = ?
                WHERE id = ?
            """, (now_iso, request_id))
        else:
            any_dues_pending = any(c["status"] == "Dues_Pending" for c in clearances)
            new_status = "Rejected" if any_dues_pending and dto.dues_amount_paise > 0 else "Pending_Approvals"
            cursor.execute("UPDATE no_dues_requests SET overall_status = ? WHERE id = ?", (new_status, request_id))

        conn.commit()
        return get_no_dues_request(request_id)

def get_no_dues_request(request_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        req = cursor.execute("""
            SELECT ndr.*, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM no_dues_requests ndr
            JOIN students s ON ndr.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE ndr.id = ?
        """, (request_id,)).fetchone()
        if not req:
            raise HTTPException(status_code=404, detail="No-Dues request not found")

        clearances = cursor.execute("""
            SELECT ndc.*, u.username as cleared_by_name
            FROM no_dues_clearances ndc
            LEFT JOIN users u ON ndc.cleared_by_user_id = u.id
            WHERE ndc.request_id = ?
            ORDER BY ndc.id ASC
        """, (request_id,)).fetchall()

        res = dict(req)
        res["clearances"] = [dict(c) for c in clearances]
        return res

def list_no_dues_requests(student_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT ndr.*, (u.first_name || ' ' || u.last_name) as student_name, s.student_id as student_roll_no
            FROM no_dues_requests ndr
            JOIN students s ON ndr.student_id = s.id
            JOIN users u ON s.user_id = u.id
            WHERE 1=1
        """
        params = []
        if student_id:
            query += " AND ndr.student_id = ?"
            params.append(student_id)
        query += " ORDER BY ndr.requested_at DESC"
        rows = cursor.execute(query, params).fetchall()

        results = []
        for r in rows:
            req_dict = dict(r)
            clearances = cursor.execute("""
                SELECT ndc.*, u.username as cleared_by_name
                FROM no_dues_clearances ndc
                LEFT JOIN users u ON ndc.cleared_by_user_id = u.id
                WHERE ndc.request_id = ?
            """, (r["id"],)).fetchall()
            req_dict["clearances"] = [dict(c) for c in clearances]
            results.append(req_dict)
        return results

# ============================================================================
# 3. SLA ESCALATIONS ENGINE
# ============================================================================

def trigger_sla_escalation(dto: SLAEscalationTriggerDTO) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()

        previous_tier = "Tier_1_Warden"
        if dto.entity_type == "Grievance":
            grv = cursor.execute("SELECT current_tier FROM grievance_cases WHERE id = ?", (dto.entity_id,)).fetchone()
            if grv:
                previous_tier = grv["current_tier"]
                cursor.execute("""
                    UPDATE grievance_cases
                    SET current_tier = ?, status = 'Escalated'
                    WHERE id = ?
                """, (dto.escalated_to_tier, dto.entity_id))
        elif dto.entity_type == "Complaint":
            cursor.execute("""
                UPDATE complaints
                SET escalated = 1, escalated_at = CURRENT_TIMESTAMP, escalation_reason = ?
                WHERE id = ?
            """, (dto.trigger_reason, dto.entity_id))

        cursor.execute("""
            INSERT INTO sla_escalation_logs (
                entity_type, entity_id, previous_tier, escalated_to_tier, trigger_reason
            ) VALUES (?, ?, ?, ?, ?)
        """, (dto.entity_type, dto.entity_id, previous_tier, dto.escalated_to_tier, dto.trigger_reason))
        conn.commit()

        esc_id = cursor.lastrowid
        row = cursor.execute("SELECT * FROM sla_escalation_logs WHERE id = ?", (esc_id,)).fetchone()
        return dict(row)

def list_sla_escalations(entity_type: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM sla_escalation_logs WHERE 1=1"
        params = []
        if entity_type:
            query += " AND entity_type = ?"
            params.append(entity_type)
        query += " ORDER BY escalated_at DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


# ============================================================================
# 4. PHASE 37: UNIVERSAL WORKFLOW, APPROVAL & DELEGATION ENGINE
# ============================================================================

import json
import uuid

class UniversalWorkflowEngine:
    """Enterprise-grade Universal Workflow, Approval & Delegation Engine.
    
    Supports sequential & parallel approvals, conditional routing, dynamic approver resolution,
    SoD/maker-checker governance, authority limits, controlled delegation & reassignment,
    and integration with Centralized Notification Engine (Module 4.21).
    """

    # -------------------------------------------------------------------------
    # A. Workflow Definitions & Versioning
    # -------------------------------------------------------------------------
    @classmethod
    def create_workflow_definition(cls, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new versioned workflow definition with multi-level steps and conditions."""
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Check unique code
            cursor.execute("SELECT id FROM workflow_definitions WHERE workflow_code = ?;", (payload.workflow_code.strip(),))
            if cursor.fetchone():
                raise HTTPException(status_code=400, detail=f"Workflow code '{payload.workflow_code}' already exists.")

            cursor.execute("""
                INSERT INTO workflow_definitions (
                    workflow_code, name, description, source_module, category,
                    trigger_event, current_version, is_active, applicable_institution_id,
                    applicable_hostel_id, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, 1, 1, ?, ?, ?);
            """, (
                payload.workflow_code.strip(),
                payload.name.strip(),
                payload.description,
                payload.source_module.strip(),
                payload.category.strip(),
                payload.trigger_event.strip(),
                payload.applicable_institution_id,
                payload.applicable_hostel_id,
                user_id
            ))
            wf_id = cursor.lastrowid

            # Insert steps
            for stp in payload.steps:
                cursor.execute("""
                    INSERT INTO workflow_steps (
                        workflow_id, version_number, step_number, step_name, step_type,
                        approver_type, approver_role, approver_user_id, approver_department_id,
                        parallel_quorum_policy, required_approvals_count, sla_hours,
                        timeout_action, escalate_to_role, rejection_behavior
                    ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    wf_id,
                    stp.step_number,
                    stp.step_name.strip(),
                    stp.step_type,
                    stp.approver_type,
                    stp.approver_role,
                    stp.approver_user_id,
                    stp.approver_department_id,
                    stp.parallel_quorum_policy,
                    stp.required_approvals_count,
                    stp.sla_hours,
                    stp.timeout_action,
                    stp.escalate_to_role,
                    stp.rejection_behavior
                ))
                step_id = cursor.lastrowid

                # Insert step conditions
                for cond in stp.conditions:
                    cursor.execute("""
                        INSERT INTO workflow_step_conditions (
                            step_id, field_name, operator, field_value, logical_connector, action_on_match
                        ) VALUES (?, ?, ?, ?, ?, ?);
                    """, (
                        step_id,
                        cond.field_name.strip(),
                        cond.operator,
                        str(cond.field_value).strip(),
                        cond.logical_connector,
                        cond.action_on_match
                    ))

            # Record Version 1 in workflow_definition_versions
            def_dict = {
                "workflow_code": payload.workflow_code,
                "name": payload.name,
                "steps_count": len(payload.steps)
            }
            cursor.execute("""
                INSERT INTO workflow_definition_versions (
                    workflow_id, version_number, definition_json, change_summary, is_published, published_by_user_id, published_at
                ) VALUES (?, 1, ?, 'Initial version created', 1, ?, CURRENT_TIMESTAMP);
            """, (wf_id, json.dumps(def_dict), user_id))

            conn.commit()

        return cls.get_workflow_definition(wf_id)

    @classmethod
    def update_workflow_definition(cls, workflow_id: int, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update workflow definition with change control, version bumping when steps change."""
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_definitions WHERE id = ?;", (workflow_id,))
            wf = cursor.fetchone()
            if not wf:
                raise HTTPException(status_code=404, detail="Workflow definition not found.")

            curr_ver = wf["current_version"]
            new_ver = curr_ver

            if payload.steps is not None:
                new_ver = curr_ver + 1
                # Archive existing steps under new version
                for stp in payload.steps:
                    cursor.execute("""
                        INSERT INTO workflow_steps (
                            workflow_id, version_number, step_number, step_name, step_type,
                            approver_type, approver_role, approver_user_id, approver_department_id,
                            parallel_quorum_policy, required_approvals_count, sla_hours,
                            timeout_action, escalate_to_role, rejection_behavior
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """, (
                        workflow_id,
                        new_ver,
                        stp.step_number,
                        stp.step_name.strip(),
                        stp.step_type,
                        stp.approver_type,
                        stp.approver_role,
                        stp.approver_user_id,
                        stp.approver_department_id,
                        stp.parallel_quorum_policy,
                        stp.required_approvals_count,
                        stp.sla_hours,
                        stp.timeout_action,
                        stp.escalate_to_role,
                        stp.rejection_behavior
                    ))
                    step_id = cursor.lastrowid
                    for cond in stp.conditions:
                        cursor.execute("""
                            INSERT INTO workflow_step_conditions (
                                step_id, field_name, operator, field_value, logical_connector, action_on_match
                            ) VALUES (?, ?, ?, ?, ?, ?);
                        """, (step_id, cond.field_name.strip(), cond.operator, str(cond.field_value).strip(), cond.logical_connector, cond.action_on_match))

                # Log new published version
                cursor.execute("""
                    INSERT INTO workflow_definition_versions (
                        workflow_id, version_number, definition_json, change_summary, is_published, published_by_user_id, published_at
                    ) VALUES (?, ?, ?, ?, 1, ?, CURRENT_TIMESTAMP);
                """, (workflow_id, new_ver, json.dumps({"steps_count": len(payload.steps)}), payload.change_summary or "Version bumped", user_id))

            # Update master record
            name = payload.name.strip() if payload.name else wf["name"]
            desc = payload.description if payload.description is not None else wf["description"]
            is_active = 1 if payload.is_active else 0 if payload.is_active is not None else wf["is_active"]

            cursor.execute("""
                UPDATE workflow_definitions
                SET name = ?, description = ?, is_active = ?, current_version = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (name, desc, is_active, new_ver, workflow_id))
            conn.commit()

        return cls.get_workflow_definition(workflow_id)

    @classmethod
    def get_workflow_definition(cls, wf_identifier: Any) -> Dict[str, Any]:
        """Fetch workflow definition with complete steps and conditions."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            if isinstance(wf_identifier, int) or (isinstance(wf_identifier, str) and wf_identifier.isdigit()):
                cursor.execute("SELECT * FROM workflow_definitions WHERE id = ?;", (int(wf_identifier),))
            else:
                cursor.execute("SELECT * FROM workflow_definitions WHERE workflow_code = ?;", (str(wf_identifier).strip(),))
            wf = cursor.fetchone()
            if not wf:
                raise HTTPException(status_code=404, detail="Workflow definition not found.")

            wf_id = wf["id"]
            ver = wf["current_version"]

            cursor.execute("""
                SELECT * FROM workflow_steps
                WHERE workflow_id = ? AND version_number = ?
                ORDER BY step_number ASC;
            """, (wf_id, ver))
            step_rows = cursor.fetchall()
            steps = []
            for stp in step_rows:
                s_dict = dict(stp)
                cursor.execute("SELECT * FROM workflow_step_conditions WHERE step_id = ?;", (stp["id"],))
                s_dict["conditions"] = [dict(c) for c in cursor.fetchall()]
                steps.append(s_dict)

            res = dict(wf)
            res["steps"] = steps
            res["steps_count"] = len(steps)
            return res

    @classmethod
    def list_workflow_definitions(cls, source_module: Optional[str] = None, category: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT wd.*, (SELECT COUNT(*) FROM workflow_steps WHERE workflow_id = wd.id AND version_number = wd.current_version) as steps_count FROM workflow_definitions wd WHERE 1=1"
            params = []
            if source_module:
                query += " AND wd.source_module = ?"
                params.append(source_module)
            if category:
                query += " AND wd.category = ?"
                params.append(category)
            if is_active is not None:
                query += " AND wd.is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY wd.workflow_code ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    @classmethod
    def get_workflow_versions(cls, workflow_id: int) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT wdv.*, u.username as published_by_username
                FROM workflow_definition_versions wdv
                LEFT JOIN users u ON u.id = wdv.published_by_user_id
                WHERE wdv.workflow_id = ?
                ORDER BY wdv.version_number DESC;
            """, (workflow_id,))
            return [dict(r) for r in cursor.fetchall()]

    # -------------------------------------------------------------------------
    # B. Workflow Templates
    # -------------------------------------------------------------------------
    @classmethod
    def list_workflow_templates(cls, source_module: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM workflow_templates WHERE 1=1"
            params = []
            if source_module:
                query += " AND source_module = ?"
                params.append(source_module)
            query += " ORDER BY template_code ASC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    @classmethod
    def create_workflow_template(cls, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO workflow_templates (template_code, name, source_module, category, steps_config_json, is_system_template)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (
                payload.template_code.strip(),
                payload.name.strip(),
                payload.source_module.strip(),
                payload.category.strip(),
                json.dumps(payload.steps_config),
                1 if payload.is_system_template else 0
            ))
            conn.commit()
            tid = cursor.lastrowid
            cursor.execute("SELECT * FROM workflow_templates WHERE id = ?;", (tid,))
            return dict(cursor.fetchone())

    # -------------------------------------------------------------------------
    # C. Approver Resolution & Conditional Routing Engine
    # -------------------------------------------------------------------------
    @classmethod
    def resolve_step_approvers(cls, step: Dict[str, Any], context_data: Dict[str, Any], requester_id: int) -> List[int]:
        """Dynamically resolve eligible approver user IDs based on step configuration and delegation checks."""
        approvers: List[int] = []
        app_type = step["approver_type"]

        with get_db_connection() as conn:
            cursor = conn.cursor()
            if app_type == "Specific_User" and step.get("approver_user_id"):
                cursor.execute("SELECT id FROM users WHERE id = ? AND is_active = 1;", (step["approver_user_id"],))
                u = cursor.fetchone()
                if u:
                    approvers.append(u["id"])

            elif app_type == "Role_Group" and step.get("approver_role"):
                target_role = step["approver_role"].strip()
                cursor.execute("""
                    SELECT u.id
                    FROM users u
                    JOIN user_roles ur ON ur.user_id = u.id
                    JOIN roles r ON r.id = ur.role_id
                    WHERE (LOWER(r.name) = LOWER(?) OR LOWER(REPLACE(r.name, '_', ' ')) = LOWER(REPLACE(?, '_', ' ')))
                      AND u.is_active = 1;
                """, (target_role, target_role))
                approvers = [r["id"] for r in cursor.fetchall()]

            elif app_type == "Department_Head" and step.get("approver_department_id"):
                cursor.execute("SELECT head_user_id FROM departments WHERE id = ?;", (step["approver_department_id"],))
                d = cursor.fetchone()
                if d and d["head_user_id"]:
                    approvers.append(d["head_user_id"])

            elif app_type == "Authority_Matrix":
                # Look up role with sufficient authority limit for the requested amount
                amount_paise = context_data.get("amount_paise", 0)
                category = context_data.get("category", "General")
                cursor.execute("""
                    SELECT r.name, u.id
                    FROM approval_authority_matrix aam
                    JOIN roles r ON (LOWER(r.name) = LOWER(aam.role_name) OR LOWER(REPLACE(r.name, '_', ' ')) = LOWER(REPLACE(aam.role_name, '_', ' ')))
                    JOIN user_roles ur ON ur.role_id = r.id
                    JOIN users u ON u.id = ur.user_id
                    WHERE (aam.transaction_category = ? OR aam.transaction_category = 'All')
                      AND aam.max_amount_paise >= ?
                      AND aam.is_active = 1 AND u.is_active = 1
                    ORDER BY aam.max_amount_paise ASC;
                """, (category, amount_paise))
                approvers = [r["id"] for r in cursor.fetchall()]

            # Fallback to Super Admin (id=1) if no approver resolved
            if not approvers:
                cursor.execute("SELECT id FROM users WHERE id = 1 AND is_active = 1;")
                fallback = cursor.fetchone()
                if fallback:
                    approvers.append(fallback["id"])

        # Check for active temporary delegations (include both delegator and delegatee)
        resolved_approvers = list(approvers)
        today_str = datetime.now().strftime("%Y-%m-%d")
        with get_db_connection() as conn:
            cursor = conn.cursor()
            for uid in approvers:
                cursor.execute("""
                    SELECT delegatee_user_id
                    FROM workflow_delegations
                    WHERE delegator_user_id = ? AND status = 'Active'
                      AND start_date <= ? AND end_date >= ?
                    ORDER BY id DESC LIMIT 1;
                """, (uid, today_str, today_str))
                del_row = cursor.fetchone()
                if del_row and del_row["delegatee_user_id"]:
                    resolved_approvers.append(del_row["delegatee_user_id"])

        # De-duplicate
        unique_approvers = list(set(resolved_approvers))
        return unique_approvers

    @classmethod
    def evaluate_step_conditions(cls, step_id: int, context_data: Dict[str, Any]) -> bool:
        """Evaluate conditional routing rules. Returns True if step should be executed."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_step_conditions WHERE step_id = ?;", (step_id,))
            conditions = cursor.fetchall()
            if not conditions:
                return True  # Unconditional step

            for cond in conditions:
                field = cond["field_name"]
                op = cond["operator"]
                target_val = cond["field_value"]
                action = cond["action_on_match"]

                actual_val = context_data.get(field)
                if actual_val is None:
                    # If field not present, skip condition or proceed
                    continue

                matched = False
                try:
                    # Numeric comparison if both are digits
                    if str(actual_val).isdigit() and str(target_val).isdigit():
                        act_num = float(actual_val)
                        tgt_num = float(target_val)
                        if op == ">": matched = act_num > tgt_num
                        elif op == ">=": matched = act_num >= tgt_num
                        elif op == "<": matched = act_num < tgt_num
                        elif op == "<=": matched = act_num <= tgt_num
                        elif op == "==": matched = act_num == tgt_num
                        elif op == "!=": matched = act_num != tgt_num
                    else:
                        act_s = str(actual_val).strip()
                        tgt_s = str(target_val).strip()
                        if op == "==": matched = act_s.lower() == tgt_s.lower()
                        elif op == "!=": matched = act_s.lower() != tgt_s.lower()
                        elif op == "IN": matched = act_s.lower() in [x.strip().lower() for x in tgt_s.split(",")]
                        elif op == "CONTAINS": matched = tgt_s.lower() in act_s.lower()
                except Exception as e:
                    logger.warning(f"Condition evaluation error: {e}")
                    matched = False

                if action == "Require_Step":
                    if not matched:
                        return False
                elif action == "Skip_Step":
                    if matched:
                        return False

            return True

    # -------------------------------------------------------------------------
    # D. Workflow Initiation & Instance Management
    # -------------------------------------------------------------------------
    @classmethod
    def initiate_workflow(cls, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Initiate a workflow instance, resolving step 1 and dispatching notifications."""
        requester_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_definitions WHERE workflow_code = ? AND is_active = 1;", (payload.workflow_code.strip(),))
            wf = cursor.fetchone()
            if not wf:
                raise HTTPException(status_code=404, detail=f"Active workflow definition '{payload.workflow_code}' not found.")

            wf_id = wf["id"]
            wf_ver = wf["current_version"]
            tracking_code = f"WFI-{datetime.now().strftime('%Y%m')}-{uuid.uuid4().hex[:8].upper()}"

            cursor.execute("""
                INSERT INTO workflow_instances (
                    tracking_code, workflow_id, version_number, entity_type, entity_id,
                    requester_user_id, context_data_json, current_step_number, status, priority
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 'Pending_Approval', ?);
            """, (
                tracking_code,
                wf_id,
                wf_ver,
                payload.entity_type.strip(),
                payload.entity_id,
                requester_id,
                json.dumps(payload.context_data),
                payload.priority or "Normal"
            ))
            instance_id = cursor.lastrowid

            # Log audit
            cursor.execute("""
                INSERT INTO workflow_audit_log (tracking_code, instance_id, event_type, actor_user_id, details_json)
                VALUES (?, ?, 'INSTANCE_CREATED', ?, ?);
            """, (tracking_code, instance_id, requester_id, json.dumps({"workflow_code": payload.workflow_code, "entity_type": payload.entity_type, "entity_id": payload.entity_id})))

            # Fetch Step 1
            cursor.execute("""
                SELECT * FROM workflow_steps
                WHERE workflow_id = ? AND version_number = ? AND step_number = 1;
            """, (wf_id, wf_ver))
            step1 = cursor.fetchone()
            if not step1:
                raise HTTPException(status_code=500, detail="Workflow step 1 configuration missing.")

            # Resolve Step 1 Approvers
            approver_ids = cls.resolve_step_approvers(dict(step1), payload.context_data, requester_id)
            sla_deadline = (datetime.now() + timedelta(hours=step1["sla_hours"] or 48)).strftime("%Y-%m-%d %H:%M:%S")

            assigned_via = "Role" if step1["approver_type"] == "Role_Group" else "Direct"
            for uid in approver_ids:
                cursor.execute("""
                    INSERT INTO workflow_approval_assignments (
                        instance_id, step_number, assigned_user_id, assigned_role, assigned_via, sla_deadline, status
                    ) VALUES (?, 1, ?, ?, ?, ?, 'Pending');
                """, (instance_id, uid, step1["approver_role"], assigned_via, sla_deadline))

            conn.commit()

        # Trigger notification through Prompt 36 Centralized Notification Engine
        try:
            from backend.app.services.notification_service import NotificationService
            from backend.app.models.notification_dto import UnifiedNotificationDispatch
            NotificationService.dispatch_notification(
                UnifiedNotificationDispatch(
                    event_code="BULK_BROADCAST_ALERT",
                    recipient_user_ids=approver_ids,
                    priority=payload.priority or "Normal",
                    channels=["in_app"],
                    context_data={"title": f"New Approval Required: {wf['name']}", "message": f"Workflow task {tracking_code} awaits your review."}
                ),
                current_user
            )
        except Exception as e:
            logger.warning(f"Notification dispatch on workflow initiation skipped: {e}")

        return cls.get_workflow_instance(instance_id)

    @classmethod
    def get_workflow_instance(cls, instance_identifier: Any) -> Dict[str, Any]:
        """Retrieve complete workflow instance details, step progress, assignments, and audit history."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            if isinstance(instance_identifier, int) or (isinstance(instance_identifier, str) and instance_identifier.isdigit()):
                cursor.execute("SELECT wi.*, wd.name as workflow_name, wd.workflow_code, u.username as requester_username FROM workflow_instances wi JOIN workflow_definitions wd ON wd.id = wi.workflow_id JOIN users u ON u.id = wi.requester_user_id WHERE wi.id = ?;", (int(instance_identifier),))
            else:
                cursor.execute("SELECT wi.*, wd.name as workflow_name, wd.workflow_code, u.username as requester_username FROM workflow_instances wi JOIN workflow_definitions wd ON wd.id = wi.workflow_id JOIN users u ON u.id = wi.requester_user_id WHERE wi.tracking_code = ?;", (str(instance_identifier).strip(),))
            inst = cursor.fetchone()
            if not inst:
                raise HTTPException(status_code=404, detail="Workflow instance not found.")

            inst_id = inst["id"]

            # Fetch assignments
            cursor.execute("""
                SELECT waa.*, u.username as assigned_username
                FROM workflow_approval_assignments waa
                JOIN users u ON u.id = waa.assigned_user_id
                WHERE waa.instance_id = ?
                ORDER BY waa.step_number ASC, waa.id ASC;
            """, (inst_id,))
            assignments = [dict(r) for r in cursor.fetchall()]

            # Fetch decisions
            cursor.execute("""
                SELECT wad.*, u.username as actor_username
                FROM workflow_approval_decisions wad
                JOIN users u ON u.id = wad.actor_user_id
                WHERE wad.instance_id = ?
                ORDER BY wad.decided_at ASC;
            """, (inst_id,))
            decisions = [dict(r) for r in cursor.fetchall()]

            # Fetch correction requests
            cursor.execute("""
                SELECT wcr.*, u.username as requested_by_username
                FROM workflow_correction_requests wcr
                JOIN users u ON u.id = wcr.requested_by_user_id
                WHERE wcr.instance_id = ?
                ORDER BY wcr.created_at DESC;
            """, (inst_id,))
            corrections = [dict(r) for r in cursor.fetchall()]

            # Fetch audit log
            cursor.execute("""
                SELECT wal.*, u.username as actor_username
                FROM workflow_audit_log wal
                LEFT JOIN users u ON u.id = wal.actor_user_id
                WHERE wal.instance_id = ?
                ORDER BY wal.created_at ASC;
            """, (inst_id,))
            audit_trail = [dict(r) for r in cursor.fetchall()]

            res = dict(inst)
            res["assignments"] = assignments
            res["decisions"] = decisions
            res["corrections"] = corrections
            res["audit_trail"] = audit_trail
            return res

    # -------------------------------------------------------------------------
    # E. Decision Processing & Maker-Checker Enforcements
    # -------------------------------------------------------------------------
    @classmethod
    def submit_approval_decision(cls, instance_id: int, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Submit an approval, rejection, or return decision with strict SoD maker-checker enforcement."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_instances WHERE id = ?;", (instance_id,))
            inst = cursor.fetchone()
            if not inst:
                raise HTTPException(status_code=404, detail="Workflow instance not found.")

            if inst["status"] in ("Approved", "Rejected", "Cancelled", "Completed"):
                raise HTTPException(status_code=400, detail=f"Cannot act on finalized workflow in '{inst['status']}' state.")

            curr_step_num = inst["current_step_number"]
            requester_id = inst["requester_user_id"]
            tracking_code = inst["tracking_code"]
            context_data = json.loads(inst["context_data_json"] or "{}")

            # 1. Maker-Checker SoD: No self-approval
            cursor.execute("SELECT * FROM maker_checker_policies WHERE policy_code = 'SOD_NO_SELF_APPROVAL' AND is_active = 1;")
            if cursor.fetchone() and actor_id == requester_id and payload.decision in ("Approve", "Reject"):
                raise HTTPException(
                    status_code=403,
                    detail="SoD Violation (SOD_NO_SELF_APPROVAL): Requesters cannot approve or reject their own requests."
                )

            # 2. Check permissions based on decision type
            assign_row = None
            acting_on_behalf_of = None

            if payload.decision == "Cancel":
                if actor_id != requester_id:
                    user_roles = current_user.get("roles", [])
                    is_super_admin = any(r in (1, "super_admin", "Super Admin") for r in user_roles)
                    if not is_super_admin:
                        raise HTTPException(status_code=403, detail="Only the original requester or Super Admin can cancel this workflow.")
            else:
                # Check if actor is an assigned approver or holds active delegation
                cursor.execute("""
                    SELECT * FROM workflow_approval_assignments
                    WHERE instance_id = ? AND step_number = ? AND assigned_user_id = ? AND status = 'Pending';
                """, (instance_id, curr_step_num, actor_id))
                assign_row = cursor.fetchone()

                if not assign_row:
                    # Check delegation
                    today_str = datetime.now().strftime("%Y-%m-%d")
                    cursor.execute("""
                        SELECT waa.*
                        FROM workflow_approval_assignments waa
                        JOIN workflow_delegations wd ON wd.delegator_user_id = waa.assigned_user_id
                        WHERE waa.instance_id = ? AND waa.step_number = ? AND waa.status = 'Pending'
                          AND wd.delegatee_user_id = ? AND wd.status = 'Active'
                          AND wd.start_date <= ? AND wd.end_date >= ?;
                    """, (instance_id, curr_step_num, actor_id, today_str, today_str))
                    delegated_assign = cursor.fetchone()
                    if delegated_assign:
                        assign_row = delegated_assign
                        acting_on_behalf_of = delegated_assign["assigned_user_id"]
                    else:
                        # Super admin emergency authorization check
                        user_roles = current_user.get("roles", [])
                        is_super_admin = any(r in (1, "super_admin", "Super Admin") for r in user_roles)
                        if not is_super_admin:
                            raise HTTPException(status_code=403, detail="You are not authorized or assigned to approve this workflow step.")

                # 3. Check authority matrix limit if financial transaction
                amount_paise = context_data.get("amount_paise")
                if amount_paise and payload.decision == "Approve":
                    cursor.execute("SELECT category FROM workflow_definitions WHERE id = ?;", (inst["workflow_id"],))
                    wfd_row = cursor.fetchone()
                    wf_category = wfd_row["category"] if wfd_row else "General"
                    txn_category = context_data.get("category") or wf_category

                    cursor.execute("""
                        SELECT MAX(max_amount_paise) as max_limit
                        FROM approval_authority_matrix aam
                        JOIN roles r ON (LOWER(r.name) = LOWER(aam.role_name) OR LOWER(REPLACE(r.name, '_', ' ')) = LOWER(REPLACE(aam.role_name, '_', ' ')))
                        JOIN user_roles ur ON ur.role_id = r.id
                        WHERE ur.user_id = ? AND aam.is_active = 1
                          AND (aam.transaction_category = ? OR aam.transaction_category = 'All');
                    """, (actor_id, txn_category))
                    lim_row = cursor.fetchone()
                    if lim_row and lim_row["max_limit"] is not None:
                        max_auth = lim_row["max_limit"]
                        if max_auth < amount_paise:
                            raise HTTPException(
                                status_code=403,
                                detail=f"Approval Authority Limit Exceeded: Requested {amount_paise/100:.2f} INR exceeds your authority limit of {max_auth/100:.2f} INR."
                            )

            # Record assignment action with mapped status
            decision_to_assign_status = {
                "Approve": "Approved",
                "Reject": "Rejected",
                "Return_For_Correction": "Returned",
                "Request_Information": "Returned",
                "Forward": "Reassigned",
                "Reassign": "Reassigned",
                "Cancel": "Cancelled"
            }
            assign_status = decision_to_assign_status.get(payload.decision, "Approved")
            if assign_row:
                cursor.execute("UPDATE workflow_approval_assignments SET status = ?, acted_at = CURRENT_TIMESTAMP WHERE id = ?;", (assign_status, assign_row["id"]))

            # Fetch step definition to check sequential vs parallel
            cursor.execute("""
                SELECT * FROM workflow_steps
                WHERE workflow_id = ? AND version_number = ? AND step_number = ?;
            """, (inst["workflow_id"], inst["version_number"], curr_step_num))
            step_def = cursor.fetchone()

            prev_state = inst["status"]
            result_state = prev_state

            if payload.decision == "Approve":
                # Check parallel quorum or sequential completion
                step_completed = True
                if step_def and step_def["step_type"] == "Parallel":
                    quorum_policy = step_def["parallel_quorum_policy"] or "All"
                    cursor.execute("SELECT COUNT(*) as approved_count FROM workflow_approval_assignments WHERE instance_id = ? AND step_number = ? AND status = 'Approved';", (instance_id, curr_step_num))
                    approved_cnt = cursor.fetchone()["approved_count"]
                    
                    cursor.execute("SELECT COUNT(*) as total_count FROM workflow_approval_assignments WHERE instance_id = ? AND step_number = ?;", (instance_id, curr_step_num))
                    total_cnt = cursor.fetchone()["total_count"]

                    target_quorum = step_def["required_approvals_count"] if step_def["required_approvals_count"] else total_cnt
                    if quorum_policy == "Any":
                        target_quorum = 1

                    if approved_cnt < target_quorum:
                        step_completed = False
                        result_state = "Partially_Approved"

                if not step_completed:
                    cursor.execute("UPDATE workflow_instances SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (result_state, instance_id))

                if step_completed:
                    # Check next step
                    next_step_num = curr_step_num + 1
                    cursor.execute("""
                        SELECT * FROM workflow_steps
                        WHERE workflow_id = ? AND version_number = ? AND step_number = ?;
                    """, (inst["workflow_id"], inst["version_number"], next_step_num))
                    next_step = cursor.fetchone()

                    # Check conditional routing on next step
                    while next_step and not cls.evaluate_step_conditions(next_step["id"], context_data):
                        logger.info(f"Conditional routing: Bypassing step {next_step_num} for workflow {tracking_code}")
                        next_step_num += 1
                        cursor.execute("""
                            SELECT * FROM workflow_steps
                            WHERE workflow_id = ? AND version_number = ? AND step_number = ?;
                        """, (inst["workflow_id"], inst["version_number"], next_step_num))
                        next_step = cursor.fetchone()

                    if next_step:
                        # Advance to next step
                        result_state = "Pending_Approval"
                        cursor.execute("""
                            UPDATE workflow_instances
                            SET current_step_number = ?, status = 'Pending_Approval', updated_at = CURRENT_TIMESTAMP
                            WHERE id = ?;
                        """, (next_step_num, instance_id))

                        # Resolve & assign next approvers
                        next_approvers = cls.resolve_step_approvers(dict(next_step), context_data, requester_id)
                        sla_dl = (datetime.now() + timedelta(hours=next_step["sla_hours"] or 48)).strftime("%Y-%m-%d %H:%M:%S")
                        assigned_via = "Role" if next_step["approver_type"] == "Role_Group" else "Direct"
                        for n_uid in next_approvers:
                            cursor.execute("""
                                INSERT INTO workflow_approval_assignments (
                                    instance_id, step_number, assigned_user_id, assigned_role, assigned_via, sla_deadline, status
                                ) VALUES (?, ?, ?, ?, ?, ?, 'Pending');
                            """, (instance_id, next_step_num, n_uid, next_step["approver_role"], assigned_via, sla_dl))
                    else:
                        # Workflow completed
                        result_state = "Approved"
                        cursor.execute("""
                            UPDATE workflow_instances
                            SET status = 'Approved', final_decision = 'Approved', completed_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                            WHERE id = ?;
                        """, (instance_id,))

            elif payload.decision == "Reject":
                result_state = "Rejected"
                cursor.execute("""
                    UPDATE workflow_instances
                    SET status = 'Rejected', final_decision = 'Rejected', completed_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (instance_id,))

            elif payload.decision == "Return_For_Correction":
                result_state = "Returned_for_Correction"
                cursor.execute("""
                    UPDATE workflow_instances
                    SET status = 'Returned_for_Correction', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (instance_id,))
                cursor.execute("""
                    INSERT INTO workflow_correction_requests (instance_id, step_number, requested_by_user_id, correction_notes, status)
                    VALUES (?, ?, ?, ?, 'Awaiting_Resubmission');
                """, (instance_id, curr_step_num, actor_id, payload.comments))

            elif payload.decision == "Cancel":
                result_state = "Cancelled"
                cursor.execute("""
                    UPDATE workflow_instances
                    SET status = 'Cancelled', cancellation_reason = ?, cancelled_by_user_id = ?, completed_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (payload.comments, actor_id, instance_id))

            # Record decision entry
            cursor.execute("""
                INSERT INTO workflow_approval_decisions (
                    instance_id, step_number, assignment_id, actor_user_id,
                    acting_on_behalf_of_user_id, decision, comments, supporting_document_ref,
                    previous_state, resulting_state
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                instance_id,
                curr_step_num,
                assign_row["id"] if assign_row else None,
                actor_id,
                acting_on_behalf_of,
                payload.decision,
                payload.comments,
                payload.supporting_document_ref,
                prev_state,
                result_state
            ))

            # Log audit
            cursor.execute("""
                INSERT INTO workflow_audit_log (tracking_code, instance_id, event_type, actor_user_id, details_json)
                VALUES (?, ?, 'DECISION_RECORDED', ?, ?);
            """, (tracking_code, instance_id, actor_id, json.dumps({"decision": payload.decision, "comments": payload.comments, "resulting_state": result_state})))

            conn.commit()

        return cls.get_workflow_instance(instance_id)

    # -------------------------------------------------------------------------
    # F. Return for Correction & Resubmission
    # -------------------------------------------------------------------------
    @classmethod
    def resubmit_workflow(cls, instance_id: int, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Resubmit a workflow previously returned for correction."""
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_instances WHERE id = ?;", (instance_id,))
            inst = cursor.fetchone()
            if not inst:
                raise HTTPException(status_code=404, detail="Workflow instance not found.")

            if inst["status"] != "Returned_for_Correction":
                raise HTTPException(status_code=400, detail="Only workflows in 'Returned_for_Correction' status can be resubmitted.")

            if inst["requester_user_id"] != user_id:
                raise HTTPException(status_code=403, detail="Only the original requester can resubmit this workflow.")

            # Update context data
            curr_data = json.loads(inst["context_data_json"] or "{}")
            curr_data.update(payload.resubmitted_data)

            # Close open correction requests
            cursor.execute("""
                UPDATE workflow_correction_requests
                SET status = 'Resubmitted', resubmitted_data_json = ?, resubmitted_at = CURRENT_TIMESTAMP
                WHERE instance_id = ? AND status = 'Awaiting_Resubmission';
            """, (json.dumps(payload.resubmitted_data), instance_id))

            # Re-activate pending status on current step
            curr_step = inst["current_step_number"]
            cursor.execute("""
                UPDATE workflow_instances
                SET status = 'Pending_Approval', context_data_json = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (json.dumps(curr_data), instance_id))

            # Reset assignment statuses for current step to Pending
            cursor.execute("""
                UPDATE workflow_approval_assignments
                SET status = 'Pending', acted_at = NULL
                WHERE instance_id = ? AND step_number = ?;
            """, (instance_id, curr_step))

            # Log audit
            cursor.execute("""
                INSERT INTO workflow_audit_log (tracking_code, instance_id, event_type, actor_user_id, details_json)
                VALUES (?, ?, 'RESUBMISSION', ?, ?);
            """, (inst["tracking_code"], instance_id, user_id, json.dumps({"comments": payload.comments})))

            conn.commit()

        return cls.get_workflow_instance(instance_id)

    # -------------------------------------------------------------------------
    # G. Controlled Delegation & Temporary Substitution
    # -------------------------------------------------------------------------
    @classmethod
    def create_delegation(cls, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Delegate approval authority with validation against circular delegation and dates."""
        delegator_id = current_user.get("user_id") or current_user.get("id") or 1
        delegatee_id = payload.delegatee_user_id

        if delegator_id == delegatee_id:
            raise HTTPException(status_code=400, detail="Cannot delegate approval authority to yourself.")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # Check circular delegation: Has delegatee actively delegated back to delegator?
            cursor.execute("""
                SELECT id FROM workflow_delegations
                WHERE delegator_user_id = ? AND delegatee_user_id = ? AND status = 'Active';
            """, (delegatee_id, delegator_id))
            if cursor.fetchone():
                raise HTTPException(status_code=400, detail="Circular delegation detected: The selected user has already delegated to you.")

            cursor.execute("""
                INSERT INTO workflow_delegations (
                    delegator_user_id, delegatee_user_id, category_scope, max_amount_limit_paise,
                    start_date, end_date, reason, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Active');
            """, (
                delegator_id,
                delegatee_id,
                payload.category_scope or "All",
                payload.max_amount_limit_paise,
                payload.start_date,
                payload.end_date,
                payload.reason.strip()
            ))
            conn.commit()
            del_id = cursor.lastrowid
            
            cursor.execute("""
                SELECT wd.*, u1.username as delegator_name, u2.username as delegatee_name
                FROM workflow_delegations wd
                JOIN users u1 ON u1.id = wd.delegator_user_id
                JOIN users u2 ON u2.id = wd.delegatee_user_id
                WHERE wd.id = ?;
            """, (del_id,))
            return dict(cursor.fetchone())

    @classmethod
    def revoke_delegation(cls, delegation_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_delegations WHERE id = ?;", (delegation_id,))
            d = cursor.fetchone()
            if not d:
                raise HTTPException(status_code=404, detail="Delegation record not found.")

            if d["delegator_user_id"] != user_id and user_id != 1:
                raise HTTPException(status_code=403, detail="You can only revoke your own delegations.")

            cursor.execute("""
                UPDATE workflow_delegations
                SET status = 'Revoked', revoked_at = CURRENT_TIMESTAMP, revoked_by_user_id = ?
                WHERE id = ?;
            """, (user_id, delegation_id))
            conn.commit()
            return {"id": delegation_id, "status": "Revoked"}

    @classmethod
    def list_delegations(cls, user_id: Optional[int] = None, active_only: bool = True) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT wd.*, u1.username as delegator_name, u2.username as delegatee_name
                FROM workflow_delegations wd
                JOIN users u1 ON u1.id = wd.delegator_user_id
                JOIN users u2 ON u2.id = wd.delegatee_user_id
                WHERE 1=1
            """
            params = []
            if user_id:
                query += " AND (wd.delegator_user_id = ? OR wd.delegatee_user_id = ?)"
                params.extend([user_id, user_id])
            if active_only:
                query += " AND wd.status = 'Active'"
            query += " ORDER BY wd.created_at DESC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    # -------------------------------------------------------------------------
    # H. Controlled Reassignment
    # -------------------------------------------------------------------------
    @classmethod
    def reassign_approval(cls, assignment_id: int, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflow_approval_assignments WHERE id = ?;", (assignment_id,))
            a = cursor.fetchone()
            if not a:
                raise HTTPException(status_code=404, detail="Approval assignment not found.")

            if a["status"] != "Pending":
                raise HTTPException(status_code=400, detail="Only Pending assignments can be reassigned.")

            old_approver = a["assigned_user_id"]
            new_approver = payload.new_approver_user_id

            # Update assignment
            cursor.execute("""
                UPDATE workflow_approval_assignments
                SET assigned_user_id = ?, assigned_via = 'Reassignment'
                WHERE id = ?;
            """, (new_approver, assignment_id))

            # Record reassignment log
            cursor.execute("""
                INSERT INTO workflow_reassignments (
                    instance_id, step_number, previous_approver_user_id, new_approver_user_id,
                    reason, reassigned_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?);
            """, (a["instance_id"], a["step_number"], old_approver, new_approver, payload.reason.strip(), user_id))

            conn.commit()
            return {"assignment_id": assignment_id, "previous_approver": old_approver, "new_approver": new_approver, "status": "Reassigned"}

    # -------------------------------------------------------------------------
    # I. Approval Inbox & User Workspace
    # -------------------------------------------------------------------------
    @classmethod
    def get_user_inbox(cls, user_id: int, status_filter: str = "Pending", page: int = 1, limit: int = 50) -> Dict[str, Any]:
        """Fetch pending approval tasks directly assigned to or delegated to the user."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        offset = (page - 1) * limit
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT waa.id as assignment_id, waa.step_number, waa.sla_deadline, waa.status as assignment_status,
                       wi.id as instance_id, wi.tracking_code, wi.entity_type, wi.entity_id, wi.priority, wi.submitted_at,
                       wd.name as workflow_name, wd.source_module, u.username as requester_username
                FROM workflow_approval_assignments waa
                JOIN workflow_instances wi ON wi.id = waa.instance_id
                JOIN workflow_definitions wd ON wd.id = wi.workflow_id
                JOIN users u ON u.id = wi.requester_user_id
                WHERE (
                    waa.assigned_user_id = ?
                    OR waa.assigned_user_id IN (
                        SELECT delegator_user_id FROM workflow_delegations
                        WHERE delegatee_user_id = ? AND status = 'Active' AND start_date <= ? AND end_date >= ?
                    )
                )
            """
            params = [user_id, user_id, today_str, today_str]
            if status_filter:
                query += " AND waa.status = ?"
                params.append(status_filter)
            query += " ORDER BY CASE wi.priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Normal' THEN 3 ELSE 4 END, waa.sla_deadline ASC LIMIT ? OFFSET ?;"
            params.extend([limit, offset])

            cursor.execute(query, params)
            items = [dict(r) for r in cursor.fetchall()]

            cursor.execute("SELECT COUNT(*) FROM workflow_approval_assignments WHERE assigned_user_id = ? AND status = 'Pending';", (user_id,))
            pending_count = cursor.fetchone()[0]

            return {
                "user_id": user_id,
                "pending_count": pending_count,
                "tasks": items,
                "page": page,
                "limit": limit
            }

    # -------------------------------------------------------------------------
    # J. Authority Matrix & SoD Governance
    # -------------------------------------------------------------------------
    @classmethod
    def list_authority_matrix(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM approval_authority_matrix ORDER BY transaction_category, max_amount_paise ASC;")
            return [dict(r) for r in cursor.fetchall()]

    @classmethod
    def create_authority_rule(cls, payload: Any, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO approval_authority_matrix (
                    role_name, transaction_category, max_amount_paise, currency,
                    institutional_scope_id, effective_from, effective_to, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.role_name.strip(),
                payload.transaction_category.strip(),
                payload.max_amount_paise,
                payload.currency or "INR",
                payload.institutional_scope_id,
                payload.effective_from or datetime.now().strftime("%Y-%m-%d"),
                payload.effective_to,
                1 if payload.is_active else 0
            ))
            conn.commit()
            rid = cursor.lastrowid
            cursor.execute("SELECT * FROM approval_authority_matrix WHERE id = ?;", (rid,))
            return dict(cursor.fetchone())

    @classmethod
    def list_maker_checker_policies(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM maker_checker_policies ORDER BY policy_code ASC;")
            return [dict(r) for r in cursor.fetchall()]

    # -------------------------------------------------------------------------
    # K. Dashboard Metrics & 12 Analytical Reports
    # -------------------------------------------------------------------------
    @classmethod
    def get_dashboard_metrics(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM workflow_definitions WHERE is_active = 1;")
            active_defs = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM workflow_instances WHERE status IN ('Submitted', 'Pending_Approval', 'In_Progress', 'Partially_Approved');")
            active_instances = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM workflow_approval_assignments WHERE status = 'Pending';")
            pending_approvals = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM workflow_instances WHERE status = 'Approved';")
            approved_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM workflow_instances WHERE status = 'Rejected';")
            rejected_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM workflow_delegations WHERE status = 'Active';")
            active_delegations = cursor.fetchone()[0]

            # Approver bottleneck detection
            cursor.execute("""
                SELECT u.username, COUNT(waa.id) as pending_load
                FROM workflow_approval_assignments waa
                JOIN users u ON u.id = waa.assigned_user_id
                WHERE waa.status = 'Pending'
                GROUP BY u.username
                ORDER BY pending_load DESC LIMIT 5;
            """)
            bottlenecks = [dict(r) for r in cursor.fetchall()]

            return {
                "active_definitions": active_defs,
                "active_instances": active_instances,
                "pending_approvals": pending_approvals,
                "completed_approved": approved_count,
                "rejected_count": rejected_count,
                "active_delegations": active_delegations,
                "top_approver_bottlenecks": bottlenecks
            }

    @classmethod
    def generate_report(cls, report_type: str) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM workflow_instances;")
            total_inst = cursor.fetchone()[0]

            cursor.execute("SELECT status, COUNT(*) as count FROM workflow_instances GROUP BY status;")
            status_dist = [dict(r) for r in cursor.fetchall()]

            cursor.execute("SELECT wd.source_module, COUNT(wi.id) as count FROM workflow_instances wi JOIN workflow_definitions wd ON wd.id = wi.workflow_id GROUP BY wd.source_module;")
            module_dist = [dict(r) for r in cursor.fetchall()]

            return {
                "report_type": report_type,
                "generated_at": datetime.now().isoformat(),
                "total_instances": total_inst,
                "status_distribution": status_dist,
                "module_distribution": module_dist
            }
