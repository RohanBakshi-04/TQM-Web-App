"""
Pydantic DTOs for Phase 17: Employee Attendance, Shifts, Rosters & Leave Management
Module 4.2
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import date, datetime


# =====================================================================
# Shift DTOs
# =====================================================================
class ShiftCreate(BaseModel):
    shift_code: str = Field(..., description="Unique shift code e.g. SHF-GEN")
    shift_name: str = Field(..., description="Shift name")
    shift_type: str = Field(default="General", description="General, Morning, Evening, Night, Rotational, Split, Flexible, Custom")
    start_time: str = Field(..., description="HH:MM (24-hour format)")
    end_time: str = Field(..., description="HH:MM (24-hour format)")
    is_overnight: bool = Field(default=False, description="Whether shift crosses midnight")
    break_duration_minutes: int = Field(default=60)
    grace_period_minutes: int = Field(default=15)
    expected_working_hours: float = Field(default=8.0)
    applicable_days_json: Optional[str] = Field(default='["Mon","Tue","Wed","Thu","Fri"]')
    overtime_eligible: bool = Field(default=True)
    department_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    is_active: bool = Field(default=True)


class ShiftUpdate(BaseModel):
    shift_name: Optional[str] = None
    shift_type: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    is_overnight: Optional[bool] = None
    break_duration_minutes: Optional[int] = None
    grace_period_minutes: Optional[int] = None
    expected_working_hours: Optional[float] = None
    applicable_days_json: Optional[str] = None
    overtime_eligible: Optional[bool] = None
    department_id: Optional[int] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    is_active: Optional[bool] = None


class ShiftResponse(BaseModel):
    id: int
    shift_code: str
    shift_name: str
    shift_type: str
    start_time: str
    end_time: str
    is_overnight: bool
    break_duration_minutes: int
    grace_period_minutes: int
    expected_working_hours: float
    applicable_days_json: Optional[str]
    overtime_eligible: bool
    department_id: Optional[int]
    campus_id: Optional[int]
    hostel_id: Optional[int]
    is_active: bool
    created_at: Optional[str] = None


# =====================================================================
# Work Calendar & Holidays DTOs
# =====================================================================
class WorkCalendarCreate(BaseModel):
    calendar_code: str
    calendar_name: str
    year: int
    scope_type: str = "Institution"
    scope_id: Optional[int] = None
    standard_weekly_offs_json: Optional[str] = '["Sunday"]'


class HolidayCreate(BaseModel):
    calendar_id: int
    holiday_name: str
    holiday_date: str
    holiday_type: str = "National"
    is_restricted: bool = False
    applicable_campus_id: Optional[int] = None
    applicable_hostel_id: Optional[int] = None


# =====================================================================
# Leave Type & Balance DTOs
# =====================================================================
class LeaveTypeCreate(BaseModel):
    leave_code: str
    leave_name: str
    description: Optional[str] = None
    annual_quota: float = 12.0
    accrual_frequency: str = "Monthly"
    max_consecutive_days: int = 15
    carry_forward_max: float = 0.0
    encashable: bool = False
    requires_document: bool = False
    half_day_allowed: bool = True
    is_paid: bool = True
    applicable_categories_json: Optional[str] = '["Permanent","Contractual","Full_Time"]'


class LeaveBalanceResponse(BaseModel):
    id: int
    employee_id: int
    leave_type_id: int
    leave_code: Optional[str] = None
    leave_name: Optional[str] = None
    calendar_year: int
    opening_balance: float
    accrued_days: float
    consumed_days: float
    pending_approval_days: float
    carried_forward_days: float
    adjusted_days: float
    closing_balance: float


class LeaveBalanceAdjustRequest(BaseModel):
    employee_id: int
    leave_type_id: int
    adjustment_amount_days: float
    reason: str
    authorized_by_user_id: int


# =====================================================================
# Leave Application DTOs
# =====================================================================
class LeaveApplicationCreate(BaseModel):
    employee_id: int
    leave_type_id: int
    start_date: str
    end_date: str
    is_half_day: bool = False
    half_day_session: Optional[str] = None  # First_Half, Second_Half
    reason: str
    contact_during_leave: Optional[str] = None
    document_url: Optional[str] = None


class LeaveApplicationReview(BaseModel):
    status: str = Field(..., description="Approved or Rejected")
    review_remarks: Optional[str] = None
    rejection_reason: Optional[str] = None
    reviewed_by_user_id: int


class LeaveApplicationResponse(BaseModel):
    id: int
    application_reference: str
    employee_id: int
    employee_code: Optional[str] = None
    employee_name: Optional[str] = None
    leave_type_id: int
    leave_code: Optional[str] = None
    leave_name: Optional[str] = None
    start_date: str
    end_date: str
    duration_days: float
    is_half_day: bool
    half_day_session: Optional[str]
    reason: str
    contact_during_leave: Optional[str]
    document_url: Optional[str]
    status: str
    reviewed_by_user_id: Optional[int]
    reviewed_at: Optional[str]
    review_remarks: Optional[str]
    rejection_reason: Optional[str]
    created_at: Optional[str]


# =====================================================================
# Duty Roster & Assignment DTOs
# =====================================================================
class RosterAssignmentCreate(BaseModel):
    employee_id: int
    shift_id: Optional[int] = None
    duty_date: str
    hostel_id: Optional[int] = None
    department_id: Optional[int] = None
    assigned_role: Optional[str] = None
    is_weekly_off: bool = False
    is_holiday_duty: bool = False
    notes: Optional[str] = None


class DutyRosterCreate(BaseModel):
    roster_name: str
    period_start: str
    period_end: str
    department_id: Optional[int] = None
    hostel_id: Optional[int] = None
    campus_id: Optional[int] = None
    notes: Optional[str] = None
    assignments: List[RosterAssignmentCreate] = []


class DutyRosterPublish(BaseModel):
    published_by_user_id: int


class ShiftSwapRequestCreate(BaseModel):
    requesting_employee_id: int
    proposed_employee_id: int
    source_assignment_id: int
    target_assignment_id: int
    reason: str


class ShiftSwapReview(BaseModel):
    status: str = Field(..., description="Approved, Rejected, Peer_Accepted, Peer_Declined")
    approved_by_user_id: int
    approval_remarks: Optional[str] = None
    rejection_reason: Optional[str] = None


# =====================================================================
# Attendance Check-In / Check-Out & Regularization DTOs
# =====================================================================
class CheckInRequest(BaseModel):
    employee_id: int
    shift_id: Optional[int] = None
    work_location: Optional[str] = None
    hostel_id: Optional[int] = None
    attendance_source: str = "Web_Portal"
    device_id: Optional[int] = None
    geo_lat: Optional[float] = None
    geo_lng: Optional[float] = None
    ip_address: Optional[str] = None
    notes: Optional[str] = None


class CheckOutRequest(BaseModel):
    employee_id: int
    attendance_date: Optional[str] = None
    attendance_source: str = "Web_Portal"
    device_id: Optional[int] = None
    geo_lat: Optional[float] = None
    geo_lng: Optional[float] = None
    ip_address: Optional[str] = None
    notes: Optional[str] = None


class ManualAttendanceCreate(BaseModel):
    employee_id: int
    attendance_date: str
    assigned_shift_id: Optional[int] = None
    check_in_time: Optional[str] = None
    check_out_time: Optional[str] = None
    status: str = "Present"
    work_location: Optional[str] = None
    hostel_id: Optional[int] = None
    attendance_source: str = "Manual_Entry"
    verification_status: str = "Supervisor_Verified"
    marked_by_user_id: int
    notes: Optional[str] = None


class AttendanceRegularizationCreate(BaseModel):
    employee_id: int
    attendance_date: str
    attendance_id: Optional[int] = None
    correction_type: str  # Missed_Check_In, Missed_Check_Out, Incorrect_Punch, Wrong_Shift, Incorrect_Status, Approved_Off_Site, Device_Sync_Error
    requested_check_in: Optional[str] = None
    requested_check_out: Optional[str] = None
    requested_status: str = "Present"
    reason: str
    supporting_document_url: Optional[str] = None


class AttendanceRegularizationReview(BaseModel):
    status: str = Field(..., description="Supervisor_Approved, HR_Approved, Rejected")
    reviewed_by_user_id: int
    review_remarks: Optional[str] = None
    rejection_reason: Optional[str] = None


# =====================================================================
# Overtime DTOs
# =====================================================================
class OvertimeRequestCreate(BaseModel):
    employee_id: int
    duty_date: str
    shift_id: Optional[int] = None
    attendance_id: Optional[int] = None
    overtime_type: str = "Pre_Approved"  # Pre_Approved, Emergency, Holiday_Duty, Weekly_Off_Duty
    actual_extra_minutes: int
    reason: str


class OvertimeReview(BaseModel):
    status: str = Field(..., description="Verified, Approved, Rejected")
    approved_payable_minutes: int
    approved_by_user_id: int
    approval_remarks: Optional[str] = None
    rejection_reason: Optional[str] = None


# =====================================================================
# Device Ingestion & Event DTOs
# =====================================================================
class DeviceRegisterRequest(BaseModel):
    device_code: str
    device_name: str
    device_type: str = "Biometric_Fingerprint"
    ip_address: Optional[str] = None
    mac_address: Optional[str] = None
    campus_id: Optional[int] = None
    hostel_id: Optional[int] = None
    location_description: Optional[str] = None
    operational_status: str = "Integration_Ready"


class DeviceEventIngestRequest(BaseModel):
    device_code: str
    device_employee_code: str
    event_timestamp: str
    punch_type: str  # Check_In, Check_Out
    raw_payload_json: Optional[str] = None


# =====================================================================
# Staffing Requirements DTOs
# =====================================================================
class StaffingRequirementCreate(BaseModel):
    requirement_code: str
    hostel_id: Optional[int] = None
    department_id: Optional[int] = None
    shift_id: Optional[int] = None
    role_name: str
    min_staff_count: int = 1
    target_staff_count: int = 1


# =====================================================================
# Payroll Summary DTOs
# =====================================================================
class PayrollSummaryGenerateRequest(BaseModel):
    payroll_period: str  # e.g. "2026-11"
    period_start: str    # e.g. "2026-11-01"
    period_end: str      # e.g. "2026-11-30"


class PayrollSummaryLockRequest(BaseModel):
    payroll_period: str
    locked_by_user_id: int
