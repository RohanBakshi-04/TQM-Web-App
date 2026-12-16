# Public QR Digital Certificate Verification Guide
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 29 / Module 4.14*

---

## 1. Public Digital Verification Purpose

Institutional certificates issued by the Hostel Management System (Residency Certificates, Bonafide Certificates, No-Dues Clearance, Fee Payment Certificates) are frequently submitted to external bodies:
- Passport & Consular Authorities (proof of address and campus residence)
- Bank & Financial Institutions (education loan collateral and fee verification)
- Prospective Employers (employment background checks and character verification)
- Academic Councils (eligibility and clearance verification)

The Public Digital Verification Engine enables any external third party to immediately verify the authenticity of a certificate by scanning its on-document QR code.

---

## 2. Minimal Public Disclosure Architecture

To protect resident and employee privacy and comply with global data protection regulations (e.g. DPDP Act, GDPR):
1. **No Authentication Required**: External verifiers do not need a system account or login credentials.
2. **Restricted Attribute Exposure**:
   - Exposed: Certificate Number, Certificate Type, Recipient Full Name, Issuing Institution, Issue Date, Expiration Date, Status (`Active`, `Revoked`, `Expired`), Signatory Name, Signatory Title, Verification Timestamp.
   - Strictly Hidden: Student Roll Numbers, Aadhaar/Passport numbers, internal grade point averages, fine histories, payment card details, and raw medical notes.
3. **Tamper Detection**: Verification is evaluated live against the database record; altering the printed document does not compromise the institutional truth.
4. **Audit Trail**: Every scan logs the IP address, user agent, verification code, and outcome in `certificate_verification_logs` to monitor potential enumeration or brute-force scanning.

---

## 3. Verification Response Example

```json
{
  "certificate_number": "CERT-RES-2026-A1B2C3",
  "certificate_type": "Residency",
  "issuing_institution": "Central University Hostel Administration",
  "recipient_name": "Rahul Sharma",
  "issue_date": "2026-11-18",
  "expiry_date": "2027-11-18",
  "status": "Active",
  "signatory_name": "Prof. Arvind Swaminathan",
  "signatory_designation": "Chief Warden & Dean of Student Affairs",
  "verification_timestamp": "2026-11-18 11:32:04 UTC",
  "authenticity_verified": true,
  "remarks": "Digitally verified authentic document issued by Central University Hostel Administration."
}
```
