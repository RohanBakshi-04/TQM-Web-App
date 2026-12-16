# Privacy Incident Response & Breach Management Guide
## Hostel Management System (HMS) — Module 4.33

---

### 1. Incident Classification

A **Privacy Incident** occurs when personal data is accidentally or unlawfully accessed, disclosed, altered, or destroyed.

HMS classifies privacy incidents into 6 standardized categories:
1. `UNAUTHORIZED_ACCESS`: Internal staff viewing student records without a legitimate operational role.
2. `ACCIDENTAL_DISCLOSURE`: Sending personal student records or medical notices to the wrong email recipient.
3. `INCORRECT_SHARING`: Sharing an unmasked roster with third-party vendors without consent.
4. `UNAUTHORIZED_EXPORT`: Unapproved bulk download of resident databases.
5. `LOST_DEVICE`: Loss or theft of a campus tablet, phone, or laptop storing cached student records.
6. `IMPROPER_MODIFICATION`: Unauthorized alteration of emergency contact or medical allergy data.

---

### 2. Incident Scope & Severity Matrix

| Severity Level | Scope Description | Containment Window | Mandatory Reporting |
| :--- | :--- | :--- | :--- |
| **LOW** | Isolated accidental access to non-sensitive internal records (e.g., student room assignment viewed by peer). | 24 Hours | Internal logging in `privacy_incidents`. |
| **MODERATE** | Exposure of contact info or attendance logs affecting small cohorts (< 25 students). | 12 Hours | Internal DPO review and student notification. |
| **HIGH** | Unauthorized access to financial records, bank details, or confidential disciplinary cases. | 4 Hours | Institutional Executive Committee alert + legal counsel brief. |
| **SEVERE** | Mass breach of medical profiles, biometric credentials, or government IDs. | 1 Hour | Immediate campus lockdown, session revocation, statutory notification. |

---

### 3. Response & Containment Workflow

```mermaid
flowchart TD
    Report["1. Report Incident (POST /api/v1/privacy/incidents)"] --> Triage["2. Initial Triage & Severity Assignment"]
    Triage --> Contain["3. Containment Actions (Token Revocation, Access Freeze)"]
    Contain --> Investigate["4. Forensic Investigation (Enterprise Audit Review)"]
    Investigate --> Remediate["5. Remediation Plan & Policy Update"]
    Remediate --> Close["6. Closure Review & Post-Incident Report"]
```
