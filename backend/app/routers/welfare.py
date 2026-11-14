"""Student Welfare and Anti-Ragging API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials

from backend.app.models.welfare_dto import (
    StudentWelfareRecordCreate,
    StudentWelfareRecordUpdate,
    StudentWelfareRecordResponse,
    AntiRaggingComplaintCreate,
    AntiRaggingInvestigationUpdate,
    AntiRaggingComplaintResponse
)
from backend.app.services.welfare_service import WelfareService
from backend.app.services.auth_dependencies import get_current_user, security

router = APIRouter(prefix="/api/v1/welfare", tags=["Student Welfare & Anti-Ragging"])


def get_optional_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Dict[str, Any]]:
    """Optional authentication for anonymous whistleblower complaints."""
    if not credentials and "access_token" not in request.cookies:
        return None
    try:
        return get_current_user(request=request, credentials=credentials)
    except Exception:
        return None


# ==================== STUDENT WELFARE ENDPOINTS ====================

@router.post("/records", response_model=StudentWelfareRecordResponse, status_code=status.HTTP_201_CREATED)
def create_welfare_record(
    payload: StudentWelfareRecordCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Log a confidential student counseling or welfare record."""
    return WelfareService.create_welfare_record(payload, current_user)


@router.get("/records", response_model=List[StudentWelfareRecordResponse], status_code=status.HTTP_200_OK)
def list_welfare_records(
    student_id: Optional[int] = Query(None, gt=0),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List student welfare records with confidentiality protection."""
    filters = {
        "student_id": student_id,
        "category": category,
        "status": status,
        "limit": limit,
        "offset": offset
    }
    return WelfareService.get_welfare_records(filters, current_user)


@router.get("/records/{record_id}", response_model=StudentWelfareRecordResponse, status_code=status.HTTP_200_OK)
def get_welfare_record(
    record_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get single welfare record."""
    return WelfareService.get_welfare_record(record_id, current_user)


@router.put("/records/{record_id}", response_model=StudentWelfareRecordResponse, status_code=status.HTTP_200_OK)
def update_welfare_record(
    record_id: int,
    payload: StudentWelfareRecordUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update progress notes, status or follow-up date for a welfare record."""
    return WelfareService.update_welfare_record(record_id, payload, current_user)


# ==================== ANTI-RAGGING ENDPOINTS ====================

@router.post("/anti-ragging", response_model=AntiRaggingComplaintResponse, status_code=status.HTTP_201_CREATED)
def submit_anti_ragging_complaint(
    payload: AntiRaggingComplaintCreate,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
):
    """Lodge an anti-ragging complaint with instant whistleblower anonymity support."""
    return WelfareService.submit_anti_ragging(payload, current_user)


@router.get("/anti-ragging", response_model=List[AntiRaggingComplaintResponse], status_code=status.HTTP_200_OK)
def list_anti_ragging_complaints(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    anonymous_token: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List anti-ragging complaints with whistleblower protection."""
    filters = {
        "status": status,
        "severity": severity,
        "anonymous_token": anonymous_token,
        "limit": limit,
        "offset": offset
    }
    return WelfareService.get_anti_ragging_complaints(filters, current_user)


@router.get("/anti-ragging/{case_id}", response_model=AntiRaggingComplaintResponse, status_code=status.HTTP_200_OK)
def get_anti_ragging_complaint(
    case_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get details of an anti-ragging complaint."""
    return WelfareService.get_anti_ragging_complaint(case_id, current_user)


@router.post("/anti-ragging/{case_id}/investigate", response_model=AntiRaggingComplaintResponse, status_code=status.HTTP_200_OK)
def investigate_anti_ragging(
    case_id: int,
    payload: AntiRaggingInvestigationUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update anti-ragging findings, assigned committee, and actions taken."""
    return WelfareService.investigate_anti_ragging(case_id, payload, current_user)
