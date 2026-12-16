# Phase 39 — Centralized Event Registry Documentation

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Registry Purpose

The `integration_event_registry` provides an authoritative catalogue of all structured domain events emitted across the Hostel Management System. It governs event schemas, version contracts, default operational priorities, and consumer access control.

---

## 2. Standard Seeded Domain Events

| Event Code | Event Category | Source Module | Priority | Description |
| :--- | :--- | :--- | :---: | :--- |
| `STUDENT.ADMISSION_APPROVED` | Student_Lifecycle | Admission | High | Emitted when student application is approved |
| `STUDENT.ENROLLED` | Student_Lifecycle | Student | Normal | Student officially joins hostel roster |
| `STUDENT.CHECKED_OUT` | Student_Lifecycle | Student | High | Student vacates room and initiates clearance |
| `STUDENT.STATUS_CHANGED` | Student_Lifecycle | Student | Normal | Student active/suspended/graduated status changes |
| `ACCOMMODATION.ROOM_ALLOCATED` | Accommodation | Accommodation | High | Room and bed assigned to resident |
| `ACCOMMODATION.ROOM_TRANSFERRED` | Accommodation | Accommodation | Normal | Resident transfers to alternate room/bed |
| `ACCOMMODATION.MAINTENANCE_MARKED`| Accommodation | Accommodation | Normal | Room taken offline for repair |
| `FINANCE.INVOICE_GENERATED` | Financial | Finance | Normal | Student term fee or utility bill generated |
| `FINANCE.PAYMENT_VERIFIED` | Financial | Finance | High | Fee payment confirmed and reconciled |
| `FINANCE.PAYMENT_FAILED` | Financial | Finance | High | Counter or online gateway payment rejected |
| `FINANCE.REFUND_APPROVED` | Financial | Finance | Normal | Security deposit refund approved |
| `HR.EMPLOYEE_ONBOARDED` | Human_Resources | HR | Normal | New hostel warden or staff member appointed |
| `HR.LEAVE_APPROVED` | Human_Resources | HR | Normal | Staff duty leave authorized |
| `HR.EMPLOYEE_EXITED` | Human_Resources | HR | High | Staff termination or resignation processed |
| `PROCUREMENT.PO_APPROVED` | Procurement_Inventory | Procurement | Normal | Purchase order sanctioned |
| `PROCUREMENT.GOODS_RECEIVED` | Procurement_Inventory | Procurement | Normal | Store manager signs GRN |
| `INVENTORY.STOCK_LOW_THRESHOLD` | Procurement_Inventory | Inventory | High | Critical item quantity drops below minimum buffer |
| `MAINTENANCE.REQUEST_SUBMITTED` | Facility_Maintenance | Maintenance | Normal | Work order or resident repair request logged |
| `MAINTENANCE.WORK_COMPLETED` | Facility_Maintenance | Maintenance | Normal | Field technician completes physical repair |
| `SECURITY.INCIDENT_ESCALATED` | Security_Emergency | Security | Critical | Security threat or curfew violation escalated |
| `EMERGENCY.ACTIVATION_TRIGGERED` | Security_Emergency | Emergency | Critical | Fire, medical, or life-safety emergency declared |
| `EMERGENCY.EVACUATION_ORDERED` | Security_Emergency | Emergency | Critical | Campus siren and assembly roll-call initiated |
| `MEDICAL.APPOINTMENT_SCHEDULED` | Healthcare | Medical | Normal | Infirmary doctor visit booked |
| `MEDICAL.EMERGENCY_LOGGED` | Healthcare | Medical | Critical | Critical student health emergency registered |
| `TRANSPORT.SCHEDULE_CHANGED` | Transport | Transport | Normal | Bus route timing or destination revised |
| `TRANSPORT.VEHICLE_UNAVAILABLE` | Transport | Transport | High | Campus vehicle out of service for repair |
| `COMPLIANCE.INSPECTION_FAILED` | Compliance_TQM | Compliance | High | Hygiene or safety audit deficiency identified |
| `COMPLIANCE.ACTION_OVERDUE` | Compliance_TQM | Compliance | High | CAPA resolution SLA missed |
| `TASK.SLA_BREACHED` | System | Tasks | High | Phase 38 Task resolution SLA milestone missed |
