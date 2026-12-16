"""
FastAPI Router for Phase 17: Employee Attendance, Shifts, Rosters & Leave Management
Module 4.2
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import Optional, List, Dict, Any

from backend.app.models.workforce_dto import (
    ShiftCreate, ShiftUpdate, ShiftResponse,
    DutyRosterCreate, DutyRosterPublish,
    ShiftSwapRequestCreate, ShiftSwapReview,
    CheckInRequest, CheckOutRequest, ManualAttendanceCreate,
    AttendanceRegularizationCreate, AttendanceRegularizationReview,
    LeaveTypeCreate, LeaveBalanceAdjustRequest, LeaveApplicationCreate, LeaveApplicationReview,
    OvertimeRequestCreate, OvertimeReview,
    DeviceRegisterRequest, DeviceEventIngestRequest,
    PayrollSummaryGenerateRequest, PayrollSummaryLockRequest
)
from backend.app.services.workforce_service import WorkforceService

router = APIRouter(prefix="/api/v1/workforce", tags=["Workforce & Attendance"])


# =====================================================================
# 1. Shifts Endpoints
# =====================================================================
@router.get("/shifts", response_model=List[Dict[str, Any]])
def list_shifts(
    department_id: Optional[int] = None,
    campus_id: Optional[int] = None,
    hostel_id: Optional[int] = None,
    active_only: bool = True
):
    """List operational work shifts."""
    return WorkforceService.list_shifts(department_id, campus_id, hostel_id, active_only)


@router.post("/shifts", status_code=status.HTTP_201_CREATED)
def create_shift(data: ShiftCreate):
    """Create a new work shift configuration."""
    try:
        return WorkforceService.create_shift(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/shifts/{shift_id}")
def get_shift(shift_id: int):
    """Get details of a specific shift."""
    shift = WorkforceService.get_shift(shift_id)
    if not shift:
        raise HTTPException(status_code=404, detail="Shift not found")
    return shift


# =====================================================================
# 2. Duty Rosters Endpoints
# =====================================================================
@router.get("/rosters")
def list_rosters(
    period_start: Optional[str] = None,
    period_end: Optional[str] = None,
    hostel_id: Optional[int] = None,
    department_id: Optional[int] = None,
    status: Optional[str] = None
):
    """List duty rosters."""
    return WorkforceService.list_rosters(period_start, period_end, hostel_id, department_id, status)


@router.post("/rosters", status_code=status.HTTP_201_CREATED)
def create_roster(data: DutyRosterCreate, creator_user_id: int = Query(1)):
    """Create a duty roster with assignments."""
    try:
        return WorkforceService.create_roster(data, creator_user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/rosters/{roster_id}")
def get_roster(roster_id: int):
    """Get a duty roster with all employee assignments."""
    roster = WorkforceService.get_roster(roster_id)
    if not roster:
        raise HTTPException(status_code=404, detail="Roster not found")
    return roster


@router.post("/rosters/{roster_id}/publish")
def publish_roster(roster_id: int, data: DutyRosterPublish):
    """Publish a duty roster."""
    try:
        return WorkforceService.publish_roster(roster_id, data.published_by_user_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/rosters/{roster_id}/conflicts")
def detect_roster_conflicts(roster_id: int):
    """Detect scheduling conflicts and minimum staffing shortages for a roster."""
    return WorkforceService.detect_roster_conflicts(roster_id)


# =====================================================================
# 3. Shift Swap Endpoints
# =====================================================================
@router.get("/shift-swaps")
def list_shift_swaps(employee_id: Optional[int] = None, status: Optional[str] = None):
    """List employee shift swap requests."""
    return WorkforceService.list_shift_swaps(employee_id, status)


@router.post("/shift-swaps", status_code=status.HTTP_201_CREATED)
def request_shift_swap(data: ShiftSwapRequestCreate):
    """Submit a peer shift swap request."""
    try:
        return WorkforceService.request_shift_swap(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/shift-swaps/{swap_id}")
def get_shift_swap(swap_id: int):
    """Get shift swap request details."""
    swap = WorkforceService.get_shift_swap(swap_id)
    if not swap:
        raise HTTPException(status_code=404, detail="Shift swap request not found")
    return swap


@router.put("/shift-swaps/{swap_id}/review")
def review_shift_swap(swap_id: int, review: ShiftSwapReview):
    """Approve or reject a shift swap request with automatic atomic roster execution."""
    try:
        return WorkforceService.review_shift_swap(swap_id, review)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 4. Attendance Check-In / Check-Out Endpoints
# =====================================================================
@router.post("/attendance/check-in", status_code=status.HTTP_201_CREATED)
def check_in(data: CheckInRequest):
    """Record employee check-in with late calculation and duplicate punch prevention."""
    try:
        return WorkforceService.check_in(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/attendance/check-out")
def check_out(data: CheckOutRequest):
    """Record employee check-out with working duration and early departure calculation."""
    try:
        return WorkforceService.check_out(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/attendance/manual", status_code=status.HTTP_201_CREATED)
def record_manual_attendance(data: ManualAttendanceCreate):
    """Record authorized manual employee attendance."""
    try:
        return WorkforceService.record_manual_attendance(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/attendance")
def list_attendance(
    attendance_date: Optional[str] = None,
    employee_id: Optional[int] = None,
    hostel_id: Optional[int] = None,
    department_id: Optional[int] = None,
    status: Optional[str] = None
):
    """List attendance records with filters."""
    return WorkforceService.list_attendance(attendance_date, employee_id, hostel_id, department_id, status)


@router.get("/attendance/{attendance_id}")
def get_attendance(attendance_id: int):
    """Get single attendance record with punch history."""
    att = WorkforceService.get_attendance(attendance_id)
    if not att:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    return att


# =====================================================================
# 5. Attendance Regularization Endpoints
# =====================================================================
@router.get("/regularizations")
def list_regularizations(employee_id: Optional[int] = None, status: Optional[str] = None):
    """List attendance regularization requests."""
    return WorkforceService.list_regularizations(employee_id, status)


@router.post("/regularizations", status_code=status.HTTP_201_CREATED)
def create_regularization(data: AttendanceRegularizationCreate):
    """Submit attendance correction / regularization request."""
    try:
        return WorkforceService.create_regularization(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/regularizations/{reg_id}")
def get_regularization(reg_id: int):
    """Get attendance regularization request details."""
    reg = WorkforceService.get_regularization(reg_id)
    if not reg:
        raise HTTPException(status_code=404, detail="Regularization request not found")
    return reg


@router.put("/regularizations/{reg_id}/review")
def review_regularization(reg_id: int, review: AttendanceRegularizationReview):
    """Approve or reject regularization request."""
    try:
        return WorkforceService.review_regularization(reg_id, review)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 6. Leave Management Endpoints
# =====================================================================
@router.get("/leave-types")
def list_leave_types():
    """List configured leave types."""
    return WorkforceService.list_leave_types()


@router.post("/leave-types", status_code=status.HTTP_201_CREATED)
def create_leave_type(data: LeaveTypeCreate):
    """Configure a new institutional leave type."""
    try:
        return WorkforceService.create_leave_type(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/leave-balances/{employee_id}")
def get_leave_balances(employee_id: int, calendar_year: int = Query(2026)):
    """Get employee leave balances."""
    return WorkforceService.get_employee_leave_balances(employee_id, calendar_year)


@router.post("/leave-balances/adjust")
def adjust_leave_balance(data: LeaveBalanceAdjustRequest):
    """Perform authorized manual adjustment to an employee's leave balance."""
    try:
        return WorkforceService.adjust_leave_balance(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/leaves")
def list_leaves(employee_id: Optional[int] = None, status: Optional[str] = None, department_id: Optional[int] = None):
    """List employee leave applications."""
    return WorkforceService.list_leave_applications(employee_id, status, department_id)


@router.post("/leaves", status_code=status.HTTP_201_CREATED)
def apply_leave(data: LeaveApplicationCreate):
    """Submit a leave application with balance check and overlap prevention."""
    try:
        return WorkforceService.apply_leave(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/leaves/{app_id}")
def get_leave_application(app_id: int):
    """Get leave application details."""
    app = WorkforceService.get_leave_application(app_id)
    if not app:
        raise HTTPException(status_code=404, detail="Leave application not found")
    return app


@router.put("/leaves/{app_id}/review")
def review_leave_application(app_id: int, review: LeaveApplicationReview):
    """Approve or reject leave application with automated balance deduction."""
    try:
        return WorkforceService.review_leave_application(app_id, review)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 7. Overtime Endpoints
# =====================================================================
@router.get("/overtime")
def list_overtime(employee_id: Optional[int] = None, status: Optional[str] = None, payroll_period: Optional[str] = None):
    """List overtime records."""
    return WorkforceService.list_overtime_records(employee_id, status, payroll_period)


@router.post("/overtime", status_code=status.HTTP_201_CREATED)
def create_overtime_request(data: OvertimeRequestCreate):
    """Log an overtime or additional duty request."""
    try:
        return WorkforceService.create_overtime_request(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/overtime/{ot_id}")
def get_overtime(ot_id: int):
    """Get single overtime record."""
    ot = WorkforceService.get_overtime_record(ot_id)
    if not ot:
        raise HTTPException(status_code=404, detail="Overtime record not found")
    return ot


@router.put("/overtime/{ot_id}/review")
def review_overtime(ot_id: int, review: OvertimeReview):
    """Verify or approve payable overtime hours."""
    try:
        return WorkforceService.review_overtime(ot_id, review)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 8. Device Ingestion Endpoints
# =====================================================================
@router.get("/devices")
def list_devices():
    """List registered attendance devices."""
    return WorkforceService.list_devices()


@router.post("/devices", status_code=status.HTTP_201_CREATED)
def register_device(data: DeviceRegisterRequest):
    """Register an attendance terminal or biometric scanner."""
    try:
        return WorkforceService.register_device(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/devices/events")
def ingest_device_event(data: DeviceEventIngestRequest):
    """Ingest attendance event from hardware terminal with SHA-256 deduplication."""
    try:
        return WorkforceService.ingest_device_event(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# =====================================================================
# 9. Workforce Availability & Self-Service (ESS)
# =====================================================================
@router.get("/availability")
def get_workforce_availability(
    target_date: Optional[str] = None,
    hostel_id: Optional[int] = None,
    department_id: Optional[int] = None
):
    """Get workforce availability and shift coverage metrics."""
    return WorkforceService.get_workforce_availability(target_date, hostel_id, department_id)


@router.get("/ess/{employee_id}")
def get_employee_ess_dashboard(employee_id: int):
    """Get Employee Self-Service (ESS) dashboard data."""
    try:
        return WorkforceService.get_employee_ess_dashboard(employee_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


# =====================================================================
# 10. Payroll Integration Summaries (Prompt 18 Interface)
# =====================================================================
@router.post("/payroll-summary/generate")
def generate_payroll_attendance_summary(data: PayrollSummaryGenerateRequest):
    """Generate attendance summary per employee for a payroll period."""
    try:
        return WorkforceService.generate_payroll_attendance_summary(
            data.payroll_period, data.period_start, data.period_end
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/payroll-summary/lock")
def lock_payroll_attendance_summary(data: PayrollSummaryLockRequest):
    """Lock attendance period against further changes for payroll processing."""
    try:
        return WorkforceService.lock_payroll_attendance_summary(
            data.payroll_period, data.locked_by_user_id
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
