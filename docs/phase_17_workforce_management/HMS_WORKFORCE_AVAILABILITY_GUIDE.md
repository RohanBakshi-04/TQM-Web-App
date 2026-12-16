# HMS Workforce Availability & Scheduling Guide

## 1. Real-Time Availability Intelligence
The workforce availability engine (`/api/v1/workforce/availability`) computes operational coverage dynamically across the institution, campuses, and individual hostel buildings:

- **Active Headcount**: Total active employees within the requested operational scope.
- **On-Duty & Present Count**: Employees currently checked in on shift or performing approved official off-site duty.
- **On-Leave Count**: Employees with approved leave spanning the requested date.
- **Absent Count**: Scheduled staff with missing punches or unexcused absence.
- **Shift Distribution**: Headcount breakdown per operational shift (`Morning`, `General`, `Evening`, `Night`).

---

## 2. Staffing Requirements & Gap Analysis (`workforce_staffing_requirements`)
To guarantee student welfare and safety in residential buildings, institutions establish minimum staffing rules:
- **Parameters**: `hostel_id`, `department_id`, `shift_id`, `role_name`, `min_staff_count`, `target_staff_count`.
- **Automated Validation**: During roster compilation and live daily tracking, the system checks whether assigned headcount meets `min_staff_count`.
- **Shortage Warnings**: Alerts are emitted when night warden or perimeter security coverage falls below mandatory minimums.

---

## 3. Role-Based Dashboards & Workspaces

### 3.1 Employee Self-Service (ESS) Portal (`/api/v1/workforce/ess/{employee_id}`)
- Today's assigned shift details (start/end times, location).
- Real-time check-in and check-out status with elapsed working duration.
- Leave balances per entitlement category (`CL`, `SL`, `EL`, `EML`).
- Pending leave and regularization requests count.
- 7-day upcoming roster schedule.

### 3.2 Department Manager & Warden Workspace
- Facility attendance roll-call summary.
- Today's duty coverage across floor wardens and maintenance technicians.
- One-click review of pending shift swaps, leaves, and overtime authorizations.

### 3.3 HR & Executive Leadership Dashboard
- Institution-wide workforce utilization rates.
- Absence trends and late arrival heatmaps.
- Approved overtime expenditure forecasting.
