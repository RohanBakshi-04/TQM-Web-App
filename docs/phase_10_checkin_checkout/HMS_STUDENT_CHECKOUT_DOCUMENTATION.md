# HMS Student Check-Out & Departure Lifecycle Documentation

## 1. Overview & Objective
The Student Check-Out Management subsystem manages the formal, multi-stage departure of residents from hostel accommodation. It ensures that students vacate rooms orderly, return institutional assets, settle all liabilities, and obtain departmental clearances before bed release.

## 2. Check-Out Lifecycle States
Check-out requests follow a robust 10-state state machine:
1. `Draft`: Initiated by student or clerk; departure details being compiled.
2. `Requested`: Formally submitted for hostel administration review.
3. `Under Review`: Warden / Hostel Administrator reviewing validity and timeline.
4. `Clearance Pending`: Multi-department clearance process initiated across 6 departments.
5. `Inspection Pending`: Departmental clearances completed; awaiting room exit physical inspection.
6. `Ready for Final Approval`: All clearances and exit inspection complete; ready for bed release.
7. `Approved`: Final departure authorized by Chief Warden / Super Admin.
8. `Checked Out`: Final departure executed, bed released back to `Available`, allocation vacated.
9. `Cancelled`: Departure request cancelled by student or administration prior to execution.
10. `Rejected`: Departure request disapproved due to disciplinary or administrative holds.

## 3. Reference Identification
Every departure request is tracked via an authoritative reference number:
`HMS-OUT-YYYYMM-XXXXXX` (e.g., `HMS-OUT-202611-C1D43E`).

## 4. Departure Categories
- `Permanent Hostel Departure`: Final exit from hostel life.
- `Academic Year Completion`: Routine semester end departure.
- `Graduation Departure`: Final year scholar convocation checkout.
- `Student Withdrawal`: Premature withdrawal from institutional course.
- `Institution Transfer`: Inter-university migration departure.
- `Hostel Transfer`: Relocation between independent campus hostels.
- `Administrative Departure`: Disciplinary or operational mandated checkout.

## 5. Non-Destructive Bed Retention Guard
During all preliminary review and clearance states (`Requested`, `Under Review`, `Clearance Pending`, `Inspection Pending`, `Ready for Final Approval`), the student's assigned bed strictly retains its `Occupied` status in `beds`. Bed release only occurs atomically during final checkout execution (`POST /api/v1/clearance/checkouts/{id}/execute`).
