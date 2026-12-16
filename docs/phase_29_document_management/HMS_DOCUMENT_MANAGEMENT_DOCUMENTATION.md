# Module 4.14: Document, Certificate & Digital Verification Management Documentation
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / 60-Prompt Roadmap*
*Course Reference: BBAT104 - Fundamentals of Total Quality Management (TQM)*
*Quality Objective: Q05 - Zero-Defect Document Lifecycle, Cryptographic Verification & Auditable Archival Control*

---

## 1. Executive Overview

The **Document, Certificate & Digital Verification Management Module** (Module 4.14 / Phase 29) provides a centralized, secure, multi-tenant document repository and cryptographic digital verification architecture for the Hostel Management System. 

It addresses institutional compliance, statutory student and employee record preservation, paperless document workflows, and verifiable digital certificate issuance.

### Key Capabilities
- **Centralized Master Registry**: Unified metadata indexing across Student, Employee, Institutional, Financial, and Vendor document taxonomies.
- **Strict Version Control & Cryptographic Hashing**: Immutable version history preserving original SHA-256 digests, file dimensions, MIME classifications, and chronological change summaries without overwriting historical records.
- **Multi-Level Verification & Review**: Configurable verification workflows with status transitions (`Submitted`, `Under_Verification`, `Verified`, `Rejected`, `Requires_Correction`, `Expired`), recording verifier identity, checklist notes, and corrective instructions.
- **Maker-Checker Separation of Duties (SoD)**: Enforces that creators cannot approve their own Confidential or Restricted documents.
- **Controlled Certificate Generation Engine**: Prerequisite-checked issuance of 12+ certificate types (Residency, Bonafide, No-Dues, Fee Payment, Sports Participation, Conduct, Employment, Service).
- **Public QR Digital Verification**: High-integrity, unauthenticated public verification endpoint enforcing strict minimal data disclosure without revealing private student or financial details.
- **Statutory Retention, Expiry & Archival Control**: Policy-governed lifecycle management, proactive 30-day expiry alerting, legal hold enforcement, and dual-authorization disposal workflows.

---

## 2. Architectural Structure

```
                                  +------------------------------------+
                                  |    Student / Employee / Admin UI   |
                                  +-----------------+------------------+
                                                    |
                                                    v
                                  +-----------------+------------------+
                                  |     FastAPI REST API Routing       |
                                  |  /api/v1/documents & certificates  |
                                  +-----------------+------------------+
                                                    |
                                                    v
                                  +-----------------+------------------+
                                  |         DocumentService            |
                                  |  (RBAC, Maker-Checker, Checklists) |
                                  +--------+------------------+--------+
                                           |                  |
                    +----------------------+                  +-----------------------+
                    |                                                                 |
                    v                                                                 v
+-------------------+------------------+                             +----------------+------------------+
|      SQLite 3 Relational Storage     |                             |     Protected File Storage        |
|  (14 Module Tables, Invariant-Safe)  |                             | data/uploads/documents/{year}/... |
+--------------------------------------+                             +-----------------------------------+
```

---

## 3. Core Functional Workflows

### 3.1 Document Ingestion & Storage Security
1. Client submits registration payload with category classification and sensitivity metadata.
2. System validates category existence and owner existence (Student ID or Employee ID).
3. System sanitizes filename using `os.path.basename()` and strictly prevents directory traversal attacks (disallowing `..` or relative escapes).
4. System calculates SHA-256 hash of file content.
5. System registers base document record in `documents` and generates version 1.0 in `document_versions`.
6. Files are accessed via authenticated download streaming (`GET /api/v1/documents/{id}/download`), prohibiting direct public path traversal.

### 3.2 Verification Lifecycle
- **Submitted**: Document uploaded and queued for administrative or warden inspection.
- **Under_Verification**: Assigned official is reviewing seals, signatures, and stamps.
- **Requires_Correction**: Official requests student to re-upload clear or updated documents, providing structured correction notes.
- **Rejected**: Fraudulent, expired, or invalid document formally rejected with statutory justification.
- **Verified**: Fully approved and certified valid for institutional operations.

### 3.3 Certificate Generation & Issuance
1. Source record verification: For `No_Dues`, active fines and pending checkouts are verified to ensure NIL liability.
2. Template rendering: Dynamic placeholders (`{{recipient_name}}`, `{{owner_id}}`, `{{hostel_name}}`, `{{room_number}}`, `{{amount_rupees}}`) are safely substituted.
3. Unique verification token: Cryptographically secure verification code (`V-XXXXXXXXXXXX`) is stamped onto the certificate.
4. Signatory binding: Certificate is linked to an authorized active signatory with validated credentials.

### 3.4 Public QR Verification
- Scanning the certificate's QR code routes to `/api/v1/certificates/verify/{verification_code}`.
- Operates publicly without requiring user authentication.
- Implements strict minimal disclosure: exposes certificate number, type, issuing institution, recipient name, issue date, validity status, signatory name/title, and verification timestamp.
- Explicitly hides private student IDs, grades, financial ledger numbers, and medical notes.
- Records every verification request in `certificate_verification_logs` for anti-fraud auditing.

---

## 4. Operational Maintenance & Retention

- **Automated Expiry Sweeps**: Daily evaluation of documents expiring within 30 days to notify residents and trigger renewal workflows.
- **Retention Policies**: Category-specific statutory retention periods (Student Academic: 10 yrs, Financial: 8 yrs, Personnel: 20 yrs, Safety Licenses: 25 yrs).
- **Disposal Maker-Checker**: Controlled digital purging requiring independent requester and approver authorizations.
