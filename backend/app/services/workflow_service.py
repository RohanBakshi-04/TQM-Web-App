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
    GrievanceATRCreateDTO, GrievanceATRResponseDTO,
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

def record_witness_statement(dto: GrievanceWitnessCreateDTO, recorded_by: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (dto.grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        cursor.execute("""
            INSERT INTO grievance_witness_statements (
                grievance_id, witness_name, witness_role, statement_text, recorded_by
            ) VALUES (?, ?, ?, ?, ?)
        """, (dto.grievance_id, dto.witness_name, dto.witness_role, dto.statement_text, recorded_by))
        conn.commit()

        stmt_id = cursor.lastrowid
        row = cursor.execute("SELECT * FROM grievance_witness_statements WHERE id = ?", (stmt_id,)).fetchone()
        return dict(row)

def submit_grievance_atr(dto: GrievanceATRCreateDTO, authority_user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        case = cursor.execute("SELECT * FROM grievance_cases WHERE id = ?", (dto.grievance_id,)).fetchone()
        if not case:
            raise HTTPException(status_code=404, detail="Grievance case not found")

        # SoD Enforcement: SOD_GRIEVANCE_INVESTIGATION_VERDICT
        # The complainant cannot submit their own ATR verdict
        if case["student_id"] is not None:
            student = cursor.execute("SELECT user_id FROM students WHERE id = ?", (case["student_id"],)).fetchone()
            if student and student["user_id"] == authority_user_id:
                raise HTTPException(
                    status_code=403,
                    detail="SoD Violation (SOD_GRIEVANCE_INVESTIGATION_VERDICT): Complainant cannot submit the Action Taken Report or verdict for their own grievance"
                )

        now_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        report_code = f"ATR-{now_str[-6:]}-{secrets.token_hex(2).upper()}"

        cursor.execute("""
            INSERT INTO grievance_action_taken_reports (
                report_code, grievance_id, investigation_findings, disciplinary_verdict, fine_amount_paise,
                action_summary, approved_by_authority
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            report_code, dto.grievance_id, dto.investigation_findings, dto.disciplinary_verdict,
            dto.fine_amount_paise, dto.action_summary, authority_user_id
        ))

        now_iso = datetime.utcnow().isoformat()
        cursor.execute("UPDATE grievance_cases SET status = 'Resolved', resolved_at = ? WHERE id = ?", (now_iso, dto.grievance_id))
        conn.commit()

        atr_id = cursor.lastrowid
        row = cursor.execute("""
            SELECT atr.*, u.username as authority_name
            FROM grievance_action_taken_reports atr
            LEFT JOIN users u ON atr.approved_by_authority = u.id
            WHERE atr.id = ?
        """, (atr_id,)).fetchone()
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
