# Clinic & Outpatient Department (OPD) Workflow Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Rapid Response (< 10ms Latency), Zero-Defect Healthcare Documentation & Complete Auditability  

---

## 1. Executive Summary & Clinical Architecture

The Clinic & Outpatient Department (OPD) Management Subsystem delivers an enterprise-grade ambulatory healthcare infrastructure for the campus community. Operating across centralized health centers and residential hostel clinic annexes, it provides patient triage, token-sequenced queue orchestration, comprehensive clinical consultations, structured physical examinations, diagnostic observations, and continuous clinical history tracking.

```mermaid
flowchart TD
    A["Patient Arrival / Self-Service"] --> B{"Triage Assessment"}
    B -->|"Routine Consultation"| C["Token Allocation (Sequential)"]
    B -->|"Emergency / Critical"| D["Immediate Triage Bypass to ER / Bed"]
    C --> E["Waiting Lounge / Queue Monitor"]
    E --> F["Vital Signs Recording (BP, Pulse, SpO2, Temp, BMI)"]
    F --> G["Physician Consultation & Clinical Exam"]
    G --> H{"Clinical Determination"}
    H -->|"Prescription Required"| I["Pharmacy Formulary Dispensation"]
    H -->|"Observation Needed"| J["Sick Bay Inpatient Admission"]
    H -->|"Specialist Required"| K["External Hospital Referral"]
    H -->|"Routine Bed Rest"| L["Sick Leave Certificate Issued"]
```

---

## 2. Clinic Registration & Operating Profiles

Clinics represent designated physical healthcare facilities across the campus network. Each facility maintains defined operating hours, linked hostel premises, designated consultation rooms, and specialized emergency contact numbers.

### Database Schema: `clinics`
- `id` (INTEGER, PK): Primary database identifier.
- `clinic_code` (TEXT, UNIQUE): Structured identifier (e.g., `CLN-MAIN-01`, `CLN-HST1-01`).
- `name` (TEXT): Formal facility title (e.g., *Central Campus Health & Medical Centre*).
- `hostel_id` (INTEGER, FK): Reference to `hostels.id` if situated within a hostel block.
- `location_description` (TEXT): Physical spatial coordinates (e.g., *Ground Floor, Administrative Wing B*).
- `operating_hours` (TEXT): Scheduled availability window (e.g., *24x7 Emergency / OPD: 08:00 - 20:00*).
- `emergency_contact_phone` (TEXT): Direct telephonic contact for emergency triage.
- `is_active` (INTEGER): Operational status flag (`1 = Active`, `0 = Decommissioned`).

---

## 3. Token-Sequenced Queue & Appointment Booking

To prevent hallway congestion and reduce patient waiting times, the OPD subsystem employs a sequential token allocation algorithm per clinic, per calendar day:
1. **Sequential Token Generation:** Each patient booking receives a monotonically increasing token number starting from `1` for that facility and calendar date.
2. **Double-Booking Prevention:** The scheduling engine strictly rejects double-booking attempts for the same doctor or same patient within overlapping time intervals (`409 Conflict`).
3. **Queue State Transitions:**
   - `Scheduled`: Appointment confirmed and registered in daily docket.
   - `Checked_In`: Patient has physically reported to the health center triage nurse.
   - `In_Consultation`: Patient is currently actively being examined by the physician.
   - `Completed`: Consultation concluded, clinical notes finalized.
   - `Cancelled`: Appointment rescinded by patient or clinic with documented justification.
   - `No_Show`: Patient failed to report during designated time slot.

---

## 4. Comprehensive Clinical Consultations

Consultations capture doctor assessments with longitudinal clinical continuity:
- **Chief Complaints & Duration:** Granular presenting complaints and symptom duration in days.
- **Physical Examination Findings:** Detailed objective clinical observations (HEENT, respiratory, cardiovascular, musculoskeletal).
- **Provisional & Final Diagnoses:** Standardized ICD/clinical diagnoses.
- **Bed Rest Advice & Days:** Formal clinical bed rest recommendation recorded directly into institutional attendance systems.
- **Vitals Integration:** Directly links with vital signs observations (systolic/diastolic blood pressure, pulse, temperature in °F, SpO2, respiratory rate, and automated BMI).
- **Follow-up Protocol:** Scheduled re-evaluation date for clinical monitoring.

---

## 5. Security, Roles & Confidentiality Safeguards

- **Access Isolation:** Patient diagnoses, clinical notes, and physical examination records are strictly restricted to licensed medical personnel (`super_admin`, `hostel_admin`, `institutional_admin`, `medical_officer`).
- **Student Privacy:** Students have self-service access only to their own clinical vitals and appointments via verified session isolation (`verify_student_isolation`).
- **Audit Logging:** Every consultation creation, vitals logging, and queue status modification generates an immutable record in `medical_audit_logs`.
