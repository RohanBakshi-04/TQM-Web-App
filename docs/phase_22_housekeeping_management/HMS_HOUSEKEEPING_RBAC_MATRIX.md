# Housekeeping RBAC Matrix & Security Permissions (Module 4.7 - Phase 22)
## Enterprise Hostel Management System (HMS)

---

## 1. Granular Housekeeping Permissions

Migration 052 introduces 15 granular permissions under the `housekeeping` namespace:

| Permission Code | Permission Name | Description |
| :--- | :--- | :--- |
| `housekeeping.view` | View Housekeeping Data | View locations, schedules, tasks, inspections, and dashboards |
| `housekeeping.complaint_create` | Submit Hygiene Complaint | Report dirty rooms, washroom issues, overflowing bins, bad odor |
| `housekeeping.task_create` | Create Cleaning Tasks | Create routine or ad-hoc cleaning tasks |
| `housekeeping.task_assign` | Assign Cleaning Tasks | Assign tasks to teams or individual cleaners |
| `housekeeping.task_update` | Update Task Progress | Accept task, mark in-progress, record checklist checkpoints |
| `housekeeping.schedule_manage` | Manage Cleaning Schedules | Configure recurring schedules, postpone runs, trigger batch generation |
| `housekeeping.checklist_manage` | Manage Checklist SOPs | Create checklist templates, define critical checkpoints |
| `housekeeping.inspect` | Conduct Quality Inspections | Perform inspections, score cleanliness, record defect observations |
| `housekeeping.approve_completion`| Approve Cleaning Completion | Verify completed cleaning and certify cleanliness |
| `housekeeping.request_rework` | Request Cleaning Rework | Reject failed cleaning tasks and mandate rework |
| `housekeeping.deep_clean_manage` | Manage Deep Cleaning | Schedule and monitor periodic deep sanitation plans |
| `housekeeping.materials_issue` | Issue Consumables | Request, issue (`Stock_Out`), and return (`Stock_In`) store supplies |
| `housekeeping.equipment_manage` | Manage Cleaning Assets | Check out equipment, track condition, report faults to maintenance |
| `housekeeping.pest_control_manage`| Manage Pest Observations | Log pest sightings, schedule extermination, record treatments |
| `housekeeping.reports_export` | Export Housekeeping Analytics| Export compliance, rework, and SLA performance reports |

---

## 2. Role-Based Access Control (RBAC) Mapping

| Stakeholder Role | Assigned Permissions | Operational Scope |
| :--- | :--- | :--- |
| **SuperAdmin** | All 15 Permissions | System-wide administrative, quality, and financial oversight across all campuses |
| **Hostel Admin** | All 15 Permissions | Full operational management across all facilities within designated hostel units |
| **Warden** | `view`, `complaint_create`, `task_create`, `task_assign`, `task_update`, `schedule_manage`, `inspect`, `approve_completion`, `request_rework`, `deep_clean_manage`, `materials_issue`, `equipment_manage`, `pest_control_manage`, `reports_export` | Supervisory oversight, task assignment, quality inspection signoff, and rework enforcement |
| **Assistant Warden** | `view`, `complaint_create`, `inspect`, `approve_completion`, `request_rework`, `reports_export` | On-site quality audits, inspection verification, and defect reporting |
| **Housekeeping Staff** | `view`, `task_update`, `materials_issue`, `equipment_manage` | Task execution, checklist checkpoint recording, store supply consumption |
| **Student Resident** | `view` (own room), `complaint_create` | Room cleaning visibility and reporting hygiene complaints |

---

## 3. Segregation of Duties (SoD) Protocol

### Rule: `SOD_HOUSEKEEPING_SELF_INSPECTION`
- **Constraint**: A staff member who performed or was assigned a cleaning task (`assigned_staff_id`) **CANNOT** act as the inspector (`inspector_id`) for that task.
- **Enforcement**: Validated server-side in `housekeeping_service.create_housekeeping_inspection`. Violations return `403 Forbidden` with:
  `"SoD Violation (SOD_HOUSEKEEPING_SELF_INSPECTION): Staff member who cleaned this area cannot act as inspector"`.
- **Quality Gate**: Failed inspections transition tasks into `Rework_Required` and locations into `Requires_Rework`, reopening the cleaning workflow.
