# HMS Granular Permission Catalog

**Document ID:** HMS-SEC-DOC-04C  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Enterprise Technical Reference  
**Status:** Approved & Verified  

---

## 1. Overview & Classification Schema
Every atomic action across the HMS backend is bound to an explicit permission identifier formatted as `<module>:<action>` or `<module>.<entity>.<action>`.

Permissions are categorized into two sensitivity tiers:
1. **Standard Permissions**: Operational activities accessible to designated operational staff based on role assignment.
2. **Sensitive Permissions**: Privileged actions accessing confidential resident data (medical records, anti-ragging testimony, raw financial reconciliations, break-glass PAM sessions).

Total Functional Modules: **43**  
Total Granular Permissions: **274**  

---

## 2. Module-by-Module Permission Catalog

### Module: `ADMISSIONS` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `admissions.application.approve` | `admissions.application.approve` | Restricted | Authorize hostel registration for applicant |
| `admissions.application.read` | `admissions.application.read` | Internal | Review admission requests and academic credentials |
| `admissions.application.reject` | `admissions.application.reject` | Restricted | Decline admission application with formal reason |
| `admissions:approve` | `admissions:approve` | Restricted | Approve student admission requests |
| `admissions:read` | `admissions:read` | Internal | Review incoming student admission requests |
| `admissions:reject` | `admissions:reject` | Restricted | Reject student admission requests |

### Module: `ALLOCATIONS` (10 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `allocation:create` | `allocation:create` | Restricted | Allocate beds to students |
| `allocation:delete` | `allocation:delete` | Critical | Vacate and terminate room allocations |
| `allocation:export` | `allocation:export` | Restricted | Export bed occupancy data |
| `allocation:read` | `allocation:read` | Internal | View bed allocation records |
| `allocation:update` | `allocation:update` | Restricted | Transfer and update room allocations |
| `allocations.bed.create` | `allocations.bed.create` | Restricted | Execute atomic Poka-Yoke bed allocation |
| `allocations.bed.delete` | `allocations.bed.delete` | Critical | Process student checkout and release occupied bed |
| `allocations.bed.export` | `allocations.bed.export` | Restricted | Export bed allocation logs and occupancy reports |
| `allocations.bed.read` | `allocations.bed.read` | Internal | Inspect bed occupancy status and room rosters |
| `allocations.bed.update` | `allocations.bed.update` | Restricted | Perform verified bed transfers between rooms |

### Module: `ATTENDANCE` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `attendance.record.create` | `attendance.record.create` | Restricted | Record daily floor and curfew attendance logs |
| `attendance.record.export` | `attendance.record.export` | Restricted | Export compliance attendance sheets |
| `attendance.record.read` | `attendance.record.read` | Internal | View attendance rosters and percentage analytics |
| `attendance:create` | `attendance:create` | Restricted | Mark daily resident attendance |
| `attendance:export` | `attendance:export` | Restricted | Export attendance audit data |
| `attendance:read` | `attendance:read` | Internal | View attendance records and registers |

### Module: `AUDIT` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `audit.log.export` | `audit.log.export` | Restricted | Export compliance and security audit logs |
| `audit.log.read` | `audit.log.read` | Internal | Inspect system-wide immutable action audit trails |
| `audit:export` | `audit:export` | Restricted | Export audit trails for regulatory compliance |
| `audit:read` | `audit:read` | Internal | Inspect immutable audit log records |
| `rbac.audit.read` | `rbac.audit.read` | Standard | View authorization decisions and access security audit logs |
| `rbac:audit_read` | `rbac:audit_read` | Standard | View authorization decisions and access security audit logs |

### Module: `BEDS` (1 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `beds:manage` | `beds:manage` | Critical | Manage bed availability, operational states, and maintenance locks |

### Module: `BLOCKS` (1 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `blocks:manage` | `blocks:manage` | Critical | Manage hostel residential and academic blocks |

### Module: `CAMPUSES` (10 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `campuses.facility.create` | `campuses.facility.create` | Restricted | Create new university campus locations |
| `campuses.facility.delete` | `campuses.facility.delete` | Critical | Decommission campus locations |
| `campuses.facility.manage` | `campuses.facility.manage` | Critical | Complete administrative control over campus infrastructure |
| `campuses.facility.read` | `campuses.facility.read` | Internal | View campus details and infrastructure rosters |
| `campuses.facility.update` | `campuses.facility.update` | Restricted | Update campus parameters and administrator assignments |
| `campuses:create` | `campuses:create` | Restricted | Establish new university campus locations |
| `campuses:delete` | `campuses:delete` | Critical | Decommission campus entities |
| `campuses:manage` | `campuses:manage` | Critical | Full administrative governance over campus entities |
| `campuses:read` | `campuses:read` | Internal | Inspect campus details and infrastructure hierarchy |
| `campuses:update` | `campuses:update` | Restricted | Update campus parameters and operational status |

### Module: `CLERK` (3 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `clerk.certificate.issue` | `clerk.certificate.issue` | Internal | Issue hostel residency and bonafide certificates |
| `clerk.document.verify` | `clerk.document.verify` | Internal | Verify original student identity and educational records |
| `clerk.register.manage` | `clerk.register.manage` | Critical | Maintain physical entry/exit desk registers |

### Module: `COMPLAINTS` (8 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `complaints.ticket.create` | `complaints.ticket.create` | Restricted | Submit maintenance or facility complaints |
| `complaints.ticket.delete` | `complaints.ticket.delete` | Critical | Close and archive resolved complaints |
| `complaints.ticket.read` | `complaints.ticket.read` | Internal | Inspect lodged grievances and ticket threads |
| `complaints.ticket.update` | `complaints.ticket.update` | Restricted | Triage, assign, and escalate complaint status |
| `complaints:create` | `complaints:create` | Restricted | Lodge resident complaints |
| `complaints:delete` | `complaints:delete` | Critical | Archive or withdraw complaints |
| `complaints:read` | `complaints:read` | Internal | View complaint tickets |
| `complaints:update` | `complaints:update` | Restricted | Update complaint status and triage |

### Module: `DASHBOARDS` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `dashboards.group.manage` | `dashboards.group.manage` | Critical | Configure consolidated dashboard role mappings |
| `dashboards.group.read` | `dashboards.group.read` | Internal | View assigned dashboard groups and KPI widgets |
| `dashboards:manage` | `dashboards:manage` | Critical | Configure dashboard layouts and widget visibility |
| `dashboards:read` | `dashboards:read` | Internal | Access assigned consolidated dashboard interfaces |

### Module: `DELEGATION` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `delegation.role.create` | `delegation.role.create` | Standard | Create temporary role delegation |
| `delegation.role.read` | `delegation.role.read` | Standard | View active and historical role delegations |
| `delegation.role.revoke` | `delegation.role.revoke` | Standard | Revoke active role delegation |
| `delegation:create` | `delegation:create` | Standard | Create temporary delegation of role authority |
| `delegation:read` | `delegation:read` | Standard | View active and historical role delegations |
| `delegation:revoke` | `delegation:revoke` | Standard | Revoke active delegation before expiry |

### Module: `DEPARTMENT_OPERATIONS` (28 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `department.announcements:manage` | `department.announcements:manage` | Critical | Publish and manage department announcements |
| `department.approvals:action` | `department.approvals:action` | Restricted | Approve, reject, or return approval requests |
| `department.budget:read` | `department.budget:read` | Internal | View departmental operational budget and expenditure |
| `department.documents:manage` | `department.documents:manage` | Critical | Upload, manage, and distribute department SOP documents |
| `department.meetings:manage` | `department.meetings:manage` | Critical | Schedule and record minutes for department meetings |
| `department.reports:read` | `department.reports:read` | Internal | Generate and read department operational reports |
| `department.requests:create` | `department.requests:create` | Restricted | Submit inter-department service desk requests |
| `department.requests:manage` | `department.requests:manage` | Critical | Acknowledge, triage, assign, and resolve requests |
| `department.resources:manage` | `department.resources:manage` | Critical | Track and manage departmental physical resources and equipment |
| `department.sla:manage` | `department.sla:manage` | Critical | Configure SLA targets and escalation matrices |
| `department.tasks:manage` | `department.tasks:manage` | Critical | Create, assign, and manage department tasks |
| `department.tasks:read` | `department.tasks:read` | Internal | View department tasks and assignments |
| `department.tasks:update` | `department.tasks:update` | Restricted | Update status and progress on department tasks |
| `department.workflows:manage` | `department.workflows:manage` | Critical | Configure approval workflows and step requirements |
| `departments.announcements.manage` | `departments.announcements.manage` | Critical | Publish and manage department announcements |
| `departments.approvals.action` | `departments.approvals.action` | Restricted | Approve, reject, or return approval requests |
| `departments.budget.read` | `departments.budget.read` | Internal | View departmental operational budget and expenditure |
| `departments.documents.manage` | `departments.documents.manage` | Critical | Upload, manage, and distribute department SOP documents |
| `departments.meetings.manage` | `departments.meetings.manage` | Critical | Schedule and record minutes for department meetings |
| `departments.reports.read` | `departments.reports.read` | Internal | Generate and read department operational reports |
| `departments.requests.create` | `departments.requests.create` | Restricted | Submit inter-department service desk requests |
| `departments.requests.manage` | `departments.requests.manage` | Critical | Acknowledge, triage, assign, and resolve requests |
| `departments.resources.manage` | `departments.resources.manage` | Critical | Track and manage departmental physical resources and equipment |
| `departments.sla.manage` | `departments.sla.manage` | Critical | Configure SLA targets and escalation matrices |
| `departments.tasks.manage` | `departments.tasks.manage` | Critical | Create, assign, and manage department tasks |
| `departments.tasks.read` | `departments.tasks.read` | Internal | View department tasks and assignments |
| `departments.tasks.update` | `departments.tasks.update` | Restricted | Update status and progress on department tasks |
| `departments.workflows.manage` | `departments.workflows.manage` | Critical | Configure approval workflows and step requirements |

### Module: `DEPARTMENTS` (21 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `departments.analytics.read` | `departments.analytics.read` | Internal | Read departmental operational analytics |
| `departments.analytics:read` | `departments.analytics:read` | Internal | Inspect departmental operational performance metrics and headcount |
| `departments.leadership.manage` | `departments.leadership.manage` | Critical | Appoint and manage leadership history |
| `departments.leadership:manage` | `departments.leadership:manage` | Critical | Manage departmental leadership appointments and succession |
| `departments.registry.create` | `departments.registry.create` | Restricted | Create department registry records |
| `departments.registry.delete` | `departments.registry.delete` | Critical | Decommission department registry records |
| `departments.registry.read` | `departments.registry.read` | Internal | Inspect department registry details |
| `departments.registry.update` | `departments.registry.update` | Restricted | Update department registry records |
| `departments.responsibilities.manage` | `departments.responsibilities.manage` | Critical | Manage departmental responsibilities matrix |
| `departments.responsibilities:manage` | `departments.responsibilities:manage` | Critical | Define and assign departmental operational responsibilities |
| `departments.staff.assign` | `departments.staff.assign` | Restricted | Manage employee departmental assignments |
| `departments.staff:assign` | `departments.staff:assign` | Restricted | Manage staff departmental assignments and transfers |
| `departments.status.update` | `departments.status.update` | Restricted | Transition departmental operational status |
| `departments.status:update` | `departments.status:update` | Restricted | Transition department operational status |
| `departments.structure.manage` | `departments.structure.manage` | Critical | Configure departmental assignments |
| `departments.structure.read` | `departments.structure.read` | Internal | View department hierarchy and members |
| `departments:create` | `departments:create` | Restricted | Establish new department entities |
| `departments:delete` | `departments:delete` | Critical | Decommission or archive department entities |
| `departments:manage` | `departments:manage` | Critical | Create, update, or reorganize departments |
| `departments:read` | `departments:read` | Internal | View department structures and staff allocations |
| `departments:update` | `departments:update` | Restricted | Update department profiles, configurations and leadership |

### Module: `DISCIPLINE` (5 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `discipline:action` | `discipline:action` | Internal | Issue disciplinary actions and sanctions |
| `discipline:appeal` | `discipline:appeal` | Internal | Submit disciplinary appeal |
| `discipline:appeal_decision` | `discipline:appeal_decision` | Internal | Decide on disciplinary appeal |
| `discipline:create` | `discipline:create` | Internal | Report disciplinary incident |
| `discipline:read` | `discipline:read` | Internal | Read disciplinary incidents and actions |

### Module: `FINANCE` (11 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `finance.invoice.create` | `finance.invoice.create` | Restricted | Issue student semester fee invoices |
| `finance.invoice.read` | `finance.invoice.read` | Internal | Inspect billing ledgers and outstanding balances |
| `finance.payment.update` | `finance.payment.update` | Restricted | Record fee collection and reconcile transactions |
| `finance.refund.approve` | `finance.refund.approve` | Restricted | Approve caution deposit refunds and fee credits |
| `finance.report.export` | `finance.report.export` | Restricted | Export revenue, cash receipt, and fee audit sheets |
| `finance:approve` | `finance:approve` | Restricted | Authorize fee refunds and waivers |
| `finance:create` | `finance:create` | Restricted | Generate invoices and fee structures |
| `finance:export` | `finance:export` | Restricted | Export financial balance ledgers |
| `finance:read` | `finance:read` | Internal | View invoices and payment receipts |
| `finance:update` | `finance:update` | Restricted | Record payments and fee updates |
| `sensitive:finance_audit` | `sensitive:finance_audit` | Sensitive | Audit raw financial ledgers and sensitive refund transactions |

### Module: `FLOORS` (1 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `floors:manage` | `floors:manage` | Critical | Manage building floor configurations |

### Module: `GRIEVANCES` (5 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `grievances.incident.read` | `grievances.incident.read` | Internal | Review confidential student protection complaints |
| `grievances.incident.resolve` | `grievances.incident.resolve` | Internal | Formalize disciplinary actions and protection orders |
| `grievances:read` | `grievances:read` | Internal | Review submitted student grievances and incident reports |
| `grievances:resolve` | `grievances:resolve` | Internal | Record official disciplinary resolutions and anti-ragging closures |
| `sensitive:grievance_read` | `sensitive:grievance_read` | Sensitive | Access confidential anti-ragging and witness records |

### Module: `HOSTELS` (10 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `hostel:create` | `hostel:create` | Restricted | Create new hostel blocks and facilities |
| `hostel:delete` | `hostel:delete` | Critical | Decommission hostel blocks |
| `hostel:manage` | `hostel:manage` | Critical | Comprehensive hostel administration |
| `hostel:read` | `hostel:read` | Internal | View hostel facility details |
| `hostel:update` | `hostel:update` | Restricted | Update hostel attributes and capacities |
| `hostels.facility.create` | `hostels.facility.create` | Restricted | Create new hostel buildings and blocks |
| `hostels.facility.delete` | `hostels.facility.delete` | Critical | Decommission hostel blocks and structures |
| `hostels.facility.manage` | `hostels.facility.manage` | Critical | Full authority over hostel facility entities |
| `hostels.facility.read` | `hostels.facility.read` | Internal | Inspect hostel facility capacities and layouts |
| `hostels.facility.update` | `hostels.facility.update` | Restricted | Update hostel facility parameters and status |

### Module: `HOUSEKEEPING` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `housekeeping.task.complete` | `housekeeping.task.complete` | Internal | Complete assigned room and corridor cleaning tasks |
| `housekeeping.task.read` | `housekeeping.task.read` | Internal | Inspect floor sanitation inspection logs |
| `housekeeping:complete` | `housekeeping:complete` | Internal | Mark cleaning tasks and sanitation inspections completed |
| `housekeeping:read` | `housekeeping:read` | Internal | View housekeeping rosters and cleaning inspection logs |

### Module: `INFRASTRUCTURE` (9 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `infrastructure.capacity.manage` | `infrastructure.capacity.manage` | Critical | Adjust physical room capacities and operational thresholds |
| `infrastructure.capacity.read` | `infrastructure.capacity.read` | Internal | Inspect capacity, occupancy, and availability analytics |
| `infrastructure.data.export` | `infrastructure.data.export` | Restricted | Export verified infrastructure datasets |
| `infrastructure.data.import` | `infrastructure.data.import` | Internal | Bulk import infrastructure records with rollback |
| `infrastructure.hierarchy.read` | `infrastructure.hierarchy.read` | Internal | View multi-tier hierarchical infrastructure tree |
| `infrastructure:export` | `infrastructure:export` | Restricted | Export campus and hostel infrastructure inventories |
| `infrastructure:import` | `infrastructure:import` | Internal | Execute bulk CSV/JSON infrastructure imports |
| `infrastructure:manage` | `infrastructure:manage` | Critical | Comprehensive infrastructure management across all facilities |
| `infrastructure:read` | `infrastructure:read` | Internal | Explore complete multi-tier infrastructure hierarchy |

### Module: `INSTITUTION` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `institution:manage` | `institution:manage` | Critical | Full administrative control over institutional governance |
| `institution:read` | `institution:read` | Internal | View university institutional profile and configurations |
| `institution:update` | `institution:update` | Restricted | Modify university institutional profile and settings |
| `institutions.config.update` | `institutions.config.update` | Restricted | Configure institutional timezone, currency, and academic calendar |
| `institutions.profile.read` | `institutions.profile.read` | Internal | View detailed institutional profile and legal metadata |
| `institutions.profile.update` | `institutions.profile.update` | Restricted | Update institutional contact, address, and branding |

### Module: `INVENTORY` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `inventory.item.create` | `inventory.item.create` | Restricted | Register new facility inventory SKUs |
| `inventory.item.read` | `inventory.item.read` | Internal | Check consumable stock levels and bin locations |
| `inventory.item.update` | `inventory.item.update` | Restricted | Record inbound shipments and usage deductions |
| `inventory:create` | `inventory:create` | Restricted | Add inventory items and stock batches |
| `inventory:read` | `inventory:read` | Internal | View stock levels and items |
| `inventory:update` | `inventory:update` | Restricted | Record stock consumption and adjustments |

### Module: `KITCHEN` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `kitchen.ration.manage` | `kitchen.ration.manage` | Critical | Approve grocery requisitions and manage preparation lines |
| `kitchen.ration.read` | `kitchen.ration.read` | Internal | Inspect kitchen daily ration balances and requirements |
| `kitchen:manage` | `kitchen:manage` | Critical | Manage daily rations, recipes, and culinary preparations |
| `kitchen:read` | `kitchen:read` | Internal | View kitchen preparation schedules and ration stocks |

### Module: `LAUNDRY` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `laundry.batch.process` | `laundry.batch.process` | Internal | Record washing, drying, and return of resident clothes |
| `laundry.batch.read` | `laundry.batch.read` | Internal | Check active student laundry token queues |
| `laundry:process` | `laundry:process` | Internal | Process resident laundry batches and linen deliveries |
| `laundry:read` | `laundry:read` | Internal | View laundry intake registers and washing cycles |

### Module: `LEAVE_REQUESTS` (8 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `leave.request.approve` | `leave.request.approve` | Restricted | Grant authorization for student leave outpass |
| `leave.request.create` | `leave.request.create` | Restricted | Submit student leave or night outpass requests |
| `leave.request.read` | `leave.request.read` | Internal | Inspect pending and historical leave requests |
| `leave.request.reject` | `leave.request.reject` | Restricted | Decline leave requests with audit rationale |
| `leave:approve` | `leave:approve` | Restricted | Approve student leave requests |
| `leave:create` | `leave:create` | Restricted | Submit leave applications |
| `leave:read` | `leave:read` | Internal | View leave applications |
| `leave:reject` | `leave:reject` | Restricted | Reject student leave requests |

### Module: `MAINTENANCE` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `maintenance.order.create` | `maintenance.order.create` | Restricted | Generate facility repair work orders |
| `maintenance.order.read` | `maintenance.order.read` | Internal | View active maintenance queues and trade tasks |
| `maintenance.order.update` | `maintenance.order.update` | Restricted | Update work order progress, parts, and sign-offs |
| `maintenance:create` | `maintenance:create` | Restricted | Create repair work orders |
| `maintenance:read` | `maintenance:read` | Internal | Inspect maintenance orders |
| `maintenance:update` | `maintenance:update` | Restricted | Update task progress and completion |

### Module: `MEDICAL` (5 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `medical.record.prescribe` | `medical.record.prescribe` | Internal | Record infirmary visits and dispense first aid kits |
| `medical.record.read` | `medical.record.read` | Internal | Review student medical histories and emergency alerts |
| `medical:prescribe` | `medical:prescribe` | Internal | Log clinical consultations and medical supplies |
| `medical:read` | `medical:read` | Internal | View resident health records and first aid logs |
| `sensitive:medical_read` | `sensitive:medical_read` | Sensitive | Access confidential resident medical and clinic records |

### Module: `MESS` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `mess.menu.create` | `mess.menu.create` | Restricted | Draft weekly dining hall breakfast, lunch, dinner menus |
| `mess.menu.read` | `mess.menu.read` | Internal | Inspect daily meal plans and dietary notices |
| `mess.menu.update` | `mess.menu.update` | Restricted | Update dining schedules and meal subscription status |
| `mess:create` | `mess:create` | Restricted | Create weekly meal plans and menus |
| `mess:read` | `mess:read` | Internal | View weekly meal schedules and menus |
| `mess:update` | `mess:update` | Restricted | Update meal options and dietary plans |

### Module: `PAM` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `pam.access.break_glass` | `pam.access.break_glass` | Sensitive | Initiate emergency break-glass privileged session |
| `pam.logs.read` | `pam.logs.read` | Sensitive | Read privileged access management audit logs |
| `pam:break_glass` | `pam:break_glass` | Sensitive | Initiate break-glass emergency administrative access |
| `pam:logs_read` | `pam:logs_read` | Sensitive | Inspect privileged access and break-glass event logs |

### Module: `RECREATION` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `recreation.facility.manage` | `recreation.facility.manage` | Critical | Authorize sports equipment loans and venue bookings |
| `recreation.facility.read` | `recreation.facility.read` | Internal | View open sports grounds and gymnasium hours |
| `recreation:manage` | `recreation:manage` | Critical | Approve gym bookings and tournament equipment loans |
| `recreation:read` | `recreation:read` | Internal | View sports facility bookings and recreation schedules |

### Module: `ROLES` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `rbac.matrix.read` | `rbac.matrix.read` | Standard | View enterprise 32-role permission matrix |
| `rbac:matrix_read` | `rbac:matrix_read` | Standard | View centralized 32-role permission matrix |
| `roles.definition.manage` | `roles.definition.manage` | Critical | Create and assign role permission definitions |
| `roles.definition.read` | `roles.definition.read` | Internal | Inspect role definitions and permission mappings |
| `roles:manage` | `roles:manage` | Critical | Create, modify, and delete roles |
| `roles:read` | `roles:read` | Internal | View roles and assigned permissions |

### Module: `ROOMS` (1 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `rooms:manage` | `rooms:manage` | Critical | Manage room inventory, occupancy categories, and maintenance |

### Module: `SECURITY` (3 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `security.incident.escalate` | `security.incident.escalate` | Internal | Escalate security perimeter incidents to Chief Warden |
| `security.patrol.log` | `security.patrol.log` | Internal | Log night perimeter patrols and gate inspections |
| `security.roster.manage` | `security.roster.manage` | Critical | Configure guard shift rosters and duty checkpoints |

### Module: `SETTINGS` (2 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `settings.system.manage` | `settings.system.manage` | Critical | Modify hostel global configurations and policies |
| `settings:manage` | `settings:manage` | Critical | Configure global system parameters |

### Module: `STUDENTS` (10 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `student:create` | `student:create` | Restricted | Register new student profiles |
| `student:delete` | `student:delete` | Critical | Archive or remove student records |
| `student:export` | `student:export` | Restricted | Export student roster datasets |
| `student:read` | `student:read` | Internal | View student records and directory |
| `student:update` | `student:update` | Restricted | Update student personal and academic info |
| `students.profile.create` | `students.profile.create` | Restricted | Onboard and register student records |
| `students.profile.delete` | `students.profile.delete` | Critical | Archive student records upon graduation or exit |
| `students.profile.export` | `students.profile.export` | Restricted | Export student census and profile rosters |
| `students.profile.read` | `students.profile.read` | Internal | View detailed student academic and residential profiles |
| `students.profile.update` | `students.profile.update` | Restricted | Update student demographic and contact information |

### Module: `SURVEILLANCE` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `surveillance.feed.operate` | `surveillance.feed.operate` | Internal | Control security cameras and trigger lockdown/alarms |
| `surveillance.feed.read` | `surveillance.feed.read` | Internal | Inspect surveillance cameras and sensor status |
| `surveillance:operate` | `surveillance:operate` | Internal | Operate security cameras and trigger emergency alarms |
| `surveillance:read` | `surveillance:read` | Internal | Monitor CCTV feeds and safety equipment status |

### Module: `SYSTEM` (3 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `system.backup.manage` | `system.backup.manage` | Critical | Trigger on-demand backups and inspect snapshot integrity |
| `system.health.read` | `system.health.read` | Internal | Inspect API latency, database metrics, and server uptime |
| `system.workers.manage` | `system.workers.manage` | Critical | Monitor background worker locks and task schedules |

### Module: `TEMPORARY_ACCESS` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `access.temporary.grant` | `access.temporary.grant` | Standard | Grant time-bound access privilege |
| `access.temporary.read` | `access.temporary.read` | Standard | View active temporary access grants |
| `access.temporary.revoke` | `access.temporary.revoke` | Standard | Revoke temporary access grant |
| `temporary_access:grant` | `temporary_access:grant` | Standard | Grant time-bound granular access privilege |
| `temporary_access:read` | `temporary_access:read` | Standard | View active temporary access grants |
| `temporary_access:revoke` | `temporary_access:revoke` | Standard | Revoke temporary access grant |

### Module: `TRANSPORT` (4 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `transport.schedule.operate` | `transport.schedule.operate` | Internal | Record trip departures and fleet maintenance events |
| `transport.schedule.read` | `transport.schedule.read` | Internal | View campus shuttle routes and timing schedules |
| `transport:operate` | `transport:operate` | Internal | Update shuttle departure logs and vehicle upkeep status |
| `transport:read` | `transport:read` | Internal | View campus transport routes and shuttle schedules |

### Module: `USERS` (10 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `users.account.create` | `users.account.create` | Restricted | Create new system user accounts |
| `users.account.delete` | `users.account.delete` | Critical | Deactivate or remove user accounts |
| `users.account.manage` | `users.account.manage` | Critical | Full administrative control of user accounts |
| `users.account.read` | `users.account.read` | Internal | View user account directory and profiles |
| `users.account.update` | `users.account.update` | Restricted | Update user profile and contact details |
| `users:create` | `users:create` | Restricted | Create new system accounts |
| `users:delete` | `users:delete` | Critical | Deactivate or delete user accounts |
| `users:manage` | `users:manage` | Critical | Full management of system users |
| `users:read` | `users:read` | Internal | View user account profiles |
| `users:update` | `users:update` | Restricted | Update user account information |

### Module: `VISITORS` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `visitors.pass.create` | `visitors.pass.create` | Restricted | Issue gated visitor access passes |
| `visitors.pass.read` | `visitors.pass.read` | Internal | Inspect visitor logbooks and entry histories |
| `visitors.pass.update` | `visitors.pass.update` | Restricted | Record visitor departures and pass completions |
| `visitors:create` | `visitors:create` | Restricted | Register incoming visitors |
| `visitors:read` | `visitors:read` | Internal | View active and past visitor logs |
| `visitors:update` | `visitors:update` | Restricted | Check-out and update visitor passes |

### Module: `WARDENS` (5 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `handover:ack` | `handover:ack` | Internal | Acknowledge warden shift handover |
| `handover:create` | `handover:create` | Internal | Create warden shift handover |
| `handover:read` | `handover:read` | Internal | View warden shift handovers |
| `inspection:create` | `inspection:create` | Internal | Conduct and log room inspection |
| `inspection:read` | `inspection:read` | Internal | View room inspection reports |

### Module: `WELFARE` (6 Permissions)

| Permission Name | Code | Sensitivity | Description |
|---|---|---|---|
| `antiragging:create` | `antiragging:create` | Internal | Submit anti-ragging complaint |
| `antiragging:investigate` | `antiragging:investigate` | Internal | Investigate and resolve anti-ragging complaints |
| `antiragging:read` | `antiragging:read` | Internal | Read anti-ragging complaints |
| `welfare:create` | `welfare:create` | Internal | Create student welfare and counseling record |
| `welfare:read` | `welfare:read` | Internal | Read student welfare and counseling records |
| `welfare:update` | `welfare:update` | Internal | Update student welfare records |
