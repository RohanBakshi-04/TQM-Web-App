# HMS Enterprise Edition — Accommodation Transfer Architecture
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Scope:** Room/Bed Transfer Request, Multi-Stage Approvals & Atomic Execution

---

## 1. Overview
The Accommodation Transfer Engine governs intra-hostel and inter-hostel bed migrations. It ensures that students can request room or bed changes for valid institutional, medical, or administrative reasons while guaranteeing zero dual-allocation windows and complete audit tracking.

---

## 2. Transfer Categories & Priorities
The system categorizes transfer requests according to operational priority:

| Category | Typical Justification | Priority Level | Documentation Required |
| :--- | :--- | :--- | :--- |
| **Medical Requirement** | Surgery recovery, physical disability, asthma | High (Priority 1) | Medical Certificate |
| **Maintenance Issue** | Uninhabitable room, structural repairs | High (Priority 1) | Maintenance Work Order |
| **Accessibility Requirement** | Ground floor need, ramp access | High (Priority 1) | Disability Assessment |
| **Administrative Decision** | Discipline, cohort consolidation, re-zoning | Normal (Priority 2) | Admin Directive |
| **Roommate Conflict** | Irreconcilable interpersonal disputes | Medium (Priority 3) | Warden Counseling Note |
| **Student Preference** | Study preference, proximity to colleagues | Low (Priority 4) | Student Application |

---

## 3. Transfer Lifecycle & Atomic Execution
The transfer process follows a 4-stage pipeline:

```mermaid
flowchart TD
    A[Student Submits Transfer Request] --> B{Warden Review}
    B -- Rejects --> C[Transfer Status: Rejected]
    B -- Approves --> D[Transfer Status: Approved]
    D --> E{Authoritative Execution Trigger}
    E --> F[Atomic DB Transaction]
    F --> G[1. Old Allocation -> Transferred]
    F --> H[2. Old Bed -> Available]
    F --> I[3. New Allocation -> Active]
    F --> J[4. Target Bed -> Occupied]
    F --> K[5. Room Capacity Recalculation]
    G & H & I & J & K --> L[Commit Transaction]
    L --> M[New Active Tenancy Established]
```

---

## 4. Zero Dual-Allocation Guarantee (Poka-Yoke)
In enterprise hostel management, a resident must never simultaneously hold more than one active bed tenancy. To guarantee this invariant:
1. `room_allocations` enforces a partial unique index:
   ```sql
   CREATE UNIQUE INDEX uq_active_student_allocation 
   ON room_allocations(student_id) 
   WHERE allocation_status = 'Active';
   ```
2. The transfer transaction executes `UPDATE room_allocations SET allocation_status = 'Transferred' ...` for the existing allocation **prior** to creating the new record.
3. If an allocation attempt violates this constraint, SQLite aborts the transaction immediately with a constraint violation, ensuring zero dual-occupancy window at all times.
