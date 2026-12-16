"""Admissions Management REST API Router.

Milestone: M2.1 Admissions, Room Allocation & Student Records
Roles: Admission Officer (Role #10), Hostel Clerk (Role #17), Super Admin (Role #1)
Maker-Checker: Enforces SOD_ADMISSION_MAKER_CHECKER / Phase 06 Complete Lifecycle
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.database.connection import get_db_connection
from backend.app.models.admission_dto import (
    AdmissionApplicationCreate,
    AdmissionApplicationResponse,
    AdmissionApplicationSubmit,
    AdmissionApplicationUpdate,
    AdmissionApplicationWithdraw,
    AdmissionCapacityCheckResponse,
    AdmissionCycleCreate,
    AdmissionCycleResponse,
    AdmissionCycleStatusUpdate,
    AdmissionCycleUpdate,
    AdmissionDecisionRequest,
    AdmissionDocumentCreate,
    AdmissionDocumentResponse,
    AdmissionDocumentVerifyRequest,
    AdmissionEnrollmentResponse,
    AdmissionMeritReviewCreate,
    AdmissionMeritReviewResponse,
    AdmissionOfferAcceptanceRequest,
    AdmissionOfferDeclineRequest,
    AdmissionOfferRequest,
    AdmissionRegistrationRequest,
    AdmissionStatsResponse,
    AdmissionVerificationRequest,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    DuplicateReviewRequest,
    EligibilityEvaluationResponse,
    StatusTransitionRequest,
)
from backend.app.services.admission_service import AdmissionService
from backend.app.services.auth_dependencies import (
    get_current_user,
    require_roles,
    security,
)

router = APIRouter(prefix="/api/v1/admissions", tags=["Admissions Management"])


async def get_optional_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Dict[str, Any]]:
    """Optional authentication for public applicant submissions."""
    if not credentials and "access_token" not in request.cookies:
        return None
    try:
        return await get_current_user(request=request, credentials=credentials)
    except Exception:
        return None


# =========================================================================
# 1. ADMISSION CYCLES MANAGEMENT
# =========================================================================

@router.post("/cycles", status_code=status.HTTP_201_CREATED, response_model=AdmissionCycleResponse)
def create_admission_cycle(
    data: AdmissionCycleCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "admission_officer"))
) -> Dict[str, Any]:
    """Create a new configurable admission cycle."""
    conn = get_db_connection()
    try:
        return AdmissionService.create_cycle(conn, data, created_by_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/cycles", response_model=List[AdmissionCycleResponse])
def list_admission_cycles(
    institution_id: Optional[int] = Query(None),
    campus_id: Optional[int] = Query(None),
    academic_year: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> List[Dict[str, Any]]:
    """List admission cycles with optional filtering."""
    conn = get_db_connection()
    try:
        return AdmissionService.list_cycles(
            conn=conn,
            institution_id=institution_id,
            campus_id=campus_id,
            academic_year=academic_year,
            status_filter=status
        )
    finally:
        conn.close()


@router.get("/cycles/{cycle_id}", response_model=AdmissionCycleResponse)
def get_admission_cycle(
    cycle_id: int,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Fetch details and telemetry for a specific admission cycle."""
    conn = get_db_connection()
    try:
        return AdmissionService.get_cycle_by_id(conn, cycle_id)
    finally:
        conn.close()


@router.put("/cycles/{cycle_id}", response_model=AdmissionCycleResponse)
def update_admission_cycle(
    cycle_id: int,
    data: AdmissionCycleUpdate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "admission_officer"))
) -> Dict[str, Any]:
    """Update admission cycle configuration."""
    conn = get_db_connection()
    try:
        return AdmissionService.update_cycle(conn, cycle_id, data)
    finally:
        conn.close()


@router.patch("/cycles/{cycle_id}/status", response_model=AdmissionCycleResponse)
def update_admission_cycle_status(
    cycle_id: int,
    data: AdmissionCycleStatusUpdate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "institutional_admin", "admission_officer"))
) -> Dict[str, Any]:
    """Transition admission cycle lifecycle state (Draft -> Scheduled -> Open -> Paused -> Closed -> Archived)."""
    conn = get_db_connection()
    try:
        return AdmissionService.update_cycle_status(conn, cycle_id, data, user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 2. DUPLICATE CHECK & REVIEWS
# =========================================================================

@router.post("/check-duplicates", response_model=DuplicateCheckResponse)
def check_duplicate_applications(
    data: DuplicateCheckRequest,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Detect potential duplicate applications or existing enrolled student conflicts."""
    conn = get_db_connection()
    try:
        return AdmissionService.check_duplicates(conn, data)
    finally:
        conn.close()


@router.post("/{application_id}/duplicate-review", response_model=AdmissionApplicationResponse)
def review_duplicate_application(
    application_id: int,
    data: DuplicateReviewRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk"))
) -> Dict[str, Any]:
    """Record authorized staff duplicate review decision."""
    conn = get_db_connection()
    try:
        return AdmissionService.review_duplicate(conn, application_id, data, user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 3. CAPACITY CHECK
# =========================================================================

@router.get("/capacity-check", response_model=AdmissionCapacityCheckResponse)
def check_admission_capacity(
    institution_id: int = Query(1, ge=1),
    campus_id: Optional[int] = Query(None),
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Validate institutional capacity and pending admission commitments in real-time."""
    conn = get_db_connection()
    try:
        return AdmissionService.check_capacity(conn, institution_id, campus_id)
    finally:
        conn.close()


# =========================================================================
# 4. MERIT & WAITLIST MANAGEMENT
# =========================================================================

@router.get("/merit-list")
def get_merit_list(
    cycle_id: Optional[int] = Query(None),
    academic_year: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk", "chief_warden"))
) -> Dict[str, Any]:
    """Generate and return ranked merit list."""
    conn = get_db_connection()
    try:
        return AdmissionService.get_merit_list(conn, cycle_id, academic_year, category, limit, offset)
    finally:
        conn.close()


@router.get("/waitlist")
def get_waitlist(
    cycle_id: Optional[int] = Query(None),
    academic_year: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk", "chief_warden"))
) -> Dict[str, Any]:
    """View active waitlist for an admission cycle."""
    conn = get_db_connection()
    try:
        return AdmissionService.get_waitlist(conn, cycle_id, academic_year, limit, offset)
    finally:
        conn.close()


# =========================================================================
# 5. STATISTICS & DASHBOARD
# =========================================================================

@router.get("/stats/summary", response_model=AdmissionStatsResponse)
def get_admission_statistics(
    institution_id: Optional[int] = Query(None),
    campus_id: Optional[int] = Query(None),
    cycle_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk", "chief_warden", "warden", "institutional_admin"))
) -> Dict[str, Any]:
    """Get statistical pipeline KPIs and distribution metrics for admissions dashboard."""
    conn = get_db_connection()
    try:
        return AdmissionService.get_admission_stats(conn, institution_id, campus_id, cycle_id)
    finally:
        conn.close()


# =========================================================================
# 6. APPLICATION SUBMISSION & LISTING
# =========================================================================

@router.post("", status_code=status.HTTP_201_CREATED, response_model=AdmissionApplicationResponse)
def create_admission_application(
    data: AdmissionApplicationCreate,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Submit a new admission application or save as draft."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") if current_user else None
        return AdmissionService.create_application(conn, data, submitted_by_user_id=user_id)
    finally:
        conn.close()


@router.get("", response_model=List[AdmissionApplicationResponse])
def list_admission_applications(
    status: Optional[str] = Query(None, description="Filter by application status"),
    cycle_id: Optional[int] = Query(None),
    institution_id: Optional[int] = Query(None),
    campus_id: Optional[int] = Query(None),
    branch: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    verification_status: Optional[str] = Query(None),
    decision_status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk", "chief_warden", "warden", "hostel_allotment_officer", "institutional_admin"))
) -> List[Dict[str, Any]]:
    """List admission applications with filtering and merit ordering."""
    conn = get_db_connection()
    try:
        return AdmissionService.list_applications(
            conn=conn,
            status_filter=status,
            cycle_id=cycle_id,
            institution_id=institution_id,
            campus_id=campus_id,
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


# =========================================================================
# 7. ADMISSION OFFER ACCEPTANCE & DECLINE
# =========================================================================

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


@router.post("/decline-offer", response_model=AdmissionApplicationResponse)
def decline_admission_offer(
    data: AdmissionOfferDeclineRequest
) -> Dict[str, Any]:
    """Decline an issued admission offer."""
    conn = get_db_connection()
    try:
        return AdmissionService.decline_offer(conn, data)
    finally:
        conn.close()


# =========================================================================
# 8. APPLICATION DETAILS, DRAFT SUBMIT, UPDATE & WITHDRAW
# =========================================================================

@router.get("/{application_id}", response_model=AdmissionApplicationResponse)
def get_admission_application(
    application_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Fetch details of a single admission application."""
    conn = get_db_connection()
    try:
        app = AdmissionService.get_application_by_id(conn, application_id)
        active_role = current_user.get("active_role") or current_user.get("role")
        if active_role == "student" and app["email"] != current_user.get("email"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access Denied: You cannot view another applicant's record.")
        return app
    finally:
        conn.close()


@router.put("/{application_id}", response_model=AdmissionApplicationResponse)
def update_admission_application(
    application_id: int,
    data: AdmissionApplicationUpdate,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Update draft or submitted application."""
    conn = get_db_connection()
    try:
        user_id = current_user["id"] if current_user else None
        return AdmissionService.update_application(conn, application_id, data, user_id=user_id)
    finally:
        conn.close()


@router.post("/{application_id}/submit", response_model=AdmissionApplicationResponse)
def submit_draft_application(
    application_id: int,
    data: AdmissionApplicationSubmit,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Submit an incomplete draft application."""
    conn = get_db_connection()
    try:
        return AdmissionService.submit_draft_application(conn, application_id, data)
    finally:
        conn.close()


@router.post("/{application_id}/withdraw", response_model=AdmissionApplicationResponse)
def withdraw_admission_application(
    application_id: int,
    data: AdmissionApplicationWithdraw,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Withdraw an application when permitted by institutional policy."""
    conn = get_db_connection()
    try:
        return AdmissionService.withdraw_application(conn, application_id, data, user_id=current_user["id"])
    finally:
        conn.close()


@router.post("/{application_id}/status", response_model=AdmissionApplicationResponse)
def transition_application_status(
    application_id: int,
    data: StatusTransitionRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "institutional_admin"))
) -> Dict[str, Any]:
    """Execute a controlled 13-stage lifecycle state transition."""
    conn = get_db_connection()
    try:
        return AdmissionService.transition_status(conn, application_id, data, user_id=current_user["id"])
    finally:
        conn.close()


# =========================================================================
# 9. DOCUMENT ATTACHMENT & VERIFICATION
# =========================================================================

@router.post("/{application_id}/documents", status_code=status.HTTP_201_CREATED, response_model=AdmissionDocumentResponse)
def upload_admission_document(
    application_id: int,
    data: AdmissionDocumentCreate,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> Dict[str, Any]:
    """Attach a verification document to an application."""
    conn = get_db_connection()
    try:
        return AdmissionService.create_document(conn, application_id, data)
    finally:
        conn.close()


@router.get("/{application_id}/documents", response_model=List[AdmissionDocumentResponse])
def list_admission_documents(
    application_id: int,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_current_user)
) -> List[Dict[str, Any]]:
    """List all documents submitted for an application."""
    conn = get_db_connection()
    try:
        return AdmissionService.list_documents(conn, application_id)
    finally:
        conn.close()


@router.post("/{application_id}/documents/{doc_id}/verify", response_model=AdmissionDocumentResponse)
def verify_admission_document(
    application_id: int,
    doc_id: int,
    data: AdmissionDocumentVerifyRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "hostel_clerk"))
) -> Dict[str, Any]:
    """Verify or reject an individual document with mandatory reason."""
    conn = get_db_connection()
    try:
        return AdmissionService.verify_document(conn, doc_id, data, verified_by_user_id=current_user["id"])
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


# =========================================================================
# 10. ELIGIBILITY EVALUATION & MULTI-REVIEWER SELECTION
# =========================================================================

@router.post("/{application_id}/evaluate-eligibility", response_model=EligibilityEvaluationResponse)
def evaluate_application_eligibility(
    application_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "institutional_admin"))
) -> Dict[str, Any]:
    """Run automated eligibility evaluation against admission cycle rules."""
    conn = get_db_connection()
    try:
        return AdmissionService.evaluate_eligibility(conn, application_id)
    finally:
        conn.close()


@router.post("/{application_id}/merit-reviews", status_code=status.HTTP_201_CREATED, response_model=AdmissionMeritReviewResponse)
def create_merit_review(
    application_id: int,
    data: AdmissionMeritReviewCreate,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "institutional_admin"))
) -> Dict[str, Any]:
    """Record multi-reviewer merit score and recommendation."""
    conn = get_db_connection()
    try:
        return AdmissionService.create_merit_review(conn, application_id, data, reviewer_user_id=current_user["id"])
    finally:
        conn.close()


@router.get("/{application_id}/merit-reviews", response_model=List[AdmissionMeritReviewResponse])
def list_merit_reviews(
    application_id: int,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "institutional_admin"))
) -> List[Dict[str, Any]]:
    """List reviewer decisions and score records for an application."""
    conn = get_db_connection()
    try:
        return AdmissionService.list_merit_reviews(conn, application_id)
    finally:
        conn.close()


@router.post("/{application_id}/decision", response_model=AdmissionApplicationResponse)
def decide_admission_application(
    application_id: int,
    data: AdmissionDecisionRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "institutional_admin"))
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


# =========================================================================
# 11. OFFER ISSUANCE & STUDENT ENROLLMENT CONVERSION
# =========================================================================

@router.post("/{application_id}/offer", response_model=AdmissionApplicationResponse)
def generate_offer_letter(
    application_id: int,
    data: AdmissionOfferRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "admission_officer", "institutional_admin"))
) -> Dict[str, Any]:
    """Generate official admission offer letter with expiration date."""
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


@router.post("/{application_id}/register", response_model=AdmissionEnrollmentResponse)
@router.post("/{application_id}/enroll", response_model=AdmissionEnrollmentResponse)
def register_student(
    application_id: int,
    data: AdmissionRegistrationRequest,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "hostel_clerk", "admission_officer", "institutional_admin"))
) -> Dict[str, Any]:
    """Convert the accepted applicant into an official enrolled student record."""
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
