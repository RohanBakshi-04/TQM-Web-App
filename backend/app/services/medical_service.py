"""Medical and Healthcare Services, OPD Consultations and Sick Leave Certificates.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Healthcare Records
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import HTTPException, status
import logging

from backend.app.database.connection import get_db_connection
from backend.app.models.medical_dto import (
    StudentMedicalProfileCreateOrUpdate,
    StudentMedicalProfileResponse,
    ClinicOPDVisitCreate,
    ClinicOPDVisitResponse,
    ClinicDispensationItemDTO,
    SickLeaveCertificateCreate,
    SickLeaveCertificateResponse
)

logger = logging.getLogger("hms_app")


class MedicalService:

    # =========================================================================
    # 1. STUDENT HEALTH & MEDICAL PROFILES
    # =========================================================================

    @staticmethod
    def upsert_medical_profile(
        payload: StudentMedicalProfileCreateOrUpdate,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create or update a student's health profile (blood group, allergies, etc.)."""
        with get_db_connection() as conn:
            # Check student exists
            student = conn.execute("SELECT id FROM students WHERE id = ?", (payload.student_id,)).fetchone()
            if not student:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

            now_str = datetime.now().isoformat()
            conn.execute(
                """
                INSERT INTO student_medical_profiles (
                    student_id, blood_group, known_allergies, chronic_conditions,
                    emergency_contact_name, emergency_contact_phone, current_medications,
                    dietary_restrictions, insurance_policy_no, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    blood_group = excluded.blood_group,
                    known_allergies = excluded.known_allergies,
                    chronic_conditions = excluded.chronic_conditions,
                    emergency_contact_name = excluded.emergency_contact_name,
                    emergency_contact_phone = excluded.emergency_contact_phone,
                    current_medications = excluded.current_medications,
                    dietary_restrictions = excluded.dietary_restrictions,
                    insurance_policy_no = excluded.insurance_policy_no,
                    updated_at = excluded.updated_at
                """,
                (
                    payload.student_id, payload.blood_group, payload.known_allergies or "",
                    payload.chronic_conditions or "", payload.emergency_contact_name,
                    payload.emergency_contact_phone, payload.current_medications or "",
                    payload.dietary_restrictions or "", payload.insurance_policy_no or "", now_str
                )
            )
            conn.commit()

            row = conn.execute("SELECT * FROM student_medical_profiles WHERE student_id = ?", (payload.student_id,)).fetchone()
            return dict(row)

    @staticmethod
    def get_medical_profile(student_id: int) -> Dict[str, Any]:
        """Fetch student health profile by student ID."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM student_medical_profiles WHERE student_id = ?", (student_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical profile not found for student")
            return dict(row)

    # =========================================================================
    # 2. CLINIC OPD VISITS & DISPENSATIONS
    # =========================================================================

    @staticmethod
    def create_opd_visit(payload: ClinicOPDVisitCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record clinic OPD consultation and medicine dispensations."""
        with get_db_connection() as conn:
            student = conn.execute("SELECT id FROM students WHERE id = ?", (payload.student_id,)).fetchone()
            if not student:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM clinic_opd_visits").fetchone()[0] + 1
            visit_num = f"OPD-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO clinic_opd_visits (
                    visit_number, student_id, visit_date, vitals_bp, vitals_pulse,
                    vitals_temp_f, vitals_spo2, symptoms, diagnosis, prescription,
                    doctor_notes, requires_bed_rest, bed_rest_days, medical_officer_id,
                    follow_up_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    visit_num, payload.student_id, payload.visit_date, payload.vitals_bp or "",
                    payload.vitals_pulse or 0, payload.vitals_temp_f or 98.6, payload.vitals_spo2 or 99,
                    payload.symptoms, payload.diagnosis, payload.prescription or "",
                    payload.doctor_notes or "", 1 if payload.requires_bed_rest else 0,
                    payload.bed_rest_days, current_user["id"], payload.follow_up_date
                )
            )
            visit_id = cursor.lastrowid

            # Dispensations
            disp_items = []
            if payload.dispensations:
                for item in payload.dispensations:
                    cursor.execute(
                        """
                        INSERT INTO clinic_dispensations (
                            opd_visit_id, medicine_name, dosage, quantity_dispensed,
                            batch_number, expiry_date, dispensed_by_user_id
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            visit_id, item.medicine_name, item.dosage, item.quantity_dispensed,
                            item.batch_number or "", item.expiry_date, current_user["id"]
                        )
                    )
                    disp_items.append(item.model_dump())

            conn.commit()

            row = conn.execute("SELECT * FROM clinic_opd_visits WHERE id = ?", (visit_id,)).fetchone()
            res = dict(row)
            res["dispensations"] = disp_items
            return res

    @staticmethod
    def list_opd_visits(
        student_id: Optional[int] = None,
        visit_date: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List OPD consultation records."""
        query = "SELECT * FROM clinic_opd_visits WHERE 1=1"
        params = []
        if student_id:
            query += " AND student_id = ?"
            params.append(student_id)
        if visit_date:
            query += " AND visit_date = ?"
            params.append(visit_date)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            results = []
            for r in rows:
                v = dict(r)
                disp_rows = conn.execute("SELECT * FROM clinic_dispensations WHERE opd_visit_id = ?", (v["id"],)).fetchall()
                v["dispensations"] = [dict(dr) for dr in disp_rows]
                results.append(v)
            return results

    @staticmethod
    def get_opd_visit(visit_id: int) -> Dict[str, Any]:
        """Fetch single OPD visit with dispensations."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM clinic_opd_visits WHERE id = ?", (visit_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OPD visit not found")
            res = dict(row)
            disp_rows = conn.execute("SELECT * FROM clinic_dispensations WHERE opd_visit_id = ?", (visit_id,)).fetchall()
            res["dispensations"] = [dict(dr) for dr in disp_rows]
            return res

    # =========================================================================
    # 3. SICK LEAVE MEDICAL CERTIFICATES
    # =========================================================================

    @staticmethod
    def issue_sick_leave_certificate(
        payload: SickLeaveCertificateCreate,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Issue an authoritative medical certificate for student leave justification."""
        with get_db_connection() as conn:
            # Verify OPD visit exists
            visit = conn.execute("SELECT id, student_id FROM clinic_opd_visits WHERE id = ?", (payload.opd_visit_id,)).fetchone()
            if not visit:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OPD visit not found")
            if visit["student_id"] != payload.student_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student ID does not match OPD consultation record")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM sick_leave_certificates").fetchone()[0] + 1
            cert_num = f"MEDCERT-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sick_leave_certificates (
                    certificate_number, opd_visit_id, student_id, leave_request_id,
                    recommended_start_date, recommended_end_date, diagnosis_summary,
                    hospital_admit, issued_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Issued')
                """,
                (
                    cert_num, payload.opd_visit_id, payload.student_id, payload.leave_request_id,
                    payload.recommended_start_date, payload.recommended_end_date,
                    payload.diagnosis_summary, 1 if payload.hospital_admit else 0, current_user["id"]
                )
            )
            cert_id = cursor.lastrowid
            conn.commit()

            row = conn.execute("SELECT * FROM sick_leave_certificates WHERE id = ?", (cert_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_sick_leave_certificates(student_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """List issued sick leave medical certificates."""
        query = "SELECT * FROM sick_leave_certificates WHERE 1=1"
        params = []
        if student_id:
            query += " AND student_id = ?"
            params.append(student_id)
        query += " ORDER BY id DESC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
