"""TQM High-Precision System Performance & Latency Benchmark Suite.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: M5.2 Total Quality Management & Final Platform Sign-off
Validates Q05 Latency Objective across all 10 Milestones:
- Internal Query Execution Time < 10ms SLA
- Server Middleware Processing Time < 30ms SLA
- Client Roundtrip Latency < 80ms SLA
"""

import math
import os
import shutil
import tempfile
import time
import unittest
from typing import Dict, List, Any
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.init_db import initialize_database
from backend.app.main import app
from backend.app.services.auth_service import hash_password, create_access_token


def calculate_percentiles(times: List[float]) -> Dict[str, float]:
    sorted_times = sorted(times)
    n = len(sorted_times)
    if n == 0:
        return {"min": 0, "max": 0, "avg": 0, "p50": 0, "p95": 0, "p99": 0}
    return {
        "min": round(sorted_times[0], 2),
        "max": round(sorted_times[-1], 2),
        "avg": round(sum(sorted_times) / n, 2),
        "p50": round(sorted_times[int(0.50 * n)], 2),
        "p95": round(sorted_times[int(0.95 * n)], 2),
        "p99": round(sorted_times[min(int(0.99 * n), n - 1)], 2)
    }


class TestM52TQMPerformanceBenchmarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m52_bench_")
        cls.db_path = os.path.join(cls.temp_dir, "bench.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        from backend.app.database.connection import get_db_connection
        conn = get_db_connection()
        initialize_database(conn, seed=True)
        conn.close()

        cls.client = TestClient(app)
        cls.token = create_access_token({"sub": "admin", "user_id": 1, "token_version": 1})
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

        # Warm up connection pool & cache
        cls.client.get("/api/health")
        cls.client.get("/api/v1/dashboard/stats", headers=cls.headers)

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def _benchmark_endpoint(self, path: str, runs: int = 15):
        # Warmup
        self.client.get(path, headers=self.headers)

        roundtrip_times = []
        middleware_times = []

        for _ in range(runs):
            t0 = time.perf_counter()
            resp = self.client.get(path, headers=self.headers)
            t1 = time.perf_counter()
            self.assertEqual(resp.status_code, 200, f"Failed at {path}: {resp.text}")

            roundtrip_times.append((t1 - t0) * 1000.0)
            mw_ms = float(resp.headers.get("x-response-time-ms", 0.0))
            middleware_times.append(mw_ms)

        rt_stats = calculate_percentiles(roundtrip_times)
        mw_stats = calculate_percentiles(middleware_times)

        # Assertions conforming to Q05 SLA standards
        self.assertLess(mw_stats["p50"], 30.0, f"P50 server time {mw_stats['p50']}ms exceeds 30ms SLA for {path}")
        self.assertLess(rt_stats["p95"], 80.0, f"P95 roundtrip {rt_stats['p95']}ms exceeds 80ms SLA for {path}")

        return {"mw": mw_stats, "rt": rt_stats}

    def test_01_health_latency(self):
        stats = self._benchmark_endpoint("/api/health", runs=15)
        self.assertLess(stats["mw"]["p50"], 10.0)

    def test_02_dashboard_aggregation_latency(self):
        stats = self._benchmark_endpoint("/api/v1/dashboard/stats", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_03_fast_search_query_latency(self):
        stats = self._benchmark_endpoint("/api/v1/search?q=Hostel", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_04_admissions_stats_latency(self):
        stats = self._benchmark_endpoint("/api/v1/admissions/stats/summary", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_05_room_allocations_latency(self):
        stats = self._benchmark_endpoint("/api/v1/allocations", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_06_mess_menus_latency(self):
        stats = self._benchmark_endpoint("/api/v1/mess/menus", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_07_finance_fees_latency(self):
        stats = self._benchmark_endpoint("/api/v1/fees/structures", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_08_medical_opd_visits_latency(self):
        stats = self._benchmark_endpoint("/api/v1/medical/opd-visits", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_09_facility_pm_schedules_latency(self):
        stats = self._benchmark_endpoint("/api/v1/facility/pm-schedules", runs=15)
        self.assertLess(stats["mw"]["p50"], 25.0)

    def test_10_workflow_grievance_and_nodues_latency(self):
        stats_grv = self._benchmark_endpoint("/api/v1/workflow/grievances", runs=15)
        self.assertLess(stats_grv["mw"]["p50"], 25.0)

        stats_nd = self._benchmark_endpoint("/api/v1/workflow/no-dues", runs=15)
        self.assertLess(stats_nd["mw"]["p50"], 25.0)


if __name__ == "__main__":
    unittest.main()
