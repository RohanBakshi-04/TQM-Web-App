# HMS Overtime & Attendance Regularization Guide

## 1. Attendance Regularization Architecture

### 1.1 Non-Destructive Correction Philosophy
The attendance engine prohibits destructive in-place updates without auditability. When an employee or supervisor initiates an attendance correction:
1. The **original attendance record values** (`original_check_in`, `original_check_out`, `original_status`) are permanently copied into the regularization request (`employee_attendance_regularizations`).
2. The **requested changes** (`requested_check_in`, `requested_check_out`, `requested_status`, reason, supporting evidence) are reviewed independently by the Department Head or HR Administrator.
3. Upon approval:
   - The active `employee_attendance` record is updated with the approved timestamps and status.
   - The verification status is upgraded to `HR_Verified`.
   - The `regularization_id` is linked for complete audit traceability.

### 1.2 Supported Regularization Categories
- `Missed_Check_In`: Staff member reported on time but hardware scanner failed or queue was excessive.
- `Missed_Check_Out`: Staff member departed without performing checkout punch.
- `Incorrect_Punch`: Accidental double punch or break punch recorded as shift end.
- `Wrong_Shift`: Assigned shift in roster diverged from actual duty performed.
- `Incorrect_Status`: Erroneous absence mark due to delayed offline device synchronization.
- `Approved_Off_Site`: Official duty off-campus (court appearance, student hospital escort, inter-campus event).
- `Device_Sync_Error`: Hardware terminal network failure or buffer overflow.

---

## 2. Overtime & Additional Duty Management

### 2.1 Overtime Classifications (`employee_overtime_records`)
- `Pre_Approved`: Planned extra hours authorized in advance by the hostel director.
- `Emergency`: Unplanned immediate duty extension (e.g., student medical crisis, plumbing disaster).
- `Holiday_Duty`: Operational duty performed on declared national or institutional holidays.
- `Weekly_Off_Duty`: Operational duty performed on scheduled rest days.

### 2.2 Extra Working Hours vs. Approved Payable Overtime
To ensure financial rigor and prevent wage liabilities without verification:
1. **Actual Extra Working Time (`actual_extra_minutes`)**: Raw duration worked beyond scheduled shift hours as recorded by punches.
2. **Approved Payable Overtime (`approved_payable_minutes`)**: Verified duration authorized by the supervisor and HR for remuneration or compensatory off accrual.
3. **Payroll Period Tagging**: All approved records are tagged with `payroll_period` (e.g., `2026-11`) and `payroll_exported = 0`, ready for downstream integration into Module 4.3 (Prompt 18) Payroll Processing.
