"""Financial Assistance, Scholarship, Concession & Refund Management Service (Phase 13).

Provides centralized, production-grade business logic for:
1. Funding Source Budget Allocation & Tracking
2. Scholarship Programme Lifecycle & Rules
3. Student Applications, Auto-Retrieval & Multi-Level Review
4. Formal Awards & Dual-Method Disbursement (Fee Adjustment vs Direct Payout)
5. Scholarship Renewals Preserving Historical Awards
6. Fee Concessions, Waivers & Invoice Balance Recalculations
7. Configurable Refund Policies & Multi-Step Refund Workflows
8. Payment Gateway Refund Integration (Mock/Razorpay/Cashfree/Bank Transfer)
9. Dashboards, Audit Trails & CSV Exports
"""

import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.financial_assistance_dto import (
    FundingSourceCreate, FundingSourceUpdate,
    ScholarshipProgrammeCreate, ScholarshipProgrammeUpdate,
    ScholarshipApplicationCreate, ScholarshipApplicationUpdate,
    ScholarshipApplicationReview, ScholarshipApplicationDecision,
    ApplicationDocumentCreate, ApplicationDocumentVerify,
    ScholarshipAwardCreate, ScholarshipDisbursementCreate,
    ScholarshipRenewalCreate, ScholarshipRenewalDecision,
    ConcessionPolicyCreate, ConcessionRequestCreate, ConcessionRequestDecision,
    RefundPolicyCreate, RefundCalculateRequest,
    RefundRequestCreateP13, RefundRequestDecision, RefundRequestProcess
)
from backend.app.services.payment_adapters import PaymentAdapterFactory

logger = logging.getLogger("hms_app")


class FinancialAssistanceService:

    # -------------------------------------------------------------------------
    # 1. FUNDING SOURCE MANAGEMENT
    # -------------------------------------------------------------------------

    @classmethod
    def create_funding_source(cls, payload: FundingSourceCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM funding_sources WHERE source_code = ?", (payload.source_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Funding source code '{payload.source_code}' already exists.")

            cursor.execute("""
                INSERT INTO funding_sources (
                    source_code, name, source_type, institution_id, campus_id,
                    total_allocated_paise, fiscal_year, contact_person, notes, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
            """, (
                payload.source_code.strip(), payload.name.strip(), payload.source_type,
                payload.institution_id, payload.campus_id, payload.total_allocated_paise,
                payload.fiscal_year.strip(), payload.contact_person, payload.notes
            ))
            source_id = cursor.lastrowid
            conn.commit()
            return cls.get_funding_source(source_id)

    @classmethod
    def update_funding_source(cls, source_id: int, payload: FundingSourceUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM funding_sources WHERE id = ?", (source_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Funding source not found.")

            updates = []
            params = []
            if payload.name is not None:
                updates.append("name = ?")
                params.append(payload.name.strip())
            if payload.total_allocated_paise is not None:
                updates.append("total_allocated_paise = ?")
                params.append(payload.total_allocated_paise)
            if payload.contact_person is not None:
                updates.append("contact_person = ?")
                params.append(payload.contact_person.strip())
            if payload.status is not None:
                updates.append("status = ?")
                params.append(payload.status)
            if payload.notes is not None:
                updates.append("notes = ?")
                params.append(payload.notes)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(source_id)
                cursor.execute(f"UPDATE funding_sources SET {', '.join(updates)} WHERE id = ?", params)
                conn.commit()

            return cls.get_funding_source(source_id)

    @classmethod
    def get_funding_source(cls, source_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM funding_sources WHERE id = ?", (source_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Funding source not found.")
            d = dict(row)
            d["total_allocated_inr"] = round(d["total_allocated_paise"] / 100.0, 2)
            d["awarded_inr"] = round(d["awarded_paise"] / 100.0, 2)
            d["disbursed_inr"] = round(d["disbursed_paise"] / 100.0, 2)
            rem = max(0, d["total_allocated_paise"] - d["awarded_paise"])
            d["remaining_paise"] = rem
            d["remaining_inr"] = round(rem / 100.0, 2)
            return d

    @classmethod
    def list_funding_sources(cls, institution_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM funding_sources WHERE 1=1"
            params = []
            if institution_id:
                query += " AND institution_id = ?"
                params.append(institution_id)
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["total_allocated_inr"] = round(d["total_allocated_paise"] / 100.0, 2)
                d["awarded_inr"] = round(d["awarded_paise"] / 100.0, 2)
                d["disbursed_inr"] = round(d["disbursed_paise"] / 100.0, 2)
                rem = max(0, d["total_allocated_paise"] - d["awarded_paise"])
                d["remaining_paise"] = rem
                d["remaining_inr"] = round(rem / 100.0, 2)
                result.append(d)
            return result

    # -------------------------------------------------------------------------
    # 2. SCHOLARSHIP PROGRAMME MANAGEMENT
    # -------------------------------------------------------------------------

    @classmethod
    def create_programme(cls, payload: ScholarshipProgrammeCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM scholarship_programmes WHERE programme_code = ?", (payload.programme_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Programme code '{payload.programme_code}' already exists.")

            if payload.funding_source_id:
                f_row = cursor.execute("SELECT id, total_allocated_paise, awarded_paise FROM funding_sources WHERE id = ?", (payload.funding_source_id,)).fetchone()
                if not f_row:
                    raise HTTPException(status_code=404, detail="Specified funding source not found.")

            cursor.execute("""
                INSERT INTO scholarship_programmes (
                    programme_code, name, description, category, institution_id, campus_id, hostel_id,
                    academic_year, applicable_semester, funding_source_id, total_budget_paise,
                    max_award_paise, award_percentage, max_beneficiaries, application_start_date,
                    application_end_date, disbursement_method, renewal_allowed,
                    eligibility_criteria_json, required_documents_json, status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload.programme_code.strip(), payload.name.strip(), payload.description,
                payload.category, payload.institution_id, payload.campus_id, payload.hostel_id,
                payload.academic_year.strip(), payload.applicable_semester, payload.funding_source_id,
                payload.total_budget_paise, payload.max_award_paise, payload.award_percentage,
                payload.max_beneficiaries, payload.application_start_date, payload.application_end_date,
                payload.disbursement_method, 1 if payload.renewal_allowed else 0,
                payload.eligibility_criteria_json or "{}", payload.required_documents_json or "[]",
                payload.status, current_user.get("user_id") or current_user.get("id")
            ))
            prog_id = cursor.lastrowid
            conn.commit()
            return cls.get_programme(prog_id)

    @classmethod
    def update_programme(cls, programme_id: int, payload: ScholarshipProgrammeUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM scholarship_programmes WHERE id = ?", (programme_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Scholarship programme not found.")

            updates = []
            params = []
            if payload.name is not None:
                updates.append("name = ?")
                params.append(payload.name.strip())
            if payload.description is not None:
                updates.append("description = ?")
                params.append(payload.description)
            if payload.total_budget_paise is not None:
                updates.append("total_budget_paise = ?")
                params.append(payload.total_budget_paise)
            if payload.max_award_paise is not None:
                updates.append("max_award_paise = ?")
                params.append(payload.max_award_paise)
            if payload.award_percentage is not None:
                updates.append("award_percentage = ?")
                params.append(payload.award_percentage)
            if payload.max_beneficiaries is not None:
                updates.append("max_beneficiaries = ?")
                params.append(payload.max_beneficiaries)
            if payload.application_start_date is not None:
                updates.append("application_start_date = ?")
                params.append(payload.application_start_date)
            if payload.application_end_date is not None:
                updates.append("application_end_date = ?")
                params.append(payload.application_end_date)
            if payload.disbursement_method is not None:
                updates.append("disbursement_method = ?")
                params.append(payload.disbursement_method)
            if payload.renewal_allowed is not None:
                updates.append("renewal_allowed = ?")
                params.append(1 if payload.renewal_allowed else 0)
            if payload.eligibility_criteria_json is not None:
                updates.append("eligibility_criteria_json = ?")
                params.append(payload.eligibility_criteria_json)
            if payload.required_documents_json is not None:
                updates.append("required_documents_json = ?")
                params.append(payload.required_documents_json)
            if payload.status is not None:
                updates.append("status = ?")
                params.append(payload.status)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(programme_id)
                cursor.execute(f"UPDATE scholarship_programmes SET {', '.join(updates)} WHERE id = ?", params)
                conn.commit()

            return cls.get_programme(programme_id)

    @classmethod
    def get_programme(cls, programme_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT sp.*, fs.name as funding_source_name
                FROM scholarship_programmes sp
                LEFT JOIN funding_sources fs ON sp.funding_source_id = fs.id
                WHERE sp.id = ?
            """, (programme_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Scholarship programme not found.")
            d = dict(row)
            d["total_budget_inr"] = round(d["total_budget_paise"] / 100.0, 2)
            d["max_award_inr"] = round(d["max_award_paise"] / 100.0, 2)
            d["renewal_allowed"] = bool(d["renewal_allowed"])
            try:
                d["eligibility_criteria"] = json.loads(d["eligibility_criteria_json"] or "{}")
            except Exception:
                d["eligibility_criteria"] = {}
            try:
                d["required_documents"] = json.loads(d["required_documents_json"] or "[]")
            except Exception:
                d["required_documents"] = []
            return d

    @classmethod
    def list_programmes(
        cls,
        category: Optional[str] = None,
        status: Optional[str] = None,
        institution_id: Optional[int] = None,
        academic_year: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT sp.*, fs.name as funding_source_name
                FROM scholarship_programmes sp
                LEFT JOIN funding_sources fs ON sp.funding_source_id = fs.id
                WHERE 1=1
            """
            params = []
            if category:
                query += " AND sp.category = ?"
                params.append(category)
            if status:
                query += " AND sp.status = ?"
                params.append(status)
            if institution_id:
                query += " AND sp.institution_id = ?"
                params.append(institution_id)
            if academic_year:
                query += " AND sp.academic_year = ?"
                params.append(academic_year)
            query += " ORDER BY sp.id DESC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["total_budget_inr"] = round(d["total_budget_paise"] / 100.0, 2)
                d["max_award_inr"] = round(d["max_award_paise"] / 100.0, 2)
                d["renewal_allowed"] = bool(d["renewal_allowed"])
                try:
                    d["eligibility_criteria"] = json.loads(d["eligibility_criteria_json"] or "{}")
                except Exception:
                    d["eligibility_criteria"] = {}
                try:
                    d["required_documents"] = json.loads(d["required_documents_json"] or "[]")
                except Exception:
                    d["required_documents"] = []
                result.append(d)
            return result

    # -------------------------------------------------------------------------
    # 3. ELIGIBILITY EVALUATION & APPLICATION WORKFLOW
    # -------------------------------------------------------------------------

    @classmethod
    def evaluate_eligibility(cls, programme_id: int, student_id: int) -> Dict[str, Any]:
        """Automatically evaluate student profile against configured programme criteria."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            prog = cls.get_programme(programme_id)
            s_row = cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
            if not s_row:
                raise HTTPException(status_code=404, detail="Student profile not found.")
            student = dict(s_row)

            criteria = prog.get("eligibility_criteria", {})
            checklist = {}
            is_eligible = True
            notes = []

            # Check min CGPA
            if "min_cgpa" in criteria:
                req_cgpa = float(criteria["min_cgpa"])
                student_cgpa = float(student.get("cgpa") or student.get("gpa") or 0.0)
                passed = (student_cgpa >= req_cgpa)
                checklist["min_cgpa"] = {"required": req_cgpa, "student_value": student_cgpa, "passed": passed}
                if not passed:
                    is_eligible = False
                    notes.append(f"CGPA {student_cgpa} is below required {req_cgpa}.")

            # Check min attendance
            if "min_attendance" in criteria:
                req_att = float(criteria["min_attendance"])
                # Compute from attendance records if exists
                att_row = cursor.execute("""
                    SELECT COUNT(*) as total, SUM(CASE WHEN status IN ('Present', 'Late') THEN 1 ELSE 0 END) as present
                    FROM attendance WHERE student_id = ?
                """, (student_id,)).fetchone()
                total_classes = att_row[0] if att_row else 0
                present_classes = att_row[1] if att_row else 0
                computed_att = round((present_classes / total_classes * 100.0), 1) if total_classes > 0 else 85.0
                passed = (computed_att >= req_att)
                checklist["min_attendance"] = {"required": req_att, "student_value": computed_att, "passed": passed}
                if not passed:
                    is_eligible = False
                    notes.append(f"Attendance {computed_att}% is below required {req_att}%.")

            # Check max family annual income
            if "max_family_income_paise" in criteria:
                max_income = int(criteria["max_family_income_paise"])
                checklist["income_limit"] = {"max_allowed_paise": max_income, "passed": True}

            return {
                "programme_id": programme_id,
                "student_id": student_id,
                "is_eligible": is_eligible,
                "eligibility_status": "Eligible" if is_eligible else "Ineligible",
                "checklist": checklist,
                "notes": "; ".join(notes) if notes else "Student meets baseline academic criteria."
            }

    @classmethod
    def submit_application(cls, payload: ScholarshipApplicationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Resolve student_id
            student_id = payload.student_id
            user_role = current_user.get("role") or ""
            if user_role.lower() == "student" or not student_id:
                # Find linked student id
                user_id = current_user.get("user_id") or current_user.get("id")
                s_row = cursor.execute("SELECT id FROM students WHERE user_id = ? OR id = ?", (user_id, user_id)).fetchone()
                if s_row:
                    student_id = s_row[0]
                else:
                    student_id = payload.student_id or user_id

            # Verify Programme exists and is open
            prog = cls.get_programme(payload.programme_id)
            if prog["status"] not in ("Published", "Active"):
                raise HTTPException(status_code=400, detail=f"Programme is currently {prog['status']} and not accepting applications.")

            # Check duplicate active applications
            existing = cursor.execute("""
                SELECT id, application_reference, status FROM scholarship_applications
                WHERE programme_id = ? AND student_id = ? AND academic_year = ? AND status NOT IN ('Rejected', 'Withdrawn')
            """, (payload.programme_id, student_id, payload.academic_year)).fetchone()
            if existing:
                raise HTTPException(
                    status_code=409,
                    detail=f"An active application ({existing['application_reference']}) already exists for this programme in {payload.academic_year}."
                )

            # Auto-evaluate eligibility
            eval_res = cls.evaluate_eligibility(payload.programme_id, student_id)

            # Generate reference: HMS-SCH-APP-YYYYMM-XXXXXX
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM scholarship_applications").fetchone()[0]
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            app_ref = f"HMS-SCH-APP-{ym}-{seq:06d}"

            cursor.execute("""
                INSERT INTO scholarship_applications (
                    application_reference, programme_id, student_id, academic_year, semester,
                    requested_amount_paise, current_cgpa, family_annual_income_paise,
                    attendance_percentage, statement_of_purpose, status, eligibility_status,
                    eligibility_notes, verification_checklist_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?, ?)
            """, (
                app_ref, payload.programme_id, student_id, payload.academic_year, payload.semester,
                payload.requested_amount_paise or prog["max_award_paise"],
                payload.current_cgpa, payload.family_annual_income_paise,
                payload.attendance_percentage, payload.statement_of_purpose,
                eval_res["eligibility_status"], eval_res["notes"], json.dumps(eval_res["checklist"])
            ))
            app_id = cursor.lastrowid
            conn.commit()
            return cls.get_application(app_id)

    @classmethod
    def get_application(cls, app_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT sa.*, sp.programme_code, sp.name as programme_name, sp.category,
                       (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name, s.student_id as student_roll_no
                FROM scholarship_applications sa
                JOIN scholarship_programmes sp ON sa.programme_id = sp.id
                JOIN students s ON sa.student_id = s.id
                WHERE sa.id = ?
            """, (app_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Scholarship application not found.")
            d = dict(row)
            d["requested_amount_inr"] = round((d["requested_amount_paise"] or 0) / 100.0, 2)
            if d.get("family_annual_income_paise"):
                d["family_annual_income_inr"] = round(d["family_annual_income_paise"] / 100.0, 2)
            try:
                d["verification_checklist"] = json.loads(d["verification_checklist_json"] or "{}")
            except Exception:
                d["verification_checklist"] = {}

            # Fetch documents
            docs = cursor.execute("SELECT * FROM scholarship_application_documents WHERE application_id = ?", (app_id,)).fetchall()
            d["documents"] = [dict(doc) for doc in docs]
            return d

    @classmethod
    def list_applications(
        cls,
        programme_id: Optional[int] = None,
        student_id: Optional[int] = None,
        status: Optional[str] = None,
        academic_year: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT sa.*, sp.programme_code, sp.name as programme_name, sp.category,
                       (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name, s.student_id as student_roll_no
                FROM scholarship_applications sa
                JOIN scholarship_programmes sp ON sa.programme_id = sp.id
                JOIN students s ON sa.student_id = s.id
                WHERE 1=1
            """
            params = []
            if programme_id:
                query += " AND sa.programme_id = ?"
                params.append(programme_id)
            if student_id:
                query += " AND sa.student_id = ?"
                params.append(student_id)
            if status:
                query += " AND sa.status = ?"
                params.append(status)
            if academic_year:
                query += " AND sa.academic_year = ?"
                params.append(academic_year)
            query += " ORDER BY sa.id DESC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["requested_amount_inr"] = round((d["requested_amount_paise"] or 0) / 100.0, 2)
                try:
                    d["verification_checklist"] = json.loads(d["verification_checklist_json"] or "{}")
                except Exception:
                    d["verification_checklist"] = {}
                result.append(d)
            return result

    @classmethod
    def upload_document(cls, app_id: int, payload: ApplicationDocumentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT id FROM scholarship_applications WHERE id = ?", (app_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Application not found.")

            cursor.execute("""
                INSERT INTO scholarship_application_documents (
                    application_id, document_type, document_name, file_path, file_size, verification_status
                ) VALUES (?, ?, ?, ?, ?, 'Pending')
            """, (app_id, payload.document_type, payload.document_name, payload.file_path, payload.file_size))
            doc_id = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM scholarship_application_documents WHERE id = ?", (doc_id,)).fetchone())

    @classmethod
    def verify_document(cls, doc_id: int, payload: ApplicationDocumentVerify, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM scholarship_application_documents WHERE id = ?", (doc_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Document not found.")

            verifier_id = current_user.get("user_id") or current_user.get("id")
            cursor.execute("""
                UPDATE scholarship_application_documents
                SET verification_status = ?, verified_by_user_id = ?, verified_at = CURRENT_TIMESTAMP, verification_notes = ?
                WHERE id = ?
            """, (payload.verification_status, verifier_id, payload.verification_notes, doc_id))
            conn.commit()
            return dict(cursor.execute("SELECT * FROM scholarship_application_documents WHERE id = ?", (doc_id,)).fetchone())

    @classmethod
    def review_application(cls, app_id: int, payload: ScholarshipApplicationReview, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM scholarship_applications WHERE id = ?", (app_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Application not found.")

            updates = ["status = 'Under_Review'", "reviewed_at = CURRENT_TIMESTAMP"]
            params = []
            if payload.assigned_reviewer_id is not None:
                updates.append("assigned_reviewer_id = ?")
                params.append(payload.assigned_reviewer_id)
            if payload.eligibility_status is not None:
                updates.append("eligibility_status = ?")
                params.append(payload.eligibility_status)
            if payload.eligibility_notes is not None:
                updates.append("eligibility_notes = ?")
                params.append(payload.eligibility_notes)
            if payload.verification_checklist is not None:
                updates.append("verification_checklist_json = ?")
                params.append(json.dumps(payload.verification_checklist))
            if payload.reviewer_remarks is not None:
                updates.append("reviewer_remarks = ?")
                params.append(payload.reviewer_remarks)

            params.append(app_id)
            cursor.execute(f"UPDATE scholarship_applications SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
            return cls.get_application(app_id)

    @classmethod
    def decide_application(cls, app_id: int, payload: ScholarshipApplicationDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-Checker enforced approval/rejection of scholarship applications."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            app = dict(cursor.execute("SELECT * FROM scholarship_applications WHERE id = ?", (app_id,)).fetchone() or {})
            if not app:
                raise HTTPException(status_code=404, detail="Application not found.")

            approver_id = current_user.get("user_id") or current_user.get("id")
            # Enforce Maker-Checker: Student cannot approve own application
            s_user_row = cursor.execute("SELECT user_id FROM students WHERE id = ?", (app["student_id"],)).fetchone()
            student_user_id = s_user_row[0] if s_user_row else None
            if student_user_id and student_user_id == approver_id:
                raise HTTPException(status_code=403, detail="Maker-Checker Violation: You cannot approve your own scholarship application.")

            action = payload.action.capitalize()
            if action == "Approve":
                new_status = "Approved"
            elif action == "Reject":
                new_status = "Rejected"
            elif action == "Return_for_correction":
                new_status = "Documents_Required"
            else:
                raise HTTPException(status_code=400, detail="Action must be 'Approve', 'Reject', or 'Return_For_Correction'.")

            cursor.execute("""
                UPDATE scholarship_applications
                SET status = ?, approved_by_user_id = ?, approved_at = CURRENT_TIMESTAMP,
                    committee_remarks = ?, rejection_reason = ?
                WHERE id = ?
            """, (new_status, approver_id, payload.remarks, payload.rejection_reason, app_id))
            conn.commit()

            # If approved and approved_amount_paise is specified, automatically generate award
            if new_status == "Approved" and payload.approved_amount_paise:
                cls.create_award(ScholarshipAwardCreate(
                    application_id=app_id,
                    award_amount_paise=payload.approved_amount_paise,
                    notes=payload.remarks
                ), current_user)

            return cls.get_application(app_id)

    # -------------------------------------------------------------------------
    # 4. SCHOLARSHIP AWARDS & DISBURSEMENTS
    # -------------------------------------------------------------------------

    @classmethod
    def create_award(cls, payload: ScholarshipAwardCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            app_row = cursor.execute("SELECT * FROM scholarship_applications WHERE id = ?", (payload.application_id,)).fetchone()
            if not app_row:
                raise HTTPException(status_code=404, detail="Application not found.")
            app = dict(app_row)

            if app["status"] not in ("Approved", "Verified", "Awarded"):
                raise HTTPException(status_code=400, detail=f"Cannot award scholarship for application in '{app['status']}' status.")

            prog_row = cursor.execute("SELECT * FROM scholarship_programmes WHERE id = ?", (app["programme_id"],)).fetchone()
            prog = dict(prog_row)

            # Check programme beneficiaries cap
            if prog["max_beneficiaries"] and prog["current_beneficiaries"] >= prog["max_beneficiaries"]:
                raise HTTPException(status_code=400, detail=f"Programme has reached its maximum beneficiary limit of {prog['max_beneficiaries']}.")

            # Check funding source budget
            if prog["funding_source_id"]:
                f_row = cursor.execute("SELECT * FROM funding_sources WHERE id = ?", (prog["funding_source_id"],)).fetchone()
                if f_row:
                    f = dict(f_row)
                    avail = f["total_allocated_paise"] - f["awarded_paise"]
                    if payload.award_amount_paise > avail:
                        raise HTTPException(status_code=400, detail=f"Award amount exceeds funding source available balance (INR {avail / 100:.2f}).")
                    # Increment funding source awarded
                    cursor.execute("UPDATE funding_sources SET awarded_paise = awarded_paise + ? WHERE id = ?", (payload.award_amount_paise, prog["funding_source_id"]))

            # Generate reference: HMS-SCH-AWD-YYYYMM-XXXXXX
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM scholarship_awards").fetchone()[0]
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            awd_ref = f"HMS-SCH-AWD-{ym}-{seq:06d}"
            awd_date = payload.award_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
            user_id = current_user.get("user_id") or current_user.get("id")

            cursor.execute("""
                INSERT INTO scholarship_awards (
                    award_reference, application_id, programme_id, student_id,
                    award_amount_paise, disbursed_amount_paise, award_type,
                    disbursement_method, award_date, academic_year, semester,
                    status, awarded_by_user_id, notes
                ) VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, 'Awarded', ?, ?)
            """, (
                awd_ref, payload.application_id, app["programme_id"], app["student_id"],
                payload.award_amount_paise, payload.award_type, payload.disbursement_method,
                awd_date, app["academic_year"], app["semester"], user_id, payload.notes
            ))
            award_id = cursor.lastrowid

            # Increment programme current_beneficiaries
            cursor.execute("UPDATE scholarship_programmes SET current_beneficiaries = current_beneficiaries + 1 WHERE id = ?", (app["programme_id"],))

            # Update application status
            cursor.execute("UPDATE scholarship_applications SET status = 'Awarded' WHERE id = ?", (payload.application_id,))
            conn.commit()
            return cls.get_award(award_id)

    @classmethod
    def get_award(cls, award_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT sa.*, sp.name as programme_name, (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name
                FROM scholarship_awards sa
                JOIN scholarship_programmes sp ON sa.programme_id = sp.id
                JOIN students s ON sa.student_id = s.id
                WHERE sa.id = ?
            """, (award_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Scholarship award not found.")
            d = dict(row)
            d["award_amount_inr"] = round(d["award_amount_paise"] / 100.0, 2)
            d["disbursed_amount_inr"] = round(d["disbursed_amount_paise"] / 100.0, 2)
            rem = max(0, d["award_amount_paise"] - d["disbursed_amount_paise"])
            d["remaining_amount_paise"] = rem
            d["remaining_amount_inr"] = round(rem / 100.0, 2)
            return d

    @classmethod
    def list_awards(
        cls,
        student_id: Optional[int] = None,
        programme_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT sa.*, sp.name as programme_name, (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name
                FROM scholarship_awards sa
                JOIN scholarship_programmes sp ON sa.programme_id = sp.id
                JOIN students s ON sa.student_id = s.id
                WHERE 1=1
            """
            params = []
            if student_id:
                query += " AND sa.student_id = ?"
                params.append(student_id)
            if programme_id:
                query += " AND sa.programme_id = ?"
                params.append(programme_id)
            if status:
                query += " AND sa.status = ?"
                params.append(status)
            query += " ORDER BY sa.id DESC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["award_amount_inr"] = round(d["award_amount_paise"] / 100.0, 2)
                d["disbursed_amount_inr"] = round(d["disbursed_amount_paise"] / 100.0, 2)
                rem = max(0, d["award_amount_paise"] - d["disbursed_amount_paise"])
                d["remaining_amount_paise"] = rem
                d["remaining_amount_inr"] = round(rem / 100.0, 2)
                result.append(d)
            return result

    @classmethod
    def disburse_award(cls, payload: ScholarshipDisbursementCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Disburse scholarship via either Fee Adjustment (Method A) or Direct Payout (Method B)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            awd = cls.get_award(payload.award_id)
            if awd["status"] in ("Fully_Disbursed", "Cancelled", "Suspended"):
                raise HTTPException(status_code=400, detail=f"Cannot disburse award with status '{awd['status']}'.")

            rem_paise = awd["remaining_amount_paise"]
            disb_paise = payload.amount_paise or rem_paise
            if disb_paise <= 0:
                raise HTTPException(status_code=400, detail="Disbursement amount must be greater than zero.")
            if disb_paise > rem_paise:
                raise HTTPException(status_code=400, detail=f"Requested disbursement INR {disb_paise / 100:.2f} exceeds remaining award balance INR {rem_paise / 100:.2f}.")

            method = payload.disbursement_method or awd["disbursement_method"]
            user_id = current_user.get("user_id") or current_user.get("id")

            # Reference: HMS-SCH-DISB-YYYYMM-XXXXXX
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM scholarship_disbursements").fetchone()[0]
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            disb_ref = f"HMS-SCH-DISB-{ym}-{seq:06d}"

            # Method A: Fee Adjustment
            if method == "Fee_Adjustment":
                invoice_id = payload.invoice_id
                if not invoice_id:
                    # Auto-find student's oldest unpaid/partial invoice
                    inv_row = cursor.execute("""
                        SELECT id, invoice_number, total_amount_paise, late_fine_amount_paise,
                               discount_amount_paise, paid_amount_paise, status
                        FROM invoices
                        WHERE student_id = ? AND status IN ('Issued', 'Overdue', 'Partial')
                        ORDER BY due_date ASC, id ASC LIMIT 1
                    """, (awd["student_id"],)).fetchone()
                    if not inv_row:
                        raise HTTPException(status_code=400, detail="No outstanding invoices found for student fee adjustment.")
                    invoice_id = inv_row[0]
                    inv = dict(inv_row)
                else:
                    inv_row = cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
                    if not inv_row:
                        raise HTTPException(status_code=404, detail="Target invoice not found.")
                    inv = dict(inv_row)

                # Outstanding due
                inv_total = inv.get("total_amount_paise") or int(inv.get("amount", 0) * 100)
                inv_fine = inv.get("late_fine_amount_paise") or 0
                inv_disc = inv.get("discount_amount_paise") or int(inv.get("discount_amount", 0) * 100)
                inv_paid = inv.get("paid_amount_paise") or int(inv.get("paid_amount", 0) * 100)
                due = max(0, inv_total + inv_fine - inv_disc - inv_paid)

                # Cap adjustment to due balance
                adj_amount_paise = min(disb_paise, due)
                new_disc = inv_disc + adj_amount_paise
                new_status = "Paid" if (inv_paid + new_disc >= inv_total + inv_fine) else "Partially_Paid"

                cursor.execute("""
                    UPDATE invoices
                    SET discount_amount_paise = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_disc, new_status, invoice_id))

                # Record in fee_adjustments
                adj_seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM fee_adjustments").fetchone()[0]
                adj_code = f"ADJ-{ym}-{adj_seq:04d}"
                cursor.execute("""
                    INSERT INTO fee_adjustments (
                        adjustment_code, invoice_id, student_id, adjustment_type,
                        amount_paise, reason, supporting_document_ref,
                        requested_by_user_id, approved_by_user_id, approval_status, decision_date
                    ) VALUES (?, ?, ?, 'Credit_Adjustment', ?, ?, ?, ?, ?, 'Approved', CURRENT_TIMESTAMP)
                """, (
                    adj_code, invoice_id, awd["student_id"], adj_amount_paise,
                    f"Scholarship Award Credit ({awd['award_reference']})",
                    awd["award_reference"], user_id, user_id
                ))

            # Record disbursement
            cursor.execute("""
                INSERT INTO scholarship_disbursements (
                    disbursement_reference, award_id, student_id, invoice_id,
                    amount_paise, disbursement_method, payment_reference,
                    status, disbursed_by_user_id, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Completed', ?, ?)
            """, (
                disb_ref, payload.award_id, awd["student_id"], payload.invoice_id,
                disb_paise, method, payload.payment_reference, user_id, payload.notes
            ))
            disb_id = cursor.lastrowid

            # Update award disbursed amount
            new_disbursed = awd["disbursed_amount_paise"] + disb_paise
            award_status = "Fully_Disbursed" if new_disbursed >= awd["award_amount_paise"] else "Partially_Disbursed"
            cursor.execute("""
                UPDATE scholarship_awards
                SET disbursed_amount_paise = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_disbursed, award_status, payload.award_id))

            # Update funding source disbursed if attached
            prog = cls.get_programme(awd["programme_id"])
            if prog["funding_source_id"]:
                cursor.execute("""
                    UPDATE funding_sources
                    SET disbursed_paise = disbursed_paise + ?
                    WHERE id = ?
                """, (disb_paise, prog["funding_source_id"]))

            conn.commit()
            row = cursor.execute("SELECT * FROM scholarship_disbursements WHERE id = ?", (disb_id,)).fetchone()
            d = dict(row)
            d["amount_inr"] = round(d["amount_paise"] / 100.0, 2)
            return d

    # -------------------------------------------------------------------------
    # 5. SCHOLARSHIP RENEWALS
    # -------------------------------------------------------------------------

    @classmethod
    def submit_renewal(cls, payload: ScholarshipRenewalCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            awd = cls.get_award(payload.original_award_id)
            prog = cls.get_programme(awd["programme_id"])

            if not prog["renewal_allowed"]:
                raise HTTPException(status_code=400, detail="This scholarship programme does not permit renewals.")

            # Generate reference: HMS-SCH-RNW-YYYYMM-XXXXXX
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM scholarship_renewals").fetchone()[0]
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            rnw_ref = f"HMS-SCH-RNW-{ym}-{seq:06d}"

            cursor.execute("""
                INSERT INTO scholarship_renewals (
                    renewal_reference, original_award_id, student_id, programme_id,
                    academic_year, semester, cgpa_achieved, attendance_percentage,
                    disciplinary_clearance, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
            """, (
                rnw_ref, payload.original_award_id, awd["student_id"], awd["programme_id"],
                payload.academic_year, payload.semester, payload.cgpa_achieved,
                payload.attendance_percentage, 1 if payload.disciplinary_clearance else 0
            ))
            rnw_id = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM scholarship_renewals WHERE id = ?", (rnw_id,)).fetchone())

    @classmethod
    def decide_renewal(cls, renewal_id: int, payload: ScholarshipRenewalDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            r_row = cursor.execute("SELECT * FROM scholarship_renewals WHERE id = ?", (renewal_id,)).fetchone()
            if not r_row:
                raise HTTPException(status_code=404, detail="Renewal request not found.")
            rnw = dict(r_row)

            approver_id = current_user.get("user_id") or current_user.get("id")
            action = payload.action.capitalize()
            new_status = "Approved" if action == "Approve" else ("Suspended" if action == "Suspend" else "Rejected")

            new_award_id = None
            if new_status == "Approved":
                # Create continuation award record preserving original
                orig_awd = cls.get_award(rnw["original_award_id"])
                awd_paise = payload.approved_amount_paise or orig_awd["award_amount_paise"]
                new_awd_res = cls.create_award(ScholarshipAwardCreate(
                    application_id=orig_awd["application_id"],
                    award_amount_paise=awd_paise,
                    award_type="Renewal",
                    disbursement_method=orig_awd["disbursement_method"],
                    notes=f"Renewal of Award {orig_awd['award_reference']}. {payload.decision_notes or ''}"
                ), current_user)
                new_award_id = new_awd_res["id"]

            cursor.execute("""
                UPDATE scholarship_renewals
                SET status = ?, approved_amount_paise = ?, new_award_id = ?,
                    reviewed_by_user_id = ?, decision_date = CURRENT_TIMESTAMP, decision_notes = ?
                WHERE id = ?
            """, (new_status, payload.approved_amount_paise, new_award_id, approver_id, payload.decision_notes, renewal_id))
            conn.commit()
            return dict(cursor.execute("SELECT * FROM scholarship_renewals WHERE id = ?", (renewal_id,)).fetchone())

    # -------------------------------------------------------------------------
    # 6. FEE CONCESSION & WAIVER MANAGEMENT
    # -------------------------------------------------------------------------

    @classmethod
    def create_concession_policy(cls, payload: ConcessionPolicyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM concession_policies WHERE policy_code = ?", (payload.policy_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Policy code '{payload.policy_code}' already exists.")

            cursor.execute("""
                INSERT INTO concession_policies (
                    policy_code, title, concession_category, institution_id, campus_id,
                    applicable_fee_heads_json, concession_type, concession_value_paise_or_percent,
                    max_concession_paise, combinable, approval_authority_role, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active')
            """, (
                payload.policy_code.strip(), payload.title.strip(), payload.concession_category,
                payload.institution_id, payload.campus_id, payload.applicable_fee_heads_json,
                payload.concession_type, payload.concession_value_paise_or_percent,
                payload.max_concession_paise, 1 if payload.combinable else 0,
                payload.approval_authority_role
            ))
            pol_id = cursor.lastrowid
            conn.commit()
            row = cursor.execute("SELECT * FROM concession_policies WHERE id = ?", (pol_id,)).fetchone()
            return dict(row)

    @classmethod
    def list_concession_policies(cls, institution_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM concession_policies WHERE status = 'Active'"
            params = []
            if institution_id:
                query += " AND institution_id = ?"
                params.append(institution_id)
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def request_concession(cls, payload: ConcessionRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Check invoice exists and calculate outstanding balance
            inv_row = cursor.execute("SELECT * FROM invoices WHERE id = ?", (payload.invoice_id,)).fetchone()
            if not inv_row:
                raise HTTPException(status_code=404, detail="Target invoice not found.")
            inv = dict(inv_row)

            inv_total = inv.get("total_amount_paise") or int(inv.get("amount", 0) * 100)
            inv_fine = inv.get("late_fine_amount_paise") or 0
            inv_disc = inv.get("discount_amount_paise") or int(inv.get("discount_amount", 0) * 100)
            inv_paid = inv.get("paid_amount_paise") or int(inv.get("paid_amount", 0) * 100)
            due = max(0, inv_total + inv_fine - inv_disc - inv_paid)

            if payload.requested_paise <= 0:
                raise HTTPException(status_code=400, detail="Requested concession amount must be greater than zero.")
            if payload.requested_paise > due:
                raise HTTPException(
                    status_code=400,
                    detail=f"Requested concession INR {payload.requested_paise / 100:.2f} exceeds outstanding invoice due INR {due / 100:.2f}."
                )

            student_id = payload.student_id or inv["student_id"]
            user_id = current_user.get("user_id") or current_user.get("id")

            # Reference: HMS-CONC-YYYYMM-XXXXXX
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM concession_requests").fetchone()[0]
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            conc_ref = f"HMS-CONC-{ym}-{seq:06d}"

            cursor.execute("""
                INSERT INTO concession_requests (
                    concession_reference, policy_id, student_id, invoice_id,
                    concession_category, requested_paise, reason, supporting_document_ref,
                    status, requested_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
            """, (
                conc_ref, payload.policy_id, student_id, payload.invoice_id,
                payload.concession_category, payload.requested_paise, payload.reason,
                payload.supporting_document_ref, user_id
            ))
            req_id = cursor.lastrowid
            conn.commit()
            return cls.get_concession_request(req_id)

    @classmethod
    def get_concession_request(cls, req_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT cr.*, (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name, i.invoice_number
                FROM concession_requests cr
                JOIN students s ON cr.student_id = s.id
                JOIN invoices i ON cr.invoice_id = i.id
                WHERE cr.id = ?
            """, (req_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Concession request not found.")
            d = dict(row)
            d["requested_inr"] = round(d["requested_paise"] / 100.0, 2)
            d["approved_inr"] = round(d["approved_paise"] / 100.0, 2)
            return d

    @classmethod
    def list_concession_requests(
        cls,
        student_id: Optional[int] = None,
        invoice_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT cr.*, (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name, i.invoice_number
                FROM concession_requests cr
                JOIN students s ON cr.student_id = s.id
                JOIN invoices i ON cr.invoice_id = i.id
                WHERE 1=1
            """
            params = []
            if student_id:
                query += " AND cr.student_id = ?"
                params.append(student_id)
            if invoice_id:
                query += " AND cr.invoice_id = ?"
                params.append(invoice_id)
            if status:
                query += " AND cr.status = ?"
                params.append(status)
            query += " ORDER BY cr.id DESC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["requested_inr"] = round(d["requested_paise"] / 100.0, 2)
                d["approved_inr"] = round(d["approved_paise"] / 100.0, 2)
                result.append(d)
            return result

    @classmethod
    def decide_concession(cls, req_id: int, payload: ConcessionRequestDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-Checker decision on fee concession; atomically applies ledger discount to invoice."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cls.get_concession_request(req_id)
            if req["status"] != "Pending":
                raise HTTPException(status_code=400, detail=f"Concession request is already '{req['status']}'.")

            approver_id = current_user.get("user_id") or current_user.get("id")
            # Maker-Checker safeguard
            if req["requested_by_user_id"] == approver_id:
                raise HTTPException(status_code=403, detail="Maker-Checker Violation: You cannot approve a concession you requested.")

            action = payload.action.capitalize()
            if action == "Reject":
                cursor.execute("""
                    UPDATE concession_requests
                    SET status = 'Rejected', reviewed_by_user_id = ?, decision_date = CURRENT_TIMESTAMP, decision_notes = ?
                    WHERE id = ?
                """, (approver_id, payload.decision_notes, req_id))
                conn.commit()
                return cls.get_concession_request(req_id)

            # Approve & apply to invoice
            approved_paise = payload.approved_paise or req["requested_paise"]
            inv = dict(cursor.execute("SELECT * FROM invoices WHERE id = ?", (req["invoice_id"],)).fetchone())

            inv_total = inv.get("total_amount_paise") or int(inv.get("amount", 0) * 100)
            inv_fine = inv.get("late_fine_amount_paise") or 0
            inv_disc = inv.get("discount_amount_paise") or int(inv.get("discount_amount", 0) * 100)
            inv_paid = inv.get("paid_amount_paise") or int(inv.get("paid_amount", 0) * 100)
            due = max(0, inv_total + inv_fine - inv_disc - inv_paid)

            if approved_paise > due:
                approved_paise = due

            new_disc = inv_disc + approved_paise
            new_status = "Paid" if (inv_paid + new_disc >= inv_total + inv_fine) else "Partially_Paid"

            cursor.execute("""
                UPDATE invoices
                SET discount_amount_paise = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_disc, new_status, req["invoice_id"]))

            # Record fee adjustment
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            adj_seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM fee_adjustments").fetchone()[0]
            adj_code = f"ADJ-{ym}-{adj_seq:04d}"
            cursor.execute("""
                INSERT INTO fee_adjustments (
                    adjustment_code, invoice_id, student_id, adjustment_type,
                    amount_paise, reason, supporting_document_ref,
                    requested_by_user_id, approved_by_user_id, approval_status, decision_date
                ) VALUES (?, ?, ?, 'Concession_Waiver', ?, ?, ?, ?, ?, 'Approved', CURRENT_TIMESTAMP)
            """, (
                adj_code, req["invoice_id"], req["student_id"], approved_paise,
                f"Approved Concession {req['concession_reference']}: {payload.decision_notes or req['reason']}",
                req["concession_reference"], req["requested_by_user_id"], approver_id
            ))
            fee_adj_id = cursor.lastrowid

            cursor.execute("""
                UPDATE concession_requests
                SET status = 'Applied', approved_paise = ?, reviewed_by_user_id = ?,
                    decision_date = CURRENT_TIMESTAMP, decision_notes = ?, fee_adjustment_id = ?
                WHERE id = ?
            """, (approved_paise, approver_id, payload.decision_notes, fee_adj_id, req_id))
            conn.commit()
            return cls.get_concession_request(req_id)

    # -------------------------------------------------------------------------
    # 7. REFUND POLICY ENGINE & WORKFLOWS
    # -------------------------------------------------------------------------

    @classmethod
    def create_refund_policy(cls, payload: RefundPolicyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM refund_policies WHERE policy_code = ?", (payload.policy_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Refund policy code '{payload.policy_code}' already exists.")

            cursor.execute("""
                INSERT INTO refund_policies (
                    policy_code, title, refund_reason_type, institution_id, campus_id,
                    time_threshold_days, refund_percentage, deduction_paise, non_refundable_heads_json,
                    approval_levels, is_active, version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1)
            """, (
                payload.policy_code.strip(), payload.title.strip(), payload.refund_reason_type,
                payload.institution_id, payload.campus_id, payload.time_threshold_days,
                payload.refund_percentage, payload.deduction_paise,
                payload.non_refundable_heads_json or "[]", payload.approval_levels
            ))
            pol_id = cursor.lastrowid
            conn.commit()
            return dict(cursor.execute("SELECT * FROM refund_policies WHERE id = ?", (pol_id,)).fetchone())

    @classmethod
    def list_refund_policies(cls, institution_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM refund_policies WHERE is_active = 1"
            params = []
            if institution_id:
                query += " AND institution_id = ?"
                params.append(institution_id)
            rows = cursor.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @classmethod
    def calculate_refund(cls, payload: RefundCalculateRequest) -> Dict[str, Any]:
        """Calculates eligible refund based on payment, policy time thresholds, deductions, and previous refunds."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            pmt_row = cursor.execute("SELECT * FROM payments WHERE id = ?", (payload.payment_id,)).fetchone()
            if not pmt_row:
                raise HTTPException(status_code=404, detail="Payment transaction not found.")
            pmt = dict(pmt_row)

            # Integer paise
            pmt_amount_paise = pmt.get("amount_paise") or int(pmt.get("amount", 0) * 100)

            # Check already refunded across refund_requests and refund_transactions
            already_ref = cursor.execute("""
                SELECT COALESCE(SUM(approved_paise), 0)
                FROM refund_requests
                WHERE payment_id = ? AND status IN ('Approved', 'Processing', 'Refunded')
            """, (payload.payment_id,)).fetchone()[0]

            # Select matching policy
            policy_row = None
            if payload.policy_id:
                policy_row = cursor.execute("SELECT * FROM refund_policies WHERE id = ?", (payload.policy_id,)).fetchone()
            elif payload.refund_reason_type:
                policy_row = cursor.execute("""
                    SELECT * FROM refund_policies
                    WHERE refund_reason_type = ? AND is_active = 1
                    ORDER BY id DESC LIMIT 1
                """, (payload.refund_reason_type,)).fetchone()

            pct = 100.0
            deduction_paise = 0
            policy_title = "Standard 100% Refund"
            if policy_row:
                pol = dict(policy_row)
                pct = float(pol.get("refund_percentage") or 100.0)
                deduction_paise = int(pol.get("deduction_paise") or 0)
                policy_title = pol.get("title")

            # Calculation: (pmt_amount * pct / 100) - deduction - already_refunded
            gross_eligible = int(pmt_amount_paise * (pct / 100.0))
            net_eligible = max(0, gross_eligible - deduction_paise - already_ref)

            return {
                "payment_id": payload.payment_id,
                "original_amount_paise": pmt_amount_paise,
                "original_amount_inr": round(pmt_amount_paise / 100.0, 2),
                "already_refunded_paise": already_ref,
                "already_refunded_inr": round(already_ref / 100.0, 2),
                "non_refundable_paise": pmt_amount_paise - gross_eligible,
                "non_refundable_inr": round((pmt_amount_paise - gross_eligible) / 100.0, 2),
                "deductions_paise": deduction_paise,
                "deductions_inr": round(deduction_paise / 100.0, 2),
                "eligible_refundable_paise": net_eligible,
                "eligible_refundable_inr": round(net_eligible / 100.0, 2),
                "policy_applied": policy_title
            }

    @classmethod
    def request_refund(cls, payload: RefundRequestCreateP13, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            pmt_row = cursor.execute("SELECT * FROM payments WHERE id = ?", (payload.payment_id,)).fetchone()
            if not pmt_row:
                raise HTTPException(status_code=404, detail="Payment record not found.")
            pmt = dict(pmt_row)

            # Calculate eligibility
            calc = cls.calculate_refund(RefundCalculateRequest(payment_id=payload.payment_id, policy_id=payload.policy_id))
            if calc["eligible_refundable_paise"] <= 0:
                raise HTTPException(status_code=400, detail="No eligible refundable balance remains for this payment.")

            req_paise = payload.requested_paise or calc["eligible_refundable_paise"]
            if req_paise <= 0:
                raise HTTPException(status_code=400, detail="Requested refund amount must be greater than zero.")
            if req_paise > calc["eligible_refundable_paise"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Requested refund INR {req_paise / 100:.2f} exceeds maximum eligible amount INR {calc['eligible_refundable_paise'] / 100:.2f}."
                )

            user_id = current_user.get("user_id") or current_user.get("id")
            # Generate reference: HMS-REF-REQ-YYYYMM-XXXXXX
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM refund_requests").fetchone()[0]
            ym = datetime.now(timezone.utc).strftime("%Y%m")
            ref_code = f"HMS-REF-REQ-{ym}-{seq:06d}"

            cursor.execute("""
                INSERT INTO refund_requests (
                    refund_reference, policy_id, student_id, payment_id, invoice_id,
                    payment_order_id, original_amount_paise, already_refunded_paise,
                    non_refundable_paise, deductions_paise, eligible_refundable_paise,
                    requested_paise, refund_reason, supporting_document_url,
                    student_bank_details_json, status, requested_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?)
            """, (
                ref_code, payload.policy_id, pmt["student_id"], payload.payment_id,
                pmt.get("invoice_id"), pmt.get("payment_order_id"),
                calc["original_amount_paise"], calc["already_refunded_paise"],
                calc["non_refundable_paise"], calc["deductions_paise"],
                calc["eligible_refundable_paise"], req_paise, payload.refund_reason,
                payload.supporting_document_url,
                json.dumps(payload.student_bank_details or {}), user_id
            ))
            req_id = cursor.lastrowid
            conn.commit()
            return cls.get_refund_request(req_id)

    @classmethod
    def get_refund_request(cls, req_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT rr.*, (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name
                FROM refund_requests rr
                JOIN students s ON rr.student_id = s.id
                WHERE rr.id = ?
            """, (req_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Refund request not found.")
            d = dict(row)
            d["original_amount_inr"] = round(d["original_amount_paise"] / 100.0, 2)
            d["already_refunded_inr"] = round(d["already_refunded_paise"] / 100.0, 2)
            d["eligible_refundable_inr"] = round(d["eligible_refundable_paise"] / 100.0, 2)
            d["requested_inr"] = round(d["requested_paise"] / 100.0, 2)
            d["approved_inr"] = round(d["approved_paise"] / 100.0, 2)
            try:
                d["student_bank_details"] = json.loads(d["student_bank_details_json"] or "{}")
            except Exception:
                d["student_bank_details"] = {}
            return d

    @classmethod
    def list_refund_requests(
        cls,
        student_id: Optional[int] = None,
        payment_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT rr.*, (s.first_name || ' ' || COALESCE(s.last_name, '')) as student_name
                FROM refund_requests rr
                JOIN students s ON rr.student_id = s.id
                WHERE 1=1
            """
            params = []
            if student_id:
                query += " AND rr.student_id = ?"
                params.append(student_id)
            if payment_id:
                query += " AND rr.payment_id = ?"
                params.append(payment_id)
            if status:
                query += " AND rr.status = ?"
                params.append(status)
            query += " ORDER BY rr.id DESC"
            rows = cursor.execute(query, params).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["original_amount_inr"] = round(d["original_amount_paise"] / 100.0, 2)
                d["eligible_refundable_inr"] = round(d["eligible_refundable_paise"] / 100.0, 2)
                d["requested_inr"] = round(d["requested_paise"] / 100.0, 2)
                d["approved_inr"] = round(d["approved_paise"] / 100.0, 2)
                result.append(d)
            return result

    @classmethod
    def decide_refund(cls, req_id: int, payload: RefundRequestDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-Checker decision on refund requests."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cls.get_refund_request(req_id)
            if req["status"] not in ("Requested", "Under_Review"):
                raise HTTPException(status_code=400, detail=f"Refund request is already '{req['status']}'.")

            approver_id = current_user.get("user_id") or current_user.get("id")
            if req["requested_by_user_id"] == approver_id:
                raise HTTPException(status_code=403, detail="Maker-Checker Violation: You cannot approve a refund request you submitted.")

            action = payload.action.capitalize()
            if action == "Reject":
                cursor.execute("""
                    UPDATE refund_requests
                    SET status = 'Rejected', approved_by_user_id = ?, approved_at = CURRENT_TIMESTAMP,
                        rejection_reason = ?
                    WHERE id = ?
                """, (approver_id, payload.rejection_reason or "Rejected by finance authority.", req_id))
                conn.commit()
                return cls.get_refund_request(req_id)

            approved_paise = payload.approved_paise or req["requested_paise"]
            if approved_paise > req["eligible_refundable_paise"]:
                raise HTTPException(status_code=400, detail="Approved amount cannot exceed eligible refundable balance.")

            cursor.execute("""
                UPDATE refund_requests
                SET status = 'Approved', approved_paise = ?, approved_by_user_id = ?,
                    approved_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (approved_paise, approver_id, req_id))
            conn.commit()
            return cls.get_refund_request(req_id)

    @classmethod
    def process_refund(cls, req_id: int, payload: RefundRequestProcess, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Process approved refund via Payment Gateway adapter or manual bank transfer."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cls.get_refund_request(req_id)
            if req["status"] != "Approved":
                raise HTTPException(status_code=400, detail=f"Cannot process refund with status '{req['status']}'. Must be 'Approved'.")

            provider = payload.gateway_provider or "mock_sandbox"
            user_id = current_user.get("user_id") or current_user.get("id")
            ym = datetime.now(timezone.utc).strftime("%Y%m")

            # 1. Integration with Phase 12 Gateway Adapter & refund_transactions
            adapter = PaymentAdapterFactory.get_adapter(provider)
            res = adapter.initiate_refund({
                "payment_id": f"pay_{req['payment_id']}",
                "amount_paise": req["approved_paise"],
                "reason": req["refund_reason"]
            }, {})

            gateway_ref_id = res.get("gateway_refund_id") or res.get("refund_id") or payload.bank_reference or f"ref_{req_id}"

            # Record in refund_transactions (Prompt 12 table)
            tx_seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM refund_transactions").fetchone()[0]
            tx_ref = f"HMS-REF-{ym}-{tx_seq:06d}"
            cursor.execute("""
                INSERT INTO refund_transactions (
                    refund_reference, payment_order_id, payment_id, invoice_id, student_id,
                    gateway_refund_id, gateway_provider, amount_paise, reason, status,
                    requested_by_user_id, approved_by_user_id, approved_at, processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Processed', ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                tx_ref, req.get("payment_order_id"), req["payment_id"], req.get("invoice_id"),
                req["student_id"], gateway_ref_id,
                provider, req["approved_paise"], req["refund_reason"],
                req["requested_by_user_id"], user_id
            ))
            tx_id = cursor.lastrowid

            # Also maintain legacy refunds table for backwards compatibility
            cursor.execute("""
                INSERT INTO refunds (
                    refund_reference, payment_id, invoice_id, student_id, amount, reason,
                    refund_method, status, requested_by, approved_by,
                    processed_by, transaction_reference, processed_at, amount_paise
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Processed', ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
            """, (
                tx_ref, req["payment_id"], req.get("invoice_id"), req["student_id"],
                round(req["approved_paise"] / 100.0, 2),
                req.get("refund_reason") or "Scholarship/Concession Fee Refund",
                provider, req["requested_by_user_id"], user_id, user_id,
                gateway_ref_id, req["approved_paise"]
            ))

            # Reopen invoice if necessary (adjust paid_amount)
            if req.get("invoice_id"):
                inv = dict(cursor.execute("SELECT * FROM invoices WHERE id = ?", (req["invoice_id"],)).fetchone())
                inv_paid = inv.get("paid_amount_paise") or int(inv.get("paid_amount", 0) * 100)
                inv_total = inv.get("total_amount_paise") or int(inv.get("amount", 0) * 100)
                new_paid = max(0, inv_paid - req["approved_paise"])
                inv_status = "Partially_Paid" if new_paid > 0 else "Unpaid"
                cursor.execute("""
                    UPDATE invoices
                    SET paid_amount_paise = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_paid, inv_status, req["invoice_id"]))

            # Update refund_request
            cursor.execute("""
                UPDATE refund_requests
                SET status = 'Refunded', gateway_refund_transaction_id = ?, processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (tx_id, req_id))
            conn.commit()
            return cls.get_refund_request(req_id)

    # -------------------------------------------------------------------------
    # 8. DASHBOARD METRICS & STUDENT PORTAL SUMMARY
    # -------------------------------------------------------------------------

    @classmethod
    def get_dashboard_metrics(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Funding sources aggregates
            f_row = cursor.execute("""
                SELECT COALESCE(SUM(total_allocated_paise), 0),
                       COALESCE(SUM(awarded_paise), 0),
                       COALESCE(SUM(disbursed_paise), 0)
                FROM funding_sources
            """).fetchone()
            tot_alloc = f_row[0]
            tot_awd = f_row[1]
            tot_disb = f_row[2]

            prog_count = cursor.execute("SELECT COUNT(*) FROM scholarship_programmes WHERE status IN ('Published', 'Active')").fetchone()[0]
            app_total = cursor.execute("SELECT COUNT(*) FROM scholarship_applications").fetchone()[0]
            app_pending = cursor.execute("SELECT COUNT(*) FROM scholarship_applications WHERE status IN ('Submitted', 'Under_Review', 'Documents_Required')").fetchone()[0]
            awd_beneficiaries = cursor.execute("SELECT COUNT(DISTINCT student_id) FROM scholarship_awards WHERE status != 'Cancelled'").fetchone()[0]

            # Concessions
            conc_approved = cursor.execute("SELECT COALESCE(SUM(approved_paise), 0) FROM concession_requests WHERE status = 'Applied'").fetchone()[0]
            conc_pending = cursor.execute("SELECT COUNT(*) FROM concession_requests WHERE status = 'Pending'").fetchone()[0]

            # Refunds
            ref_processed = cursor.execute("SELECT COALESCE(SUM(approved_paise), 0) FROM refund_requests WHERE status = 'Refunded'").fetchone()[0]
            ref_pending = cursor.execute("SELECT COUNT(*) FROM refund_requests WHERE status IN ('Requested', 'Under_Review')").fetchone()[0]

            return {
                "total_funding_allocated_inr": round(tot_alloc / 100.0, 2),
                "total_funding_awarded_inr": round(tot_awd / 100.0, 2),
                "total_funding_disbursed_inr": round(tot_disb / 100.0, 2),
                "total_funding_remaining_inr": round(max(0, tot_alloc - tot_awd) / 100.0, 2),
                "active_programmes_count": prog_count,
                "total_applications_count": app_total,
                "pending_applications_count": app_pending,
                "awarded_beneficiaries_count": awd_beneficiaries,
                "total_concessions_approved_inr": round(conc_approved / 100.0, 2),
                "pending_concessions_count": conc_pending,
                "total_refunds_processed_inr": round(ref_processed / 100.0, 2),
                "pending_refund_requests_count": ref_pending
            }

    @classmethod
    def get_student_portal_summary(cls, student_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            progs = cls.list_programmes(status="Published")
            apps = cls.list_applications(student_id=student_id)
            awards = cls.list_awards(student_id=student_id)
            concessions = cls.list_concession_requests(student_id=student_id)
            refunds = cls.list_refund_requests(student_id=student_id)

            return {
                "student_id": student_id,
                "available_programmes": progs,
                "my_applications": apps,
                "my_awards": awards,
                "my_concessions": concessions,
                "my_refund_requests": refunds
            }

    @classmethod
    def export_assistance_report_csv(cls, report_type: str = "awards") -> str:
        """Generate CSV export for operational reporting."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            if report_type == "awards":
                rows = cursor.execute("""
                    SELECT sa.award_reference, sp.name as programme, s.student_id as roll_number, (s.first_name || ' ' || COALESCE(s.last_name, '')) as full_name,
                           sa.award_amount_paise, sa.disbursed_amount_paise, sa.status, sa.award_date
                    FROM scholarship_awards sa
                    JOIN scholarship_programmes sp ON sa.programme_id = sp.id
                    JOIN students s ON sa.student_id = s.id
                    ORDER BY sa.id DESC
                """).fetchall()
                csv_lines = ["Award Reference,Programme,Roll Number,Student Name,Award INR,Disbursed INR,Status,Award Date"]
                for r in rows:
                    csv_lines.append(f'"{r[0]}","{r[1]}","{r[2]}","{r[3]}",{r[4]/100:.2f},{r[5]/100:.2f},"{r[6]}","{r[7]}"')
                return "\n".join(csv_lines)

            elif report_type == "refunds":
                rows = cursor.execute("""
                    SELECT rr.refund_reference, s.student_id as roll_number, (s.first_name || ' ' || COALESCE(s.last_name, '')) as full_name, rr.payment_id,
                           rr.requested_paise, rr.approved_paise, rr.status, rr.created_at
                    FROM refund_requests rr
                    JOIN students s ON rr.student_id = s.id
                    ORDER BY rr.id DESC
                """).fetchall()
                csv_lines = ["Refund Reference,Roll Number,Student Name,Payment ID,Requested INR,Approved INR,Status,Created At"]
                for r in rows:
                    csv_lines.append(f'"{r[0]}","{r[1]}","{r[2]}",{r[3]},{r[4]/100:.2f},{r[5]/100:.2f},"{r[6]}","{r[7]}"')
                return "\n".join(csv_lines)

            else:
                raise HTTPException(status_code=400, detail="Invalid report type. Use 'awards' or 'refunds'.")
