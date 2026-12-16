# REST API Reference: Document, Certificate & Digital Verification Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Module 4.14*

---

## 1. Document Management Endpoints (`/api/v1/documents`)

### 1.1 Category Taxonomies
- `GET /api/v1/documents/categories`: List document categories.
  - Query params: `owner_type` (Student, Employee, etc.), `is_active` (boolean).
- `POST /api/v1/documents/categories`: Create a new category (Admin only).
  - Body: `DocumentCategoryCreate`. Status: 201 Created.
- `PUT /api/v1/documents/categories/{cat_id}`: Update category metadata.

### 1.2 Document Master Registry
- `GET /api/v1/documents`: List documents with multi-parameter filtering and role-based access scoping.
  - Query params: `category_id`, `owner_type`, `owner_id`, `verification_status`, `status`, `sensitivity_level`, `search`.
- `POST /api/v1/documents`: Register a new document and initial version 1.0.
  - Body: `DocumentRegisterCreate`. Status: 201 Created.
- `GET /api/v1/documents/{doc_id}`: Retrieve detailed document record with current version metadata.
- `PUT /api/v1/documents/{doc_id}`: Update document title, category, sensitivity, or tags.

### 1.3 Versions & Secure Download
- `POST /api/v1/documents/{doc_id}/versions`: Register a new immutable version (v2.0, etc.).
  - Body: `DocumentVersionCreate`. Status: 201 Created.
- `GET /api/v1/documents/{doc_id}/versions`: Retrieve all historical versions.
- `GET /api/v1/documents/{doc_id}/download`: Authenticated file download stream.
  - Query params: `version_id` (optional; defaults to current version).
  - Enforces RBAC / Ownership / Active Grant check server-side.

### 1.4 Verification & Approvals
- `POST /api/v1/documents/verify`: Submit document verification review.
  - Body: `DocumentVerificationCreate` (`Under_Verification`, `Verified`, `Rejected`, `Requires_Correction`).
- `GET /api/v1/documents/{doc_id}/verifications`: Verification history and verifier notes.
- `POST /api/v1/documents/approvals`: Create multi-level approval step.
- `GET /api/v1/documents/approvals`: List approval steps.
- `PUT /api/v1/documents/approvals/{approval_id}/action`: Action approval (`Approved`, `Rejected`, `Returned_For_Correction`). Enforces Maker-Checker SoD.

### 1.5 Access Grants
- `POST /api/v1/documents/grants`: Grant user or role-based temporary access.
- `GET /api/v1/documents/{doc_id}/grants`: List active grants for a document.
- `PUT /api/v1/documents/grants/{grant_id}/revoke`: Revoke an active access grant.

### 1.6 Retention, Expiry & Disposal
- `POST /api/v1/documents/evaluate-expiries`: Evaluate upcoming 30-day expiries and mark expired records.
- `GET /api/v1/documents/retention-policies`: List statutory retention policies.
- `POST /api/v1/documents/retention-policies`: Create retention policy.
- `GET /api/v1/documents/disposal-requests`: List disposal requests.
- `POST /api/v1/documents/disposal-requests`: Submit disposal request.
- `PUT /api/v1/documents/disposal-requests/{disp_id}/action`: Approve/execute disposal (Maker-Checker enforced).

### 1.7 Telemetry & Reports
- `GET /api/v1/documents/dashboard/metrics`: Executive operational and verification metrics.
- `GET /api/v1/documents/reports/{report_name}`: Retrieve data for any of the 18 operational reports.

---

## 2. Certificate Endpoints (`/api/v1/certificates`)

### 2.1 Signatories & Templates
- `GET /api/v1/certificates/signatories`: List authorized certificate signatories.
- `POST /api/v1/certificates/signatories`: Register new signatory.
- `PUT /api/v1/certificates/signatories/{sig_id}`: Update signatory status/credentials.
- `GET /api/v1/certificates/templates`: List certificate templates.
- `GET /api/v1/certificates/templates/{tpl_id}`: Get single template.
- `POST /api/v1/certificates/templates`: Create new template.
- `PUT /api/v1/certificates/templates/{tpl_id}`: Update template.

### 2.2 Certificate Lifecycle
- `GET /api/v1/certificates`: List issued certificates (student-filtered for resident role).
- `POST /api/v1/certificates/generate`: Generate and issue official certificate.
  - Body: `CertificateGenerateCreate`. Status: 201 Created.
- `GET /api/v1/certificates/{cert_id}`: Retrieve single certificate details.
- `PUT /api/v1/certificates/{cert_id}/revoke`: Revoke certificate with justification.

### 2.3 Public Digital Verification (Zero Auth Required)
- `GET /api/v1/certificates/verify/{verification_code}`: Public digital verification endpoint.
  - Response: `PublicCertificateVerificationResponse`.
  - Minimal disclosure: Certificate Number, Type, Recipient Name, Issuing Institution, Issue Date, Validity Status, Verification Timestamp.
  - Completely hides student roll numbers, transaction IDs, grades, or private medical details.

### 2.4 Self-Service Certificate Requests
- `GET /api/v1/certificates/requests`: List requests (scoped to current user for students).
- `POST /api/v1/certificates/requests`: Submit request for certificate.
- `PUT /api/v1/certificates/requests/{req_id}/action`: Approve (auto-generates certificate) or Reject request.
