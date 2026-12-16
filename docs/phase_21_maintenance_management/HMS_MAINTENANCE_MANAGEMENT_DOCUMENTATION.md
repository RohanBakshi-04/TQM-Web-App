# HMS Enterprise Edition — Preventive, Corrective & Emergency Maintenance Management (Phase 21)

## 1. Executive Summary
The **Preventive, Corrective & Emergency Maintenance Management Module (Module 4.6)** provides the Hostel Management System (HMS) Enterprise Edition v2.4.0 with an institutional-grade facilities management, work order execution, and asset reliability platform.

It manages the complete maintenance lifecycle across hostel buildings, student rooms, electrical plants, plumbing systems, HVAC machinery, furniture, fire-safety assets, and general campus infrastructure. The module unifies three operational pillars:
1. **Preventive Maintenance**: Scheduled recurring inspections and maintenance routines that preserve capital asset longevity and prevent catastrophic breakdowns.
2. **Corrective Maintenance**: Triage, assignment, diagnosis, repair, and verification workflows resolving reported faults and infrastructure defects.
3. **Emergency Maintenance**: Rapid-response protocols for safety-critical failures (electrical fires, pipe bursts, structural hazards), enforcing automatic critical prioritization, immediate escalation, and safety access restrictions.

---

## 2. Architectural Pillars

```
                                      [ Maintenance Request ]
                                   (Student / Staff / Warden)
                                               │
                                               ▼
                              ┌──────────────────────────────────┐
                              │  Triage & Priority Engine (SLA)  │
                              │ (Critical / High / Medium / Low) │
                              └────────────────┬─────────────────┘
                                               │
               ┌───────────────────────────────┼───────────────────────────────┐
               │ Corrective                    │ Emergency                     │ Preventive
               ▼                               ▼                               ▼
    ┌────────────────────┐          ┌────────────────────┐          ┌────────────────────┐
    │ Work Order Created │          │ Immediate Dispatch │          │ Scheduled Routine  │
    │ (Scope, Estimates) │          │ (Life-Safety Rule) │          │ (Idempotent Run)   │
    └──────────┬─────────┘          └──────────┬─────────┘          └──────────┬─────────┘
               │                               │                               │
               └───────────────────────┬───────┴───────────────────────────────┘
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │  Technician & Team Assignment │
                       │   (Workload & Availability)   │
                       └───────────────┬───────────────┘
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │ Spare Parts Issue & Inventory │
                       │  (Stock_Out, Return, Paise)   │
                       └───────────────┬───────────────┘
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │ Work Execution & Diagnostics  │
                       │ (Labor Hours, Downtime Hours) │
                       └───────────────┬───────────────┘
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │ Inspection & Checklist Audit  │
                       │ (Critical Failure Validation) │
                       └───────────────┬───────────────┘
                                       │
                                       ▼
                       ┌───────────────────────────────┐
                       │ Work Order Formal Closure     │
                       │ - Sync Prompt 20 Fixed Asset  │
                       │ - Restore Room / Bed Status   │
                       │ - Post Financial / Labor Cost │
                       └───────────────────────────────┘
```

1. **Separation of Concerns & Module Reusability**:
   - Reuses existing student complaint records, room/bed allocations, fixed assets (`fixed_assets`), and inventory items (`inventory_items`).
   - Syncs directly with Prompt 20 (Fixed Assets) by logging `asset_maintenance_records` and restoring asset operational status upon work order completion.
   - Enforces inventory consistency: issuing spare parts decrements `inventory_items.quantity_in_stock` with transaction type `Stock_Out`, while unused parts are returned with `Stock_In`.
2. **Poka-Yoke Automated Facility Safeguards**:
   - When a work order affects room occupancy or structural safety, the room is placed under `Maintenance` status, preventing student allocations until verified by an authorized warden.
   - Checklist Invariant: Work orders with critical checklist failures are blocked from normal closure until resolved or explicitly overridden with documented justification.
3. **Idempotent Preventive Maintenance Generation**:
   - Recurring plans (Daily, Weekly, Monthly, Quarterly, Half-Yearly, Annually, Custom) advance their due dates systematically without spawning duplicate work orders for the same schedule date.
4. **Emergency Rapid-Response & Escalation**:
   - Automatically assigns `Critical` priority and `Life_Safety_Risk` severity, immediately converts to an emergency work order, records safety precautions, and supports multi-tier escalation (`Level_1_Supervisor` to `Level_4_Executive`).

---

## 3. Database Schema Overview (Migration 051)

Migration `051_m46_maintenance_preventive_corrective_emergency` introduced 13 normalized tables:
- `maintenance_categories`: Category master with default priority and SLA targets.
- `maintenance_teams`: Specialized maintenance units (Electrical, Plumbing, HVAC, Carpentry, Civil, General).
- `maintenance_team_members`: Technician-team bindings and roles.
- `maintenance_requests`: Centralized fault and maintenance tickets with priority/severity triage.
- `preventive_maintenance_plans`: Recurring maintenance plans, frequencies, and instructions.
- `work_orders`: Centralized work order lifecycle engine with labor/parts/vendor cost tracking in paise.
- `maintenance_checklists`: Configurable quality inspection checklists.
- `maintenance_checklist_items`: Individual inspection checklist standards and failure severities.
- `work_order_inspection_items`: Actual inspection observations, pass/fail results, and remarks.
- `work_order_parts`: Spare parts reservations, stock issue, consumption, and return.
- `maintenance_sla_policies`: Institutional response and resolution SLA configurations.
- `maintenance_escalation_history`: Multi-tier emergency and SLA breach escalation records.
- `maintenance_audit_logs`: Immutable action trail recording actor, timestamps, state transitions, and remarks.
