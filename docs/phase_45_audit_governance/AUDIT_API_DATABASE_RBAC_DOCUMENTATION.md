# Hostel Management System (HMS) Enterprise Edition
## Audit & Governance REST API, Database Schema & RBAC Permissions
### Document Reference: `AUDIT_API_DATABASE_RBAC_DOCUMENTATION.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. REST API Directory: `/api/v1/audit` & `/api/v1/governance`

### Centralized Audit Trail API (`/api/v1/audit`)
- `GET /api/v1/audit/events`: Query events with multi-condition filters (category, module, actor, outcome, dates) and server-side pagination.
- `POST /api/v1/audit/events`: Record a new cryptographically chained audit event.
- `GET /api/v1/audit/events/{id}`: Inspect full event detail including field-level change history.
- `GET /api/v1/audit/timeline/{entity_type}/{entity_id}`: Chronological lifecycle timeline for a specific record.
- `GET /api/v1/audit/user-activity/{user_id}`: Activity history summary for a specific user ID.
- `GET /api/v1/audit/verify`: Cryptographic verification of SHA-256 chain from Genesis block.
- `POST /api/v1/audit/export`: Export audit dataset in CSV, Printable HTML, or JSON format.

### Data Governance & Compliance API (`/api/v1/governance`)
- `GET /api/v1/governance/classifications`: List data sensitivity classifications.
- `POST /api/v1/governance/classifications`: Configure or update field-level classification and masking rules.
- `GET /api/v1/governance/quality/rules`: List automated data quality validation rules.
- `POST /api/v1/governance/quality/scan`: Trigger real-time data quality scan on live database records.
- `GET /api/v1/governance/quality/issues`: List detected data quality discrepancies and status.
- `PUT /api/v1/governance/quality/issues/{id}`: Update discrepancy resolution status.
- `GET /api/v1/governance/retention/policies`: List data retention schedules and legal hold flags.
- `POST /api/v1/governance/retention/legal-hold`: Apply or release a legal hold on a data retention policy.
- `GET /api/v1/governance/dashboard`: Real-time aggregated governance dashboard metrics.

---

## 2. Database Schema (Migration 075)

Phase 45 introduces Schema Migration 075 (`075_m430_centralized_audit_governance`), expanding total database tables to **644**:

```sql
-- 1. enterprise_audit_events
CREATE TABLE IF NOT EXISTS enterprise_audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_reference TEXT UNIQUE NOT NULL,
    event_category TEXT NOT NULL CHECK(event_category IN (
        'AUTHENTICATION', 'STUDENT_ADMISSION', 'FINANCE', 'HR',
        'OPERATIONS', 'SECURITY_WELFARE', 'ADMINISTRATION', 'DATA_GOVERNANCE', 'SYSTEM'
    )),
    event_type TEXT NOT NULL,
    actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    actor_username TEXT,
    actor_role TEXT,
    institution_id INTEGER DEFAULT 1,
    campus_id INTEGER DEFAULT 1,
    module TEXT NOT NULL,
    action TEXT NOT NULL,
    affected_entity_type TEXT,
    affected_entity_id TEXT,
    record_reference TEXT,
    outcome TEXT NOT NULL DEFAULT 'SUCCESS' CHECK(outcome IN ('SUCCESS', 'FAILURE', 'WARNING', 'DENIED')),
    reason TEXT,
    ip_address TEXT,
    user_agent TEXT,
    source_interface TEXT DEFAULT 'API',
    correlation_id TEXT,
    workflow_id TEXT,
    transaction_reference TEXT,
    before_state_json TEXT,
    after_state_json TEXT,
    metadata_json TEXT,
    previous_event_hash TEXT,
    event_hash TEXT NOT NULL,
    is_tamper_flagged INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. audit_change_history
CREATE TABLE IF NOT EXISTS audit_change_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_event_id INTEGER REFERENCES enterprise_audit_events(id) ON DELETE CASCADE,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    field_name TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    is_sensitive INTEGER DEFAULT 0,
    is_masked INTEGER DEFAULT 0,
    changed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    change_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. data_classification_catalog
CREATE TABLE IF NOT EXISTS data_classification_catalog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    field_name TEXT NOT NULL,
    classification_tier TEXT NOT NULL CHECK(classification_tier IN ('Public', 'Internal', 'Confidential', 'Highly Restricted')),
    data_category TEXT NOT NULL,
    masking_rule TEXT DEFAULT 'NONE' CHECK(masking_rule IN ('NONE', 'PARTIAL_PHONE', 'PARTIAL_EMAIL', 'REDACT_FULL', 'HASH')),
    is_encrypted_at_rest INTEGER DEFAULT 0,
    owner_department TEXT DEFAULT 'EXEC_ADMIN',
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(entity_type, field_name)
);

-- 4. data_quality_rules
CREATE TABLE IF NOT EXISTS data_quality_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_code TEXT UNIQUE NOT NULL,
    rule_name TEXT NOT NULL,
    target_module TEXT NOT NULL,
    target_entity TEXT NOT NULL,
    issue_type TEXT NOT NULL CHECK(issue_type IN ('MISSING_REQUIRED', 'INVALID_FORMAT', 'DUPLICATE_RECORD', 'ORPHANED_REFERENCE', 'INVALID_TRANSITION', 'OUTDATED_MASTER')),
    severity TEXT NOT NULL CHECK(severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    rule_logic_json TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    responsible_role TEXT DEFAULT 'Data Steward',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. data_quality_issues
CREATE TABLE IF NOT EXISTS data_quality_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_reference TEXT UNIQUE NOT NULL,
    rule_id INTEGER REFERENCES data_quality_rules(id) ON DELETE SET NULL,
    target_module TEXT NOT NULL,
    target_entity TEXT NOT NULL,
    record_id TEXT NOT NULL,
    record_reference TEXT,
    issue_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    detected_value TEXT,
    resolution_status TEXT NOT NULL DEFAULT 'OPEN' CHECK(resolution_status IN ('OPEN', 'INVESTIGATING', 'CORRECTED', 'FALSE_POSITIVE', 'WAIVED')),
    resolution_notes TEXT,
    resolved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

-- 6. data_retention_policies
CREATE TABLE IF NOT EXISTS data_retention_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_code TEXT UNIQUE NOT NULL,
    category_name TEXT NOT NULL,
    target_module TEXT NOT NULL,
    target_entity TEXT NOT NULL,
    retention_period_months INTEGER NOT NULL DEFAULT 36,
    policy_effective_date DATE NOT NULL,
    archival_action TEXT NOT NULL DEFAULT 'ARCHIVE_COLD' CHECK(archival_action IN ('ARCHIVE_COLD', 'PURGE', 'ANONYMIZE', 'FLAG_REVIEW')),
    legal_hold_active INTEGER DEFAULT 0,
    legal_hold_reason TEXT,
    review_frequency_months INTEGER DEFAULT 12,
    last_reviewed_at TIMESTAMP,
    approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. data_retention_action_logs
CREATE TABLE IF NOT EXISTS data_retention_action_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_id INTEGER REFERENCES data_retention_policies(id) ON DELETE CASCADE,
    action_type TEXT NOT NULL CHECK(action_type IN ('LEGAL_HOLD_APPLIED', 'LEGAL_HOLD_RELEASED', 'RETENTION_EVALUATED', 'ARCHIVE_EXECUTED', 'PURGE_EXECUTED', 'POLICY_REVIEWED')),
    affected_records_count INTEGER DEFAULT 0,
    performed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 3. RBAC Permissions Matrix

| Permission Name | Module | Description | Authorized Roles |
| :--- | :--- | :--- | :--- |
| `audit.view` | `audit` | View centralized audit trail and timelines | Super Admin, Director, Auditor, Compliance Officer |
| `audit.export` | `audit` | Export audit trail logs (CSV, HTML, JSON) | Super Admin, Compliance Officer, Auditor |
| `audit.verify` | `audit` | Execute cryptographic hash chain verification | Super Admin, Compliance Officer, Lead Auditor |
| `governance.view` | `governance` | View classifications, quality scores, policies | Super Admin, Warden, Finance Officer, HR Head |
| `governance.manage`| `governance` | Configure classifications, quality rules, retention | Super Admin, Data Protection Officer |
| `governance.legal_hold`| `governance` | Place/release legal and investigation holds | Super Admin, Institutional Legal Counsel |
| `governance.quality_resolve`| `governance` | Investigate and resolve data quality anomalies | Data Stewards, Department Heads, Wardens |
