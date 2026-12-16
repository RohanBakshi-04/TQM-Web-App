"""Medical, Healthcare, OPD Visits, Pharmacy, Sick Bay and Emergency Management API Router.

Milestone: Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms), Zero-Defect Clinical Records & Strict Patient Privacy
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status

from backend.app.models.medical_dto import (
    StudentMedicalProfileCreateOrUpdate,
    StudentMedicalProfileResponse,
    ClinicOPDVisitCreate,
    ClinicOPDVisitResponse,
    SickLeaveCertificateCreate,
    SickLeaveCertificateResponse
)
from backend.app.models.healthcare_dto import (
    ClinicCreate, ClinicResponse,
    HealthcareStaffCreate, HealthcareStaffResponse,
    PatientProfileCreate, PatientProfileUpdate, PatientProfileResponse, PatientProfileDetailResponse,
    PatientAllergyCreate, PatientAllergyResponse,
    ClinicAppointmentCreate, ClinicAppointmentStatusUpdate, ClinicAppointmentResponse,
    ClinicConsultationCreate, ClinicConsultationResponse,
    PatientVitalsCreate, PatientVitalsResponse,
    PharmacyMedicineCreate, PharmacyMedicineUpdate, PharmacyMedicineResponse,
    PharmacyBatchCreate, PharmacyBatchResponse,
    MedicalPrescriptionCreate, MedicalPrescriptionResponse,
    MedicineDispensationCreate, MedicineDispensationResponse,
    SickBayBedCreate, SickBayBedResponse,
    SickBayAdmissionCreate, SickBayDischargeDTO, SickBayAdmissionResponse,
    MedicalEmergencyCreate, MedicalEmergencyTriageUpdate, MedicalEmergencyResponse,
    EmergencyTransportDispatchCreate, EmergencyTransportHandoverDTO, EmergencyTransportResponse,
    MedicalReferralCreate, MedicalReferralUpdate, MedicalReferralResponse,
    MedicalExpenseCreate, MedicalExpensePaymentUpdate, MedicalExpenseResponse,
    HealthcareDashboardMetricsResponse, PharmacyDashboardMetricsResponse
)
from backend.app.services.medical_service import MedicalService
from backend.app.services.auth_dependencies import get_current_user, require_roles

router = APIRouter(prefix="/api/v1/medical", tags=["Medical & Healthcare"])
CLINICAL_ACCESS = require_roles("super_admin", "medical_officer")


# =============================================================================
# 1. LEGACY STUDENT HEALTH & MEDICAL PROFILES (COMPATIBILITY)
# =============================================================================

@router.post("/profiles", response_model=StudentMedicalProfileResponse, status_code=status.HTTP_200_OK)
def upsert_medical_profile(
    payload: StudentMedicalProfileCreateOrUpdate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Upsert student medical profile (blood group, allergies, conditions, etc.)."""
    return MedicalService.upsert_medical_profile(payload, current_user)


@router.get("/profiles/{student_id}", response_model=StudentMedicalProfileResponse)
def get_medical_profile(
    student_id: int,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Retrieve student health and emergency medical profile."""
    return MedicalService.get_medical_profile(student_id)


# =============================================================================
# 2. LEGACY CLINIC OPD VISITS & DISPENSATIONS (COMPATIBILITY)
# =============================================================================

@router.post("/opd-visits", response_model=ClinicOPDVisitResponse, status_code=status.HTTP_201_CREATED)
def create_opd_visit(
    payload: ClinicOPDVisitCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Record doctor OPD consultation, vitals, diagnosis, and dispensations."""
    return MedicalService.create_opd_visit(payload, current_user)


@router.get("/opd-visits", response_model=List[ClinicOPDVisitResponse])
def list_opd_visits(
    student_id: Optional[int] = Query(None, gt=0),
    visit_date: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """List clinic OPD consultation records."""
    return MedicalService.list_opd_visits(student_id, visit_date, limit, offset)


@router.get("/opd-visits/{visit_id}", response_model=ClinicOPDVisitResponse)
def get_opd_visit(
    visit_id: int,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Get single OPD visit with dispensation history."""
    return MedicalService.get_opd_visit(visit_id)


# =============================================================================
# 3. SICK LEAVE MEDICAL CERTIFICATES (COMPATIBILITY)
# =============================================================================

@router.post("/certificates", response_model=SickLeaveCertificateResponse, status_code=status.HTTP_201_CREATED)
def issue_sick_leave_certificate(
    payload: SickLeaveCertificateCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Issue doctor medical certificate for student leave approval."""
    return MedicalService.issue_sick_leave_certificate(payload, current_user)


@router.get("/certificates", response_model=List[SickLeaveCertificateResponse])
def list_sick_leave_certificates(
    student_id: Optional[int] = Query(None, gt=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List issued sick leave certificates."""
    return MedicalService.list_sick_leave_certificates(student_id)


# =============================================================================
# 4. PATIENT HEALTHCARE PROFILES & ALLERGIES (PHASE 27)
# =============================================================================

@router.get("/patients", response_model=List[PatientProfileResponse])
def list_patient_profiles(
    search: Optional[str] = Query(None),
    patient_type: Optional[str] = Query(None),
    blood_group: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """List registered patient healthcare profiles."""
    return MedicalService.list_patient_profiles(search, patient_type, blood_group, limit, offset)


@router.post("/patients", response_model=PatientProfileDetailResponse, status_code=status.HTTP_201_CREATED)
def create_patient_profile(
    payload: PatientProfileCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Register a new patient healthcare profile with unique UHID."""
    return MedicalService.create_patient_profile(payload, current_user)


@router.get("/patients/{profile_id}", response_model=PatientProfileDetailResponse)
def get_patient_profile_by_id(
    profile_id: int,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Get detailed patient profile with recorded allergies."""
    return MedicalService.get_patient_profile(profile_id)


@router.get("/patients/uhid/{uhid}", response_model=PatientProfileDetailResponse)
def get_patient_profile_by_uhid(
    uhid: str,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Lookup patient profile by Unique Health ID (UHID)."""
    return MedicalService.get_patient_profile_by_uhid(uhid)


@router.put("/patients/{profile_id}", response_model=PatientProfileDetailResponse)
def update_patient_profile(
    profile_id: int,
    payload: PatientProfileUpdate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Update patient healthcare profile."""
    return MedicalService.update_patient_profile(profile_id, payload, current_user)


@router.post("/patients/{profile_id}/allergies", response_model=PatientAllergyResponse, status_code=status.HTTP_201_CREATED)
def add_patient_allergy(
    profile_id: int,
    payload: PatientAllergyCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Record known allergy with severity and provenance."""
    return MedicalService.add_patient_allergy(profile_id, payload, current_user)


@router.delete("/allergies/{allergy_id}", status_code=status.HTTP_200_OK)
def delete_patient_allergy(
    allergy_id: int,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Delete an allergy record."""
    return MedicalService.delete_patient_allergy(allergy_id, current_user)


# =============================================================================
# 5. CLINICS & HEALTHCARE STAFF
# =============================================================================

@router.get("/clinics", response_model=List[ClinicResponse])
def list_clinics(
    is_active: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List clinics and healthcare centers."""
    return MedicalService.list_clinics(is_active)


@router.post("/clinics", response_model=ClinicResponse, status_code=status.HTTP_201_CREATED)
def create_clinic(
    payload: ClinicCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register a new clinic facility."""
    return MedicalService.create_clinic(payload, current_user)


@router.get("/clinics/{clinic_id}", response_model=ClinicResponse)
def get_clinic(
    clinic_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single clinic details."""
    return MedicalService.get_clinic(clinic_id)


@router.get("/staff", response_model=List[HealthcareStaffResponse])
def list_healthcare_staff(
    clinic_id: Optional[int] = Query(None, gt=0),
    designation: Optional[str] = Query(None),
    is_available: Optional[bool] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List healthcare staff (doctors, nurses, pharmacists)."""
    return MedicalService.list_healthcare_staff(clinic_id, designation, is_available)


@router.post("/staff", response_model=HealthcareStaffResponse, status_code=status.HTTP_201_CREATED)
def create_healthcare_staff(
    payload: HealthcareStaffCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Onboard healthcare practitioner."""
    return MedicalService.create_healthcare_staff(payload, current_user)


# =============================================================================
# 6. CLINIC APPOINTMENTS & QUEUES
# =============================================================================

@router.post("/appointments", response_model=ClinicAppointmentResponse, status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: ClinicAppointmentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Book a clinic appointment with token allocation."""
    return MedicalService.book_appointment(payload, current_user)


@router.get("/appointments", response_model=List[ClinicAppointmentResponse])
def list_appointments(
    clinic_id: Optional[int] = Query(None, gt=0),
    doctor_id: Optional[int] = Query(None, gt=0),
    patient_profile_id: Optional[int] = Query(None, gt=0),
    appointment_date: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List appointments with filters."""
    return MedicalService.list_appointments(clinic_id, doctor_id, patient_profile_id, appointment_date, status_filter, limit, offset)


@router.get("/appointments/{appointment_id}", response_model=ClinicAppointmentResponse)
def get_appointment(
    appointment_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single appointment details."""
    return MedicalService.get_appointment(appointment_id)


@router.put("/appointments/{appointment_id}/status", response_model=ClinicAppointmentResponse)
def update_appointment_status(
    appointment_id: int,
    payload: ClinicAppointmentStatusUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update appointment queue status."""
    return MedicalService.update_appointment_status(appointment_id, payload, current_user)


# =============================================================================
# 7. CLINICAL CONSULTATIONS & VITALS
# =============================================================================

@router.post("/consultations", response_model=ClinicConsultationResponse, status_code=status.HTTP_201_CREATED)
def create_consultation(
    payload: ClinicConsultationCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Record clinical examination, diagnosis and treatment plan."""
    return MedicalService.create_consultation(payload, current_user)


@router.get("/consultations", response_model=List[ClinicConsultationResponse])
def list_consultations(
    patient_profile_id: Optional[int] = Query(None, gt=0),
    doctor_id: Optional[int] = Query(None, gt=0),
    clinic_id: Optional[int] = Query(None, gt=0),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """List consultations."""
    return MedicalService.list_consultations(patient_profile_id, doctor_id, clinic_id, limit, offset)


@router.get("/consultations/{consultation_id}", response_model=ClinicConsultationResponse)
def get_consultation(
    consultation_id: int,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Get single consultation details."""
    return MedicalService.get_consultation(consultation_id)


@router.post("/vitals", response_model=PatientVitalsResponse, status_code=status.HTTP_201_CREATED)
def record_vitals(
    payload: PatientVitalsCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Record patient vital signs."""
    return MedicalService.record_vitals(payload, current_user)


@router.get("/patients/{profile_id}/vitals", response_model=List[PatientVitalsResponse])
def list_patient_vitals(
    profile_id: int,
    limit: int = Query(20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """List patient vital history."""
    return MedicalService.list_patient_vitals(profile_id, limit)


# =============================================================================
# 8. PHARMACY MEDICINES & BATCHES
# =============================================================================

@router.get("/pharmacy/medicines", response_model=List[PharmacyMedicineResponse])
def list_pharmacy_medicines(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List medicines in pharmacy catalog with aggregated current stock."""
    return MedicalService.list_medicines(category, search, is_active, limit, offset)


@router.post("/pharmacy/medicines", response_model=PharmacyMedicineResponse, status_code=status.HTTP_201_CREATED)
def create_pharmacy_medicine(
    payload: PharmacyMedicineCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Add a new medicine to the institutional pharmacy formulary."""
    return MedicalService.create_medicine(payload, current_user)


@router.get("/pharmacy/medicines/{medicine_id}", response_model=PharmacyMedicineResponse)
def get_pharmacy_medicine(
    medicine_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single medicine details with active stock."""
    return MedicalService.get_medicine(medicine_id)


@router.put("/pharmacy/medicines/{medicine_id}", response_model=PharmacyMedicineResponse)
def update_pharmacy_medicine(
    medicine_id: int,
    payload: PharmacyMedicineUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update medicine specifications or reorder thresholds."""
    return MedicalService.update_medicine(medicine_id, payload, current_user)


@router.post("/pharmacy/batches", response_model=PharmacyBatchResponse, status_code=status.HTTP_201_CREATED)
def create_pharmacy_batch(
    payload: PharmacyBatchCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Receive and log a medicine inventory batch."""
    return MedicalService.create_batch(payload, current_user)


@router.get("/pharmacy/batches", response_model=List[PharmacyBatchResponse])
def list_pharmacy_batches(
    medicine_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List pharmacy batches."""
    return MedicalService.list_batches(medicine_id, status_filter)


# =============================================================================
# 9. MEDICAL PRESCRIPTIONS
# =============================================================================

@router.post("/prescriptions", response_model=MedicalPrescriptionResponse, status_code=status.HTTP_201_CREATED)
def create_prescription(
    payload: MedicalPrescriptionCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Issue a doctor prescription with dosage and frequency instructions."""
    return MedicalService.create_prescription(payload, current_user)


@router.get("/prescriptions", response_model=List[MedicalPrescriptionResponse])
def list_prescriptions(
    patient_profile_id: Optional[int] = Query(None, gt=0),
    doctor_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """List prescriptions."""
    return MedicalService.list_prescriptions(patient_profile_id, doctor_id, status_filter, limit, offset)


@router.get("/prescriptions/{prescription_id}", response_model=MedicalPrescriptionResponse)
def get_prescription(
    prescription_id: int,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Get single prescription details with items."""
    return MedicalService.get_prescription(prescription_id)


# =============================================================================
# 10. MEDICINE DISPENSATIONS
# =============================================================================

@router.post("/pharmacy/dispensations", response_model=MedicineDispensationResponse, status_code=status.HTTP_201_CREATED)
def dispense_medicine(
    payload: MedicineDispensationCreate,
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """Dispense medicine from active non-expired batch, deducting stock safely."""
    return MedicalService.dispense_medicine(payload, current_user)


@router.get("/pharmacy/dispensations", response_model=List[MedicineDispensationResponse])
def list_dispensations(
    patient_profile_id: Optional[int] = Query(None, gt=0),
    medicine_id: Optional[int] = Query(None, gt=0),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(CLINICAL_ACCESS)
):
    """List medicine dispensation logs."""
    return MedicalService.list_dispensations(patient_profile_id, medicine_id, limit, offset)


# =============================================================================
# 11. SICK BAY & INPATIENT OBSERVATION
# =============================================================================

@router.get("/sickbay/beds", response_model=List[SickBayBedResponse])
def list_sick_bay_beds(
    clinic_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List sick bay beds with real-time status."""
    return MedicalService.list_sick_bay_beds(clinic_id, status_filter)


@router.post("/sickbay/beds", response_model=SickBayBedResponse, status_code=status.HTTP_201_CREATED)
def create_sick_bay_bed(
    payload: SickBayBedCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register a new sick bay bed."""
    return MedicalService.create_sick_bay_bed(payload, current_user)


@router.post("/sickbay/admissions", response_model=SickBayAdmissionResponse, status_code=status.HTTP_201_CREATED)
def admit_to_sick_bay(
    payload: SickBayAdmissionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Admit patient to sick bay bed for monitoring."""
    return MedicalService.admit_to_sick_bay(payload, current_user)


@router.put("/sickbay/admissions/{admission_id}/discharge", response_model=SickBayAdmissionResponse)
def discharge_from_sick_bay(
    admission_id: int,
    payload: SickBayDischargeDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Discharge patient from sick bay and free the bed."""
    return MedicalService.discharge_from_sick_bay(admission_id, payload, current_user)


@router.get("/sickbay/admissions", response_model=List[SickBayAdmissionResponse])
def list_sick_bay_admissions(
    patient_profile_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List sick bay admissions."""
    return MedicalService.list_sick_bay_admissions(patient_profile_id, status_filter, limit, offset)


@router.get("/sickbay/admissions/{admission_id}", response_model=SickBayAdmissionResponse)
def get_sick_bay_admission(
    admission_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single sick bay admission details."""
    return MedicalService.get_sick_bay_admission(admission_id)


# =============================================================================
# 12. MEDICAL EMERGENCIES & TRANSPORT DISPATCH
# =============================================================================

@router.post("/emergencies", response_model=MedicalEmergencyResponse, status_code=status.HTTP_201_CREATED)
def report_emergency(
    payload: MedicalEmergencyCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Report a medical emergency with severity triage."""
    return MedicalService.report_emergency(payload, current_user)


@router.get("/emergencies", response_model=List[MedicalEmergencyResponse])
def list_emergencies(
    severity: Optional[str] = Query(None),
    triage_status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None, gt=0),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List medical emergencies."""
    return MedicalService.list_emergencies(severity, triage_status, hostel_id, limit, offset)


@router.get("/emergencies/{emergency_id}", response_model=MedicalEmergencyResponse)
def get_emergency(
    emergency_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get emergency incident details."""
    return MedicalService.get_emergency(emergency_id)


@router.put("/emergencies/{emergency_id}/triage", response_model=MedicalEmergencyResponse)
def update_emergency_triage(
    emergency_id: int,
    payload: MedicalEmergencyTriageUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update emergency incident triage status and notes."""
    return MedicalService.update_emergency_triage(emergency_id, payload, current_user)


@router.post("/emergencies/transports", response_model=EmergencyTransportResponse, status_code=status.HTTP_201_CREATED)
def dispatch_emergency_transport(
    payload: EmergencyTransportDispatchCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Dispatch ambulance or emergency vehicle."""
    return MedicalService.dispatch_emergency_transport(payload, current_user)


@router.put("/emergencies/transports/{transport_id}/handover", response_model=EmergencyTransportResponse)
def update_transport_status(
    transport_id: int,
    payload: EmergencyTransportHandoverDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update ambulance transport status and hospital handover notes."""
    return MedicalService.update_transport_status(transport_id, payload, current_user)


@router.get("/emergencies/transports", response_model=List[EmergencyTransportResponse])
def list_emergency_transports(
    emergency_id: Optional[int] = Query(None, gt=0),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List emergency transports."""
    return MedicalService.list_emergency_transports(emergency_id, limit, offset)


# =============================================================================
# 13. MEDICAL REFERRALS & HOSPITALS
# =============================================================================

@router.post("/referrals", response_model=MedicalReferralResponse, status_code=status.HTTP_201_CREATED)
def create_referral(
    payload: MedicalReferralCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create external hospital referral."""
    return MedicalService.create_referral(payload, current_user)


@router.get("/referrals", response_model=List[MedicalReferralResponse])
def list_referrals(
    patient_profile_id: Optional[int] = Query(None, gt=0),
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List external hospital referrals."""
    return MedicalService.list_referrals(patient_profile_id, status_filter, limit, offset)


@router.get("/referrals/{referral_id}", response_model=MedicalReferralResponse)
def get_referral(
    referral_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single referral details."""
    return MedicalService.get_referral(referral_id)


@router.put("/referrals/{referral_id}", response_model=MedicalReferralResponse)
def update_referral(
    referral_id: int,
    payload: MedicalReferralUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update external referral outcome."""
    return MedicalService.update_referral(referral_id, payload, current_user)


# =============================================================================
# 14. MEDICAL EXPENSES & BILLING
# =============================================================================

@router.post("/expenses", response_model=MedicalExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_medical_expense(
    payload: MedicalExpenseCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record medical service expense with integer paise precision."""
    return MedicalService.create_medical_expense(payload, current_user)


@router.get("/expenses", response_model=List[MedicalExpenseResponse])
def list_medical_expenses(
    patient_profile_id: Optional[int] = Query(None, gt=0),
    payment_status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List medical expenses."""
    return MedicalService.list_medical_expenses(patient_profile_id, payment_status, limit, offset)


@router.get("/expenses/{expense_id}", response_model=MedicalExpenseResponse)
def get_medical_expense(
    expense_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single medical expense record."""
    return MedicalService.get_medical_expense(expense_id)


@router.put("/expenses/{expense_id}/payment", response_model=MedicalExpenseResponse)
def update_expense_payment(
    expense_id: int,
    payload: MedicalExpensePaymentUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update medical expense settlement status."""
    return MedicalService.update_expense_payment(expense_id, payload, current_user)


# =============================================================================
# 15. DASHBOARDS & 18 OPERATIONAL REPORTS
# =============================================================================

@router.get("/dashboard/metrics", response_model=HealthcareDashboardMetricsResponse)
def get_healthcare_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get aggregated clinical and operational healthcare metrics."""
    return MedicalService.get_healthcare_dashboard_metrics()


@router.get("/pharmacy/dashboard/metrics", response_model=PharmacyDashboardMetricsResponse)
def get_pharmacy_dashboard_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get aggregated pharmacy stock and dispensation metrics."""
    return MedicalService.get_pharmacy_dashboard_metrics()


@router.get("/reports/{report_name}")
def get_operational_report(
    report_name: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Execute one of the 18 dedicated healthcare and pharmacy operational reports."""
    return MedicalService.get_report_data(report_name)
