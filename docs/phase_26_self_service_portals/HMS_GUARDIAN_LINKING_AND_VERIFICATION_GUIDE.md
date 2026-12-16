# HMS Guardian Linking & Institutional Verification Guide
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Hostel Management System (HMS) Enterprise Edition v2.4.0**

---

## 1. Principles of Relationship Governance
In multi-resident institutional hostels, unrestricted parental access or self-asserted relationship linking poses severe data protection and safety hazards. HMS enforces strict institutional relationship governance:

1. **No Implicit Access**: Merely knowing a student roll number or having an email address never automatically unlocks access to student data.
2. **KYC Verification Gate**: Parents must submit verified government identification (`Aadhaar`, `Passport`, `Voter_ID`, `Driving_License`, `PAN`, `National_ID`).
3. **Student Consent & Oversight**: The student is notified in their portal dashboard whenever a guardian registration is pending, allowing the student to confirm or reject.
4. **Administrative Authorization**: Institutional staff (Wardens, Hostel Director, Super Admin) must review the KYC proof before activating the relationship.
5. **Instant Revocation Mechanism**: An active link can be revoked instantly by either an administrative override or student request, immediately terminating portal session access and marking `parent_student_links` as `Inactive`.

---

## 2. Institutional Verification Workflow

### Step 1: Self-Service Registration
A parent/guardian creates an account on the HMS portal:
- Specifies full name, relationship type (`Father`, `Mother`, `Legal_Guardian`, `Local_Guardian`), phone, email, and the student's unique enrollment ID or institutional email.
- The system validates that the target student is actively enrolled.
- The link is created with status `Pending_Verification`.

### Step 2: KYC Identity Submission
- The guardian uploads a government ID proof and provides masked ID digits.
- Recorded in `guardian_verifications` with status `Pending`.

### Step 3: Student Confirmation
- The student logs into their portal dashboard.
- A prominent alert banner indicates a pending parent verification request with the guardian's name, email, phone, and relationship claim.
- The student can click **Confirm Parent** or **Reject**.

### Step 4: Administrative Approval
- The Warden or Admission Officer navigates to `/api/v1/portal/admin/guardian-verifications`.
- Inspects document proof, matches emergency contact records in student admission dossiers, and clicks **Verify**.
- Atomically:
  - `guardian_accounts.account_status` $\rightarrow$ `'Active'`
  - `student_guardian_relationships.status` $\rightarrow$ `'Active'`
  - Default `guardian_access_scopes` initialized.
  - Legacy `parent_student_links` synced to `'Active'` for full backward compatibility.

---

## 3. Revocation & Auditability
- When a relationship is revoked via `POST /api/v1/portal/admin/links/{id}/revoke`:
  - `student_guardian_relationships.status` becomes `'Revoked'`.
  - `parent_student_links.status` becomes `'Inactive'`.
  - Any subsequent attempt by the guardian to view ward telemetry or file inquiries is rejected with HTTP 403 Forbidden.
  - Revocation reason, actor ID, and timestamp are captured in `portal_access_logs`.
