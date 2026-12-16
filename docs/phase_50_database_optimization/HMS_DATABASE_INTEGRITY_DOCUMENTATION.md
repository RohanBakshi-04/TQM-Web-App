# HMS Database Integrity & Relational Architecture Documentation

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Response Time Reduction (< 10ms SLA) & Data Integrity Assurance (Zero Defects)

---

### 1. Executive Summary

The Hostel Management System (HMS) Enterprise Edition relies on a high-reliability SQLite database operating in Write-Ahead Logging (WAL) mode. This document provides a complete technical reference for database integrity, relational architecture, constraints enforcement, orphan prevention, and enterprise auditing established under Module 4.35 (Phase 50).

As of Phase 50, the database encapsulates **672 tables**, **1,112 indexes**, and strict foreign key referential integrity with zero orphaned records across all institutional entities.

---

### 2. Relational Integrity Architecture

```mermaid
flowchart TD
    subgraph Core Relational Backbone
        INST[Institutions] --> BLDG[Hostel Blocks]
        BLDG --> ROOMS[Rooms: 166 Total]
        ROOMS --> BEDS[Beds: 321 Total]
        BEDS --> ALLOC[Room Allocations]
        STUD[Students: 250 Active Cohort] --> ALLOC
        STUD --> INV[Invoices]
        INV --> PAY[Payments]
        STUD --> ATT[Nightly Attendance]
        STUD --> OP[Outpasses & Gate Logs]
    end

    subgraph Phase 50 Optimization & Guardrails
        IDEM[idempotency_keys]
        LOCK[db_concurrency_locks]
        METRIC[db_query_metrics]
        AUDIT[db_integrity_audit_logs]
        MAINT[db_maintenance_windows]
    end

    ALLOC -.-> LOCK
    INV -.-> IDEM
    PAY -.-> IDEM
    ATT -.-> AUDIT
```

#### 2.1 The Seven Invariant Principles

The database enforces seven immutable operational invariants across all CRUD transactions:
1. **Student Cohort**: Exactly 250 active residential students enrolled across institutions.
2. **Room Count**: Exactly 166 physical hostel rooms cataloged and maintained.
3. **Bed Allocation**: Exactly 250 occupied beds corresponding to the active cohort.
4. **Bed Availability**: Exactly 71 vacant/available beds ready for incoming reservations.
5. **Total Bed Inventory**: Exactly 321 registered beds (`250 occupied + 71 available = 321`).
6. **Referential Integrity**: Exactly 0 foreign key violations (`PRAGMA foreign_key_check` returns empty set).
7. **B-Tree Structural Integrity**: SQLite `PRAGMA integrity_check` returns `ok`.

---

### 3. Constraint Hardening

#### 3.1 Primary & Foreign Keys
Every table is provisioned with an explicit integer or UUID primary key:
- Foreign keys strictly declare `ON DELETE RESTRICT` or `ON DELETE CASCADE` based on lifecycle dependency.
- Transactional tables (e.g., `invoices`, `payments`, `room_allocations`, `students`) use `ON DELETE RESTRICT` to ensure financial and demographic records cannot be severed.
- Ephemeral logs (e.g., `notification_dispatches`, `session_tokens`) use `ON DELETE CASCADE` or `ON DELETE SET NULL`.

#### 3.2 Unique Partial Indexes
To eliminate concurrency race conditions without degrading write performance on historical records, partial unique indexes are enforced:
- **`uq_active_bed_allocation`**:
  ```sql
  CREATE UNIQUE INDEX uq_active_bed_allocation 
  ON room_allocations(bed_id) 
  WHERE allocation_status = 'Active';
  ```
  Prevents double-booking or concurrent dual-assignment of any bed.
- **`uq_active_student_allocation`**:
  ```sql
  CREATE UNIQUE INDEX uq_active_student_allocation 
  ON room_allocations(student_id) 
  WHERE allocation_status = 'Active';
  ```
  Guarantees that no student can hold more than one active bed allocation simultaneously.
- **`uq_attendance_student_date`**:
  Enforces single daily attendance records per resident per roll-call session.

#### 3.3 Domain CHECK Constraints
- **Bed Status**: `status IN ('Available', 'Occupied', 'Maintenance', 'Under Maintenance', 'Reserved', 'Blocked', 'Out of Service', 'Temporarily Unavailable')`
- **Allocation Fee Status**: `fee_status IN ('Paid', 'Pending', 'Overdue', 'Waived')`
- **Allocation Status**: `allocation_status IN ('Active', 'Vacated', 'Transferred', 'Cancelled')`
- **Inventory Stock**: `quantity_in_stock >= 0` (Strictly forbids negative inventory).
- **Payment Amount**: `amount > 0` and `status IN ('Completed', 'Pending', 'Failed', 'Refunded', 'Reversed')`.

---

### 4. Integrity Verification & Audit API

Under `/api/v1/database/integrity-audit`, authorized administrators (`database.read`, `database.manage`) can trigger automated consistency checks:

```http
POST /api/v1/database/integrity-audit
Authorization: Bearer <TOKEN>
Content-Type: application/json

{}
```

**Audit Diagnostic Output:**
```json
{
  "audit_code": "INT-20261119-91C083",
  "status": "PASS",
  "quick_check": "ok",
  "foreign_key_violations": [],
  "violation_count": 0,
  "orphaned_records_summary": {
    "orphaned_allocations_beds": 0,
    "orphaned_allocations_students": 0,
    "orphaned_invoices_students": 0,
    "orphaned_payments_invoices": 0
  },
  "invariant_checks": {
    "total_students": 250,
    "total_rooms": 166,
    "occupied_beds": 250,
    "available_beds": 71,
    "total_beds": 321,
    "invariants_healthy": true
  },
  "duration_seconds": 0.045
}
```

---

### 5. Conclusion

Module 4.35 establishes an enterprise-grade relational safety envelope. Combined with WAL mode, advisory concurrency locks, and idempotency safeguards, the database maintains absolute data integrity across all academic terms.
