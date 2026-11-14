"""Student Welfare, Counseling and Anti-Ragging Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

import sqlite3
import uuid
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.welfare_dto import (
    StudentWelfareRecordCreate,
    StudentWelfareRecordUpdate,
    StudentWelfareRecordResponse,
    AntiRaggingComplaintCreate,
    AntiRaggingInvestigationUpdate,
    AntiRaggingComplaintResponse
)
from backend.app.utils.logger import logger


class WelfareService:
    """Service handling student counseling, mental health tracking, room welfare, and confidential anti-ragging."""

    @staticmethod
    def _generate_record_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM student_welfare_records;")
        count = (cursor.fetchone()[0] or 0) + 1
        return f"WLF-{year}-{count:04d}"

    @staticmethod
    def _generate_case_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        year = datetime.now().year
        cursor.execute("SELECT COUNT(*) FROM anti_ragging_complaints;")
        count = (cursor.fetchone()[0] or 0) + 1
        return f"RAG-{year}-{count:04d}"

    # ==================== STUDENT WELFARE METHODS ====================

    @staticmethod
    def create_welfare_record(payload: StudentWelfareRecordCreate, current_user: Dict[str, Any]) -> StudentWelfareRecordResponse:
        """Create a new confidential student counseling or welfare record."""
        user_id = current_user.get("id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User authentication required.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM students WHERE id = ?;", (payload.student_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Student ID {payload.student_id} not found.")

            rec_num = WelfareService._generate_record_number(conn)
            cursor.execute("""
                INSERT INTO student_welfare_records (
                    record_number, student_id, recorded_by, category, summary,
                    detailed_notes, follow_up_date, referral_to, confidentiality_level, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                rec_num, payload.student_id, user_id, payload.category, payload.summary,
                payload.detailed_notes or "", payload.follow_up_date, payload.referral_to,
                payload.confidentiality_level, payload.status
            ))
            rec_id = cursor.lastrowid
            conn.commit()

            return WelfareService.get_welfare_record(rec_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def update_welfare_record(record_id: int, payload: StudentWelfareRecordUpdate, current_user: Dict[str, Any]) -> StudentWelfareRecordResponse:
        """Update an existing welfare and counseling record."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM student_welfare_records WHERE id = ?;", (record_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Welfare Record ID {record_id} not found.")

            updates = []
            params = []
            if payload.status:
                updates.append("status = ?")
                params.append(payload.status)
            if payload.detailed_notes is not None:
                updates.append("detailed_notes = ?")
                params.append(payload.detailed_notes)
            if payload.follow_up_date:
                updates.append("follow_up_date = ?")
                params.append(payload.follow_up_date)
            if payload.referral_to:
                updates.append("referral_to = ?")
                params.append(payload.referral_to)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(record_id)
                cursor.execute(f"UPDATE student_welfare_records SET {', '.join(updates)} WHERE id = ?;", tuple(params))
                conn.commit()

            return WelfareService.get_welfare_record(record_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def get_welfare_record(record_id: int, current_user: Dict[str, Any]) -> StudentWelfareRecordResponse:
        """Retrieve single welfare record by ID."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT w.id, w.record_number, w.student_id,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       r.room_number, h.name as hostel_name,
                       w.recorded_by, u.username as recorded_by_name,
                       w.category, w.summary, w.detailed_notes, w.follow_up_date,
                       w.referral_to, w.confidentiality_level, w.status,
                       w.created_at, w.updated_at
                FROM student_welfare_records w
                JOIN students s ON s.id = w.student_id
                JOIN users u ON u.id = w.recorded_by
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings b ON b.id = f.building_id
                LEFT JOIN hostels h ON h.id = b.hostel_id
                WHERE w.id = ?;
            """, (record_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Welfare record ID {record_id} not found.")

            return StudentWelfareRecordResponse(
                id=row[0],
                record_number=row[1],
                student_id=row[2],
                student_name=row[3],
                student_roll_no=row[4],
                room_number=row[5],
                hostel_name=row[6],
                recorded_by=row[7],
                recorded_by_name=row[8],
                category=row[9],
                summary=row[10],
                detailed_notes=row[11] or "",
                follow_up_date=row[12],
                referral_to=row[13] or "None",
                confidentiality_level=row[14],
                status=row[15],
                created_at=str(row[16]),
                updated_at=str(row[17]) if row[17] else None
            )
        finally:
            conn.close()

    @staticmethod
    def get_welfare_records(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[StudentWelfareRecordResponse]:
        """List student welfare records with privacy and role-scope protection."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT w.id, w.record_number, w.student_id,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as roll_no,
                       r.room_number, h.name as hostel_name,
                       w.recorded_by, u.username as recorded_by_name,
                       w.category, w.summary, w.detailed_notes, w.follow_up_date,
                       w.referral_to, w.confidentiality_level, w.status,
                       w.created_at, w.updated_at
                FROM student_welfare_records w
                JOIN students s ON s.id = w.student_id
                JOIN users u ON u.id = w.recorded_by
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors f ON f.id = r.floor_id
                LEFT JOIN buildings b ON b.id = f.building_id
                LEFT JOIN hostels h ON h.id = b.hostel_id
                WHERE 1=1
            """
            params = []
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("id"),))
                st_row = cursor.fetchone()
                student_id = st_row[0] if st_row else -1
                query += " AND w.student_id = ? AND w.confidentiality_level != 'Strictly_Confidential'"
                params.append(student_id)
            elif filters.get("student_id"):
                query += " AND w.student_id = ?"
                params.append(filters["student_id"])

            if filters.get("category"):
                query += " AND w.category = ?"
                params.append(filters["category"])
            if filters.get("status"):
                query += " AND w.status = ?"
                params.append(filters["status"])

            query += " ORDER BY w.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            return [
                StudentWelfareRecordResponse(
                    id=row[0],
                    record_number=row[1],
                    student_id=row[2],
                    student_name=row[3],
                    student_roll_no=row[4],
                    room_number=row[5],
                    hostel_name=row[6],
                    recorded_by=row[7],
                    recorded_by_name=row[8],
                    category=row[9],
                    summary=row[10],
                    detailed_notes=row[11] or "",
                    follow_up_date=row[12],
                    referral_to=row[13] or "None",
                    confidentiality_level=row[14],
                    status=row[15],
                    created_at=str(row[16]),
                    updated_at=str(row[17]) if row[17] else None
                )
                for row in rows
            ]
        finally:
            conn.close()

    # ==================== ANTI-RAGGING METHODS ====================

    @staticmethod
    def submit_anti_ragging(payload: AntiRaggingComplaintCreate, current_user: Optional[Dict[str, Any]] = None) -> AntiRaggingComplaintResponse:
        """Submit an anti-ragging complaint with optional anonymous protection."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            case_num = WelfareService._generate_case_number(conn)
            
            anonymous_token = None
            student_id = None
            if payload.is_anonymous:
                anonymous_token = uuid.uuid4().hex[:12].upper()
            else:
                student_id = payload.student_id
                if not student_id and current_user:
                    cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("id"),))
                    st_row = cursor.fetchone()
                    if st_row:
                        student_id = st_row[0]

            cursor.execute("""
                INSERT INTO anti_ragging_complaints (
                    case_number, complainant_student_id, is_anonymous, anonymous_token,
                    accused_description, incident_date, incident_location, details,
                    severity, evidence_urls, status, escalated_to_director
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', 1);
            """, (
                case_num, student_id, 1 if payload.is_anonymous else 0,
                anonymous_token, payload.accused_description, payload.incident_date,
                payload.incident_location, payload.details, payload.severity,
                payload.evidence_urls or ""
            ))
            case_id = cursor.lastrowid
            conn.commit()

            return WelfareService.get_anti_ragging_complaint(case_id, current_user)
        finally:
            conn.close()

    @staticmethod
    def get_anti_ragging_complaint(case_id: int, current_user: Optional[Dict[str, Any]] = None) -> AntiRaggingComplaintResponse:
        """Retrieve an anti-ragging complaint dossier."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT arc.id, arc.case_number, arc.complainant_student_id,
                       s.first_name || ' ' || s.last_name as complainant_name,
                       arc.is_anonymous, arc.anonymous_token, arc.accused_description,
                       arc.incident_date, arc.incident_location, arc.details,
                       arc.severity, arc.evidence_urls, arc.status,
                       arc.assigned_committee_head_id, u.username as assigned_committee_head_name,
                       arc.findings_report, arc.action_taken_summary,
                       arc.escalated_to_director, arc.escalated_at, arc.created_at, arc.closed_at
                FROM anti_ragging_complaints arc
                LEFT JOIN students s ON s.id = arc.complainant_student_id
                LEFT JOIN users u ON u.id = arc.assigned_committee_head_id
                WHERE arc.id = ?;
            """, (case_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Anti-ragging case ID {case_id} not found.")

            is_anon = bool(row[4])
            return AntiRaggingComplaintResponse(
                id=row[0],
                case_number=row[1],
                complainant_student_id=None if is_anon else row[2],
                complainant_name="[ANONYMOUS WHISTLEBLOWER]" if is_anon else (row[3] or "Unknown"),
                is_anonymous=is_anon,
                anonymous_token=row[5] if is_anon else None,
                accused_description=row[6],
                incident_date=row[7],
                incident_location=row[8],
                details=row[9],
                severity=row[10],
                evidence_urls=row[11] or "",
                status=row[12],
                assigned_committee_head_id=row[13],
                assigned_committee_head_name=row[14],
                findings_report=row[15] or "",
                action_taken_summary=row[16] or "",
                escalated_to_director=bool(row[17]),
                escalated_at=str(row[18]),
                created_at=str(row[19]),
                closed_at=str(row[20]) if row[20] else None
            )
        finally:
            conn.close()

    @staticmethod
    def get_anti_ragging_complaints(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[AntiRaggingComplaintResponse]:
        """List anti-ragging complaints with whistleblower protection."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT arc.id, arc.case_number, arc.complainant_student_id,
                       s.first_name || ' ' || s.last_name as complainant_name,
                       arc.is_anonymous, arc.anonymous_token, arc.accused_description,
                       arc.incident_date, arc.incident_location, arc.details,
                       arc.severity, arc.evidence_urls, arc.status,
                       arc.assigned_committee_head_id, u.username as assigned_committee_head_name,
                       arc.findings_report, arc.action_taken_summary,
                       arc.escalated_to_director, arc.escalated_at, arc.created_at, arc.closed_at
                FROM anti_ragging_complaints arc
                LEFT JOIN students s ON s.id = arc.complainant_student_id
                LEFT JOIN users u ON u.id = arc.assigned_committee_head_id
                WHERE 1=1
            """
            params = []
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("id"),))
                st_row = cursor.fetchone()
                student_id = st_row[0] if st_row else -1
                # If student queries, show complaints lodged by them (non-anonymous) or matching anonymous_token
                anon_tok = filters.get("anonymous_token")
                if anon_tok:
                    query += " AND arc.anonymous_token = ?"
                    params.append(anon_tok)
                else:
                    query += " AND arc.complainant_student_id = ?"
                    params.append(student_id)
            else:
                if filters.get("status"):
                    query += " AND arc.status = ?"
                    params.append(filters["status"])
                if filters.get("severity"):
                    query += " AND arc.severity = ?"
                    params.append(filters["severity"])

            query += " ORDER BY arc.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            return [
                AntiRaggingComplaintResponse(
                    id=row[0],
                    case_number=row[1],
                    complainant_student_id=None if bool(row[4]) else row[2],
                    complainant_name="[ANONYMOUS WHISTLEBLOWER]" if bool(row[4]) else (row[3] or "Unknown"),
                    is_anonymous=bool(row[4]),
                    anonymous_token=row[5] if bool(row[4]) else None,
                    accused_description=row[6],
                    incident_date=row[7],
                    incident_location=row[8],
                    details=row[9],
                    severity=row[10],
                    evidence_urls=row[11] or "",
                    status=row[12],
                    assigned_committee_head_id=row[13],
                    assigned_committee_head_name=row[14],
                    findings_report=row[15] or "",
                    action_taken_summary=row[16] or "",
                    escalated_to_director=bool(row[17]),
                    escalated_at=str(row[18]),
                    created_at=str(row[19]),
                    closed_at=str(row[20]) if row[20] else None
                )
                for row in rows
            ]
        finally:
            conn.close()

    @staticmethod
    def investigate_anti_ragging(case_id: int, payload: AntiRaggingInvestigationUpdate, current_user: Dict[str, Any]) -> AntiRaggingComplaintResponse:
        """Update anti-ragging investigation status, committee head, and enforcement actions."""
        user_id = current_user.get("id")
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM anti_ragging_complaints WHERE id = ?;", (case_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Anti-ragging case ID {case_id} not found.")

            closed_sql = ", closed_at = CURRENT_TIMESTAMP" if payload.status in ["Action_Enforced", "Dismissed", "Closed"] else ""
            cursor.execute(f"""
                UPDATE anti_ragging_complaints
                SET status = ?, assigned_committee_head_id = COALESCE(?, assigned_committee_head_id),
                    findings_report = ?, action_taken_summary = ?{closed_sql}
                WHERE id = ?;
            """, (payload.status, payload.assigned_committee_head_id or user_id, payload.findings_report or "", payload.action_taken_summary or "", case_id))
            conn.commit()

            return WelfareService.get_anti_ragging_complaint(case_id, current_user)
        finally:
            conn.close()
