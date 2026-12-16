"""Medical and Healthcare Services, OPD Consultations, Pharmacy, Sick Bay and Emergencies.

Milestone: Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms), Zero-Defect Clinical Records & Strict Patient Privacy
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, date
from fastapi import HTTPException, status
import logging
import json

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
from backend.app.models.healthcare_dto import (
    ClinicCreate, ClinicUpdate,
    HealthcareStaffCreate, HealthcareStaffUpdate,
    PatientProfileCreate, PatientProfileUpdate, PatientAllergyCreate,
    ClinicAppointmentCreate, ClinicAppointmentStatusUpdate,
    ClinicConsultationCreate,
    PatientVitalsCreate,
    PharmacyMedicineCreate, PharmacyMedicineUpdate,
    PharmacyBatchCreate,
    MedicalPrescriptionCreate,
    MedicineDispensationCreate,
    SickBayBedCreate, SickBayAdmissionCreate, SickBayDischargeDTO,
    MedicalEmergencyCreate, MedicalEmergencyTriageUpdate,
    EmergencyTransportDispatchCreate, EmergencyTransportHandoverDTO,
    MedicalReferralCreate, MedicalReferralUpdate,
    MedicalExpenseCreate, MedicalExpensePaymentUpdate,
    HealthcareDashboardMetricsResponse, PharmacyDashboardMetricsResponse
)

logger = logging.getLogger("hms_app")


class MedicalService:

    # =========================================================================
    # AUDIT LOGGING HELPER
    # =========================================================================

    @staticmethod
    def _log_medical_audit(conn, action: str, entity_type: str, entity_id: int, user_id: Optional[int], details: str = ""):
        try:
            conn.execute(
                """
                INSERT INTO medical_audit_logs (action_type, entity_type, entity_id, user_id, details)
                VALUES (?, ?, ?, ?, ?)
                """,
                (action, entity_type, entity_id, user_id, details)
            )
        except Exception as e:
            logger.warning(f"Failed to record medical audit log: {e}")

    # =========================================================================
    # 1. LEGACY STUDENT MEDICAL PROFILES & OPD COMPATIBILITY
    # =========================================================================

    @staticmethod
    def upsert_medical_profile(
        payload: StudentMedicalProfileCreateOrUpdate,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create or update a student's health profile (blood group, allergies, etc.)."""
        with get_db_connection() as conn:
            student = conn.execute("SELECT id, first_name, last_name FROM students WHERE id = ?", (payload.student_id,)).fetchone()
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

            # Sync with patient_healthcare_profiles
            full_name = f"{student['first_name']} {student['last_name']}".strip() or f"Student #{student['id']}"
            uhid = f"UHID-{payload.student_id:06d}"
            conn.execute(
                """
                INSERT INTO patient_healthcare_profiles (
                    patient_type, patient_id, unique_health_id, full_name, blood_group,
                    emergency_contact_name, emergency_contact_phone, chronic_conditions,
                    ongoing_medications, dietary_restrictions, insurance_policy_number, updated_at
                ) VALUES ('Student', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(patient_type, patient_id) DO UPDATE SET
                    blood_group = excluded.blood_group,
                    emergency_contact_name = excluded.emergency_contact_name,
                    emergency_contact_phone = excluded.emergency_contact_phone,
                    chronic_conditions = excluded.chronic_conditions,
                    ongoing_medications = excluded.ongoing_medications,
                    dietary_restrictions = excluded.dietary_restrictions,
                    insurance_policy_number = excluded.insurance_policy_number,
                    updated_at = excluded.updated_at
                """,
                (
                    payload.student_id, uhid, full_name, payload.blood_group,
                    payload.emergency_contact_name, payload.emergency_contact_phone,
                    payload.chronic_conditions or "", payload.current_medications or "",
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
                    visit_num, payload.student_id, payload.visit_date,
                    payload.vitals_bp or "", payload.vitals_pulse or 0,
                    payload.vitals_temp_f or 98.6, payload.vitals_spo2 or 99,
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

    @staticmethod
    def issue_sick_leave_certificate(
        payload: SickLeaveCertificateCreate,
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Issue an authoritative medical certificate for student leave justification."""
        with get_db_connection() as conn:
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

    # =========================================================================
    # 2. PATIENT HEALTHCARE PROFILES & ALLERGIES (PHASE 27)
    # =========================================================================

    @staticmethod
    def list_patient_profiles(
        search: Optional[str] = None,
        patient_type: Optional[str] = None,
        blood_group: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List patient healthcare profiles with optional search and filters."""
        query = "SELECT * FROM patient_healthcare_profiles WHERE 1=1"
        params = []
        if patient_type:
            query += " AND patient_type = ?"
            params.append(patient_type)
        if blood_group:
            query += " AND blood_group = ?"
            params.append(blood_group)
        if search:
            query += " AND (full_name LIKE ? OR unique_health_id LIKE ?)"
            s = f"%{search}%"
            params.extend([s, s])
        query += " ORDER BY id ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_patient_profile(profile_id: int) -> Dict[str, Any]:
        """Fetch patient profile with allergies."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM patient_healthcare_profiles WHERE id = ?", (profile_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient healthcare profile not found")
            res = dict(row)
            allergies = conn.execute("SELECT * FROM patient_allergies WHERE patient_profile_id = ?", (profile_id,)).fetchall()
            res["allergies"] = [dict(a) for a in allergies]
            return res

    @staticmethod
    def get_patient_profile_by_uhid(uhid: str) -> Dict[str, Any]:
        """Fetch patient profile by Unique Health ID (UHID)."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM patient_healthcare_profiles WHERE unique_health_id = ?", (uhid,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No patient found with UHID: {uhid}")
            res = dict(row)
            allergies = conn.execute("SELECT * FROM patient_allergies WHERE patient_profile_id = ?", (res["id"],)).fetchall()
            res["allergies"] = [dict(a) for a in allergies]
            return res

    @staticmethod
    def create_patient_profile(payload: PatientProfileCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create new patient profile with unique UHID."""
        with get_db_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM patient_healthcare_profiles WHERE patient_type = ? AND patient_id = ?",
                (payload.patient_type, payload.patient_id)
            ).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Healthcare profile already exists for this patient")

            uhid = payload.unique_health_id or f"UHID-{payload.patient_type[:3].upper()}-{payload.patient_id:06d}"
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO patient_healthcare_profiles (
                    patient_type, patient_id, unique_health_id, full_name, blood_group,
                    date_of_birth, gender, emergency_contact_name, emergency_contact_phone,
                    emergency_contact_relation, chronic_conditions, ongoing_medications,
                    vaccination_summary, insurance_provider, insurance_policy_number,
                    dietary_restrictions
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.patient_type, payload.patient_id, uhid, payload.full_name,
                    payload.blood_group, payload.date_of_birth, payload.gender,
                    payload.emergency_contact_name, payload.emergency_contact_phone,
                    payload.emergency_contact_relation or "Guardian",
                    payload.chronic_conditions or "", payload.ongoing_medications or "",
                    payload.vaccination_summary or "", payload.insurance_provider or "",
                    payload.insurance_policy_number or "", payload.dietary_restrictions or ""
                )
            )
            prof_id = cursor.lastrowid

            if payload.allergies:
                for a in payload.allergies:
                    cursor.execute(
                        """
                        INSERT INTO patient_allergies (
                            patient_profile_id, allergen, allergy_type, severity,
                            reaction_description, provenance
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (prof_id, a.allergen, a.allergy_type, a.severity, a.reaction_description or "", a.provenance)
                    )

            MedicalService._log_medical_audit(conn, "CREATE", "PATIENT_PROFILE", prof_id, current_user["id"], f"Created UHID {uhid}")
            conn.commit()

            return MedicalService.get_patient_profile(prof_id)

    @staticmethod
    def update_patient_profile(profile_id: int, payload: PatientProfileUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update patient healthcare profile."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT * FROM patient_healthcare_profiles WHERE id = ?", (profile_id,)).fetchone()
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            updates = []
            params = []
            for k, v in payload.model_dump(exclude_unset=True).items():
                if v is not None:
                    updates.append(f"{k} = ?")
                    params.append(v)

            if updates:
                updates.append("updated_at = ?")
                params.append(datetime.now().isoformat())
                params.append(profile_id)
                conn.execute(f"UPDATE patient_healthcare_profiles SET {', '.join(updates)} WHERE id = ?", params)
                MedicalService._log_medical_audit(conn, "UPDATE", "PATIENT_PROFILE", profile_id, current_user["id"], "Profile updated")
                conn.commit()

            return MedicalService.get_patient_profile(profile_id)

    @staticmethod
    def add_patient_allergy(profile_id: int, payload: PatientAllergyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record a known allergy for patient."""
        with get_db_connection() as conn:
            profile = conn.execute("SELECT id FROM patient_healthcare_profiles WHERE id = ?", (profile_id,)).fetchone()
            if not profile:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            # Check if doctor verified
            doctor = conn.execute("SELECT id FROM healthcare_staff WHERE user_id = ? AND designation = 'Doctor'", (current_user["id"],)).fetchone()
            doc_id = doctor["id"] if doctor else None
            provenance = "Verified" if doc_id else payload.provenance

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO patient_allergies (
                    patient_profile_id, allergen, allergy_type, severity,
                    reaction_description, provenance, verified_by_doctor_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (profile_id, payload.allergen, payload.allergy_type, payload.severity, payload.reaction_description or "", provenance, doc_id)
            )
            allergy_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "ADD_ALLERGY", "PATIENT_ALLERGY", allergy_id, current_user["id"], f"Added allergen {payload.allergen}")
            conn.commit()

            row = conn.execute("SELECT * FROM patient_allergies WHERE id = ?", (allergy_id,)).fetchone()
            return dict(row)

    @staticmethod
    def delete_patient_allergy(allergy_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Remove an allergy record."""
        with get_db_connection() as conn:
            allergy = conn.execute("SELECT * FROM patient_allergies WHERE id = ?", (allergy_id,)).fetchone()
            if not allergy:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Allergy record not found")

            conn.execute("DELETE FROM patient_allergies WHERE id = ?", (allergy_id,))
            MedicalService._log_medical_audit(conn, "DELETE_ALLERGY", "PATIENT_ALLERGY", allergy_id, current_user["id"], f"Removed allergen {allergy['allergen']}")
            conn.commit()
            return {"success": True, "message": "Allergy record removed successfully"}

    # =========================================================================
    # 3. CLINICS & HEALTHCARE STAFF
    # =========================================================================

    @staticmethod
    def list_clinics(is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        """List healthcare clinics and operating centers."""
        query = "SELECT * FROM clinics WHERE 1=1"
        params = []
        if is_active is not None:
            query += " AND is_active = ?"
            params.append(1 if is_active else 0)
        query += " ORDER BY id ASC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_clinic(clinic_id: int) -> Dict[str, Any]:
        """Fetch clinic details."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM clinics WHERE id = ?", (clinic_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinic not found")
            return dict(row)

    @staticmethod
    def create_clinic(payload: ClinicCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new clinic facility."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM clinics WHERE clinic_code = ?", (payload.clinic_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Clinic code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO clinics (clinic_code, name, hostel_id, location_description, operating_hours, emergency_contact_phone, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.clinic_code, payload.name, payload.hostel_id,
                    payload.location_description or "", payload.operating_hours,
                    payload.emergency_contact_phone or "", 1 if payload.is_active else 0
                )
            )
            c_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "CREATE_CLINIC", "CLINIC", c_id, current_user["id"], f"Registered clinic {payload.name}")
            conn.commit()
            return MedicalService.get_clinic(c_id)

    @staticmethod
    def list_healthcare_staff(
        clinic_id: Optional[int] = None,
        designation: Optional[str] = None,
        is_available: Optional[bool] = None
    ) -> List[Dict[str, Any]]:
        """List registered healthcare staff with duty rosters."""
        query = "SELECT * FROM healthcare_staff WHERE is_active = 1"
        params = []
        if clinic_id:
            query += " AND clinic_id = ?"
            params.append(clinic_id)
        if designation:
            query += " AND designation = ?"
            params.append(designation)
        if is_available is not None:
            query += " AND is_available = ?"
            params.append(1 if is_available else 0)
        query += " ORDER BY designation, full_name"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_healthcare_staff(payload: HealthcareStaffCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Onboard a new healthcare doctor, nurse, or pharmacist."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM healthcare_staff WHERE staff_code = ?", (payload.staff_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Healthcare staff code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO healthcare_staff (
                    staff_code, user_id, employee_id, full_name, designation,
                    specialization, license_number, phone, email, clinic_id, duty_shift
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.staff_code, payload.user_id, payload.employee_id, payload.full_name,
                    payload.designation, payload.specialization or "General Medicine",
                    payload.license_number or "", payload.phone, payload.email or "",
                    payload.clinic_id, payload.duty_shift
                )
            )
            s_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "ONBOARD_STAFF", "HEALTHCARE_STAFF", s_id, current_user["id"], f"Onboarded {payload.full_name} ({payload.designation})")
            conn.commit()

            row = conn.execute("SELECT * FROM healthcare_staff WHERE id = ?", (s_id,)).fetchone()
            return dict(row)

    # =========================================================================
    # 4. CLINIC APPOINTMENTS & QUEUE MANAGEMENT
    # =========================================================================

    @staticmethod
    def book_appointment(payload: ClinicAppointmentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Book a clinic appointment, avoiding double booking in same time slot."""
        with get_db_connection() as conn:
            # Check clinic exists
            clinic = conn.execute("SELECT id, name FROM clinics WHERE id = ?", (payload.clinic_id,)).fetchone()
            if not clinic:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinic not found")

            # Check patient profile exists
            patient = conn.execute("SELECT id, full_name FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            # Check doctor conflict if doctor specified
            if payload.doctor_id:
                conflict = conn.execute(
                    """
                    SELECT id FROM clinic_appointments
                    WHERE doctor_id = ? AND appointment_date = ? AND time_slot = ?
                      AND status IN ('Scheduled', 'Checked_In', 'In_Consultation')
                    """,
                    (payload.doctor_id, payload.appointment_date, payload.time_slot)
                ).fetchone()
                if conflict:
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Selected doctor already has an appointment booked for this time slot")

            # Check patient conflict
            patient_conflict = conn.execute(
                """
                SELECT id FROM clinic_appointments
                WHERE patient_profile_id = ? AND appointment_date = ? AND time_slot = ?
                  AND status IN ('Scheduled', 'Checked_In', 'In_Consultation')
                """,
                (payload.patient_profile_id, payload.appointment_date, payload.time_slot)
            ).fetchone()
            if patient_conflict:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Patient already has an active appointment in this time slot")

            # Sequenced token for the date & clinic
            token_count = conn.execute(
                "SELECT COUNT(*) FROM clinic_appointments WHERE clinic_id = ? AND appointment_date = ?",
                (payload.clinic_id, payload.appointment_date)
            ).fetchone()[0]
            token_num = token_count + 1

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM clinic_appointments").fetchone()[0] + 1
            app_num = f"APT-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO clinic_appointments (
                    appointment_number, clinic_id, patient_profile_id, doctor_id,
                    appointment_date, time_slot, token_number, appointment_reason, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled')
                """,
                (
                    app_num, payload.clinic_id, payload.patient_profile_id, payload.doctor_id,
                    payload.appointment_date, payload.time_slot, token_num, payload.appointment_reason
                )
            )
            app_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "BOOK_APPOINTMENT", "CLINIC_APPOINTMENT", app_id, current_user["id"], f"Booked token #{token_num} on {payload.appointment_date}")
            conn.commit()

            return MedicalService.get_appointment(app_id)

    @staticmethod
    def get_appointment(appointment_id: int) -> Dict[str, Any]:
        """Fetch appointment details with patient, doctor and clinic names."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT a.*, php.full_name as patient_name, hs.full_name as doctor_name, c.name as clinic_name
                FROM clinic_appointments a
                JOIN patient_healthcare_profiles php ON a.patient_profile_id = php.id
                JOIN clinics c ON a.clinic_id = c.id
                LEFT JOIN healthcare_staff hs ON a.doctor_id = hs.id
                WHERE a.id = ?
                """,
                (appointment_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
            return dict(row)

    @staticmethod
    def list_appointments(
        clinic_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
        patient_profile_id: Optional[int] = None,
        appointment_date: Optional[str] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List appointments with filters."""
        query = """
            SELECT a.*, php.full_name as patient_name, hs.full_name as doctor_name, c.name as clinic_name
            FROM clinic_appointments a
            JOIN patient_healthcare_profiles php ON a.patient_profile_id = php.id
            JOIN clinics c ON a.clinic_id = c.id
            LEFT JOIN healthcare_staff hs ON a.doctor_id = hs.id
            WHERE 1=1
        """
        params = []
        if clinic_id:
            query += " AND a.clinic_id = ?"
            params.append(clinic_id)
        if doctor_id:
            query += " AND a.doctor_id = ?"
            params.append(doctor_id)
        if patient_profile_id:
            query += " AND a.patient_profile_id = ?"
            params.append(patient_profile_id)
        if appointment_date:
            query += " AND a.appointment_date = ?"
            params.append(appointment_date)
        if status_filter:
            query += " AND a.status = ?"
            params.append(status_filter)
        query += " ORDER BY a.appointment_date DESC, a.token_number ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def update_appointment_status(appointment_id: int, payload: ClinicAppointmentStatusUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update appointment queue status."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT * FROM clinic_appointments WHERE id = ?", (appointment_id,)).fetchone()
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

            now_str = datetime.now().isoformat()
            conn.execute(
                """
                UPDATE clinic_appointments
                SET status = ?, cancelled_reason = ?, updated_at = ?
                WHERE id = ?
                """,
                (payload.status, payload.cancelled_reason, now_str, appointment_id)
            )
            MedicalService._log_medical_audit(conn, "UPDATE_STATUS", "CLINIC_APPOINTMENT", appointment_id, current_user["id"], f"Status updated to {payload.status}")
            conn.commit()

            return MedicalService.get_appointment(appointment_id)

    # =========================================================================
    # 5. CLINICAL CONSULTATIONS & VITALS
    # =========================================================================

    @staticmethod
    def record_vitals(payload: PatientVitalsCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record patient vitals with automated BMI computation and abnormal flag checking."""
        with get_db_connection() as conn:
            profile = conn.execute("SELECT id FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not profile:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            # Check BMI
            bmi = None
            if payload.height_cm and payload.weight_kg and payload.height_cm > 0:
                h_m = payload.height_cm / 100.0
                bmi = round(payload.weight_kg / (h_m * h_m), 1)

            # Abnormal flags
            is_abnormal = 0
            abnormal_flags = []
            if payload.systolic_bp and (payload.systolic_bp > 140 or payload.systolic_bp < 90):
                is_abnormal = 1
                abnormal_flags.append(f"Abnormal Systolic BP ({payload.systolic_bp} mmHg)")
            if payload.diastolic_bp and (payload.diastolic_bp > 90 or payload.diastolic_bp < 60):
                is_abnormal = 1
                abnormal_flags.append(f"Abnormal Diastolic BP ({payload.diastolic_bp} mmHg)")
            if payload.temperature_f and (payload.temperature_f > 100.4 or payload.temperature_f < 96.0):
                is_abnormal = 1
                abnormal_flags.append(f"Fever/Hypothermia ({payload.temperature_f} °F)")
            if payload.pulse_rate and (payload.pulse_rate > 100 or payload.pulse_rate < 50):
                is_abnormal = 1
                abnormal_flags.append(f"Pulse Rate ({payload.pulse_rate} bpm)")
            if payload.spo2_pct and payload.spo2_pct < 95:
                is_abnormal = 1
                abnormal_flags.append(f"Low Oxygen Saturation ({payload.spo2_pct}%)")
            if payload.respiratory_rate and (payload.respiratory_rate > 24 or payload.respiratory_rate < 10):
                is_abnormal = 1
                abnormal_flags.append(f"Respiratory Rate ({payload.respiratory_rate} bpm)")

            abnormal_summary = "; ".join(abnormal_flags) if abnormal_flags else ""

            # Staff check
            staff = conn.execute("SELECT id FROM healthcare_staff WHERE user_id = ?", (current_user["id"],)).fetchone()
            staff_id = staff["id"] if staff else None

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO patient_vitals (
                    patient_profile_id, consultation_id, opd_visit_id, recorded_by_staff_id,
                    systolic_bp, diastolic_bp, pulse_rate, temperature_f, respiratory_rate,
                    spo2_pct, height_cm, weight_kg, bmi, is_abnormal, abnormal_findings_summary, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.patient_profile_id, payload.consultation_id, payload.opd_visit_id, staff_id,
                    payload.systolic_bp, payload.diastolic_bp, payload.pulse_rate, payload.temperature_f,
                    payload.respiratory_rate, payload.spo2_pct, payload.height_cm, payload.weight_kg,
                    bmi, is_abnormal, abnormal_summary, payload.remarks or ""
                )
            )
            v_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "RECORD_VITALS", "PATIENT_VITALS", v_id, current_user["id"], f"Recorded vitals (abnormal={is_abnormal})")
            conn.commit()

            row = conn.execute("SELECT * FROM patient_vitals WHERE id = ?", (v_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_patient_vitals(patient_profile_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        """List historical vitals recordings for a patient."""
        with get_db_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM patient_vitals WHERE patient_profile_id = ? ORDER BY recorded_at DESC LIMIT ?",
                (patient_profile_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_consultation(payload: ClinicConsultationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record doctor consultation, treatment plan and optional attached vitals."""
        with get_db_connection() as conn:
            # Check clinic & patient
            clinic = conn.execute("SELECT id FROM clinics WHERE id = ?", (payload.clinic_id,)).fetchone()
            if not clinic:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinic not found")

            patient = conn.execute("SELECT id, patient_id, full_name FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            # Check doctor
            doctor = conn.execute("SELECT id, full_name FROM healthcare_staff WHERE id = ?", (payload.doctor_id,)).fetchone()
            if not doctor:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor staff not found")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM clinic_consultations").fetchone()[0] + 1
            cons_num = f"CON-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO clinic_consultations (
                    consultation_number, opd_visit_id, appointment_id, clinic_id,
                    patient_profile_id, doctor_id, chief_complaints, symptom_duration_days,
                    examination_findings, provisional_diagnosis, final_diagnosis, clinical_notes,
                    bed_rest_recommended, bed_rest_days, sick_bay_admit_advised, referral_advised,
                    follow_up_date, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Completed')
                """,
                (
                    cons_num, payload.opd_visit_id, payload.appointment_id, payload.clinic_id,
                    payload.patient_profile_id, payload.doctor_id, payload.chief_complaints,
                    payload.symptom_duration_days, payload.examination_findings or "",
                    payload.provisional_diagnosis, payload.final_diagnosis or payload.provisional_diagnosis,
                    payload.clinical_notes or "", 1 if payload.bed_rest_recommended else 0,
                    payload.bed_rest_days, 1 if payload.sick_bay_admit_advised else 0,
                    1 if payload.referral_advised else 0, payload.follow_up_date
                )
            )
            cons_id = cursor.lastrowid

            # If appointment linked, complete appointment
            if payload.appointment_id:
                conn.execute(
                    "UPDATE clinic_appointments SET status = 'Completed', updated_at = ? WHERE id = ?",
                    (now.isoformat(), payload.appointment_id)
                )

            # Record vitals if provided
            if payload.vitals:
                payload.vitals.consultation_id = cons_id
                payload.vitals.patient_profile_id = payload.patient_profile_id
                v_payload = payload.vitals
                bmi = None
                if v_payload.height_cm and v_payload.weight_kg and v_payload.height_cm > 0:
                    h_m = v_payload.height_cm / 100.0
                    bmi = round(v_payload.weight_kg / (h_m * h_m), 1)

                is_abnormal = 0
                abnormal_flags = []
                if v_payload.systolic_bp and (v_payload.systolic_bp > 140 or v_payload.systolic_bp < 90):
                    is_abnormal = 1
                    abnormal_flags.append(f"Abnormal Systolic BP ({v_payload.systolic_bp})")
                if v_payload.diastolic_bp and (v_payload.diastolic_bp > 90 or v_payload.diastolic_bp < 60):
                    is_abnormal = 1
                    abnormal_flags.append(f"Abnormal Diastolic BP ({v_payload.diastolic_bp})")
                if v_payload.temperature_f and (v_payload.temperature_f > 100.4 or v_payload.temperature_f < 96.0):
                    is_abnormal = 1
                    abnormal_flags.append(f"Fever ({v_payload.temperature_f})")
                if v_payload.spo2_pct and v_payload.spo2_pct < 95:
                    is_abnormal = 1
                    abnormal_flags.append(f"Low SpO2 ({v_payload.spo2_pct}%)")

                conn.execute(
                    """
                    INSERT INTO patient_vitals (
                        patient_profile_id, consultation_id, recorded_by_staff_id,
                        systolic_bp, diastolic_bp, pulse_rate, temperature_f, respiratory_rate,
                        spo2_pct, height_cm, weight_kg, bmi, is_abnormal, abnormal_findings_summary, remarks
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        payload.patient_profile_id, cons_id, payload.doctor_id,
                        v_payload.systolic_bp, v_payload.diastolic_bp, v_payload.pulse_rate,
                        v_payload.temperature_f, v_payload.respiratory_rate, v_payload.spo2_pct,
                        v_payload.height_cm, v_payload.weight_kg, bmi, is_abnormal,
                        "; ".join(abnormal_flags), v_payload.remarks or ""
                    )
                )

            MedicalService._log_medical_audit(conn, "CONSULTATION", "CLINIC_CONSULTATION", cons_id, current_user["id"], f"Consultation {cons_num} by {doctor['full_name']}")
            conn.commit()

            return MedicalService.get_consultation(cons_id)

    @staticmethod
    def get_consultation(consultation_id: int) -> Dict[str, Any]:
        """Fetch clinical consultation record."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT c.*, php.full_name as patient_name, hs.full_name as doctor_name
                FROM clinic_consultations c
                JOIN patient_healthcare_profiles php ON c.patient_profile_id = php.id
                JOIN healthcare_staff hs ON c.doctor_id = hs.id
                WHERE c.id = ?
                """,
                (consultation_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consultation not found")
            return dict(row)

    @staticmethod
    def list_consultations(
        patient_profile_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
        clinic_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List clinical consultations."""
        query = """
            SELECT c.*, php.full_name as patient_name, hs.full_name as doctor_name
            FROM clinic_consultations c
            JOIN patient_healthcare_profiles php ON c.patient_profile_id = php.id
            JOIN healthcare_staff hs ON c.doctor_id = hs.id
            WHERE 1=1
        """
        params = []
        if patient_profile_id:
            query += " AND c.patient_profile_id = ?"
            params.append(patient_profile_id)
        if doctor_id:
            query += " AND c.doctor_id = ?"
            params.append(doctor_id)
        if clinic_id:
            query += " AND c.clinic_id = ?"
            params.append(clinic_id)
        query += " ORDER BY c.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 6. PHARMACY MEDICINES & BATCH INVENTORY
    # =========================================================================

    @staticmethod
    def list_medicines(
        category: Optional[str] = None,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List pharmacy medicines with real-time aggregated batch stock."""
        query = """
            SELECT m.*, COALESCE(SUM(b.current_stock), 0) as total_stock
            FROM pharmacy_medicines m
            LEFT JOIN pharmacy_batches b ON m.id = b.medicine_id AND b.status = 'Active'
            WHERE 1=1
        """
        params = []
        if category:
            query += " AND m.category = ?"
            params.append(category)
        if is_active is not None:
            query += " AND m.is_active = ?"
            params.append(1 if is_active else 0)
        if search:
            query += " AND (m.generic_name LIKE ? OR m.brand_name LIKE ? OR m.medicine_code LIKE ?)"
            s = f"%{search}%"
            params.extend([s, s, s])
        query += " GROUP BY m.id ORDER BY m.generic_name ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_medicine(medicine_id: int) -> Dict[str, Any]:
        """Fetch single medicine with stock."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT m.*, COALESCE(SUM(b.current_stock), 0) as total_stock
                FROM pharmacy_medicines m
                LEFT JOIN pharmacy_batches b ON m.id = b.medicine_id AND b.status = 'Active'
                WHERE m.id = ?
                GROUP BY m.id
                """,
                (medicine_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")
            return dict(row)

    @staticmethod
    def create_medicine(payload: PharmacyMedicineCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create new medicine in pharmacy formulary."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM pharmacy_medicines WHERE medicine_code = ?", (payload.medicine_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Medicine code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO pharmacy_medicines (
                    medicine_code, generic_name, brand_name, category, dosage_form,
                    strength, manufacturer, unit_of_measure, unit_price_paise,
                    reorder_threshold, storage_instructions, requires_prescription, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    payload.medicine_code, payload.generic_name, payload.brand_name, payload.category,
                    payload.dosage_form, payload.strength, payload.manufacturer or "",
                    payload.unit_of_measure, payload.unit_price_paise, payload.reorder_threshold,
                    payload.storage_instructions or "Room Temperature",
                    1 if payload.requires_prescription else 0
                )
            )
            m_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "CREATE_MEDICINE", "PHARMACY_MEDICINE", m_id, current_user["id"], f"Added {payload.generic_name} ({payload.medicine_code})")
            conn.commit()

            return MedicalService.get_medicine(m_id)

    @staticmethod
    def update_medicine(medicine_id: int, payload: PharmacyMedicineUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update medicine specifications or reorder parameters."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT * FROM pharmacy_medicines WHERE id = ?", (medicine_id,)).fetchone()
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")

            updates = []
            params = []
            for k, v in payload.model_dump(exclude_unset=True).items():
                if v is not None:
                    if isinstance(v, bool):
                        v = 1 if v else 0
                    updates.append(f"{k} = ?")
                    params.append(v)

            if updates:
                updates.append("updated_at = ?")
                params.append(datetime.now().isoformat())
                params.append(medicine_id)
                conn.execute(f"UPDATE pharmacy_medicines SET {', '.join(updates)} WHERE id = ?", params)
                MedicalService._log_medical_audit(conn, "UPDATE_MEDICINE", "PHARMACY_MEDICINE", medicine_id, current_user["id"], "Medicine details updated")
                conn.commit()

            return MedicalService.get_medicine(medicine_id)

    @staticmethod
    def create_batch(payload: PharmacyBatchCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Receive and log a new medicine inventory batch."""
        with get_db_connection() as conn:
            med = conn.execute("SELECT id, generic_name FROM pharmacy_medicines WHERE id = ?", (payload.medicine_id,)).fetchone()
            if not med:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")

            existing = conn.execute(
                "SELECT id FROM pharmacy_batches WHERE medicine_id = ? AND batch_number = ?",
                (payload.medicine_id, payload.batch_number)
            ).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Batch number already exists for this medicine")

            # Validate dates
            if payload.expiry_date <= payload.mfg_date:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Expiry date must be after manufacturing date")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO pharmacy_batches (
                    medicine_id, batch_number, mfg_date, expiry_date,
                    initial_quantity, current_stock, purchase_cost_paise, mrp_paise,
                    status, supplier_name, received_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?)
                """,
                (
                    payload.medicine_id, payload.batch_number, payload.mfg_date, payload.expiry_date,
                    payload.initial_quantity, payload.initial_quantity, payload.purchase_cost_paise,
                    payload.mrp_paise, payload.supplier_name or "", payload.received_date
                )
            )
            b_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "RECEIVE_BATCH", "PHARMACY_BATCH", b_id, current_user["id"], f"Received batch {payload.batch_number} ({payload.initial_quantity} units)")
            conn.commit()

            row = conn.execute(
                """
                SELECT b.*, m.generic_name as medicine_name
                FROM pharmacy_batches b
                JOIN pharmacy_medicines m ON b.medicine_id = m.id
                WHERE b.id = ?
                """,
                (b_id,)
            ).fetchone()
            return dict(row)

    @staticmethod
    def list_batches(medicine_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List pharmacy medicine batches."""
        query = """
            SELECT b.*, m.generic_name as medicine_name
            FROM pharmacy_batches b
            JOIN pharmacy_medicines m ON b.medicine_id = m.id
            WHERE 1=1
        """
        params = []
        if medicine_id:
            query += " AND b.medicine_id = ?"
            params.append(medicine_id)
        if status_filter:
            query += " AND b.status = ?"
            params.append(status_filter)
        query += " ORDER BY b.expiry_date ASC"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 7. MEDICAL PRESCRIPTIONS
    # =========================================================================

    @staticmethod
    def create_prescription(payload: MedicalPrescriptionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Issue a clinical prescription with line items."""
        with get_db_connection() as conn:
            patient = conn.execute("SELECT id FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            doctor = conn.execute("SELECT id FROM healthcare_staff WHERE id = ?", (payload.doctor_id,)).fetchone()
            if not doctor:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")

            # Check validity date
            if payload.valid_until < payload.prescribed_date:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Prescription validity date cannot be in the past")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM medical_prescriptions").fetchone()[0] + 1
            presc_num = f"RX-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO medical_prescriptions (
                    prescription_number, consultation_id, patient_profile_id, doctor_id,
                    prescribed_date, diagnosis_summary, special_instructions, valid_until, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active')
                """,
                (
                    presc_num, payload.consultation_id, payload.patient_profile_id, payload.doctor_id,
                    payload.prescribed_date, payload.diagnosis_summary, payload.special_instructions or "",
                    payload.valid_until
                )
            )
            presc_id = cursor.lastrowid

            for item in payload.items:
                med = conn.execute("SELECT id FROM pharmacy_medicines WHERE id = ?", (item.medicine_id,)).fetchone()
                if not med:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Medicine #{item.medicine_id} not found")

                cursor.execute(
                    """
                    INSERT INTO prescription_items (
                        prescription_id, medicine_id, dosage, frequency, duration_days,
                        quantity_prescribed, quantity_dispensed, instructions, dispensation_status
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, 'Pending')
                    """,
                    (
                        presc_id, item.medicine_id, item.dosage, item.frequency,
                        item.duration_days, item.quantity_prescribed, item.instructions or ""
                    )
                )

            MedicalService._log_medical_audit(conn, "ISSUE_PRESCRIPTION", "MEDICAL_PRESCRIPTION", presc_id, current_user["id"], f"Prescription {presc_num} issued")
            conn.commit()

            return MedicalService.get_prescription(presc_id)

    @staticmethod
    def get_prescription(prescription_id: int) -> Dict[str, Any]:
        """Fetch prescription details with items."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT p.*, php.full_name as patient_name, hs.full_name as doctor_name
                FROM medical_prescriptions p
                JOIN patient_healthcare_profiles php ON p.patient_profile_id = php.id
                JOIN healthcare_staff hs ON p.doctor_id = hs.id
                WHERE p.id = ?
                """,
                (prescription_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")

            res = dict(row)
            items = conn.execute(
                """
                SELECT pi.*, m.generic_name as medicine_name
                FROM prescription_items pi
                JOIN pharmacy_medicines m ON pi.medicine_id = m.id
                WHERE pi.prescription_id = ?
                """,
                (prescription_id,)
            ).fetchall()
            res["items"] = [dict(i) for i in items]
            return res

    @staticmethod
    def list_prescriptions(
        patient_profile_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List medical prescriptions."""
        query = """
            SELECT p.*, php.full_name as patient_name, hs.full_name as doctor_name
            FROM medical_prescriptions p
            JOIN patient_healthcare_profiles php ON p.patient_profile_id = php.id
            JOIN healthcare_staff hs ON p.doctor_id = hs.id
            WHERE 1=1
        """
        params = []
        if patient_profile_id:
            query += " AND p.patient_profile_id = ?"
            params.append(patient_profile_id)
        if doctor_id:
            query += " AND p.doctor_id = ?"
            params.append(doctor_id)
        if status_filter:
            query += " AND p.status = ?"
            params.append(status_filter)
        query += " ORDER BY p.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            results = []
            for r in rows:
                item_dict = dict(r)
                item_rows = conn.execute(
                    """
                    SELECT pi.*, m.generic_name as medicine_name
                    FROM prescription_items pi
                    JOIN pharmacy_medicines m ON pi.medicine_id = m.id
                    WHERE pi.prescription_id = ?
                    """,
                    (item_dict["id"],)
                ).fetchall()
                item_dict["items"] = [dict(ir) for ir in item_rows]
                results.append(item_dict)
            return results

    # =========================================================================
    # 8. MEDICINE DISPENSATIONS & INVENTORY DEDUCTION
    # =========================================================================

    @staticmethod
    def dispense_medicine(payload: MedicineDispensationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Safely dispense medicine, validating batch expiry, status, and deducting stock."""
        with get_db_connection() as conn:
            # Check patient
            patient = conn.execute("SELECT id, full_name FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            # Check medicine
            medicine = conn.execute("SELECT * FROM pharmacy_medicines WHERE id = ?", (payload.medicine_id,)).fetchone()
            if not medicine:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")

            # Check batch
            batch = conn.execute("SELECT * FROM pharmacy_batches WHERE id = ?", (payload.batch_id,)).fetchone()
            if not batch:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine batch not found")
            if batch["medicine_id"] != payload.medicine_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected batch does not belong to this medicine")

            # Safety validations
            today_str = date.today().isoformat()
            if batch["status"] != "Active":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot dispense medicine from a batch with status '{batch['status']}'. Only 'Active' batches are eligible."
                )
            if batch["expiry_date"] < today_str:
                # Mark as expired
                conn.execute("UPDATE pharmacy_batches SET status = 'Expired', updated_at = ? WHERE id = ?", (datetime.now().isoformat(), batch["id"]))
                conn.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Safety Alert: Batch {batch['batch_number']} expired on {batch['expiry_date']}. Dispensation strictly prohibited."
                )
            if batch["current_stock"] < payload.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient inventory stock in batch {batch['batch_number']}. Available: {batch['current_stock']}, Requested: {payload.quantity}."
                )

            # Deduct stock
            new_stock = batch["current_stock"] - payload.quantity
            new_batch_status = "Depleted" if new_stock == 0 else "Active"
            now_iso = datetime.now().isoformat()
            conn.execute(
                "UPDATE pharmacy_batches SET current_stock = ?, status = ?, updated_at = ? WHERE id = ?",
                (new_stock, new_batch_status, now_iso, batch["id"])
            )

            # Dispensation calculations (paise)
            unit_price_paise = medicine["unit_price_paise"]
            total_price_paise = unit_price_paise * payload.quantity

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM medicine_dispensations").fetchone()[0] + 1
            disp_code = f"DSP-{now.strftime('%Y%m')}-{seq:04d}"

            # Staff
            staff = conn.execute("SELECT id FROM healthcare_staff WHERE user_id = ?", (current_user["id"],)).fetchone()
            staff_id = staff["id"] if staff else None

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO medicine_dispensations (
                    dispensation_code, prescription_id, prescription_item_id, opd_visit_id,
                    patient_profile_id, medicine_id, batch_id, quantity, unit_price_paise,
                    total_price_paise, dispensed_by_staff_id, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    disp_code, payload.prescription_id, payload.prescription_item_id, payload.opd_visit_id,
                    payload.patient_profile_id, payload.medicine_id, payload.batch_id, payload.quantity,
                    unit_price_paise, total_price_paise, staff_id, payload.notes or ""
                )
            )
            disp_id = cursor.lastrowid

            # Update prescription item and status if applicable
            if payload.prescription_item_id:
                p_item = conn.execute("SELECT * FROM prescription_items WHERE id = ?", (payload.prescription_item_id,)).fetchone()
                if p_item:
                    new_disp = p_item["quantity_dispensed"] + payload.quantity
                    new_status = "Dispensed" if new_disp >= p_item["quantity_prescribed"] else "Partially_Dispensed"
                    conn.execute(
                        "UPDATE prescription_items SET quantity_dispensed = ?, dispensation_status = ? WHERE id = ?",
                        (new_disp, new_status, payload.prescription_item_id)
                    )

            if payload.prescription_id:
                # Check if all items in prescription are completed
                items = conn.execute("SELECT quantity_prescribed, quantity_dispensed FROM prescription_items WHERE prescription_id = ?", (payload.prescription_id,)).fetchall()
                all_done = all(it["quantity_dispensed"] >= it["quantity_prescribed"] for it in items)
                any_done = any(it["quantity_dispensed"] > 0 for it in items)
                p_status = "Dispensed" if all_done else ("Partially_Dispensed" if any_done else "Active")
                conn.execute("UPDATE medical_prescriptions SET status = ?, updated_at = ? WHERE id = ?", (p_status, now_iso, payload.prescription_id))

            # Auto record medical expense
            exp_seq = conn.execute("SELECT COUNT(*) FROM medical_expenses").fetchone()[0] + 1
            exp_code = f"MEDEXP-{now.strftime('%Y%m')}-{exp_seq:04d}"
            conn.execute(
                """
                INSERT INTO medical_expenses (
                    expense_code, patient_profile_id, service_type, reference_table,
                    reference_id, gross_amount_paise, subsidy_amount_paise, discount_amount_paise,
                    net_amount_paise, billing_category, payment_status, paid_at, billed_by_user_id, remarks
                ) VALUES (?, ?, 'Pharmacy', 'medicine_dispensations', ?, ?, ?, 0, ?, 'Institutional_Free', 'Paid', ?, ?, ?)
                """,
                (
                    exp_code, payload.patient_profile_id, disp_id, total_price_paise,
                    total_price_paise, 0, now_iso, current_user["id"], f"Dispensed {payload.quantity} units of {medicine['generic_name']}"
                )
            )

            MedicalService._log_medical_audit(conn, "DISPENSE", "MEDICINE_DISPENSATION", disp_id, current_user["id"], f"Dispensed {payload.quantity} {medicine['generic_name']} from batch {batch['batch_number']}")
            conn.commit()

            row = conn.execute(
                """
                SELECT d.*, m.generic_name as medicine_name, b.batch_number
                FROM medicine_dispensations d
                JOIN pharmacy_medicines m ON d.medicine_id = m.id
                JOIN pharmacy_batches b ON d.batch_id = b.id
                WHERE d.id = ?
                """,
                (disp_id,)
            ).fetchone()
            return dict(row)

    @staticmethod
    def list_dispensations(
        patient_profile_id: Optional[int] = None,
        medicine_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List medicine dispensation logs."""
        query = """
            SELECT d.*, m.generic_name as medicine_name, b.batch_number
            FROM medicine_dispensations d
            JOIN pharmacy_medicines m ON d.medicine_id = m.id
            JOIN pharmacy_batches b ON d.batch_id = b.id
            WHERE 1=1
        """
        params = []
        if patient_profile_id:
            query += " AND d.patient_profile_id = ?"
            params.append(patient_profile_id)
        if medicine_id:
            query += " AND d.medicine_id = ?"
            params.append(medicine_id)
        query += " ORDER BY d.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 9. SICK BAY & INPATIENT OBSERVATION
    # =========================================================================

    @staticmethod
    def list_sick_bay_beds(clinic_id: Optional[int] = None, status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """List registered sick bay beds."""
        query = "SELECT * FROM sick_bay_beds WHERE is_active = 1"
        params = []
        if clinic_id:
            query += " AND clinic_id = ?"
            params.append(clinic_id)
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        query += " ORDER BY room_number, bed_number"

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_sick_bay_bed(payload: SickBayBedCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Register a new sick bay bed."""
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM sick_bay_beds WHERE bed_code = ?", (payload.bed_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bed code already exists")

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sick_bay_beds (
                    bed_code, clinic_id, ward_name, room_number, bed_number, bed_type, status, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, 'Available', 1)
                """,
                (
                    payload.bed_code, payload.clinic_id, payload.ward_name,
                    payload.room_number, payload.bed_number, payload.bed_type
                )
            )
            b_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "CREATE_BED", "SICK_BAY_BED", b_id, current_user["id"], f"Created bed {payload.bed_code}")
            conn.commit()

            row = conn.execute("SELECT * FROM sick_bay_beds WHERE id = ?", (b_id,)).fetchone()
            return dict(row)

    @staticmethod
    def admit_to_sick_bay(payload: SickBayAdmissionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Admit patient to sick bay bed for observation."""
        with get_db_connection() as conn:
            # Check patient
            patient = conn.execute("SELECT id, full_name FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            # Check doctor
            doctor = conn.execute("SELECT id FROM healthcare_staff WHERE id = ?", (payload.admitted_by_doctor_id,)).fetchone()
            if not doctor:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")

            # Check bed availability
            bed = conn.execute("SELECT * FROM sick_bay_beds WHERE id = ?", (payload.bed_id,)).fetchone()
            if not bed:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sick bay bed not found")
            if bed["status"] != "Available":
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Bed {bed['bed_code']} is currently '{bed['status']}' and unavailable for admission")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM sick_bay_admissions").fetchone()[0] + 1
            adm_num = f"ADM-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO sick_bay_admissions (
                    admission_number, patient_profile_id, bed_id, admitted_by_doctor_id,
                    expected_discharge_date, reason_for_admission, admission_diagnosis,
                    vitals_interval_hours, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Admitted')
                """,
                (
                    adm_num, payload.patient_profile_id, payload.bed_id, payload.admitted_by_doctor_id,
                    payload.expected_discharge_date, payload.reason_for_admission, payload.admission_diagnosis,
                    payload.vitals_interval_hours
                )
            )
            adm_id = cursor.lastrowid

            # Mark bed occupied
            conn.execute("UPDATE sick_bay_beds SET status = 'Occupied', updated_at = ? WHERE id = ?", (now.isoformat(), payload.bed_id))

            MedicalService._log_medical_audit(conn, "ADMIT_PATIENT", "SICK_BAY_ADMISSION", adm_id, current_user["id"], f"Admitted {patient['full_name']} to bed {bed['bed_code']}")
            conn.commit()

            return MedicalService.get_sick_bay_admission(adm_id)

    @staticmethod
    def discharge_from_sick_bay(admission_id: int, payload: SickBayDischargeDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Discharge patient from sick bay and free the bed."""
        with get_db_connection() as conn:
            adm = conn.execute("SELECT * FROM sick_bay_admissions WHERE id = ?", (admission_id,)).fetchone()
            if not adm:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission record not found")
            if adm["status"] == "Discharged":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Patient already discharged from this admission")

            # Doctor
            doc_id = payload.discharged_by_doctor_id
            if not doc_id:
                doctor = conn.execute("SELECT id FROM healthcare_staff WHERE user_id = ?", (current_user["id"],)).fetchone()
                doc_id = doctor["id"] if doctor else adm["admitted_by_doctor_id"]

            now_str = datetime.now().isoformat()
            conn.execute(
                """
                UPDATE sick_bay_admissions
                SET status = 'Discharged', discharged_at = ?, discharge_summary = ?,
                    discharged_by_doctor_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (now_str, payload.discharge_summary, doc_id, now_str, admission_id)
            )

            # Free the bed
            conn.execute("UPDATE sick_bay_beds SET status = 'Available', updated_at = ? WHERE id = ?", (now_str, adm["bed_id"]))

            MedicalService._log_medical_audit(conn, "DISCHARGE_PATIENT", "SICK_BAY_ADMISSION", admission_id, current_user["id"], "Discharged patient from sick bay")
            conn.commit()

            return MedicalService.get_sick_bay_admission(admission_id)

    @staticmethod
    def get_sick_bay_admission(admission_id: int) -> Dict[str, Any]:
        """Fetch admission details with patient, doctor and bed codes."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT a.*, php.full_name as patient_name, hs.full_name as doctor_name, b.bed_code
                FROM sick_bay_admissions a
                JOIN patient_healthcare_profiles php ON a.patient_profile_id = php.id
                JOIN healthcare_staff hs ON a.admitted_by_doctor_id = hs.id
                JOIN sick_bay_beds b ON a.bed_id = b.id
                WHERE a.id = ?
                """,
                (admission_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admission record not found")
            return dict(row)

    @staticmethod
    def list_sick_bay_admissions(
        patient_profile_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List sick bay admissions."""
        query = """
            SELECT a.*, php.full_name as patient_name, hs.full_name as doctor_name, b.bed_code
            FROM sick_bay_admissions a
            JOIN patient_healthcare_profiles php ON a.patient_profile_id = php.id
            JOIN healthcare_staff hs ON a.admitted_by_doctor_id = hs.id
            JOIN sick_bay_beds b ON a.bed_id = b.id
            WHERE 1=1
        """
        params = []
        if patient_profile_id:
            query += " AND a.patient_profile_id = ?"
            params.append(patient_profile_id)
        if status_filter:
            query += " AND a.status = ?"
            params.append(status_filter)
        query += " ORDER BY a.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 10. MEDICAL EMERGENCIES & TRANSPORT DISPATCH
    # =========================================================================

    @staticmethod
    def report_emergency(payload: MedicalEmergencyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Report a medical emergency with severity triage."""
        with get_db_connection() as conn:
            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM medical_emergencies").fetchone()[0] + 1
            emg_code = f"EMG-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO medical_emergencies (
                    emergency_code, patient_profile_id, patient_name, patient_type,
                    emergency_type, severity, incident_location, hostel_id, reported_by_user_id,
                    chief_complaint, on_scene_treatment, triage_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Reported')
                """,
                (
                    emg_code, payload.patient_profile_id, payload.patient_name, payload.patient_type,
                    payload.emergency_type, payload.severity, payload.incident_location,
                    payload.hostel_id, current_user["id"], payload.chief_complaint,
                    payload.on_scene_treatment or ""
                )
            )
            emg_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "REPORT_EMERGENCY", "MEDICAL_EMERGENCY", emg_id, current_user["id"], f"Reported {payload.severity} emergency: {payload.emergency_type}")
            conn.commit()

            return MedicalService.get_emergency(emg_id)

    @staticmethod
    def get_emergency(emergency_id: int) -> Dict[str, Any]:
        """Fetch emergency incident details."""
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM medical_emergencies WHERE id = ?", (emergency_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical emergency record not found")
            return dict(row)

    @staticmethod
    def update_emergency_triage(emergency_id: int, payload: MedicalEmergencyTriageUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update emergency triage status, notes and resolution."""
        with get_db_connection() as conn:
            emg = conn.execute("SELECT * FROM medical_emergencies WHERE id = ?", (emergency_id,)).fetchone()
            if not emg:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency incident not found")

            now_str = datetime.now().isoformat()
            resolved_at = now_str if payload.triage_status in ("Resolved", "False_Alarm") else emg["resolved_at"]

            conn.execute(
                """
                UPDATE medical_emergencies
                SET triage_status = ?, doctor_in_charge_id = COALESCE(?, doctor_in_charge_id),
                    on_scene_treatment = COALESCE(?, on_scene_treatment),
                    resolution_notes = COALESCE(?, resolution_notes),
                    resolved_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    payload.triage_status, payload.doctor_in_charge_id, payload.on_scene_treatment,
                    payload.resolution_notes, resolved_at, now_str, emergency_id
                )
            )
            MedicalService._log_medical_audit(conn, "UPDATE_TRIAGE", "MEDICAL_EMERGENCY", emergency_id, current_user["id"], f"Triage updated to {payload.triage_status}")
            conn.commit()

            return MedicalService.get_emergency(emergency_id)

    @staticmethod
    def list_emergencies(
        severity: Optional[str] = None,
        triage_status: Optional[str] = None,
        hostel_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List medical emergency incidents."""
        query = "SELECT * FROM medical_emergencies WHERE 1=1"
        params = []
        if severity:
            query += " AND severity = ?"
            params.append(severity)
        if triage_status:
            query += " AND triage_status = ?"
            params.append(triage_status)
        if hostel_id:
            query += " AND hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def dispatch_emergency_transport(payload: EmergencyTransportDispatchCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch ambulance transport integrated with Transport Fleet Module."""
        with get_db_connection() as conn:
            emg = conn.execute("SELECT id, patient_profile_id FROM medical_emergencies WHERE id = ?", (payload.emergency_id,)).fetchone()
            if not emg:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical emergency record not found")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM emergency_transports").fetchone()[0] + 1
            tr_code = f"AMB-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO emergency_transports (
                    transport_code, emergency_id, patient_profile_id, vehicle_id, driver_id,
                    destination_hospital_name, destination_address, paramedic_staff_name, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Dispatched')
                """,
                (
                    tr_code, payload.emergency_id, emg["patient_profile_id"], payload.vehicle_id,
                    payload.driver_id, payload.destination_hospital_name, payload.destination_address or "",
                    payload.paramedic_staff_name or ""
                )
            )
            tr_id = cursor.lastrowid

            # Update emergency triage status to Ambulance_Dispatched
            conn.execute(
                "UPDATE medical_emergencies SET triage_status = 'Ambulance_Dispatched', updated_at = ? WHERE id = ?",
                (now.isoformat(), payload.emergency_id)
            )

            MedicalService._log_medical_audit(conn, "DISPATCH_TRANSPORT", "EMERGENCY_TRANSPORT", tr_id, current_user["id"], f"Dispatched transport {tr_code} to {payload.destination_hospital_name}")
            conn.commit()

            row = conn.execute("SELECT * FROM emergency_transports WHERE id = ?", (tr_id,)).fetchone()
            return dict(row)

    @staticmethod
    def update_transport_status(transport_id: int, payload: EmergencyTransportHandoverDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update ambulance transport status and hospital handover notes."""
        with get_db_connection() as conn:
            tr = conn.execute("SELECT * FROM emergency_transports WHERE id = ?", (transport_id,)).fetchone()
            if not tr:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency transport not found")

            now_str = datetime.now().isoformat()
            arrival_time = tr["hospital_arrival_time"]
            return_time = tr["return_time"]
            if payload.status == "Arrived_At_Hospital" and not arrival_time:
                arrival_time = now_str
            elif payload.status == "Returned" and not return_time:
                return_time = now_str

            conn.execute(
                """
                UPDATE emergency_transports
                SET status = ?, handover_notes = ?, hospital_arrival_time = ?, return_time = ?
                WHERE id = ?
                """,
                (payload.status, payload.handover_notes, arrival_time, return_time, transport_id)
            )
            MedicalService._log_medical_audit(conn, "UPDATE_TRANSPORT", "EMERGENCY_TRANSPORT", transport_id, current_user["id"], f"Transport updated to {payload.status}")
            conn.commit()

            row = conn.execute("SELECT * FROM emergency_transports WHERE id = ?", (transport_id,)).fetchone()
            return dict(row)

    @staticmethod
    def list_emergency_transports(emergency_id: Optional[int] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List emergency transports."""
        query = "SELECT * FROM emergency_transports WHERE 1=1"
        params = []
        if emergency_id:
            query += " AND emergency_id = ?"
            params.append(emergency_id)
        query += " ORDER BY id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 11. MEDICAL REFERRALS & EXTERNAL HOSPITALS
    # =========================================================================

    @staticmethod
    def create_referral(payload: MedicalReferralCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create an external hospital medical referral."""
        with get_db_connection() as conn:
            patient = conn.execute("SELECT id, full_name FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            doctor = conn.execute("SELECT id FROM healthcare_staff WHERE id = ?", (payload.referring_doctor_id,)).fetchone()
            if not doctor:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referring doctor not found")

            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM medical_referrals").fetchone()[0] + 1
            ref_code = f"REF-{now.strftime('%Y%m')}-{seq:04d}"

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO medical_referrals (
                    referral_code, patient_profile_id, consultation_id, emergency_id,
                    referring_doctor_id, destination_hospital_name, specialist_department,
                    referral_reason, clinical_summary, urgency, transport_needed, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Referred')
                """,
                (
                    ref_code, payload.patient_profile_id, payload.consultation_id, payload.emergency_id,
                    payload.referring_doctor_id, payload.destination_hospital_name, payload.specialist_department,
                    payload.referral_reason, payload.clinical_summary, payload.urgency,
                    1 if payload.transport_needed else 0
                )
            )
            ref_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "CREATE_REFERRAL", "MEDICAL_REFERRAL", ref_id, current_user["id"], f"Referral {ref_code} to {payload.destination_hospital_name}")
            conn.commit()

            return MedicalService.get_referral(ref_id)

    @staticmethod
    def get_referral(referral_id: int) -> Dict[str, Any]:
        """Fetch referral details."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT r.*, php.full_name as patient_name, hs.full_name as doctor_name
                FROM medical_referrals r
                JOIN patient_healthcare_profiles php ON r.patient_profile_id = php.id
                JOIN healthcare_staff hs ON r.referring_doctor_id = hs.id
                WHERE r.id = ?
                """,
                (referral_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical referral not found")
            return dict(row)

    @staticmethod
    def update_referral(referral_id: int, payload: MedicalReferralUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update referral outcome status."""
        with get_db_connection() as conn:
            ref = conn.execute("SELECT * FROM medical_referrals WHERE id = ?", (referral_id,)).fetchone()
            if not ref:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referral record not found")

            now_str = datetime.now().isoformat()
            conn.execute(
                """
                UPDATE medical_referrals
                SET status = ?, feedback_notes = COALESCE(?, feedback_notes), updated_at = ?
                WHERE id = ?
                """,
                (payload.status, payload.feedback_notes, now_str, referral_id)
            )
            MedicalService._log_medical_audit(conn, "UPDATE_REFERRAL", "MEDICAL_REFERRAL", referral_id, current_user["id"], f"Referral status updated to {payload.status}")
            conn.commit()

            return MedicalService.get_referral(referral_id)

    @staticmethod
    def list_referrals(
        patient_profile_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List medical referrals."""
        query = """
            SELECT r.*, php.full_name as patient_name, hs.full_name as doctor_name
            FROM medical_referrals r
            JOIN patient_healthcare_profiles php ON r.patient_profile_id = php.id
            JOIN healthcare_staff hs ON r.referring_doctor_id = hs.id
            WHERE 1=1
        """
        params = []
        if patient_profile_id:
            query += " AND r.patient_profile_id = ?"
            params.append(patient_profile_id)
        if status_filter:
            query += " AND r.status = ?"
            params.append(status_filter)
        query += " ORDER BY r.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 12. MEDICAL EXPENSES & BILLING
    # =========================================================================

    @staticmethod
    def create_medical_expense(payload: MedicalExpenseCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record healthcare service charge with integer paise accounting."""
        with get_db_connection() as conn:
            patient = conn.execute("SELECT id, full_name FROM patient_healthcare_profiles WHERE id = ?", (payload.patient_profile_id,)).fetchone()
            if not patient:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

            net_amount = max(0, payload.gross_amount_paise - payload.subsidy_amount_paise - payload.discount_amount_paise)
            now = datetime.now()
            seq = conn.execute("SELECT COUNT(*) FROM medical_expenses").fetchone()[0] + 1
            exp_code = f"MEDEXP-{now.strftime('%Y%m')}-{seq:04d}"

            paid_at = now.isoformat() if payload.payment_status == "Paid" else None

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO medical_expenses (
                    expense_code, patient_profile_id, service_type, reference_table,
                    reference_id, gross_amount_paise, subsidy_amount_paise, discount_amount_paise,
                    net_amount_paise, billing_category, payment_status, paid_at, billed_by_user_id, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exp_code, payload.patient_profile_id, payload.service_type, payload.reference_table,
                    payload.reference_id, payload.gross_amount_paise, payload.subsidy_amount_paise,
                    payload.discount_amount_paise, net_amount, payload.billing_category,
                    payload.payment_status, paid_at, current_user["id"], payload.remarks or ""
                )
            )
            exp_id = cursor.lastrowid
            MedicalService._log_medical_audit(conn, "BILL_EXPENSE", "MEDICAL_EXPENSE", exp_id, current_user["id"], f"Billed {net_amount} paise for {payload.service_type}")
            conn.commit()

            return MedicalService.get_medical_expense(exp_id)

    @staticmethod
    def get_medical_expense(expense_id: int) -> Dict[str, Any]:
        """Fetch medical expense record."""
        with get_db_connection() as conn:
            row = conn.execute(
                """
                SELECT e.*, php.full_name as patient_name
                FROM medical_expenses e
                JOIN patient_healthcare_profiles php ON e.patient_profile_id = php.id
                WHERE e.id = ?
                """,
                (expense_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical expense not found")
            return dict(row)

    @staticmethod
    def update_expense_payment(expense_id: int, payload: MedicalExpensePaymentUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update expense payment settlement status."""
        with get_db_connection() as conn:
            exp = conn.execute("SELECT * FROM medical_expenses WHERE id = ?", (expense_id,)).fetchone()
            if not exp:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense record not found")

            now_str = datetime.now().isoformat()
            paid_at = now_str if payload.payment_status == "Paid" else None

            conn.execute(
                """
                UPDATE medical_expenses
                SET payment_status = ?, remarks = COALESCE(?, remarks), paid_at = ?
                WHERE id = ?
                """,
                (payload.payment_status, payload.remarks, paid_at, expense_id)
            )
            MedicalService._log_medical_audit(conn, "UPDATE_EXPENSE", "MEDICAL_EXPENSE", expense_id, current_user["id"], f"Payment status updated to {payload.payment_status}")
            conn.commit()

            return MedicalService.get_medical_expense(expense_id)

    @staticmethod
    def list_medical_expenses(
        patient_profile_id: Optional[int] = None,
        payment_status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List medical expenses."""
        query = """
            SELECT e.*, php.full_name as patient_name
            FROM medical_expenses e
            JOIN patient_healthcare_profiles php ON e.patient_profile_id = php.id
            WHERE 1=1
        """
        params = []
        if patient_profile_id:
            query += " AND e.patient_profile_id = ?"
            params.append(patient_profile_id)
        if payment_status:
            query += " AND e.payment_status = ?"
            params.append(payment_status)
        query += " ORDER BY e.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with get_db_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 13. DASHBOARD METRICS & 18 OPERATIONAL REPORTS
    # =========================================================================

    @staticmethod
    def get_healthcare_dashboard_metrics() -> Dict[str, Any]:
        """Aggregate high-level operational healthcare metrics."""
        today_str = date.today().isoformat()
        with get_db_connection() as conn:
            total_patients = conn.execute("SELECT COUNT(*) FROM patient_healthcare_profiles").fetchone()[0]
            total_clinics = conn.execute("SELECT COUNT(*) FROM clinics WHERE is_active = 1").fetchone()[0]
            total_staff = conn.execute("SELECT COUNT(*) FROM healthcare_staff WHERE is_available = 1 AND is_active = 1").fetchone()[0]

            today_appts = conn.execute("SELECT COUNT(*) FROM clinic_appointments WHERE appointment_date = ?", (today_str,)).fetchone()[0]
            today_consults = conn.execute("SELECT COUNT(*) FROM clinic_consultations WHERE DATE(created_at) = ?", (today_str,)).fetchone()[0]

            active_sickbay = conn.execute("SELECT COUNT(*) FROM sick_bay_admissions WHERE status IN ('Admitted', 'Under_Observation')").fetchone()[0]
            avail_beds = conn.execute("SELECT COUNT(*) FROM sick_bay_beds WHERE status = 'Available' AND is_active = 1").fetchone()[0]

            month_start = f"{today_str[:7]}-01"
            month_emerg = conn.execute("SELECT COUNT(*) FROM medical_emergencies WHERE DATE(reported_at) >= ?", (month_start,)).fetchone()[0]
            active_emerg = conn.execute("SELECT COUNT(*) FROM medical_emergencies WHERE triage_status NOT IN ('Resolved', 'False_Alarm')").fetchone()[0]

            low_stock = conn.execute(
                """
                SELECT COUNT(DISTINCT m.id)
                FROM pharmacy_medicines m
                LEFT JOIN pharmacy_batches b ON m.id = b.medicine_id AND b.status = 'Active'
                GROUP BY m.id
                HAVING COALESCE(SUM(b.current_stock), 0) <= m.reorder_threshold
                """
            ).fetchall()
            low_stock_count = len(low_stock)

            expiring_soon = conn.execute(
                """
                SELECT COUNT(*) FROM pharmacy_batches
                WHERE status = 'Active' AND expiry_date BETWEEN ? AND date(?, '+90 days')
                """,
                (today_str, today_str)
            ).fetchone()[0]

            return {
                "total_patients_registered": total_patients,
                "total_clinics_active": total_clinics,
                "total_staff_on_duty": total_staff,
                "today_appointments_count": today_appts,
                "today_consultations_count": today_consults,
                "active_sick_bay_admissions": active_sickbay,
                "available_sick_bay_beds": avail_beds,
                "total_emergencies_reported_this_month": month_emerg,
                "active_emergencies_count": active_emerg,
                "low_stock_medicines_count": low_stock_count,
                "expiring_soon_batches_count": expiring_soon
            }

    @staticmethod
    def get_pharmacy_dashboard_metrics() -> Dict[str, Any]:
        """Aggregate pharmacy stock, batch and dispensation metrics."""
        today_str = date.today().isoformat()
        with get_db_connection() as conn:
            tot_meds = conn.execute("SELECT COUNT(*) FROM pharmacy_medicines WHERE is_active = 1").fetchone()[0]
            tot_batches = conn.execute("SELECT COUNT(*) FROM pharmacy_batches").fetchone()[0]
            tot_stock = conn.execute("SELECT COALESCE(SUM(current_stock), 0) FROM pharmacy_batches WHERE status = 'Active'").fetchone()[0]

            low_stock = conn.execute(
                """
                SELECT COUNT(DISTINCT m.id)
                FROM pharmacy_medicines m
                LEFT JOIN pharmacy_batches b ON m.id = b.medicine_id AND b.status = 'Active'
                GROUP BY m.id
                HAVING COALESCE(SUM(b.current_stock), 0) <= m.reorder_threshold
                """
            ).fetchall()

            quarantined = conn.execute("SELECT COUNT(*) FROM pharmacy_batches WHERE status = 'Quarantined'").fetchone()[0]
            expired = conn.execute("SELECT COUNT(*) FROM pharmacy_batches WHERE status = 'Expired' OR (status = 'Active' AND expiry_date < ?)", (today_str,)).fetchone()[0]

            today_disp = conn.execute("SELECT COUNT(*), COALESCE(SUM(total_price_paise), 0) FROM medicine_dispensations WHERE DATE(dispensed_at) = ?", (today_str,)).fetchone()

            return {
                "total_medicines": tot_meds,
                "total_batches": tot_batches,
                "total_stock_units": tot_stock,
                "low_stock_medicines": len(low_stock),
                "quarantined_batches": quarantined,
                "expired_batches": expired,
                "today_dispensations_count": today_disp[0] or 0,
                "today_dispensation_value_paise": today_disp[1] or 0
            }

    @staticmethod
    def get_report_data(report_name: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """18 Dedicated Operational Healthcare & Pharmacy Reports."""
        params = params or {}
        today_str = date.today().isoformat()

        reports_map = {
            # 1. Daily OPD Footfall & Summary
            "daily_opd_footfall": """
                SELECT DATE(created_at) as visit_date, COUNT(*) as total_consultations,
                       SUM(CASE WHEN bed_rest_recommended = 1 THEN 1 ELSE 0 END) as bed_rests_advised,
                       SUM(CASE WHEN sick_bay_admit_advised = 1 THEN 1 ELSE 0 END) as sick_bay_referrals
                FROM clinic_consultations
                GROUP BY DATE(created_at)
                ORDER BY visit_date DESC LIMIT 30
            """,
            # 2. Disease & Symptom Morbidity Prevalence
            "disease_morbidity_prevalence": """
                SELECT provisional_diagnosis, COUNT(*) as occurrence_count
                FROM clinic_consultations
                GROUP BY provisional_diagnosis
                ORDER BY occurrence_count DESC LIMIT 20
            """,
            # 3. Doctor Consultation Workload
            "doctor_consultation_workload": """
                SELECT hs.full_name as doctor_name, hs.specialization, COUNT(c.id) as total_consultations
                FROM healthcare_staff hs
                LEFT JOIN clinic_consultations c ON hs.id = c.doctor_id
                WHERE hs.designation = 'Doctor'
                GROUP BY hs.id
                ORDER BY total_consultations DESC
            """,
            # 4. Patient Allergy Prevalence Registry
            "allergy_prevalence_registry": """
                SELECT allergen, allergy_type, severity, COUNT(*) as patient_count
                FROM patient_allergies
                GROUP BY allergen, allergy_type, severity
                ORDER BY patient_count DESC LIMIT 30
            """,
            # 5. Abnormal Vitals & Hypertension/Hypoxemia Flags
            "abnormal_vitals_registry": """
                SELECT v.*, php.full_name as patient_name, php.unique_health_id
                FROM patient_vitals v
                JOIN patient_healthcare_profiles php ON v.patient_profile_id = php.id
                WHERE v.is_abnormal = 1
                ORDER BY v.recorded_at DESC LIMIT 50
            """,
            # 6. Prescription Audit & Polypharmacy Registry
            "prescription_audit_registry": """
                SELECT p.prescription_number, p.prescribed_date, php.full_name as patient_name,
                       hs.full_name as doctor_name, COUNT(pi.id) as medicine_item_count, p.status
                FROM medical_prescriptions p
                JOIN patient_healthcare_profiles php ON p.patient_profile_id = php.id
                JOIN healthcare_staff hs ON p.doctor_id = hs.id
                LEFT JOIN prescription_items pi ON p.id = pi.prescription_id
                GROUP BY p.id
                ORDER BY p.id DESC LIMIT 50
            """,
            # 7. Pharmacy Low Stock & Reorder Trigger Report
            "pharmacy_low_stock_reorder": """
                SELECT m.medicine_code, m.generic_name, m.brand_name, m.category,
                       m.reorder_threshold, COALESCE(SUM(b.current_stock), 0) as current_stock_total,
                       (m.reorder_threshold - COALESCE(SUM(b.current_stock), 0)) as deficit_units
                FROM pharmacy_medicines m
                LEFT JOIN pharmacy_batches b ON m.id = b.medicine_id AND b.status = 'Active'
                GROUP BY m.id
                HAVING current_stock_total <= m.reorder_threshold
                ORDER BY deficit_units DESC
            """,
            # 8. Batch Expiry Horizon Report (Next 90 Days)
            "pharmacy_batch_expiry_horizon": """
                SELECT b.batch_number, m.generic_name, b.mfg_date, b.expiry_date,
                       b.current_stock, b.status, b.supplier_name
                FROM pharmacy_batches b
                JOIN pharmacy_medicines m ON b.medicine_id = m.id
                WHERE b.expiry_date <= date('now', '+90 days')
                ORDER BY b.expiry_date ASC
            """,
            # 9. Medicine Consumption & Fast Moving Inventory
            "medicine_consumption_ranking": """
                SELECT m.medicine_code, m.generic_name, m.dosage_form,
                       SUM(d.quantity) as total_units_dispensed,
                       SUM(d.total_price_paise) as total_dispensed_value_paise
                FROM medicine_dispensations d
                JOIN pharmacy_medicines m ON d.medicine_id = m.id
                GROUP BY m.id
                ORDER BY total_units_dispensed DESC LIMIT 30
            """,
            # 10. Sick Bay Bed Utilization & Occupancy Rate
            "sick_bay_occupancy_analysis": """
                SELECT b.bed_code, b.ward_name, b.room_number, b.bed_type, b.status,
                       COUNT(a.id) as lifetime_admissions_count
                FROM sick_bay_beds b
                LEFT JOIN sick_bay_admissions a ON b.id = a.bed_id
                GROUP BY b.id
                ORDER BY b.bed_code ASC
            """,
            # 11. Inpatient Average Length of Stay (ALOS)
            "sick_bay_length_of_stay": """
                SELECT a.admission_number, php.full_name as patient_name, a.admitted_at,
                       a.discharged_at, a.admission_diagnosis, a.status
                FROM sick_bay_admissions a
                JOIN patient_healthcare_profiles php ON a.patient_profile_id = php.id
                ORDER BY a.id DESC LIMIT 50
            """,
            # 12. Medical Emergency Triage & Response Velocity
            "emergency_incident_response_velocity": """
                SELECT e.emergency_code, e.patient_name, e.emergency_type, e.severity,
                       e.incident_location, e.reported_at, e.resolved_at, e.triage_status
                FROM medical_emergencies e
                ORDER BY e.id DESC LIMIT 50
            """,
            # 13. Critical Emergency Incident Breakdown
            "critical_emergencies_summary": """
                SELECT emergency_type, severity, COUNT(*) as incident_count
                FROM medical_emergencies
                GROUP BY emergency_type, severity
                ORDER BY incident_count DESC
            """,
            # 14. Ambulance & Transport Fleet Mission Logs
            "ambulance_dispatch_missions": """
                SELECT t.transport_code, e.emergency_code, t.destination_hospital_name,
                       t.dispatch_time, t.hospital_arrival_time, t.return_time, t.status
                FROM emergency_transports t
                JOIN medical_emergencies e ON t.emergency_id = e.id
                ORDER BY t.id DESC LIMIT 50
            """,
            # 15. Hospital Referral Network & Specialization Breakdown
            "hospital_referrals_network": """
                SELECT destination_hospital_name, specialist_department, urgency, COUNT(*) as referral_count
                FROM medical_referrals
                GROUP BY destination_hospital_name, specialist_department, urgency
                ORDER BY referral_count DESC
            """,
            # 16. Healthcare Institutional Subsidy & Expense Summary
            "healthcare_expenses_subsidy_summary": """
                SELECT service_type, billing_category,
                       COUNT(*) as transaction_count,
                       SUM(gross_amount_paise) as total_gross_paise,
                       SUM(subsidy_amount_paise) as total_subsidy_paise,
                       SUM(net_amount_paise) as total_net_paise
                FROM medical_expenses
                GROUP BY service_type, billing_category
            """,
            # 17. Sick Leave Medical Certificates Issued
            "sick_leave_certificates_audit": """
                SELECT c.certificate_number, s.first_name || ' ' || s.last_name as student_name,
                       c.recommended_start_date, c.recommended_end_date, c.diagnosis_summary,
                       c.hospital_admit, c.created_at
                FROM sick_leave_certificates c
                JOIN students s ON c.student_id = s.id
                ORDER BY c.id DESC LIMIT 50
            """,
            # 18. Medical Record Confidentiality & Audit Log
            "medical_audit_log_trail": """
                SELECT a.id, a.action_type, a.entity_type, a.entity_id,
                       u.username as operator_username, a.details, a.created_at
                FROM medical_audit_logs a
                LEFT JOIN users u ON a.user_id = u.id
                ORDER BY a.id DESC LIMIT 50
            """
        }

        if report_name not in reports_map:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_name}' not found. Available reports: {', '.join(reports_map.keys())}"
            )

        with get_db_connection() as conn:
            rows = conn.execute(reports_map[report_name]).fetchall()
            return [dict(r) for r in rows]
