# HMS Backup & Non-Destructive Restore Guide

## 1. Executive Summary
This document specifies technical standards, cryptographic validation procedures, and operational guardrails for the **Hostel Management System (HMS) Backup and Recovery Architecture**.

The system mandates multi-tier backups (hourly WAL streaming, daily full snapshots, and monthly cold archives) paired with automated, non-destructive restore verifications in isolated sandboxes.

---

## 2. Backup Strategy & Cadence Architecture

```
+-----------------------------------------------------------------------------------+
|                         PRIMARY SQLITE / SQL DATABASE                             |
+-----------------------------------------------------------------------------------+
       |                                   |                              |
       v (Continuous)                      v (Daily at 02:00)             v (Weekly)
+-----------------------+       +------------------------+      +-------------------+
|  WAL ARCHIVE LOGS     |       |  FULL DATABASE SNAPSHOT|      | OFF-SITE ENCRYPTED|
| - High-frequency logs |       | - Point-in-Time Image  |      |   COLD ARCHIVE    |
| - RPO: 5-15 Minutes   |       | - AES-256 GCM Encrypted|      | - Geodistributed  |
| - Retained: 14 Days   |       | - Retained: 90 Days    |      | - Retained: 7 Yrs |
+-----------------------+       +------------------------+      +-------------------+
```

---

## 3. Cryptographic Verification & Integrity Checks
Every generated backup artifact is paired with a SHA-256 cryptographic checksum hash generated at capture:
```bash
# Automated SHA-256 generation on backup creation
sha256sum hostel_backup_20261118_0200.db > hostel_backup_20261118_0200.db.sha256
```
Prior to restore simulation:
1. The restore runner recalculates the hash against the stored `.sha256` digest.
2. If the hash fails to match (tampering or bit-rot), the restore process halts immediately and alerts the infrastructure team.

---

## 4. Controlled Sandbox Restore Workflow
In accordance with Quality Target Q05, restore testing MUST never compromise live production data:

1. **Sandbox Creation**: An isolated ephemeral database instance is instantiated (`hostel_sandbox_restore_tmp.db`).
2. **Snapshot Restoration**: SQLite vacuum into or WAL replay restores the data image.
3. **Integrity & Health Checks**:
   - `PRAGMA integrity_check` -> Must return `ok`.
   - `PRAGMA foreign_key_check` -> Must return 0 violations.
   - Table count assertion: Must equal 545 tables.
   - Cohort verification: Must verify exactly 250 active residents, 166 rooms, 250 occupied beds, and 71 available beds.
4. **Audit Log Generation**: A formal test record is written to `disaster_recovery_tests` recording:
   - `rto_achieved_minutes`
   - `rpo_achieved_minutes`
   - `data_integrity_verified = 1`
   - `test_environment = 'Controlled_Sandbox'`
5. **Sandbox Teardown**: Ephemeral database files are purged from disk.
