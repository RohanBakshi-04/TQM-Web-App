# Data Retention, Legal Holds & Anonymization Guide
## Hostel Management System (HMS) — Module 4.33

---

### 1. Integration with Prompt 45 Retention Engine

Module 4.33 links directly with `data_retention_policies` and `data_retention_action_logs` established in Prompt 45:
- Every data category in `privacy_data_inventory` specifies a `retention_policy_code`.
- Configurable retention periods (expressed in months) dictate when records transition from hot storage to archival or disposal.

| Data Category | Target Policy Code | Standard Retention Period | Expiry Action | Statutory Justification |
| :--- | :--- | :--- | :--- | :--- |
| Student Core Records | `RET-STU-001` | 60 Months (5 Years post-completion) | `ANONYMIZE` | Degree verification & alumni certification |
| Financial Transactions | `RET-FIN-001` | 84 Months (7 Years) | `ARCHIVE_COLD` | Statutory Income Tax & GST compliance |
| Clinical Medical Logs | `RET-MED-001` | 120 Months (10 Years) | `FLAG_REVIEW` | Medicolegal liability & public health tracking |
| Outpasses & Gate Logs | `RET-SEC-001` | 12 Months (1 Year) | `PURGE` | Routine safety security audit window |
| Visitor Access Logs | `RET-VIS-001` | 6 Months | `PURGE` | Transient campus visitor identification |
| Uploaded ID Proofs | `RET-DOC-001` | 36 Months | `ANONYMIZE` | Identity verification audit cycle |

---

### 2. Legal Holds Protocol

A **Legal Hold** halts any scheduled automated purging, anonymization, or subject erasure requests:
- Triggered by: Court subpoenas, pending disciplinary hearings, active police investigations, or pending tax audits.
- Flag: `legal_hold_active = 1` in `data_retention_policies`.
- Hold Reason: Explicit documentation in `legal_hold_reason`.
- Action: The retention scheduler and DSR erasure evaluator immediately bypass records under legal hold.

---

### 3. Masking & Pseudonymization Engine

Module 4.33 implements four standard masking rules in `DataPrivacyService.mask_string`:
1. `PARTIAL_PHONE`: Retains national prefix and last 4 digits (e.g. `+91 ******3210`).
2. `PARTIAL_EMAIL`: Obscures local mailbox prefix (e.g. `r***i@university.edu`).
3. `REDACT_FULL`: Complete redaction for highly confidential diagnoses or remarks (`[REDACTED_CONFIDENTIAL]`).
4. `HASH`: SHA-256 truncation to 16 hex characters.

**Pseudonymization Algorithm**:
`pseudonymize_identifier(val, salt)` generates deterministic identifiers:
$$\text{PSN} = \text{"PSN-"} + \text{SHA256}(\text{salt} \parallel \text{identifier})[0:16]$$
This guarantees consistent cross-table analytics grouping without exposing real resident identities.
