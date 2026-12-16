# HMS Workforce, Attendance & Leave API Documentation

## 1. Overview & Base Route
All Phase 17 operational endpoints are mounted under the base URI:
```http
/api/v1/workforce
```

---

## 2. API Endpoint Directory

### 2.1 Work Shifts (`/api/v1/workforce/shifts`)
- `GET /shifts`: List work shifts.
  - Query parameters: `department_id`, `campus_id`, `hostel_id`, `active_only` (default: `true`).
  - Response: `200 OK` (Array of shift objects).
- `POST /shifts`: Configure a new shift.
  - Request Body: `ShiftCreate` (`shift_code`, `shift_name`, `shift_type`, `start_time`, `end_time`, `is_overnight`, `break_duration_minutes`, `grace_period_minutes`, `expected_working_hours`, `applicable_days_json`, `overtime_eligible`).
  - Response: `201 Created`.
- `GET /shifts/{id}`: Fetch single shift configuration.
  - Response: `200 OK` or `404 Not Found`.

### 2.2 Duty Rosters & Scheduling (`/api/v1/workforce/rosters`)
- `GET /rosters`: List duty rosters.
  - Query parameters: `period_start`, `period_end`, `hostel_id`, `department_id`, `status`.
  - Response: `200 OK`.
- `POST /rosters`: Create a draft duty roster with assignments.
  - Request Body: `DutyRosterCreate` (`roster_name`, `period_start`, `period_end`, `department_id`, `hostel_id`, `campus_id`, `assignments: []`).
  - Response: `201 Created`.
- `GET /rosters/{id}`: Get roster details with all individual assignments.
  - Response: `200 OK`.
- `POST /rosters/{id}/publish`: Publish and lock a duty roster.
  - Request Body: `DutyRosterPublish` (`published_by_user_id`).
  - Response: `200 OK`.
- `GET /rosters/{id}/conflicts`: Run conflict detection and staffing shortage analysis.
  - Response: `200 OK` (`conflicts: []`, `warnings: []`).

### 2.3 Shift Swaps (`/api/v1/workforce/shift-swaps`)
- `GET /shift-swaps`: List shift swap requests.
  - Query parameters: `employee_id`, `status`.
  - Response: `200 OK`.
- `POST /shift-swaps`: Submit peer shift swap request.
  - Request Body: `ShiftSwapRequestCreate` (`requesting_employee_id`, `proposed_employee_id`, `source_assignment_id`, `target_assignment_id`, `reason`).
  - Response: `201 Created`.
- `PUT /shift-swaps/{id}/review`: Review and approve/reject shift swap.
  - Request Body: `ShiftSwapReview` (`status`: `Approved`/`Rejected`, `approved_by_user_id`, `approval_remarks`).
  - Response: `200 OK`.

### 2.4 Attendance Check-In / Check-Out (`/api/v1/workforce/attendance`)
- `POST /attendance/check-in`: Record check-in punch with late calculation.
  - Request Body: `CheckInRequest` (`employee_id`, `shift_id`, `work_location`, `attendance_source`, `device_id`, `geo_lat`, `geo_lng`).
  - Response: `201 Created`.
- `POST /attendance/check-out`: Record check-out punch with working duration calculation.
  - Request Body: `CheckOutRequest` (`employee_id`, `attendance_date`, `attendance_source`, `device_id`).
  - Response: `200 OK`.
- `POST /attendance/manual`: Record supervisor manual attendance entry.
  - Request Body: `ManualAttendanceCreate` (`employee_id`, `attendance_date`, `shift_id`, `check_in_time`, `check_out_time`, `status`, `marked_by_user_id`).
  - Response: `201 Created`.
- `GET /attendance`: Query attendance records with filters.
  - Query parameters: `attendance_date`, `employee_id`, `hostel_id`, `department_id`, `status`.
  - Response: `200 OK`.

### 2.5 Attendance Regularization (`/api/v1/workforce/regularizations`)
- `GET /regularizations`: List regularization requests.
  - Query parameters: `employee_id`, `status`.
  - Response: `200 OK`.
- `POST /regularizations`: Submit regularization correction.
  - Request Body: `AttendanceRegularizationCreate` (`employee_id`, `attendance_date`, `correction_type`, `requested_check_in`, `requested_check_out`, `requested_status`, `reason`).
  - Response: `201 Created`.
- `PUT /regularizations/{id}/review`: Approve or reject regularization.
  - Request Body: `AttendanceRegularizationReview` (`status`: `HR_Approved`/`Supervisor_Approved`/`Rejected`, `reviewed_by_user_id`, `review_remarks`).
  - Response: `200 OK`.

### 2.6 Leave Management (`/api/v1/workforce/leaves` & `leave-types`)
- `GET /leave-types`: List institutional leave categories.
- `POST /leave-types`: Create new leave type policy.
- `GET /leave-balances/{employee_id}`: Query annual leave balances.
- `POST /leave-balances/adjust`: Perform authorized manual balance adjustment.
- `GET /leaves`: List leave applications.
- `POST /leaves`: Submit leave application with balance check.
- `PUT /leaves/{id}/review`: Approve or reject leave application.

### 2.7 Overtime Management (`/api/v1/workforce/overtime`)
- `GET /overtime`: List overtime records.
- `POST /overtime`: Submit overtime request.
- `PUT /overtime/{id}/review`: Verify and approve payable overtime.

### 2.8 Hardware Device Ingestion (`/api/v1/workforce/devices`)
- `GET /devices`: List registered biometric/RFID terminals.
- `POST /devices`: Register attendance terminal.
- `POST /devices/events`: Ingest hardware punch event with SHA-256 deduplication.

### 2.9 Workforce Availability & Self-Service
- `GET /availability`: Real-time workforce coverage and headcounts.
- `GET /ess/{employee_id}`: Employee Self-Service dashboard data.

### 2.10 Payroll Summaries (`/api/v1/workforce/payroll-summary`)
- `POST /payroll-summary/generate`: Aggregate monthly attendance metrics per employee.
- `POST /payroll-summary/lock`: Freeze monthly attendance cycle for payroll disbursement.
