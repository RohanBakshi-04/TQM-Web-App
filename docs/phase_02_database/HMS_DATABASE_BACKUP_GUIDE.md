# HMS Enterprise Edition 2.4.0 — Database Backup, Snapshot & Restoration Guide

**Phase:** Phase 02 / 60 — Database Schema Audit, Normalization & Migration Management  
**Date of Audit:** November 16, 2026  
**Auditor:** Principal Database Architect, Senior Backend Engineer & Database Reliability Engineer  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  

---

## 1. Executive Backup Architecture

The HMS Enterprise Edition implements a non-blocking online backup foundation leveraging SQLite's native Online Backup API (`sqlite3.backup()`).

```mermaid
graph TD
    Prod["Active Production Database<br/>data/hostel_web.db (WAL Mode)"] -->|Online Backup API<br/>Non-Blocking Pages=1000| Snapshot["Backup File<br/>data/backups/phase02_baseline_backup_*.db"]
    
    Snapshot --> Hash["1. SHA-256 Checksum Calculation"]
    Snapshot --> Integrity["2. PRAGMA integrity_check Verification"]
    Snapshot --> FK["3. PRAGMA foreign_key_check Verification"]
    Snapshot --> TestRestore["4. Automated Restoration on Test DB Copy"]
    
    TestRestore --> Valid["Verified Production Snapshot Ready"]
```

### Verified Phase 02 Baseline Backup Manifest:
- **Source Database:** `data/hostel_web.db`
- **Backup File:** `C:\Users\nrgam\OneDrive\Documents\Desktop\Hostel Managment System TQM\Hostel Management System Web App\data\backups\phase02_baseline_backup_20261116_163734.db`
- **Backup Size:** `44,011,520 bytes` (~44 MB)
- **SHA-256 Digest:** `925397d899f2994ba4ee9f54953ecbfc6b60c3a728f9b0879a149b88f229d8db`
- **Integrity Status:** `ok` (0 corrupt blocks)
- **Foreign Key Violations:** 0
- **Total Tables Preserved:** 150 tables
- **26HMS Cohort Verification:** 249 students intact

---

## 2. Standard Operating Procedures (SOP)

### 2.1. Generating an Immediate Online Backup
To generate a point-in-time snapshot during active production traffic:
```bash
python scripts/verify_database_backup.py
```
This utility:
1. Connects to `data/hostel_web.db` without locking out concurrent readers.
2. Streams database pages using `src_conn.backup(dst_conn, pages=1000)`.
3. Verifies physical integrity and foreign key constraints on the resulting backup file.
4. Performs a dry-run restoration to a temporary database to verify recovery readiness.

### 2.2. Disaster Recovery & Database Restoration Procedure
In the event of physical hardware failure or catastrophic corruption:

1. **Stop Application Processes:**
   ```powershell
   Stop-Process -Name "python" -Force
   ```
2. **Quarantine Damaged Database Files:**
   ```powershell
   Move-Item "data/hostel_web.db" "data/hostel_web_corrupt.db"
   Move-Item "data/hostel_web.db-wal" "data/hostel_web_corrupt.db-wal" -ErrorAction SilentlyContinue
   Move-Item "data/hostel_web.db-shm" "data/hostel_web_corrupt.db-shm" -ErrorAction SilentlyContinue
   ```
3. **Restore from Latest Verified Backup:**
   ```powershell
   Copy-Item "data/backups/phase02_baseline_backup_20261116_163734.db" "data/hostel_web.db"
   ```
4. **Execute Post-Restoration Verification:**
   ```bash
   python scripts/verify_data_quality.py
   ```
5. **Restart Application Service:**
   ```powershell
   python run.py
   ```
