# HMS Enterprise Edition — Vendor Registration & Verification Guide

## 1. Overview
The Vendor Registration and Verification subsystem guarantees that only legitimate, tax-compliant, and institutional-grade suppliers are engaged for procurement contracts across hostel campuses.

## 2. Vendor Onboarding Lifecycle

```
┌────────────────────┐      ┌─────────────────────────┐      ┌────────────────────────┐
│ Vendor Application │ ───> │ Document Submission     │ ───> │ Compliance & Pan/GST   │
│ (Basic Profile)    │      │ (COI, GST, PAN, Bank)   │      │ Verification           │
└────────────────────┘      └─────────────────────────┘      └───────────┬────────────┘
                                                                         │
                                ┌────────────────────────────────────────┴──────────┐
                                │                                                   │
                                ▼                                                   ▼
                     ┌─────────────────────┐                             ┌─────────────────────┐
                     │ Verified & Active   │                             │ Rejected / Query    │
                     │ (Eligible for RFQs) │                             │ (Deficiency logged) │
                     └─────────────────────┘                             └─────────────────────┘
```

### Onboarding Status States
- `Draft`: Initial registration created, awaiting documentation.
- `Under_Review`: Compliance department verifying statutory IDs and bank account details.
- `Active`: Approved, verified vendor eligible to participate in RFQs and receive purchase orders.
- `Suspended`: Temporarily blocked due to performance disputes, expired licences, or non-delivery.
- `Blacklisted`: Permanently barred from institutional procurement due to fraudulent practices, severe defaults, or legal sanctions.

---

## 3. Statutory Verification & Duplicate Prevention
To prevent duplicate vendor creation and shell-company fraud, the system executes validation checks prior to committing records:

1. **PAN Format & Uniqueness**:
   - Evaluated against regex `^[A-Z]{5}[0-9]{4}[A-Z]{1}$`.
   - Guaranteed unique across all vendors in `suppliers.pan_number`.
2. **GSTIN Format & State Linkage**:
   - Evaluated against regex `^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$`.
   - The first 2 digits must match Indian State/UT GST codes.
3. **Banking Details**:
   - Verification of Bank Name, Account Number, and IFSC code (`^[A-Z]{4}0[A-Z0-9]{6}$`).

---

## 4. Vendor Documents & Audit Trail
All compliance certificates are catalogued in `vendor_documents`:
- `PAN_CARD`: Scanned PAN card copy.
- `GST_CERT`: Formal GST Registration Certificate (Form GST REG-06).
- `CANCELLED_CHEQUE`: Proof of bank account details for direct NEFT/RTGS payments.
- `MSME_CERT`: Micro, Small & Medium Enterprise certificate for statutory priority payment terms.
- `TRADE_LICENCE`: Municipal or commercial trade permit.

Verification events are recorded in `vendor_verification_logs`, noting:
- Acting Officer (`verifier_user_id`).
- Verification Decision (`Verified`, `Rejected`, `Query`).
- Comments and document validity expiry dates.
