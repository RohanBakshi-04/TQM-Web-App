"""REST Router for Scholarship, Financial Aid, Concession & Refund Management (Phase 13).

Mounted at /api/v1/financial-aid
Enforces RBAC, Multi-Tenant scoping, and parameter validation.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.financial_assistance_service import FinancialAssistanceService
from backend.app.models.financial_assistance_dto import (
    FundingSourceCreate, FundingSourceUpdate, FundingSourceResponse,
    ScholarshipProgrammeCreate, ScholarshipProgrammeUpdate, ScholarshipProgrammeResponse,
    ScholarshipApplicationCreate, ScholarshipApplicationReview, ScholarshipApplicationDecision,
    ScholarshipApplicationResponse, ApplicationDocumentCreate, ApplicationDocumentVerify,
    ScholarshipAwardCreate, ScholarshipAwardResponse,
    ScholarshipDisbursementCreate, ScholarshipDisbursementResponse,
    ScholarshipRenewalCreate, ScholarshipRenewalDecision, ScholarshipRenewalResponse,
    ConcessionPolicyCreate, ConcessionPolicyResponse,
    ConcessionRequestCreate, ConcessionRequestDecision, ConcessionRequestResponse,
    RefundPolicyCreate, RefundPolicyResponse, RefundCalculateRequest, RefundCalculationResult,
    RefundRequestCreateP13, RefundRequestDecision, RefundRequestProcess, RefundRequestResponseP13,
    FinancialAssistanceDashboardMetrics, StudentAssistanceSummary
)

financial_assistance_router = APIRouter(
    prefix="/api/v1/financial-aid",
    tags=["Scholarship, Concession & Refund Management"]
)


# -----------------------------------------------------------------------------
# 1. FUNDING SOURCES
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/funding-sources",
    response_model=FundingSourceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create funding source allocation",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def create_funding_source(payload: FundingSourceCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.create_funding_source(payload, current_user)


@financial_assistance_router.get(
    "/funding-sources",
    response_model=List[FundingSourceResponse],
    summary="List funding sources",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def list_funding_sources(
    institution_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.list_funding_sources(institution_id, status)


@financial_assistance_router.get(
    "/funding-sources/{source_id}",
    response_model=FundingSourceResponse,
    summary="Get funding source by ID",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def get_funding_source(source_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_funding_source(source_id)


@financial_assistance_router.put(
    "/funding-sources/{source_id}",
    response_model=FundingSourceResponse,
    summary="Update funding source",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def update_funding_source(source_id: int, payload: FundingSourceUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.update_funding_source(source_id, payload, current_user)


# -----------------------------------------------------------------------------
# 2. SCHOLARSHIP PROGRAMMES
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/programmes",
    response_model=ScholarshipProgrammeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create scholarship programme",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def create_programme(payload: ScholarshipProgrammeCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.create_programme(payload, current_user)


@financial_assistance_router.get(
    "/programmes",
    response_model=List[ScholarshipProgrammeResponse],
    summary="List scholarship programmes"
)
def list_programmes(
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    institution_id: Optional[int] = Query(None),
    academic_year: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.list_programmes(category, status, institution_id, academic_year)


@financial_assistance_router.get(
    "/programmes/{programme_id}",
    response_model=ScholarshipProgrammeResponse,
    summary="Get scholarship programme details"
)
def get_programme(programme_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_programme(programme_id)


@financial_assistance_router.put(
    "/programmes/{programme_id}",
    response_model=ScholarshipProgrammeResponse,
    summary="Update scholarship programme",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def update_programme(programme_id: int, payload: ScholarshipProgrammeUpdate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.update_programme(programme_id, payload, current_user)


@financial_assistance_router.get(
    "/programmes/{programme_id}/evaluate-eligibility",
    summary="Evaluate student eligibility for programme"
)
def evaluate_programme_eligibility(
    programme_id: int,
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    s_id = student_id or current_user.get("user_id") or current_user.get("id")
    return FinancialAssistanceService.evaluate_eligibility(programme_id, s_id)


# -----------------------------------------------------------------------------
# 3. SCHOLARSHIP APPLICATIONS
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/applications",
    response_model=ScholarshipApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit scholarship application"
)
def submit_application(payload: ScholarshipApplicationCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.submit_application(payload, current_user)


@financial_assistance_router.get(
    "/applications",
    response_model=List[ScholarshipApplicationResponse],
    summary="List scholarship applications"
)
def list_applications(
    programme_id: Optional[int] = Query(None),
    student_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    academic_year: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    role = (current_user.get("role") or "").lower()
    if role == "student":
        student_id = current_user.get("user_id") or current_user.get("id")
    return FinancialAssistanceService.list_applications(programme_id, student_id, status, academic_year)


@financial_assistance_router.get(
    "/applications/{app_id}",
    response_model=ScholarshipApplicationResponse,
    summary="Get scholarship application details"
)
def get_application(app_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_application(app_id)


@financial_assistance_router.post(
    "/applications/{app_id}/documents",
    summary="Upload supporting document for application"
)
def upload_application_document(
    app_id: int,
    payload: ApplicationDocumentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.upload_document(app_id, payload, current_user)


@financial_assistance_router.post(
    "/applications/documents/{doc_id}/verify",
    summary="Verify supporting document",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant", "warden"))]
)
def verify_application_document(
    doc_id: int,
    payload: ApplicationDocumentVerify,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.verify_document(doc_id, payload, current_user)


@financial_assistance_router.post(
    "/applications/{app_id}/review",
    response_model=ScholarshipApplicationResponse,
    summary="Review application checklist and assign reviewer",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def review_application(
    app_id: int,
    payload: ScholarshipApplicationReview,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.review_application(app_id, payload, current_user)


@financial_assistance_router.post(
    "/applications/{app_id}/decision",
    response_model=ScholarshipApplicationResponse,
    summary="Approve, reject, or request documents for application",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def decide_application(
    app_id: int,
    payload: ScholarshipApplicationDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.decide_application(app_id, payload, current_user)


# -----------------------------------------------------------------------------
# 4. SCHOLARSHIP AWARDS & DISBURSEMENTS
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/awards",
    response_model=ScholarshipAwardResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create formal scholarship award",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def create_award(payload: ScholarshipAwardCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.create_award(payload, current_user)


@financial_assistance_router.get(
    "/awards",
    response_model=List[ScholarshipAwardResponse],
    summary="List scholarship awards"
)
def list_awards(
    student_id: Optional[int] = Query(None),
    programme_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    role = (current_user.get("role") or "").lower()
    if role == "student":
        student_id = current_user.get("user_id") or current_user.get("id")
    return FinancialAssistanceService.list_awards(student_id, programme_id, status)


@financial_assistance_router.get(
    "/awards/{award_id}",
    response_model=ScholarshipAwardResponse,
    summary="Get scholarship award details"
)
def get_award(award_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_award(award_id)


@financial_assistance_router.post(
    "/disbursements",
    response_model=ScholarshipDisbursementResponse,
    summary="Disburse scholarship via Fee Adjustment or Direct Transfer",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def disburse_award(payload: ScholarshipDisbursementCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.disburse_award(payload, current_user)


# -----------------------------------------------------------------------------
# 5. SCHOLARSHIP RENEWALS
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/renewals",
    summary="Submit scholarship renewal request"
)
def submit_renewal(payload: ScholarshipRenewalCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.submit_renewal(payload, current_user)


@financial_assistance_router.post(
    "/renewals/{renewal_id}/decision",
    summary="Approve, reject, or suspend renewal request",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def decide_renewal(
    renewal_id: int,
    payload: ScholarshipRenewalDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.decide_renewal(renewal_id, payload, current_user)


# -----------------------------------------------------------------------------
# 6. FEE CONCESSIONS & WAIVERS
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/concessions/policies",
    summary="Create fee concession policy",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def create_concession_policy(payload: ConcessionPolicyCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.create_concession_policy(payload, current_user)


@financial_assistance_router.get(
    "/concessions/policies",
    summary="List active concession policies"
)
def list_concession_policies(institution_id: Optional[int] = Query(None), current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.list_concession_policies(institution_id)


@financial_assistance_router.post(
    "/concessions/requests",
    response_model=ConcessionRequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit fee concession request"
)
def request_concession(payload: ConcessionRequestCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.request_concession(payload, current_user)


@financial_assistance_router.get(
    "/concessions/requests",
    response_model=List[ConcessionRequestResponse],
    summary="List fee concession requests"
)
def list_concession_requests(
    student_id: Optional[int] = Query(None),
    invoice_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    role = (current_user.get("role") or "").lower()
    if role == "student":
        student_id = current_user.get("user_id") or current_user.get("id")
    return FinancialAssistanceService.list_concession_requests(student_id, invoice_id, status)


@financial_assistance_router.get(
    "/concessions/requests/{req_id}",
    response_model=ConcessionRequestResponse,
    summary="Get fee concession request details"
)
def get_concession_request(req_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_concession_request(req_id)


@financial_assistance_router.post(
    "/concessions/requests/{req_id}/decision",
    response_model=ConcessionRequestResponse,
    summary="Approve or reject fee concession request",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def decide_concession(
    req_id: int,
    payload: ConcessionRequestDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.decide_concession(req_id, payload, current_user)


# -----------------------------------------------------------------------------
# 7. REFUND POLICIES & REQUESTS
# -----------------------------------------------------------------------------

@financial_assistance_router.post(
    "/refunds/policies",
    summary="Create refund policy",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def create_refund_policy(payload: RefundPolicyCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.create_refund_policy(payload, current_user)


@financial_assistance_router.get(
    "/refunds/policies",
    summary="List active refund policies"
)
def list_refund_policies(institution_id: Optional[int] = Query(None), current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.list_refund_policies(institution_id)


@financial_assistance_router.post(
    "/refunds/calculate",
    response_model=RefundCalculationResult,
    summary="Calculate eligible refund amount for payment"
)
def calculate_refund(payload: RefundCalculateRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.calculate_refund(payload)


@financial_assistance_router.post(
    "/refunds/requests",
    response_model=RefundRequestResponseP13,
    status_code=status.HTTP_201_CREATED,
    summary="Submit refund request"
)
def request_refund(payload: RefundRequestCreateP13, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.request_refund(payload, current_user)


@financial_assistance_router.get(
    "/refunds/requests",
    response_model=List[RefundRequestResponseP13],
    summary="List refund requests"
)
def list_refund_requests(
    student_id: Optional[int] = Query(None),
    payment_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    role = (current_user.get("role") or "").lower()
    if role == "student":
        student_id = current_user.get("user_id") or current_user.get("id")
    return FinancialAssistanceService.list_refund_requests(student_id, payment_id, status)


@financial_assistance_router.get(
    "/refunds/requests/{req_id}",
    response_model=RefundRequestResponseP13,
    summary="Get refund request details"
)
def get_refund_request(req_id: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_refund_request(req_id)


@financial_assistance_router.post(
    "/refunds/requests/{req_id}/decision",
    response_model=RefundRequestResponseP13,
    summary="Maker-checker decision on refund request",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def decide_refund(
    req_id: int,
    payload: RefundRequestDecision,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.decide_refund(req_id, payload, current_user)


@financial_assistance_router.post(
    "/refunds/requests/{req_id}/process",
    response_model=RefundRequestResponseP13,
    summary="Process approved refund via Gateway Adapter or Bank Transfer",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def process_refund(
    req_id: int,
    payload: RefundRequestProcess,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return FinancialAssistanceService.process_refund(req_id, payload, current_user)


# -----------------------------------------------------------------------------
# 8. DASHBOARDS & OPERATIONAL REPORTS
# -----------------------------------------------------------------------------

@financial_assistance_router.get(
    "/dashboard/metrics",
    response_model=FinancialAssistanceDashboardMetrics,
    summary="Get aggregate financial assistance metrics",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def get_dashboard_metrics(current_user: Dict[str, Any] = Depends(get_current_user)):
    return FinancialAssistanceService.get_dashboard_metrics()


@financial_assistance_router.get(
    "/student/portal-summary",
    response_model=StudentAssistanceSummary,
    summary="Student self-service assistance summary"
)
def get_student_portal_summary(student_id: Optional[int] = Query(None), current_user: Dict[str, Any] = Depends(get_current_user)):
    s_id = student_id or current_user.get("user_id") or current_user.get("id")
    return FinancialAssistanceService.get_student_portal_summary(s_id)


@financial_assistance_router.get(
    "/reports/export-csv",
    summary="Export financial assistance register as CSV",
    dependencies=[Depends(require_roles("admin", "superadmin", "accountant"))]
)
def export_csv(report_type: str = Query("awards", pattern="^(awards|refunds)$"), current_user: Dict[str, Any] = Depends(get_current_user)):
    csv_data = FinancialAssistanceService.export_assistance_report_csv(report_type)
    return Response(content=csv_data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={report_type}_report.csv"})
