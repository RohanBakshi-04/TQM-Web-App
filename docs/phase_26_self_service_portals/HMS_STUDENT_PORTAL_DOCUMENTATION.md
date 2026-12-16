# HMS Student Self-Service Portal Documentation
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Hostel Management System (HMS) Enterprise Edition v2.4.0**

---

## 1. Executive Summary & Purpose
The **Student Self-Service Portal** empowers enrolled residents across institutional campuses to independently manage, track, and interact with all hostel amenities and residential services in a unified, accessible, and secure digital environment. Designed with strict student-level data isolation, it ensures students only view and act upon their permitted personal records while providing real-time integration with accommodation, attendance, fee billing, mess menus, laundry QR tracking, transport fleet allocations, maintenance work orders, grievance proceedings, clinic visits, and digital certificates.

---

## 2. Core Functional Capabilities

### 2.1 Real-Time Student Dashboard
- **Profile & Enrollment Telemetry**: Enrolment ID, programme, branch, academic year, semester, contact information, emergency contacts, and active status.
- **Room & Bed Allocation**: Hostel name, building block, floor number, room number, bed identifier, room facilities, and current active roommates.
- **Attendance Roll-Call Overview**: Real-time summary showing total marking sessions, present count, absent count, approved leave days, and overall attendance percentage ($>75\%$ compliance threshold).
- **Financial Status & Ledger**: Active invoices, total billed amount, paid amounts, and outstanding dues calculated with exact integer paise precision.
- **Daily Mess & Dining Schedules**: Weekly rolling menu, meal types (Breakfast, Lunch, Snacks, Dinner), dietary descriptions, and meal service time windows.
- **Laundry Order & QR Tracking**: Real-time tracking of active laundry bags, item counts, intake timestamps, estimated delivery dates, and scannable QR tokens.
- **Transport Route & Boarding Passes**: Assigned transport service, route code, designated pickup stop, and digital bus boarding pass.
- **Maintenance & Housekeeping Tickets**: Open infrastructure defects, cleaning requests, severity level, assigned technician department, and resolution updates.
- **Institutional Circulars & Deadlines**: Priority announcements, fee payment deadlines, holiday hostel circulars, and event notifications.

---

### 2.2 Profile Self-Service & Controlled Update Requests
To prevent unauthorized alterations to institutional academic records while granting autonomy over personal contact info:
- **Directly Editable Fields**: None directly overwrite the database without verification.
- **Permitted Request Fields**:
  - `phone`: Student mobile number
  - `current_address`, `permanent_address`: Residential address details
  - `city`, `state`, `postal_code`: Geographical postal details
  - `blood_group`: Medical blood group
  - `emergency_contact_name`, `emergency_contact_phone`: Emergency point of contact
  - `guardian_phone`, `guardian_email`: Parent contact details
- **Restricted Fields (Strictly Prohibited from Student Mutation)**:
  - `student_id`, `enrollment_no`, `branch`, `academic_year`, `semester`, `admission_date`, `status`, `room_allocation`, `fee_balance`. Any attempt triggers schema validation errors (HTTP 422).
- **Verification Workflow**:
  1. Student submits update request specifying target field, new value, justification reason, and optional supporting document URL.
  2. Request enters `Pending` state in `portal_student_profile_update_requests`.
  3. Authorized hostel administrators review and verify supporting proofs.
  4. On approval, the system atomically updates the master `students` record, logs the transaction in `portal_access_logs`, and marks the request `Approved`.

---

### 2.3 Attendance Self-Service & Dispute Resolution
- **Daily & Session-wise Attendance**: Complete historical log of morning, evening, and curfew roll-calls.
- **Correction / Dispute Filing**: When an attendance session is incorrectly recorded (e.g., student was marked absent while on approved clinic bed rest or official university duty):
  - Student files dispute referencing `attendance_date`, `recorded_status`, `claimed_status` (`Present`, `On_Leave`, `Official_Duty`, `Medical_Leave`), reason, and document proof.
  - Dispute enters `portal_student_attendance_disputes`.
  - Chief Warden / Assistant Warden inspects supporting evidence and approves or rejects with formal remarks.
  - On approval, the underlying `attendance` record is automatically corrected.

---

### 2.4 Room Change & Facility Service Requests
- Integrated with `portal_student_service_requests`:
  - Categories: `Room_Change`, `Mess_Feedback`, `Bonafide_Certificate`, `Fee_Receipt_Copy`, `Hostel_ID_Card`, `Medical_Appointment_Request`, `General_Support`.
  - Room change requisitions detail academic study requirements, medical grounds, or compatibility requests.
  - Requests are routed to Hostel Administration and tracked from `Submitted` $\rightarrow$ `In_Progress` $\rightarrow$ `Resolved`.

---

## 3. UI/UX Architecture & Responsive Layouts
- **Navigation Tabs**: Dashboard, Profile, Room, Attendance, Fees & Ledgers, Mess, Laundry, Transport, Maintenance, Grievances, Documents, Settings.
- **Dark / Light Theme Sync**: Persisted in `portal_student_preferences` (`theme`, `dashboard_layout`, `preferred_language`).
- **Poka-Yoke Safeguards**: Visual confirmation dialogs, non-destructive status indicators, accessibility compliance, and instant feedback toasts.
