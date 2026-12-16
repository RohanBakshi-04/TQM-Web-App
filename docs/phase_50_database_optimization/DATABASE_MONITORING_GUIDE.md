# Database Monitoring, Observability & Diagnostics Guide

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Response Time Reduction & Continuous Observability

---

### 1. Monitoring Endpoints Reference

HMS exposes dedicated REST endpoints under `/api/v1/database` to provide complete observability into database health, query plans, and concurrency states:

| Endpoint | HTTP Method | Required Permission | Description |
| :--- | :--- | :--- | :--- |
| `/api/v1/database/health` | `GET` | `database.read` | Returns PRAGMA settings, database size, page size, and basic integrity. |
| `/api/v1/database/diagnostics` | `GET` | `database.read` | Returns query metrics, freelist counts, table/index counts, and slow queries. |
| `/api/v1/database/benchmarks` | `GET` | `database.read` | Executes live benchmark suite across 6 high-impact query categories. |
| `/api/v1/database/integrity-audit`| `POST` | `database.audit`| Runs thorough check of foreign keys, orphans, and invariants. |
| `/api/v1/database/checkpoint` | `POST` | `database.checkpoint` | Triggers a WAL checkpoint with specified mode (`PASSIVE`, `FULL`, etc.). |
| `/api/v1/database/vacuum` | `POST` | `database.vacuum` | Executes a controlled database vacuum with explicit safety confirmation. |
| `/api/v1/database/concurrency/lock` | `POST` | `database.manage` | Manually acquires or tests an advisory lock on a resource. |
| `/api/v1/database/concurrency/unlock` | `POST` | `database.manage` | Manually releases an advisory lock. |
| `/api/v1/database/idempotency/check` | `POST` | `database.read` | Inspects status and cached response of an idempotency key. |

---

### 2. Automated Alerting & Health Thresholds

```mermaid
graph TD
    MON[HMS Background Monitor] --> CHK_WAL{WAL Size > 25MB?}
    CHK_WAL -- Yes --> ACT_CHK[Trigger PASSIVE Checkpoint]
    CHK_WAL -- No --> CHK_SLOW{Slow Queries > 10ms?}
    
    CHK_SLOW -- Yes --> LOG_SLOW[Log to db_query_metrics & Alert Admin]
    CHK_SLOW -- No --> CHK_FREE{Freelist > 1000 Pages?}
    
    CHK_FREE -- Yes --> SCHED_VAC[Schedule Off-Peak Vacuum Window]
    CHK_FREE -- No --> SLEEP[Wait for Next Diagnostic Cycle]
```

#### Key Diagnostic Signals
- **Integrity Health**: `PRAGMA quick_check` returning anything other than `"ok"` immediately raises a Critical P0 Incident.
- **Foreign Key Violations**: `PRAGMA foreign_key_check` returning > 0 rows raises a High P1 Warning.
- **Lock Contention**: More than 10 active advisory locks in `db_concurrency_locks` signals high contention.
