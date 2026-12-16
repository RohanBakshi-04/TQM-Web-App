"""Visitor Management API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms)
Module: 4.16 - Visitor, Gate, Vehicle & Contractor Management (Phase 31)
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, Path, Body, status

from backend.app.models.visitor_dto import (
    VisitorRegistrationRequest,
    VisitorApprovalRequest,
    VisitorRejectionRequest,
    VisitorCheckInRequest,
    VisitorCheckOutRequest,
    VisitorCategoryCreate,
    CampusGateCreate,
    VisitorPreRegistrationCreate,
    VisitorPreRegistrationApproval,
    VisitorPreRegistrationReject,
    VisitorPassIssueRequest,
    VisitorPassVerifyRequest,
    VisitorIdVerificationCreate,
    GateMovementRecord,
    ParkingZoneCreate,
    ParkingSlotCreate,
    GateVehicleCreate,
    ParkingAllocateRequest,
    ParkingReleaseRequest,
    ContractorOrgCreate,
    ContractorPersonnelCreate,
    ContractorPermitCreate,
    ContractorAttendanceRecord,
    DeliveryRecordCreate,
    DeliveryCollectRequest,
    VisitorRestrictionCreate,
    GroupVisitCreate,
    EmergencySnapshotTrigger
)
from backend.app.services.visitor_service import VisitorService
from backend.app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/api/v1/visitors", tags=["Visitor Management"])


# =========================================================================
# 1. Visitor Categories
# =========================================================================

@router.get("/categories", status_code=status.HTTP_200_OK)
def list_categories(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_categories(active_only=active_only)


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(
    payload: VisitorCategoryCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_category(payload, current_user)


# =========================================================================
# 2. Campus Gates
# =========================================================================

@router.get("/gates", status_code=status.HTTP_200_OK)
def list_gates(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_gates(active_only=active_only)


@router.post("/gates", status_code=status.HTTP_201_CREATED)
def create_gate(
    payload: CampusGateCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_gate(payload, current_user)


# =========================================================================
# 3. Visitor Pre-Registrations
# =========================================================================

@router.post("/pre-register", status_code=status.HTTP_201_CREATED)
def pre_register_visitor(
    payload: VisitorPreRegistrationCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.pre_register_visitor(payload, current_user)


@router.get("/pre-registrations", status_code=status.HTTP_200_OK)
def list_pre_registrations(
    status: Optional[str] = Query(None),
    host_type: Optional[str] = Query(None),
    host_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_pre_registrations(status, host_type, host_id)


@router.post("/pre-registrations/{pre_reg_id}/approve", status_code=status.HTTP_200_OK)
def approve_pre_registration(
    pre_reg_id: int,
    payload: VisitorPreRegistrationApproval = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.approve_pre_registration(pre_reg_id, payload, current_user)


@router.post("/pre-registrations/{pre_reg_id}/reject", status_code=status.HTTP_200_OK)
def reject_pre_registration(
    pre_reg_id: int,
    payload: VisitorPreRegistrationReject = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.reject_pre_registration(pre_reg_id, payload, current_user)


# =========================================================================
# 4. Passes & Server-Side QR Verification
# =========================================================================

@router.post("/passes", status_code=status.HTTP_201_CREATED)
def issue_visitor_pass(
    payload: VisitorPassIssueRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.issue_visitor_pass(payload, current_user)


@router.post("/passes/verify", status_code=status.HTTP_200_OK)
def verify_visitor_pass_qr(
    payload: VisitorPassVerifyRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.verify_visitor_pass_qr(payload, current_user)


@router.get("/passes", status_code=status.HTTP_200_OK)
def list_visitor_passes(
    pass_status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_visitor_passes(pass_status, hostel_id, limit, offset)


# =========================================================================
# 5. ID Verifications
# =========================================================================

@router.post("/id-verifications", status_code=status.HTTP_201_CREATED)
def record_id_verification(
    payload: VisitorIdVerificationCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.record_id_verification(payload, current_user)


@router.get("/id-verifications", status_code=status.HTTP_200_OK)
def list_id_verifications(
    visitor_id: Optional[int] = Query(None),
    pass_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_id_verifications(visitor_id, pass_id)


# =========================================================================
# 6. Gate Movements
# =========================================================================

@router.post("/movements", status_code=status.HTTP_201_CREATED)
def record_gate_movement(
    payload: GateMovementRecord,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.record_gate_movement(payload, current_user)


@router.get("/movements", status_code=status.HTTP_200_OK)
def list_gate_movements(
    gate_id: Optional[int] = Query(None),
    entity_type: Optional[str] = Query(None),
    direction: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_gate_movements(gate_id, entity_type, direction, limit, offset)


# =========================================================================
# 7. Parking & Vehicles
# =========================================================================

@router.get("/parking/zones", status_code=status.HTTP_200_OK)
def list_parking_zones(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_parking_zones()


@router.post("/parking/zones", status_code=status.HTTP_201_CREATED)
def create_parking_zone(
    payload: ParkingZoneCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_parking_zone(payload, current_user)


@router.get("/parking/slots", status_code=status.HTTP_200_OK)
def list_parking_slots(
    parking_zone_id: Optional[int] = Query(None),
    available_only: bool = Query(False),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_parking_slots(parking_zone_id, available_only)


@router.post("/parking/slots", status_code=status.HTTP_201_CREATED)
def create_parking_slot(
    payload: ParkingSlotCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_parking_slot(payload, current_user)


@router.post("/parking/allocate", status_code=status.HTTP_200_OK)
def allocate_parking_slot(
    payload: ParkingAllocateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.allocate_parking_slot(payload, current_user)


@router.post("/parking/release", status_code=status.HTTP_200_OK)
def release_parking_slot(
    payload: ParkingReleaseRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.release_parking_slot(payload, current_user)


@router.post("/vehicles", status_code=status.HTTP_201_CREATED)
def register_gate_vehicle(
    payload: GateVehicleCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.register_gate_vehicle(payload, current_user)


@router.get("/vehicles", status_code=status.HTTP_200_OK)
def list_gate_vehicles(
    status: Optional[str] = Query(None),
    vehicle_category: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_gate_vehicles(status, vehicle_category)


@router.post("/vehicles/{vehicle_id}/exit", status_code=status.HTTP_200_OK)
def record_vehicle_exit(
    vehicle_id: int,
    exit_gate_id: int = Query(1),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.record_vehicle_exit(vehicle_id, exit_gate_id, current_user)


# =========================================================================
# 8. Contractors & Personnel
# =========================================================================

@router.get("/contractors/orgs", status_code=status.HTTP_200_OK)
def list_contractor_orgs(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_contractor_orgs(active_only)


@router.post("/contractors/orgs", status_code=status.HTTP_201_CREATED)
def create_contractor_org(
    payload: ContractorOrgCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_contractor_org(payload, current_user)


@router.get("/contractors/personnel", status_code=status.HTTP_200_OK)
def list_contractor_personnel(
    org_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_contractor_personnel(org_id)


@router.post("/contractors/personnel", status_code=status.HTTP_201_CREATED)
def create_contractor_personnel(
    payload: ContractorPersonnelCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_contractor_personnel(payload, current_user)


@router.get("/contractors/permits", status_code=status.HTTP_200_OK)
def list_contractor_permits(
    org_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_contractor_permits(org_id, status)


@router.post("/contractors/permits", status_code=status.HTTP_201_CREATED)
def create_contractor_permit(
    payload: ContractorPermitCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_contractor_permit(payload, current_user)


@router.post("/contractors/attendance", status_code=status.HTTP_200_OK)
def record_contractor_attendance(
    payload: ContractorAttendanceRecord,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.record_contractor_attendance(payload, current_user)


@router.get("/contractors/attendance", status_code=status.HTTP_200_OK)
def list_contractor_attendance(
    personnel_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_contractor_attendance(personnel_id)


# =========================================================================
# 9. Deliveries & Couriers
# =========================================================================

@router.post("/deliveries", status_code=status.HTTP_201_CREATED)
def receive_delivery(
    payload: DeliveryRecordCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.receive_delivery(payload, current_user)


@router.get("/deliveries", status_code=status.HTTP_200_OK)
def list_deliveries(
    status: Optional[str] = Query(None),
    recipient_student_id: Optional[int] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_deliveries(status, recipient_student_id)


@router.post("/deliveries/{delivery_id}/collect", status_code=status.HTTP_200_OK)
def collect_delivery(
    delivery_id: int,
    payload: DeliveryCollectRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.collect_delivery(delivery_id, payload, current_user)


# =========================================================================
# 10. Visitor Restrictions & Watchlist
# =========================================================================

@router.post("/restrictions", status_code=status.HTTP_201_CREATED)
def create_visitor_restriction(
    payload: VisitorRestrictionCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_visitor_restriction(payload, current_user)


@router.get("/restrictions", status_code=status.HTTP_200_OK)
def list_visitor_restrictions(
    active_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_visitor_restrictions(active_only)


@router.post("/restrictions/{restriction_id}/revoke", status_code=status.HTTP_200_OK)
def revoke_visitor_restriction(
    restriction_id: int,
    revocation_reason: str = Query("Admin authorized revocation"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.revoke_visitor_restriction(restriction_id, revocation_reason, current_user)


# =========================================================================
# 11. Group Visits & Event Headcounts
# =========================================================================

@router.post("/groups", status_code=status.HTTP_201_CREATED)
def create_group_visit(
    payload: GroupVisitCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.create_group_visit(payload, current_user)


@router.get("/groups", status_code=status.HTTP_200_OK)
def list_group_visits(
    status: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_group_visits(status)


@router.post("/groups/attendees/{attendee_id}/check-in", status_code=status.HTTP_200_OK)
def checkin_group_attendee(
    attendee_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.checkin_group_attendee(attendee_id, current_user)


# =========================================================================
# 12. Emergency Visitor Accountability Live Snapshot
# =========================================================================

@router.post("/emergency/snapshot", status_code=status.HTTP_201_CREATED)
def capture_emergency_snapshot(
    payload: EmergencySnapshotTrigger = Body(default_factory=EmergencySnapshotTrigger),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.capture_emergency_snapshot(payload, current_user)


@router.get("/emergency/snapshots", status_code=status.HTTP_200_OK)
def list_emergency_snapshots(
    limit: int = Query(20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.list_emergency_snapshots(limit)


# =========================================================================
# 13. 20 Analytical Reports
# =========================================================================

@router.get("/analytics/daily-log", status_code=status.HTTP_200_OK)
def report_daily_visitor_log(
    start_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.report_daily_visitor_log(start_date, end_date)


@router.get("/analytics/host-distribution", status_code=status.HTTP_200_OK)
def report_host_wise_distribution(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_host_wise_distribution()


@router.get("/analytics/overdue-violations", status_code=status.HTTP_200_OK)
def report_overdue_curfew_violations(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_overdue_curfew_violations()


@router.get("/analytics/peak-hours", status_code=status.HTTP_200_OK)
def report_peak_hours(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_peak_hours()


@router.get("/analytics/category-breakdown", status_code=status.HTTP_200_OK)
def report_category_breakdown(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_category_breakdown()


@router.get("/analytics/gate-volume", status_code=status.HTTP_200_OK)
def report_gate_volume(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_gate_volume()


@router.get("/analytics/vehicle-parking", status_code=status.HTTP_200_OK)
def report_vehicle_parking_utilization(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_vehicle_parking_utilization()


@router.get("/analytics/overnight-stays", status_code=status.HTTP_200_OK)
def report_overnight_stays(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_overnight_stays()


@router.get("/analytics/contractor-attendance", status_code=status.HTTP_200_OK)
def report_contractor_attendance(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_contractor_attendance()


@router.get("/analytics/contractor-permits", status_code=status.HTTP_200_OK)
def report_contractor_permits(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_contractor_permits()


@router.get("/analytics/delivery-throughput", status_code=status.HTTP_200_OK)
def report_delivery_throughput(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_delivery_throughput()


@router.get("/analytics/uncollected-parcels", status_code=status.HTTP_200_OK)
def report_uncollected_parcels(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_uncollected_parcels()


@router.get("/analytics/denied-entries", status_code=status.HTTP_200_OK)
def report_denied_entries(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_denied_entries()


@router.get("/analytics/group-visits", status_code=status.HTTP_200_OK)
def report_group_visits(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_group_visits()


@router.get("/analytics/id-compliance", status_code=status.HTTP_200_OK)
def report_id_verification_compliance(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_id_verification_compliance()


@router.get("/analytics/average-duration", status_code=status.HTTP_200_OK)
def report_average_duration(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_average_duration()


@router.get("/analytics/emergency-roll-call", status_code=status.HTTP_200_OK)
def report_emergency_roll_call(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_emergency_roll_call()


@router.get("/analytics/frequent-visitors", status_code=status.HTTP_200_OK)
def report_frequent_visitors(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_frequent_visitors()


@router.get("/analytics/watchlist-matches", status_code=status.HTTP_200_OK)
def report_watchlist_matches(current_user: Dict[str, Any] = Depends(get_current_user)):
    return VisitorService.report_watchlist_matches()


@router.get("/analytics/monthly-security-summary", status_code=status.HTTP_200_OK)
def report_monthly_security_summary(
    month: Optional[str] = Query(None),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    return VisitorService.report_monthly_security_summary(month)


# =========================================================================
# 14. Legacy Router Endpoints (Preserved for compatibility)
# =========================================================================

@router.get("/verify-student/{student_ref}", status_code=status.HTTP_200_OK)
def verify_resident_student_for_visit(
    student_ref: str,
    hostel_id: Optional[int] = Query(None, gt=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Verify resident student ID exists and is eligible to receive visitors."""
    from backend.app.database.connection import get_db_connection
    with get_db_connection() as conn:
        return VisitorService.verify_resident_student(
            conn, student_ref, expected_hostel_id=hostel_id, current_user=current_user
        )


@router.post("", status_code=status.HTTP_201_CREATED)
def register_visitor(
    payload: VisitorRegistrationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register a new campus visitor with active duplicate prevention."""
    return VisitorService.register_visitor(payload, current_user)


@router.get("", status_code=status.HTTP_200_OK)
def get_visitor_logs(
    status: Optional[str] = Query(None),
    hostel_id: Optional[int] = Query(None, gt=0),
    date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Retrieve filtered visitor pass records with role-based privacy masking."""
    filters = {
        "status": status,
        "hostel_id": hostel_id,
        "date": date,
        "search": search,
        "limit": limit,
        "offset": offset
    }
    return VisitorService.get_visitor_logs(filters, current_user)


@router.get("/active", status_code=status.HTTP_200_OK)
def get_active_visitors(
    hostel_id: Optional[int] = Query(None, gt=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List all visitors currently checked in inside the campus."""
    return VisitorService.get_active_visitors(hostel_id, current_user)


@router.get("/reports", status_code=status.HTTP_200_OK)
def get_visitor_reports(
    start_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    hostel_id: Optional[int] = Query(None, gt=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Aggregate statistics of visitor traffic over a date range."""
    return VisitorService.get_visitor_reports(start_date, end_date, hostel_id, current_user)


@router.get("/{visitor_log_id}", status_code=status.HTTP_200_OK)
def get_visitor_log(
    visitor_log_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Fetch details of a single visitor pass."""
    return VisitorService.get_visitor_log(visitor_log_id, current_user)


@router.post("/{visitor_log_id}/approve", status_code=status.HTTP_200_OK)
def approve_visitor(
    visitor_log_id: int,
    payload: VisitorApprovalRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Authorize a visitor entry request."""
    return VisitorService.approve_visitor(visitor_log_id, payload, current_user)


@router.post("/{visitor_log_id}/reject", status_code=status.HTTP_200_OK)
def reject_visitor(
    visitor_log_id: int,
    payload: VisitorRejectionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Deny a visitor entry request with mandatory reason."""
    return VisitorService.reject_visitor(visitor_log_id, payload, current_user)


@router.post("/{visitor_log_id}/check-in", status_code=status.HTTP_200_OK)
def check_in_visitor(
    visitor_log_id: int,
    payload: VisitorCheckInRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Log visitor arrival at campus gate."""
    return VisitorService.check_in_visitor(visitor_log_id, payload, current_user)


@router.post("/{visitor_log_id}/check-out", status_code=status.HTTP_200_OK)
def check_out_visitor(
    visitor_log_id: int,
    payload: VisitorCheckOutRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Log visitor departure at campus gate."""
    return VisitorService.check_out_visitor(visitor_log_id, payload, current_user)
