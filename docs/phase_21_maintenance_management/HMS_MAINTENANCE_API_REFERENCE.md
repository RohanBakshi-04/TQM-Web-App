# HMS Enterprise Edition — Maintenance Management REST API Reference (Phase 21)

## 1. Overview
The Maintenance Management REST API is mounted under prefix `/api/v1/maintenance`. All endpoints require JWT authentication and enforce granular RBAC permissions.

---

## 2. API Endpoints Catalog

### 2.1 Categories Master
- `GET /api/v1/maintenance/categories`: List maintenance categories with optional `is_active` filter.
- `POST /api/v1/maintenance/categories`: Create a new category with default priority and SLA response/resolution targets.

### 2.2 Teams & Staff Management
- `GET /api/v1/maintenance/teams`: List maintenance teams with supervisor and member counts.
- `POST /api/v1/maintenance/teams`: Create a specialized maintenance team (Electrical, Plumbing, HVAC, Carpentry, Civil).
- `POST /api/v1/maintenance/teams/members`: Assign a technician to a maintenance team.
- `GET /api/v1/maintenance/technicians/workload`: Real-time technician workload distribution and availability.

### 2.3 Maintenance Requests & Triage
- `GET /api/v1/maintenance/requests`: List requests with filters (`status_filter`, `priority_filter`, `hostel_id`, pagination). Students are automatically scoped to their own submitted requests.
- `POST /api/v1/maintenance/requests`: Submit a new maintenance fault ticket with anti-duplication protection.
- `GET /api/v1/maintenance/requests/{id}`: Detailed request dossier with location, linked work orders, and audit history.
- `POST /api/v1/maintenance/requests/triage`: Evaluate priority (`Critical`, `High`, `Medium`, `Low`) and severity.
- `POST /api/v1/maintenance/requests/decide`: Maker-checker authorization (`Approved`, `Rejected`, `Converted_to_Work_Order`).

### 2.4 Preventive Maintenance Plans
- `GET /api/v1/maintenance/preventive/plans`: List preventive plans with hostel and status filters.
- `POST /api/v1/maintenance/preventive/plans`: Create a preventive plan with frequency, instructions, and checklist links.
- `GET /api/v1/maintenance/preventive/plans/{id}`: Plan details with historical generated work orders.
- `POST /api/v1/maintenance/preventive/plans/postpone`: Defer a plan due date with mandatory justification.
- `POST /api/v1/maintenance/preventive/schedule/run`: Idempotent batch schedule runner advancing next due dates and generating work orders without duplication.

### 2.5 Work Orders Engine
- `GET /api/v1/maintenance/work-orders`: List work orders with multi-parameter filtering. Technicians are automatically scoped to their assigned tasks.
- `POST /api/v1/maintenance/work-orders`: Direct work order creation.
- `GET /api/v1/maintenance/work-orders/{id}`: Comprehensive work order dossier with consumed parts, inspection items, and audit logs.
- `POST /api/v1/maintenance/work-orders/assign`: Assign or reassign work order to technician, team, or vendor.
- `POST /api/v1/maintenance/work-orders/status`: Transition work order states (`Accepted`, `In_Progress`, `On_Hold`, `Awaiting_Parts`, `Cancelled`).
- `POST /api/v1/maintenance/work-orders/complete`: Technician logs actual labor costs, downtime hours, root cause analysis, and completion notes.
- `POST /api/v1/maintenance/work-orders/verify`: Formal quality verification and closure. Validates inspection checklists, restores room/bed availability, and synchronizes Prompt 20 fixed asset records.

### 2.6 Checklists & Inspections
- `GET /api/v1/maintenance/checklists`: List inspection checklists and items.
- `POST /api/v1/maintenance/checklists`: Create a quality inspection checklist.
- `POST /api/v1/maintenance/inspections`: Record an individual inspection checklist observation.

### 2.7 Spare Parts & Inventory Integration
- `POST /api/v1/maintenance/parts/reserve`: Reserve spare parts against work order.
- `POST /api/v1/maintenance/parts/issue`: Issue reserved parts, decrementing inventory stock and logging `Stock_Out`.
- `POST /api/v1/maintenance/parts/consume`: Record actual parts consumption in paise.
- `POST /api/v1/maintenance/parts/return`: Return unused parts to inventory stock with `Stock_In`.

### 2.8 Emergency & Escalations
- `POST /api/v1/maintenance/emergency`: Create emergency request with immediate Critical priority, Life_Safety_Risk classification, and automated work order dispatch.
- `POST /api/v1/maintenance/escalations`: Escalate work orders or requests through multi-tier hierarchies (`Level_1_Supervisor` to `Level_4_Executive`).

### 2.9 SLA & Analytics
- `GET /api/v1/maintenance/sla-policies`: List SLA policy rules.
- `POST /api/v1/maintenance/sla-policies`: Create or update SLA policies.
- `GET /api/v1/maintenance/dashboard`: Executive KPI metrics (requests, open work orders, downtime hours, total spend, SLA compliance).
