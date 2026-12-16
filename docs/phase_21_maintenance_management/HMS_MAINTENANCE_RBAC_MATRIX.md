# Maintenance RBAC Matrix & Security Permissions (Module 4.6 - Phase 21)
## Enterprise Hostel Management System (HMS)

---

## 1. Granular Maintenance Permissions

Migration 051 establishes 14 granular permissions under the `maintenance` module namespace:

| Permission Code | Permission Name | Description |
| :--- | :--- | :--- |
| `maintenance.view` | View Maintenance Data | Access maintenance dashboards, work orders, requests, and categories |
| `maintenance.request_create` | Submit Maintenance Request | Submit fault tickets for rooms, common areas, or institutional assets |
| `maintenance.triage` | Triage & Prioritize Requests | Assess severity, calculate SLA deadline, accept/reject, maker-checker |
| `maintenance.work_order_create` | Create Work Orders | Generate work orders from requests or preventive schedules |
| `maintenance.assign` | Assign Work Orders | Assign tasks to internal teams, technicians, or external vendors |
| `maintenance.update_progress` | Update Task Progress | Update work order status, log notes, and report obstacles |
| `maintenance.checklist_execute`| Execute Checklists | Fill checklist inspections with Pass/Fail and measurements |
| `maintenance.parts_manage` | Manage Spare Parts | Reserve, issue, and return spare parts from store inventory |
| `maintenance.verify_close` | Verify & Close Work Orders | Conduct QA audit, verify checklist results, and sign off closure |
| `maintenance.emergency_dispatch`| Dispatch Emergency Maintenance | Trigger emergency alerts, bypass queues, and assign immediate work orders |
| `maintenance.preventive_manage`| Manage Preventive Plans | Create PM plans, configure recurrence schedules, postpone schedules |
| `maintenance.sla_configure` | Configure SLA Policies | Set response and resolution targets per priority level |
| `maintenance.teams_manage` | Manage Maintenance Teams | Register technician teams, shift assignments, and skill specializations |
| `maintenance.reports_export` | Export Maintenance Reports | Export downtime, cost analytics, and executive compliance reports |

---

## 2. Role-Based Access Control (RBAC) Mapping

The matrix below maps organizational roles to maintenance capabilities:

| Role | Permissions Assigned | Scope / Description |
| :--- | :--- | :--- |
| **SuperAdmin** | All 14 Permissions | Full unrestricted administrative, operational, and audit control across all campuses |
| **Campus Director** | All 14 Permissions | Full control within designated campus institutional units |
| **Warden / Assistant Warden** | `view`, `request_create`, `triage`, `work_order_create`, `assign`, `verify_close`, `emergency_dispatch` | Hostel-level triage, work order assignment, inspection signoff, and emergency handling |
| **Facilities Manager** | All 14 Permissions | Complete technical facilities oversight, PM scheduling, parts management, and vendor dispatch |
| **Maintenance Supervisor** | `view`, `triage`, `work_order_create`, `assign`, `update_progress`, `checklist_execute`, `parts_manage`, `verify_close` | Day-to-day team coordination, parts reservation, and QA verification |
| **Technician (Electrician / Plumber / etc.)** | `view`, `update_progress`, `checklist_execute`, `parts_manage` | Task execution, checklist completion, parts consumption logging |
| **Store Keeper** | `view`, `parts_manage` | Verifies and issues inventory stock against approved work order reservations |
| **Student Resident** | `view` (own), `request_create` (own room / shared areas) | Submits room maintenance requests and tracks repair progress |

---

## 3. Maker-Checker Controls

To prevent self-approval and operational collusion, strict separation of duties is enforced:
1. **Request Triage**: A technician cannot triage or assign a priority to their own submitted maintenance request.
2. **Work Order Closure**: A technician who performed the work order (`assigned_technician_id`) cannot act as the QA verifier (`verified_by`). The system requires an authorized supervisor or warden to sign off on closure.
3. **Checklist Failure Override**: Critical checklist failures can only be overridden by users holding the `maintenance.verify_close` permission with a mandatory audit justification.
