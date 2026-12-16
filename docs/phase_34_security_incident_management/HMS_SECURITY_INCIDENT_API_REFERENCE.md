# HMS Security Incident & Investigation API Reference

## 1. Base URL & Common Conventions
All Phase 34 endpoints are mounted under `/api/v1/security-investigations` and require valid Bearer JWT authentication tokens.

---

## 2. API Endpoints Catalog

### 2.1 Incident Management
- `POST /api/v1/security-investigations/incidents` — Report an incident across security, operational, welfare, or emergency categories.
- `GET /api/v1/security-investigations/incidents` — List incidents applying role-based confidentiality filters.
- `GET /api/v1/security-investigations/incidents/{incident_id}` — Retrieve full incident details, status history, and timeline.
- `POST /api/v1/security-investigations/incidents/{incident_id}/triage` — Triage severity, risk classification, and department referral.
- `POST /api/v1/security-investigations/incidents/{incident_id}/assign` — Assign lead and secondary investigators.
- `POST /api/v1/security-investigations/incidents/{incident_id}/status` — Progress incident through lifecycle stages.
- `POST /api/v1/security-investigations/incidents/{incident_id}/escalate` — Trigger multi-tier management escalation.
- `POST /api/v1/security-investigations/incidents/{incident_id}/close` — Formal closure sign-off (CAPA verification gated).
- `POST /api/v1/security-investigations/incidents/{incident_id}/reopen` — Reopen closed case based on new evidence.

### 2.2 Investigation Workspace
- `POST /api/v1/security-investigations/investigations/{investigation_id}/notes` — Add investigator note or hypothesis.
- `POST /api/v1/security-investigations/investigations/{investigation_id}/findings` — Submit formal factual findings and recommendations.
- `POST /api/v1/security-investigations/investigations/{investigation_id}/review` — Supervisory Maker-Checker review and approval.

### 2.3 Evidence & Chain of Custody
- `POST /api/v1/security-investigations/incidents/{incident_id}/evidence` — Register evidence with mandatory SHA-256 digest.
- `POST /api/v1/security-investigations/evidence/{evidence_id}/transfer` — Transfer evidence custody with integrity verification.
- `GET /api/v1/security-investigations/evidence/{evidence_id}/custody` — Retrieve complete chain-of-custody transfer history.

### 2.4 Witness Management & Timeline
- `POST /api/v1/security-investigations/incidents/{incident_id}/witnesses` — Record witness deposition.
- `POST /api/v1/security-investigations/witnesses/{statement_id}/correct` — Amend witness statement using non-destructive versioning.
- `POST /api/v1/security-investigations/incidents/{incident_id}/correlate` — Correlate verified CCTV or turnstile telemetry.
- `GET /api/v1/security-investigations/incidents/{incident_id}/timeline` — Retrieve chronological incident timeline.

### 2.5 Institutional Risk Register
- `POST /api/v1/security-investigations/risks` — Register institutional risk with 5x5 matrix scoring.
- `GET /api/v1/security-investigations/risks` — List institutional risks by category and level.
- `POST /api/v1/security-investigations/risks/{risk_id}/assess` — Conduct periodic or incident-driven risk assessment.

### 2.6 Corrective & Preventive Action (CAPA)
- `POST /api/v1/security-investigations/capa` — Issue CAPA with root cause analysis.
- `POST /api/v1/security-investigations/capa/{capa_id}/verify` — Perform independent verification of completed CAPA.

### 2.7 Dashboard & Analytics
- `GET /api/v1/security-investigations/dashboard/metrics` — Security operations dashboard metrics.
- `GET /api/v1/security-investigations/analytics/{report_name}` — Access any of 25 standardized analytical reports.
