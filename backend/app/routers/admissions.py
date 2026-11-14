"""Admissions Management REST API Router.

Milestone: M2.1 Admissions, Room Allocation & Student Records
Roles: Admission Officer (Role #10), Hostel Clerk (Role #17), Super Admin (Role #1)
Maker-Checker: Enforces SOD_ADMISSION_MAKER_CHECKER
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.database.connection import get_db_connection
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
)
from backend.app.services.admission_service import AdmissionService
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_roles,
    security,
)

router = APIRouter(prefix="/api/v1/admissions", tags=["Admissions Management"])


def get_optional_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Dict[str, Any]]:
    """Optional authentication for public applicant submissions."""
    if not credentials and "access_token" not in request.cookies:
        return None
    try:
        return get_current_user(request=request, credentials=credentials)
    except Exception:
        return None


@router.post("", status_code=status.HTTP_201_CREATED, response_model=AdmissionApplicationResponse)
def create_admission_application(
    data: AdmissionApplicationCreate,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Submit a new admission application."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") if current_user else None
        return AdmissionService.create_application(conn, data, submitted_by_user_id=user_id)
    finally:
        conn.close()


@router.get("/stats/summary", response_model=AdmissionStatsResponse)
def get_admission_statistics(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk", "chief_warden", "warden"))
) -> Dict[str, Any]:
    """Get statistical pipeline KPIs and distribution metrics for admissions."""
    conn = get_db_connection()
    try:
        return AdmissionService.get_admission_stats(conn)
    finally:
        conn.close()


@router.get("", response_model=List[AdmissionApplicationResponse])
def list_admission_applications(
    status: Optional[str] = Query(None, description="Filter by application status"),
    branch: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    verification_status: Optional[str] = Query(None),
    decision_status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk", "chief_warden", "warden", "hostel_allotment_officer"))
) -> List[Dict[str, Any]]:
    """List admission applications with filtering and merit ordering."""
    conn = get_db_connection()
    try:
        return AdmissionService.list_applications(
            conn=conn,
            status_filter=status,
            branch=branch,
            academic_year=academic_year,
            category=category,
            verification_status=verification_status,
            decision_status=decision_status,
            search=search,
            limit=limit,
            offset=offset
        )
    finally:
        conn.close()


@router.post("/accept-offer", response_model=AdmissionApplicationResponse)
def accept_admission_offer(
    data: AdmissionOfferAcceptanceRequest
) -> Dict[str, Any]:
    """Accept an issued admission offer using verification code and applicant email."""
    conn = get_db_connection()
    try:
        return AdmissionService.accept_offer(conn, data)
    finally:
        conn.close()


@router.get("/{application_id}", response_model=AdmissionApplicationResponse)
def get_admission_application(
    application_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Fetch details of a single admission application."""
    conn = get_db_connection()
    try:
        app = AdmissionService.get_application_by_id(conn, application_id)
        # Check authorization if regular student
        active_role = current_user.get("active_role") or current_user.get("role")
        if active_role == "student" and app["email"] != current_user.get("email"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access Denied: You cannot view another applicant's record.")
        return app
    finally:
        conn.close()


@router.post("/{application_id}/verify", response_model=AdmissionApplicationResponse)
def verify_admission_application(
    application_id: int,
    data: AdmissionVerificationRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "hostel_clerk", "admission_officer"))
) -> Dict[str, Any]:
    """Verify applicant credentials, eligibility, and documents (Maker step)."""
    conn = get_db_connection()
    try:
        return AdmissionService.verify_application(
            conn=conn,
            application_id=application_id,
            data=data,
            verified_by_user_id=current_user["id"]
        )
    finally:
        conn.close()


@router.post("/{application_id}/decision", response_model=AdmissionApplicationResponse)
def decide_admission_application(
    application_id: int,
    data: AdmissionDecisionRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer"))
) -> Dict[str, Any]:
    """Render admission decision (Approved/Waitlisted/Rejected) with Maker-Checker SoD check."""
    conn = get_db_connection()
    try:
        return AdmissionService.decide_application(
            conn=conn,
            application_id=application_id,
            data=data,
            decision_by_user_id=current_user["id"]
        )
    finally:
        conn.close()


@router.post("/{application_id}/offer", response_model=AdmissionApplicationResponse)
def generate_offer_letter(
    application_id: int,
    data: AdmissionOfferRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer"))
) -> Dict[str, Any]:
    """Generate official admission offer letter for approved candidate."""
    conn = get_db_connection()
    try:
        return AdmissionService.generate_offer_letter(
            conn=conn,
            application_id=application_id,
            data=data,
            generated_by_user_id=current_user["id"]
        )
    finally:
        conn.close()


@router.post("/{application_id}/register")
def register_student(
    application_id: int,
    data: AdmissionRegistrationRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "hostel_clerk", "admission_officer"))
) -> Dict[str, Any]:
    """Physically register the accepted applicant as an official student resident."""
    conn = get_db_connection()
    try:
        return AdmissionService.register_student_from_application(
            conn=conn,
            application_id=application_id,
            data=data,
            registered_by_user_id=current_user["id"]
        )
    finally:
        conn.close()
