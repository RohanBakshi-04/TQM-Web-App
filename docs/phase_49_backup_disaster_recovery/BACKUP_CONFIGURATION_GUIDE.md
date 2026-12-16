# Backup Configuration & Destination Management Guide

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Storage Destination Architecture

The system supports multiple configurable storage tiers recorded in the `backup_destinations` table:

```text
Destination 1: DEST_LOCAL_PROTECTED
  Type: LOCAL_PROTECTED
  Path: Hostel Management System Web App/data/backups/protected
  Capacity: 100 GB
  Role: Immediate recovery, sub-second restore drills

Destination 2: DEST_EXTERNAL_STAGE
  Type: EXTERNAL_MOUNT
  Path: /mnt/hostel_backups or data/backups/external_stage
  Capacity: 500 GB
  Role: Host isolation, physical disk partition resilience

Destination 3: DEST_S3_CLOUD_ARCHIVE
  Type: S3_COMPATIBLE
  Path: s3://hms-institutional-vault/backups
  Endpoint: https://s3.ap-south-1.amazonaws.com
  Capacity: 1 TB
  Role: Offsite geographic disaster recovery
```

---

## 2. Configurable Backup Policies

Standard policies configured in `backup_configurations`:

```json
[
  {
    "config_code": "CFG_DAILY_FULL",
    "backup_name": "Daily Full Institutional Recovery Bundle",
    "backup_type": "FULL_ARCHIVE",
    "schedule_cron": "0 2 * * *",
    "frequency": "DAILY",
    "retention_days": 30,
    "compression_type": "GZIP",
    "is_encrypted": 1,
    "rpo_target_minutes": 1440,
    "rto_target_minutes": 30
  },
  {
    "config_code": "CFG_HOURLY_DB",
    "backup_name": "Hourly SQLite WAL Online Database Snapshot",
    "backup_type": "DATABASE_ONLY",
    "schedule_cron": "0 * * * *",
    "frequency": "HOURLY",
    "retention_days": 7,
    "compression_type": "GZIP",
    "is_encrypted": 1,
    "rpo_target_minutes": 60,
    "rto_target_minutes": 15
  },
  {
    "config_code": "CFG_PRE_MIGRATION",
    "backup_name": "Pre-Migration System State Safety Snapshot",
    "backup_type": "SNAPSHOT",
    "schedule_cron": null,
    "frequency": "MANUAL",
    "retention_days": 90,
    "compression_type": "GZIP",
    "is_encrypted": 0,
    "rpo_target_minutes": 15,
    "rto_target_minutes": 10
  }
]
```

---

## 3. Storage Monitoring & Capacity Alerts

- Used storage is tracked in `backup_destinations.used_capacity_bytes`.
- When storage exceeds 85% of allocated capacity, an alert with severity `WARNING` is logged in `backup_alert_logs`.
- If storage exceeds 95%, an alert with severity `CRITICAL` is raised, and the notification engine alerts IT Administrators (Role 22) and Super Admins (Role 1).
