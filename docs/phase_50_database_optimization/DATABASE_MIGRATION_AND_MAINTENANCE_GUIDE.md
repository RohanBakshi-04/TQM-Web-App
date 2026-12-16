# Database Migration & Controlled Maintenance Guide

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Response Time Reduction & Safe Schema Evolution

---

### 1. Schema Migration Framework

HMS manages database schema evolution via an idempotent linear migration sequence tracked in the `schema_migrations` table:
```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 1.1 Migration 080: Database Integrity, Concurrency & Performance
- **Migration Version:** `080`
- **Migration Name:** `080_m435_database_integrity_concurrency_perf`
- **Artifacts Introduced:**
  - 5 Tables: `idempotency_keys`, `db_query_metrics`, `db_concurrency_locks`, `db_integrity_audit_logs`, `db_maintenance_windows`
  - 8 Composite Indexes: `idx_audit_module_type_created`, `idx_invoices_student_status`, `idx_payments_invoice_status`, `idx_outpasses_student_status`, `idx_beds_room_status`, `idx_students_inst_status`, `idx_idempotency_key_lookup`, `idx_query_metrics_slow`
  - 5 Granular Permissions: `database.read`, `database.manage`, `database.checkpoint`, `database.vacuum`, `database.audit`

---

### 2. Controlled Database Maintenance Procedures

Database maintenance is conducted through controlled windows recorded in `db_maintenance_windows`.

#### 2.1 WAL Checkpointing Routine
- Frequency: Hourly or after batch transactions.
- Command: `POST /api/v1/database/checkpoint`
- Parameters: `{"mode": "PASSIVE"}`
- Effects: Transfers WAL frames into `hostel_web.db` without locking queries.

#### 2.2 Controlled VACUUM Protocol
> [!CAUTION]
> SQLite `VACUUM` creates a full copy of the database, requiring an exclusive lock for the duration of the rebuild. It should NEVER be executed during peak student check-in or dining hours.

**Safe Execution Protocol:**
1. Check `freelist_count` via `GET /api/v1/database/diagnostics`.
2. Schedule an off-peak maintenance window (e.g., 03:00 AM UTC).
3. Call `POST /api/v1/database/vacuum` with explicit confirmation:
   ```json
   {
     "confirm": true,
     "initiated_by_user_id": 1,
     "notes": "Post-semester graduation freelist reclamation"
   }
   ```
4. The service automatically executes `VACUUM`, records size delta in `db_maintenance_windows`, and returns execution metrics.
