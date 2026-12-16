# Student Movement & Curfew API Reference
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Base URL:** `/api/v1/movement`  
**Authentication:** Bearer JWT Header (`Authorization: Bearer <token>`)  

---

## 1. Endpoints Summary (44 Total Routes)

### 1.1 Categories & Curfew Policies
- `GET /api/v1/movement/categories` — List movement categories (active_only=True/False)
- `POST /api/v1/movement/categories` — Create custom category (`MovementCategoryCreate`)
- `GET /api/v1/movement/curfew/policies` — List curfew policies (`active_only`, `hostel_id`)
- `POST /api/v1/movement/curfew/policies` — Create curfew policy (`CurfewPolicyCreate`)
- `PUT /api/v1/movement/curfew/policies/{id}` — Update curfew policy (`CurfewPolicyUpdate`)

### 1.2 Movement Requests & Approvals
- `POST /api/v1/movement/requests` — Submit movement request (`MovementRequestCreate`)
- `GET /api/v1/movement/requests` — List movement requests (`status`, `student_id`, `category`, pagination)
- `GET /api/v1/movement/requests/{id}` — Get movement request details
- `POST /api/v1/movement/requests/{id}/approve` — Approve request & issue gate pass (`MovementApprovalRequest`)
- `POST /api/v1/movement/requests/{id}/reject` — Reject request (`MovementRejectionRequest`)
- `POST /api/v1/movement/requests/{id}/guardian-consent` — Record guardian consent (`GuardianConsentRequest`)

### 1.3 Gate Operations & Verification
- `POST /api/v1/movement/gate/verify-exit` — Checkpoint egress QR scan (`GateVerificationRequest`)
- `POST /api/v1/movement/gate/verify-return` — Checkpoint return QR scan (`GateVerificationRequest`)
- `POST /api/v1/movement/sweep-overdue` — Trigger overdue returns background sweep

### 1.4 Curfew Violations & Adjudication
- `GET /api/v1/movement/violations` — List curfew violations (`status`, `student_id`)
- `POST /api/v1/movement/violations/{id}/explain` — Submit student explanation (`CurfewExplanationRequest`)
- `POST /api/v1/movement/violations/{id}/review` — Adjudicate violation (`CurfewViolationReviewRequest`)

### 1.5 Leave Extensions & Restrictions
- `POST /api/v1/movement/extensions` — Request leave extension (`MovementExtensionCreate`)
- `POST /api/v1/movement/extensions/{id}/adjudicate` — Approve/Reject extension (`MovementExtensionApproval`)
- `POST /api/v1/movement/restrictions` — Create movement restriction (`MovementRestrictionCreate`)
- `GET /api/v1/movement/restrictions` — List movement restrictions
- `DELETE /api/v1/movement/restrictions/{id}` — Revoke movement restriction

### 1.6 Presence, Timeline & Emergency Snapshots
- `GET /api/v1/movement/presence/summary` — Instantaneous presence counts (inside, outside, leave, overdue)
- `POST /api/v1/movement/emergency/snapshot` — Capture emergency roll-call snapshot (`EmergencyRollCallTrigger`)
- `GET /api/v1/movement/timeline/{student_id}` — Student chronological movement timeline

### 1.7 Analytical Reports (20 Routes)
- `GET /api/v1/movement/analytics/daily-volume` — Movement register by date window
- `GET /api/v1/movement/analytics/daily-outpass` — Daily outpasses register
- `GET /api/v1/movement/analytics/overnight-leaves` — Overnight leaves register
- `GET /api/v1/movement/analytics/home-leaves` — Home leaves register
- `GET /api/v1/movement/analytics/emergency-leaves` — Emergency leaves register
- `GET /api/v1/movement/analytics/gate-exits` — Checkpoint exits log
- `GET /api/v1/movement/analytics/gate-returns` — Checkpoint returns log
- `GET /api/v1/movement/analytics/students-outside` — Students currently outside campus
- `GET /api/v1/movement/analytics/students-inside` — Students recorded inside campus
- `GET /api/v1/movement/analytics/overdue-returns` — Overdue unreturned residents
- `GET /api/v1/movement/analytics/late-returns` — Curfew delayed return register
- `GET /api/v1/movement/analytics/curfew-violations` — Comprehensive violation register
- `GET /api/v1/movement/analytics/leave-extensions` — Leave extension applications report
- `GET /api/v1/movement/analytics/guardian-approvals` — Guardian consent audit report
- `GET /api/v1/movement/analytics/warden-approvals` — Warden approval latency report
- `GET /api/v1/movement/analytics/history/{student_id}` — Individual student movement history
- `GET /api/v1/movement/analytics/gate-volume` — Checkpoint ingress/egress volume
- `GET /api/v1/movement/analytics/emergency-accountability` — Disaster readiness & presence metrics
- `GET /api/v1/movement/analytics/movement-exceptions` — Exceptions & compliance flags
- `GET /api/v1/movement/analytics/monthly-analytics` — High-level monthly operational KPI report
