"""Admissions, Student Dossiers, and Certification Service.

Milestone: M2.1 Admissions, Room Allocation & Student Records
Compliance: ISO 9001 / Total Quality Management (TQM) / Maker-Checker SoD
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
    AdmissionApplicationUpdate,
    AdmissionDecisionRequest,
    AdmissionOfferAcceptanceRequest,
    AdmissionOfferRequest,
    AdmissionRegistrationRequest,
    AdmissionStatsResponse,
    AdmissionVerificationRequest,
    RoomHandoverCreate,
    RoomHandoverResponse,
    StudentLetterCreate,
    StudentLetterResponse,
)
from backend.app.services.security import hash_password

logger = logging.getLogger("hms_app")


class AdmissionService:
    """Enterprise Admissions and Student Lifecycle Management Service."""

    @staticmethod
    def _generate_app_number(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        now = datetime.utcnow()
        prefix = f"APP-{now.strftime('%Y%m')}-"
        cursor.execute(
            "SELECT application_number FROM admission_applications WHERE application_number LIKE ? ORDER BY id DESC LIMIT 1;",
            (f"{prefix}%",)
        )
        row = cursor.fetchone()
        if row and row["application_number"]:
            last_seq = int(row["application_number"].split("-")[-1])
            new_seq = last_seq + 1
        else:
            new_seq = 1001
        return f"{prefix}{new_seq:04d}"

    @staticmethod
    def _generate_student_code(conn: sqlite3.Connection) -> str:
        cursor = conn.cursor()
        now = datetime.utcnow()
        prefix = f"STU-{now.strftime('%Y%m')}-"
        cursor.execute(
            "SELECT student_id FROM students WHERE student_id LIKE ? ORDER BY id DESC LIMIT 1;",
            (f"{prefix}%",)
        )
        row = cursor.fetchone()
        if row and row["student_id"]:
            last_seq = int(row["student_id"].split("-")[-1])
            new_seq = last_seq + 1
        else:
            new_seq = 5001
        return f"{prefix}{new_seq:04d}"

    @staticmethod
    def _generate_letter_ref(conn: sqlite3.Connection, letter_type: str) -> str:
        now = datetime.utcnow()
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
    # 1. ADMISSION APPLICATIONS LIFECYCLE
    # =========================================================================

    @staticmethod
    def create_application(
        conn: sqlite3.Connection,
        data: AdmissionApplicationCreate,
        submitted_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Submit a new admission application."""
        cursor = conn.cursor()

        # Check for duplicate email in current academic year
        existing = cursor.execute("""
            SELECT id, application_number, application_status 
            FROM admission_applications 
            WHERE email = ? AND academic_year = ? AND application_status NOT IN ('Rejected', 'Cancelled');
        """, (data.email.strip().lower(), data.academic_year)).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Active application '{existing['application_number']}' already exists for email {data.email} in academic year {data.academic_year}."
            )

        app_num = AdmissionService._generate_app_number(conn)

        cursor.execute("""
            INSERT INTO admission_applications (
                application_number, applicant_name, email, phone, gender,
                branch, academic_year, category, merit_score, preferred_hostel_id,
                preferred_room_type, guardian_name, guardian_phone, permanent_address,
                application_status, verification_status, decision_status, remarks,
                applied_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', 'Pending', 'Pending', ?, CURRENT_TIMESTAMP);
        """, (
            app_num,
            data.applicant_name.strip(),
            data.email.strip().lower(),
            data.phone.strip(),
            data.gender.strip(),
            data.branch.strip(),
            data.academic_year.strip(),
            data.category.strip(),
            data.merit_score,
            data.preferred_hostel_id,
            data.preferred_room_type,
            (data.guardian_name or "").strip(),
            (data.guardian_phone or "").strip(),
            (data.permanent_address or "").strip(),
            (data.remarks or "").strip()
        ))
        app_id = cursor.lastrowid
        conn.commit()

        logger.info(f"Admission application {app_num} created for {data.applicant_name} (ID #{app_id}).")
        return AdmissionService.get_application_by_id(conn, app_id)

    @staticmethod
    def get_application_by_id(conn: sqlite3.Connection, application_id: int) -> Dict[str, Any]:
        """Fetch complete admission application by ID."""
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                a.*,
                h.name as preferred_hostel_name,
                uv.first_name || ' ' || uv.last_name as verified_by_name,
                ud.first_name || ' ' || ud.last_name as decision_by_name,
                s.student_id as registered_student_code
            FROM admission_applications a
            LEFT JOIN hostels h ON a.preferred_hostel_id = h.id
            LEFT JOIN users uv ON a.verified_by = uv.id
            LEFT JOIN users ud ON a.decision_by = ud.id
            LEFT JOIN students s ON a.registered_student_id = s.id
            WHERE a.id = ?;
        """, (application_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission application not found.")
        return dict(row)

    @staticmethod
    def list_applications(
        conn: sqlite3.Connection,
        status_filter: Optional[str] = None,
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
                uv.first_name || ' ' || uv.last_name as verified_by_name,
                ud.first_name || ' ' || ud.last_name as decision_by_name,
                s.student_id as registered_student_code
            FROM admission_applications a
            LEFT JOIN hostels h ON a.preferred_hostel_id = h.id
            LEFT JOIN users uv ON a.verified_by = uv.id
            LEFT JOIN users ud ON a.decision_by = ud.id
            LEFT JOIN students s ON a.registered_student_id = s.id
            WHERE 1=1
        """
        params: List[Any] = []

        if status_filter:
            query += " AND a.application_status = ?"
            params.append(status_filter)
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
        return [dict(r) for r in rows]

    @staticmethod
    def verify_application(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionVerificationRequest,
        verified_by_user_id: int
    ) -> Dict[str, Any]:
        """Record document and eligibility verification (Clerk / Verification Officer)."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT id, application_status, verification_status FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission application not found.")

        cursor.execute("""
            UPDATE admission_applications
            SET 
                verification_status = ?,
                verification_notes = ?,
                verified_by = ?,
                verified_at = CURRENT_TIMESTAMP,
                application_status = CASE 
                    WHEN ? = 'Verified' THEN 'Under_Review'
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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission application not found.")

        # Check Maker-Checker Separation of Duties (SoD)
        # The user who verified/recommended the application cannot make the final approval decision
        if data.decision_status in ("Approved", "Recommended") and app["verified_by"] is not None:
            if int(app["verified_by"]) == int(decision_by_user_id):
                # Verify if SoD rule is active
                sod = cursor.execute("""
                    SELECT is_active FROM separation_of_duties_rules WHERE rule_code = 'SOD_ADMISSION_MAKER_CHECKER';
                """).fetchone()
                if not sod or sod["is_active"] == 1:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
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
    def generate_offer_letter(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionOfferRequest,
        generated_by_user_id: int
    ) -> Dict[str, Any]:
        """Generate official admission offer letter with verifiable token code."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT * FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission application not found.")

        if app["decision_status"] != "Approved":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot generate offer letter: Application #{application_id} has decision status '{app['decision_status']}' (Only 'Approved' applications are eligible for offer letters)."
            )

        now = datetime.utcnow()
        offer_code = f"OFFER-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:8].upper()}"

        cursor.execute("""
            UPDATE admission_applications
            SET 
                offer_letter_code = ?,
                offer_generated_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (offer_code, application_id))
        conn.commit()

        logger.info(f"Generated offer letter {offer_code} for application #{application_id}.")
        return AdmissionService.get_application_by_id(conn, application_id)

    @staticmethod
    def accept_offer(
        conn: sqlite3.Connection,
        data: AdmissionOfferAcceptanceRequest
    ) -> Dict[str, Any]:
        """Applicant or Clerk records acceptance of admission offer."""
        cursor = conn.cursor()
        app = cursor.execute("""
            SELECT id, application_number, applicant_name, offer_letter_code, offer_accepted_at, application_status
            FROM admission_applications 
            WHERE offer_letter_code = ? AND email = ?;
        """, (data.offer_letter_code.strip(), data.applicant_email.strip().lower())).fetchone()

        if not app:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid offer letter code or matching applicant email not found."
            )

        if app["offer_accepted_at"] is not None:
            return AdmissionService.get_application_by_id(conn, app["id"])

        cursor.execute("""
            UPDATE admission_applications
            SET 
                offer_accepted_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (app["id"],))
        conn.commit()

        logger.info(f"Admission offer {data.offer_letter_code} accepted for {app['applicant_name']}.")
        return AdmissionService.get_application_by_id(conn, app["id"])

    @staticmethod
    def register_student_from_application(
        conn: sqlite3.Connection,
        application_id: int,
        data: AdmissionRegistrationRequest,
        registered_by_user_id: int
    ) -> Dict[str, Any]:
        """Hostel Clerk physically registers the student from an accepted application."""
        cursor = conn.cursor()
        app = cursor.execute("SELECT * FROM admission_applications WHERE id = ?;", (application_id,)).fetchone()
        if not app:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission application not found.")

        if app["registered_student_id"] is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Application #{application_id} is already registered as student #{app['registered_student_id']}."
            )

        if app["decision_status"] != "Approved" and app["application_status"] != "Approved":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot register student: Application #{application_id} must be 'Approved' (Current status: {app['application_status']})."
            )

        # Split applicant_name into first and last name
        names = app["applicant_name"].strip().split(" ", 1)
        first_name = names[0]
        last_name = names[1] if len(names) > 1 else ""

        # Provision user account if requested and not existing
        user_id = None
        if data.provision_user_account:
            existing_user = cursor.execute("SELECT id FROM users WHERE email = ?;", (app["email"],)).fetchone()
            if existing_user:
                user_id = existing_user["id"]
            else:
                uname = app["email"].split("@")[0].lower().replace(".", "_")
                # Ensure unique username
                u_check = cursor.execute("SELECT id FROM users WHERE username = ?;", (uname,)).fetchone()
                if u_check:
                    uname = f"{uname}_{uuid.uuid4().hex[:4]}"

                default_pwd = hash_password("Student@123")
                cursor.execute("""
                    INSERT INTO users (
                        username, email, password_hash, salt, first_name, last_name,
                        phone, is_active, account_status, created_at, updated_at
                    ) VALUES (?, ?, ?, '', ?, ?, ?, 1, 'Active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
                """, (uname, app["email"], default_pwd, first_name, last_name, app["phone"]))
                user_id = cursor.lastrowid

                # Assign role 'student' (role ID 5)
                cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, 5);", (user_id,))

        student_code = AdmissionService._generate_student_code(conn)
        today_str = date.today().isoformat()

        cursor.execute("""
            INSERT INTO students (
                student_id, user_id, first_name, last_name, email, phone,
                gender, date_of_birth, blood_group, branch, academic_year,
                semester, course, address, permanent_address, current_address,
                city, state, postal_code, country,
                guardian_name, guardian_relation, guardian_phone, guardian_email,
                emergency_contact_name, emergency_contact_phone,
                admission_date, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """, (
            student_code,
            user_id,
            first_name,
            last_name,
            app["email"],
            app["phone"],
            app["gender"],
            data.date_of_birth or "2005-01-01",
            data.blood_group or "O+",
            app["branch"],
            app["academic_year"],
            data.semester,
            data.course or app["branch"],
            app["permanent_address"] or "",
            app["permanent_address"] or "",
            data.city or "",
            data.city or "",
            data.state or "",
            data.postal_code or "",
            data.country or "India",
            app["guardian_name"] or "",
            data.guardian_relation or "Parent",
            app["guardian_phone"] or "",
            data.guardian_email or "",
            data.emergency_contact_name or app["guardian_name"] or "",
            data.emergency_contact_phone or app["guardian_phone"] or "",
            today_str
        ))
        new_student_id = cursor.lastrowid

        # Update user linked_student_id
        if user_id:
            cursor.execute("UPDATE users SET linked_student_id = ? WHERE id = ?;", (new_student_id, user_id))

        # Mark application as Registered
        cursor.execute("""
            UPDATE admission_applications
            SET 
                registered_student_id = ?,
                registered_by = ?,
                registered_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_student_id, registered_by_user_id, application_id))

        conn.commit()
        logger.info(f"Student #{new_student_id} ({student_code}) registered from application #{application_id} by clerk #{registered_by_user_id}.")

        return {
            "application_id": application_id,
            "student_id": new_student_id,
            "student_code": student_code,
            "user_id": user_id,
            "status": "Registered",
            "registered_at": today_str
        }

    @staticmethod
    def get_admission_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
        """Aggregate statistical summary of admission pipeline."""
        cursor = conn.cursor()
        agg_row = cursor.execute("""
            SELECT
                COUNT(*) as total,
                COALESCE(SUM(CASE WHEN verification_status = 'Pending' THEN 1 ELSE 0 END), 0) as pending_ver,
                COALESCE(SUM(CASE WHEN verification_status = 'Verified' THEN 1 ELSE 0 END), 0) as verified,
                COALESCE(SUM(CASE WHEN decision_status = 'Approved' THEN 1 ELSE 0 END), 0) as approved,
                COALESCE(SUM(CASE WHEN decision_status = 'Waitlisted' THEN 1 ELSE 0 END), 0) as waitlisted,
                COALESCE(SUM(CASE WHEN decision_status = 'Rejected' THEN 1 ELSE 0 END), 0) as rejected,
                COALESCE(SUM(CASE WHEN registered_student_id IS NOT NULL THEN 1 ELSE 0 END), 0) as registered,
                COALESCE(AVG(merit_score), 0.0) as avg_merit
            FROM admission_applications;
        """).fetchone()
        total = agg_row["total"]
        pending_ver = agg_row["pending_ver"]
        verified = agg_row["verified"]
        approved = agg_row["approved"]
        waitlisted = agg_row["waitlisted"]
        rejected = agg_row["rejected"]
        registered = agg_row["registered"]
        avg_merit = agg_row["avg_merit"]

        cat_rows = cursor.execute("SELECT category, COUNT(*) as cnt FROM admission_applications GROUP BY category;").fetchall()
        category_dist = {r["category"] or "General": r["cnt"] for r in cat_rows}

        gender_rows = cursor.execute("SELECT gender, COUNT(*) as cnt FROM admission_applications GROUP BY gender;").fetchall()
        gender_dist = {r["gender"]: r["cnt"] for r in gender_rows}

        return {
            "total_applications": total,
            "pending_verification": pending_ver,
            "verified": verified,
            "approved": approved,
            "waitlisted": waitlisted,
            "rejected": rejected,
            "registered": registered,
            "average_merit_score": round(float(avg_merit), 2),
            "category_distribution": category_dist,
            "gender_distribution": gender_dist
        }

    # =========================================================================
    # 2. STUDENT CERTIFICATE & LETTER ISSUANCE (CLERK / WARDEN)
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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student record not found.")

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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student letter not found.")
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
    # 3. 360-DEGREE STUDENT DOSSIER
    # =========================================================================

    @staticmethod
    def get_student_dossier(conn: sqlite3.Connection, student_id: int) -> Dict[str, Any]:
        """Aggregate 360-degree holistic student dossier."""
        cursor = conn.cursor()
        student = cursor.execute("SELECT * FROM students WHERE id = ?;", (student_id,)).fetchone()
        if not student:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student record not found.")

        s_dict = dict(student)

        # Current & Historical Room Allocations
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

        # Disciplinary / Grievance Records
        complaints = cursor.execute("""
            SELECT id, complaint_id, title, category, status, severity, created_at
            FROM complaints 
            WHERE student_id = ? 
            ORDER BY id DESC LIMIT 10;
        """, (student_id,)).fetchall()

        # Letters and certificates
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

    # =========================================================================
    # 4. ROOM HANDOVER INSPECTIONS (CHECK-IN / CHECK-OUT CHECKLIST)
    # =========================================================================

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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Allocation record not found.")

        # Default checklist if empty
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
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room handover record not found.")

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
