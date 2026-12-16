# Medical Emergencies & Ambulance Dispatch Coordination Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Critical Life-Safety Triage, Fleet Integration & Rapid Handover  

---

## 1. Emergency Response Framework

The Medical Emergency Management Subsystem provides structured emergency triage, responder dispatch, ambulance coordination, and tertiary hospital handover logging across all hostel and campus zones.

```mermaid
sequenceDiagram
    autonumber
    actor Caller as Resident / Warden
    participant System as HMS Emergency Hub
    participant Physician as Duty Medical Officer
    participant Fleet as Transport Fleet (Module 4.10)
    participant Hospital as External Tertiary Hospital

    Caller->>System: Report Emergency Incident (Location, Type, Severity)
    System-->>Physician: Real-time Incident Alert & Clinical Triage
    Physician->>System: Dispatch First Responder & Paramedic Team
    System->>Fleet: Request Dedicated Ambulance Dispatch
    Fleet-->>System: Allocate Vehicle (transport_vehicles) & Driver (transport_drivers)
    System->>Hospital: Alert Emergency Room (Pre-Arrival Notice)
    Fleet->>Hospital: Ambulance Transport with Paramedic Escort
    Physician->>System: Hospital Handover Completed (Doctor Notes)
    Physician->>System: Resolve Incident with Resolution Summary
```

---

## 2. Emergency Incident Triage & Severity Tiers

Incidents are classified under standardized medical types and severity matrices:

### Emergency Types
`Cardiac`, `Respiratory`, `Allergic_Reaction`, `Trauma_Fracture`, `Bleeding`, `Unconscious`, `Burn`, `Poisoning`, `Seizure`, `Acute_Pain`, `Other`.

### Severity Tiers
1. **Low:** Minor lacerations, simple sprains, mild abrasions manageable with on-site first aid.
2. **Moderate:** High fever with persistent vomiting, suspected minor fracture, severe migraine.
3. **High:** Uncontrolled epistaxis, severe asthma attack, concussion with transient loss of consciousness.
4. **Critical:** Severe head trauma, cardiac arrest, respiratory failure, anaphylaxis, massive arterial bleeding.

### Triage Status Lifecycle
- `Reported`: Incident logged by student, warden, or security guard.
- `Responder_Dispatched`: On-campus first-aid personnel en route to the scene.
- `First_Aid_Administered`: On-scene stabilization, pressure bandaging, splinting, or AED deployed.
- `Ambulance_Dispatched`: Dedicated ambulance vehicle en route for evacuation.
- `Transported_To_Hospital`: Patient en route to tertiary care center.
- `Stabilized`: Acute life-threat eliminated on scene or in campus ER.
- `Resolved`: Patient treated and either admitted, referred, or discharged with notes.
- `False_Alarm`: Incident verified as accidental trigger or non-medical issue.

---

## 3. Ambulance Transport Coordination (Transport Fleet Module Integration)

The emergency transport workflow integrates directly with Module 4.10 (Transport, Vehicle, Driver & GPS Fleet Management):
- **Vehicle Linkage:** References `transport_vehicles.id` filtered for ambulances and emergency response vehicles.
- **Driver Linkage:** References licensed emergency drivers (`transport_drivers.id`).
- **Telemetry Timestamps:** Records exact dispatch timestamp, tertiary hospital arrival timestamp, and base return timestamp.
- **Clinical Handover Logging:** The escort paramedic or nurse records receiver physician details, receiving department (e.g., *Trauma ICU*, *Emergency Room*), and handover status (`Arrived_At_Hospital`, `Handover_Completed`, `Returned`, `Cancelled`).
