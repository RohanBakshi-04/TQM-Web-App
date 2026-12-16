# Enterprise Data Privacy & Personal Data Governance Documentation
## Hostel Management System (HMS) — Module 4.33 (Phase 48)

---

### 1. Architectural Philosophy & Governance Principles

The Hostel Management System (HMS) Enterprise Edition processes substantial volumes of personal, financial, academic, accommodation, biometric, and medical information belonging to students, parents, staff, and visitors. 

Module 4.33 introduces a centralized **Data Privacy, Consent, Retention & Personal Data Governance** architecture engineered around core privacy-by-design standards:
1. **Lawfulness & Transparency**: Personal data is collected under clearly articulated legal/operational processing bases (`CONTRACTUAL_NECESSITY`, `LEGAL_OBLIGATION`, `LEGITIMATE_INTEREST`, `CONSENT`, `VITAL_INTEREST`).
2. **Purpose Limitation**: Every data category is bound to explicit processing purposes.
3. **Data Minimization**: Field collections are restricted to operationally necessary parameters.
4. **Accuracy & Rectification**: Residents and staff have auditable self-service workflows to propose corrections.
5. **Storage Limitation & Statutory Holds**: Integrated with Prompt 45's retention engine, records are held strictly according to retention schedules, while active statutory/litigation holds prevent premature destruction.
6. **Integrity & Confidentiality**: Multi-tier data classifications, masking rules, and cryptographic salt pseudonymization.
7. **Accountability**: Immutable audit trail tracking consent grants, withdrawals, DSR reviews, and corrections via `enterprise_audit_events`.

---

### 2. Personal Data Processing Legal Bases

| Legal / Processing Basis | Operational Scope within HMS | Example Modules & Data | Consent Required? |
| :--- | :--- | :--- | :--- |
| **CONTRACTUAL_NECESSITY** | Delivery of hostel accommodation, room allotment, mess dining, and basic utility services agreed upon admission. | Room allocation, bed assignments, fee schedules, student name, primary phone. | **No** (Directly required to fulfill boarding contract) |
| **LEGAL_OBLIGATION** | Statutory tax accounting, university registrar audits, police/FRRO reporting for international students. | Government ID proofs, fee payment receipts, admission qualification certificates. | **No** (Required by institutional law and statutory mandate) |
| **VITAL_INTEREST** | Life-safety emergencies, clinical allergy awareness, immediate medical hospital evacuations. | Blood group, acute medical allergies, emergency contacts, ambulance dispatch logs. | **No** (Processed to safeguard life in critical emergencies) |
| **LEGITIMATE_INTEREST** | Campus security, night roll-call, property asset protection, lost-and-found matching. | Gate turnstile entry/exit timestamps, CCTV access logs, visitor logs. | **No** (Balanced institutional security interest) |
| **CONSENT** | Discretionary communications, non-mandatory biometric access, career placement sharing, campus media galleries. | Optional event SMS alerts, placement resume sharing, photo album galleries. | **Yes** (Requires explicit, freely given, revocable consent) |

---

### 3. Core Database Architecture (Migration 078)

Module 4.33 introduces 10 dedicated relational tables in `hostel_web.db`:
1. `privacy_data_inventory`: Master structured register of all personal information categories.
2. `privacy_processing_purposes`: Documented institutional processing purposes and minimization guidelines.
3. `privacy_consents`: Explicit consent grants, withdrawal statuses, and digital evidence.
4. `privacy_consent_history`: Immutable chronological lifecycle of consent events.
5. `privacy_notices`: Version-controlled privacy policy publications.
6. `privacy_notice_acknowledgments`: User acknowledgment logs with timestamps and network metadata.
7. `privacy_requests`: Data Subject Requests (DSR / DSAR) for access, rectification, portability, and erasure.
8. `privacy_data_corrections`: Controlled field rectification workflow with before-and-after audit logging.
9. `privacy_incidents`: Privacy breach containment, investigation, and remediation tracker.
10. `privacy_export_authorizations`: Authorized personal data exports with field masking controls.
