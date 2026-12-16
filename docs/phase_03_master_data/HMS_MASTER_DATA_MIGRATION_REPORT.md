# HMS Enterprise Edition — Migration 033 Technical Report
**Document Reference:** `docs/phase_03_master_data/HMS_MASTER_DATA_MIGRATION_REPORT.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Database Architecture & Schema Evolution Record  
**System Version:** HMS Enterprise Edition 2.4.0  
**Migration Key:** `033_m13_master_data_management_and_institutional_configuration`  

---

## 1. Migration Overview

Migration 033 was implemented in `backend/app/database/migrations.py` to bridge the operational gap between existing facilities and missing administrative master entities. Prior to Phase 03, academic years, staff designations, and facility services lacked formal normalized tables, causing operational modules to rely on ad-hoc strings or implicit assumptions.

---

## 2. Schema Evolution Metrics

| Metric | Pre-Migration (Phase 02 Baseline) | Post-Migration (Phase 03) | Delta |
| :--- | :---: | :---: | :---: |
| **Total SQLite Tables** | 150 | 156 | +6 |
| **Operational Tables** | 143 | 149 | +6 |
| **FTS5 Virtual Tables** | 6 | 6 | 0 |
| **Sequence Tables** | 1 | 1 | 0 |
| **Total Database Records** | 160,359 | 160,385 | +26 seed records |
| **Active Student Cohort** | 250 (`26HMS001` - `26HMS250`) | 250 (`26HMS001` - `26HMS250`) | 0 (Strictly Preserved) |
| **Foreign Key Violations** | 0 | 0 | 0 |
| **Integrity Check** | `ok` | `ok` | Uncompromised |

---

## 3. Data Definition Language (DDL) Changes

### 3.1 Table: `academic_years`
```sql
CREATE TABLE IF NOT EXISTS academic_years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_academic_years_code ON academic_years(code);
CREATE INDEX IF NOT EXISTS idx_academic_years_active ON academic_years(is_active);
```

### 3.2 Table: `academic_semesters`
```sql
CREATE TABLE IF NOT EXISTS academic_semesters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_year_id INTEGER NOT NULL REFERENCES academic_years(id) ON DELETE RESTRICT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    semester_type TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_semesters_year ON academic_semesters(academic_year_id);
```

### 3.3 Table: `academic_programmes`
```sql
CREATE TABLE IF NOT EXISTS academic_programmes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    degree_level TEXT NOT NULL,
    duration_years INTEGER NOT NULL DEFAULT 4,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_programmes_dept ON academic_programmes(department_id);
```

### 3.4 Table: `designations`
```sql
CREATE TABLE IF NOT EXISTS designations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    trade_category TEXT,
    pay_band TEXT,
    clearance_level INTEGER NOT NULL DEFAULT 1,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_designations_code ON designations(code);
CREATE INDEX IF NOT EXISTS idx_designations_trade ON designations(trade_category);
```

### 3.5 Table: `service_catalog`
```sql
CREATE TABLE IF NOT EXISTS service_catalog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    trade TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'Medium',
    default_sla_hours INTEGER NOT NULL DEFAULT 24,
    requires_material INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_service_catalog_code ON service_catalog(code);
CREATE INDEX IF NOT EXISTS idx_service_catalog_trade ON service_catalog(trade);
```

### 3.6 Table: `master_data_change_logs`
```sql
CREATE TABLE IF NOT EXISTS master_data_change_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    change_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    changed_by_user_id INTEGER REFERENCES users(id),
    ip_address TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_mdm_logs_entity ON master_data_change_logs(entity_type, entity_id);
```

---

## 4. Seed Data Verification

The following canonical baseline master records were injected and validated:
- **3 Academic Years:** `AY-2025-26` (Past), `AY-2026-27` (Current Active), `AY-2027-28` (Upcoming).
- **2 Academic Semesters:** `SEM-ODD-26` (Active), `SEM-EVEN-27`.
- **5 Academic Programmes:** `CSE-BTECH`, `ECE-BTECH`, `NURS-BSC`, `MED-MBBS`, `HA-MBA`.
- **10 Staff Designations:** `CHIEF_WARDEN`, `ASST_WARDEN`, `HOSTEL_CLERK`, `PLUMBER`, `ELECTRICIAN`, `CARPENTER`, `HOUSEKEEPING_SUPERVISOR`, `MESS_SUPERVISOR`, `MEDICAL_OFFICER`, `SECURITY_OFFICER`.
- **6 Service Catalog Entries:** `PLUMB-01`, `PLUMB-02`, `ELEC-01`, `ELEC-02`, `CARP-01`, `CIVIL-01`.

---

## 5. Rollback & Forward Safety Strategy

1. **Transaction Isolation:** In SQLite, table creations and data insertions occur within an atomic migration transaction. Failure during execution triggers an automatic `ROLLBACK`.
2. **Online WAL Backup:** A physical database snapshot was verified prior to migration: `data/backups/phase02_baseline_backup_20261116_163734.db`.
3. **Rollback Script:** Should rollback ever be required in emergency scenarios:
```sql
DROP TABLE IF EXISTS master_data_change_logs;
DROP TABLE IF EXISTS service_catalog;
DROP TABLE IF EXISTS designations;
DROP TABLE IF EXISTS academic_programmes;
DROP TABLE IF EXISTS academic_semesters;
DROP TABLE IF EXISTS academic_years;
```
*(Note: Forward-only migration policy is standard for production. Rollback is only permitted prior to production data population.)*
