# Doctor & Healthcare Staff Management Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Professional Clinical Licensing, Duty Rosters & Seamless Care Delivery  

---

## 1. Clinical Staff Registry Overview

The healthcare staff subsystem oversees the credentials, licensing, clinical designations, and shift rosters of medical professionals serving within the institutional health infrastructure.

```mermaid
flowchart LR
    A["Healthcare Staff Member"] --> B["Designation"]
    B --> C["Doctor (Physician)"]
    B --> D["Nurse (Triage / Inpatient)"]
    B --> E["Pharmacist (Dispensation)"]
    B --> F["Medical Assistant"]
    B --> G["Clinic Administrator"]
    A --> H["Shift Roster"]
    H --> I["Morning / Day / Evening / Night"]
```

---

## 2. Professional Designations & Clinical Privileges

Each healthcare practitioner is registered with a designated clinical scope:
1. **Doctor:** Authorized to conduct clinical examinations, formulate diagnoses, prescribe restricted medications, recommend sick bay admissions, order laboratory tests, issue sick leave certificates, and authorize external hospital referrals.
2. **Nurse:** Authorized to triage patients, record vital signs, administer oral and injectable medications, perform wound dressing, monitor inpatient observation beds, and assist in emergencies.
3. **Pharmacist:** Authorized to receive medication inventory batches, conduct stock reconciliation, enforce cold-chain compliance, and dispense prescriptions according to physician orders.
4. **Medical Assistant:** Assists in patient registration, appointment scheduling, record filing, and emergency stretcher transport.
5. **Clinic Administrator:** Coordinates facility inventory, vendor requisitions, institutional subsidies, and compliance auditing.

---

## 3. Licensing & Verification Governance

- **Medical Council Registration:** Doctors must provide verified council registration numbers (e.g., *MCI / State Medical Council License*).
- **Nursing & Pharmacy Council Registration:** Nurses and pharmacists maintain active statutory license credentials recorded in `healthcare_staff.license_number`.
- **User & Employee Linkage:** Practitioners link to core `users.id` for role-based software access and `employee_profiles.id` for institutional HR and payroll coordination.

---

## 4. Duty Shift Roster & Availability

- **Shift Categories:** `Morning`, `Day`, `Evening`, `Night`, `Rotational`.
- **Availability State:** Real-time flag (`is_available = 1`) governs appointment scheduling availability. When a physician is off-duty, appointment scheduling blocks token booking.
