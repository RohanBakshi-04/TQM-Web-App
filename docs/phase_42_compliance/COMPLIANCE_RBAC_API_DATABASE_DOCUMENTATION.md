# COMPLIANCE RBAC, API & DATABASE DOCUMENTATION

**Module Code:** M4.27  
**Audience:** Backend Engineers, Security Architects, Database Administrators  

---

## 1. DATABASE SCHEMA ARCHITECTURE (MIGRATION 072)

Module 4.27 introduces 8 normalized tables expanding total database tables to **628**:

```
compliance_frameworks (1) ──< compliance_requirements (3) ──< compliance_evidence_records (4)
                                    │                │
                                    │                └──< regulatory_deadlines (8)
                                    │
                                    ├──< compliance_audit_assessments (6) >── compliance_audits (5)
                                    │                                                 │
                                    │                                                 └──> tqm_quality_audits (Phase 41)
                                    │
                                    ├──< compliance_risks (7)
                                    │
                                    └──> tqm_nonconformities (Phase 41)
```

### Table 1: `compliance_frameworks`
Primary framework definitions.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `framework_code` TEXT UNIQUE NOT NULL
- `framework_name` TEXT NOT NULL
- `issuing_authority` TEXT NOT NULL
- `jurisdiction` TEXT NOT NULL
- `scope` TEXT NOT NULL CHECK(scope IN ('Institution_Wide', 'Hostel', 'Department', 'Facility'))
- `institution_id` INTEGER DEFAULT 1
- `is_mandatory` INTEGER DEFAULT 1
- `status` TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Draft', 'Active', 'Under_Review', 'Superseded', 'Archived'))
- `description` TEXT
- `created_at` / `updated_at` TIMESTAMP

### Table 2: `compliance_categories`
17 standardized compliance categories.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `category_code` TEXT UNIQUE NOT NULL
- `category_name` TEXT NOT NULL
- `description` TEXT
- `applicable_department` TEXT
- `display_order` INTEGER DEFAULT 0
- `is_active` INTEGER DEFAULT 1
- `created_at` TIMESTAMP

### Table 3: `compliance_requirements`
Centralized compliance register.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `requirement_code` TEXT UNIQUE NOT NULL
- `framework_id` INTEGER NOT NULL REFERENCES compliance_frameworks(id) ON DELETE CASCADE
- `category_id` INTEGER NOT NULL REFERENCES compliance_categories(id)
- `title` TEXT NOT NULL
- `description` TEXT NOT NULL
- `authority_source_reference` TEXT
- `responsible_department_id` INTEGER REFERENCES departments(id)
- `compliance_owner_id` INTEGER REFERENCES users(id)
- `institution_id` INTEGER DEFAULT 1
- `campus_id` INTEGER
- `hostel_id` INTEGER REFERENCES hostels(id)
- `applicability_status` TEXT NOT NULL DEFAULT 'Applicable' CHECK(applicability_status IN ('Applicable', 'Not_Applicable', 'Under_Review', 'Conditional'))
- `not_applicable_justification` TEXT
- `current_status` TEXT NOT NULL DEFAULT 'Not_Assessed' CHECK(current_status IN ('Not_Assessed', 'Applicable', 'Not_Applicable', 'In_Progress', 'Compliant', 'Partially_Compliant', 'Non_Compliant', 'Under_Review', 'Evidence_Pending'))
- `risk_level` TEXT NOT NULL DEFAULT 'Medium' CHECK(risk_level IN ('Low', 'Medium', 'High', 'Critical'))
- `effective_date` TEXT NOT NULL
- `due_date` TEXT
- `review_frequency_months` INTEGER DEFAULT 12
- `last_reviewed_date` TEXT
- `next_review_date` TEXT
- `evidence_requirements_summary` TEXT
- `notes_and_history` TEXT
- `created_at` / `updated_at` TIMESTAMP

### Table 4: `compliance_evidence_records`
Submitted compliance evidence and verification tracking.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `evidence_code` TEXT UNIQUE NOT NULL
- `requirement_id` INTEGER NOT NULL REFERENCES compliance_requirements(id) ON DELETE CASCADE
- `document_id` INTEGER REFERENCES documents(id)
- `evidence_type` TEXT NOT NULL CHECK(evidence_type IN ('Policy_Document', 'Certificate', 'Inspection_Report', 'Audit_Report', 'Approval_Record', 'Training_Record', 'Maintenance_Record', 'Financial_Record', 'Safety_Record', 'CAPA_Evidence', 'Photograph_Attachment', 'Other'))
- `title` TEXT NOT NULL
- `description` TEXT
- `file_path` TEXT
- `uploaded_by_user_id` INTEGER NOT NULL REFERENCES users(id)
- `submission_date` TEXT NOT NULL
- `verification_status` TEXT NOT NULL DEFAULT 'Pending' CHECK(verification_status IN ('Pending', 'Verified', 'Rejected', 'Expired'))
- `verified_by_user_id` INTEGER REFERENCES users(id)
- `verified_at` TIMESTAMP
- `verification_notes` TEXT
- `expiry_date` TEXT
- `version_number` TEXT DEFAULT '1.0'
- `is_confidential` INTEGER DEFAULT 0
- `created_at` / `updated_at` TIMESTAMP

### Table 5: `compliance_audits`
Statutory compliance audits linked with Phase 41 TQM quality audits.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `audit_code` TEXT UNIQUE NOT NULL
- `tqm_audit_id` INTEGER REFERENCES tqm_quality_audits(id)
- `framework_id` INTEGER REFERENCES compliance_frameworks(id)
- `audit_title` TEXT NOT NULL
- `audit_scope` TEXT NOT NULL
- `lead_auditor_id` INTEGER NOT NULL REFERENCES users(id)
- `department_id` INTEGER REFERENCES departments(id)
- `hostel_id` INTEGER REFERENCES hostels(id)
- `scheduled_start_date` TEXT NOT NULL
- `scheduled_end_date` TEXT NOT NULL
- `actual_completion_date` TEXT
- `audit_status` TEXT NOT NULL DEFAULT 'Scheduled' CHECK(audit_status IN ('Planned', 'Scheduled', 'In_Progress', 'Under_Review', 'Completed', 'Approved', 'Cancelled'))
- `overall_compliance_rating` TEXT CHECK(overall_compliance_rating IN ('Satisfactory', 'Needs_Improvement', 'Unsatisfactory', 'Critical_Gaps'))
- `findings_summary` TEXT
- `total_requirements_assessed` INTEGER DEFAULT 0
- `compliant_count` INTEGER DEFAULT 0
- `non_compliant_count` INTEGER DEFAULT 0
- `approved_by_user_id` INTEGER REFERENCES users(id)
- `created_at` / `updated_at` TIMESTAMP

### Table 6: `compliance_audit_assessments`
Requirement-level audit evaluations and findings.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `compliance_audit_id` INTEGER NOT NULL REFERENCES compliance_audits(id) ON DELETE CASCADE
- `requirement_id` INTEGER NOT NULL REFERENCES compliance_requirements(id)
- `assessed_status` TEXT NOT NULL CHECK(assessed_status IN ('Compliant', 'Partially_Compliant', 'Non_Compliant', 'Not_Applicable', 'Observation'))
- `finding_type` TEXT NOT NULL DEFAULT 'None' CHECK(finding_type IN ('None', 'Observation', 'Minor_Gap', 'Major_Noncompliance', 'Critical_Breach'))
- `finding_description` TEXT
- `evidence_verified_notes` TEXT
- `linked_tqm_nonconformity_id` INTEGER REFERENCES tqm_nonconformities(id)
- `assessed_by_user_id` INTEGER NOT NULL REFERENCES users(id)
- `assessed_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### Table 7: `compliance_risks`
Quantitative risk register ($5 \times 5$ matrix).
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `risk_code` TEXT UNIQUE NOT NULL
- `requirement_id` INTEGER REFERENCES compliance_requirements(id)
- `risk_title` TEXT NOT NULL
- `risk_description` TEXT NOT NULL
- `likelihood` INTEGER NOT NULL CHECK(likelihood BETWEEN 1 AND 5)
- `impact` INTEGER NOT NULL CHECK(impact BETWEEN 1 AND 5)
- `inherent_risk_score` INTEGER NOT NULL
- `inherent_risk_level` TEXT NOT NULL CHECK(inherent_risk_level IN ('Low', 'Medium', 'High', 'Critical'))
- `risk_owner_id` INTEGER NOT NULL REFERENCES users(id)
- `department_id` INTEGER REFERENCES departments(id)
- `existing_controls` TEXT
- `proposed_mitigation` TEXT
- `target_mitigation_date` TEXT
- `residual_likelihood` INTEGER CHECK(residual_likelihood BETWEEN 1 AND 5)
- `residual_impact` INTEGER CHECK(residual_impact BETWEEN 1 AND 5)
- `residual_risk_score` INTEGER
- `residual_risk_level` TEXT CHECK(residual_risk_level IN ('Low', 'Medium', 'High', 'Critical'))
- `status` TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open', 'Mitigating', 'Residual_Accepted', 'Closed'))
- `review_history` TEXT
- `created_at` / `updated_at` TIMESTAMP

### Table 8: `regulatory_deadlines`
Expiration tracking and task dispatching.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `deadline_code` TEXT UNIQUE NOT NULL
- `requirement_id` INTEGER NOT NULL REFERENCES compliance_requirements(id) ON DELETE CASCADE
- `item_type` TEXT NOT NULL CHECK(item_type IN ('Certificate_Expiry', 'License_Renewal', 'Safety_Inspection', 'Periodic_Audit', 'Policy_Review', 'Contract_Renewal', 'Training_Renewal', 'Statutory_Submission', 'Other'))
- `title` TEXT NOT NULL
- `description` TEXT
- `due_date` TEXT NOT NULL
- `reminder_lead_days` INTEGER DEFAULT 30
- `responsible_owner_id` INTEGER NOT NULL REFERENCES users(id)
- `department_id` INTEGER REFERENCES departments(id)
- `status` TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'In_Progress', 'Renewed', 'Overdue', 'Waived'))
- `completion_date` TEXT
- `linked_task_id` INTEGER REFERENCES task_records(id)
- `notification_sent` INTEGER DEFAULT 0
- `escalated` INTEGER DEFAULT 0
- `created_at` / `updated_at` TIMESTAMP

---

## 2. RBAC PERMISSIONS

Module 4.27 registers 6 granular permissions in `permissions` table:
1. `compliance.admin`: Full administrative control over frameworks, registers, and audits.
2. `compliance.manage`: Manage compliance requirements, update statuses, submit evidence.
3. `compliance.view`: Read-only access to register, calendar, and dashboards.
4. `compliance.audit`: Schedule, conduct, and score statutory compliance audits.
5. `compliance.evidence.verify`: Verify, approve, or reject compliance evidence documentation.
6. `compliance.risk.manage`: Register, evaluate, and mitigate institutional compliance risks.

---

## 3. COMPLETE REST API ROUTE DIRECTORY

| Method | Endpoint | Description | Role / Permission |
|:---|:---|:---|:---|
| `GET` | `/api/v1/compliance/frameworks` | List regulatory frameworks | Authenticated (`compliance.view`) |
| `GET` | `/api/v1/compliance/frameworks/{id}` | Get framework details | Authenticated (`compliance.view`) |
| `POST`| `/api/v1/compliance/frameworks` | Create framework | Admin (`compliance.admin`) |
| `PUT` | `/api/v1/compliance/frameworks/{id}` | Update framework | Admin (`compliance.admin`) |
| `GET` | `/api/v1/compliance/categories` | List 17 compliance categories | Authenticated (`compliance.view`) |
| `GET` | `/api/v1/compliance/requirements` | List compliance register entries | Authenticated (`compliance.view`) |
| `GET` | `/api/v1/compliance/requirements/{id}` | Get requirement details & evidence count | Authenticated (`compliance.view`) |
| `POST`| `/api/v1/compliance/requirements` | Add compliance requirement | Admin (`compliance.manage`) |
| `PUT` | `/api/v1/compliance/requirements/{id}` | Update requirement & applicability | Admin (`compliance.manage`) |
| `GET` | `/api/v1/compliance/evidence` | List evidence (confidential masked) | Authenticated (`compliance.view`) |
| `POST`| `/api/v1/compliance/evidence` | Submit compliance evidence | Authenticated (`compliance.manage`) |
| `PUT` | `/api/v1/compliance/evidence/{id}/verify`| Verify/Approve/Reject evidence | Reviewer (`compliance.evidence.verify`) |
| `GET` | `/api/v1/compliance/audits` | List statutory compliance audits | Authenticated (`compliance.view`) |
| `GET` | `/api/v1/compliance/audits/{id}` | Get audit with all requirement findings | Authenticated (`compliance.view`) |
| `POST`| `/api/v1/compliance/audits` | Schedule audit (links TQM audit) | Auditor / Admin (`compliance.audit`) |
| `PUT` | `/api/v1/compliance/audits/{id}` | Conclude audit with overall rating | Auditor / Admin (`compliance.audit`) |
| `POST`| `/api/v1/compliance/audits/{id}/assessments` | Record finding (auto-creates TQM NC) | Auditor (`compliance.audit`) |
| `GET` | `/api/v1/compliance/risks` | List risk register ($5 \times 5$ matrix) | Authenticated (`compliance.view`) |
| `GET` | `/api/v1/compliance/risks/{id}` | Get risk record | Authenticated (`compliance.view`) |
| `POST`| `/api/v1/compliance/risks` | Register compliance risk | Admin (`compliance.risk.manage`) |
| `PUT` | `/api/v1/compliance/risks/{id}` | Mitigate risk / compute residual score | Admin (`compliance.risk.manage`) |
| `GET` | `/api/v1/compliance/deadlines` | List deadlines & upcoming renewals | Authenticated (`compliance.view`) |
| `POST`| `/api/v1/compliance/deadlines` | Create deadline (dispatches Task) | Admin (`compliance.manage`) |
| `PUT` | `/api/v1/compliance/deadlines/{id}` | Renew deadline / record completion | Admin (`compliance.manage`) |
| `GET` | `/api/v1/compliance/calendar` | Unified compliance calendar | Authenticated (`compliance.view`) |
| `GET` | `/api/v1/compliance/dashboard` | Executive KPI dashboard | Authenticated (`compliance.view`) |
