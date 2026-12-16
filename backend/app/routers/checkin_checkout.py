"""Check-In, Check-Out, Clearance & No-Dues Management Router (Phase 10)."""

from typing import Optional, Dict, Any, Union
from fastapi import APIRouter, Depends, Query, status, Response, HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.services.auth_dependencies import require_any_permission, get_current_user
from backend.app.models.checkin_checkout_dto import (
    CheckinCreate, CheckinVerificationItemUpdate, CheckinConfirmRequest,
    CheckoutCreate, CheckoutReviewAction, ClearanceItemUpdate,
    ExitInspectionCreate, FinalCheckoutExecution,
    TemporaryDepartureCreate, TemporaryReturnConfirm
)
from backend.app.services.checkin_checkout_service import CheckinCheckoutService

router = APIRouter(prefix="/api/v1/clearance", tags=["Student Check-In, Check-Out, Clearance & No-Dues"])


# =============================================================================
# 1. CHECK-IN MANAGEMENT
# =============================================================================

@router.get("/checkins", summary="List Student Check-In Records")
def list_checkins(
    hostel_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None),
    student_id: Optional[str] = Query(None),
    date_filter: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkin:read", "clearance:read", "accommodation:read", "allocation:read", "allocations:read")),
):
    try:
        return CheckinCheckoutService.list_checkins(
            conn, hostel_id=hostel_id, status_filter=status_filter,
            student_id=student_id, date_filter=date_filter, limit=limit, offset=offset
        )
    finally:
        conn.close()


@router.post("/checkins", status_code=status.HTTP_201_CREATED, summary="Schedule or Initiate Student Check-In")
def schedule_checkin(
    payload: CheckinCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkin:manage", "clearance:manage", "accommodation:manage", "allocation:create", "allocation:update", "allocations:create")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.schedule_checkin(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.get("/checkins/{checkin_id}", summary="Get Detailed Check-In Record and Verification Checklist")
def get_checkin(
    checkin_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkin:read", "clearance:read", "accommodation:read", "allocation:read", "allocations:read")),
):
    try:
        return CheckinCheckoutService.get_checkin_by_id(conn, checkin_id=checkin_id)
    finally:
        conn.close()


@router.put("/checkins/{checkin_id}/verification-items", summary="Update Verification Checklist Item")
def update_verification_item(
    checkin_id: int,
    payload: CheckinVerificationItemUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkin:manage", "clearance:manage", "accommodation:manage", "allocation:create", "allocation:update", "allocations:create")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.update_verification_item(conn, checkin_id=checkin_id, item=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/checkins/{checkin_id}/confirm", summary="Confirm Physical Check-In and Handover")
def confirm_checkin(
    checkin_id: int,
    payload: CheckinConfirmRequest,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkin:manage", "clearance:manage", "accommodation:manage", "allocation:create", "allocation:update", "allocations:create")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.confirm_checkin(conn, checkin_id=checkin_id, req=payload, actor_user_id=user_id)
    finally:
        conn.close()


# =============================================================================
# 2. CHECK-OUT & CLEARANCE MANAGEMENT
# =============================================================================

@router.get("/checkouts", summary="List Student Check-Out Requests")
def list_checkouts(
    hostel_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None),
    student_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkout:read", "clearance:read", "accommodation:read", "allocation:read", "student:read", "student:access")),
):
    try:
        # If student role, restrict to own student records
        query_student = student_id
        if "student" in current_user.get("roles", []):
            query_student = current_user.get("student_id") or str(current_user.get("id"))
        return CheckinCheckoutService.list_checkouts(
            conn, hostel_id=hostel_id, status_filter=status_filter,
            student_id=query_student, limit=limit, offset=offset
        )
    finally:
        conn.close()


@router.post("/checkouts", status_code=status.HTTP_201_CREATED, summary="Initiate Student Check-Out Request")
def initiate_checkout(
    payload: CheckoutCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkout:manage", "clearance:manage", "accommodation:manage", "allocation:create", "allocation:update", "student:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.initiate_checkout(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.get("/checkouts/{checkout_id}", summary="Get Detailed Check-Out Record, Clearances, and Inspection")
def get_checkout(
    checkout_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkout:read", "clearance:read", "accommodation:read", "allocation:read", "student:read", "student:access")),
):
    try:
        return CheckinCheckoutService.get_checkout_by_id(conn, checkout_id=checkout_id)
    finally:
        conn.close()


@router.post("/checkouts/{checkout_id}/review", summary="Review Check-Out Request (Approve for Clearance, Reject, Cancel)")
def review_checkout(
    checkout_id: int,
    payload: CheckoutReviewAction,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkout:manage", "clearance:manage", "accommodation:manage", "allocation:update", "allocations:update")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.review_checkout_action(conn, checkout_id=checkout_id, action_data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.put("/checkouts/{checkout_id}/clearances", summary="Update Departmental Clearance Status (Cleared, Blocked, Waived)")
def update_clearance(
    checkout_id: int,
    payload: ClearanceItemUpdate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("clearance:manage", "clearance:approve", "allocation:update", "allocations:update")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.update_clearance_item(conn, checkout_id=checkout_id, clearance_data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/checkouts/{checkout_id}/exit-inspection", status_code=status.HTTP_201_CREATED, summary="Record Room Exit Inspection & Damage Assessment")
def record_exit_inspection(
    checkout_id: int,
    payload: ExitInspectionCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("inspection:manage", "clearance:manage", "checkout:manage", "allocation:update")),
):
    try:
        user_id = current_user.get("id") or 1
        payload.checkout_id = checkout_id
        return CheckinCheckoutService.record_exit_inspection(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/checkouts/{checkout_id}/execute", summary="Final Check-Out Execution, Bed Release, and No-Dues Certificate Issuance")
def execute_final_checkout(
    checkout_id: int,
    payload: FinalCheckoutExecution,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkout:manage", "allocation:update", "allocations:update", "allocation:delete")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.execute_final_checkout(conn, checkout_id=checkout_id, req=payload, actor_user_id=user_id)
    finally:
        conn.close()


# =============================================================================
# 3. NO-DUES CERTIFICATES & AUTHENTICITY VERIFICATION
# =============================================================================

@router.get("/certificates/{code_or_hash}/verify", summary="Verify No-Dues Certificate Authenticity")
def verify_certificate(
    code_or_hash: str,
    conn=Depends(get_db_connection),
):
    try:
        return CheckinCheckoutService.verify_certificate(conn, code_or_hash=code_or_hash)
    finally:
        conn.close()


@router.get("/certificates/{certificate_id_or_number}", summary="Get Full No-Dues Certificate Record")
def get_certificate(
    certificate_id_or_number: str,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("nodues:read", "clearance:read", "allocation:read", "student:read", "student:access")),
):
    try:
        return CheckinCheckoutService.get_certificate(conn, certificate_id_or_number=certificate_id_or_number)
    finally:
        conn.close()


# =============================================================================
# 4. TEMPORARY CHECK-OUT & RETURN MANAGEMENT
# =============================================================================

@router.post("/temporary-departures", status_code=status.HTTP_201_CREATED, summary="Create Temporary Departure Record (Leave/Outpass)")
def create_temporary_departure(
    payload: TemporaryDepartureCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("departure:manage", "checkout:manage", "leave:read", "leave:approve", "allocation:update", "student:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.create_temporary_departure(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/temporary-departures/{departure_id}/return", summary="Confirm Return from Temporary Departure")
def confirm_temporary_return(
    departure_id: int,
    payload: TemporaryReturnConfirm,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("departure:manage", "checkout:manage", "leave:read", "leave:approve", "allocation:update")),
):
    try:
        user_id = current_user.get("id") or 1
        return CheckinCheckoutService.confirm_temporary_return(conn, departure_id=departure_id, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


# =============================================================================
# 5. DASHBOARDS & 15 STANDARD REPORTS
# =============================================================================

@router.get("/dashboards/checkin", summary="Live Check-In Operational Dashboard")
def get_checkin_dashboard(
    hostel_id: Optional[int] = Query(None),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkin:read", "clearance:read", "accommodation:read", "allocation:read", "allocations:read")),
):
    try:
        return CheckinCheckoutService.get_checkin_dashboard(conn, hostel_id=hostel_id)
    finally:
        conn.close()


@router.get("/dashboards/checkout", summary="Live Check-Out and Clearance Operational Dashboard")
def get_checkout_dashboard(
    hostel_id: Optional[int] = Query(None),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("checkout:read", "clearance:read", "allocation:read", "allocations:read", "handover:read", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        return CheckinCheckoutService.get_checkout_dashboard(conn, hostel_id=hostel_id)
    finally:
        conn.close()


@router.get("/reports/{report_type}", summary="Export Standard Accommodation Checkin/Checkout Reports (JSON or CSV)")
def get_clearance_report(
    report_type: str,
    format: str = Query("json", pattern="^(json|csv)$"),
    hostel_id: Optional[int] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("clearance:read", "accommodation:read", "allocation:read", "allocations:read")),
):
    try:
        res = CheckinCheckoutService.generate_report(
            conn, report_type=report_type, format_type=format,
            hostel_id=hostel_id, date_from=date_from, date_to=date_to
        )
        if format.lower() == "csv":
            return Response(content=res, media_type="text/csv", headers={
                "Content-Disposition": f"attachment; filename=hms_report_{report_type}.csv"
            })
        return res
    finally:
        conn.close()
