# Phase 39 — Cross-Module Integration Map

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Cross-Module Integration Matrix

The following table documents the active integrations linking HMS operational modules through the Centralized Event Integration Engine:

| Source Module | Trigger Event | Consumer / Target Module | Target Action / Business Logic |
| :--- | :--- | :--- | :--- |
| **Admission** | `STUDENT.ADMISSION_APPROVED` | **Workflows** (M4.22) | Initiates student onboarding & enrollment workflow |
| **Student** | `STUDENT.ENROLLED` | **Accommodation** (M4.08) | Updates room & bed eligibility roster |
| **Student** | `STUDENT.CHECKED_OUT` | **Clearance** (M4.10) / **Accommodation** | Releases bed assignment, starts clearance task |
| **Accommodation**| `ACCOMMODATION.ROOM_ALLOCATED` | **Notifications** (M4.21) | Dispatches smart pass allocation alert to student |
| **Accommodation**| `ACCOMMODATION.MAINTENANCE_MARKED` | **Tasks** (M4.23) | Recalculates bed inventory, flags room for repair |
| **Finance** | `FINANCE.INVOICE_GENERATED` | **Notifications** (M4.21) | Sends fee invoice due notification |
| **Finance** | `FINANCE.PAYMENT_VERIFIED` | **Tasks** / **Accounting** (M4.14)| Updates general ledger, creates receipt archive |
| **Finance** | `FINANCE.PAYMENT_FAILED` | **Tasks** (M4.23) | Creates follow-up collection task for accounts |
| **HR** | `HR.EMPLOYEE_EXITED` | **Security** / **Workflows** | Revokes digital access, triggers staff clearance |
| **Procurement** | `PROCUREMENT.PO_APPROVED` | **Stores** (M4.19) | Authorizes vendor shipment receiving |
| **Inventory** | `INVENTORY.STOCK_LOW_THRESHOLD`| **Tasks** (M4.23) | Creates emergency buffer stock re-order task |
| **Maintenance** | `MAINTENANCE.WORK_COMPLETED` | **Tasks** (M4.23) | Generates QA inspection task with SoD enforcement |
| **Security** | `SECURITY.INCIDENT_ESCALATED` | **Notifications** / **Emergency** | Dispatches warden security alert, logs timeline |
| **Emergency** | `EMERGENCY.ACTIVATION_TRIGGERED`| **Notifications** (M4.21) | Triggers campus-wide multi-channel emergency broadcast |
| **Healthcare** | `MEDICAL.EMERGENCY_LOGGED` | **Transport** / **Tasks** | Dispatches ambulance task, alerts hostel warden |
| **Transport** | `TRANSPORT.SCHEDULE_CHANGED` | **Notifications** (M4.21) | Notifies registered resident commuters |
| **Compliance** | `COMPLIANCE.INSPECTION_FAILED` | **Tasks** (M4.23) | Initiates corrective action (CAPA) SLA task |
| **Tasks** | `TASK.SLA_BREACHED` | **Notifications** (M4.21) | Dispatches breach escalation alert to supervisor |

---

## 2. Integration Boundaries & Non-Negotiable Isolation

1. **Zero Direct Foreign Writes**: No module writes directly into another module's database tables. All state synchronizations occur through event publishing and target service APIs.
2. **Backward Compatibility**: Existing domain endpoints and direct service callers remain 100% operational.
