"""Medical, Healthcare, Pharmacy, Sick Bay and Emergency Management DTOs.

Milestone: Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms), Zero-Defect Clinical Records & Strict Confidentiality
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# =============================================================================
# 1. CLINICS & FACILITIES
# =============================================================================

class ClinicCreate(BaseModel):
    clinic_code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=3, max_length=150)
    hostel_id: Optional[int] = Field(None, gt=0)
    location_description: Optional[str] = Field("", max_length=255)
    operating_hours: str = Field("08:00 - 20:00", max_length=100)
    emergency_contact_phone: Optional[str] = Field("", max_length=30)
    is_active: bool = Field(True)


class ClinicUpdate(BaseModel):
    name: Optional[str] = None
    hostel_id: Optional[int] = None
    location_description: Optional[str] = None
    operating_hours: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    is_active: Optional[bool] = None


class ClinicResponse(BaseModel):
    id: int
    clinic_code: str
    name: str
    hostel_id: Optional[int] = None
    location_description: Optional[str] = ""
    operating_hours: str
    emergency_contact_phone: Optional[str] = ""
    is_active: bool
    created_at: str
    updated_at: str


# =============================================================================
# 2. HEALTHCARE STAFF
# =============================================================================

class HealthcareStaffCreate(BaseModel):
    staff_code: str = Field(..., min_length=3, max_length=50)
    user_id: Optional[int] = Field(None, gt=0)
    employee_id: Optional[int] = Field(None, gt=0)
    full_name: str = Field(..., min_length=3, max_length=150)
    designation: str = Field(..., description="Doctor, Nurse, Pharmacist, Medical_Assistant, Clinic_Administrator")
    specialization: Optional[str] = Field("General Medicine", max_length=150)
    license_number: Optional[str] = Field("", max_length=100)
    phone: str = Field(..., min_length=6, max_length=30)
    email: Optional[str] = Field("", max_length=100)
    clinic_id: Optional[int] = Field(None, gt=0)
    duty_shift: str = Field("Day", description="Morning, Day, Evening, Night, Rotational")


class HealthcareStaffUpdate(BaseModel):
    full_name: Optional[str] = None
    designation: Optional[str] = None
    specialization: Optional[str] = None
    license_number: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    clinic_id: Optional[int] = None
    duty_shift: Optional[str] = None
    is_available: Optional[bool] = None
    is_active: Optional[bool] = None


class HealthcareStaffResponse(BaseModel):
    id: int
    staff_code: str
    user_id: Optional[int] = None
    employee_id: Optional[int] = None
    full_name: str
    designation: str
    specialization: Optional[str] = "General Medicine"
    license_number: Optional[str] = ""
    phone: str
    email: Optional[str] = ""
    clinic_id: Optional[int] = None
    duty_shift: str
    is_available: bool
    is_active: bool
    created_at: str
    updated_at: str


# =============================================================================
# 3. PATIENT PROFILES & ALLERGIES
# =============================================================================

class PatientAllergyCreate(BaseModel):
    allergen: str = Field(..., min_length=2, max_length=150)
    allergy_type: str = Field("Drug", description="Drug, Food, Environmental, Insect, Other")
    severity: str = Field("Moderate", description="Mild, Moderate, Severe, Life_Threatening")
    reaction_description: Optional[str] = Field("", max_length=500)
    provenance: str = Field("Patient_Reported", description="Patient_Reported, Clinician_Recorded, Verified")


class PatientAllergyResponse(BaseModel):
    id: int
    patient_profile_id: int
    allergen: str
    allergy_type: str
    severity: str
    reaction_description: Optional[str] = ""
    provenance: str
    verified_by_doctor_id: Optional[int] = None
    recorded_at: str


class PatientProfileCreate(BaseModel):
    patient_type: str = Field("Student", description="Student, Employee, Visitor")
    patient_id: int = Field(..., gt=0)
    unique_health_id: Optional[str] = None
    full_name: str = Field(..., min_length=2, max_length=150)
    blood_group: str = Field("Unknown", description="A+, A-, B+, B-, AB+, AB-, O+, O-, Unknown")
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    emergency_contact_name: str = Field(..., min_length=2, max_length=150)
    emergency_contact_phone: str = Field(..., min_length=6, max_length=30)
    emergency_contact_relation: Optional[str] = Field("Guardian", max_length=100)
    chronic_conditions: Optional[str] = Field("", max_length=500)
    ongoing_medications: Optional[str] = Field("", max_length=500)
    vaccination_summary: Optional[str] = Field("", max_length=500)
    insurance_provider: Optional[str] = Field("", max_length=150)
    insurance_policy_number: Optional[str] = Field("", max_length=100)
    dietary_restrictions: Optional[str] = Field("", max_length=500)
    allergies: Optional[List[PatientAllergyCreate]] = Field(default_factory=list)


class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    blood_group: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    emergency_contact_relation: Optional[str] = None
    chronic_conditions: Optional[str] = None
    ongoing_medications: Optional[str] = None
    vaccination_summary: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_policy_number: Optional[str] = None
    dietary_restrictions: Optional[str] = None


class PatientProfileResponse(BaseModel):
    id: int
    patient_type: str
    patient_id: int
    unique_health_id: str
    full_name: str
    blood_group: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    emergency_contact_name: str
    emergency_contact_phone: str
    emergency_contact_relation: Optional[str] = "Guardian"
    chronic_conditions: Optional[str] = ""
    ongoing_medications: Optional[str] = ""
    vaccination_summary: Optional[str] = ""
    insurance_provider: Optional[str] = ""
    insurance_policy_number: Optional[str] = ""
    dietary_restrictions: Optional[str] = ""
    created_at: str
    updated_at: str


class PatientProfileDetailResponse(PatientProfileResponse):
    allergies: List[PatientAllergyResponse] = Field(default_factory=list)


# =============================================================================
# 4. APPOINTMENTS & QUEUE MANAGEMENT
# =============================================================================

class ClinicAppointmentCreate(BaseModel):
    clinic_id: int = Field(..., gt=0)
    patient_profile_id: int = Field(..., gt=0)
    doctor_id: Optional[int] = Field(None, gt=0)
    appointment_date: str = Field(..., description="YYYY-MM-DD")
    time_slot: str = Field(..., description="e.g. 09:30 - 09:45")
    appointment_reason: str = Field(..., min_length=3, max_length=500)


class ClinicAppointmentStatusUpdate(BaseModel):
    status: str = Field(..., description="Scheduled, Checked_In, In_Consultation, Completed, Cancelled, No_Show")
    cancelled_reason: Optional[str] = None


class ClinicAppointmentResponse(BaseModel):
    id: int
    appointment_number: str
    clinic_id: int
    patient_profile_id: int
    doctor_id: Optional[int] = None
    appointment_date: str
    time_slot: str
    token_number: int
    appointment_reason: str
    status: str
    cancelled_reason: Optional[str] = None
    created_at: str
    updated_at: str
    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None
    clinic_name: Optional[str] = None


# =============================================================================
# 5. CLINICAL VITALS
# =============================================================================

class PatientVitalsCreate(BaseModel):
    patient_profile_id: int = Field(..., gt=0)
    consultation_id: Optional[int] = Field(None, gt=0)
    opd_visit_id: Optional[int] = Field(None, gt=0)
    systolic_bp: Optional[int] = Field(None, ge=50, le=260)
    diastolic_bp: Optional[int] = Field(None, ge=30, le=160)
    pulse_rate: Optional[int] = Field(None, ge=30, le=220)
    temperature_f: Optional[float] = Field(None, ge=90.0, le=112.0)
    respiratory_rate: Optional[int] = Field(None, ge=5, le=60)
    spo2_pct: Optional[int] = Field(None, ge=50, le=100)
    height_cm: Optional[float] = Field(None, ge=40.0, le=260.0)
    weight_kg: Optional[float] = Field(None, ge=10.0, le=300.0)
    remarks: Optional[str] = Field("", max_length=500)


class PatientVitalsResponse(BaseModel):
    id: int
    patient_profile_id: int
    consultation_id: Optional[int] = None
    opd_visit_id: Optional[int] = None
    recorded_by_staff_id: Optional[int] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    pulse_rate: Optional[int] = None
    temperature_f: Optional[float] = None
    respiratory_rate: Optional[int] = None
    spo2_pct: Optional[int] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    bmi: Optional[float] = None
    is_abnormal: bool
    abnormal_findings_summary: Optional[str] = ""
    remarks: Optional[str] = ""
    recorded_at: str


# =============================================================================
# 6. CLINICAL CONSULTATIONS
# =============================================================================

class ClinicConsultationCreate(BaseModel):
    clinic_id: int = Field(..., gt=0)
    patient_profile_id: int = Field(..., gt=0)
    doctor_id: int = Field(..., gt=0)
    appointment_id: Optional[int] = Field(None, gt=0)
    opd_visit_id: Optional[int] = Field(None, gt=0)
    chief_complaints: str = Field(..., min_length=2)
    symptom_duration_days: int = Field(1, ge=1, le=365)
    examination_findings: Optional[str] = Field("", max_length=1000)
    provisional_diagnosis: str = Field(..., min_length=2, max_length=255)
    final_diagnosis: Optional[str] = Field("", max_length=255)
    clinical_notes: Optional[str] = Field("", max_length=1000)
    bed_rest_recommended: bool = Field(False)
    bed_rest_days: int = Field(0, ge=0, le=30)
    sick_bay_admit_advised: bool = Field(False)
    referral_advised: bool = Field(False)
    follow_up_date: Optional[str] = None
    vitals: Optional[PatientVitalsCreate] = None


class ClinicConsultationResponse(BaseModel):
    id: int
    consultation_number: str
    opd_visit_id: Optional[int] = None
    appointment_id: Optional[int] = None
    clinic_id: int
    patient_profile_id: int
    doctor_id: int
    chief_complaints: str
    symptom_duration_days: int
    examination_findings: Optional[str] = ""
    provisional_diagnosis: str
    final_diagnosis: Optional[str] = ""
    clinical_notes: Optional[str] = ""
    bed_rest_recommended: bool
    bed_rest_days: int
    sick_bay_admit_advised: bool
    referral_advised: bool
    follow_up_date: Optional[str] = None
    status: str
    created_at: str
    updated_at: str
    doctor_name: Optional[str] = None
    patient_name: Optional[str] = None


# =============================================================================
# 7. PHARMACY MEDICINES & BATCHES
# =============================================================================

class PharmacyMedicineCreate(BaseModel):
    medicine_code: str = Field(..., min_length=3, max_length=50)
    generic_name: str = Field(..., min_length=2, max_length=150)
    brand_name: str = Field(..., min_length=2, max_length=150)
    category: str = Field("General", description="Antibiotic, Analgesic, Antipyretic, Antihistamine, Antacid, First_Aid, Chronic, General, Emergency, Other")
    dosage_form: str = Field(..., description="Tablet, Capsule, Syrup, Injection, Ointment, Drops, Inhaler, Powder, Bandage, Other")
    strength: str = Field(..., min_length=1, max_length=50)
    manufacturer: Optional[str] = Field("", max_length=150)
    unit_of_measure: str = Field("Piece", max_length=50)
    unit_price_paise: int = Field(0, ge=0)
    reorder_threshold: int = Field(50, ge=0)
    storage_instructions: Optional[str] = Field("Room Temperature", max_length=150)
    requires_prescription: bool = Field(True)


class PharmacyMedicineUpdate(BaseModel):
    generic_name: Optional[str] = None
    brand_name: Optional[str] = None
    category: Optional[str] = None
    dosage_form: Optional[str] = None
    strength: Optional[str] = None
    manufacturer: Optional[str] = None
    unit_of_measure: Optional[str] = None
    unit_price_paise: Optional[int] = None
    reorder_threshold: Optional[int] = None
    storage_instructions: Optional[str] = None
    requires_prescription: Optional[bool] = None
    is_active: Optional[bool] = None


class PharmacyMedicineResponse(BaseModel):
    id: int
    medicine_code: str
    generic_name: str
    brand_name: str
    category: str
    dosage_form: str
    strength: str
    manufacturer: Optional[str] = ""
    unit_of_measure: str
    unit_price_paise: int
    reorder_threshold: int
    storage_instructions: Optional[str] = "Room Temperature"
    requires_prescription: bool
    is_active: bool
    total_stock: Optional[int] = 0
    created_at: str
    updated_at: str


class PharmacyBatchCreate(BaseModel):
    medicine_id: int = Field(..., gt=0)
    batch_number: str = Field(..., min_length=2, max_length=50)
    mfg_date: str = Field(..., description="YYYY-MM-DD")
    expiry_date: str = Field(..., description="YYYY-MM-DD")
    initial_quantity: int = Field(..., gt=0)
    purchase_cost_paise: int = Field(0, ge=0)
    mrp_paise: int = Field(0, ge=0)
    supplier_name: Optional[str] = Field("", max_length=150)
    received_date: str = Field(..., description="YYYY-MM-DD")


class PharmacyBatchResponse(BaseModel):
    id: int
    medicine_id: int
    batch_number: str
    mfg_date: str
    expiry_date: str
    initial_quantity: int
    current_stock: int
    purchase_cost_paise: int
    mrp_paise: int
    status: str
    supplier_name: Optional[str] = ""
    received_date: str
    created_at: str
    updated_at: str
    medicine_name: Optional[str] = None


# =============================================================================
# 8. MEDICAL PRESCRIPTIONS
# =============================================================================

class PrescriptionItemCreate(BaseModel):
    medicine_id: int = Field(..., gt=0)
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field("OD", description="OD, BD, TDS, QID, SOS, PRN, Stat")
    duration_days: int = Field(..., gt=0, le=90)
    quantity_prescribed: int = Field(..., gt=0)
    instructions: Optional[str] = Field("", max_length=255)


class PrescriptionItemResponse(BaseModel):
    id: int
    prescription_id: int
    medicine_id: int
    medicine_name: Optional[str] = None
    dosage: str
    frequency: str
    duration_days: int
    quantity_prescribed: int
    quantity_dispensed: int
    instructions: Optional[str] = ""
    dispensation_status: str


class MedicalPrescriptionCreate(BaseModel):
    consultation_id: Optional[int] = Field(None, gt=0)
    patient_profile_id: int = Field(..., gt=0)
    doctor_id: int = Field(..., gt=0)
    prescribed_date: str = Field(..., description="YYYY-MM-DD")
    diagnosis_summary: str = Field(..., min_length=2, max_length=255)
    special_instructions: Optional[str] = Field("", max_length=500)
    valid_until: str = Field(..., description="YYYY-MM-DD")
    items: List[PrescriptionItemCreate] = Field(..., min_items=1)


class MedicalPrescriptionResponse(BaseModel):
    id: int
    prescription_number: str
    consultation_id: Optional[int] = None
    patient_profile_id: int
    doctor_id: int
    prescribed_date: str
    diagnosis_summary: str
    special_instructions: Optional[str] = ""
    valid_until: str
    status: str
    created_at: str
    updated_at: str
    doctor_name: Optional[str] = None
    patient_name: Optional[str] = None
    items: List[PrescriptionItemResponse] = Field(default_factory=list)


# =============================================================================
# 9. MEDICINE DISPENSATIONS
# =============================================================================

class MedicineDispensationCreate(BaseModel):
    prescription_id: Optional[int] = Field(None, gt=0)
    prescription_item_id: Optional[int] = Field(None, gt=0)
    opd_visit_id: Optional[int] = Field(None, gt=0)
    patient_profile_id: int = Field(..., gt=0)
    medicine_id: int = Field(..., gt=0)
    batch_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)
    notes: Optional[str] = Field("", max_length=255)


class MedicineDispensationResponse(BaseModel):
    id: int
    dispensation_code: str
    prescription_id: Optional[int] = None
    prescription_item_id: Optional[int] = None
    opd_visit_id: Optional[int] = None
    patient_profile_id: int
    medicine_id: int
    medicine_name: Optional[str] = None
    batch_id: int
    batch_number: Optional[str] = None
    quantity: int
    unit_price_paise: int
    total_price_paise: int
    dispensed_by_staff_id: Optional[int] = None
    dispensed_at: str
    notes: Optional[str] = ""


# =============================================================================
# 10. SICK BAY & INPATIENT OBSERVATION
# =============================================================================

class SickBayBedCreate(BaseModel):
    bed_code: str = Field(..., min_length=3, max_length=50)
    clinic_id: int = Field(..., gt=0)
    ward_name: str = Field("General Observation", max_length=100)
    room_number: str = Field(..., min_length=1, max_length=50)
    bed_number: str = Field(..., min_length=1, max_length=50)
    bed_type: str = Field("General", description="General, Isolation, Emergency, ICU_Holding")


class SickBayBedResponse(BaseModel):
    id: int
    bed_code: str
    clinic_id: int
    ward_name: str
    room_number: str
    bed_number: str
    bed_type: str
    status: str
    is_active: bool
    created_at: str
    updated_at: str


class SickBayAdmissionCreate(BaseModel):
    patient_profile_id: int = Field(..., gt=0)
    bed_id: int = Field(..., gt=0)
    admitted_by_doctor_id: int = Field(..., gt=0)
    expected_discharge_date: Optional[str] = None
    reason_for_admission: str = Field(..., min_length=3)
    admission_diagnosis: str = Field(..., min_length=2)
    vitals_interval_hours: int = Field(4, gt=0, le=24)


class SickBayDischargeDTO(BaseModel):
    discharge_summary: str = Field(..., min_length=5)
    discharged_by_doctor_id: Optional[int] = Field(None, gt=0)


class SickBayAdmissionResponse(BaseModel):
    id: int
    admission_number: str
    patient_profile_id: int
    bed_id: int
    admitted_by_doctor_id: int
    admitted_at: str
    discharged_at: Optional[str] = None
    expected_discharge_date: Optional[str] = None
    reason_for_admission: str
    admission_diagnosis: str
    discharge_summary: Optional[str] = None
    discharged_by_doctor_id: Optional[int] = None
    vitals_interval_hours: int
    status: str
    created_at: str
    updated_at: str
    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None
    bed_code: Optional[str] = None


# =============================================================================
# 11. MEDICAL EMERGENCIES & TRANSPORTS
# =============================================================================

class MedicalEmergencyCreate(BaseModel):
    patient_profile_id: Optional[int] = Field(None, gt=0)
    patient_name: str = Field(..., min_length=2, max_length=150)
    patient_type: str = Field("Student", description="Student, Employee, Visitor, Unknown")
    emergency_type: str = Field(..., description="Cardiac, Respiratory, Allergic_Reaction, Trauma_Fracture, Bleeding, Unconscious, Burn, Poisoning, Seizure, Acute_Pain, Other")
    severity: str = Field("High", description="Low, Moderate, High, Critical")
    incident_location: str = Field(..., min_length=3, max_length=255)
    hostel_id: Optional[int] = Field(None, gt=0)
    chief_complaint: str = Field(..., min_length=3)
    on_scene_treatment: Optional[str] = Field("", max_length=1000)


class MedicalEmergencyTriageUpdate(BaseModel):
    triage_status: str = Field(..., description="Reported, Responder_Dispatched, First_Aid_Administered, Ambulance_Dispatched, Transported_To_Hospital, Stabilized, Resolved, False_Alarm")
    doctor_in_charge_id: Optional[int] = Field(None, gt=0)
    on_scene_treatment: Optional[str] = None
    resolution_notes: Optional[str] = None


class MedicalEmergencyResponse(BaseModel):
    id: int
    emergency_code: str
    patient_profile_id: Optional[int] = None
    patient_name: str
    patient_type: str
    emergency_type: str
    severity: str
    incident_location: str
    hostel_id: Optional[int] = None
    reported_by_user_id: Optional[int] = None
    reported_at: str
    chief_complaint: str
    on_scene_treatment: Optional[str] = ""
    triage_status: str
    doctor_in_charge_id: Optional[int] = None
    resolved_at: Optional[str] = None
    resolution_notes: Optional[str] = ""
    created_at: str
    updated_at: str


class EmergencyTransportDispatchCreate(BaseModel):
    emergency_id: int = Field(..., gt=0)
    vehicle_id: Optional[int] = Field(None, gt=0)
    driver_id: Optional[int] = Field(None, gt=0)
    destination_hospital_name: str = Field(..., min_length=3, max_length=150)
    destination_address: Optional[str] = Field("", max_length=255)
    paramedic_staff_name: Optional[str] = Field("", max_length=100)


class EmergencyTransportHandoverDTO(BaseModel):
    status: str = Field("Arrived_At_Hospital", description="Arrived_At_Hospital, Handover_Completed, Returned, Cancelled")
    handover_notes: str = Field(..., min_length=3)


class EmergencyTransportResponse(BaseModel):
    id: int
    transport_code: str
    emergency_id: int
    patient_profile_id: Optional[int] = None
    vehicle_id: Optional[int] = None
    driver_id: Optional[int] = None
    destination_hospital_name: str
    destination_address: Optional[str] = ""
    dispatch_time: str
    hospital_arrival_time: Optional[str] = None
    return_time: Optional[str] = None
    paramedic_staff_name: Optional[str] = ""
    handover_notes: Optional[str] = ""
    status: str
    created_at: str


# =============================================================================
# 12. MEDICAL REFERRALS & HOSPITALS
# =============================================================================

class MedicalReferralCreate(BaseModel):
    patient_profile_id: int = Field(..., gt=0)
    consultation_id: Optional[int] = Field(None, gt=0)
    emergency_id: Optional[int] = Field(None, gt=0)
    referring_doctor_id: int = Field(..., gt=0)
    destination_hospital_name: str = Field(..., min_length=3, max_length=150)
    specialist_department: str = Field(..., min_length=2, max_length=100)
    referral_reason: str = Field(..., min_length=3)
    clinical_summary: str = Field(..., min_length=5)
    urgency: str = Field("Routine", description="Routine, Priority, Immediate_Emergency")
    transport_needed: bool = Field(False)


class MedicalReferralUpdate(BaseModel):
    status: str = Field(..., description="Referred, Appointment_Fixed, Consulted_External, Discharged_Back, Follow_Up_Received")
    feedback_notes: Optional[str] = None


class MedicalReferralResponse(BaseModel):
    id: int
    referral_code: str
    patient_profile_id: int
    consultation_id: Optional[int] = None
    emergency_id: Optional[int] = None
    referring_doctor_id: int
    destination_hospital_name: str
    specialist_department: str
    referral_reason: str
    clinical_summary: str
    urgency: str
    transport_needed: bool
    status: str
    feedback_notes: Optional[str] = ""
    referred_at: str
    created_at: str
    updated_at: str
    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None


# =============================================================================
# 13. MEDICAL BILLING & EXPENSES
# =============================================================================

class MedicalExpenseCreate(BaseModel):
    patient_profile_id: int = Field(..., gt=0)
    service_type: str = Field(..., description="Consultation, Pharmacy, Sick_Bay, Ambulance_Transport, Diagnostic_Test, Consumables, Emergency_Care")
    reference_table: Optional[str] = None
    reference_id: Optional[int] = None
    gross_amount_paise: int = Field(..., ge=0)
    subsidy_amount_paise: int = Field(0, ge=0)
    discount_amount_paise: int = Field(0, ge=0)
    billing_category: str = Field("Institutional_Free", description="Institutional_Free, Subsidized, Chargeable, Covered_By_Insurance")
    payment_status: str = Field("Paid", description="Paid, Pending, Waived, Student_Account_Debited")
    remarks: Optional[str] = Field("", max_length=255)


class MedicalExpensePaymentUpdate(BaseModel):
    payment_status: str = Field(..., description="Paid, Pending, Waived, Student_Account_Debited")
    remarks: Optional[str] = None


class MedicalExpenseResponse(BaseModel):
    id: int
    expense_code: str
    patient_profile_id: int
    service_type: str
    reference_table: Optional[str] = None
    reference_id: Optional[int] = None
    gross_amount_paise: int
    subsidy_amount_paise: int
    discount_amount_paise: int
    net_amount_paise: int
    billing_category: str
    payment_status: str
    paid_at: Optional[str] = None
    billed_by_user_id: Optional[int] = None
    remarks: Optional[str] = ""
    created_at: str
    patient_name: Optional[str] = None


# =============================================================================
# 14. OPERATIONAL DASHBOARDS & METRICS
# =============================================================================

class HealthcareDashboardMetricsResponse(BaseModel):
    total_patients_registered: int
    total_clinics_active: int
    total_staff_on_duty: int
    today_appointments_count: int
    today_consultations_count: int
    active_sick_bay_admissions: int
    available_sick_bay_beds: int
    total_emergencies_reported_this_month: int
    active_emergencies_count: int
    low_stock_medicines_count: int
    expiring_soon_batches_count: int


class PharmacyDashboardMetricsResponse(BaseModel):
    total_medicines: int
    total_batches: int
    total_stock_units: int
    low_stock_medicines: int
    quarantined_batches: int
    expired_batches: int
    today_dispensations_count: int
    today_dispensation_value_paise: int
