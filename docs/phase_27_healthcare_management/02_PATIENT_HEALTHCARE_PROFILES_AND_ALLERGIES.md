# Patient Healthcare Profiles & Allergy Management Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Zero-Defect Electronic Health Records (EHR) & Life-Safety Allergy Cross-Checks  

---

## 1. Universal Health Identifier (UHID) Framework

The institutional Electronic Health Record (EHR) framework establishes a lifelong, immutable **Unique Health ID (UHID)** for every student, staff member, and campus resident:
- Format: `UHID-[TYPE]-[PADDED_ID]` (e.g., `UHID-000001` or `UHID-STU-000001`).
- Multi-Entity Architecture: Seamlessly links students (`students.id`), employees (`employee_profiles.id`), and visitors without foreign key collisions.
- Longitudinal Health Record: Unifies allergies, vitals trends, OPD consultations, medication history, sick bay admissions, and external referrals under a single master profile.

```mermaid
erDiagram
    PATIENT_HEALTHCARE_PROFILES ||--o{ PATIENT_ALLERGIES : "records"
    PATIENT_HEALTHCARE_PROFILES ||--o{ PATIENT_VITALS : "tracks"
    PATIENT_HEALTHCARE_PROFILES ||--o{ CLINIC_APPOINTMENTS : "schedules"
    PATIENT_HEALTHCARE_PROFILES ||--o{ CLINIC_CONSULTATIONS : "undergoes"
    PATIENT_HEALTHCARE_PROFILES ||--o{ MEDICAL_PRESCRIPTIONS : "receives"
    PATIENT_HEALTHCARE_PROFILES ||--o{ SICK_BAY_ADMISSIONS : "occupies"
    PATIENT_HEALTHCARE_PROFILES ||--o{ MEDICAL_REFERRALS : "referred"
```

---

## 2. Demographic & Medical History Attributes

The master healthcare profile maintains comprehensive clinical attributes:
- **Blood Group:** Standardized ABO and Rh factor classification (`A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`, `Unknown`).
- **Emergency Contacts:** Name, direct telephone number, and familial relationship (e.g., *Parent/Guardian*, *Spouse*, *Sibling*).
- **Chronic Conditions:** Documented long-term ailments (e.g., *Asthma, Type 1 Diabetes, Epilepsy, Hypertension*).
- **Ongoing Medications:** Current active outpatient prescriptions and self-administered medications.
- **Vaccination Records:** Summary of childhood immunizations, hepatitis B, tetanus toxoid, and COVID-19 vaccinations.
- **Dietary Restrictions:** Medically advised restrictions (e.g., *Gluten-Free, Low Sodium, Lactose Intolerant, Diabetic Diet*).
- **Institutional Insurance Details:** Health insurance provider name and policy number.

---

## 3. High-Risk Allergy Management & Provenance

Drug and food allergies represent high-risk patient safety hazards. The `patient_allergies` table enforces structured severity and provenance tracking:

### Severity Tiers
1. **Mild:** Minor localized erythema, mild pruritus, or transient rash.
2. **Moderate:** Generalized urticaria, gastrointestinal distress, mild wheezing.
3. **Severe:** Angioedema, severe bronchospasm, profound hypotension.
4. **Life_Threatening:** Full anaphylactic shock requiring emergency adrenaline administration and resuscitation.

### Provenance Tracking
- `Patient_Reported`: Disclosed by the student during registration; unverified by diagnostic testing.
- `Clinician_Recorded`: Documented by a triage nurse or physician based on clinical presentation.
- `Verified`: Formally validated by clinical skin-prick testing, IgE radioallergosorbent testing, or direct clinical observation by a doctor.

---

## 4. Automatic Cohort Migration & Backward Compatibility

During Phase 27 deployment (Migration 057):
- All existing 250 cohort student medical profiles from `student_medical_profiles` were automatically migrated and normalized into `patient_healthcare_profiles`.
- Known student allergies were parsed and inserted into `patient_allergies` with `Patient_Reported` provenance.
- Complete bi-directional synchronization is preserved: updates to legacy `/api/v1/medical/profiles` seamlessly sync with `patient_healthcare_profiles`.
