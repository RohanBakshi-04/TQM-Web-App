# HMS Emergency Response & Disaster Recovery API Reference

## 1. Overview & Authentication
Base URL: `/api/v1/emergency-management`

All endpoints require JWT Bearer authentication (`Authorization: Bearer <token>`). Privileged operations enforce strict Role-Based Access Control (RBAC).

---

## 2. API Endpoints

### 2.1 Emergency Incident Lifecycle
- `POST /emergencies` (Status 201)
  - Report new emergency incident across 6 categories.
  - Body: `EmergencyReportCreate`
- `GET /emergencies` (Status 200)
  - List emergency incidents with optional `status` and `category` filters.
- `GET /emergencies/{emergency_id}` (Status 200)
  - Retrieve comprehensive emergency record, assigned teams, evacuation progress, and timeline.
- `POST /emergencies/{emergency_id}/activate` (Status 200)
  - Formally activate emergency and appoint Incident Commander.
  - Requires: `Warden`, `Security Admin`, or `Super Admin`.
- `PATCH /emergencies/{emergency_id}/status` (Status 200)
  - Advance incident through lifecycle states (`Response_in_Progress`, `Under_Control`, etc.).
- `POST /emergencies/{emergency_id}/close` (Status 200)
  - Terminate emergency response with Post-Incident Review (PIR), RCA, and damage assessment.
- `GET /emergencies/{emergency_id}/timeline` (Status 200)
  - Retrieve chronological event log for the incident.

### 2.2 Response Teams & Broadcasts
- `POST /emergencies/{emergency_id}/teams` (Status 200)
  - Assign response personnel (`Medical_Lead`, `Fire_Safety_Lead`, `Evacuation_Marshal`).
- `POST /broadcasts` (Status 201)
  - Dispatch high-priority alert broadcast across In-App, SMS, Push, and Email channels.

### 2.3 Evacuation Planning & Execution
- `POST /evacuation-plans` (Status 201)
  - Register floor evacuation plan with primary/secondary routes.
- `GET /evacuation-plans` (Status 200)
  - List approved evacuation plans.
- `POST /assembly-points` (Status 201)
  - Register physical outdoor safe congregation zone.
- `GET /assembly-points` (Status 200)
  - List registered assembly points.
- `POST /emergencies/{emergency_id}/evacuate` (Status 200)
  - Initiate building evacuation and create floor-by-floor tracking records.
- `PATCH /evacuation-progress/{progress_id}` (Status 200)
  - Update floor clearance status (`In_Progress`, `Completed`, `Blocked`).

### 2.4 Accountability Roll-Call & Assistance
- `POST /emergencies/{emergency_id}/reconcile-accountability` (Status 200)
  - Dynamically ingest expected occupants from active students, staff on duty, and visitors.
- `POST /emergencies/{emergency_id}/verify-rollcall` (Status 200)
  - Mark individual safe (`Present_Verified`) at assembly point.
- `POST /assistance-registry` (Status 201)
  - Register person requiring specialized evacuation assistance.
- `GET /assistance-registry` (Status 200)
  - List assistance registry records.

### 2.5 Safety Equipment & Simulation Drills
- `POST /safety-equipment` (Status 201)
  - Register fire extinguisher, smoke detector, or emergency light.
- `POST /safety-equipment/{equipment_id}/inspections` (Status 200)
  - Log physical inspection and recalculate next inspection due date.
- `POST /drills` (Status 201)
  - Schedule evacuation or simulation drill.
- `POST /drills/{drill_id}/complete` (Status 200)
  - Record completed drill metrics, clearance duration, headcount, and evaluation score.

### 2.6 Disaster Recovery (DR) & Dashboard
- `POST /disaster-recovery/plans` (Status 201)
  - Register mission-critical service BCP runbook with RTO and RPO targets.
- `POST /disaster-recovery/tests` (Status 201)
  - Audit sandboxed restore simulation (Enforces `test_environment != 'Production_Live'`).
- `GET /dashboard/metrics` (Status 200)
  - Real-time command dashboard metrics.
- `GET /reports/{report_name}` (Status 200)
  - Retrieve one of 24 pre-built analytical reports.
