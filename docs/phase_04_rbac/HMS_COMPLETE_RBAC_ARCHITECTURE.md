# HMS Complete RBAC, ABAC & ReBAC Authorization Architecture

**Document ID:** HMS-SEC-DOC-04A  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Enterprise System Specification  
**Status:** Approved & Verified  

---

## 1. Executive Summary & Quality Objective (TQM Q05)
The Hostel Management System (HMS) Enterprise Edition employs a multi-tiered, defense-in-depth authorization framework blending **Role-Based Access Control (RBAC)**, **Attribute-Based Access Control (ABAC)**, and **Relationship-Based Access Control (ReBAC)** with **Poka-Yoke Trade Isolation**.

Every operational endpoint and database transaction is governed by the principle of **least privilege**, zero-trust verification, and default-deny enforcement. Sub-10 millisecond policy evaluation is achieved through an in-memory cached policy engine with atomic cache invalidation upon any role mutation or delegation grant.

---

## 2. Multi-Model Authorization Taxonomy

```
+-----------------------------------------------------------------------------------+
|                        HMS ENTERPRISE ACCESS GATEWAY                              |
+-----------------------------------------------------------------------------------+
                                          |
                        +-----------------+-----------------+
                        |  Token / Identity Verification    |
                        +-----------------+-----------------+
                                          |
                +-------------------------+-------------------------+
                |                         |                         |
        [Level 1: RBAC]           [Level 2: ReBAC]          [Level 3: ABAC]
     Role & Permission Gate    Relationship Isolation     Attribute Constraints
     - 32 Stakeholder Roles    - Student owns profile    - Facility tenancy
     - 270+ Permissions        - Parent linked to ward   - Trade specialty (Plumber)
     - Standard / Sensitive    - Warden scoped to hostel - Time-window / Leave pass
                |                         |                         |
                +-------------------------+-------------------------+
                                          |
                        +-----------------+-----------------+
                        |     Poka-Yoke Trade Isolation     |
                        | (e.g. Plumber != Mess Rations)    |
                        +-----------------+-----------------+
                                          |
                        +-----------------+-----------------+
                        |  Separation of Duties (SoD) Gate  |
                        | (No Self-Approval / Maker-Checker)|
                        +-----------------+-----------------+
                                          |
                        +-----------------+-----------------+
                        |   Audit & Immutable Log Ledger    |
                        +-----------------------------------+
```

### 2.1 Role-Based Access Control (RBAC)
- **Role Hierarchy**: 32 distinct stakeholder roles distributed across 5 operational tiers (Executive Leadership, Residential Management, Technical & Facility Operations, Academic & Welfare Services, Resident Stakeholders).
- **Permission Assignment**: Granular permissions (over 270 registered) assigned via `role_permissions` join table, preventing permission creep.
- **Sensitivity Tiers**: Standard operations vs. Sensitive classifications (`sensitive:medical_read`, `sensitive:grievance_read`, `sensitive:finance_audit`).

### 2.2 Relationship-Based Access Control (ReBAC)
- **Resident Ownership**: Students can exclusively read and interact with their own profile, room allocation records, attendance logs, and fee ledgers.
- **Parent-Ward Binding**: Parents and guardians are cryptographically mapped via `parent_student_map` and restricted strictly to their biological ward records.
- **Warden Hostel Scoping**: Assistant wardens and chief wardens are scoped to resident students allocated within their designated physical hostel blocks.

### 2.3 Attribute-Based Access Control (ABAC) & Poka-Yoke Trade Scoping
- **Contextual Attributes**: Active semester status, residential enrollment validity, night-curfew window validation for outpasses.
- **Trade Isolation**:
  - `plumber`: Restrictively scoped to inventory categories `plumbing`, `sanitary`, `drainage`, `pipes`, `taps`.
  - `electrician`: Scoped to `electrical`, `wiring`, `lighting`, `appliances`.
  - `carpenter`: Scoped to `carpentry`, `furniture`, `wood`, `locks`.
  - `head_chef` / `mess_manager`: Scoped to `groceries`, `dairy`, `food`, `dining`.
  - `housekeeping_staff`: Scoped to `cleaning`, `detergent`, `sanitation`.

---

## 3. High-Performance Policy Engine Architecture

1. **Dependency Injection**: FastAPI `Depends(require_any_permission(...))` and `Depends(require_sensitive_access(...))` pre-route interceptors.
2. **Two-Tier Cache**:
   - `_USER_AUTH_CACHE`: Thread-safe dictionary storing evaluated user permissions, active delegations, and temporary grants.
   - `_ROLE_PERM_CACHE`: Cache mapping role IDs to active permission lists.
3. **Reactive Cache Invalidation**: Automatic eviction on delegation creation, delegation revocation, temporary access grant, or role assignment change.
4. **Target Latency**: Authorization check overhead < 0.5ms (verified across test suite).

---

## 4. Database Schema Integration (Migration 034)
The RBAC framework is backed by 4 dedicated tables in `data/hostel_web.db`:
- `user_delegations`: Complete audit history of temporary authority delegations.
- `temporary_access_grants`: Time-bound permission assignments with expiry timestamps.
- `privileged_access_logs`: Immutable ledger of elevated access and emergency break-glass sessions.
- `authorization_audit_logs`: Detailed operational logging of all security and access control decisions.
