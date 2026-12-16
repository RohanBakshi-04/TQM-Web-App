# HMS Enterprise Edition 2.4.0 — Database Migration & Schema Versioning Guide

**Phase:** Phase 02 / 60 — Database Schema Audit, Normalization & Migration Management  
**Date of Audit:** November 16, 2026  
**Auditor:** Principal Database Architect, Senior Backend Engineer & Database Reliability Engineer  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  

---

## 1. Migration Architecture & Versioning Philosophy

The HMS Enterprise Edition utilizes a sequential, version-tracked migration engine residing in `backend/app/database/migrations.py`.

```mermaid
graph TD
    Start["Application Startup / CLI"] --> Check["Query schema_migrations Table"]
    Check --> Diff["Identify Unapplied Migrations (e.g. 033_...)"]
    
    Diff --> Backup["1. Automatic Online Backup (data/backups/)"]
    Backup --> Begin["2. BEGIN IMMEDIATE Transaction Lock"]
    Begin --> Exec["3. Execute DDL & Forward DML"]
    Exec --> FKCheck["4. PRAGMA foreign_key_check Validation"]
    
    FKCheck -->|Violations Found| Rollback["ROLLBACK Transaction & Log Error"]
    FKCheck -->|Zero Violations| Commit["5. Record in schema_migrations & COMMIT"]
    Commit --> Finish["Database Ready (< 5ms)"]
```

### Core Migration Principles:
1. **Additive & Backward-Compatible:** Migrations strictly add tables, columns, indexes, and constraints. Existing operational columns and tables are never dropped.
2. **Atomic Execution:** Every migration executes inside an explicit `BEGIN IMMEDIATE;` write transaction. If an error occurs, the entire migration rolls back instantly.
3. **Pre-Migration Integrity Validation:** Every migration executes `PRAGMA foreign_key_check;` before committing. If any relational violation is detected, the transaction aborts.
4. **Historical Orphan Archival:** If schema realignment encounters legacy orphaned rows, they are preserved in `historical_orphan_archives` with full JSON payload and diagnostic reasons before cleanup.

---

## 2. Active Migration History (Migrations 001 through 032)

| Version Identifier | Migration Name | Applied Timestamp | Architectural Scope |
| :--- | :--- | :---: | :--- |
| `001_initial_schema` | Complete 39-Table Normalized Architecture | 2026-11-01 20:11:27 | Initial 39 core tables, physical facilities, users, and rooms. |
| `002_auth_tables` | Auth Tokens, Password Resets & Login History | 2026-11-01 20:11:27 | Refresh tokens, password reset tokens, login audit trails. |
| `003_poka_yoke_allocation_tables` | Poka-Yoke Allocation Constraints | 2026-11-01 20:11:27 | Room allocation status, bed reservation, transfer lifecycle. |
| `004_q05_search_and_indexes` | B-Tree Indexes & SQLite FTS5 Acceleration | 2026-11-01 20:11:27 | Initial composite B-tree indexes and FTS5 virtual table. |
| `005_complaints_and_maintenance` | Complaints Lifecycle & Work Orders | 2026-11-01 20:11:27 | Maintenance ticketing, work orders, priority escalation. |
| `006_attendance_leave_visitor` | Attendance, Outpasses & Visitor Passes | 2026-11-01 20:11:27 | Daily roll-call, biometric sync, curfew tracking, visitors. |
| `007_fee_and_financial` | Fee Structures, Invoicing & Payments | 2026-11-01 20:11:27 | Fee categories, challans, online payments, refund queues. |
| `008_mess_and_inventory` | Mess Menus, Subscriptions & Inventory | 2026-11-01 20:11:27 | Dining meal plans, kitchen stock ledger, suppliers. |
| `009_notifications_announcements`| System Notifications, circulars & Views | 2026-11-01 20:11:27 | Institutional circulars, notice acknowledgments. |
| `010_registration_approval` | Registration Approval Multi-Party Workflow | 2026-11-01 20:11:27 | Student onboarding approvals and warden reviews. |
| `011_staff_ids_unique_identifiers`| Unique Staff & Student Identifiers | 2026-11-01 20:11:27 | Distinct institutional ID backfills and uniqueness guards. |
| `012_gender_support` | Gender Fields on Users & Registrations | 2026-11-01 20:11:27 | Gender segregation support for hostel housing safety. |
| `013_hostel_warden_allocation` | Hostel Warden Allocation & Girls Single Hostel| 2026-11-01 20:11:27 | Hostel assignment guards on registration requests. |
| `014_monetary_paise_migration` | Authoritative Integer Paise Monetary Storage | 2026-11-02 15:59:03 | Conversion of monetary amounts to integer paise. |
| `015_enforce_referential_integrity`| Enforce Referential Integrity & Clean Orphans | 2026-11-02 17:55:25 | Archival of historical orphaned records to archival table. |
| `016_reconcile_archival_records` | Reconcile Archival & Operational Records | 2026-11-02 18:37:55 | Cross-referencing operational entities with audit logs. |
| `017_second_pass_remediation` | Visitor History Repair & Staff Profiles | 2026-11-03 08:25:49 | Staff profiles, visitor pass linking, contact verification. |
| `018_multi_ward_parent` | Multi-Ward Parent Mapping & Multi-Party Approvals| 2026-11-03 09:51:36 | `parent_student_mapping` junction table for guardians. |
| `019_notification_deliveries` | Multi-Worker Leases & Push Subscriptions | 2026-11-03 11:08:49 | Reliable worker background notifications and queues. |
| `020_enterprise_rbac_10_stakeholders`| Enterprise RBAC & 10 Administrative Roles | 2026-11-03 13:32:52 | Scope assignments and initial administrative roles. |
| `021_enterprise_28_dashboards` | 28 Dashboard Groups & 17 Departments | 2026-11-07 13:43:53 | Departmental directory and dashboard grouping registry. |
| `022_sa02_institution_campus_hostel`| Multi-Campus, Building, Block & Room Topology | 2026-11-08 08:41:15 | Deep 6-tier physical facility normalization. |
| `023_sa03_sa04_department_ops` | Department Operations & Workflows | 2026-11-08 17:23:39 | Department-scoped operations and approval state machines. |
| `024_m11_complete_rbac_identity`| Complete RBAC, Permissions & Sensitivity Matrix| 2026-11-09 01:24:06 | 32 stakeholder roles, 251 permissions, 816 assignments. |
| `025_m12_governance_administration`| Institutional Governance & Auditing | 2026-11-13 14:37:16 | Compliance indicators, board circulars, executive reports. |
| `026_m21_admissions_allocations`| Admissions, Room Allocations & Student 360 | 2026-11-14 01:59:04 | Poka-yoke allocation certificates and 250 cohort records. |
| `027_m22_wardens_attendance` | Attendance, Leaves, Curfews & Welfare | 2026-11-14 02:23:53 | High-throughput roll-call and curfew violations. |
| `028_m31_treasury_cashier` | Challans, Cashier Shifts & Payment Gateway | 2026-11-14 03:05:41 | Shift accounting, fee waivers, gateway orders. |
| `029_m32_mess_kitchen_procurement`| Kitchen Operations, BOM Recipes & Purchase Orders| 2026-11-14 08:39:57 | Bill of Materials recipe scaling and supplier orders. |
| `030_m41_security_medical` | Security Patrols, Sick Bay & Medical Consultations| 2026-11-14 09:22:20 | Sick bay beds, pharmacy stock, incident blacklists. |
| `031_m42_facility_operations` | Maintenance, Housekeeping, Laundry, Transport & Sports| 2026-11-14 09:47:09 | Facility inspections, sports courts, campus shuttles. |
| `032_m51_unified_workflow_engine`| Workflow Engine, Anti-Ragging & SLA Escalations | 2026-11-14 10:08:37 | Multi-tier grievances, UGC inquiry hearings, 8-dept no dues. |

---

## 3. Authoring New Migrations: Developer Standard

When authoring future migrations in `backend/app/database/migrations.py`:

```python
# Migration 033: Example Template
if "033_phase03_enhancement" not in applied:
    logger.info("Applying Migration 033_phase03_enhancement...")
    begin_migration_transaction(conn)
    cursor = conn.cursor()

    # 1. Execute DDL
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sample_feature_table (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sample_name ON sample_feature_table(name);")

    # 2. Referential integrity gate
    violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
    if violations:
        raise RuntimeError(f"Migration 033 FK check failed: {violations}")

    # 3. Record migration
    record_migration(conn, "033_phase03_enhancement", "Sample Feature Architecture", commit=False)
    conn.commit()
    applied_now.append("033_phase03_enhancement")
    logger.info("Migration 033 applied successfully.")
```

---

## 4. Rollback and Disaster Recovery Strategy

1. **Pre-Migration Automatic Backup:** Before any migration runs, `scripts/verify_database_backup.py` generates a verified SQLite online backup in `data/backups/`.
2. **Forward Recovery vs. Point-In-Time Rollback:**
   - **Forward Recovery (Preferred):** Author a compensating forward migration (e.g. `034_fix_sample_feature`) that rectifies schema issues without losing newly created operational data.
   - **Point-In-Time Rollback:** If catastrophic failure occurs during a migration, restore from the pre-migration snapshot using `verify_database_backup.py --restore <backup_path>`.
