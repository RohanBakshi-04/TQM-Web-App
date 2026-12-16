# Backup & Recovery API, Database Schema & RBAC Documentation

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Relational Database Schema (Migration 079)

Migration 079 created 7 new tables:

```sql
-- 1. Storage Destinations
CREATE TABLE backup_destinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    destination_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    destination_type TEXT NOT NULL, -- LOCAL_PROTECTED, EXTERNAL_MOUNT, S3_COMPATIBLE
    target_path TEXT NOT NULL,
    s3_endpoint_url TEXT,
    s3_bucket_name TEXT,
    s3_region TEXT,
    storage_capacity_bytes INTEGER DEFAULT 107374182400,
    used_capacity_bytes INTEGER DEFAULT 0,
    is_read_only INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Backup Configurations
CREATE TABLE backup_configurations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_code TEXT NOT NULL UNIQUE,
    backup_name TEXT NOT NULL,
    backup_type TEXT NOT NULL, -- FULL_ARCHIVE, DATABASE_ONLY, DOCUMENTS_ONLY, CONFIG_METADATA, SNAPSHOT
    schedule_cron TEXT,
    frequency TEXT NOT NULL,
    destination_id INTEGER REFERENCES backup_destinations(id),
    retention_days INTEGER NOT NULL DEFAULT 30,
    compression_type TEXT NOT NULL DEFAULT 'GZIP',
    is_encrypted INTEGER NOT NULL DEFAULT 1,
    encryption_algorithm TEXT NOT NULL DEFAULT 'AES-256-GCM',
    verify_on_completion INTEGER NOT NULL DEFAULT 1,
    notify_on_failure INTEGER NOT NULL DEFAULT 1,
    rpo_target_minutes INTEGER NOT NULL DEFAULT 1440,
    rto_target_minutes INTEGER NOT NULL DEFAULT 30,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Backup Records Catalog
CREATE TABLE backup_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backup_code TEXT NOT NULL UNIQUE,
    config_id INTEGER REFERENCES backup_configurations(id),
    destination_id INTEGER REFERENCES backup_destinations(id),
    backup_name TEXT NOT NULL,
    backup_type TEXT NOT NULL,
    trigger_type TEXT NOT NULL, -- MANUAL, SCHEDULED, PRE_MIGRATION, PRE_UPGRADE, EMERGENCY
    status TEXT NOT NULL DEFAULT 'IN_PROGRESS',
    file_path TEXT NOT NULL,
    file_size_bytes INTEGER DEFAULT 0,
    sha256_checksum TEXT,
    database_table_count INTEGER DEFAULT 0,
    database_row_count INTEGER DEFAULT 0,
    is_wal_clean INTEGER DEFAULT 1,
    is_encrypted INTEGER DEFAULT 0,
    encryption_algorithm TEXT,
    encryption_key_id TEXT,
    verification_status TEXT DEFAULT 'UNVERIFIED', -- UNVERIFIED, PASSED, FAILED, WARNING
    last_verified_at TIMESTAMP,
    is_protected INTEGER DEFAULT 0,
    protection_reason TEXT,
    retention_expires_at TIMESTAMP,
    duration_seconds REAL DEFAULT 0.0,
    error_message TEXT,
    created_by_user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Verification Logs
CREATE TABLE backup_verification_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    verification_code TEXT NOT NULL UNIQUE,
    backup_id INTEGER NOT NULL REFERENCES backup_records(id),
    check_type TEXT NOT NULL,
    status TEXT NOT NULL,
    checksum_match INTEGER DEFAULT 1,
    sqlite_integrity_check TEXT,
    sqlite_quick_check TEXT,
    table_count_verified INTEGER DEFAULT 0,
    critical_tables_present INTEGER DEFAULT 1,
    sample_row_count_verified INTEGER DEFAULT 0,
    duration_ms INTEGER DEFAULT 0,
    findings TEXT,
    verified_by_user_id INTEGER REFERENCES users(id),
    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Restore & Drill Logs
CREATE TABLE backup_restore_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    restore_code TEXT NOT NULL UNIQUE,
    backup_id INTEGER NOT NULL REFERENCES backup_records(id),
    restore_type TEXT NOT NULL, -- DRILL_SANDBOX, TEST_ENVIRONMENT, LIVE_PRODUCTION
    target_path TEXT NOT NULL,
    emergency_snapshot_taken INTEGER DEFAULT 0,
    emergency_snapshot_path TEXT,
    status TEXT NOT NULL DEFAULT 'IN_PROGRESS',
    rto_measured_seconds REAL DEFAULT 0.0,
    rpo_measured_minutes REAL DEFAULT 0.0,
    data_integrity_verified INTEGER DEFAULT 0,
    application_startup_verified INTEGER DEFAULT 0,
    validation_details TEXT,
    error_message TEXT,
    authorized_by_user_id INTEGER REFERENCES users(id),
    executed_by_user_id INTEGER REFERENCES users(id),
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. Retention Policies
CREATE TABLE backup_retention_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_code TEXT NOT NULL UNIQUE,
    policy_name TEXT NOT NULL,
    scope_type TEXT NOT NULL, -- DAILY, WEEKLY, MONTHLY, SPECIAL
    retention_days INTEGER NOT NULL,
    min_retained_backups INTEGER NOT NULL DEFAULT 1,
    enforce_legal_hold INTEGER NOT NULL DEFAULT 1,
    auto_prune_enabled INTEGER NOT NULL DEFAULT 1,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. Operational Alert Logs
CREATE TABLE backup_alert_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_code TEXT NOT NULL UNIQUE,
    alert_type TEXT NOT NULL, -- BACKUP_FAILED, VERIFICATION_FAILED, RPO_BREACHED, STORAGE_EXHAUSTION
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    backup_id INTEGER REFERENCES backup_records(id),
    is_resolved INTEGER NOT NULL DEFAULT 0,
    resolved_at TIMESTAMP,
    resolved_by_user_id INTEGER REFERENCES users(id),
    resolution_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 2. REST API Endpoints Overview

| Method | Endpoint | Description | Roles Permitted |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/backup/dashboard` | Executive DR & backup status dashboard | 1, 2, 3, 12, 22, 44 |
| `POST`| `/api/v1/backup/trigger` | Trigger on-demand or emergency backup | 1, 2, 22, 44 |
| `GET` | `/api/v1/backup/records` | List backup catalog records | 1, 2, 3, 12, 22, 44 |
| `GET` | `/api/v1/backup/records/{id}`| Get metadata of specific backup | 1, 2, 3, 12, 22, 44 |
| `POST`| `/api/v1/backup/records/{id}/verify` | Execute integrity verification | 1, 2, 3, 12, 22, 44 |
| `POST`| `/api/v1/backup/records/{id}/restore` | Execute sandbox drill or live restore | 1, 2, 22, 44 |
| `PUT` | `/api/v1/backup/records/{id}/protection` | Update legal hold / protection status | 1, 2, 22, 44 |
| `POST`| `/api/v1/backup/prune` | Execute retention policy pruning | 1, 2, 22, 44 |
| `GET` | `/api/v1/backup/destinations` | List storage destinations | 1, 2, 3, 12, 22, 44 |
| `GET` | `/api/v1/backup/retention-policies` | List retention schedules | 1, 2, 3, 12, 22, 44 |
| `GET` | `/api/v1/backup/alerts` | List backup alerts | 1, 2, 3, 12, 22, 44 |
| `PUT` | `/api/v1/backup/alerts/{id}/resolve` | Resolve backup operational alert | 1, 2, 22, 44 |
