# HMS Employee Attendance Management Architecture & Operations Manual

## 1. Executive Summary & Purpose
The **Employee Attendance Management Subsystem** in the **Hostel Management System (HMS) Enterprise Edition v2.4.0 (Module 4.2 / Phase 17)** provides institutional-grade workforce attendance tracking, shift schedule adherence, timestamp verification, and working duration computation across all campuses, hostels, and administrative departments.

---

## 2. Critical Separation: Employee Attendance vs. Student Attendance
The architecture enforces strict domain isolation between staff workforce attendance and student resident attendance:

| Feature / Domain | Student Attendance (`attendance`) | Employee Attendance (`employee_attendance`) |
| :--- | :--- | :--- |
| **Primary Entity Reference** | `student_id` (foreign key to `students.id`) | `employee_id` (foreign key to `employee_profiles.id`) |
| **Operational Purpose** | Night curfew checks, floor roll-calls, mess meal verification | Work hours tracking, shift adherence, payroll readiness |
| **Governing Policies** | Hostel rules, curfews, parental alert notifications | Employment contracts, labor standards, shift rosters |
| **Verification Method** | Physical warden roll-call, QR scanner, mess token | Web portal, biometric fingerprint, facial scan, RFID |
| **Permissions Module** | `attendance:*` | `workforce.attendance:*` |

No employee record or punch is stored in the student `attendance` table, ensuring student compliance workflows remain completely unperturbed.

---

## 3. Check-In & Check-Out Operational Workflows

### 3.1 Check-In Process
1. **Initiation**: Employee initiates check-in via Self-Service Portal (`Web_Portal`), Mobile App, or Attendance Terminal (`Biometric_Device`, `RFID`, `QR_Scan`).
2. **Shift Identification**: The engine looks up active roster assignments in `employee_roster_assignments` for the employee on the current calendar date. If unassigned, defaults to standard institutional shift (`SHF-GEN`).
3. **Duplicate Punch Prevention**: If a check-in punch already exists for the employee on the target date, subsequent check-in attempts are rejected with HTTP 400 (`Employee is already checked in for today`).
4. **Punctuality Calculation**:
   $$\text{Grace Limit} = \text{Shift Start Time} + \text{Grace Period Minutes}$$
   $$\text{Late Minutes} = \max(0, \lfloor (\text{Punch Time} - \text{Shift Start Time}) / 60 \rfloor) \quad \text{if Punch Time} > \text{Grace Limit}$$
   - If punch occurs beyond grace limit: Status set to `Late`.
   - If punch occurs on or before grace limit: Status set to `Present`.
5. **Punch Logging**: Records an immutable audit row in `employee_attendance_punches` (`Check_In`) with timestamp, source, IP address, and coordinates.

### 3.2 Check-Out Process
1. **Verification**: Locates today's active check-in record. Rejects checkout if no check-in exists.
2. **Duration Calculation**:
   $$\text{Elapsed Minutes} = \lfloor (\text{Check-Out Time} - \text{Check-In Time}) / 60 \rfloor$$
   $$\text{Total Working Minutes} = \max(0, \text{Elapsed Minutes} - \text{Shift Break Minutes})$$
3. **Overnight Shift Handling**: Supports shifts that cross midnight (`is_overnight = 1`). Compares departure against the scheduled end time on calendar day $D+1$.
4. **Early Departure Detection**:
   $$\text{Early Threshold} = \text{Shift End Time} - \text{Grace Period Minutes}$$
   - If checkout occurs before the threshold, records `early_departure_minutes` and flags attendance as `Early_Departure`.
5. **Punch Logging**: Emits immutable `Check_Out` punch in `employee_attendance_punches`.

---

## 4. Attendance Status Codes
- `Present`: Employee completed shift on time within allowed grace parameters.
- `Late`: Employee checked in after the shift start time and grace limit.
- `Early_Departure`: Employee left before the shift end time minus grace threshold.
- `Half_Day`: Authorized partial shift duty or half-day leave combination.
- `On_Leave`: Approved institutional leave granted through `employee_leave_applications`.
- `Weekly_Off`: Designated weekly rest day per the active work calendar or roster.
- `Holiday`: Declared national, regional, or institutional holiday.
- `Work_From_Home`: Pre-authorized remote duty assignment.
- `On_Duty`: Authorized off-site duty, tournament escort, or procurement escort.
- `Missed_Punch`: Incomplete punch cycle (e.g., check-in without check-out).
- `Pending_Verification`: Attendance subject to supervisor or HR audit review.
- `Absent`: Unexcused absence.

---

## 5. Security, RBAC & Audit Trails
- **Granular Permissions**:
  - `workforce.attendance:read`: View registers and individual punch logs.
  - `workforce.attendance:mark`: Record attendance punches or manual registers.
  - `workforce.attendance:regularize`: Submit correction petitions.
  - `workforce.attendance:approve`: Administrative sign-off on attendance corrections.
- **Audit Verification**: All records carry `marked_by_user_id`, `verification_status` (`Auto_Verified`, `Supervisor_Verified`, `HR_Verified`), and immutable hardware event hashes.
