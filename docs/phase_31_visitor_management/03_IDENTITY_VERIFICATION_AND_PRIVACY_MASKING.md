# Identity Verification & Privacy Masking Technical Manual

## 1. Overview & Compliance
In strict compliance with statutory data privacy regulations (Digital Personal Data Protection Act / GDPR equivalents), sensitive identification numbers (Aadhaar, Passport, Driving License, National ID) are **NEVER** stored or transmitted in cleartext across client applications. Module 4.16 enforces real-time masking at both database persistence and API serialization layers.

```mermaid
flowchart LR
    A[Raw ID: 1234 5678 9012] --> B[Security Officer Physical Inspection]
    B --> C[Officer Records Status: Verified]
    C --> D[Masking Engine: _mask_id_proof]
    D --> E[Stored / API: XXXXXXXX9012]
```

## 2. Masking Algorithms
- **ID Proof Masking**:
  - Length $\le 4$: Obfuscated as `****`.
  - Length $> 4$: Characters up to $N-4$ are converted to `X`, preserving only the terminal 4 digits.
  - *Example*: `123456789012` $ightarrow$ `XXXXXXXX9012`.
- **Phone Number Masking**:
  - Terminal 4 digits preserved, leading digits replaced with `*`.
  - *Example*: `9876543210` $ightarrow$ `******3210`.

## 3. Database Schema
- Table: `visitor_id_verifications`
  - `id`: INTEGER PRIMARY KEY AUTOINCREMENT
  - `visitor_id`: INTEGER NOT NULL REFERENCES visitors(id)
  - `pass_id`: INTEGER REFERENCES visitor_passes(id)
  - `id_document_type`: TEXT NOT NULL (Aadhaar, Passport, Driving_License, Voter_ID, College_ID)
  - `masked_id_reference`: TEXT NOT NULL
  - `verification_status`: TEXT CHECK(Verified, Pending, Rejected, Bypassed_Authorized)
  - `verified_by_user_id`: INTEGER NOT NULL REFERENCES users(id)
  - `verified_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  - `verification_remarks`: TEXT

## 4. Security Officer Accountability
Every inspection action records the physical officer's user ID, timestamp, gate location, and audit remarks, ensuring zero-repudiation during statutory audits.
