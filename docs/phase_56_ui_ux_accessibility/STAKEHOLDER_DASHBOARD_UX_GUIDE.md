# Stakeholder Dashboard UX & Interaction Guide
**Course**: BBAT104 Fundamentals of TQM | **Module**: 4.41 / Phase 56  
**Quality Goal**: Q05 - Persona-Specific Context & Zero Decorative/Fictional Metrics  
**Coverage**: All 32 Registered Stakeholder Roles

---

## 1. Dashboard Design Philosophy

The HMS platform serves 32 distinct institutional personas spanning Executive Leadership, Operational Student Life, Resident Beneficiaries, Administrative Support, Facility Maintenance, Food Services, and Security personnel.

To prevent cognitive overload, every dashboard adheres to four core interaction principles:

1. **Role-Specific Primacy**: The most urgent operational tasks (e.g. pending outpasses for Wardens, gate queue for Guards, overdue dues for Accountants) appear at the immediate top of the viewport.
2. **Strict Data Grounding**: No fictional statistics or decorative placeholder numbers are displayed. All KPI values originate directly from operational database records.
3. **Poka-Yoke Error Prevention**: Destructive administrative actions require explicit confirmation dialogs with clear consequences outlined.
4. **Instant Actionability**: Every KPI card links directly to the underlying filtered data grid or modal detail view.

---

## 2. Key Stakeholder Dashboard Walkthroughs

### 2.1 Super Admin (`super_admin`)
- **Primary Mission**: Global governance, system integrity, and institutional oversight.
- **Header KPIs**: Total Enrolled Students (250 active cohort), Total Rooms (166), Bed Occupancy Rate (77.88% - 250/321), Total Operational Modules (46), System Health (100% OK).
- **Core Modules**: System Administration, RBAC Role Management, Audit Logging, Database Integrity Telemetry, CI/CD Deployments.
- **Telemetry**: Live SQLite WAL mode ping latency (`<10ms`).

### 2.2 Hostel Director (`hostel_admin`)
- **Primary Mission**: Strategic hostel capacity, multi-block allocations, and institutional policies.
- **Header KPIs**: Aggregate Bed Occupancy (250/321 beds), Block Utilization Distribution, Maintenance SLA Compliance, Total Fee Collections.
- **Core Workspaces**: Cross-Hostel Allocations, Policy Broadcasts, Fee Structure Governance, Executive KPI Reports.

### 2.3 Chief Warden (`warden`)
- **Primary Mission**: Resident welfare, discipline, nightly curfews, and emergency responsiveness.
- **Header KPIs**: Daily Present Roll-Call Count, Active Outpass Requests, Pending Disciplinary Grievances, Room Vacancy Map.
- **Quick Actions**: One-click Leave/Outpass Approval, Floor Roll-Call Verification, Incident Logging.

### 2.4 Assistant Warden (`assistant_warden`)
- **Primary Mission**: Block-level and floor-level student discipline, curfew checks, and grievance reviews.
- **Header KPIs**: Floor Occupancy, Evening Curfew Headcount, Unresolved Floor Complaints, Gate Pass Approvals.

### 2.5 Hostel Clerk (`hostel_clerk`)
- **Primary Mission**: Front-desk operations, physical registers, document verification, and check-in/out records.
- **Header KPIs**: Daily Check-Ins Scheduled, Pending Document Verifications, No-Dues Clearance Applications.

### 2.6 Admission Officer (`admission_officer`)
- **Primary Mission**: Student admission lifecycle, applicant verification, and initial quota allocation.
- **Header KPIs**: Applications Received, Pending Scrutiny, Approved for Allocation, Bed Quota Availability.

### 2.7 Financial Accountant (`accountant`)
- **Primary Mission**: Fee structures, term billing, bank payment reconciliations, and overdue balances.
- **Header KPIs**: Total Term Invoiced, Total Fee Collected, Outstanding Dues (Paise precision), Pending Payment Receipts.

### 2.8 Security Supervisor (`security_supervisor`)
- **Primary Mission**: Campus perimeter security, guard shifts, visitor gate passes, and perimeter alarms.
- **Header KPIs**: Active Gate Passes, Visitors On-Premises, Student Curfew Violations, Incident Reports.

### 2.9 Security Guard (`security_guard`)
- **Primary Mission**: Real-time gate logging, visitor registration, and outpass scanning.
- **Header KPIs**: Current Visitors In-Hostel, Outpass Scans Completed, Emergency Gate Lock Status.

### 2.10 IT Administrator (`it_admin`)
- **Primary Mission**: Platform infrastructure, background worker leases, API availability, and database backups.
- **Header KPIs**: Database Health (`ok`), Background Job Queue Count, API P95 Latency, Last Automated Backup Timestamp.

---

## 3. Resident & Facility Persona Dashboards

### 3.1 Student Resident (`student`)
- **Primary Mission**: Personal room details, daily attendance, fee ledger, mess menu, and outpasses.
- **UI Focus**: Mobile-first cards, Digital Outpass QR code, one-click Grievance submission, and No-Dues clearance status.

### 3.2 Parent / Guardian (`parent_guardian`)
- **Primary Mission**: Ward welfare visibility, fee payment ledgers, and verified leave communications.
- **UI Focus**: Clean ward attendance summary, direct fee payment receipt download, and warden contact directory.

### 3.3 Mess Manager & Head Chef (`mess_manager`, `head_chef`)
- **Primary Mission**: Meal planning, ration stock levels, weekly dietary menus, and meal swipe verification.
- **UI Focus**: Daily preparation cycles (Breakfast, Lunch, Snacks, Dinner), grocery requisitions, and food waste metrics.

### 3.4 Facility Technicians (Electrician, Plumber, Carpenter, Maintenance Staff)
- **Primary Mission**: Rapid repair work order fulfillment and spare parts inventory.
- **UI Focus**: Work order priority queue (High, Medium, Low), SLA countdown timers, and repair sign-off forms.

---

## 4. Summary Table of All 32 Roles

| Role Code | Display Label | Stakeholder Category | Primary Views |
|---|---|---|---|
| `super_admin` | Super Admin | Executive / Leadership | Global Overview, RBAC, Deployments, Audit |
| `hostel_admin` | Hostel Director | Executive / Leadership | Multi-Hostel Capacity, Budgets, Policies |
| `institutional_admin` | Institutional Admin | Executive / Leadership | University Calendar, Academic Sync |
| `warden` | Chief Warden | Operational / Student Life | Welfare, Curfews, Allocations, Discipline |
| `assistant_warden` | Assistant Warden | Operational / Student Life | Block Roll-Call, Curfew Triage, Outpass |
| `hostel_clerk` | Hostel Clerk | Administrative / Support | Front Desk, Registers, Documents, Clearance |
| `admission_officer` | Admission Officer | Administrative / Support | Applications, Screening, Quota Intake |
| `hostel_allotment_officer` | Room Allotment Officer | Operational / Student Life | Poka-Yoke Room & Bed Allocation |
| `accountant` | Accountant | Administrative / Support | Fee Invoices, Collections, Refunds, Ledgers |
| `cashier` | Financial Cashier | Administrative / Support | Counter Cash Receipts, Instant Reconciliations |
| `auditor` | TQM Auditor | Technical & Compliance | Quality SLA Telemetry (<10ms), Audit Trail |
| `security_supervisor` | Security Supervisor | Security & Gate | Shift Rosters, Perimeter, Escalations |
| `security_guard` | Security Guard | Security & Gate | Gate Scanner, Visitor Log, Student Pass |
| `cctv_operator` | Surveillance Operator | Security & Gate | Camera Matrix, Perimeter Sensors, Alarms |
| `mess_manager` | Mess Manager | Operational / Student Life | Meal Menus, Dining Attendance, Rations |
| `head_chef` | Head Chef | Operational / Food Service | Kitchen Operations, Daily Prep, Quality |
| `maintenance_manager` | Maintenance Manager | Operational / Facility | Work Order Triage, Dispatch, SLAs |
| `maintenance_staff` | Maintenance Staff | Operational / Facility | Facility Repair Orders, Parts Stock |
| `electrician` | Electrician | Operational / Facility | Electrical Repairs, Power Systems |
| `plumber` | Plumber | Operational / Facility | Water Supply, Drainage, Plumbing Lines |
| `carpenter` | Carpenter | Operational / Facility | Furniture, Doors, Window Locks, Fixtures |
| `housekeeping_staff` | Housekeeping Staff | Operational / Facility | Cleanliness Inspections, Waste Roster |
| `laundry_staff` | Laundry Staff | Operational / Facility | Linen Washing, Student Laundry Intake |
| `medical_officer` | Medical Officer | Student Welfare / Health | Infirmary Clinic, First-Aid, Health Records |
| `it_admin` | IT Administrator | Technical & Compliance | System Telemetry, Backups, Worker Leases |
| `inventory_manager` | Inventory Manager | Operational / Asset | Central Storekeeping, Bin Cards, Stock |
| `procurement_manager` | Procurement Manager | Operational / Asset | Purchase Orders, Vendor Contracts, RFQs |
| `student` | Student Resident | Resident & Beneficiary | Personal Room, Attendance, Outpass, Fees |
| `parent_guardian` | Parent / Guardian | Resident & Beneficiary | Ward Attendance, Dues, Leave Tracking |
| `transport_supervisor` | Transport Supervisor | Operational / Logistics | Campus Bus Routes, Driver Rosters, Fleet |
| `sports_coordinator` | Sports Coordinator | Student Welfare / Recreation | Gyms, Athletic Courts, Equipment Loans |
| `grievance_officer` | Grievance Officer | Student Welfare / Protection | Anti-Ragging Helpline, Dispute Mediation |
