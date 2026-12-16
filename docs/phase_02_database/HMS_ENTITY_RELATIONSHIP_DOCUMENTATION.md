# HMS Enterprise Edition 2.4.0 — Entity-Relationship Documentation & Domain Topology

**Phase:** Phase 02 / 60 — Database Schema Audit, Normalization & Migration Management  
**Date of Audit:** November 16, 2026  
**Auditor:** Principal Database Architect, Senior Backend Engineer & Database Reliability Engineer  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  

---

## 1. Executive Domain Topology

The **Hostel Management System Enterprise Edition** implements a cohesive relational data model linking physical facility infrastructure, stakeholder identities, student lifecycles, treasury finances, dining logistics, and statutory governance.

```mermaid
graph TD
    subgraph "1. Physical Facility Hierarchy"
        Inst["institutions (1)"] --> Camp["campuses (N)"]
        Camp --> Host["hostels (N)"]
        Host --> Bld["buildings (N)"]
        Bld --> Flr["floors (N)"]
        Flr --> Rm["rooms (N)"]
        Rm --> Bed["beds (N)"]
    end

    subgraph "2. Student & Identity Lifecycle"
        User["users (1)"] --> Stu["students (1)"]
        User --> Staff["staff_profiles (1)"]
        Stu --> ParMap["parent_student_mapping (N:M)"]
        ParMap --> Par["parents (N)"]
        User --> URole["user_roles (N:M)"]
        URole --> Role["roles (N)"]
        Role --> RPerm["role_permissions (N:M)"]
        RPerm --> Perm["permissions (N)"]
    end

    subgraph "3. Residential Allocation & Welfare"
        Stu --> Alloc["room_allocations (1:N)"]
        Bed --> Alloc
        Stu --> Att["attendance (1:N)"]
        Stu --> Lvg["leave_applications (1:N)"]
        Stu --> Grv["grievances (1:N)"]
        Stu --> Inq["inquiry_hearings (1:N)"]
    end

    subgraph "4. Treasury, Invoicing & Dining"
        Fee["fee_structures (1)"] --> Inv["invoices (N)"]
        Stu --> Inv
        Inv --> InvItem["invoice_items (1:N)"]
        Inv --> Pay["payments (1:N)"]
        Stu --> MessSub["student_mess_subscriptions (1:N)"]
        MessSub --> MessPlan["mess_plans (1)"]
        Recipe["recipes (1)"] --> Ing["recipe_ingredients (N)"]
        Ing --> Stock["inventory_items (1)"]
    end
```

---

## 2. Core Relational Clusters & Cardinalities

### 2.1. Physical Infrastructure & Capacity Cluster
- **Hierarchy:** `institutions (1)` -> `campuses (N)` -> `hostels (N)` -> `buildings (N)` -> `floors (N)` -> `rooms (N)` -> `beds (N)`.
- **Cardinality:**
  - One Institution to many Campuses (`1:N`).
  - One Campus to many Hostels (`1:N`).
  - One Hostel to many Residential Buildings / Blocks (`1:N`).
  - One Building to many Floors (`1:N`).
  - One Floor to many Rooms (`1:N`).
  - One Room to many Beds (`1:N`, bounded by `rooms.capacity`).
- **Enforcement:** Restrictive delete policies (`ON DELETE RESTRICT`) prevent deleting occupied hostels, rooms, or beds while active allocations exist.

### 2.2. Student & Identity Cluster
- `users (1)` <-> `students (1)`: 1-to-1 link via `students.user_id = users.id`.
- `students (1)` <-> `parents (N)`: Many-to-many relationship mediated by `parent_student_mapping (student_id, parent_id, relationship_type)`.
- `users (1)` <-> `roles (N)`: Many-to-many relationship mediated by `user_roles (user_id, role_id)`.
- `roles (1)` <-> `permissions (N)`: Many-to-many relationship mediated by `role_permissions (role_id, permission_id)`.

### 2.3. Accommodation & Poka-Yoke Allotment Cluster
- `room_allocations`:
  - `student_id REFERENCES students(id)`
  - `bed_id REFERENCES beds(id)`
  - `room_id REFERENCES rooms(id)`
  - `allocated_by REFERENCES users(id)`
- **Poka-Yoke Constraint:** Partial unique index `CREATE UNIQUE INDEX idx_alloc_active_bed ON room_allocations(bed_id) WHERE allocation_status = 'Active';` mathematically prohibits double allocation of an occupied bed.

### 2.4. Financial Treasury & Cashier Cluster
- `fee_structures (1)` -> `invoices (N)`: Defines standard tuition, hostel, and utility schedules.
- `invoices (1)` -> `invoice_items (N)`: Itemized invoice line items.
- `invoices (1)` -> `payments (N)`: Tracks full, partial, and installment settlements.
- `cashier_shifts (1)` -> `payments (N)`: Reconciles cash collected during cashier working hours.

### 2.5. Mess & Culinary Supply Chain Cluster
- `mess_plans (1)` -> `student_mess_subscriptions (N)`: Connects meal plans (Veg, Non-Veg) to students.
- `recipes (1)` -> `recipe_ingredients (N)`: Connects dishes to raw pantry inventory items (`inventory_items`).
- Dynamic BOM Calculation: Scales ingredient quantities by meal attendance headcount.

---

## 3. Entity Integrity & Deletion Governance Rules

| Relationship Entity Pair | Deletion Policy | Business Justification & Compliance Requirement |
| :--- | :---: | :--- |
| `hostels` -> `campuses` | `ON DELETE RESTRICT` | Prevents accidental institutional erasure while facilities exist. |
| `rooms` -> `floors` | `ON DELETE RESTRICT` | Preserves bed capacity and historical room occupancy records. |
| `beds` -> `rooms` | `ON DELETE RESTRICT` | Cannot delete beds that have active or historical student allotments. |
| `room_allocations` -> `students` | `ON DELETE RESTRICT` | Critical residential legal proof; historical allocations must never be deleted. |
| `invoices` -> `students` | `ON DELETE RESTRICT` | Institutional financial accounting ledger; audit records cannot be purged. |
| `payments` -> `invoices` | `ON DELETE RESTRICT` | Banking reconciliation and tax compliance proof. |
| `audit_logs` -> `users` | `ON DELETE SET NULL` | Immutable audit trail: if an administrator account is decommissioned, audit actions remain intact with NULL user ID. |
| `grievance_attachments` -> `grievances`| `ON DELETE CASCADE` | Supporting evidence attachments are cleanly expunged if a draft grievance is purged. |
