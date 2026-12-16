# HMS Portal Security, Privacy & Data Isolation Guide
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Hostel Management System (HMS) Enterprise Edition v2.4.0**

---

## 1. Security Architecture & Threat Model

### 1.1 Insecure Direct Object References (IDOR) Mitigation
- **Student Data Isolation**: The student identifier is never trusted from user-supplied URL path or query parameters for student users. Instead, `_resolve_student_id()` deterministically extracts `current_user["linked_student_id"]` from the cryptographically verified JWT payload and database link.
- If a student user sends `?student_id=4` while authenticated as student `1`, the server compares `requested_student_id != linked_student_id` and immediately raises `HTTP 403 Forbidden: Security Violation: You are not authorized to view another student's profile.`

### 1.2 Guardian Authorization & Scope Enforcement
- Guardians can only view telemetry for students linked via `student_guardian_relationships` with status `'Active'`.
- Any unverified guardian, revoked guardian, or unauthorized guardian attempting to access a student receives `HTTP 403 Forbidden`.
- Every field group in the response is gated by `guardian_access_scopes`. If a scope (e.g. `scope_attendance`) is disabled (0), the data is stripped from the payload and replaced with `{"scope_restricted": true}`.

### 1.3 Strict Confidentiality of Sensitive Records
- **Medical Records**: All clinic OPD visits, vital signs, prescriptions, and diagnoses are strictly omitted (`medical: None`) from guardian telemetry by default. They can only be accessed if `scope_medical_summary` is explicitly granted with recorded institutional consent.
- **Witness & Disciplinary Data**: Internal investigation records, witness statements, and confidential committee memos are completely excluded from both student and guardian portal responses.
- **Financial Ledgers**: General accounting ledgers, vendor payables, and institutional bank details are never exposed; only the resident's specific fee invoices and receipts are returned.

---

## 2. Comprehensive Audit Trail
All portal interactions are logged in `portal_access_logs`:
- **Captured Attributes**: `log_code`, `user_id`, `role`, `action`, `resource_type`, `resource_id`, `student_id`, `status` (`Success`, `Denied`, `Error`), `ip_address`, `user_agent`, `details`, `created_at`.
- **Logged Events**:
  - `VIEW_STUDENT_DASHBOARD`
  - `SUBMIT_PROFILE_UPDATE_REQUEST`
  - `SUBMIT_ATTENDANCE_DISPUTE`
  - `SUBMIT_SERVICE_REQUEST`
  - `REGISTER_GUARDIAN_ACCOUNT`
  - `SUBMIT_GUARDIAN_KYC`
  - `VIEW_GUARDIAN_DASHBOARD`
  - `SUBMIT_GUARDIAN_REQUEST`
  - Unauthorized IDOR attempts (`Denied` audit entry)
