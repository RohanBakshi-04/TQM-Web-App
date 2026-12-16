# Personal Data Inventory & Data Classification Register
## Hostel Management System (HMS) — Module 4.33

---

### Structured Personal Data Register

The following matrix documents the complete catalog of personal data processed across all HMS functional modules:

| Category Code | Category Name | Data Owner | Responsible Dept | Classification Tier | Processing Basis | Sharing Restrictions | Retention Ref |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `STUDENT_IDENTITY` | Student Identity & Identifiers | Student Affairs | Admissions | Confidential | CONTRACTUAL_NECESSITY | Internal only. Disclosed to law enforcement solely upon judicial warrant. | `RET-STU-001` |
| `CONTACT_INFO` | Contact Info (Phone & Email) | Hostel Admin | Student Affairs | Confidential | CONTRACTUAL_NECESSITY | Restricted. Masked on non-privileged administrative displays. | `RET-STU-001` |
| `PARENT_GUARDIAN` | Parent & Guardian Information | Student Affairs | Student Affairs | Confidential | CONTRACTUAL_NECESSITY | Restricted to resident welfare and outpass approval workflows. | `RET-STU-001` |
| `ADMISSION_RECORDS` | Admission Records & Transcripts | Registrar Office | Admissions | Confidential | LEGAL_OBLIGATION | Restricted to academic processing and statutory audits. | `RET-ADM-001` |
| `ACADEMIC_INFO` | Academic Info & Branch | Academic Registry | Student Affairs | Internal | LEGITIMATE_INTEREST | Departmental usage and merit-based allotment quotas. | `RET-ACAD-001` |
| `ACCOMMODATION` | Accommodation & Bed Allotment | Hostel Admin | Operations | Internal | CONTRACTUAL_NECESSITY | Facility management and safety evacuation rosters. | `RET-OPS-001` |
| `ATTENDANCE_MOVEMENT`| Attendance & Movement Logs | Campus Security | Security | Confidential | LEGITIMATE_INTEREST | Security operations only; parents receive restricted outpass updates. | `RET-SEC-001` |
| `FINANCIAL_DATA` | Financial, Invoices & Fees | Accounts & Finance| Finance | Confidential | LEGAL_OBLIGATION | Strict financial confidentiality; masked banking identifiers. | `RET-FIN-001` |
| `EMPLOYEE_HR` | Employee & Staff Records | Human Resources | HR | Confidential | CONTRACTUAL_NECESSITY | Strict HR isolation; payroll accessible only by authorized roles. | `RET-HR-001` |
| `HEALTHCARE_MEDICAL` | Healthcare, Vitals & Dispensary | Medical Centre | Healthcare | Highly Restricted | VITAL_INTEREST | Medical privilege. Strictly isolated from general hostel staff. | `RET-MED-001` |
| `SECURITY_INCIDENTS` | Security & Incident Reports | Discipline Board | Security | Confidential | LEGITIMATE_INTEREST | Internal need-to-know access; witness details redacted on disclosure. | `RET-SEC-001` |
| `IDENTITY_DOCUMENTS` | Scanned Government IDs | Registrar Office | Security | Highly Restricted | LEGAL_OBLIGATION | Encrypted document vault. Controlled watermarked viewing only. | `RET-DOC-001` |

---

### Data Minimization Guidelines

1. **Admissions**: Transcripts and qualifying certificates are validated upon entry. Extraneous personal certificates (e.g., childhood immunization cards unless specifically mandated) are rejected.
2. **Contact Numbers**: Public student lists and hostel floor rosters display masked phone numbers (`+91 ******4321`) to prevent unauthorized scraping or harassment.
3. **Medical Diagnostics**: General wardens and hostel clerks can view high-level dietary tags (e.g. `NUT_ALLERGY`, `DIABETIC`), but detailed clinical consultation notes and doctor diagnoses remain restricted exclusively to the Chief Medical Officer.
4. **Biometrics**: Where turnstile facial recognition is used, raw high-resolution facial imagery is converted to numerical feature vectors; raw video captures are deleted within 30 days.
