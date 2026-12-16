"""Student Movement, Gate Pass & Curfew Management API Router.

Milestone: Module 4.17 — Student Movement, Gate Pass & Curfew Management (Phase 32)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Sub-10ms Gate Verification Latency & Zero-Defect Ingress/Egress Accountability
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Path, Body, status

from backend.app.models.movement_dto import (
    MovementCategoryCreate,
    CurfewPolicyCreate,
    CurfewPolicyUpdate,
    MovementRequestCreate,
    MovementApprovalRequest,
    MovementRejectionRequest,
    GuardianConsentRequest,
    StudentPassGenerateRequest,
    GateVerificationRequest,
    CurfewViolationReviewRequest,
    CurfewExplanationRequest,
    MovementExtensionCreate,
    MovementExtensionApproval,
    MovementRestrictionCreate,
    EmergencyRollCallTrigger
)
from backend.app.services.movement_service import MovementService
from backend.app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/api/v1/movement", tags=["Student Movement & Curfew Management"])


# =========================================================================
# 1. Categories
# =========================================================================

@router.get("/categories", status_code=status.HTTP_200_OK)
def list_categories(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.list_categories(active_only=active_only)


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: MovementCategoryCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.create_category(payload, current_user)


# =========================================================================
# 2. Curfew Policies
# =========================================================================

@router.get("/curfew/policies", status_code=status.HTTP_200_OK)
def list_curfew_policies(
    active_only: bool = Query(True),
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.list_curfew_policies(active_only, hostel_id)


@router.post("/curfew/policies", status_code=status.HTTP_201_CREATED)
def create_curfew_policy(
    payload: CurfewPolicyCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.create_curfew_policy(payload, current_user)


@router.put("/curfew/policies/{policy_id}", status_code=status.HTTP_200_OK)
def update_curfew_policy(
    policy_id: int,
    payload: CurfewPolicyUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.update_curfew_policy(policy_id, payload, current_user)


# =========================================================================
# 3. Student Movement Requests
# =========================================================================

@router.post("/requests", status_code=status.HTTP_201_CREATED)
def submit_movement_request(
    payload: MovementRequestCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.submit_movement_request(payload, current_user)


@router.get("/requests", status_code=status.HTTP_200_OK)
def list_movement_requests(
    status: Optional[str] = Query(None),
    student_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.list_movement_requests(status, student_id, category, limit, offset, current_user)


@router.get("/requests/{movement_id}", status_code=status.HTTP_200_OK)
def get_movement_request(
    movement_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.get_movement_request(movement_id, current_user)


@router.post("/requests/{movement_id}/approve", status_code=status.HTTP_200_OK)
def approve_movement_request(
    movement_id: int,
    payload: MovementApprovalRequest = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.approve_movement_request(movement_id, payload, current_user)


@router.post("/requests/{movement_id}/reject", status_code=status.HTTP_200_OK)
def reject_movement_request(
    movement_id: int,
    payload: MovementRejectionRequest = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.reject_movement_request(movement_id, payload, current_user)


@router.post("/requests/{movement_id}/guardian-consent", status_code=status.HTTP_200_OK)
def process_guardian_consent(
    movement_id: int,
    payload: GuardianConsentRequest = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.process_guardian_consent(movement_id, payload, current_user)


# =========================================================================
# 4. Gate Passes & QR Verification
# =========================================================================

@router.post("/passes/verify-exit", status_code=status.HTTP_200_OK)
def verify_gate_exit(
    payload: GateVerificationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.verify_gate_exit(payload, current_user)


@router.post("/passes/verify-return", status_code=status.HTTP_200_OK)
def verify_gate_return(
    payload: GateVerificationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.verify_gate_return(payload, current_user)


# =========================================================================
# 5. Curfew Violations & Adjudication
# =========================================================================

@router.get("/curfew/violations", status_code=status.HTTP_200_OK)
def list_curfew_violations(
    status: Optional[str] = Query(None),
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.list_curfew_violations(status, student_id)


@router.post("/curfew/violations/{violation_id}/explanation", status_code=status.HTTP_200_OK)
def submit_curfew_explanation(
    violation_id: int,
    payload: CurfewExplanationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.submit_curfew_explanation(violation_id, payload, current_user)


@router.post("/curfew/violations/{violation_id}/adjudicate", status_code=status.HTTP_200_OK)
def adjudicate_curfew_violation(
    violation_id: int,
    payload: CurfewViolationReviewRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.adjudicate_curfew_violation(violation_id, payload, current_user)


# =========================================================================
# 6. Leave Extensions & Modifications
# =========================================================================

@router.post("/extensions", status_code=status.HTTP_201_CREATED)
def request_leave_extension(
    payload: MovementExtensionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.request_leave_extension(payload, current_user)


@router.post("/extensions/{extension_id}/adjudicate", status_code=status.HTTP_200_OK)
def adjudicate_leave_extension(
    extension_id: int,
    payload: MovementExtensionApproval,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.adjudicate_leave_extension(extension_id, payload, current_user)


# =========================================================================
# 7. Movement Restrictions (Blackout/Lockdown)
# =========================================================================

@router.post("/restrictions", status_code=status.HTTP_201_CREATED)
def create_movement_restriction(
    payload: MovementRestrictionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.create_movement_restriction(payload, current_user)


@router.get("/restrictions", status_code=status.HTTP_200_OK)
def list_movement_restrictions(
    active_only: bool = Query(True),
    student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.list_movement_restrictions(active_only, student_id)


@router.post("/restrictions/{restriction_id}/revoke", status_code=status.HTTP_200_OK)
def revoke_movement_restriction(
    restriction_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.revoke_movement_restriction(restriction_id, current_user)


# =========================================================================
# 8. Presence Tracking & Emergency Roll-Call
# =========================================================================

@router.get("/presence/summary", status_code=status.HTTP_200_OK)
def get_student_presence_summary(
    hostel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.get_student_presence_summary(hostel_id)


@router.post("/emergency/snapshot", status_code=status.HTTP_201_CREATED)
def capture_emergency_presence_snapshot(
    payload: EmergencyRollCallTrigger = Body(default_factory=EmergencyRollCallTrigger),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.capture_emergency_presence_snapshot(payload, current_user)


# =========================================================================
# 9. Student Timeline
# =========================================================================

@router.get("/timeline/{student_id}", status_code=status.HTTP_200_OK)
def get_student_movement_timeline(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.get_student_movement_timeline(student_id, current_user)


# =========================================================================
# 10. 20 Analytical Reports
# =========================================================================

@router.get("/analytics/movement-register", status_code=status.HTTP_200_OK)
def report_student_movement_register(
    start_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.report_student_movement_register(start_date, end_date)


@router.get("/analytics/daily-outpass", status_code=status.HTTP_200_OK)
def report_daily_outpass_register(
    date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.report_daily_outpass_register(date)


@router.get("/analytics/overnight-leave", status_code=status.HTTP_200_OK)
def report_overnight_leave_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_overnight_leave_register()


@router.get("/analytics/home-leave", status_code=status.HTTP_200_OK)
def report_home_leave_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_home_leave_register()


@router.get("/analytics/emergency-leave", status_code=status.HTTP_200_OK)
def report_emergency_leave_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_emergency_leave_register()


@router.get("/analytics/gate-exit", status_code=status.HTTP_200_OK)
def report_gate_exit_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_gate_exit_register()


@router.get("/analytics/gate-return", status_code=status.HTTP_200_OK)
def report_gate_return_register(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_gate_return_register()


@router.get("/analytics/currently-outside", status_code=status.HTTP_200_OK)
def report_students_currently_outside(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_students_currently_outside()


@router.get("/analytics/recorded-inside", status_code=status.HTTP_200_OK)
def report_students_recorded_inside(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_students_recorded_inside()


@router.get("/analytics/overdue-returns", status_code=status.HTTP_200_OK)
def report_overdue_return_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_overdue_return_report()


@router.get("/analytics/late-returns", status_code=status.HTTP_200_OK)
def report_late_return_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_late_return_report()


@router.get("/analytics/curfew-violations", status_code=status.HTTP_200_OK)
def report_curfew_violation_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_curfew_violation_report()


@router.get("/analytics/leave-extensions", status_code=status.HTTP_200_OK)
def report_leave_extension_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_leave_extension_report()


@router.get("/analytics/guardian-approvals", status_code=status.HTTP_200_OK)
def report_guardian_approval_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_guardian_approval_report()


@router.get("/analytics/warden-approvals", status_code=status.HTTP_200_OK)
def report_warden_approval_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_warden_approval_report()


@router.get("/analytics/student-history/{student_id}", status_code=status.HTTP_200_OK)
def report_student_movement_history(
    student_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return MovementService.report_student_movement_history(student_id)


@router.get("/analytics/gate-movements", status_code=status.HTTP_200_OK)
def report_gate_wise_movement_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_gate_wise_movement_report()


@router.get("/analytics/emergency-accountability", status_code=status.HTTP_200_OK)
def report_emergency_accountability_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_emergency_accountability_report()


@router.get("/analytics/movement-exceptions", status_code=status.HTTP_200_OK)
def report_movement_exception_report(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_movement_exception_report()


@router.get("/analytics/monthly-analytics", status_code=status.HTTP_200_OK)
def report_monthly_student_movement_analytics(current_user: Dict[str, Any] = Depends(get_current_user)):
    return MovementService.report_monthly_student_movement_analytics()
