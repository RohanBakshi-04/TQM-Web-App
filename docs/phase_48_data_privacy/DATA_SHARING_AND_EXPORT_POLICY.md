# Personal Data Sharing & Export Governance Policy
## Hostel Management System (HMS) — Module 4.33

---

### 1. Controlled Export Governance

Unrestricted bulk data extraction presents one of the highest risks of institutional data exfiltration.

Module 4.33 mandates that any bulk export of student, parent, employee, or financial records pass through the **Export Authorization Protocol**:
- Table: `privacy_export_authorizations`
- Request Parameters: `target_entity`, `export_purpose`, `field_masking_applied`, `recipient_identity`.
- Approval: Requires explicit sign-off by a designated Data Protection Officer or Super Administrator.
- Validity & Expiry: Authorizations carry a mandatory expiry window (`expires_at`, default 7 days); download links expire automatically.
- Integrity: Generated export files compute and record cryptographic SHA-256 checksums (`file_checksum`).

---

### 2. External Integration Data Sharing Review

The HMS interacts with several external services. Data sharing controls are documented below:

| External Service / Channel | Data Elements Shared | Processing Basis | Applied Privacy Controls |
| :--- | :--- | :--- | :--- |
| **SMS Gateway (Twilio / Fast2SMS)** | Resident phone number, transient 6-digit OTP, emergency alert text. | CONTRACTUAL_NECESSITY | Payloads contain no student full names or room numbers; ephemeral transit. |
| **Email Service (SMTP / SendGrid)** | Recipient email, fee invoice PDF, leave status. | CONTRACTUAL_NECESSITY | TLS encrypted transmission; password-protected PDF attachments for financial receipts. |
| **Payment Gateway (Razorpay / Stripe)** | Transaction amount (paise), invoice ID, student roll number. | CONTRACTUAL_NECESSITY | Direct PCI-DSS tokenization; HMS never receives, stores, or processes credit card numbers. |
| **Biometric Turnstile Controller** | Numerical feature vector template, student roll number. | CONSENT / LEGITIMATE_INT | Local campus edge processing; no raw facial photos transferred to cloud servers. |
| **Emergency Ambulance Dispatch** | Student name, emergency contact, acute allergy alert. | VITAL_INTEREST | Transmitted only during active triaged code-red medical emergencies. |
| **CCTV Surveillance System** | Video feeds at entrance, common halls, perimeter gates. | LEGITIMATE_INTEREST | Private room areas strictly excluded; recordings stored on air-gapped local NVR. |
