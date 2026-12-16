# HMS Evidence Management & Chain of Custody Guide

## 1. Evidence Ingestion & Cryptographic Hashing
To guarantee tamper-evidence and legal defensibility:
- Every physical exhibit or digital file uploaded to `incident_evidence` requires a mandatory 64-character SHA-256 cryptographic digest (`file_sha256`).
- Supported categories:
  - `Photograph`, `Video`, `CCTV_Footage`, `Access_Log`, `QR_Verification_Log`, `Document`, `Witness_Statement_Doc`, `Inspection_Report`, `Medical_Report`, `Other`.
- Classification tiers:
  - `Public`, `Internal`, `Confidential`, `Restricted_Legal`.
- The system generates an immutable evidence reference (`EVD-YYYYMM-XXXX`) and records the intake custodian.

---

## 2. Unbroken Chain of Custody
Whenever evidence is transferred between officers, laboratories, or management:
1. Originating custodian initiates transfer via `/api/v1/security-investigations/evidence/{id}/transfer`.
2. System logs:
   - `transferred_from_user_id`
   - `transferred_to_user_id`
   - `transfer_timestamp`
   - `purpose_of_transfer` (e.g., forensic video analysis, legal deposition)
   - `integrity_verified` (Boolean confirming cryptographic digest verification upon receipt)
   - `remarks`
3. Current custodian field on `incident_evidence` is updated atomically.
4. An immutable event is appended to `evidence_chain_of_custody` and the incident timeline.

---

## 3. Preservation & Non-Destructive Storage
- Original evidence files are never modified, compressed, or overwritten in place.
- Supplementary annotations or derived forensic copies are registered as distinct child evidence records.
- In-flight or stored evidence cannot be deleted while an incident is under investigation or on legal hold.
