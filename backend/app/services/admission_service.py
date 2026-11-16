"""Admissions, Student Dossiers, and Certification Service.

Milestone: M2.1 Admissions, Room Allocation & Student Records
Compliance: ISO 9001 / Total Quality Management (TQM) / Maker-Checker SoD / Phase 06 Complete Lifecycle
"""

import json
import logging
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
from fastapi import HTTPException, status

from backend.app.models.admission_dto import (
    AdmissionApplicationCreate,
    AdmissionApplicationResponse,
    AdmissionApplicationSubmit,
    AdmissionApplicationUpdate,
    AdmissionApplicationWithdraw,
    AdmissionCapacityCheckResponse,
    AdmissionCycleCreate,
    AdmissionCycleResponse,
    AdmissionCycleStatusUpdate,
    AdmissionCycleUpdate,
    AdmissionDecisionRequest,
    AdmissionDocumentCreate,
    AdmissionDocumentResponse,
    AdmissionDocumentVerifyRequest,
    AdmissionEnrollmentResponse,
    AdmissionMeritReviewCreate,
    AdmissionMeritReviewResponse,
    AdmissionOfferAcceptanceRequest,
    AdmissionOfferDeclineRequest,
    AdmissionOfferRequest,
    AdmissionRegistrationRequest,
    AdmissionStatsResponse,
    AdmissionVerificationRequest,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    DuplicateReviewRequest,
    EligibilityEvaluationResponse,
    RoomHandoverCreate,
    RoomHandoverResponse,
    StatusTransitionRequest,
    StudentLetterCreate,
    StudentLetterResponse,
)
from backend.app.services.security import hash_password

logger = logging.getLogger("hms_app")


class AdmissionService:
    """Enterprise Admissions and Student Lifecycle Management Service."""

    @staticmethod
    def _generate_app_number(conn: sqlite3.Connection, academic_year: str = "2026-2027") -> str:
        cursor = conn.cursor()
        year = academic_year.split("-")[0] if "-" in academic_year else "2026"
        prefix = f"HMS-ADM-{year}-"
        cursor.execute(
            "SELECT application_number FROM admission_applications WHERE application_number LIKE ? ORDER BY id DESC LIMIT 1;",
            (f"{prefix}%",)
        )
        row = cursor.fetchone()
        if row and row["application_number"]:
            try:
                last_seq = int(row["application_number"].split("-")[-1])
                new_seq = last_seq + 1
            except Exception:
                new_seq = 1
        else:
            new_seq = 1
        return f"{prefix}{new_seq:06d}"

    @staticmethod
    def _generate_cycle_code(conn: sqlite3.Connection, institution_id: int, year: str) -> str:
        cursor = conn.cursor()
        prefix = f"ADM-CYC-{year[:4]}-INST{institution_id}-"
        cursor.execute("SELECT cycle_code FROM admission_cycles WHERE cycle_code LIKE ? ORDER BY id DESC LIMIT 1;", (f"{prefix}%",))
        row = cursor.fetchone()
        seq = 1
        if row and row["cycle_code"]:
            try:
                seq = int(row["cycle_code"].split("-")[-1]) + 1
            except Exception:
                seq = 1
        return f"{prefix}{seq:02d}"

    @staticmethod
    def _generate_student_code(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        now = datetime.now()
        prefix = f"STU-{now.strftime('%Y%m')}-"
        cursor.execute(
            "SELECT student_id FROM students WHERE student_id LIKE ? ORDER BY id DESC LIMIT 1;",
            (f"{prefix}%",)
        )
        row = cursor.fetchone()
        if row and row["student_id"]:
            try:
                last_seq = int(row["student_id"].split("-")[-1])
                new_seq = last_seq + 1
            except Exception:
                new_seq = 5001
        else:
            new_seq = 5001
        return f"{prefix}{new_seq:04d}"

    @staticmethod
    def _generate_letter_ref(conn: sqlite3.Connection, letter_type: str) -> str:
        now = datetime.now()
        type_prefix = {
            "bonafide": "BON",
            "clearance": "CLR",
            "hostel_allotment": "ALLOT",
            "warning": "WRN",
            "recommendation": "REC",
            "conduct": "CND",
            "other": "DOC"
        }.get(letter_type, "LTR")
        uid = uuid.uuid4().hex[:6].upper()
        return f"{type_prefix}-{now.strftime('%Y%m')}-{uid}"

    # =========================================================================
    # 1. ADMISSION CONFIGURATION & CYCLES MANAGEMENT
    # =========================================================================

    @staticmethod
    def create_cycle(
        conn: sqlite3.Connection,
        data: AdmissionCycleCreate,
        created_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Create a new configurable admission cycle."""
        cursor = conn.cursor()

        # Validate date ranges
        if data.application_close_date < data.application_open_date:
            raise HTTPException(status_code=400, detail="Application closing date cannot be earlier than opening date.")
        if data.admission_end_date < data.admission_start_date:
            raise HTTPException(status_code=400, detail="Admission end date cannot be earlier than start date.")

        # Verify institution exists
        inst = cursor.execute("SELECT id, name FROM institutions WHERE id = ?;", (data.institution_id,)).fetchone()
        if not inst:
            raise HTTPException(status_code=404, detail=f"Institution #{data.institution_id} not found.")

        # Verify campus if provided
        if data.campus_id:
            camp = cursor.execute("SELECT id, institution_id FROM campuses WHERE id = ?;", (data.campus_id,)).fetchone()
            if not camp:
                raise HTTPException(status_code=404, detail=f"Campus #{data.campus_id} not found.")
            if camp["institution_id"] != data.institution_id:
                raise HTTPException(status_code=400, detail="Hierarchy Mismatch: Campus does not belong to the selected institution.")

        cycle_code = data.cycle_code.strip() if data.cycle_code else AdmissionService._generate_cycle_code(conn, data.institution_id, data.academic_year)

        # Check unique code
        existing = cursor.execute("SELECT id FROM admission_cycles WHERE cycle_code = ?;", (cycle_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Admission cycle code '{cycle_code}' already exists.")

        cursor.execute("""
            INSERT INTO admission_cycles (
                cycle_code, cycle_name, institution_id, campus_id, academic_year,
                application_open_date, application_close_date,
                admission_start_date, admission_end_date,
                applicable_programmes, eligible_hostels, available_capacity,
                application_fee_amount, eligibility_requirements, required_documents,
                selection_rules, offer_validity_days, status, created_by,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """, (
            cycle_code,
            data.cycle_name.strip(),
            data.institution_id,
            data.campus_id,
            data.academic_year.strip(),
            data.application_open_date,
            data.application_close_date,
            data.admission_start_date,
            data.admission_end_date,
            json.dumps(data.applicable_programmes),
            json.dumps(data.eligible_hostels),
            data.available_capacity,
            data.application_fee_amount,
            json.dumps(data.eligibility_requirements),
            json.dumps(data.required_documents),
            json.dumps(data.selection_rules),
            data.offer_validity_days,
            data.status,
            created_by_user_id
        ))
        cycle_id = cursor.lastrowid
        conn.commit()

        logger.info(f"Admission cycle {cycle_code} created (ID #{cycle_id}) under institution #{data.institution_id}.")
        return AdmissionService.get_cycle_by_id(conn, cycle_id)

    @staticmethod
    def get_cycle_by_id(conn: sqlite3.Connection, cycle_id: int) -> Dict[str, Any]:
        """Fetch admission cycle by ID with real telemetry metrics."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT 
                c.*,
                i.name as institution_name,
                cp.name as campus_name
            FROM admission_cycles c
            JOIN institutions i ON c.institution_id = i.id
            LEFT JOIN campuses cp ON c.campus_id = cp.id
            WHERE c.id = ?;
        """, (cycle_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Admission cycle not found.")

        d = dict(row)
        for json_col in ("applicable_programmes", "eligible_hostels", "eligibility_requirements", "required_documents", "selection_rules"):
            if d.get(json_col):
                try:
                    d[json_col] = json.loads(d[json_col])
                except Exception:
                    d[json_col] = [] if "s" in json_col else {}

        # Compute telemetry
        stats = cursor.execute("""
            SELECT 
                COUNT(*) as total_apps,
                COALESCE(SUM(CASE WHEN application_status = 'Approved' THEN 1 ELSE 0 END), 0) as approved_apps,
                COALESCE(SUM(CASE WHEN registered_student_id IS NOT NULL THEN 1 ELSE 0 END), 0) as enrolled_apps
            FROM admission_applications
            WHERE cycle_id = ?;
        """, (cycle_id,)).fetchone()

        total = stats["total_apps"] if stats else 0
        approved = stats["approved_apps"] if stats else 0
        enrolled = stats["enrolled_apps"] if stats else 0

        d["total_applications"] = total
        d["approved_applications"] = approved
        d["enrolled_count"] = enrolled
        d["remaining_capacity"] = max(0, d["available_capacity"] - enrolled)

        return d

    @staticmethod
    def list_cycles(
        conn: sqlite3.Connection,
        institution_id: Optional[int] = None,
        campus_id: Optional[int] = None,
        academic_year: Optional[str] = None,
        status_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List admission cycles with optional filtering."""
        cursor = conn.cursor()
        query = """
            SELECT 
                c.*,
                i.name as institution_name,
                cp.name as campus_name
            FROM admission_cycles c
            JOIN institutions i ON c.institution_id = i.id
            LEFT JOIN campuses cp ON c.campus_id = cp.id
            WHERE 1=1
        """
        params: List[Any] = []
        if institution_id:
            query += " AND c.institution_id = ?"
            params.append(institution_id)
        if campus_id:
            query += " AND c.campus_id = ?"
            params.append(campus_id)
        if academic_year:
            query += " AND c.academic_year = ?"
            params.append(academic_year)
        if status_filter:
            query += " AND c.status = ?"
            params.append(status_filter)

        query += " ORDER BY c.id DESC;"
        rows = cursor.execute(query, params).fetchall()

        results = []
        for r in rows:
            d = dict(r)
            for json_col in ("applicable_programmes", "eligible_hostels", "eligibility_requirements", "required_documents", "selection_rules"):
                if d.get(json_col):
                    try:
                        d[json_col] = json.loads(d[json_col])
                    except Exception:
                        d[json_col] = [] if "s" in json_col else {}
            # Real metrics
            c_id = d["id"]
            stats = cursor.execute("""
                SELECT 
                    COUNT(*) as total_apps,
                    COALESCE(SUM(CASE WHEN application_status = 'Approved' THEN 1 ELSE 0 END), 0) as approved_apps,
                    COALESCE(SUM(CASE WHEN registered_student_id IS NOT NULL THEN 1 ELSE 0 END), 0) as enrolled_apps
                FROM admission_applications
                WHERE cycle_id = ?;
            """, (c_id,)).fetchone()
            total = stats["total_apps"] if stats else 0
            approved = stats["approved_apps"] if stats else 0
            enrolled = stats["enrolled_apps"] if stats else 0
            d["total_applications"] = total
            d["approved_applications"] = approved
            d["enrolled_count"] = enrolled
            d["remaining_capacity"] = max(0, d["available_capacity"] - enrolled)
            results.append(d)

        return results

    @staticmethod
    def update_cycle(conn: sqlite3.Connection, cycle_id: int, data: AdmissionCycleUpdate) -> Dict[str, Any]:
        """Update admission cycle configuration."""
        cursor = conn.cursor()
        cycle = cursor.execute("SELECT id, status FROM admission_cycles WHERE id = ?;", (cycle_id,)).fetchone()
        if not cycle:
            raise HTTPException(status_code=404, detail="Admission cycle not found.")

        fields = []
        params = []
        up_dict = data.model_dump(exclude_unset=True)
        for k, v in up_dict.items():
            if k in ("applicable_programmes", "eligible_hostels", "eligibility_requirements", "required_documents", "selection_rules"):
                fields.append(f"{k} = ?")
                params.append(json.dumps(v))
            else:
                fields.append(f"{k} = ?")
                params.append(v)

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            params.append(cycle_id)
            cursor.execute(f"UPDATE admission_cycles SET {', '.join(fields)} WHERE id = ?;", params)
            conn.commit()

        return AdmissionService.get_cycle_by_id(conn, cycle_id)

    @staticmethod
    def update_cycle_status(conn: sqlite3.Connection, cycle_id: int, data: AdmissionCycleStatusUpdate, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Transition admission cycle status with validation."""
        cursor = conn.cursor()
        cycle = cursor.execute("SELECT id, status FROM admission_cycles WHERE id = ?;", (cycle_id,)).fetchone()
        if not cycle:
            raise HTTPException(status_code=404, detail="Admission cycle not found.")

        cursor.execute("UPDATE admission_cycles SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.status, cycle_id))
        conn.commit()
        return AdmissionService.get_cycle_by_id(conn, cycle_id)

    # =========================================================================
    # 2. DUPLICATE APPLICATION DETECTION ENGINE
    # =========================================================================

    @staticmethod
    def check_duplicates(conn: sqlite3.Connection, data: DuplicateCheckRequest) -> Dict[str, Any]:
        """Detect duplicate applications across email, phone, name and existing student records."""
        cursor = conn.cursor()
        email_clean = data.email.strip().lower()
        phone_clean = (data.phone or "").strip()

        # Check existing active applications
        matched_apps = []
        app_rows = cursor.execute("""
            SELECT id, application_number, applicant_name, email, phone, academic_year, application_status
            FROM admission_applications
            WHERE (email = ? OR (phone != '' AND phone = ?))
              AND application_status NOT IN ('Rejected', 'Withdrawn', 'Declined');
        """, (email_clean, phone_clean)).fetchall()
        for r in app_rows:
            matched_apps.append(dict(r))

        # Check existing student records
        matched_students = []
        stu_rows = cursor.execute("""
            SELECT id, student_id, first_name, last_name, email, phone, status
            FROM students
            WHERE email = ? OR (phone != '' AND phone = ?);
        """, (email_clean, phone_clean)).fetchall()
        for s in stu_rows:
            matched_students.append(dict(s))

        has_dup = len(matched_apps) > 0 or len(matched_students) > 0
        risk = "High" if len(matched_students) > 0 or len(matched_apps) > 1 else ("Medium" if has_dup else "Low")

        return {
            "has_potential_duplicate": has_dup,
            "matched_applications": matched_apps,
            "matched_students": matched_students,
            "risk_level": risk
        }

    @staticmethod
    def review_duplicate(conn: sqlite3.Connection, application_id: int, data: DuplicateReviewRequest, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Record authorized staff duplicate review decision."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        cursor.execute("""
            UPDATE admission_applications
            SET duplicate_flag = ?, duplicate_review_notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (1 if data.duplicate_flag else 0, data.review_notes.strip(), application_id))
        conn.commit()
        return AdmissionService.get_application_by_id(conn, application_id)

    # =========================================================================
    # 3. ONLINE APPLICATIONS LIFECYCLE (DRAFT, SUBMIT, UPDATE, WITHDRAW)
    # =========================================================================

    @staticmethod
    def create_application(
        conn: sqlite3.Connection,
        data: AdmissionApplicationCreate,
        submitted_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Submit a new admission application or save an incomplete draft."""
        cursor = conn.cursor()
        email_clean = data.email.strip().lower()

        # Check active cycle if cycle_id supplied
        cycle_id = data.cycle_id
        inst_id = data.institution_id or 1
        camp_id = data.campus_id or 1

        if cycle_id:
            c_row = cursor.execute("SELECT institution_id, campus_id, status FROM admission_cycles WHERE id = ?;", (cycle_id,)).fetchone()
            if not c_row:
                raise HTTPException(status_code=404, detail=f"Admission cycle #{cycle_id} not found.")
            if c_row["status"] not in ("Open", "Draft") and not data.is_draft:
                raise HTTPException(status_code=400, detail=f"Admission cycle #{cycle_id} is currently '{c_row['status']}' and not accepting new submissions.")
            inst_id = c_row["institution_id"]
            camp_id = c_row["campus_id"] or camp_id

        # If not draft, check duplicate active submission
        initial_status = "Draft" if data.is_draft else "Submitted"
        if not data.is_draft:
            existing = cursor.execute("""
                SELECT id, application_number, application_status 
                FROM admission_applications 
                WHERE email = ? AND academic_year = ? AND application_status NOT IN ('Rejected', 'Cancelled', 'Withdrawn', 'Declined');
            """, (email_clean, data.academic_year)).fetchone()
            if existing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Active application '{existing['application_number']}' already exists for email {data.email} in academic year {data.academic_year}."
                )

        app_num = AdmissionService._generate_app_number(conn, data.academic_year)

        cursor.execute("""
            INSERT INTO admission_applications (
                application_number, applicant_name, email, phone, gender,
                branch, academic_year, category, merit_score,
                cycle_id, institution_id, campus_id,
                preferred_hostel_id, preferred_room_type,
                date_of_birth, nationality, previous_institution, previous_qualification, course_applied,
                guardian_name, guardian_relation, guardian_phone, guardian_email,
                emergency_contact_name, emergency_contact_phone,
                permanent_address, special_requirements,
                application_status, verification_status, decision_status, remarks,
                applied_at, updated_at
            ) VALUES (
                ?, ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?,
                ?, ?,
                ?, 'Pending', 'Pending', ?,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            );
        """, (
            app_num,
            data.applicant_name.strip(),
            email_clean,
            data.phone.strip(),
            data.gender.strip(),
            data.branch.strip(),
            data.academic_year.strip(),
            data.category.strip(),
            data.merit_score,
            cycle_id,
            inst_id,
            camp_id,
            data.preferred_hostel_id,
            data.preferred_room_type,
            data.date_of_birth or "2005-01-01",
            data.nationality or "Indian",
            data.previous_institution or "",
            data.previous_qualification or "",
            data.course_applied or data.branch,
            (data.guardian_name or "").strip(),
            data.guardian_relation or "Parent",
            (data.guardian_phone or "").strip(),
            data.guardian_email or "",
            data.emergency_contact_name or "",
            data.emergency_contact_phone or "",
            (data.permanent_address or "").strip(),
            data.special_requirements or "",
            initial_status,
            (data.remarks or "").strip()
        ))
        app_id = cursor.lastrowid
        conn.commit()

        logger.info(f"Admission application {app_num} ({initial_status}) created for {data.applicant_name} (ID #{app_id}).")
        return AdmissionService.get_application_by_id(conn, app_id)

    @staticmethod
    def get_application_by_id(conn: sqlite3.Connection, application_id: int) -> Dict[str, Any]:
        """Fetch complete admission application by ID."""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                a.*,
                h.name as preferred_hostel_name,
                i.name as institution_name,
                cp.name as campus_name,
                cyc.cycle_name,
                uv.first_name || ' ' || uv.last_name as verified_by_name,
                ud.first_name || ' ' || ud.last_name as decision_by_name,
                s.student_id as registered_student_code
            FROM admission_applications a
            LEFT JOIN hostels h ON a.preferred_hostel_id = h.id
            LEFT JOIN institutions i ON a.institution_id = i.id
            LEFT JOIN campuses cp ON a.campus_id = cp.id
            LEFT JOIN admission_cycles cyc ON a.cycle_id = cyc.id
            LEFT JOIN users uv ON a.verified_by = uv.id
            LEFT JOIN users ud ON a.decision_by = ud.id
            LEFT JOIN students s ON a.registered_student_id = s.id
            WHERE a.id = ?;
        """, (application_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Admission application not found.")
        d = dict(row)
        d["duplicate_flag"] = bool(d.get("duplicate_flag"))
        return d

    @staticmethod
    def update_application(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionApplicationUpdate,
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Update an application (permitted when in Draft status or by authorized staff)."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id, application_status FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        fields = []
        params = []
        for k, v in data.model_dump(exclude_unset=True).items():
            fields.append(f"{k} = ?")
            params.append(v)

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            params.append(application_id)
            cursor.execute(f"UPDATE admission_applications SET {', '.join(fields)} WHERE id = ?;", params)
            conn.commit()

        return AdmissionService.get_application_by_id(conn, application_id)

    @staticmethod
    def submit_draft_application(conn: sqlite3.Connection, application_id: int, data: AdmissionApplicationSubmit) -> Dict[str, Any]:
        """Submit an incomplete draft application to become officially Submitted."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id, application_status FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")
        if app["application_status"] != "Draft":
            raise HTTPException(status_code=400, detail=f"Application is already in status '{app['application_status']}' (Only 'Draft' can be submitted).")

        cursor.execute("UPDATE admission_applications SET application_status = 'Submitted', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (application_id,))
        conn.commit()
        return AdmissionService.get_application_by_id(conn, application_id)

    @staticmethod
    def withdraw_application(conn: sqlite3.Connection, application_id: int, data: AdmissionApplicationWithdraw, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Withdraw an application when permitted by policy."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id, application_status, registered_student_id FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")
        if app["registered_student_id"] is not None:
            raise HTTPException(status_code=400, detail="Cannot withdraw: Application has already completed enrollment.")

        cursor.execute("""
            UPDATE admission_applications
            SET application_status = 'Withdrawn', withdrawn_at = CURRENT_TIMESTAMP, withdraw_reason = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (data.withdraw_reason.strip(), application_id))
        conn.commit()
        return AdmissionService.get_application_by_id(conn, application_id)

    @staticmethod
    def list_applications(
        conn: sqlite3.Connection,
        status_filter: Optional[str] = None,
        cycle_id: Optional[int] = None,
        institution_id: Optional[int] = None,
        campus_id: Optional[int] = None,
        branch: Optional[str] = None,
        academic_year: Optional[str] = None,
        category: Optional[str] = None,
        verification_status: Optional[str] = None,
        decision_status: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List admission applications with filtering and pagination."""
        cursor = conn.cursor()
        query = """
            SELECT 
                a.*,
                h.name as preferred_hostel_name,
                i.name as institution_name,
                cp.name as campus_name,
                cyc.cycle_name,
                uv.first_name || ' ' || uv.last_name as verified_by_name,
                ud.first_name || ' ' || ud.last_name as decision_by_name,
                s.student_id as registered_student_code
            FROM admission_applications a
            LEFT JOIN hostels h ON a.preferred_hostel_id = h.id
            LEFT JOIN institutions i ON a.institution_id = i.id
            LEFT JOIN campuses cp ON a.campus_id = cp.id
            LEFT JOIN admission_cycles cyc ON a.cycle_id = cyc.id
            LEFT JOIN users uv ON a.verified_by = uv.id
            LEFT JOIN users ud ON a.decision_by = ud.id
            LEFT JOIN students s ON a.registered_student_id = s.id
            WHERE 1=1
        """
        params: List[Any] = []

        if status_filter:
            query += " AND a.application_status = ?"
            params.append(status_filter)
        if cycle_id:
            query += " AND a.cycle_id = ?"
            params.append(cycle_id)
        if institution_id:
            query += " AND a.institution_id = ?"
            params.append(institution_id)
        if campus_id:
            query += " AND a.campus_id = ?"
            params.append(campus_id)
        if branch:
            query += " AND a.branch = ?"
            params.append(branch)
        if academic_year:
            query += " AND a.academic_year = ?"
            params.append(academic_year)
        if category:
            query += " AND a.category = ?"
            params.append(category)
        if verification_status:
            query += " AND a.verification_status = ?"
            params.append(verification_status)
        if decision_status:
            query += " AND a.decision_status = ?"
            params.append(decision_status)
        if search:
            query += " AND (a.applicant_name LIKE ? OR a.email LIKE ? OR a.application_number LIKE ?)"
            term = f"%{search.strip()}%"
            params.extend([term, term, term])

        query += " ORDER BY a.merit_score DESC, a.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["duplicate_flag"] = bool(d.get("duplicate_flag"))
            result.append(d)
        return result

    # =========================================================================
    # 4. DOCUMENT SUBMISSION & VERIFICATION ENGINE
    # =========================================================================

    @staticmethod
    def create_document(conn: sqlite3.Connection, application_id: int, data: AdmissionDocumentCreate) -> Dict[str, Any]:
        """Submit / upload an applicant document."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        cursor.execute("""
            INSERT INTO admission_documents (
                application_id, document_type, document_name, file_path, file_size,
                mime_type, file_hash_sha256, verification_status, submitted_at,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """, (
            application_id,
            data.document_type.strip(),
            data.document_name.strip(),
            data.file_path.strip(),
            data.file_size,
            data.mime_type or "application/pdf",
            data.file_hash_sha256 or uuid.uuid4().hex
        ))
        doc_id = cursor.lastrowid
        conn.commit()

        # Update application verification_status to Under_Review if was Pending
        cursor.execute("""
            UPDATE admission_applications
            SET verification_status = 'Under_Review', updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND verification_status = 'Pending';
        """, (application_id,))
        conn.commit()

        return AdmissionService.get_document_by_id(conn, doc_id)

    @staticmethod
    def get_document_by_id(conn: sqlite3.Connection, doc_id: int) -> Dict[str, Any]:
        """Fetch document details by ID."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT d.*, u.first_name || ' ' || u.last_name as verified_by_name
            FROM admission_documents d
            LEFT JOIN users u ON d.verified_by = u.id
            WHERE d.id = ?;
        """, (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found.")
        return dict(row)

    @staticmethod
    def list_documents(conn: sqlite3.Connection, application_id: int) -> List[Dict[str, Any]]:
        """List all submitted documents for an application."""
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT d.*, u.first_name || ' ' || u.last_name as verified_by_name
            FROM admission_documents d
            LEFT JOIN users u ON d.verified_by = u.id
            WHERE d.application_id = ?
            ORDER BY d.id ASC;
        """, (application_id,)).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def verify_document(
        conn: sqlite3.Connection,
        doc_id: int,
        data: AdmissionDocumentVerifyRequest,
        verified_by_user_id: int
    ) -> Dict[str, Any]:
        """Verify, reject, or request resubmission for an individual document."""
        cursor = conn.cursor()
        doc = cursor.execute("SELECT id, application_id FROM admission_documents WHERE id = ?;", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")

        if data.verification_status == "Rejected" and not data.rejection_reason:
            raise HTTPException(status_code=400, detail="Rejection reason is mandatory when rejecting a document.")

        cursor.execute("""
            UPDATE admission_documents
            SET 
                verification_status = ?,
                rejection_reason = ?,
                verification_remarks = ?,
                verified_by = ?,
                verified_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (
            data.verification_status,
            data.rejection_reason or "",
            data.verification_remarks or "",
            verified_by_user_id,
            doc_id
        ))

        # Check all documents for the application to update overall verification status
        app_id = doc["application_id"]
        docs = cursor.execute("SELECT verification_status FROM admission_documents WHERE application_id = ?;", (app_id,)).fetchall()
        statuses = [d["verification_status"] for d in docs]
        if all(s == "Verified" for s in statuses):
            new_app_ver = "Verified"
        elif any(s in ("Rejected", "Resubmission_Required") for s in statuses):
            new_app_ver = "Rejected" if any(s == "Rejected" for s in statuses) else "Under_Review"
        else:
            new_app_ver = "Under_Review"

        cursor.execute("""
            UPDATE admission_applications
            SET verification_status = ?, verified_by = ?, verified_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_app_ver, verified_by_user_id, app_id))

        conn.commit()
        return AdmissionService.get_document_by_id(conn, doc_id)

    @staticmethod
    def verify_application(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionVerificationRequest,
        verified_by_user_id: int
    ) -> Dict[str, Any]:
        """Record overall document and eligibility verification (Clerk / Verification Officer)."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id, application_status, verification_status FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        cursor.execute("""
            UPDATE admission_applications
            SET 
                verification_status = ?,
                verification_notes = ?,
                verified_by = ?,
                verified_at = CURRENT_TIMESTAMP,
                application_status = CASE 
                    WHEN ? = 'Verified' THEN 'Document_Verification'
                    WHEN ? = 'Rejected' THEN 'Rejected'
                    ELSE application_status
                END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (
            data.verification_status,
            data.verification_notes or "",
            verified_by_user_id,
            data.verification_status,
            data.verification_status,
            application_id
        ))
        conn.commit()

        logger.info(f"Application #{application_id} verification updated to '{data.verification_status}' by user #{verified_by_user_id}.")
        return AdmissionService.get_application_by_id(conn, application_id)

    # =========================================================================
    # 5. ELIGIBILITY, SELECTION & MERIT REVIEWS
    # =========================================================================

    @staticmethod
    def evaluate_eligibility(conn: sqlite3.Connection, application_id: int) -> Dict[str, Any]:
        """Automated eligibility evaluation against cycle requirements."""
        cursor = conn.cursor()
        app = AdmissionService.get_application_by_id(conn, application_id)
        blockers = []
        checks = {}

        # 1. Document verification check
        docs = cursor.execute("SELECT verification_status FROM admission_documents WHERE application_id = ?;", (application_id,)).fetchall()
        doc_verified = len(docs) > 0 and all(d["verification_status"] == "Verified" for d in docs)
        checks["documents_verified"] = doc_verified
        if not doc_verified and app["verification_status"] != "Verified":
            blockers.append("Mandatory documents are not yet verified.")

        # 2. Merit score check (minimum threshold 50.0)
        score = float(app.get("merit_score") or 0.0)
        checks["merit_score_met"] = score >= 50.0
        if score < 50.0:
            blockers.append(f"Merit score {score} is below institutional minimum threshold of 50.0.")

        # 3. Admission cycle date validity check
        if app.get("cycle_id"):
            cycle = cursor.execute("SELECT status, application_close_date FROM admission_cycles WHERE id = ?;", (app["cycle_id"],)).fetchone()
            if cycle:
                checks["cycle_open"] = cycle["status"] in ("Open", "Draft")
                if cycle["status"] == "Closed":
                    blockers.append("Admission cycle is closed.")

        is_eligible = len(blockers) == 0
        status_val = "Eligible" if is_eligible else "Ineligible"
        remarks = "Candidate satisfies all standard eligibility criteria." if is_eligible else f"Eligibility criteria unmet: {'; '.join(blockers)}"

        cursor.execute("""
            UPDATE admission_applications
            SET eligibility_status = ?, eligibility_notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (status_val, remarks, application_id))
        conn.commit()

        return {
            "application_id": application_id,
            "is_eligible": is_eligible,
            "eligibility_status": status_val,
            "score": score,
            "evaluated_criteria": checks,
            "blockers": blockers,
            "remarks": remarks
        }

    @staticmethod
    def create_merit_review(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionMeritReviewCreate,
        reviewer_user_id: int
    ) -> Dict[str, Any]:
        """Record multi-reviewer merit score and recommendation."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        cursor.execute("""
            INSERT INTO admission_merit_reviews (
                application_id, reviewer_user_id, score, decision, remarks, reviewed_at
            ) VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """, (application_id, reviewer_user_id, data.score, data.decision, data.remarks or ""))
        review_id = cursor.lastrowid

        # Update application merit_score with reviewer score
        cursor.execute("""
            UPDATE admission_applications
            SET merit_score = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (data.score, application_id))
        conn.commit()

        return AdmissionService.get_merit_review_by_id(conn, review_id)

    @staticmethod
    def get_merit_review_by_id(conn: sqlite3.Connection, review_id: int) -> Dict[str, Any]:
        """Fetch single merit review entry."""
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT r.*, u.first_name || ' ' || u.last_name as reviewer_name
            FROM admission_merit_reviews r
            JOIN users u ON r.reviewer_user_id = u.id
            WHERE r.id = ?;
        """, (review_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Merit review not found.")
        return dict(row)

    @staticmethod
    def list_merit_reviews(conn: sqlite3.Connection, application_id: int) -> List[Dict[str, Any]]:
        """List all reviewer decisions for an application."""
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT r.*, u.first_name || ' ' || u.last_name as reviewer_name
            FROM admission_merit_reviews r
            JOIN users u ON r.reviewer_user_id = u.id
            WHERE r.application_id = ?
            ORDER BY r.id ASC;
        """, (application_id,)).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_merit_list(
        conn: sqlite3.Connection,
        cycle_id: Optional[int] = None,
        academic_year: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Generate ranked merit list based on evaluated scores."""
        cursor = conn.cursor()
        query = """
            SELECT 
                a.id, a.application_number, a.applicant_name, a.email, a.branch,
                a.academic_year, a.category, a.merit_score, a.application_status,
                a.verification_status, a.eligibility_status, cyc.cycle_name
            FROM admission_applications a
            LEFT JOIN admission_cycles cyc ON a.cycle_id = cyc.id
            WHERE a.application_status NOT IN ('Rejected', 'Withdrawn', 'Draft')
        """
        params: List[Any] = []
        if cycle_id:
            query += " AND a.cycle_id = ?"
            params.append(cycle_id)
        if academic_year:
            query += " AND a.academic_year = ?"
            params.append(academic_year)
        if category:
            query += " AND a.category = ?"
            params.append(category)

        query += " ORDER BY a.merit_score DESC, a.id ASC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        items = []
        for rank, r in enumerate(rows, start=offset + 1):
            d = dict(r)
            d["rank"] = rank
            items.append(d)

        return {
            "cycle_id": cycle_id,
            "academic_year": academic_year or "2026-2027",
            "total_ranked": len(items),
            "items": items
        }

    @staticmethod
    def get_waitlist(
        conn: sqlite3.Connection,
        cycle_id: Optional[int] = None,
        academic_year: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """List waitlisted applicants."""
        cursor = conn.cursor()
        query = """
            SELECT 
                a.id, a.application_number, a.applicant_name, a.email, a.branch,
                a.academic_year, a.category, a.merit_score, a.application_status,
                cyc.cycle_name
            FROM admission_applications a
            LEFT JOIN admission_cycles cyc ON a.cycle_id = cyc.id
            WHERE a.application_status = 'Waitlisted'
        """
        params: List[Any] = []
        if cycle_id:
            query += " AND a.cycle_id = ?"
            params.append(cycle_id)
        if academic_year:
            query += " AND a.academic_year = ?"
            params.append(academic_year)

        query += " ORDER BY a.merit_score DESC, a.id ASC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        items = [dict(r) for r in rows]
        return {
            "cycle_id": cycle_id,
            "total_waitlisted": len(items),
            "items": items
        }

    @staticmethod
    def decide_application(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionDecisionRequest,
        decision_by_user_id: int
    ) -> Dict[str, Any]:
        """Render admission decision with Maker-Checker Separation of Duties (SoD) enforcement."""
        cursor = conn.cursor()
        app = cursor.execute("""
            SELECT id, application_number, verified_by, verification_status, decision_status 
            FROM admission_applications 
            WHERE id = ?;
        """, (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        # Check Maker-Checker Separation of Duties (SoD)
        if data.decision_status in ("Approved", "Recommended") and app["verified_by"] is not None:
            if int(app["verified_by"]) == int(decision_by_user_id):
                sod = cursor.execute("""
                    SELECT is_active FROM separation_of_duties_rules WHERE rule_code = 'SOD_ADMISSION_MAKER_CHECKER';
                """).fetchone()
                if not sod or sod["is_active"] == 1:
                    raise HTTPException(
                        status_code=400,
                        detail="Separation of Duties Violation: The user who verified/checked this application cannot serve as the final approval authority (Maker-Checker policy SOD_ADMISSION_MAKER_CHECKER)."
                    )

        new_app_status = {
            "Approved": "Approved",
            "Waitlisted": "Waitlisted",
            "Rejected": "Rejected",
            "Recommended": "Recommended"
        }.get(data.decision_status, "Under_Review")

        cursor.execute("""
            UPDATE admission_applications
            SET 
                decision_status = ?,
                decision_by = ?,
                decision_at = CURRENT_TIMESTAMP,
                application_status = ?,
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                remarks = CASE WHEN ? != '' THEN ? ELSE remarks END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (
            data.decision_status,
            decision_by_user_id,
            new_app_status,
            decision_by_user_id,
            data.remarks or "",
            data.remarks or "",
            application_id
        ))
        conn.commit()

        logger.info(f"Application #{application_id} decision set to '{data.decision_status}' by user #{decision_by_user_id}.")
        return AdmissionService.get_application_by_id(conn, application_id)

    @staticmethod
    def transition_status(
        conn: sqlite3.Connection,
        application_id: int,
        data: StatusTransitionRequest,
        user_id: int
    ) -> Dict[str, Any]:
        """Controlled 13-stage lifecycle state transition."""
        valid_stages = {
            "Draft", "Submitted", "Initial_Screening", "Document_Verification",
            "Eligibility_Review", "Shortlisted", "Selected", "Waitlisted",
            "Rejected", "Offer_Issued", "Accepted", "Declined", "Withdrawn",
            "Approved", "Enrollment_Completed"
        }
        if data.new_status not in valid_stages:
            raise HTTPException(status_code=400, detail=f"Invalid lifecycle status '{data.new_status}'. Allowed: {sorted(list(valid_stages))}")

        cursor = conn.cursor()
        app = cursor.execute("SELECT id, application_status FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        cursor.execute("""
            UPDATE admission_applications
            SET application_status = ?, remarks = CASE WHEN ? != '' THEN ? ELSE remarks END, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (data.new_status, data.reason or "", data.reason or "", application_id))
        conn.commit()
        return AdmissionService.get_application_by_id(conn, application_id)

    # =========================================================================
    # 6. ADMISSION OFFER MANAGEMENT
    # =========================================================================

    @staticmethod
    def generate_offer_letter(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionOfferRequest,
        generated_by_user_id: int
    ) -> Dict[str, Any]:
        """Generate official admission offer letter with expiration date."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT * FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        if app["decision_status"] not in ("Approved", "Recommended") and app["application_status"] not in ("Approved", "Selected"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot generate offer letter: Application #{application_id} must have decision 'Approved' (Current status: {app['application_status']})."
            )

        now = datetime.now()
        expiry_date = (now + timedelta(days=data.valid_days)).strftime("%Y-%m-%d")
        offer_code = f"OFFER-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:8].upper()}"

        cursor.execute("""
            UPDATE admission_applications
            SET 
                offer_letter_code = ?,
                offer_generated_at = CURRENT_TIMESTAMP,
                offer_expiry_date = ?,
                application_status = 'Offer_Issued',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (offer_code, expiry_date, application_id))
        conn.commit()

        logger.info(f"Generated offer letter {offer_code} (Expires: {expiry_date}) for application #{application_id}.")
        return AdmissionService.get_application_by_id(conn, application_id)

    @staticmethod
    def accept_offer(conn: sqlite3.Connection, data: AdmissionOfferAcceptanceRequest) -> Dict[str, Any]:
        """Applicant records acceptance of admission offer."""
        cursor = conn.cursor()
        app = cursor.execute("""
            SELECT id, application_number, applicant_name, offer_letter_code, offer_accepted_at, offer_expiry_date, application_status
            FROM admission_applications 
            WHERE offer_letter_code = ? AND email = ?;
        """, (data.offer_letter_code.strip(), data.applicant_email.strip().lower())).fetchone()

        if not app:
            raise HTTPException(status_code=404, detail="Invalid offer letter code or matching applicant email not found.")

        # Check expiration
        if app["offer_expiry_date"]:
            today_str = date.today().isoformat()
            if app["offer_expiry_date"] < today_str:
                raise HTTPException(status_code=400, detail=f"Admission offer {data.offer_letter_code} expired on {app['offer_expiry_date']}.")

        if app["offer_accepted_at"] is not None:
            return AdmissionService.get_application_by_id(conn, app["id"])

        cursor.execute("""
            UPDATE admission_applications
            SET offer_accepted_at = CURRENT_TIMESTAMP, application_status = 'Accepted', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (app["id"],))
        conn.commit()

        logger.info(f"Admission offer {data.offer_letter_code} accepted for {app['applicant_name']}.")
        return AdmissionService.get_application_by_id(conn, app["id"])

    @staticmethod
    def decline_offer(conn: sqlite3.Connection, data: AdmissionOfferDeclineRequest) -> Dict[str, Any]:
        """Applicant declines admission offer."""
        cursor = conn.cursor()
        app = cursor.execute("""
            SELECT id, application_number, applicant_name, offer_letter_code, registered_student_id
            FROM admission_applications 
            WHERE offer_letter_code = ? AND email = ?;
        """, (data.offer_letter_code.strip(), data.applicant_email.strip().lower())).fetchone()

        if not app:
            raise HTTPException(status_code=404, detail="Invalid offer letter code or matching applicant email not found.")

        if app["registered_student_id"] is not None:
            raise HTTPException(status_code=400, detail="Cannot decline offer: Candidate has already completed student enrollment.")

        cursor.execute("""
            UPDATE admission_applications
            SET offer_declined_at = CURRENT_TIMESTAMP, offer_decline_reason = ?, application_status = 'Declined', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (data.decline_reason or "", app["id"]))
        conn.commit()

        logger.info(f"Admission offer {data.offer_letter_code} declined for {app['applicant_name']}.")
        return AdmissionService.get_application_by_id(conn, app["id"])

    # =========================================================================
    # 7. ADMISSION CAPACITY VALIDATION ENGINE
    # =========================================================================

    @staticmethod
    def check_capacity(
        conn: sqlite3.Connection,
        institution_id: int = 1,
        campus_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Real-time validation against institutional infrastructure capacity and commitments."""
        cursor = conn.cursor()
        inst = cursor.execute("SELECT id, name FROM institutions WHERE id = ?;", (institution_id,)).fetchone()
        inst_name = inst["name"] if inst else f"Institution #{institution_id}"

        camp_name = None
        if campus_id:
            c = cursor.execute("SELECT name FROM campuses WHERE id = ?;", (campus_id,)).fetchone()
            if c:
                camp_name = c["name"]

        # Real beds query
        bed_query = """
            SELECT 
                COUNT(bd.id) as total_beds,
                COUNT(CASE WHEN bd.status = 'Occupied' THEN 1 END) as occupied_beds,
                COUNT(CASE WHEN bd.status = 'Available' THEN 1 END) as available_beds
            FROM beds bd
            JOIN rooms rm ON bd.room_id = rm.id
            JOIN floors f ON rm.floor_id = f.id
            JOIN buildings b ON f.building_id = b.id
            JOIN hostels h ON b.hostel_id = h.id
            WHERE h.institution_id = ? AND bd.is_active = 1
        """
        params = [institution_id]
        if campus_id:
            bed_query += " AND h.campus_id = ?"
            params.append(campus_id)

        stats = cursor.execute(bed_query, params).fetchone()
        tot_b = stats["total_beds"] if stats else 0
        occ_b = stats["occupied_beds"] if stats else 0
        avail_b = stats["available_beds"] if stats else 0
        occ_rate = round((occ_b / tot_b * 100), 2) if tot_b > 0 else 0.0

        # Pending admission commitments (offers issued or accepted but not yet converted to students)
        comm_query = """
            SELECT COUNT(*) as committed
            FROM admission_applications
            WHERE institution_id = ?
              AND application_status IN ('Offer_Issued', 'Accepted')
              AND registered_student_id IS NULL;
        """
        comm_params = [institution_id]
        if campus_id:
            comm_query = comm_query.replace("WHERE institution_id = ?", "WHERE institution_id = ? AND campus_id = ?")
            comm_params.append(campus_id)

        committed = cursor.execute(comm_query, comm_params).fetchone()["committed"]
        remaining_cap = max(0, avail_b - committed)
        can_admit = remaining_cap > 0

        warning = None
        if not can_admit:
            warning = f"Capacity Warning: Facility has {avail_b} available beds with {committed} pending offer commitments."

        return {
            "institution_id": institution_id,
            "institution_name": inst_name,
            "campus_id": campus_id,
            "campus_name": camp_name,
            "total_capacity": tot_b,
            "occupied_beds": occ_b,
            "available_beds": avail_b,
            "occupancy_rate": occ_rate,
            "active_cycles_committed": committed,
            "remaining_admission_capacity": remaining_cap,
            "can_admit": can_admit,
            "warning_notes": warning
        }

    # =========================================================================
    # 8. STUDENT ENROLLMENT CONVERSION (ATOMIC TRANSACTION)
    # =========================================================================

    @staticmethod
    def register_student_from_application(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionRegistrationRequest,
        registered_by_user_id: int
    ) -> Dict[str, Any]:
        """Convert accepted applicant into an official registered student record."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT * FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=404, detail="Admission application not found.")

        if app["registered_student_id"] is not None:
            raise HTTPException(
                status_code=400,
                detail=f"Application #{application_id} is already enrolled as student #{app['registered_student_id']}."
            )

        if app["application_status"] not in ("Approved", "Accepted", "Offer_Issued") and app["decision_status"] != "Approved":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot enroll student: Application must be in 'Accepted' or 'Approved' status (Current: {app['application_status']})."
            )

        # Check duplicate student by email
        existing_stu = cursor.execute("SELECT id, student_id FROM students WHERE email = ?;", (app["email"],)).fetchone()
        if existing_stu:
            raise HTTPException(
                status_code=409,
                detail=f"Duplicate Student Warning: Student profile '{existing_stu['student_id']}' already exists with email {app['email']}."
            )

        # Split applicant_name
        names = app["applicant_name"].strip().split(" ", 1)
        first_name = names[0]
        last_name = names[1] if len(names) > 1 else ""

        # User Account
        user_id = None
        username = None
        if data.provision_user_account:
            existing_user = cursor.execute("SELECT id, username FROM users WHERE email = ?;", (app["email"],)).fetchone()
            if existing_user:
                user_id = existing_user["id"]
                username = existing_user["username"]
            else:
                uname = app["email"].split("@")[0].lower().replace(".", "_")
                u_check = cursor.execute("SELECT id FROM users WHERE username = ?;", (uname,)).fetchone()
                if u_check:
                    uname = f"{uname}_{uuid.uuid4().hex[:4]}"
                username = uname
                default_pwd = hash_password("Student@123")
                cursor.execute("""
                    INSERT INTO users (
                        username, email, password_hash, salt, first_name, last_name,
                        phone, is_active, account_status, created_at, updated_at
                    ) VALUES (?, ?, ?, '', ?, ?, ?, 1, 'Active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
                """, (uname, app["email"], default_pwd, first_name, last_name, app["phone"]))
                user_id = cursor.lastrowid
                cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, 5);", (user_id,))

        student_code = AdmissionService._generate_student_code(conn)
        today_str = date.today().isoformat()
        inst_id = app["institution_id"] or 1

        cursor.execute("""
            INSERT INTO students (
                student_id, user_id, first_name, last_name, email, phone,
                gender, date_of_birth, blood_group, branch, academic_year,
                semester, course, address, permanent_address, current_address,
                city, state, postal_code, country,
                guardian_name, guardian_relation, guardian_phone, guardian_email,
                emergency_contact_name, emergency_contact_phone,
                admission_date, status, institution_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """, (
            student_code,
            user_id,
            first_name,
            last_name,
            app["email"],
            app["phone"],
            app["gender"],
            data.date_of_birth or app["date_of_birth"] or "2005-01-01",
            data.blood_group or "O+",
            app["branch"],
            app["academic_year"],
            data.semester,
            data.course or app["course_applied"] or app["branch"],
            app["permanent_address"] or "",
            app["permanent_address"] or "",
            data.city or "",
            data.city or "",
            data.state or "",
            data.postal_code or "",
            data.country or "India",
            app["guardian_name"] or "",
            data.guardian_relation or app["guardian_relation"] or "Parent",
            app["guardian_phone"] or "",
            data.guardian_email or app["guardian_email"] or "",
            data.emergency_contact_name or app["emergency_contact_name"] or app["guardian_name"] or "",
            data.emergency_contact_phone or app["emergency_contact_phone"] or app["guardian_phone"] or "",
            today_str,
            inst_id
        ))
        new_student_id = cursor.lastrowid

        if user_id:
            cursor.execute("UPDATE users SET linked_student_id = ? WHERE id = ?;", (new_student_id, user_id))

        # Update application state
        cursor.execute("""
            UPDATE admission_applications
            SET 
                registered_student_id = ?,
                registered_by = ?,
                registered_at = CURRENT_TIMESTAMP,
                application_status = 'Enrollment_Completed',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_student_id, registered_by_user_id, application_id))

        # Audit log entry
        staff_row = cursor.execute("SELECT username FROM users WHERE id = ?;", (registered_by_user_id,)).fetchone()
        staff_username = staff_row["username"] if staff_row and staff_row["username"] else "system"
        cursor.execute("""
            INSERT INTO audit_logs (
                user_id, username, action, entity_name, entity_id, details, ip_address, latency_ms, created_at
            ) VALUES (?, ?, 'STUDENT_ENROLLMENT_CONVERTED', 'admission_applications', ?, ?, '127.0.0.1', 0.0, CURRENT_TIMESTAMP);
        """, (
            registered_by_user_id,
            staff_username,
            str(application_id),
            f"Applicant {app['applicant_name']} converted to Student {student_code} (Student #{new_student_id}) under Institution #{inst_id}."
        ))

        conn.commit()
        logger.info(f"Student #{new_student_id} ({student_code}) enrolled from application #{application_id} by staff #{registered_by_user_id}.")

        return {
            "application_id": application_id,
            "application_number": app["application_number"],
            "student_id": new_student_id,
            "student_code": student_code,
            "user_id": user_id,
            "username": username,
            "enrollment_date": today_str,
            "institution_id": inst_id,
            "campus_id": app["campus_id"],
            "academic_year": app["academic_year"],
            "status": "Enrolled"
        }

    # =========================================================================
    # 9. ADMISSION DASHBOARD & PIPELINE METRICS
    # =========================================================================

    @staticmethod
    def get_admission_stats(
        conn: sqlite3.Connection,
        institution_id: Optional[int] = None,
        campus_id: Optional[int] = None,
        cycle_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Aggregate complete real-time KPIs and distribution metrics for admissions dashboard."""
        cursor = conn.cursor()
        q = "SELECT * FROM admission_applications WHERE 1=1"
        p = []
        if institution_id:
            q += " AND institution_id = ?"
            p.append(institution_id)
        if campus_id:
            q += " AND campus_id = ?"
            p.append(campus_id)
        if cycle_id:
            q += " AND cycle_id = ?"
            p.append(cycle_id)

        rows = cursor.execute(q, p).fetchall()
        total = len(rows)
        draft_cnt = sum(1 for r in rows if r["application_status"] == "Draft")
        submitted_cnt = sum(1 for r in rows if r["application_status"] == "Submitted")
        pending_ver = sum(1 for r in rows if r["verification_status"] == "Pending")
        verified_cnt = sum(1 for r in rows if r["verification_status"] == "Verified")
        under_review = sum(1 for r in rows if r["application_status"] in ("Under_Review", "Document_Verification", "Initial_Screening", "Eligibility_Review"))
        shortlisted = sum(1 for r in rows if r["application_status"] == "Shortlisted")
        approved = sum(1 for r in rows if r["application_status"] in ("Approved", "Selected") or r["decision_status"] == "Approved")
        waitlisted = sum(1 for r in rows if r["application_status"] == "Waitlisted" or r["decision_status"] == "Waitlisted")
        rejected = sum(1 for r in rows if r["application_status"] == "Rejected" or r["decision_status"] == "Rejected")
        offers_issued = sum(1 for r in rows if r["offer_letter_code"] is not None)
        offers_accepted = sum(1 for r in rows if r["offer_accepted_at"] is not None)
        offers_declined = sum(1 for r in rows if r["offer_declined_at"] is not None)
        registered = sum(1 for r in rows if r["registered_student_id"] is not None or r["application_status"] == "Enrollment_Completed")
        withdrawn = sum(1 for r in rows if r["application_status"] == "Withdrawn")

        scores = [float(r["merit_score"] or 0.0) for r in rows if r["merit_score"] is not None]
        avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0

        # Distributions
        cat_dist: Dict[str, int] = {}
        for r in rows:
            cat = r["category"] or "General"
            cat_dist[cat] = cat_dist.get(cat, 0) + 1

        gender_dist: Dict[str, int] = {}
        for r in rows:
            g = r["gender"] or "Other"
            gender_dist[g] = gender_dist.get(g, 0) + 1

        # Capacity metrics
        cap_stats = AdmissionService.check_capacity(conn, institution_id or 1, campus_id)

        return {
            "total_applications": total,
            "draft_applications": draft_cnt,
            "submitted_applications": submitted_cnt,
            "pending_verification": pending_ver,
            "verified": verified_cnt,
            "under_review": under_review,
            "shortlisted": shortlisted,
            "approved": approved,
            "waitlisted": waitlisted,
            "rejected": rejected,
            "offers_issued": offers_issued,
            "offers_accepted": offers_accepted,
            "offers_declined": offers_declined,
            "registered": registered,
            "withdrawn": withdrawn,
            "total_admission_capacity": cap_stats["total_capacity"],
            "remaining_admission_capacity": cap_stats["remaining_admission_capacity"],
            "average_merit_score": avg_score,
            "category_distribution": cat_dist,
            "gender_distribution": gender_dist
        }

    # =========================================================================
    # 10. STUDENT CERTIFICATES & LETTERS (PRESERVED METHODS)
    # =========================================================================

    @staticmethod
    def issue_student_letter(
        conn: sqlite3.Connection,
        student_id: int,
        data: StudentLetterCreate,
        issued_by_user_id: int
    ) -> Dict[str, Any]:
        """Generate and issue formal student letter (bonafide, clearance, etc.)."""
        cursor = conn.cursor()
        student = cursor.execute("SELECT id, student_id, first_name, last_name FROM students WHERE id = ?;", (student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student record not found.")

        ref_no = AdmissionService._generate_letter_ref(conn, data.letter_type)
        meta_str = json.dumps(data.metadata_json or {})

        cursor.execute("""
            INSERT INTO student_letters (
                student_id, letter_type, title, reference_number,
                content, status, issued_by, valid_until, metadata_json,
                issued_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'Issued', ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """, (
            student_id,
            data.letter_type,
            data.title.strip(),
            ref_no,
            data.content.strip(),
            issued_by_user_id,
            data.valid_until,
            meta_str
        ))
        letter_id = cursor.lastrowid
        conn.commit()

        logger.info(f"Student letter {ref_no} ({data.letter_type}) issued for student #{student_id} by user #{issued_by_user_id}.")
        return AdmissionService.get_student_letter_by_id(conn, letter_id)

    @staticmethod
    def get_student_letter_by_id(conn: sqlite3.Connection, letter_id: int) -> Dict[str, Any]:
        """Fetch issued letter details by ID."""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                l.*,
                s.first_name || ' ' || s.last_name as student_name,
                s.student_id as student_code,
                u.first_name || ' ' || u.last_name as issued_by_name
            FROM student_letters l
            JOIN students s ON l.student_id = s.id
            LEFT JOIN users u ON l.issued_by = u.id
            WHERE l.id = ?;
        """, (letter_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Student letter not found.")
        res = dict(row)
        if res.get("metadata_json"):
            try:
                res["metadata_json"] = json.loads(res["metadata_json"])
            except Exception:
                res["metadata_json"] = {}
        return res

    @staticmethod
    def list_student_letters(
        conn: sqlite3.Connection,
        student_id: Optional[int] = None,
        letter_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List student certificates and letters."""
        cursor = conn.cursor()
        query = """
            SELECT 
                l.*,
                s.first_name || ' ' || s.last_name as student_name,
                s.student_id as student_code,
                u.first_name || ' ' || u.last_name as issued_by_name
            FROM student_letters l
            JOIN students s ON l.student_id = s.id
            LEFT JOIN users u ON l.issued_by = u.id
            WHERE 1=1
        """
        params: List[Any] = []
        if student_id:
            query += " AND l.student_id = ?"
            params.append(student_id)
        if letter_type:
            query += " AND l.letter_type = ?"
            params.append(letter_type)

        query += " ORDER BY l.id DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])

        rows = cursor.execute(query, params).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            if d.get("metadata_json"):
                try:
                    d["metadata_json"] = json.loads(d["metadata_json"])
                except Exception:
                    d["metadata_json"] = {}
            result.append(d)
        return result

    # =========================================================================
    # 11. 360-DEGREE STUDENT DOSSIER & ROOM HANDOVERS (PRESERVED METHODS)
    # =========================================================================

    @staticmethod
    def get_student_dossier(conn: sqlite3.Connection, student_id: int) -> Dict[str, Any]:
        """Aggregate 360-degree holistic student dossier."""
        cursor = conn.cursor()
        student = cursor.execute("SELECT * FROM students WHERE id = ?;", (student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=404, detail="Student record not found.")

        s_dict = dict(student)

        # Room Allocations
        alloc_rows = cursor.execute("""
            SELECT 
                ra.*,
                r.room_number, r.room_type,
                b.bed_number,
                h.name as hostel_name
            FROM room_allocations ra
            JOIN rooms r ON ra.room_id = r.id
            JOIN beds b ON ra.bed_id = b.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bld ON f.building_id = bld.id
            JOIN hostels h ON bld.hostel_id = h.id
            WHERE ra.student_id = ?
            ORDER BY ra.id DESC;
        """, (student_id,)).fetchall()
        allocations = [dict(r) for r in alloc_rows]

        # Financial Balance Summary
        fee_summary = cursor.execute("""
            SELECT 
                COALESCE(SUM(total_amount_paise), 0) / 100.0 as total_billed,
                COALESCE(SUM(paid_amount_paise), 0) / 100.0 as total_paid,
                (COALESCE(SUM(total_amount_paise), 0) - COALESCE(SUM(paid_amount_paise), 0)) / 100.0 as outstanding_dues
            FROM invoices 
            WHERE student_id = ?;
        """, (student_id,)).fetchone()

        # Attendance Aggregate
        att_summary = cursor.execute("""
            SELECT 
                COUNT(*) as total_days,
                SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) as present_days,
                SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) as absent_days
            FROM attendance
            WHERE student_id = ?;
        """, (student_id,)).fetchone()

        # Disciplinary / Complaints
        complaints = cursor.execute("""
            SELECT id, complaint_id, title, category, status, severity, created_at
            FROM complaints 
            WHERE student_id = ? 
            ORDER BY id DESC LIMIT 10;
        """, (student_id,)).fetchall()

        # Letters
        letters = AdmissionService.list_student_letters(conn, student_id=student_id, limit=20)

        # Inspection Handovers
        handovers = cursor.execute("""
            SELECT 
                rh.*,
                r.room_number,
                b.bed_number,
                u.first_name || ' ' || u.last_name as inspected_by_name
            FROM room_handovers rh
            JOIN rooms r ON rh.room_id = r.id
            JOIN beds b ON rh.bed_id = b.id
            LEFT JOIN users u ON rh.inspected_by = u.id
            WHERE rh.student_id = ?
            ORDER BY rh.id DESC;
        """, (student_id,)).fetchall()

        return {
            "student_profile": s_dict,
            "allocations": allocations,
            "financial_summary": dict(fee_summary) if fee_summary else {"total_billed": 0.0, "total_paid": 0.0, "outstanding_dues": 0.0},
            "attendance_summary": dict(att_summary) if att_summary else {"total_days": 0, "present_days": 0, "absent_days": 0},
            "complaints": [dict(c) for c in complaints],
            "letters": letters,
            "handovers": [dict(h) for h in handovers]
        }

    @staticmethod
    def record_room_handover(
        conn: sqlite3.Connection,
        allocation_id: int,
        data: RoomHandoverCreate,
        inspected_by_user_id: int
    ) -> Dict[str, Any]:
        """Record formal room inventory and condition checklist at check-in or check-out."""
        cursor = conn.cursor()
        alloc = cursor.execute("""
            SELECT ra.id, ra.student_id, ra.room_id, ra.bed_id, ra.allocation_status,
                   r.room_number, b.bed_number, h.id as hostel_id, h.name as hostel_name,
                   s.first_name || ' ' || s.last_name as student_name
            FROM room_allocations ra
            JOIN rooms r ON ra.room_id = r.id
            JOIN beds b ON ra.bed_id = b.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bld ON f.building_id = bld.id
            JOIN hostels h ON bld.hostel_id = h.id
            JOIN students s ON ra.student_id = s.id
            WHERE ra.id = ?;
        """, (allocation_id,)).fetchone()

        if not alloc:
            raise HTTPException(status_code=404, detail="Allocation record not found.")

        checklist = [item.model_dump() for item in data.items_checklist]
        if not checklist:
            checklist = [
                {"item": "Bed Frame & Mattress", "status": "Good", "notes": ""},
                {"item": "Study Table & Chair", "status": "Good", "notes": ""},
                {"item": "Wardrobe / Cupboard", "status": "Good", "notes": ""},
                {"item": "Ceiling Fan & Lights", "status": "Good", "notes": ""},
                {"item": "Room & Cupboard Keys", "status": "Good", "notes": ""}
            ]

        h_date = data.handover_date or date.today().isoformat()
        checklist_json = json.dumps(checklist)

        cursor.execute("""
            INSERT INTO room_handovers (
                allocation_id, student_id, room_id, bed_id,
                handover_type, handover_date, inspected_by,
                items_checklist_json, cleanliness_score, damages_notes,
                damage_assessed_amount, acknowledged_by_student, student_remarks,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """, (
            allocation_id,
            alloc["student_id"],
            alloc["room_id"],
            alloc["bed_id"],
            data.handover_type,
            h_date,
            inspected_by_user_id,
            checklist_json,
            data.cleanliness_score,
            data.damages_notes or "",
            data.damage_assessed_amount,
            1 if data.acknowledged_by_student else 0,
            data.student_remarks or ""
        ))
        handover_id = cursor.lastrowid
        conn.commit()

        logger.info(f"Room handover #{handover_id} ({data.handover_type}) recorded for allocation #{allocation_id} by inspector #{inspected_by_user_id}.")
        return AdmissionService.get_room_handover_by_id(conn, handover_id)

    @staticmethod
    def get_room_handover_by_id(conn: sqlite3.Connection, handover_id: int) -> Dict[str, Any]:
        """Retrieve single room handover inspection."""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                rh.*,
                s.first_name || ' ' || s.last_name as student_name,
                r.room_number,
                b.bed_number,
                h.id as hostel_id,
                h.name as hostel_name,
                u.first_name || ' ' || u.last_name as inspected_by_name
            FROM room_handovers rh
            JOIN students s ON rh.student_id = s.id
            JOIN rooms r ON rh.room_id = r.id
            JOIN beds b ON rh.bed_id = b.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bld ON f.building_id = bld.id
            JOIN hostels h ON bld.hostel_id = h.id
            LEFT JOIN users u ON rh.inspected_by = u.id
            WHERE rh.id = ?;
        """, (handover_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Room handover record not found.")

        res = dict(row)
        try:
            res["items_checklist"] = json.loads(res["items_checklist_json"])
        except Exception:
            res["items_checklist"] = []
        return res

    @staticmethod
    def get_allocation_handovers(conn: sqlite3.Connection, allocation_id: int) -> List[Dict[str, Any]]:
        """List handovers for a given room allocation."""
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT 
                rh.*,
                s.first_name || ' ' || s.last_name as student_name,
                r.room_number,
                b.bed_number,
                h.id as hostel_id,
                h.name as hostel_name,
                u.first_name || ' ' || u.last_name as inspected_by_name
            FROM room_handovers rh
            JOIN students s ON rh.student_id = s.id
            JOIN rooms r ON rh.room_id = r.id
            JOIN beds b ON rh.bed_id = b.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings bld ON f.building_id = bld.id
            JOIN hostels h ON bld.hostel_id = h.id
            LEFT JOIN users u ON rh.inspected_by = u.id
            WHERE rh.allocation_id = ?
            ORDER BY rh.id ASC;
        """, (allocation_id,)).fetchall()

        result = []
        for r in rows:
            d = dict(r)
            try:
                d["items_checklist"] = json.loads(d["items_checklist_json"])
            except Exception:
                d["items_checklist"] = []
            result.append(d)
        return result
