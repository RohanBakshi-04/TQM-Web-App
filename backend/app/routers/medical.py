"""Medical, Healthcare, OPD Visits and Sick Leave Certificates API Router.

Milestone: M4.1 — Security, Surveillance, Medical & Emergency Management
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms) & Zero-Defect Healthcare Records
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
from backend.app.services.medical_service import MedicalService
from backend.app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/api/v1/medical", tags=["Medical & Healthcare"])


# =============================================================================
# 1. STUDENT HEALTH & MEDICAL PROFILES
# =============================================================================

@router.post("/profiles", response_model=StudentMedicalProfileResponse, status_code=status.HTTP_200_OK)
def upsert_medical_profile(
    payload: StudentMedicalProfileCreateOrUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Upsert student medical profile (blood group, allergies, conditions, etc.)."""
    return MedicalService.upsert_medical_profile(payload, current_user)


@router.get("/profiles/{student_id}", response_model=StudentMedicalProfileResponse)
def get_medical_profile(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve student health and emergency medical profile."""
    return MedicalService.get_medical_profile(student_id)


# =============================================================================
# 2. CLINIC OPD VISITS & DISPENSATIONS
# =============================================================================

@router.post("/opd-visits", response_model=ClinicOPDVisitResponse, status_code=status.HTTP_201_CREATED)
def create_opd_visit(
    payload: ClinicOPDVisitCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Record doctor OPD consultation, vitals, diagnosis, and dispensations."""
    return MedicalService.create_opd_visit(payload, current_user)


@router.get("/opd-visits", response_model=List[ClinicOPDVisitResponse])
def list_opd_visits(
    student_id: Optional[int] = Query(None, gt=0),
    visit_date: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List clinic OPD consultation records."""
    return MedicalService.list_opd_visits(student_id, visit_date, limit, offset)


@router.get("/opd-visits/{visit_id}", response_model=ClinicOPDVisitResponse)
def get_opd_visit(
    visit_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single OPD visit with dispensation history."""
    return MedicalService.get_opd_visit(visit_id)


# =============================================================================
# 3. SICK LEAVE MEDICAL CERTIFICATES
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
