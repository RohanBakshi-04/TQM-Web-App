# HMS Shift Scheduling & Duty Roster Management Guide

## 1. Shift Configuration Architecture (`employee_shifts`)
The shift engine supports institutional, rotational, and residential duty hours across multiple campus facilities.

### 1.1 Shift Classifications
1. **General Day Shift (`SHF-GEN`)**: Standard administrative hours (09:00 to 17:00), 60-minute lunch break, 15-minute grace period, 8.0 expected working hours.
2. **Morning Residential Shift (`SHF-MORN`)**: Early hostel operations and dining hall supervision (06:00 to 14:00), 45-minute break, 8.0 expected hours.
3. **Evening Operations Shift (`SHF-EVE`)**: Curfew roll-calls, study hour monitoring, and library oversight (14:00 to 22:00), 45-minute break.
4. **Night Security & Warden Shift (`SHF-NIGHT`)**: Overnight residential pastoral care and campus perimeter security (22:00 to 06:00), `is_overnight = 1`, 60-minute break.
5. **Rotational & Split Shifts**: Multi-interval duty allocations for medical attendants and kitchen teams.

### 1.2 Overnight Shift Logic
When a shift is flagged with `is_overnight = 1`, the calculation engine evaluates check-in on calendar day $D$ and expects departure on calendar day $D+1$. Working duration spans the midnight boundary without truncating or generating negative durations.

---

## 2. Duty Roster Management (`employee_duty_rosters`)

### 2.1 Roster Creation & Life Cycle
- **Life Cycle States**: `Draft` $\rightarrow$ `Published` $\rightarrow$ `Archived`.
- **Roster Attributes**: Standard reference (`HMS-RST-YYYYMM-XXXXXX`), date range (`period_start` to `period_end`), scope (Department, Campus, Hostel), version number, and publisher sign-off.
- **Roster Assignments (`employee_roster_assignments`)**:
  - `employee_id`: Staff member assigned.
  - `shift_id`: Operating shift parameters.
  - `duty_date`: Calendar date of duty.
  - `hostel_id`: Primary physical facility.
  - `assigned_role`: Specific operational duty (e.g., Hostel Warden, Assistant Warden, Security Supervisor, Gate Guard, Housekeeping Lead).
  - `is_weekly_off`: Flag indicating weekly rest day.
  - `is_holiday_duty`: Flag indicating national or institutional holiday assignment.

### 2.2 Conflict & Shortage Detection Engine
When `/api/v1/workforce/rosters/{id}/conflicts` is invoked:
1. **Double-Booking Detection**: Queries for any employee with more than one duty assignment on the same calendar day.
2. **Staffing Shortage Analysis**: Compares active roster assignments against `workforce_staffing_requirements` for that facility and shift.
   - Example: If Sarojini Naidu Girls Hostel requires 2 Night Security Guards and only 1 is assigned, the engine outputs an alert:
     `"Shortage on 2026-11-20: 1 assigned vs 2 required."`

---

## 3. Shift Swap Workflow (`employee_shift_swap_requests`)

### 3.1 Exchange Mechanics
Staff members may request duty swaps with qualified peers:
1. **Submission**: Requesting employee submits request specifying proposed peer, source assignment ID, target assignment ID, and operational reason.
2. **Peer Review**: Peer accepts or declines via self-service.
3. **Supervisor / Manager Approval**: Chief Warden or Department Head verifies that the swap does not cause rest-period violations or double-bookings.
4. **Atomic Assignment Execution**:
   - The engine atomically swaps the `employee_id` on both `employee_roster_assignments` rows within a single transaction.
   - Historical swap records are updated to `Executed` with reviewer remarks, ensuring an auditable change history without deleting historical rosters.
