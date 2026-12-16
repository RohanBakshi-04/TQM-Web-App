# Sick Bay & Inpatient Observation Management Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Safe Inpatient Capacity Control, Vitals Telemetry & Clinical Discharge  

---

## 1. Sick Bay Inpatient Facility Overview

The Sick Bay & Inpatient Observation Subsystem provides round-the-clock medical monitoring for residents requiring observation, intravenous hydration, post-traumatic stabilization, or medical isolation.

```mermaid
stateDiagram-v2
    [*] --> Available : Bed Commissioned
    Available --> Occupied : Patient Admitted
    Occupied --> Occupied : Periodic Vitals Telemetry (q4h)
    Occupied --> Available : Patient Discharged (Doctor Summary)
    Occupied --> Transferred_Hospital : Ambulance Transfer
    Available --> Cleaning : Sanitization & Linen Change
    Cleaning --> Available : Bed Sanitized
    Available --> Maintenance : Equipment Repair
    Maintenance --> Available : Maintenance Completed
```

---

## 2. Bed Categories & Spatial Allocation

Sick bay beds (`sick_bay_beds`) are registered under specific spatial and functional categories:
- **General Observation Ward:** For acute gastroenteritis, non-infectious pyrexia, mild head injury observation, asthma exacerbation.
- **Isolation Ward:** Negative-pressure or dedicated barrier rooms for contagious infectious diseases (e.g., *Chickenpox, Measles, Influenza, Mumps*).
- **Emergency Stabilization:** Equipped with multiparameter cardiac monitors, emergency crash cart, and oxygen delivery for critical triage before ambulance transfer.
- **ICU Holding:** Temporary critical care holding bed with continuous telemetry support.

---

## 3. Admission Protocol & Double-Booking Prevention

1. **Physician Authorization:** Inpatient admission requires formal authorization by an institutional physician (`healthcare_staff.id`).
2. **Bed Availability Check:** The admission engine strictly validates that the requested bed is currently in `Available` status. Any attempt to admit a patient to an occupied, cleaning, or maintenance bed is rejected with `409 Conflict`.
3. **Capacity Constraints:** Total active admissions cannot exceed the commissioned capacity of the facility.
4. **Vitals Telemetry Interval:** Physicians configure observation frequency (`vitals_interval_hours`), typically set to every 4 hours for general inpatient monitoring.

---

## 4. Discharge Protocol & Summary Requirements

- **Discharging Doctor Validation:** A patient cannot be discharged without clinical review by an authorized medical practitioner.
- **Discharge Summary Mandatory:** The system mandates a detailed discharge narrative detailing clinical course, resolution of symptoms, final vitals, home care instructions, and follow-up timeline.
- **Automated Bed Status Transition:** Upon discharge confirmation, the bed state automatically transitions back to `Available`, instantly updating campus health capacity dashboards.
