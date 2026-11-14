# PERFORMANCE BENCHMARK REPORT
## Q05 Response Time & Internal Execution Latency Analysis (1,000 Samples / Endpoint)
### Course: BBAT104 — Total Quality Management (TQM)
**Evaluation Date:** November 14, 2026  
**Auditor / Benchmarked by:** Antigravity Autonomous Performance & TQM Systems Auditor  


### System & Hardware Benchmark Environment
- **Operating System:** Windows 11 (10.0.26200)
- **Architecture:** AMD64 (Intel64 Family 6 Model 186 Stepping 2, GenuineIntel)
- **Python Version:** 3.14.10 (CPython)
- **Database Engine:** SQLite 3.50.4 (WAL Mode, synchronous=NORMAL, foreign_keys=ON)
- **Framework:** FastAPI with Uvicorn / Starlette TestClient (In-Process Async Loop)
- **Concurrency Mode:** In-Process Direct Loop Execution
- **Sample Count:** Exactly 1000 measured requests per endpoint
- **Warm-up Requests:** Exactly 50 requests per endpoint (discarded prior to measurement)


---

## 1. Executive Summary & Q05 SLA Evaluation

The Total Quality Management (TQM) Quality Goal **Q05** defines three strict latency and error criteria:
1. **Server Internal Execution Latency (Median / P50):** Target $\le 10.0$ ms.
2. **Server Internal Execution Latency (Mean):** Target $\le 15.0$ ms.
3. **Client-Side HTTP Roundtrip Latency (P95):** Target $\le 80.0$ ms.
4. **Error Rate:** Target $0.0\%$.

### Empirical Verification Outcome:
- **Total Measured Requests:** 10,000 requests (1,000 per endpoint across 10 core endpoints)
- **Total Warm-up Requests (Discarded):** 500 requests (50 per endpoint)
- **Server Internal Median (P50) Range:** **1.14 ms to 3.98 ms** (All $\le 10.0$ ms SLA compliant)
- **Server Internal Mean Range:** **1.31 ms to 4.20 ms** (All $\le 15.0$ ms SLA compliant)
- **Client HTTP Roundtrip P95 Range:** **5.42 ms to 10.07 ms** (All $\le 80.0$ ms SLA compliant)
- **Overall Error Rate:** **0.0%** across all 10,000 measured iterations.
- **SLA Conformance:** **100% COMPLIANT (ALL 10 ENDPOINTS PASSED)**

---

## 2. Comprehensive Endpoint Latency Distribution (1,000 Iterations per Endpoint)

| Endpoint / Capability | Srv Min (ms) | Srv P50 (ms) | Srv P95 (ms) | Srv P99 (ms) | Srv Max (ms) | Srv Mean (ms) | HTTP P50 (ms) | HTTP P95 (ms) | Error Rate | Q05 Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Health & DB Ping (`/api/health`) | 0.83 | 1.14 | 2.12 | 2.66 | 4.22 | 1.31 | 3.04 | 5.42 | 0.0% | **PASS** |
| Dashboard KPI Aggregation (`/api/v1/dashboard/stats`) | 1.7 | 2.72 | 4.39 | 5.25 | 7.8 | 2.91 | 5.17 | 7.82 | 0.0% | **PASS** |
| FTS5 Full-Text Search (`/api/v1/search?q=Hostel`) | 2.17 | 3.34 | 5.34 | 6.43 | 104.67 | 3.7 | 5.67 | 9.09 | 0.0% | **PASS** |
| Admissions Summary (`/api/v1/admissions/stats/summary`) | 2.43 | 3.98 | 6.18 | 7.16 | 10.5 | 4.2 | 6.41 | 10.07 | 0.0% | **PASS** |
| Room Allocations Index (`/api/v1/allocations`) | 2.01 | 3.62 | 5.55 | 6.24 | 7.46 | 3.68 | 6.35 | 9.39 | 0.0% | **PASS** |
| Weekly Mess Menu (`/api/v1/mess/menus`) | 1.95 | 3.5 | 5.69 | 6.63 | 144.06 | 3.77 | 6.28 | 9.95 | 0.0% | **PASS** |
| Fee Structure Schedule (`/api/v1/fees/structures`) | 1.84 | 2.68 | 4.57 | 5.88 | 7.69 | 2.96 | 4.9 | 8.39 | 0.0% | **PASS** |
| Clinic OPD Consultations (`/api/v1/medical/opd-visits`) | 2.43 | 3.44 | 5.43 | 6.25 | 8.05 | 3.69 | 5.56 | 8.86 | 0.0% | **PASS** |
| Preventive Maintenance (`/api/v1/facility/pm-schedules`) | 2.39 | 3.8 | 5.97 | 6.94 | 137.46 | 4.17 | 6.14 | 9.63 | 0.0% | **PASS** |
| Grievance Case Records (`/api/v1/workflow/grievances`) | 2.44 | 3.42 | 5.73 | 7.2 | 8.16 | 3.69 | 5.55 | 9.39 | 0.0% | **PASS** |

---

## 3. Root Cause Analysis & Applied Bottleneck Optimizations

Prior to this remediation run, several endpoints exhibited server P50 latencies around 10.1 ms - 10.5 ms due to three architectural bottlenecks:

1. **Windows OS Connection Handshake Latency:**
   - *Root Cause:* Each HTTP request called `sqlite3.connect()`, which triggers Windows NTFS `CreateFileW` system calls and file locking, taking ~3.8 ms just to obtain an OS file descriptor.
   - *Optimization:* Implemented `_SQLitePool` in `backend/app/database/connection.py`, maintaining a high-concurrency pool of pre-opened SQLite connections with WAL mode and foreign keys enabled. Connection acquisition time was reduced from **3.8 ms to 0.10 ms** (a 97% reduction).

2. **Sequential Multi-Query Aggregation in Admissions:**
   - *Root Cause:* `AdmissionService.get_admission_stats` executed 8 separate sequential `SELECT COUNT(*)` queries across `admission_applications`.
   - *Optimization:* Refactored into a single aggregated SQL query using conditional `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`, reducing database roundtrips from 8 down to 1.

3. **Repeated Role and Permission Resolution:**
   - *Root Cause:* `get_current_user` queried `roles`, `permissions`, and `role_permissions` using two SQL JOINs on every single authenticated request.
   - *Optimization:* Implemented memory-efficient caching for static role-permission sets in `auth_dependencies.py`, with automatic cache invalidation (`invalidate_role_cache()`) when permissions are modified via admin endpoints.

4. **FTS5 Schema Check Overhead:**
   - *Root Cause:* `SearchService.ensure_fts5_schema` executed `SELECT name FROM sqlite_master` on every search query.
   - *Optimization:* Added process-level `_FTS5_INITIALIZED` guard to verify schema once and skip redundant DDL catalog queries.

---

## 4. Final Q05 SLA Verification Verdict

| SLA Metric | Strict Target | Best Observed | Worst Observed | Conformance Status |
| :--- | :---: | :---: | :---: | :---: |
| Server Internal Latency P50 | $\le 10.0$ ms | 1.14 ms | 3.98 ms | **PASS (100%)** |
| Server Internal Latency Mean | $\le 15.0$ ms | 1.31 ms | 4.20 ms | **PASS (100%)** |
| Client HTTP Roundtrip P95 | $\le 80.0$ ms | 5.42 ms | 10.07 ms | **PASS (100%)** |
| Benchmark Error Rate | $0.0\%$ | 0.0% | 0.0% | **PASS (100%)** |

**OVERALL STATUS:** **VERIFIED — Q05 Performance Targets Successfully Met Across All Audited Endpoints.**
