# HMS 32-Stakeholder Role & Permission Matrix

**Document ID:** HMS-SEC-DOC-04B  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Enterprise Operational Governance  
**Status:** Approved & Verified  

---

## 1. Executive Summary
The HMS Enterprise Edition categorizes all institutional users into **32 formal stakeholder roles**. Each role is associated with a distinct operational domain, strict permission envelope, and zero-trust boundary.

Total Stakeholder Roles: **32**  
Total Registered Granular Permissions: **274**  
Active User Accounts: **1,741** (789 Active Operational Accounts)  

---

## 2. Complete 32 Stakeholder Role Registry

| ID | Code | Role Name | Stakeholder Category | Granted Permissions | Description |
|---|---|---|---|---|---|
| 1 | `SUPER_ADMIN` | **super_admin** | Executive / Leadership | 264 | Global system administrator with unrestricted control |
| 2 | `HOSTEL_DIRECTOR` | **hostel_admin** | Executive / Leadership | 84 | Hostel Director overseeing multi-hostel operations, policy, and allocations |
| 3 | `CHIEF_WARDEN` | **warden** | Operational / Student Life | 70 | Chief Warden managing student welfare, discipline, hostel operations, and approvals |
| 4 | `ASSISTANT_WARDEN` | **assistant_warden** | Operational / Student Life | 44 | Assistant Warden managing block/floor discipline, evening curfews, and daily logistics |
| 5 | `STUDENT` | **student** | Resident & Beneficiary | 23 | Hostel resident accessing personal room, fee, attendance, and grievance details |
| 6 | `ACCOUNTANT` | **accountant** | Administrative / Support | 18 | Financial Accountant managing fee structures, invoicing, payment verification, and refunds |
| 7 | `MESS_MANAGER` | **mess_manager** | Operational / Student Life | 14 | Mess manager handling meal planning, subscriptions, and dining hall attendance |
| 8 | `MAINTENANCE_STAFF` | **maintenance_staff** | Operational / Student Life | 14 | Facility technician executing repairs and work order updates |
| 9 | `SECURITY_GUARD` | **security_guard** | Security & Gate | 14 | Campus Security Officer executing gate access control, visitor passes, and outpass verification |
| 10 | `ADMISSION_OFFICER` | **admission_officer** | Administrative / Support | 16 | Admission Officer handling student applications, document verification, and hostel onboarding |
| 11 | `PARENT_GUARDIAN` | **parent_guardian** | Resident & Beneficiary | 12 | Parent or guardian accessing authorized data of linked wards |
| 12 | `AUDITOR` | **auditor** | Technical & Compliance | 27 | TQM compliance officer with read-only audit and latency telemetry access |
| 17 | `HOSTEL_CLERK` | **hostel_clerk** | Administrative / Support | 21 | Hostel Clerk managing office records, document verification, certificates, and check-in/out registers |
| 20 | `SECURITY_SUPERVISOR` | **security_supervisor** | Security & Gate | 19 | Security Supervisor managing gate logs, guard shift rosters, incident escalations, and perimeter safety |
| 22 | `IT_ADMIN` | **it_admin** | Technical & Compliance | 20 | IT Administrator overseeing system health, database backups, audit telemetry, and job leases |
| 44 | `INSTITUTIONAL_ADMIN` | **institutional_admin** | Executive / Leadership | 45 | Institutional Administrator coordinating university registry and student welfare |
| 45 | `HOSTEL_ALLOTMENT_OFFICER` | **hostel_allotment_officer** | Administrative / Support | 16 | Hostel Allotment Officer managing room and bed allocations |
| 46 | `CASHIER` | **cashier** | Administrative / Support | 8 | Financial Cashier handling fee collection counter, receipts, and cash journals |
| 47 | `CCTV_OPERATOR` | **cctv_operator** | Security & Gate | 9 | Surveillance Officer monitoring CCTV feeds and emergency alarms |
| 48 | `HEAD_CHEF` | **head_chef** | Operational / Food Service | 10 | Head Chef overseeing kitchen operations, meal preparation, and food quality |
| 49 | `MAINTENANCE_MANAGER` | **maintenance_manager** | Operational / Facility | 14 | Maintenance Manager managing facility work orders and SLAs |
| 50 | `ELECTRICIAN` | **electrician** | Operational / Facility | 10 | Maintenance Electrician executing electrical repairs and power systems |
| 51 | `PLUMBER` | **plumber** | Operational / Facility | 10 | Maintenance Plumber executing water and drainage work orders |
| 52 | `CARPENTER` | **carpenter** | Operational / Facility | 10 | Maintenance Carpenter executing furniture and wooden fixture repairs |
| 53 | `HOUSEKEEPING_STAFF` | **housekeeping_staff** | Operational / Facility | 8 | Housekeeping Staff maintaining hostel cleanliness and sanitation |
| 54 | `LAUNDRY_STAFF` | **laundry_staff** | Operational / Facility | 6 | Laundry Staff managing linen and student laundry intake and washing |
| 55 | `MEDICAL_OFFICER` | **medical_officer** | Student Welfare / Health | 9 | Hostel Medical Officer providing health consultations and first aid |
| 56 | `INVENTORY_MANAGER` | **inventory_manager** | Operational / Asset | 8 | Inventory and Asset Manager tracking hostel property and consumables |
| 57 | `PROCUREMENT_MANAGER` | **procurement_manager** | Operational / Asset | 6 | Procurement Manager coordinating vendor contracts and requisitions |
| 58 | `TRANSPORT_SUPERVISOR` | **transport_supervisor** | Operational / Logistics | 6 | Transport Supervisor managing campus shuttle and bus routes |
| 59 | `SPORTS_COORDINATOR` | **sports_coordinator** | Student Welfare / Recreation | 6 | Sports and Recreation Coordinator managing gyms and athletic facilities |
| 60 | `GRIEVANCE_OFFICER` | **grievance_officer** | Student Welfare / Protection | 16 | Student Grievance and Anti-Ragging Officer handling complaints and safety |

---

## 3. Tiered Role Hierarchy & Privilege Levels

### Tier 1: System & Institutional Governance
- **Super Administrator (`super_admin`)**: Unrestricted configuration, PAM break-glass, security audits, database maintenance.
- **Institutional Admin (`institutional_admin`)**: Academic oversight, cross-campus facility management, institutional policies.
- **IT Administrator (`it_admin`)**: Network infrastructure, system health, credential security, integrations.
- **Auditor (`auditor`)**: Read-only independent verification across finance, inventory, attendance, and compliance ledgers.

### Tier 2: Hostel Residential Administration
- **Hostel Administrator / Director (`hostel_admin`)**: Full hostel facility governance, building operations, cross-block management.
- **Chief Warden (`warden`)**: Residential discipline, leave authorization, room allocations, statutory inquiries.
- **Assistant Warden (`assistant_warden`)**: Daily roll-call attendance, floor inspections, initial incident reports.
- **Hostel Allotment Officer (`hostel_allotment_officer`)**: Bed allocation engine, room transfers, clearance validation.
- **Hostel Clerk (`hostel_clerk`)**: Office record keeping, student certificates, dispatch registers.

### Tier 3: Financial & Commercial Operations
- **Accountant (`accountant`)**: Fee structure creation, challan processing, discount approvals, ledger reconciliation.
- **Cashier (`cashier`)**: Daily receipt collection, spot payments, cash register balancing (Strictly prevented from adjusting fees).

### Tier 4: Food, Dining & Consumables
- **Mess Manager (`mess_manager`)**: Meal planning, monthly dining subscriptions, food vendor management.
- **Head Chef (`head_chef`)**: Daily kitchen operations, meal preparation logs, kitchen pantry requests.

### Tier 5: Technical Services & Facility Maintenance
- **Maintenance Manager (`maintenance_manager`)**: Work order triage, preventive maintenance schedules, SLA escalation.
- **Maintenance Staff (`maintenance_staff`)**: General utility repairs and equipment handling.
- **Plumber (`plumber`)**: Specialized plumbing fixtures, drainage, sanitary pipelines (Poka-Yoke Trade Restricted).
- **Electrician (`electrician`)**: Power distribution, DG set maintenance, appliance repairs (Poka-Yoke Trade Restricted).
- **Carpenter (`carpenter`)**: Furniture fabrication, lock repair, woodwork (Poka-Yoke Trade Restricted).
- **Housekeeping Staff (`housekeeping_staff`)**: Floor sanitation, waste disposal, cleaning supplies.
- **Laundry Staff (`laundry_staff`)**: Resident linen and laundry token management.

### Tier 6: Campus Safety & Security
- **Security Supervisor (`security_supervisor`)**: Guard rostering, gate pass approvals, perimeter audits.
- **Security Guard (`security_guard`)**: Real-time biometric entry/exit logging, visitor check-in, night curfew checks.
- **CCTV Operator (`cctv_operator`)**: Video surveillance monitoring, security footage access logs.

### Tier 7: Student Welfare & Support Services
- **Medical Officer (`medical_officer`)**: Clinic consultations, medical triage, prescription management, emergency escalation.
- **Grievance Officer (`grievance_officer`)**: Statutory anti-ragging complaints, witness statements, ATR proceedings.
- **Sports Coordinator (`sports_coordinator`)**: Sports inventory, court booking, intramural tournament logistics.
- **Transport Supervisor (`transport_supervisor`)**: Campus shuttle fleets, vehicle dispatch, driver schedules.
- **Inventory Manager (`inventory_manager`)**: Warehouse stock reconciliation, material inward/outward registers.
- **Procurement Manager (`procurement_manager`)**: Vendor quotations, purchase orders, material inspection.
- **Admission Officer (`admission_officer`)**: Applicant onboarding, document verification, quota validation.

### Tier 8: Primary Stakeholders & Beneficiaries
- **Student (`student`)**: Personal profile, room details, outpass requests, fee receipts, grievance submissions.
- **Parent / Guardian (`parent_guardian`)**: Ward attendance tracking, fee payment gateway, leave counter-approvals.
