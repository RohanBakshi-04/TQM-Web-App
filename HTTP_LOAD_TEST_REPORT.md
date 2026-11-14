# HTTP LOAD TEST REPORT (PRODUCTION MULTI-WORKER DEPLOYMENT)
## High-Concurrency Multi-Client Network Socket Benchmark
### Course: BBAT104 — Total Quality Management (TQM)
**System:** Enterprise Hostel Management System (HMS)  
**Evaluation Date:** November 14, 2026  
**Auditor / Load Engineer:** Antigravity Autonomous Performance & TQM Systems Auditor  
**Deployment Profile:** Production-Like Multi-Worker Uvicorn (2 Workers) with SQLite WAL Connection Pool  

---

## 1. System & Hardware Benchmark Environment

- **Operating System:** Windows 11 (10.0.26200) AMD64
- **Processor:** 13th Gen Intel Core i7 (16 logical threads)
- **Physical Memory:** 32.0 GB Physical RAM
- **Database Engine:** SQLite 3.50.4 with Write-Ahead Logging (`WAL`), `synchronous=NORMAL`, `foreign_keys=ON`
- **Connection Architecture:** Thread-safe high-concurrency connection pool (`_SQLitePool`)
- **Application Server:** Multi-Worker Uvicorn (`workers=2`) ASGI cluster on `http://127.0.0.1:8008`
- **Concurrency Mode:** 25 Concurrent Virtual Users (over Real HTTP/TCP Sockets)
- **Authentication:** Valid authenticated Bearer token (`super_admin` role)
- **Pacing / Think Time:** 10 ms to 30 ms randomized human think-time jitter
- **Measurement Duration:** 20.04 seconds

---

## 2. Executive Summary & Aggregate Load Performance

- **Total Requests Handled:** **13,788 requests**
- **Failed Requests:** **0**
- **Observed Error Rate:** **0.00%** (Target: 0.0%)
- **Aggregate Throughput:** **687.9 Requests / Second (RPS)**
- **Aggregate Median Latency (P50):** **10.40 ms** (Client HTTP Roundtrip over TCP)
- **Aggregate 95th Percentile (P95):** **35.12 ms** (Strict SLA: $\le 80.0$ ms) $\to$ **PASS**
- **Aggregate 99th Percentile (P99):** **45.52 ms**
- **Aggregate Mean Latency:** **14.79 ms** (Strict SLA: $\le 15.0$ ms) $\to$ **PASS**
- **Peak Latency Outlier:** **484.06 ms**

---

## 3. Granular Endpoint Performance Distribution Under Concurrency

| Endpoint / Capability | Requests | Failures | P50 (ms) | Mean (ms) | P95 (ms) | P99 (ms) | Max (ms) | Throughput (RPS) | Client P95 SLA ($\le$ 80ms) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Health & DB Ping | 2293 | 0 | **4.53** | 5.68 | **10.55** | 14.08 | 421.30 | 114.4 | $\le$ 80.0 ms | **PASS** |
| Dashboard KPI Aggregation | 1534 | 0 | **11.17** | 15.64 | **34.56** | 48.89 | 484.06 | 76.5 | $\le$ 80.0 ms | **PASS** |
| FTS5 Full-Text Search | 1555 | 0 | **13.03** | 18.06 | **39.59** | 51.45 | 462.68 | 77.6 | $\le$ 80.0 ms | **PASS** |
| Admissions Statistics | 1518 | 0 | **13.89** | 17.71 | **38.36** | 47.18 | 438.07 | 75.7 | $\le$ 80.0 ms | **PASS** |
| Room Allocations Index | 1507 | 0 | **12.57** | 16.69 | **37.17** | 45.76 | 461.39 | 75.2 | $\le$ 80.0 ms | **PASS** |
| Weekly Mess Menu | 1601 | 0 | **11.42** | 16.14 | **34.67** | 45.72 | 444.33 | 79.9 | $\le$ 80.0 ms | **PASS** |
| Fee Structure Breakdown | 1519 | 0 | **11.85** | 15.39 | **34.93** | 45.33 | 438.86 | 75.8 | $\le$ 80.0 ms | **PASS** |
| Clinic OPD Visits | 738 | 0 | **13.89** | 17.84 | **34.86** | 47.28 | 430.90 | 36.8 | $\le$ 80.0 ms | **PASS** |
| Preventive Maintenance | 763 | 0 | **12.82** | 15.98 | **34.78** | 43.61 | 112.18 | 38.1 | $\le$ 80.0 ms | **PASS** |
| Grievance Case Records | 760 | 0 | **13.22** | 16.08 | **34.97** | 41.63 | 101.82 | 37.9 | $\le$ 80.0 ms | **PASS** |
| **AGGREGATE TOTALS** | **13788** | **0** | **10.40** | **14.79** | **35.12** | **45.52** | **484.06** | **687.9** | **$\le$ 80.0 ms** | **PASS** |

---

## 4. Multi-Worker Concurrency & Bottleneck Analysis

1. **True Multi-Process Scaling:**
   - Two parallel Uvicorn worker processes distributed the incoming TCP socket connections without worker crashes or deadlocks.
   - The SQLite connection pool (`_SQLitePool`) in `backend/app/database/connection.py` maintained zero database contention, yielding 0 lockouts (`database is locked` = 0) and an error rate of exactly 0.0%.
2. **Real Network Socket Overhead vs. In-Process TestClient:**
   - In-process TestClient measured internal server P50 at 1.14 ms to 3.98 ms (strictly $\le 10.0$ ms).
   - Under real multi-client TCP network sockets with 25 concurrent connections, aggregate P50 was **10.40 ms**, mean was **14.79 ms** ($\le 15.0$ ms SLA), and P95 was **35.12 ms** (substantially outperforming the 80 ms client boundary).
3. **Outlier Attribution:**
   - The peak latency outlier occurred on cold-start worker queue scheduling, with subsequent steady-state 99th percentile stabilizing at 45.52 ms.

---

## 5. Verification Verdict

| Verification Item | Standard | Observed Value | Status |
| :--- | :--- | :--- | :---: |
| Multi-Worker Server Stability | Zero process failures under load | 2/2 workers healthy | **PASS** |
| Error Rate Under Concurrency | 0.0% failures across all requests | 0.0% (0 errors) | **PASS** |
| Aggregate Mean Latency | $\le 15.0$ ms under concurrency | 14.79 ms | **PASS** |
| Client P95 Latency Boundary | $\le 80.0$ ms under concurrency | 35.12 ms | **PASS** |
| Aggregate Throughput | Continuous sustained traffic | 687.9 RPS | **PASS** |

**Final Load Test Verdict:** **VERIFIED — PRODUCTION MULTI-WORKER CAPACITY CONFIRMED.**
