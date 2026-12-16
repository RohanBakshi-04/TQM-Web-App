# SQLite Write-Ahead Logging (WAL) & PRAGMA Configuration Guide

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality SLA:** Q05 - Response Time Reduction (< 10ms SLA)

---

### 1. Overview & Mechanics of SQLite WAL Mode

The Hostel Management System uses SQLite's Write-Ahead Logging (`journal_mode = WAL`) engine. In contrast to rollback journal modes (such as `DELETE` or `TRUNCATE`), WAL mode decouples read operations from write transactions:
- **Concurrent Readers and Writers**: Readers do not block writers, and writers do not block readers.
- **Sequential Append-Only Writes**: New transactions are appended sequentially to the `-wal` file, reducing disk seek operations.
- **Shared Memory Cache**: The `-shm` file acts as an in-memory index for all concurrent database connections to coordinate page lookups.

---

### 2. High-Performance PRAGMA Specifications

On every connection initialization (`get_db_connection()`), the following PRAGMAs are executed synchronously:

| PRAGMA Parameter | Optimized Value | Architectural Justification |
| :--- | :--- | :--- |
| `journal_mode` | `WAL` | Permits non-blocking concurrent reads during active background writes. |
| `synchronous` | `NORMAL` | Ensures full durability in WAL mode while eliminating redundant `fsync` calls on every transaction. |
| `busy_timeout` | `30000` (30s) | Prevents immediate `SQLITE_BUSY` errors during bursty multi-user writes by implementing queued lock retries. |
| `cache_size` | `-64000` (64 MB) | Allocates 64 megabytes of in-memory page cache per connection for lightning-fast index lookups. |
| `temp_store` | `MEMORY` | Forces temporary tables, intermediate sorting sets, and query plans into RAM. |
| `mmap_size` | `268435456` (256 MB) | Leverages OS-level memory-mapped I/O to read database pages directly from memory space. |
| `foreign_keys` | `ON` | Enforces relational foreign key cascades and integrity constraints at the engine level. |

---

### 3. Checkpoint Execution & Strategies

When the `-wal` file accumulates committed transactions, pages must be synced back into the primary `.db` database file. HMS supports three checkpoint modes via `/api/v1/database/checkpoint`:

```mermaid
sequenceDiagram
    participant API as Admin Client
    participant Svc as DatabaseOptimizationService
    participant SQLite as SQLite WAL Engine
    participant DB as hostel_web.db & -wal

    API->>Svc: POST /api/v1/database/checkpoint (mode="PASSIVE")
    Svc->>SQLite: PRAGMA wal_checkpoint(PASSIVE);
    SQLite->>DB: Checkpoint completed frames without blocking readers
    SQLite-->>Svc: {busy: 0, log: 450, checkpointed: 450}
    Svc-->>API: 200 OK Checkpoint Summary
```

#### 3.1 Checkpoint Modes
1. **`PASSIVE` (Default & Scheduled)**:
   - Checkpoints as many frames as possible without blocking active readers or writers.
   - Non-disruptive, ideal for background cron execution every 15 minutes.
2. **`FULL`**:
   - Waits for active readers to finish before checkpointing all outstanding frames.
   - Blocks new readers momentarily.
3. **`RESTART`**:
   - Checkpoints all frames and restarts the WAL file from frame 0 once all active readers close.
4. **`TRUNCATE`**:
   - Checkpoints all frames, restarts the WAL, and truncates the `-wal` file to zero bytes.

---

### 4. Operational Best Practices & Warnings

> [!IMPORTANT]
> Always verify that the host filesystem supports POSIX or Windows shared memory locks. Network filesystems (NFS, SMB, OneDrive synching while active) can disrupt WAL index coordination. The HMS production database must reside on local NVMe or SSD storage.

> [!TIP]
> Run automated PASSIVE checkpoints during low-traffic windows or after bulk batch imports (e.g., student enrollment or monthly billing runs) to keep the WAL file under 20 MB.
