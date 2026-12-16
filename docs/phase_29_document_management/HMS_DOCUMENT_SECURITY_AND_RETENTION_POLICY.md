# Security, Sensitivity & Document Retention Policy
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Module 4.14*

---

## 1. Information Classification & Sensitivity Levels

Institutional records are classified into four discrete sensitivity levels:
1. **Public**: General notices, hostel bylaws, code of conduct, mess schedules. Accessible without authorization grants.
2. **Internal**: Room layout plans, facility equipment manuals, operational guidelines. Visible to all authenticated staff and enrolled residents.
3. **Restricted**: Fee payment receipts, scholarship sanction letters, room inventory handovers, vendor SLAs. Access restricted to resource owners, administrators, and explicitly granted users.
4. **Confidential**: Student medical records, government identity proofs (Aadhaar, Passport), disciplinary inquiry files, staff employment agreements. Requires high-privilege administrative access or granular temporary grants. Creator-approver Maker-Checker rules strictly enforced.

---

## 2. Storage & File Security Specifications

- **Location**: Files reside in protected server storage (`data/uploads/documents/{year}/{category_code}/`), segregated outside the public static directory.
- **Path Traversal Prevention**: Input filenames are sanitized through `os.path.basename()` and paths containing relative references (`..`) are rejected with `HTTP 400 Bad Request`.
- **Integrity Validation**: SHA-256 cryptographic hashes are computed and recorded upon upload.
- **MIME & Extension Control**: Permitted extensions are restricted to `.pdf`, `.jpg`, `.jpeg`, `.png`, `.docx`, `.xlsx`. Executables and shell scripts (`.exe`, `.sh`, `.bat`, `.py`) are rejected.
- **Download Protection**: Direct static URLs are prohibited. All document access passes through `/api/v1/documents/{id}/download` which verifies RBAC and ownership.

---

## 3. Statutory Document Retention Schedule

| Category Code | Category Description | Owner Type | Retention Period | Post-Retention Action |
|---|---|---|---|---|
| `CAT-STU-ADM` | Student Admission Records | Student | 10 Years | Digital Archive |
| `CAT-STU-ID` | Student Identity Proofs | Student | 10 Years | Secure Digital Purge |
| `CAT-STU-MED` | Student Medical Disclosures | Student | 10 Years | Review Required |
| `CAT-STU-FIN` | Fee Receipts & Subsidies | Financial | 8 Years | Digital Archive |
| `CAT-EMP-ONB` | Employee Service Books | Employee | 20 Years | Review Required |
| `CAT-INS-LIC` | Fire NOC & Safety Approvals | Institutional | 25 Years | Permanent Archive |
| `CAT-VEN-AGR` | Vendor Service Contracts | Vendor | 10 Years | Digital Archive |

---

## 4. Controlled Disposal Protocol

1. System identifies documents exceeding statutory retention periods.
2. Department administrator submits a formal disposal request (`document_disposal_requests`).
3. System verifies absence of active legal holds (`legal_hold_supported`).
4. An independent administrator reviews and executes the disposal (Maker-Checker enforced).
5. Document status transitions to `Disposed` with an immutable entry in `document_audit_logs`.
