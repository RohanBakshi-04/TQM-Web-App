# Database Schema Reference: Document & Certificate Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Migration 059 (`059_m414_documents_certificates_verification`)*

---

## 1. Schema Summary

Migration 059 introduced 14 dedicated relational tables designed with strict referential integrity, check constraints, indexes, and full SQLite compatibility.

```
+-----------------------------------+        +-----------------------------------+
|       document_categories         |        |       certificate_signatories     |
+-----------------------------------+        +-----------------------------------+
| id (PK)                           |        | id (PK)                           |
| category_code (UQ)                |        | signatory_code (UQ)               |
| name, description                 |        | name, designation, department     |
| owner_type, sensitivity_level     |        | digital_key_fingerprint           |
| default_retention_years           |        | permitted_categories, is_active   |
+-----------------+-----------------+        +-----------------+-----------------+
                  |                                            |
                  | 1:N                                        | 1:N
                  v                                            v
+-----------------+-----------------+        +-----------------+-----------------+
|            documents              |        |      certificate_templates        |
+-----------------------------------+        +-----------------------------------+
| id (PK)                           |        | id (PK)                           |
| document_code (UQ)                |        | template_code (UQ)                |
| category_id (FK)                  |        | name, certificate_category        |
| title, document_type              |        | body_template, default_signatory  |
| owner_type, owner_id              |        | default_validity_days             |
| status, verification_status       |        +-----------------+-----------------+
| sensitivity_level, expiry_date    |                          |
+--------+------------------+-------+                          | 1:N
         |                  |                                  v
     1:N |              1:N |                +-----------------+-----------------+
         v                  v                |          certificates             |
+--------+--------+  +------+-------+        +-----------------------------------+
|document_versions|  | verifications|        | id (PK)                           |
+-----------------+  +--------------+        | certificate_number (UQ)           |
| id (PK)         |  | id (PK)      |        | template_id (FK), signatory_id    |
| document_id(FK) |  | status       |        | verification_code (UQ)            |
| version_number  |  | verified_at  |        | issue_date, expiry_date, status   |
| file_hash_sha256|  +--------------+        +-----------------+-----------------+
+-----------------+                                            | 1:N
                                                               v
                                             +-----------------+-----------------+
                                             |  certificate_verification_logs    |
                                             +-----------------------------------+
                                             | id (PK)                           |
                                             | certificate_id (FK)               |
                                             | verification_code, ip_address     |
                                             | verification_result, verified_at  |
                                             +-----------------------------------+
```

---

## 2. Table Specifications

### 2.1 `document_categories`
Taxonomy classification for institutional records.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `category_code`: TEXT NOT NULL UNIQUE (e.g. `CAT-STU-ADM`, `CAT-FIN-INV`)
- `name`: TEXT NOT NULL
- `description`: TEXT DEFAULT ''
- `owner_type`: TEXT CHECK in (`Student`, `Employee`, `Institutional`, `Financial`, `Vendor`, `General`)
- `sensitivity_level`: TEXT DEFAULT 'Internal' CHECK in (`Public`, `Internal`, `Restricted`, `Confidential`)
- `default_retention_years`: INTEGER DEFAULT 7 CHECK >= 1
- `requires_verification`: INTEGER DEFAULT 1 CHECK in (0, 1)
- `is_active`: INTEGER DEFAULT 1 CHECK in (0, 1)

### 2.2 `documents`
Master registry for all institutional and resident documents.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `document_code`: TEXT NOT NULL UNIQUE (e.g. `DOC-2026-XXXXXXXX`)
- `title`: TEXT NOT NULL
- `category_id`: INTEGER NOT NULL REFERENCES `document_categories(id)` ON DELETE RESTRICT
- `document_type`: TEXT NOT NULL
- `owner_type`: TEXT CHECK in (`Student`, `Employee`, `Institutional`, `Financial`, `Vendor`, `General`)
- `owner_id`: INTEGER NOT NULL
- `status`: TEXT DEFAULT 'Active' CHECK in (`Active`, `Archived`, `Disposed`, `On_Hold`)
- `verification_status`: TEXT DEFAULT 'Submitted' CHECK in (`Not_Submitted`, `Submitted`, `Pending_Review`, `Under_Verification`, `Verified`, `Rejected`, `Requires_Correction`, `Expired`, `Archived`)
- `sensitivity_level`: TEXT DEFAULT 'Internal' CHECK in (`Public`, `Internal`, `Restricted`, `Confidential`)
- `expiry_date`: TEXT NULL (YYYY-MM-DD)
- `tags`: TEXT DEFAULT ''
- `created_by_user_id`: INTEGER NOT NULL REFERENCES `users(id)` ON DELETE RESTRICT

### 2.3 `document_versions`
Cryptographically secured version store.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `document_id`: INTEGER NOT NULL REFERENCES `documents(id)` ON DELETE CASCADE
- `version_number`: INTEGER NOT NULL CHECK >= 1
- `version_label`: TEXT DEFAULT 'v1.0'
- `file_name`: TEXT NOT NULL
- `file_path`: TEXT NOT NULL
- `file_size`: INTEGER NOT NULL CHECK >= 0
- `mime_type`: TEXT DEFAULT 'application/pdf'
- `file_hash_sha256`: TEXT NOT NULL
- `uploaded_by_user_id`: INTEGER NOT NULL REFERENCES `users(id)` ON DELETE RESTRICT
- `is_current`: INTEGER DEFAULT 1 CHECK in (0, 1)
- UNIQUE(`document_id`, `version_number`)

### 2.4 `certificates`
Official issued certificates.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `certificate_number`: TEXT NOT NULL UNIQUE (e.g. `CERT-RES-2026-XXXXXX`)
- `certificate_type`: TEXT NOT NULL
- `template_id`: INTEGER NOT NULL REFERENCES `certificate_templates(id)` ON DELETE RESTRICT
- `owner_type`: TEXT CHECK in (`Student`, `Employee`, `General`)
- `owner_id`: INTEGER NOT NULL
- `recipient_name`: TEXT NOT NULL
- `signatory_id`: INTEGER NOT NULL REFERENCES `certificate_signatories(id)` ON DELETE RESTRICT
- `verification_code`: TEXT NOT NULL UNIQUE (e.g. `V-XXXXXXXXXXXX`)
- `verification_url`: TEXT NOT NULL
- `status`: TEXT DEFAULT 'Active' CHECK in (`Draft`, `Active`, `Revoked`, `Expired`, `Superseded`)
- `revocation_reason`: TEXT DEFAULT ''
- `issued_by_user_id`: INTEGER NOT NULL REFERENCES `users(id)` ON DELETE RESTRICT

### 2.5 Remaining Tables
- `document_verifications`: Assessment logs and verifier checklist notes.
- `document_approvals`: Multi-level review steps with Maker-Checker tracking.
- `document_access_grants`: User and role-scoped revocable sharing permissions.
- `certificate_signatories`: Authorized credentialed signatories.
- `certificate_templates`: Templatized certificate layout definitions.
- `certificate_verification_logs`: Audit trail of every public verification attempt.
- `certificate_requests`: Self-service student/staff issuance requests.
- `document_retention_policies`: Statutory lifecycle retention rules.
- `document_disposal_requests`: Controlled destruction/purge authorizations.
- `document_audit_logs`: Detailed operational access and modification logs.
