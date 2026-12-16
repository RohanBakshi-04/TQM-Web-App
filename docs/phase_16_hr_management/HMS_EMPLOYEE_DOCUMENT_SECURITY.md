# HMS Enterprise Edition v2.4.0 — Employee Document Security & Privacy Guide

## Secure Document Repository, Verification Workflow, Storage Standards & Privacy Protection

---

### 1. Document Architecture & Statutory Categories

Employee documentation (`employee_documents`) maintains digital copies of all mandatory legal, academic, professional, and disciplinary artifacts.

#### 11 Mandated Document Categories:
1. `Identity`: Government-issued photo identification (Aadhaar, Passport, Voter Card, Driving License).
2. `Address`: Utility bills, residential domicile proof, or rental agreements.
3. `Educational`: Secondary school, undergraduate, postgraduate, and technical degree certificates.
4. `Experience`: Relieving letters, service certificates, and experience testimonials from prior employers.
5. `Appointment_Letter`: Initial institutional offer and appointment orders.
6. `Employment_Contract`: Executed employment agreements and subsequent renewals.
7. `Professional_License`: Regulatory certifications (e.g., Medical Officer Council Registration, Electrician License).
8. `Training_Certificate`: Certificates of completion for institutional fire safety, POSH, first aid, or technical workshops.
9. `Performance`: Annual appraisal summaries, commendation letters, and merit award certificates.
10. `Disciplinary`: Formal inquiry reports, warning letters, and hearing records.
11. `Exit`: Resignation letters, clearance certificates, no-dues receipts, and relieving testimonials.

---

### 2. Document Verification Workflow

To guarantee authenticity and prevent administrative fraud, uploaded documents follow a strict two-stage verification process:

```
[Staff Upload] ---> Status: "Pending" ---> [HR / Registrar Audit] ---> Status: "Verified" / "Rejected"
```

- When a document is verified, the system logs:
  - `verified_by_user_id`: Authenticated user ID of the verifying officer.
  - `verified_at`: High-precision timestamp.
  - `verification_notes`: Qualitative remarks or specific reasons if rejected.

---

### 3. Data Protection & Privacy Controls

1. **Role-Based Document Access**:
   - Employees may view only their own uploaded documents.
   - Wardens and departmental managers may view non-confidential operational documents (e.g. Training, License).
   - Only privileged roles (`superadmin`, `admin`, `hr`) have read access across identity, background checks, and disciplinary dossiers.
2. **PII Masking**:
   - Aadhaar numbers stored in masked form (`XXXX-XXXX-1234`).
   - Bank account numbers accessible only to Accounts/Finance roles.
3. **Audit Trail**:
   - Every file download, update, or verification event is recorded in system audit logs with actor ID, IP address, and timestamp.
