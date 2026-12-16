# HMS Security Incident & Investigation Database Schema (Phase 34)

## 1. Migration Overview
- **Migration ID**: `064_m419_security_incident_investigation_risk_management`
- **Tables Introduced**: 14 production tables
- **Total Schema Tables**: 531 tables (increased from 517 to 531)
- **Foreign Key Violations**: 0
- **Database Integrity**: `ok`

---

## 2. Table Catalog & Data Dictionary

### 2.1 Upgraded Entity: `security_incidents`
- `id` (INTEGER PRIMARY KEY)
- `incident_number` (TEXT UNIQUE NOT NULL)
- `incident_uuid` (TEXT UNIQUE)
- `incident_category` (TEXT NOT NULL)
- `incident_type` (TEXT DEFAULT 'Security')
- `title` (TEXT NOT NULL)
- `description` (TEXT NOT NULL)
- `location_hostel_id` (INTEGER REFERENCES hostels(id))
- `specific_location` (TEXT NOT NULL)
- `incident_time` (TIMESTAMP NOT NULL)
- `severity` (TEXT CHECK in 'Informational', 'Low', 'Medium', 'Moderate', 'High', 'Critical')
- `risk_classification` (TEXT DEFAULT 'Security_Risk')
- `reported_by_user_id` (INTEGER REFERENCES users(id))
- `status` (TEXT CHECK in 'Draft', 'Submitted', 'Acknowledged', 'Reported', 'Under_Initial_Review', 'Assigned', 'Under_Investigation', 'Awaiting_Evidence', 'Awaiting_External_Information', 'Action_Required', 'Resolved', 'Closed', 'Reopened', 'Withdrawn', 'Escalated', 'Dismissed')
- `investigating_officer_id` (INTEGER REFERENCES users(id))
- `findings` (TEXT)
- `corrective_action` (TEXT)
- `resolved_at` (TIMESTAMP)
- `is_confidential` (INTEGER DEFAULT 0)
- `anonymous_reporting` (INTEGER DEFAULT 0)
- `closure_notes` (TEXT)
- `closure_approved_by` (INTEGER REFERENCES users(id))
- `closed_at` (TIMESTAMP)
- `reopened_reason` (TEXT)
- `reopened_at` (TIMESTAMP)
- `created_at` (TIMESTAMP)
- `updated_at` (TIMESTAMP)

### 2.2 New Entity: `incident_categories`
Configurable operational taxonomy codes, default severities, and SLA response hours.

### 2.3 New Entity: `incident_status_history`
Chronological transitions tracking `from_status`, `to_status`, `actor_id`, and operational reason.

### 2.4 New Entity: `incident_involved_persons`
Associates victims, accused, witnesses, and reporting parties to incidents.

### 2.5 New Entity: `incident_investigations`
Formal investigation workspace tracking lead/secondary investigators, stage (1-9), deadlines, findings, and supervisory signoff.

### 2.6 New Entity: `investigation_notes`
Auditable investigator observations, hypothesis logs, and interview summaries.

### 2.7 New Entity: `incident_evidence`
Physical and digital exhibits with mandatory SHA-256 cryptographic digest, category, and access classification.

### 2.8 New Entity: `evidence_chain_of_custody`
Verifiable evidence custody transfer records logging from/to actors, purpose, and integrity verification.

### 2.9 New Entity: `incident_witness_statements`
Witness depositions supporting non-destructive versioning (`version`, `previous_version_id`, `correction_reason`).

### 2.10 New Entity: `incident_correlated_events`
Links verified telemetry from CCTV (`cctv_footage_requests`), turnstiles (`access_device_events`), or gate passes.

### 2.11 New Entity: `incident_timeline_events`
Chronological timeline events distinguishing verified system telemetry (`is_verified_system_event = 1`) from manual logs.

### 2.12 New Entity: `institutional_risk_register`
5x5 matrix institutional risk register tracking inherent and residual scores, owners, and mitigation plans.

### 2.13 New Entity: `risk_assessments`
Periodic and incident-driven risk re-assessment logs.

### 2.14 New Entity: `incident_capa_records`
Corrective and preventive action tracking with root cause analysis and independent verification constraints.

### 2.15 New Entity: `incident_escalations`
Management escalation records with SLA breach hours and authority assignments.
