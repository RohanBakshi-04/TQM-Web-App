# HMS Enterprise Edition — Master Data Management (MDM) Architecture Guide
**Document Reference:** `docs/phase_03_master_data/HMS_MASTER_DATA_MANAGEMENT_GUIDE.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Enterprise Technical Standard & Operational Policy  
**System Version:** HMS Enterprise Edition 2.4.0  

---

## 1. Executive Summary & Architectural Vision

In complex enterprise environments such as large collegiate residential networks, data fragmentation and inconsistent definitions lead to operational friction, compliance failures, and compromised audit trails. The **Hostel Management System (HMS) Enterprise Edition** implements a centralized **Master Data Management (MDM)** architecture establishing an authoritative Single Source of Truth (SSOT) across all 15 operational domains.

The Phase 03 MDM engine ensures that every operational transaction—whether a student bed allotment, meal attendance scan, medical dispensation, maintenance work order, or fee invoice—derives its reference keys strictly from governed, validated, and normalized master records.

```
+--------------------------------------------------------------------------------------------------+
|                                    CENTRAL MDM ENGINE CORE                                      |
|                                                                                                  |
|   +-----------------------+    +-----------------------+    +--------------------------------+   |
|   |  Physical Facilities  |    |  Academic Structures  |    | Organizational Designations   |   |
|   |  - Campuses (3)       |    |  - Academic Years (3) |    |  - Institutional Ranks (10)   |   |
|   |  - Hostels (4)        |    |  - Semesters (2)      |    |  - Pay Bands & Clearances      |   |
|   |  - Rooms & Beds (321) |    |  - Degree Programmes  |    |  - Role / Rank Separation      |   |
|   +-----------+-----------+    +-----------+-----------+    +---------------+----------------+   |
|               |                            |                                |                    |
|               +----------------------------+--------------------------------+                    |
|                                            |                                                     |
|                                            v                                                     |
|                           +----------------------------------+                                   |
|                           |  Master Change Log & Audit Trail |                                   |
|                           |  - Pre/Post Image Capture (JSON) |                                   |
|                           |  - Strict User Attribution       |                                   |
|                           |  - Cryptographic Change Verif.   |                                   |
|                           +----------------------------------+                                   |
|                                            |                                                     |
+--------------------------------------------|-----------------------------------------------------+
                                             v
+--------------------------------------------------------------------------------------------------+
|                                OPERATIONAL MODULE INTEGRATION                                    |
|                                                                                                  |
|   [Allocations]   [Attendance]   [Grievances]   [Finance & Billing]   [Maintenance]   [Clinic]   |
+--------------------------------------------------------------------------------------------------+
```

---

## 2. Core MDM Principles & Governance Laws

1. **Golden Record Uniqueness:** Each real-world entity (facility, student, employee, service offering, academic cycle) is represented by exactly one immutable canonical record.
2. **Strict Foreign Key Referential Integrity:** All operational tables bind directly to master primary keys. Database-level `PRAGMA foreign_keys = ON;` strictly enforces referential validity.
3. **Poka-Yoke Defensive Configuration:** Destructive deletion of referenced master entities is strictly blocked (`ON DELETE RESTRICT` or soft-archive flags). Historical financial and disciplinary records can never be orphaned.
4. **Separation of RBAC Roles from Organizational Designations:** System permissions are granted via RBAC `roles`, while institutional titles, pay scales, and reporting hierarchies are governed by `designations`.
5. **Single Active Academic Calendar:** Exactly one `academic_years` record may hold `is_active = 1` concurrently. Activation of a new academic year automatically transitions predecessors via transactional atomic switches.

---

## 3. Master Entity Domains & Schemas

### 3.1 Physical Facility Master Domain
Governed by the 6-tier hierarchical model:
- **Campuses:** Physical institutional grounds (e.g., North Campus, South Campus).
- **Hostels:** Autonomous residential facilities with distinct rules, warden administration, and gender segregation policies.
- **Buildings & Wings:** Structural blocks within a hostel.
- **Floors:** Structural levels providing vertical partitioning.
- **Rooms:** Living units classified by occupancy type (Single, Double, Triple, Dormitory).
- **Beds:** The discrete, trackable atomic unit of accommodation (`A`, `B`, `C`).

### 3.2 Academic Master Domain (Migration 033)
- `academic_years`: Institutional operational cycle (e.g., `AY-2026-27`, 2026-07-01 to 2027-06-30).
- `academic_semesters`: Terms within an academic year (e.g., `SEM-ODD-26`, `SEM-EVEN-27`).
- `academic_programmes`: Degree programs offered by academic departments (e.g., `B.Tech Computer Science`, `B.Sc Nursing`).
- `departments`: Functional university divisions (17 established academic and operational departments).

### 3.3 Organizational & Human Resource Master Domain
- `designations`: Staff job titles, pay bands, trade categories, and security clearance levels (e.g., `Chief Warden`, `Maintenance Plumber`, `Medical Officer`).
- `staff`: Institutional employee records linked to `designations` and `departments`.
- `users`: Authentication identities tied to staff, students, or guardians, mapped to system RBAC `roles`.

### 3.4 Maintenance & Operational Service Catalog
- `service_catalog`: Standardized service requests (e.g., `PLUMB-01: Tap Repair`, `ELEC-02: Circuit Breaker Reset`). Contains trade categories, priority classifications, material requirement indicators, and default SLA resolution targets in hours.

---

## 4. Entity Lifecycle & State Machine

Master records follow a rigorous lifecycle model to prevent operational disruption:

```mermaid
stateDiagram-v2
    [*] --> DRAFT : Record Formulated
    DRAFT --> PENDING_APPROVAL : Submitted for Governance Review
    PENDING_APPROVAL --> ACTIVE : Superadmin Approval
    PENDING_APPROVAL --> REJECTED : Policy Non-Compliance
    ACTIVE --> SUSPENDED : Temporary Operational Freeze
    SUSPENDED --> ACTIVE : Reinstated
    ACTIVE --> RETIRED : Superseded by New Academic/Operational Cycle
    RETIRED --> ARCHIVED : Historical Preservation (Read-Only)
    ARCHIVED --> [*]
```

- **Draft:** Entity definition prepared but not visible to operational workflows.
- **Active:** Available for transactional allocation, billing, scheduling, and logging.
- **Suspended:** Temporarily hidden from new selections; active assignments continue.
- **Retired:** Deprecated for new transactions; historical transactions remain intact.
- **Archived:** Read-only historical record retained for audit, statutory inquiries, and reporting.

---

## 5. Duplicate Detection & Collision Prevention Engine

To maintain golden record integrity, the MDM engine implements dual-tier duplicate detection:

### 5.1 Deterministic Matching
Executes exact indexed queries against normalized fields:
- Institutional Identification Codes (Enrollment Number, Roll Number, Employee ID).
- Contact Fingerprints (E.164 phone numbers, canonicalized email addresses).
- Facility Identifiers (Compound key: `hostel_id` + `room_number` + `bed_code`).

### 5.2 Heuristic & Fuzzy Matching
Calculates token-based string similarity using Levenshtein distance metrics:
$$\text{Similarity}(s_1, s_2) = 1 - \frac{\text{LevenshteinDistance}(s_1, s_2)}{\max(|s_1|, |s_2|)}$$
Records exceeding the configurable threshold (default `0.85` or 85%) are flagged as suspected collisions and presented to administrators with field comparison analysis and recommended actions (`MERGE`, `FLAG_ALIAS`, or `REJECT`).

---

## 6. Audit Trail & Master Change Logging

All modifications to master tables (`INSERT`, `UPDATE`, `DELETE`, `ACTIVATE`) are captured by the `master_data_change_logs` audit engine:
- **Timestamp:** Precise UTC timestamp.
- **Entity Type & Identifier:** Target entity table and primary key.
- **Change Type:** Classification (`CREATE`, `UPDATE`, `DEPRECATE`, `ACTIVATE`).
- **Old / New State Payload:** JSON-serialized pre-image and post-image.
- **Attribution:** Authenticated user ID and IP address of the modifying administrator.
- **Reversibility:** Master change logs enable point-in-time state reconstruction for data governance compliance.

---

## 7. Operational Best Practices

1. **Bulk Upload Governance:** Always validate foreign keys against the MDM API before committing student cohort or staff imports.
2. **Academic Transition Window:** Activate the upcoming academic year only after completing end-of-term fee reconciliation and room vacate audits.
3. **Trade Categorization:** Keep `service_catalog` trades strictly aligned with staff `designations` trade categories to maintain accurate automated ticket dispatching.
