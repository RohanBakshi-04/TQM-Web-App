# Medical Referrals & External Healthcare Facilities Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Structured Clinical Handovers, Multi-Disciplinary Continuity & Feedback  

---

## 1. Specialist Referral Network Overview

While institutional health centers manage ambulatory primary care and stabilization, complex surgical, orthopedic, ophthalmic, and psychiatric cases require external specialist intervention. The Medical Referral Subsystem establishes a structured bridge between campus practitioners and empaneled tertiary hospitals.

```mermaid
flowchart LR
    A["Campus Doctor Consultation / ER"] --> B["Formulate Referral Summary"]
    B --> C["Select Empaneled Tertiary Hospital"]
    C --> D["Define Specialty & Urgency Tier"]
    D --> E["Coordinate Patient Transport"]
    E --> F["External Hospital Consultation"]
    F --> G["Post-Consultation Feedback & Discharge Plan"]
```

---

## 2. Referral Workflow & Urgency Classifications

### Urgency Classifications
1. **Routine:** Elective specialist evaluation (e.g., *Chronic back pain physiotherapy, Routine dermatological evaluation, Dental checkup*).
2. **Priority:** Rapid specialist intervention required within 24 to 48 hours (e.g., *Persistent severe abdominal pain, Eye injury without globe rupture, Unstable fracture*).
3. **Immediate_Emergency:** Life-critical tertiary care required within minutes (e.g., *Acute coronary syndrome, Coma, Intracranial hemorrhage, Sepsis*).

---

## 3. Clinical Summary Requirements & Continuity of Care

Referral documentation captures:
- **Referring Doctor Identification:** Full name and medical registration ID.
- **Empaneled Facility:** Name and address of destination tertiary medical center.
- **Specialist Department:** `Cardiology`, `Orthopedics`, `Neurology`, `Ophthalmology`, `ENT`, `Psychiatry`, `Dermatology`, `General Surgery`, `Infectious Diseases`.
- **Reason for Referral:** Primary clinical rationale and specialized diagnostic requirements.
- **Clinical Summary:** Concise longitudinal summary detailing presenting symptoms, on-scene interventions, preliminary vital signs, and administered medications.
- **Transport Requirement:** Indicates whether institutional ambulance or patient transport was coordinated.

---

## 4. Referral Outcome Tracking & Post-Consultation Loop

Following external consultation, institutional medical staff update the referral docket:
- `Referred`: Referral issued; patient awaiting travel or appointment.
- `Appointment_Fixed`: Specialist consultation scheduled at tertiary facility.
- `Consulted_External`: Specialist consultation completed.
- `Discharged_Back`: Patient returned to campus accommodation with discharge advice.
- `Follow_Up_Received`: Specialist written discharge summary and prescription transcribed into campus EHR.
