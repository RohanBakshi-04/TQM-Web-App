"""Medical, Healthcare, OPD Visits, Dispensations and Sick Leave Certificates DTOs.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Healthcare Records
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class StudentMedicalProfileCreateOrUpdate(BaseModel):
    student_id: int = Field(..., gt=0)
    blood_group: str = Field(..., description="A+, A-, B+, B-, AB+, AB-, O+, O-")
    known_allergies: Optional[str] = Field("", max_length=500)
    chronic_conditions: Optional[str] = Field("", max_length=500)
    emergency_contact_name: str = Field(..., min_length=2, max_length=150)
    emergency_contact_phone: str = Field(..., min_length=6, max_length=30)
    current_medications: Optional[str] = Field("", max_length=500)
    dietary_restrictions: Optional[str] = Field("", max_length=500)
    insurance_policy_no: Optional[str] = Field("", max_length=100)


class StudentMedicalProfileResponse(BaseModel):
    id: int
    student_id: int
    blood_group: str
    known_allergies: Optional[str] = ""
    chronic_conditions: Optional[str] = ""
    emergency_contact_name: str
    emergency_contact_phone: str
    current_medications: Optional[str] = ""
    dietary_restrictions: Optional[str] = ""
    insurance_policy_no: Optional[str] = ""
    created_at: str
    updated_at: str


class ClinicDispensationItemDTO(BaseModel):
    medicine_name: str = Field(..., min_length=2, max_length=150)
    dosage: str = Field(..., min_length=1, max_length=100)
    quantity_dispensed: int = Field(..., gt=0)
    batch_number: Optional[str] = Field("", max_length=50)
    expiry_date: Optional[str] = None


class ClinicOPDVisitCreate(BaseModel):
    student_id: int = Field(..., gt=0)
    visit_date: str = Field(..., description="YYYY-MM-DD")
    vitals_bp: Optional[str] = Field("", max_length=20)
    vitals_pulse: Optional[int] = Field(0, ge=0, le=250)
    vitals_temp_f: Optional[float] = Field(98.6, ge=90.0, le=110.0)
    vitals_spo2: Optional[int] = Field(99, ge=50, le=100)
    symptoms: str = Field(..., min_length=2)
    diagnosis: str = Field(..., min_length=2)
    prescription: Optional[str] = Field("", max_length=1000)
    doctor_notes: Optional[str] = Field("", max_length=1000)
    requires_bed_rest: bool = Field(False)
    bed_rest_days: int = Field(0, ge=0, le=30)
    follow_up_date: Optional[str] = None
    dispensations: Optional[List[ClinicDispensationItemDTO]] = Field(default_factory=list)


class ClinicOPDVisitResponse(BaseModel):
    id: int
    visit_number: str
    student_id: int
    visit_date: str
    vitals_bp: Optional[str] = ""
    vitals_pulse: Optional[int] = 0
    vitals_temp_f: Optional[float] = 98.6
    vitals_spo2: Optional[int] = 99
    symptoms: str
    diagnosis: str
    prescription: Optional[str] = ""
    doctor_notes: Optional[str] = ""
    requires_bed_rest: bool
    bed_rest_days: int
    medical_officer_id: int
    follow_up_date: Optional[str] = None
    created_at: str
    dispensations: List[ClinicDispensationItemDTO] = Field(default_factory=list)


class SickLeaveCertificateCreate(BaseModel):
    opd_visit_id: int = Field(..., gt=0)
    student_id: int = Field(..., gt=0)
    leave_request_id: Optional[int] = Field(None, gt=0)
    recommended_start_date: str = Field(..., description="YYYY-MM-DD")
    recommended_end_date: str = Field(..., description="YYYY-MM-DD")
    diagnosis_summary: str = Field(..., min_length=3)
    hospital_admit: bool = Field(False)


class SickLeaveCertificateResponse(BaseModel):
    id: int
    certificate_number: str
    opd_visit_id: int
    student_id: int
    leave_request_id: Optional[int] = None
    recommended_start_date: str
    recommended_end_date: str
    diagnosis_summary: str
    hospital_admit: bool
    issued_by_user_id: int
    status: str
    created_at: str
