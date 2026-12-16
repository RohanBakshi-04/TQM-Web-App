# Database Monitoring & Storage Telemetry Guide

## Overview
This guide documents the database monitoring capabilities built into Module 4.39, integrating with Prompt 50's SQLite WAL optimization and performance safeguards.

---

## 1. Key Database Metrics Monitored

The monitoring engine continuously tracks:
- **Database Size (`db_size_mb`)**: Main SQLite database file dimension (`hostel_web.db`).
- **WAL Dimensions (`wal_size_mb`)**: Write-Ahead Log dimension (`hostel_web.db-wal`).
- **Page Allocation (`page_count`, `page_size`)**: Physical storage footprint and fragmentation indicators.
- **Freelist Capacity (`freelist_pages`)**: Reclaimable free space inside the database file.
- **Busy Timeout (`busy_timeout_ms`)**: Configured lock wait threshold (default 15,000ms).
- **Relational Integrity Status**: Zero foreign key violations and `PRAGMA integrity_check = ok`.
- **Query Latency**: Execution timings for core queries against SLA targets (< 10ms for primary lookups).

---

## 2. API Endpoint (`GET /api/v1/observability/metrics/database`)

### Sample Response
```json
{
  "db_size_mb": 45.28,
  "wal_size_mb": 0.85,
  "page_count": 11592,
  "page_size": 4096,
  "freelist_pages": 42,
  "busy_timeout_ms": 15000,
  "journal_mode": "WAL",
  "foreign_keys": 1
}
```

---

## 3. SQLite Performance Safeguards

1. **Lightweight Sampling**: Telemetry uses zero-overhead metadata probes (`PRAGMA page_count`, `os.path.getsize`) rather than intrusive full-table scans.
2. **Read-Only Probes**: Health verification uses non-locking queries (`SELECT 1;`) that execute without blocking active concurrent write transactions.
3. **WAL Threshold Alerting**: If the WAL file exceeds 50 MB, an automated alert (`RULE_DATABASE_BUSY` or checkpoint advisory) is triggered to schedule a passive checkpoint.
