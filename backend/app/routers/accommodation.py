"""Accommodation, Reservation, Transfer & Occupancy Management Router.

Mount path: /api/v1/accommodation
RBAC: Integrates with 32 stakeholder roles via require_any_permission
Quality Goal: Q05 - Zero Allocation Defects (<10ms Response Time)
"""

from typing import Any, Dict, List, Optional, Union
from fastapi import APIRouter, Depends, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.accommodation_dto import (
    AvailabilityCheckResponse,
    CheckinConfirmationCreate,
    ReservationCancel,
    ReservationCreate,
    ReservationResponse,
    ReservationReview,
    TransferRequestCreate,
    TransferReviewAction,
    WaitlistEntryCreate,
    WaitlistOfferAction,
)
from backend.app.services.accommodation_service import AccommodationService
from backend.app.services.auth_dependencies import get_current_user, require_any_permission

router = APIRouter(prefix="/api/v1/accommodation", tags=["Accommodation & Reservation Management"])


# =============================================================================
# 1. RESERVATIONS
# =============================================================================

@router.post("/reservations", summary="Create Room/Bed Reservation", status_code=status.HTTP_201_CREATED)
def create_reservation(
    payload: ReservationCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:create", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.create_reservation(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.get("/reservations", summary="List Reservations")
def list_reservations(
    hostel_id: Optional[int] = Query(None, description="Filter by Hostel ID"),
    status: Optional[str] = Query(None, description="Filter by Reservation Status"),
    student_id: Optional[str] = Query(None, description="Filter by Student ID or Enrollment Number"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        return AccommodationService.list_reservations(
            conn,
            hostel_id=hostel_id,
            status_filter=status,
            student_id=student_id,
            limit=limit,
            offset=offset
        )
    finally:
        conn.close()


@router.post("/reservations/sweep-expired", summary="Sweep and Expire Past-Due Reservations (Alias)")
@router.post("/reservations/expire-batch", summary="Sweep and Expire Past-Due Reservations")
def expire_reservations_batch(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "admin:access", "superadmin:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.expire_past_due_reservations(conn, actor_user_id=user_id)
    finally:
        conn.close()


@router.get("/reservations/{reservation_id}", summary="Get Reservation Details")
def get_reservation(
    reservation_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        return AccommodationService.get_reservation_by_id(conn, reservation_id=reservation_id)
    finally:
        conn.close()


@router.post("/reservations/{reservation_id}/submit", summary="Submit Reservation for Approval")
def submit_reservation(
    reservation_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:create", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.submit_reservation(conn, reservation_id=reservation_id, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/reservations/{reservation_id}/review", summary="Review Reservation (Approve, Confirm, or Reject)")
def review_reservation(
    reservation_id: int,
    payload: ReservationReview,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.review_reservation(conn, reservation_id=reservation_id, review=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/reservations/{reservation_id}/confirm", summary="Confirm Approved Reservation")
def confirm_reservation(
    reservation_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.confirm_reservation(conn, reservation_id=reservation_id, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/reservations/{reservation_id}/cancel", summary="Cancel Active/Pending Reservation")
def cancel_reservation(
    reservation_id: int,
    payload: ReservationCancel,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.cancel_reservation(conn, reservation_id=reservation_id, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/reservations/{reservation_id}/convert", summary="Convert Approved Reservation to Authoritative Allocation")
def convert_reservation(
    reservation_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.convert_reservation_to_allocation(conn, reservation_id=reservation_id, actor_user_id=user_id)
    finally:
        conn.close()


# =============================================================================
# 2. AVAILABILITY & VACANCIES
# =============================================================================

@router.get("/availability/validate", response_model=AvailabilityCheckResponse, summary="Validate Bed/Room Availability Window")
def validate_availability(
    bed_id: Optional[int] = Query(None, description="Bed ID to evaluate"),
    room_id: Optional[int] = Query(None, description="Room ID to evaluate"),
    start_date: str = Query(..., description="Start Date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End Date (YYYY-MM-DD)"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        return AccommodationService.validate_availability(
            conn, bed_id=bed_id, room_id=room_id, start_date_str=start_date, end_date_str=end_date
        )
    finally:
        conn.close()


@router.get("/vacancies", summary="Discover Vacant Beds and Partially/Fully Available Rooms")
def discover_vacancies(
    hostel_id: Optional[int] = Query(None, description="Filter by Hostel ID"),
    room_type: Optional[str] = Query(None, description="Filter by Room Type"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        return AccommodationService.discover_vacancies(conn, hostel_id=hostel_id, room_type=room_type)
    finally:
        conn.close()


# =============================================================================
# 3. TRANSFERS
# =============================================================================

@router.post("/transfers", summary="Submit Accommodation Transfer Request", status_code=status.HTTP_201_CREATED)
def request_transfer(
    payload: TransferRequestCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:create", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.request_transfer(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.get("/transfers", summary="List Transfer Requests")
def list_transfers(
    status: Optional[str] = Query(None, description="Filter by Transfer Status (Pending, Approved, Rejected, Completed)"),
    hostel_id: Optional[int] = Query(None, description="Filter by Hostel ID"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        return AccommodationService.list_transfers(conn, status_filter=status, hostel_id=hostel_id, limit=limit, offset=offset)
    finally:
        conn.close()


@router.get("/transfers/{transfer_id}", summary="Get Transfer Request Details")
def get_transfer(
    transfer_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        return AccommodationService.get_transfer_by_id(conn, transfer_id=transfer_id)
    finally:
        conn.close()


@router.post("/transfers/{transfer_id}/review", summary="Review Transfer Request (Approve or Reject)")
def review_transfer(
    transfer_id: int,
    payload: TransferReviewAction,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.review_transfer_request(conn, transfer_id=transfer_id, review=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/transfers/{transfer_id}/execute", summary="Atomically Execute Approved Transfer via Authoritative Allocation Engine")
def execute_transfer(
    transfer_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.execute_transfer(conn, transfer_id=transfer_id, actor_user_id=user_id)
    finally:
        conn.close()


# =============================================================================
# 4. OCCUPANCY & ROOMMATES
# =============================================================================

@router.get("/occupancy/overview", summary="Real-time Multi-Hierarchy Accommodation Occupancy Metrics")
def get_occupancy_overview(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "reports:read", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        return AccommodationService.get_occupancy_overview(conn)
    finally:
        conn.close()


@router.get("/occupancy/roommates/{room_id}", summary="Privacy-Safe Roommate Directory and Room Occupancy")
def get_roommate_directory(
    room_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        return AccommodationService.get_roommates_safe(conn, room_id=room_id)
    finally:
        conn.close()


# =============================================================================
# 5. WAITLIST MANAGEMENT
# =============================================================================

@router.post("/waitlist", summary="Add Student to Accommodation Waitlist", status_code=status.HTTP_201_CREATED)
def add_to_waitlist(
    payload: WaitlistEntryCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:create", "admin:access", "superadmin:access", "warden:access", "student:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.add_to_waitlist(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.get("/waitlist", summary="List Waitlist Entries")
def list_waitlist(
    hostel_id: Optional[int] = Query(None, description="Filter by Hostel ID"),
    status: Optional[str] = Query("Active", description="Filter by Status (Active, Offered, Allocated, Expired, Cancelled)"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "allocations:read", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        return AccommodationService.list_waitlist(conn, hostel_id=hostel_id, status_filter=status)
    finally:
        conn.close()


@router.post("/waitlist/{waitlist_id}/offer", summary="Offer Available Bed to Waitlisted Student")
def offer_waitlist_bed(
    waitlist_id: int,
    payload: WaitlistOfferAction,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.offer_waitlist_bed(conn, waitlist_id=waitlist_id, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


@router.post("/waitlist/{waitlist_id}/cancel", summary="Cancel Waitlist Entry")
def cancel_waitlist_entry(
    waitlist_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access", "student:access")),
):
    try:
        return AccommodationService.cancel_waitlist_entry(conn, waitlist_id=waitlist_id)
    finally:
        conn.close()


# =============================================================================
# 6. PHYSICAL CHECK-IN & ACTIVATION
# =============================================================================

@router.post("/checkin", summary="Confirm Physical Check-in and Activate Bed Occupancy", status_code=status.HTTP_201_CREATED)
def confirm_checkin(
    payload: CheckinConfirmationCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:manage", "allocations:manage", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        user_id = current_user.get("id") or 1
        return AccommodationService.confirm_checkin(conn, data=payload, actor_user_id=user_id)
    finally:
        conn.close()


# =============================================================================
# 7. STANDARD REPORTS (14 REPORTS IN JSON OR CSV)
# =============================================================================

@router.get("/reports/{report_type}", summary="Generate Accommodation Report (JSON or CSV)")
def generate_report(
    report_type: str,
    format: str = Query("json", description="'json' or 'csv'"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_any_permission("accommodation:read", "reports:read", "admin:access", "superadmin:access", "warden:access")),
):
    try:
        return AccommodationService.generate_report(conn, report_type=report_type, export_format=format)
    finally:
        conn.close()
