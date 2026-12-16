# HMS Payroll Attendance Integration & Readiness Guide (Prompt 18 Interface)

## 1. Architectural Purpose & Scope Boundary
This specification prepares and exports structured attendance summaries for the downstream **Payroll Processing Engine (Module 4.3 / Phase 18)**.

> [!NOTE]
> In accordance with Prompt 17 Section 16 & Section 25, complete wage computation, tax deductions, provident fund contributions, and bank disbursements belong strictly to Prompt 18. This module provides the authoritative, audited attendance inputs required for payroll execution.

---

## 2. Monthly Attendance Aggregation (`workforce_payroll_summaries`)
The aggregation endpoint (`POST /api/v1/workforce/payroll-summary/generate`) compiles individual employee attendance logs into a centralized payroll register per financial month:

### 2.1 Aggregated Metrics
- `total_calendar_days`: Total duration of the pay cycle (e.g., 30 or 31 days).
- `total_working_days`: Scheduled operational duty days excluding standard weekly offs.
- `present_days`: Full shift completions.
- `half_days`: Partial day attendances (credited at $0.5$ day).
- `absent_days`: Unexcused or unregularized non-attendances.
- `paid_leave_days`: Authorized paid leave (`CL`, `SL`, `EL`, `EML`).
- `unpaid_leave_days`: Authorized unpaid absences (`LWP`).
- `weekly_off_days`: Scheduled weekly rest days.
- `holiday_days`: Declared national or institutional holidays.
- `approved_overtime_hours`: Cumulative verified payable overtime converted to decimal hours.
- `late_arrivals_count`: Number of shift late arrivals recorded.
- `early_departures_count`: Number of shift early departures recorded.

### 2.2 Statutory Net Payable Days Formula
$$\text{Payable Days} = \text{Present Days} + (0.5 \times \text{Half Days}) + \text{Paid Leave Days} + \text{Weekly Off Days} + \text{Holiday Days}$$

---

## 3. Period Freezing & Locking Workflow
To guarantee audit stability and prevent retroactive modifications while payroll is processing:
1. **Trigger**: HR Administrator or Finance Officer submits a freeze request (`POST /api/v1/workforce/payroll-summary/lock`).
2. **Lock State**: Sets `is_locked = 1`, logs `locked_by_user_id` and `locked_at`.
3. **Immutability Enforcement**: While locked, all attendance regularization and retroactive check-in modifications for dates within the locked payroll period are rejected.
4. **Administrative Reopening**: Requires two-party authorization to unlock a closed payroll attendance period.
