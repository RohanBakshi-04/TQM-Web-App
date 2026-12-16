# Enterprise Multi-Tenant Architecture Document
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Executive Summary & Architectural Overview
The Hostel Management System Enterprise Edition employs a **Shared Database, Shared Schema with Discriminator-Based Multitenancy** architecture. This design delivers maximum operational efficiency, consolidated reporting, and cross-institutional governance while maintaining strict cryptographic and logical boundaries between independent educational organizations.

```
                      +---------------------------------------+
                      |       Enterprise Administration       |
                      |          Super Admin Console          |
                      +---------------------------------------+
                                          |
                      +---------------------------------------+
                      |        Tenant Context Resolver        |
                      |   (Header: X-Institution-ID / JWT)    |
                      +---------------------------------------+
                                          |
                 +------------------------+------------------------+
                 |                                                 |
+---------------------------------+               +---------------------------------+
|   Institution 1 (Primary)       |               |    Institution 2 (Apex Tech)    |
|   Code: UCE-01                  |               |    Code: AITS-02                |
|   4 Campuses | 4 Hostels        |               |    1 Campus | 1 Hostel          |
|   250 Active Resident Students  |               |    Multi-Facility Growth Ready  |
+---------------------------------+               +---------------------------------+
                 \                                                 /
                  +-----------------------+-----------------------+
                                          |
                      +---------------------------------------+
                      |      Data Isolation & Access Control   |
                      |      - Foreign Key Enforcement        |
                      |      - Pre-flight Readiness Audits    |
                      |      - 7-Tier Tree Engine             |
                      |      - 10-Step Transfer Protocol      |
                      +---------------------------------------+
                                          |
                      +---------------------------------------+
                      |        SQLite WAL Engine (162 Tables) |
                      |        PRAGMA foreign_keys = ON       |
                      |        PRAGMA synchronous = NORMAL    |
                      +---------------------------------------+
```

---

### 2. Architectural Model Justification

| Architecture Option | Strengths | Weaknesses | Decision |
| :--- | :--- | :--- | :--- |
| **Database-per-Tenant** | Total physical isolation | Excessive overhead for 50+ institutions; schema migration complexity; no cross-institution analytics | Rejected |
| **Schema-per-Tenant** | Clean namespace separation | SQLite limitation; connection pool explosion; complex migrations | Rejected |
| **Shared Schema (Discriminator)** | Zero-downtime migrations; ultra-fast cross-campus queries; centralized backup; unified 7-tier hierarchy | Requires strict service-layer scoping and automated regression testing | **Adopted (Gold Standard)** |

---

### 3. Tenant Context Resolution Pipeline

Every incoming HTTP request resolves tenant context via the following deterministic pipeline:
1. **JWT Claim Extraction**: The user's active session token contains `institution_id` and assigned `roles`.
2. **Explicit Tenant Header Override**: Super Admins may supply `X-Institution-ID: <id>` to switch tenant focus.
3. **Role Validation Guard**:
   - `Super Admin`: Granted global traversal access across all institutions.
   - `Institutional Admin`: Strictly locked to their assigned `institution_id`. Any request referencing other institutions returns `403 Forbidden` or `404 Not Found`.
   - `Campus Director / Warden`: Scoped to specific `campus_id` and `hostel_id`.
   - `Student / Parent`: Restricted strictly to personal and ward records.
4. **Context Injection**: The verified `TenantContext` is injected into FastAPI route handlers via `get_tenant_context` dependency.

---

### 4. 7-Tier Hierarchical Domain Model

The platform structures all institutional assets across a recursive 7-tier tree:
1. **Tier 1: Institution** (`institutions` table) — Legal entity, accreditation, central policies.
2. **Tier 2: Campus** (`campuses` table) — Geographic locus, capacity ceiling, regional administration.
3. **Tier 3: Hostel** (`hostels` table) — Residential facility, curfew rules, mess type, gender policy.
4. **Tier 4: Building** (`buildings` table) — Physical architectural structure, wing designation.
5. **Tier 5: Floor** (`floors` table) — Vertical division, warden jurisdiction, emergency exits.
6. **Tier 6: Room** (`rooms` table) — Living unit, base price, room category, occupancy tier.
7. **Tier 7: Bed** (`beds` table) — Atomic inventory unit, allotment state, resident binding.

---

### 5. Cross-Tenant Security Boundaries & IDOR Prevention

- **Default-Deny Scoping**: Queries omit records without explicit tenant match unless the caller holds `super_admin`.
- **Integrity Poka-Yoke**: Hostel creation verifies that the designated `campus_id` belongs to the specified `institution_id`. Cross-entity mismatches trigger an immediate `400 Hierarchy Mismatch` rejection.
- **Deactivation Protection**: An institution or campus cannot be suspended or archived if active residents, unresolved complaints, or outstanding fees exist.
- **Transfers with Cryptographic Ledger**: Inter-campus and inter-hostel transfers follow an atomic two-phase commit that safely vacates the source bed and reserves the target bed.

---

### 6. Scaling & Performance Strategy
- **Index Tuning**: Composite indexes on `(institution_id, status)` and `(campus_id, is_active)` guarantee sub-millisecond query execution.
- **Read-Heavy Query Caching**: The 7-tier hierarchy engine caches tree structures with instant invalidation upon node updates.
- **WAL Concurrency**: SQLite in WAL mode handles multiple concurrent readers alongside transfer and allocation writes with zero blocking.
