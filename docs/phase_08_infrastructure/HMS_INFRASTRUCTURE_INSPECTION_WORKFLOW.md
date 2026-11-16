# HMS Infrastructure Inspection & Maintenance Workflow
**Document ID:** HMS-PHASE08-DOC-05  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Inspection Workflow Overview

Infrastructure inspections can be scheduled and recorded for any physical node (`hostel`, `building`, `floor`, `room`, `bed`, `facility`).

```mermaid
flowchart TD
    A[Start Inspection] --> B[Evaluate Condition Rating & Risk Level]
    B --> C{Risk Level Critical or High?}
    C -- Yes --> D[Create Inspection Record]
    D --> E[Auto-Spawn Maintenance Task in maintenance_tasks]
    E --> F[Link Task ID to Inspection Record]
    C -- No --> G[Create Standard Inspection Record]
    F --> H[Update Room / Facility Status]
    G --> H
    H --> I[Complete Inspection Lifecycle]
```

---

## 2. Condition & Risk Matrices

### Condition Ratings:
- **Excellent:** Like-new condition; no wear or defects.
- **Good:** Minor normal wear; fully operational.
- **Fair:** Noticeable wear; functional but requiring preventive maintenance.
- **Poor:** Substantial defects or non-operational sub-components.
- **Critical:** Hazardous or structurally compromised; requires immediate intervention.

### Automated Task Spawning Trigger:
When `condition_rating` or `risk_level` is set to `Critical` or `High`:
- An automated maintenance task is inserted into `maintenance_tasks`.
- Title: `"Remediate <RiskLevel> Risk Defect on <EntityType> #<EntityId>"`.
- Priority: `"Critical"` or `"High"`.
- Status: `"Open"`.
- Category: `"Infrastructure Inspection Defect"`.
- The generated `maintenance_task_id` is linked directly to the `infrastructure_inspections` record for end-to-end traceability.
