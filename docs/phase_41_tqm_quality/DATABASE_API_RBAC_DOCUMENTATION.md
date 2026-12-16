# TQM Database Schema, API Reference & RBAC Permissions

## 1. Database Schema (Migration 071)
11 normalized tables expanding schema to 620 tables:
`tqm_quality_policies`, `tqm_quality_objectives`, `tqm_quality_audits`, `tqm_audit_checklists`, `tqm_nonconformities`, `tqm_root_cause_analyses`, `tqm_capa_records`, `tqm_continuous_improvements`, `tqm_satisfaction_surveys`, `tqm_satisfaction_responses`, `tqm_q05_response_time_metrics`.

## 2. REST API Endpoints
All endpoints exposed under `/api/v1/tqm`:
- `/policies`, `/objectives` (CRUD)
- `/audits`, `/audits/{id}`, `/audits/checklists/{id}`, `/audits/{id}/complete`
- `/nonconformities`, `/nonconformities/{id}`, `/nonconformities/{id}/rca`
- `/capa`, `/capa/{id}/verify`
- `/improvements`, `/improvements/{id}/pdca`
- `/surveys`, `/surveys/responses`
- `/q05/metrics`, `/q05/metrics/{key}`
- `/dashboard`

## 3. RBAC Permissions
`tqm.policy.manage`, `tqm.audit.manage`, `tqm.nonconformity.manage`, `tqm.capa.manage`, `tqm.improvement.manage`, `tqm.satisfaction.manage`, `tqm.dashboard.view`.
