# SQLite WAL Backup & Concurrency Guide

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Why Naive File Copying Fails in SQLite WAL Mode

The Hostel Management System operates SQLite in **Write-Ahead Logging (WAL)** mode (`PRAGMA journal_mode = WAL`). Under WAL mode:
1. Readers do not block writers, and writers do not block readers.
2. Committed transactions initially append to the `-wal` file instead of directly writing to the primary `.db` file.
3. A shared memory file (`-shm`) coordinates active locks and index frames between concurrent processes.

### The Pitfall of Simple File Copying (`cp`, `xcopy`, `shutil.copy2`)
If a script copies only `hostel_web.db` while active transactions are in the WAL file:
- The copied file is **inconsistent** and corrupt or represents a stale point in time.
- If both `.db` and `-wal` are copied without transaction locks, the WAL index may change during the copy, producing an invalid recovery replica.
- Disabling WAL mode temporarily interrupts active web requests and violates 99.99% availability SLAs.

---

## 2. Safe Backup Mechanism: SQLite Online Backup API

The HMS backup engine uses Python's standard `sqlite3.Connection.backup()` method, which maps directly to the C-level `sqlite3_backup_step()` API.

### How it Works:
```python
# 1. Passive Checkpoint (flush committed WAL frames without waiting on readers)
try:
    source_conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
except Exception:
    pass

# 2. Online Backup API Execution
dest_conn = sqlite3.connect(temp_backup_path)
source_conn.backup(dest_conn, pages=250)
dest_conn.close()
source_conn.close()
```

### Safety Guarantees:
- **Lock Management:** SQLite obtains a shared read lock on source pages in incremental chunks (`pages=250`), copying consistently without starving concurrent web write operations.
- **WAL Reconciliation:** The API automatically merges committed pages from both the main `.db` and `-wal` files into a single, clean, standalone SQLite database file.
- **Zero Reader Disruption:** Web requests continuing to serve students, wardens, and cashiers experience zero lock timeouts or latency spikes.

---

## 3. Post-Backup Verification Routine

Every created backup is verified immediately:
1. **SHA-256 Checksum Calculation:** Cryptographic file hash recorded in `backup_records.sha256_checksum`.
2. **PRAGMA integrity_check:** Run on the newly created replica:
   ```sql
   PRAGMA integrity_check; -- Must return 'ok'
   PRAGMA quick_check;     -- Must return 'ok'
   ```
3. **Foreign Key Sanity Check:**
   ```sql
   PRAGMA foreign_key_check; -- Must return 0 violations
   ```
4. **Core Table Verification:** Validates that tables (`users`, `students`, `rooms`, `beds`, `schema_migrations`) exist and row counts match expectation.
