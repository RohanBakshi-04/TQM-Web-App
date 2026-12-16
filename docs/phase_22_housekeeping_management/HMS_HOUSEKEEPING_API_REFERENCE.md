# Housekeeping REST API Reference (Module 4.7 - Phase 22)
## Enterprise Hostel Management System (HMS)

---

## Base URL: `/api/v1/housekeeping`

### 1. Location Endpoints
- `GET /locations`: List housekeeping locations with filtering by hostel, type, category, status.
- `POST /locations`: Register a new cleaning location.
- `GET /locations/{id}`: Detailed location view with recent cleaning task history.
- `PUT /locations/{id}`: Update location details, team assignment, or cleanliness status.

### 2. Team & Workload Endpoints
- `GET /teams`: List housekeeping teams with member counts and supervisor details.
- `POST /teams`: Create a housekeeping team.
- `POST /teams/{id}/members`: Add staff member to a team.
- `GET /workload-matrix`: Active staff workload distribution matrix.

### 3. Checklist Endpoints
- `GET /checklists`: List SOP cleaning checklists.
- `POST /checklists`: Create custom checklist with checkpoints.
- `GET /checklists/{id}`: Detailed checklist with ordered checkpoint items.

### 4. Schedule Endpoints
- `POST /schedules`: Create recurring cleaning schedule.
- `POST /schedules/{id}/postpone`: Postpone next run date with mandatory justification.
- `POST /schedules/{id}/run`: Idempotently run schedule to generate task.
- `POST /schedules/run-due`: Batch runner for all active schedules due on or before target date.

### 5. Task Endpoints
- `GET /tasks`: Query cleaning tasks with filters (status, location, date, shift, staff).
- `POST /tasks`: Create ad-hoc or scheduled cleaning task.
- `GET /tasks/{id}`: Complete task dossier including checklist, materials, equipment, and inspections.
- `POST /tasks/{id}/assign`: Assign staff member or team to a task.
- `PUT /tasks/{id}/status`: Progress task through valid status transitions.
- `POST /tasks/{id}/checklist-items`: Record Pass/Fail and observations on checkpoints.

### 6. Inspection Endpoints
- `GET /inspections`: List housekeeping inspections.
- `POST /inspections`: Conduct QA inspection with scoring and rework trigger.

### 7. Deep Cleaning Endpoints
- `GET /deep-cleaning`: List deep cleaning plans.
- `POST /deep-cleaning`: Create deep cleaning plan.

### 8. Hygiene Complaint Endpoints
- `GET /complaints`: List hygiene complaints.
- `POST /complaints`: Submit new hygiene defect report with anti-duplicate validation.
- `PUT /complaints/{id}/resolve`: Resolve complaint with resolution notes.
- `POST /complaints/{id}/escalate`: Escalate priority and level with audit history.

### 9. Consumable Materials Endpoints
- `POST /tasks/{id}/materials/request`: Reserve store cleaning supplies.
- `POST /tasks/{id}/materials/issue`: Issue supplies from store inventory (`Stock_Out`).
- `POST /tasks/{id}/materials/return`: Return unused supplies to store (`Stock_In`).

### 10. Equipment Endpoints
- `POST /equipment/assign`: Check out equipment asset.
- `POST /equipment/{id}/return`: Return equipment, optionally reporting fault to maintenance.

### 11. Pest Control Endpoints
- `GET /pest-control`: List pest control observation records.
- `POST /pest-control`: Log pest observation report.
- `POST /pest-control/{id}/treatment`: Record extermination treatment and vendor details.

### 12. Dashboard Endpoint
- `GET /dashboard`: Executive KPI metrics (tasks, inspections, complaints, costs).
