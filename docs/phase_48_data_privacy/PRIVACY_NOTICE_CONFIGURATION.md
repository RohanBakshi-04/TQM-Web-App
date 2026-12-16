# Privacy Notice Configuration & Publication Manual
## Hostel Management System (HMS) — Module 4.33

---

### 1. Notice Versioning Architecture

The HMS Privacy Notice framework allows institutional legal counsels and data protection officers to draft, publish, and version-control privacy notices without code modifications:
- Table: `privacy_notices`
- Notice Identifier: `notice_code` (e.g. `NOT-2026-001`, `NOT-2026-002`)
- Lifecycle States: `DRAFT` -> `ACTIVE` -> `SUPERSEDED` / `ARCHIVED`
- When a new notice is published with `status = 'ACTIVE'`, all existing active notices automatically transition to `SUPERSEDED`.

---

### 2. Mandatory Content Sections in Institutional Notices

1. **Identity and Contact Details of the Data Controller**:
   - Institutional registrar, data protection officer email, and grievance officer address.
2. **Purposes of Data Processing & Legal Bases**:
   - Explicit breakdown of what data is collected for boarding contracts, statutory tax reporting, campus security, and consent-based activities.
3. **Recipient Categories & External Disclosures**:
   - Police/FRRO authorities, accredited hospitals, payment gateways, and statutory auditors.
4. **Data Retention Periods & Archival Schedules**:
   - Clear disclosure of retention lifetimes (e.g. 7 years for financial records, 5 years for academic records post-graduation).
5. **Data Subject Rights (DSR)**:
   - Instructions on how to file Access, Rectification, Portability, and Erasure requests via the portal.
6. **Security Safeguards**:
   - Role-based access controls, data encryption at rest, and periodic vulnerability reviews.

---

### 3. User Acknowledgment Protocol

When `requires_acknowledgment = 1`:
- Upon login, unacknowledged users receive a portal prompt displaying the markdown contents of the latest active notice.
- Acknowledgment submission records:
  - `user_id`
  - `notice_id`
  - `acknowledged_at` (Timestamp)
  - `ip_address`
  - `user_agent`
