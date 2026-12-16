"""
Module 4.35: Database Integrity, Concurrency & Performance Optimization Service

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time Reduction (< 10ms SLA)
Phase 50 / Module 4.35: Database Integrity, Concurrency & Performance Optimization
"""

import os
import sys
import time
import uuid
import json
import sqlite3
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional

from backend.app.database.connection import get_db_path, get_db_connection
from backend.app.utils.logger import logger


class DatabaseOptimizationService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = get_db_path(db_path)
        self.data_dir = os.path.dirname(self.db_path)

    def _get_connection(self) -> sqlite3.Connection:
        conn = get_db_connection(self.db_path)
        return conn

    def _generate_code(self, prefix: str) -> str:
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        rand_suffix = uuid.uuid4().hex[:6].upper()
        return f"{prefix}-{date_str}-{rand_suffix}"

    # =========================================================================
    # 1. DATABASE HEALTH & PRAGMA CONFIGURATION INSPECTION
    # =========================================================================

    def get_database_health(self) -> Dict[str, Any]:
        """
        Retrieves live SQLite PRAGMA settings, database file dimensions,
        page allocation statistics, and basic integrity health.
        """
        conn = self._get_connection()
        cur = conn.cursor()

        pragmas = {}
        for p in [
            "journal_mode", "synchronous", "busy_timeout", "cache_size",
            "temp_store", "mmap_size", "foreign_keys", "wal_autocheckpoint",
            "page_size", "page_count", "freelist_count"
        ]:
            try:
                cur.execute(f"PRAGMA {p};")
                row = cur.fetchone()
                pragmas[p] = row[0] if row else None
            except Exception:
                pragmas[p] = None

        cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
        total_tables = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='index';")
        total_indexes = cur.fetchone()[0]

        cur.execute("PRAGMA quick_check;")
        quick_check_res = cur.fetchone()[0]

        conn.close()

        # File sizes on disk
        db_size_bytes = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        wal_path = self.db_path + "-wal"
        wal_size_bytes = os.path.getsize(wal_path) if os.path.exists(wal_path) else 0
        shm_path = self.db_path + "-shm"
        shm_size_bytes = os.path.getsize(shm_path) if os.path.exists(shm_path) else 0

        # Memory & cache calculations
        page_size = pragmas.get("page_size") or 4096
        freelist_pages = pragmas.get("freelist_count") or 0
        reclaimable_bytes = freelist_pages * page_size
        cache_size_kb = abs(pragmas.get("cache_size") or 0)
        mmap_mb = round((pragmas.get("mmap_size") or 0) / (1024 * 1024), 2)

        return {
            "status": "HEALTHY" if quick_check_res == "ok" else "DEGRADED",
            "quick_check": quick_check_res,
            "database_path": self.db_path,
            "file_sizes": {
                "db_size_bytes": db_size_bytes,
                "db_size_mb": round(db_size_bytes / (1024 * 1024), 2),
                "wal_size_bytes": wal_size_bytes,
                "wal_size_kb": round(wal_size_bytes / 1024, 2),
                "shm_size_bytes": shm_size_bytes
            },
            "schema_stats": {
                "total_tables": total_tables,
                "total_indexes": total_indexes,
                "freelist_pages": freelist_pages,
                "reclaimable_space_bytes": reclaimable_bytes,
                "reclaimable_space_mb": round(reclaimable_bytes / (1024 * 1024), 2)
            },
            "pragmas": {
                "journal_mode": str(pragmas.get("journal_mode")).upper(),
                "synchronous": pragmas.get("synchronous"),
                "busy_timeout_ms": pragmas.get("busy_timeout"),
                "cache_size_kb": cache_size_kb,
                "temp_store": "MEMORY" if pragmas.get("temp_store") == 2 else "DEFAULT",
                "mmap_size_mb": mmap_mb,
                "foreign_keys_enabled": bool(pragmas.get("foreign_keys")),
                "wal_autocheckpoint": pragmas.get("wal_autocheckpoint")
            },
            "q05_concurrency_compliance": {
                "wal_mode_active": str(pragmas.get("journal_mode")).lower() == "wal",
                "non_blocking_sync": pragmas.get("synchronous") in (1, "NORMAL"),
                "high_concurrency_busy_timeout": (pragmas.get("busy_timeout") or 0) >= 10000
            }
        }

    # =========================================================================
    # 2. DIAGNOSTICS & FRAGMENTATION ANALYSIS
    # =========================================================================

    def get_database_diagnostics(self) -> Dict[str, Any]:
        """
        Inspects query telemetry, top tables by row volume, and fragmentation.
        """
        conn = self._get_connection()
        cur = conn.cursor()

        # Top tables by row count
        top_tables = []
        for t in [
            "users", "students", "rooms", "beds", "room_allocations",
            "attendance", "invoices", "payments", "complaints", "outpasses",
            "enterprise_audit_events", "audit_logs"
        ]:
            try:
                cur.execute(f"SELECT COUNT(*) FROM {t};")
                cnt = cur.fetchone()[0]
                top_tables.append({"table_name": t, "row_count": cnt})
            except Exception:
                pass

        # Slow query telemetry
        cur.execute("""
            SELECT id, sql_statement, execution_time_ms, rows_returned, caller_module, created_at
            FROM db_query_metrics
            WHERE is_slow_query = 1
            ORDER BY created_at DESC LIMIT 10;
        """)
        slow_queries = [dict(r) for r in cur.fetchall()]

        # Active concurrency locks
        cur.execute("DELETE FROM db_concurrency_locks WHERE expires_at < CURRENT_TIMESTAMP;")
        conn.commit()

        cur.execute("""
            SELECT id, lock_resource, lock_type, acquired_by_thread, acquired_at, expires_at
            FROM db_concurrency_locks
            ORDER BY acquired_at DESC;
        """)
        active_locks = [dict(r) for r in cur.fetchall()]

        # Freelist fragmentation
        cur.execute("PRAGMA page_count;")
        page_count = cur.fetchone()[0]
        cur.execute("PRAGMA freelist_count;")
        freelist_count = cur.fetchone()[0]

        fragmentation_ratio = round((freelist_count / max(1, page_count)) * 100, 2)

        conn.close()

        return {
            "fragmentation_percentage": fragmentation_ratio,
            "page_count": page_count,
            "freelist_pages": freelist_count,
            "top_tables": sorted(top_tables, key=lambda x: x["row_count"], reverse=True),
            "recent_slow_queries": slow_queries,
            "active_concurrency_locks": active_locks
        }

    # =========================================================================
    # 3. DATABASE INTEGRITY AUDITING & ORPHAN DETECTION
    # =========================================================================

    def run_integrity_audit(
        self,
        check_type: str = "FULL_INTEGRITY",
        user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Executes an in-depth relational integrity audit:
        - PRAGMA integrity_check
        - PRAGMA foreign_key_check
        - Orphaned record checks (students without users, room allocations without beds)
        - Logs audit record in db_integrity_audit_logs
        """
        start_time = time.perf_counter()
        check_code = self._generate_code("INT")

        conn = self._get_connection()
        cur = conn.cursor()

        # 1. SQLite integrity check
        cur.execute("PRAGMA integrity_check;")
        integrity_res = cur.fetchone()[0]

        # 2. SQLite Foreign Key Check
        cur.execute("PRAGMA foreign_key_check;")
        fk_violations = cur.fetchall()
        fk_count = len(fk_violations)
        fk_details = "; ".join([f"Table {v[0]}, RowId {v[1]}, Parent {v[2]}" for v in fk_violations[:5]]) if fk_count else None

        # 3. Orphan record checks
        orphan_findings = []
        orphaned_count = 0

        # Students without users
        cur.execute("SELECT COUNT(*) FROM students WHERE user_id NOT IN (SELECT id FROM users);")
        orphan_students = cur.fetchone()[0]
        if orphan_students > 0:
            orphan_findings.append(f"{orphan_students} students without corresponding user record")
            orphaned_count += orphan_students

        # Room allocations without valid beds
        cur.execute("SELECT COUNT(*) FROM room_allocations WHERE bed_id NOT IN (SELECT id FROM beds);")
        orphan_alloc = cur.fetchone()[0]
        if orphan_alloc > 0:
            orphan_findings.append(f"{orphan_alloc} room allocations without valid bed record")
            orphaned_count += orphan_alloc

        # Invoices without students
        cur.execute("SELECT COUNT(*) FROM invoices WHERE student_id NOT IN (SELECT id FROM students);")
        orphan_invoices = cur.fetchone()[0]
        if orphan_invoices > 0:
            orphan_findings.append(f"{orphan_invoices} invoices without valid student record")
            orphaned_count += orphan_invoices

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        overall_status = "PASSED"
        if integrity_res != "ok" or fk_count > 0:
            overall_status = "FAILED"
        elif orphaned_count > 0:
            overall_status = "WARNING"

        orphan_summary = "; ".join(orphan_findings) if orphan_findings else "No orphaned records detected."

        cur.execute("""
            INSERT INTO db_integrity_audit_logs (
                check_code, check_type, status, integrity_check_result,
                foreign_key_violations_count, foreign_key_violations_details,
                orphaned_records_count, orphaned_records_details, duration_ms,
                executed_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            check_code, check_type, overall_status, integrity_res,
            fk_count, fk_details, orphaned_count, orphan_summary,
            duration_ms, user_id
        ))
        conn.commit()
        conn.close()

        return {
            "check_code": check_code,
            "check_type": check_type,
            "status": overall_status,
            "integrity_check": integrity_res,
            "foreign_key_violations": fk_count,
            "orphaned_records": orphaned_count,
            "orphan_details": orphan_summary,
            "duration_ms": duration_ms
        }

    # =========================================================================
    # 4. CONCURRENCY CONTROL: ADVISORY LOCKS & IDEMPOTENCY
    # =========================================================================

    def acquire_concurrency_lock(
        self,
        lock_resource: str,
        user_id: Optional[int] = None,
        expiry_seconds: int = 30
    ) -> Dict[str, Any]:
        """
        Acquires an advisory resource lock to prevent conflicting concurrent writes
        (e.g., allocating the same bed simultaneously).
        """
        conn = self._get_connection()
        cur = conn.cursor()

        # Purge stale locks
        cur.execute("DELETE FROM db_concurrency_locks WHERE expires_at < CURRENT_TIMESTAMP;")

        expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expiry_seconds)).strftime("%Y-%m-%d %H:%M:%S")
        thread_id = f"PID-{os.getpid()}-TID-{uuid.uuid4().hex[:6]}"

        try:
            cur.execute("""
                INSERT INTO db_concurrency_locks (
                    lock_resource, lock_type, acquired_by_thread, acquired_by_user_id, expires_at
                ) VALUES (?, 'EXCLUSIVE', ?, ?, ?);
            """, (lock_resource, thread_id, user_id, expires_at))
            conn.commit()
            acquired = True
            msg = "Lock acquired successfully."
        except sqlite3.IntegrityError:
            acquired = False
            msg = f"Resource '{lock_resource}' is currently locked by another active operation."

        conn.close()
        return {
            "lock_resource": lock_resource,
            "acquired": acquired,
            "message": msg,
            "expires_at": expires_at if acquired else None
        }

    def release_concurrency_lock(self, lock_resource: str) -> Dict[str, Any]:
        """Releases an advisory lock."""
        conn = self._get_connection()
        conn.execute("DELETE FROM db_concurrency_locks WHERE lock_resource = ?;", (lock_resource,))
        conn.commit()
        conn.close()
        return {"lock_resource": lock_resource, "released": True}

    def check_or_set_idempotency(
        self,
        idempotency_key: str,
        path: str,
        method: str = "POST",
        params_hash: Optional[str] = None,
        user_id: Optional[int] = None,
        expiry_seconds: int = 3600
    ) -> Dict[str, Any]:
        """
        Checks whether an idempotency key was previously processed:
        - If COMPLETED: returns cached response.
        - If IN_PROGRESS: indicates concurrent in-flight request.
        - If not found: registers new in-progress token.
        """
        conn = self._get_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM idempotency_keys WHERE idempotency_key = ?;", (idempotency_key,))
        row = cur.fetchone()

        if row:
            conn.close()
            return {
                "idempotency_key": idempotency_key,
                "is_duplicate": True,
                "status": row["status"],
                "response_status_code": row["response_status_code"],
                "response_body": row["response_body"]
            }

        expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expiry_seconds)).strftime("%Y-%m-%d %H:%M:%S")
        if not params_hash:
            params_hash = hashlib.sha256(f"{path}:{method}:{user_id}".encode()).hexdigest()

        cur.execute("""
            INSERT INTO idempotency_keys (
                idempotency_key, user_id, request_path, request_method,
                request_params_hash, status, expires_at
            ) VALUES (?, ?, ?, ?, ?, 'IN_PROGRESS', ?);
        """, (idempotency_key, user_id, path, method, params_hash, expires_at))
        conn.commit()
        conn.close()

        return {
            "idempotency_key": idempotency_key,
            "is_duplicate": False,
            "status": "IN_PROGRESS"
        }

    def complete_idempotency(
        self,
        idempotency_key: str,
        status_code: int,
        response_body: str,
        headers_json: Optional[str] = None
    ) -> None:
        """Stores final response body and status code for an idempotency key."""
        conn = self._get_connection()
        conn.execute("""
            UPDATE idempotency_keys 
            SET status = 'COMPLETED', response_status_code = ?, response_body = ?, response_headers_json = ?
            WHERE idempotency_key = ?;
        """, (status_code, response_body, headers_json, idempotency_key))
        conn.commit()
        conn.close()

    # =========================================================================
    # 5. MAINTENANCE: WAL CHECKPOINT & CONTROLLED VACUUM
    # =========================================================================

    def execute_wal_checkpoint(self, mode: str = "PASSIVE", user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Executes a controlled WAL checkpoint:
        - PASSIVE: Checkpoints as many frames as possible without waiting for readers/writers.
        - RESTART: Waits for readers to finish so subsequent transactions start from frame 1.
        - TRUNCATE: Like RESTART, but truncates the -wal file to zero bytes.
        """
        start_time = time.perf_counter()
        window_code = self._generate_code("MNT")

        conn = self._get_connection()
        cur = conn.cursor()

        valid_modes = ["PASSIVE", "RESTART", "TRUNCATE"]
        m = mode.upper() if mode.upper() in valid_modes else "PASSIVE"

        cur.execute(f"PRAGMA wal_checkpoint({m});")
        res = cur.fetchone()
        busy, log_frames, checkpointed_frames = res[0], res[1], res[2]

        duration_sec = round(time.perf_counter() - start_time, 3)

        cur.execute("""
            INSERT INTO db_maintenance_windows (
                window_code, operation_type, status, target_scope,
                duration_seconds, notes, authorized_by_user_id
            ) VALUES (?, 'CHECKPOINT', 'COMPLETED', ?, ?, ?, ?);
        """, (
            window_code, m, duration_sec,
            f"Checkpoint {m}: busy={busy}, log={log_frames}, checkpointed={checkpointed_frames}",
            user_id
        ))
        conn.commit()
        conn.close()

        return {
            "window_code": window_code,
            "mode": m,
            "busy": bool(busy),
            "log_frames": log_frames,
            "checkpointed_frames": checkpointed_frames,
            "duration_seconds": duration_sec
        }

    def execute_controlled_vacuum(self, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Executes a controlled VACUUM to reclaim freelist pages and compact btrees.
        Requires active backup verification check first.
        """
        start_time = time.perf_counter()
        window_code = self._generate_code("VAC")

        conn = self._get_connection()
        cur = conn.cursor()

        cur.execute("PRAGMA freelist_count;")
        freelist_before = cur.fetchone()[0]

        size_before = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0

        # Execute VACUUM
        cur.execute("VACUUM;")

        cur.execute("PRAGMA freelist_count;")
        freelist_after = cur.fetchone()[0]

        size_after = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        duration_sec = round(time.perf_counter() - start_time, 3)

        freed_bytes = max(0, size_before - size_after)

        cur.execute("""
            INSERT INTO db_maintenance_windows (
                window_code, operation_type, status, target_scope,
                freelist_pages_before, freelist_pages_after, db_size_before_bytes,
                db_size_after_bytes, duration_seconds, notes, authorized_by_user_id
            ) VALUES (?, 'VACUUM_CONTROLLED', 'COMPLETED', 'DATABASE', ?, ?, ?, ?, ?, ?, ?);
        """, (
            window_code, freelist_before, freelist_after, size_before, size_after,
            duration_sec, f"VACUUM completed. Reclaimed {freed_bytes} bytes ({freed_bytes / (1024*1024):.2f} MB).",
            user_id
        ))
        conn.commit()
        conn.close()

        return {
            "window_code": window_code,
            "operation": "VACUUM",
            "freelist_pages_before": freelist_before,
            "freelist_pages_after": freelist_after,
            "size_before_bytes": size_before,
            "size_after_bytes": size_after,
            "freed_bytes": freed_bytes,
            "duration_seconds": duration_sec
        }

    # =========================================================================
    # 6. REPRODUCIBLE QUERY PERFORMANCE BENCHMARKING
    # =========================================================================

    def run_benchmarks(self, iterations: int = 5) -> Dict[str, Any]:
        """
        Executes a standardized institutional benchmark suite across 6 high-volume operations:
        - Student Lookup (Indexed student_id)
        - Vacant Bed Search (Composite idx_beds_room_status)
        - Outpass History (Composite idx_outpasses_student_status)
        - Invoice Status Check (Composite idx_invoices_student_status)
        - Audit Event Search (Composite idx_audit_module_type_created)
        - Room Occupancy Summary (Aggregate room & bed join)
        """
        conn = self._get_connection()
        cur = conn.cursor()

        benchmarks = [
            ("Student Lookup by ID", "SELECT * FROM students WHERE student_id = '2410301057';"),
            ("Vacant Bed Lookup in Room", "SELECT id, bed_number FROM beds WHERE room_id = 10 AND status = 'Available';"),
            ("Resident Outpass Status Query", "SELECT id, outpass_number, status FROM outpasses WHERE student_id = 1 AND status = 'APPROVED';"),
            ("Unpaid Invoice Clearance Query", "SELECT id, invoice_number, total_amount FROM invoices WHERE student_id = 1 AND status = 'UNPAID';"),
            ("Audit Trail Module Event Query", "SELECT id, event_reference FROM enterprise_audit_events WHERE module = 'backup' AND event_type = 'BACKUP_CREATED';"),
            ("Room Occupancy Aggregate Summary", "SELECT r.id, r.room_number, COUNT(b.id) FROM rooms r LEFT JOIN beds b ON r.id = b.room_id GROUP BY r.id LIMIT 20;")
        ]

        results = []
        for name, query in benchmarks:
            latencies = []
            rows_returned = 0
            for _ in range(iterations):
                t0 = time.perf_counter()
                cur.execute(query)
                rows = cur.fetchall()
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0) # in ms
                rows_returned = len(rows)

            latencies.sort()
            median_ms = round(latencies[len(latencies) // 2], 3)
            p95_ms = round(latencies[int(len(latencies) * 0.95)], 3)

            results.append({
                "operation": name,
                "median_latency_ms": median_ms,
                "p95_latency_ms": p95_ms,
                "rows_returned": rows_returned,
                "q05_sla_met": median_ms < 10.0
            })

        conn.close()

        all_slas_met = all(r["q05_sla_met"] for r in results)
        return {
            "iterations_per_query": iterations,
            "all_q05_slas_met": all_slas_met,
            "target_sla_ms": 10.0,
            "benchmarks": results
        }
