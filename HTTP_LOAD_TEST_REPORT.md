# HTTP LOAD & STRESS TEST REPORT (LOCAL MULTI-WORKER ARCHITECTURAL EVALUATION)
## Multi-Client Concurrency Benchmark & Quality Goal Q05 Audit
### Course: BBAT104 — Total Quality Management (TQM)
**System:** Enterprise Hostel Management System (HMS)  
**Evaluation Date:** November 14, 2026  
**Active Working Branch:** `feature/master-enterprise-hms`  
**Verified Git Checkpoint (HEAD):** `74a4c00`  
**Auditor:** Principal Enterprise Software Architect & Lead TQM Systems Auditor  
**Deployment Profile:** Multi-Worker Uvicorn (2 Workers) with SQLite WAL Connection Pool  
**Audit Evaluation Verdict:** **CONDITIONAL — PERFORMANCE SLA LIMITATION DOCUMENTED (NOT UNCONDITIONALLY VERIFIED)**  

---

## 1. System Environment, Scope Boundaries & Evaluation Scope

### 1.1 Hardware & Software Deployment Stack
- **Operating System:** Windows 11 (10.0.26200) AMD64
- **Processor:** 13th Gen Intel Core i7 (16 logical threads)
- **Physical Memory:** 32.0 GB Physical RAM
- **Database Engine:** SQLite 3.50.4 with Write-Ahead Logging (`WAL`), `synchronous=NORMAL`, `foreign_keys=ON`
- **Connection Architecture:** Thread-safe high-concurrency connection pool (`_SQLitePool`, max 25 connections/path)
- **Application Server:** Multi-Worker Uvicorn (`workers=2`) ASGI cluster bound to `http://127.0.0.1:8008`
- **Authentication:** Valid authenticated Bearer token (`super_admin` role)
- **Network Interface:** Loopback TCP socket (`127.0.0.1`)

### 1.2 Explicit Testing Boundaries & Local Deployment Disclaimer
> [!WARNING] Local Loopback Scope Boundary
> All HTTP benchmarks documented herein were conducted over the local TCP loopback interface (`127.0.0.1:8008`). Loopback testing evaluates internal software architecture, ASGI middleware concurrency, thread pools, and database connection queuing; it **does NOT constitute remote production WAN certification**.
>
> A real-world production deployment will introduce:
> 1. Physical WAN/LAN network transmission and router hop latency.
> 2. TLS/HTTPS termination and SSL handshake overhead.
> 3. Reverse-proxy (Nginx / Cloudflare) request queuing and buffer management.
> 4. Client device browser DOM rendering and parsing overhead.
>
> **Capacity Claim Constraint:** No throughput, concurrency, or latency claims are made beyond the empirically measured workloads documented in this report.

---

## 2. Test A: Baseline 25-Virtual-User Sustained Load Benchmark (Preserved)

### 2.1 Execution Parameters
- **Virtual Users:** 25 Concurrent Virtual Users (Persistent HTTP/TCP Keep-Alive)
- **Measurement Duration:** 20.04 seconds
- **Client Pacing / Think Time:** 10 ms to 30 ms randomized human think-time jitter
- **Total Requests Handled:** **13,788 requests**
- **Failed Requests:** **0** (0.00% error rate)
- **Sustained Throughput:** **687.9 Requests / Second (RPS)**

### 2.2 Reconciled SLA Compliance Evaluation (Test A)

| Metric | Acceptance Criteria | Measured Value | SLA Status | Audit Finding |
| :--- | :---: | :---: | :---: | :--- |
| **Aggregate Client P50** | $\le 10.0$ ms | **10.40 ms** | **SLA BREACH** | Exceeds $\le 10.0$ ms threshold by **+0.40 ms (+4.0%)**. Cannot be labeled PASS. |
| **Aggregate Mean Latency** | $\le 15.0$ ms | **14.79 ms** | **COMPLIANT** | Aggregate mean satisfies the $\le 15.0$ ms target. |
| **Individual Endpoint Mean**| $\le 15.0$ ms | **9 of 10 > 15.0 ms** | **INDIVIDUAL BREACH** | 9 of 10 endpoints exceeded 15.0 ms individually (15.39 ms – 18.06 ms). |
| **Client HTTP P95** | $\le 80.0$ ms | **35.12 ms** | **PASS** | Substantially outperforms $\le 80.0$ ms threshold. |
| **Error Rate** | 0.00% | **0.00%** | **PASS** | Zero HTTP 5xx, 4xx, or connection dropped errors. |

### 2.3 Granular Endpoint Breakdown (Test A)

| Endpoint / Capability | Requests | Failures | P50 (ms) | Mean (ms) | P95 (ms) | P99 (ms) | Max (ms) | RPS | P50 SLA ($\le$10ms) | Mean SLA ($\le$15ms) | P95 SLA ($\le$80ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Health & DB Ping | 2,293 | 0 | **4.53** | **5.68** | 10.55 | 14.08 | 421.30 | 114.4 | **PASS** | **PASS** | **PASS** |
| Dashboard KPI Aggregation | 1,534 | 0 | **11.17** | **15.64** | 34.56 | 48.89 | 484.06 | 76.5 | **BREACH** | **BREACH** | **PASS** |
| FTS5 Full-Text Search | 1,555 | 0 | **13.03** | **18.06** | 39.59 | 51.45 | 462.68 | 77.6 | **BREACH** | **BREACH** | **PASS** |
| Admissions Statistics | 1,518 | 0 | **13.89** | **17.71** | 38.36 | 47.18 | 438.07 | 75.7 | **BREACH** | **BREACH** | **PASS** |
| Room Allocations Index | 1,507 | 0 | **12.57** | **16.69** | 37.17 | 45.76 | 461.39 | 75.2 | **BREACH** | **BREACH** | **PASS** |
| Weekly Mess Menu | 1,601 | 0 | **11.42** | **16.14** | 34.67 | 45.72 | 444.33 | 79.9 | **BREACH** | **BREACH** | **PASS** |
| Fee Structure Breakdown | 1,519 | 0 | **11.85** | **15.39** | 34.93 | 45.33 | 438.86 | 75.8 | **BREACH** | **BREACH** | **PASS** |
| Clinic OPD Visits | 738 | 0 | **13.89** | **17.84** | 34.86 | 47.28 | 430.90 | 36.8 | **BREACH** | **BREACH** | **PASS** |
| Preventive Maintenance | 763 | 0 | **12.82** | **15.98** | 34.78 | 43.61 | 112.18 | 38.1 | **BREACH** | **BREACH** | **PASS** |
| Grievance Case Records | 760 | 0 | **13.22** | **16.08** | 34.97 | 41.63 | 101.82 | 37.9 | **BREACH** | **BREACH** | **PASS** |
| **AGGREGATE TOTALS** | **13,788** | **0** | **10.40** | **14.79** | **35.12** | **45.52** | **484.06** | **687.9** | **BREACH** | **COMPLIANT** | **PASS** |

---

## 3. Test B: Stepped Multi-Concurrency Stress Benchmark (25, 50, 100, 250 Users)

To determine system scaling boundaries, an automated stepped stress suite was executed via `run_concurrency_stress_suite.py` with documented warm-up and continuous hardware/process monitoring across 2 Uvicorn workers.

### 3.1 Documented Warm-up Phase
- **Duration:** 5.0 seconds
- **Traffic:** 10 virtual users, continuous request dispatch
- **Total Requests Handled:** **1,463 requests**
- **Observed Warm-up P50:** **6.63 ms**
- **Purpose:** Prime OS file-system disk buffers, SQLite shared memory (`.db-shm`), WAL cache (`.db-wal`), Python bytecode caches, and the `_SQLitePool` connection queues prior to formal measurement.

### 3.2 Stepped Concurrency Multi-Tier Results Table

| Tier (Users) | Measurement Duration | Total Requests | Throughput (RPS) | Error Rate (%) | P50 (ms) | Mean (ms) | P90 (ms) | P95 (ms) | P99 (ms) | Max Latency (ms) | Worker Avg CPU (%) | Worker Peak RAM (MB) | SQLite Lock Errors |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **25** | 15.0 s | 8,655 | **575.0** | 0.00% | **12.14** | 21.58 | 46.81 | **52.83** | 69.89 | 173.82 | 0.0% | 395.3 MB | 0 |
| **50** | 15.0 s | 8,254 | **543.6** | 0.00% | **71.76** | 68.28 | 99.65 | **106.19** | 160.04 | 198.66 | 0.3% | 434.0 MB | 0 |
| **100** | 15.0 s | 4,219 | **268.8** | **1.07%** | **180.64** | 326.86 | 244.58 | **269.69** | 15,039.04 | 15,046.01 | 0.1% | 468.2 MB | 0 |
| **250** | 15.0 s | 4,747 | **308.1** | 0.00% | **808.55** | 705.42 | 1,272.21 | **1,406.72** | 1,569.60 | 1,855.30 | 0.0% | 496.0 MB | 0 |

---

## 4. Hardware, Process & Architectural Bottleneck Analysis

1. **Process & Memory Stability:**
   - Both Uvicorn worker processes remained alive and stable throughout the entire 27,338-request stepped suite.
   - Total worker memory footprint scaled smoothly from **395.3 MB** at 25 users to **496.0 MB** at 250 users. No memory leaks or uncollected cyclic references occurred.
2. **Database Integrity & Zero Lockouts:**
   - Across all concurrency tiers (including 250 simultaneous virtual users), exactly **0 SQLite lock errors** (`sqlite3.OperationalError: database is locked`) occurred.
   - The thread-safe connection pool (`_SQLitePool`) with WAL mode (`journal_mode=WAL` and `synchronous=NORMAL`) successfully coordinated concurrent reads and writes without database corruption or lock deadlock.
3. **Queue Latency Saturation under Concurrency:**
   - At **25 concurrent users**, the 2-worker ASGI cluster handles 575.0 RPS with aggregate P95 at 52.83 ms ($\le 80$ ms SLA). However, median P50 rises to 12.14 ms due to loopback socket multiplexing.
   - At **50 concurrent users**, request queuing causes median P50 to jump to 71.76 ms and P95 to 106.19 ms, breaching the 80 ms client boundary.
   - At **100 concurrent users**, peak concurrency saturated the async event loop queue, resulting in 45 client read timeouts (1.07% error rate) at the 15-second request timeout boundary.
   - At **250 concurrent users**, throughput stabilizes at ~308 RPS while median latency rises to 808.55 ms.

---

## 5. Formal SLA Reconciliation Across Evaluation Methods

| Evaluation Methodology | Concurrency Mode | Requests | Server P50 SLA ($\le$10ms) | Server Mean SLA ($\le$15ms) | Client P95 SLA ($\le$80ms) | Error Rate SLA (0.0%) | Overall Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **In-Process TestClient** | 1 Client (In-Memory ASGI) | 10,000 | **1.14 – 3.98 ms (PASS)** | **1.31 – 4.20 ms (PASS)** | **5.42 – 10.07 ms (PASS)**| **0.00% (PASS)** | **PASS** |
| **Multi-Worker Loopback (Test A)** | 25 Users (TCP Sockets, 20s) | 13,788 | **10.40 ms (BREACH)** | **14.79 ms (COMPLIANT)**| **35.12 ms (PASS)** | **0.00% (PASS)** | **CONDITIONAL** |
| **Stepped Suite: Tier 25 (Test B)**| 25 Users (TCP Sockets, 15s) | 8,655 | **12.14 ms (BREACH)** | **21.58 ms (BREACH)** | **52.83 ms (PASS)** | **0.00% (PASS)** | **CONDITIONAL** |
| **Stepped Suite: Tier 50 (Test B)**| 50 Users (TCP Sockets, 15s) | 8,254 | **71.76 ms (BREACH)** | **68.28 ms (BREACH)** | **106.19 ms (BREACH)** | **0.00% (PASS)** | **BREACH** |
| **Stepped Suite: Tier 100 (Test B)**| 100 Users (TCP Sockets, 15s)| 4,219 | **180.64 ms (BREACH)** | **326.86 ms (BREACH)**| **269.69 ms (BREACH)** | **1.07% (BREACH)** | **BREACH** |
| **Stepped Suite: Tier 250 (Test B)**| 250 Users (TCP Sockets, 15s)| 4,747 | **808.55 ms (BREACH)** | **705.42 ms (BREACH)**| **1406.72 ms (BREACH)**| **0.00% (PASS)** | **BREACH** |

---

## 6. Audit Verdict & Explicit Operational Limitations

### 6.1 Quality Decision
The software implementation is **FUNCTIONALLY VERIFIED** across all 32 stakeholder roles, 216 operational functions, and 10 cross-module workflows.

However, from a Total Quality Management (TQM) perspective:
> [!CAUTION] Production Readiness Limitation Statement
> Unconditional Production Readiness **CANNOT BE CERTIFIED** under the current single-host SQLite 2-worker architecture while the $\le 10.0$ ms P50 SLA is mandated for concurrent client network workloads:
> 1. In real TCP socket concurrent load testing with 25 virtual users, Aggregate P50 was **10.40 ms** (Test A) and **12.14 ms** (Test B), representing a **4% to 21% breach** of the 10.0 ms SLA.
> 2. Nine of the 10 audited endpoints individually exceeded the 15.0 ms mean latency SLA under concurrent network load.
> 3. Increasing concurrency beyond 25 virtual users causes queue latency to compound, breaching the 80 ms P95 boundary at 50 users and incurring timeouts at 100 users.

### 6.2 Mandatory Operational Recommendations for University-Wide Deployment
Prior to scaling beyond 25 simultaneous concurrent residents:
1. **Database Tier Migration:** Migrate the relational storage backend from single-file SQLite to a dedicated multi-connection database cluster (PostgreSQL 16 with PgBouncer connection pooling).
2. **Application Worker Scaling:** Scale Uvicorn from 2 workers to 8–16 workers distributed across multiple CPU cores or containers behind Nginx reverse proxy.
3. **Read Cache Layer:** Implement Redis distributed caching for read-heavy static and semi-static queries (Mess Menus, Fee Structures, Dashboard KPIs).
4. **SLA Alignment:** Re-negotiate the client-side SLA to distinguish internal database query execution ($\le 10$ ms) from end-to-end client network roundtrip latency under concurrency ($\le 50$ ms).
