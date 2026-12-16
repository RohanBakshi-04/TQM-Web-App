# Personal Data Request (DSR / DSAR) Guide
## Hostel Management System (HMS) — Module 4.33

---

### 1. Request Types Supported

Authorized students, parents, and employees may submit Data Subject Requests (DSR) directly through their portal dashboard:

| Request Type | Description | Standard SLA | Automated Actions |
| :--- | :--- | :--- | :--- |
| `ACCESS` | Right to know what personal data is held and request a structured inventory. | 30 Days | Pre-compiles category summary for officer review. |
| `RECTIFICATION` | Correction of inaccurate personal attributes (phone, email, emergency contact). | 15 Days | Routes to Data Correction Workflow with evidence verification. |
| `EXPORT` | Right to data portability in machine-readable JSON format. | 30 Days | Generates portable encrypted export bundle (`export_subject_portable_data`). |
| `WITHDRAW_CONSENT` | Revocation of consent for specific processing activities. | Immediate / 48h | Sets consent status to `WITHDRAWN` and halts future optional dispatches. |
| `RESTRICTION` | Temporary hold on data processing during dispute resolution. | 15 Days | Flags record profile as restricted for general administrative edits. |
| `ERASURE` | Right to be forgotten (subject to statutory and legal hold evaluation). | 30 Days | Evaluated against retention policies, unpaid invoices, and litigation holds. |

---

### 2. Request Lifecycle & SLA Tracking

```mermaid
flowchart LR
    Submit["1. SUBMITTED (User Submission)"] --> Verify["2. VERIFIED (Identity Confirmed)"]
    Verify --> Review["3. UNDER_REVIEW (Privacy Officer)"]
    Review --> Decision{"Hold / Obligation?"}
    Decision -- Yes --> Reject["4a. REJECTED (Legal Hold Reason)"]
    Decision -- No --> Approve["4b. APPROVED (Fulfillment Scheduled)"]
    Approve --> Fulfill["5. FULFILLED (Evidence Dispatched)"]
```

---

### 3. Protection Against Unauthorized Erasure

> [!IMPORTANT]
> The right to erasure is **not absolute**. In an educational boarding institution, safety, financial accountability, and academic certification require strict preservation of certain records.

The HMS erasure engine automatically checks two defense barriers prior to approval:
1. **Active Legal Holds**: If any record category is bound to `data_retention_policies` with `legal_hold_active = 1`, the erasure request is automatically rejected with code `REJECTED_LEGAL_HOLD`.
2. **Statutory Financial Obligations**: If the student has unpaid hostel fee invoices or pending financial audits, erasure is blocked with code `REJECTED_STATUTORY_OBLIGATION`.
