# Document Verification & Review Workflow
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Module 4.14*

---

## 1. Overview

The Document Verification Engine implements a closed-loop quality control process for validating uploaded documents (e.g. Admission rank cards, Aadhaar cards, Medical fitness certificates, Fee payment vouchers, Vendor service agreements).

```
                      +-------------------+
                      |   User Uploads    |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |     Submitted     |
                      +---------+---------+
                                |
                   (Verifier begins review)
                                |
                                v
                      +-------------------+
                      | Under_Verification|
                      +----+---------+----+
                           |         |
          +----------------+         +----------------+
          |                                           |
          v (Discrepancy)                             v (Seal/Sig OK)
+--------------------+                      +--------------------+
|Requires_Correction |                      |      Verified      |
+---------+----------+                      +--------------------+
          |
   (User re-uploads)
          |
          v
+--------------------+
|  New Version v2.0  |
|  Status: Submitted |
+--------------------+
```

---

## 2. Verification Checklist Criteria

Verifiers are prompted to complete an institutional checklist during review:
1. **Legibility & Resolution**: Minimum 300 DPI clarity, zero motion blur, complete document margins visible.
2. **Seal & Signature Authenticity**: Valid institutional seal, issuing authority signature, official letterhead.
3. **Date Validity & Recency**: Document issue date within acceptable threshold (e.g. Income Certificate within 12 months, Medical Certificate within 30 days).
4. **Name & Identity Consistency**: Recipient name matching hostel admission records exactly.
5. **No Tampering / Alterations**: Absence of whiteout, digital erasing, font discrepancies, or forged dates.

---

## 3. Discrepancy & Correction Protocol

When a document is marked `Requires_Correction`:
1. Document status updates to `Requires_Correction`.
2. Notification is dispatched to student/employee with detailed `correction_notes`.
3. Resident accesses Self-Service Portal and uploads an updated version.
4. Uploading a new version automatically updates the document status back to `Submitted`, queuing it for prompt re-verification without erasing earlier rejected/corrected versions.
