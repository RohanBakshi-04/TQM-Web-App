# Cleaning Schedule & Planning Engine Guide (Module 4.7 - Phase 22)
## Enterprise Hostel Management System (HMS)

---

## 1. Schedule Engine Overview

The Cleaning Schedule Engine automates routine, shift-based, and periodic deep cleaning plans across hostel facilities.

### Key Capabilities:
- **Configurable Recurrence**: `Daily`, `Twice_Daily`, `Weekly`, `Bi_Weekly`, `Monthly`, `Quarterly`, `Custom`.
- **Shift Allocations**: `Morning`, `Afternoon`, `Evening`, `Night`, `Full_Day`.
- **Idempotent Generation**: `POST /api/v1/housekeeping/schedules/{id}/run` or batch runner `POST /api/v1/housekeeping/schedules/run-due`.
- **Anti-Duplicate Invariant**: Automatically checks `cleaning_tasks` for an active task on the same `(schedule_id, scheduled_date, shift)` and skips without creating redundant duplicates.

---

## 2. Recurrence Rules & Next Date Advancement

When a schedule runs (either manually or via the daily cron/scheduler):
1. **Task Creation**: Creates a task with title, location, priority, checklist, and SLA deadline.
2. **Next Date Calculation**:
   - `Daily` / `Twice_Daily`: Current date + 1 day
   - `Weekly`: Current date + 7 days
   - `Bi_Weekly`: Current date + 14 days
   - `Monthly`: Current date + 30 days
   - `Quarterly`: Current date + 90 days
   - `Custom`: Current date + configured interval
3. **Database Update**: Sets `last_run_date = target_date` and `next_run_date = calculated_next_date`.

---

## 3. Schedule Postponement Protocol

Administrators can defer planned cleaning when academic, weather, or operational events require:
- Endpoint: `POST /api/v1/housekeeping/schedules/{id}/postpone`
- Parameters:
  - `new_next_run_date`: Must be strictly in the future (`> today`).
  - `reason`: Mandatory justification string (minimum 5 characters).
- Audit Logging: Generates an immutable entry in `housekeeping_audit_logs`:
  - `event_type`: `Schedule_Postponed`
  - `performed_by`: User ID of supervisor
  - `justification`: Reason provided

---

## 4. Deep Cleaning Planner

For equipment-intensive, structural, or periodic sterilization:
- Managed via `deep_cleaning_plans`.
- Tracks frequency (`Monthly`, `Quarterly`, `Half_Yearly`, `Annual`, `Special`).
- Identifies overdue deep-cleaning activities when `target_date < today` and status is not `Completed` or `Inspected`.
- Requires supervisor completion signoff and QA inspection evidence.
