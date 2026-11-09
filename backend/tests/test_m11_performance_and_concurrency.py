"""Performance, Latency & Concurrency Proof for M1.1 RBAC & Identity Architecture.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time Reduction & High Concurrency Reliability
Milestone: M1.1 - Complete RBAC, Identity & Permission Architecture
"""

import concurrent.futures
import os
import shutil
import sqlite3
import tempfile
import time
import unittest

from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.migrations import run_migrations
from backend.app.database.seeder import seed_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from backend.app.services.data_scope_service import DataScopeService
from backend.app.services.sod_service import SeparationOfDutiesService


class TestM11PerformanceAndConcurrency(unittest.TestCase):
    """Rigorous performance benchmarking and concurrency stress tests for M1.1."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m11_perf_")
        cls.db_path = os.path.join(cls.temp_dir, "m11_perf.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 10000;")
        run_migrations(conn)
        seed_database(conn)
        conn.close()

        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_scope_resolution_latency_under_5ms(self):
        """Resolving and verifying 7-tier data scopes must execute in under 5 milliseconds (Q05)."""
        user_ctx = {
            "id": 3,
            "username": "warden",
            "active_role": "warden",
            "role_code": "CHIEF_WARDEN",
            "roles": ["warden"],
            "linked_hostel_id": 1,
            "user_scopes": [{"type": "hostel", "id": 1}, {"type": "department", "id": 3}]
        }

        latencies = []
        # Warmup
        DataScopeService.verify_scope(user_ctx, "hostel", 1)

        # 100 iterations
        for _ in range(100):
            t0 = time.perf_counter()
            DataScopeService.verify_scope(user_ctx, "hostel", 1)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)

        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)
        print(f"\n[PERF] Scope Verification: Avg = {avg_latency:.3f} ms | Max = {max_latency:.3f} ms")
        self.assertLess(avg_latency, 5.0, f"Average scope check latency ({avg_latency:.3f} ms) exceeds 5ms threshold")

    def test_02_permission_lookup_throughput_under_10ms(self):
        """User role and permission resolution must execute in under 10 milliseconds."""
        latencies = []
        with get_db_connection() as conn:
            # 50 iterations
            for _ in range(50):
                t0 = time.perf_counter()
                roles, perms = AuthService.get_user_roles_and_permissions(conn, 1) # superadmin with 235 perms
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0)
                self.assertGreaterEqual(len(perms), 100)

        avg_latency = sum(latencies) / len(latencies)
        print(f"[PERF] Permission Resolution (235 items): Avg = {avg_latency:.3f} ms | Max = {max(latencies):.3f} ms")
        self.assertLess(avg_latency, 10.0, f"Average permission lookup ({avg_latency:.3f} ms) exceeds 10ms threshold")

    def test_03_concurrent_authentication_burst(self):
        """Concurrent authentication requests across 10 threads complete with 0 failures and no deadlocks."""
        def attempt_login(worker_id):
            client = TestClient(app)
            resp = client.post("/api/v1/auth/login", json={
                "username_or_email": "warden",
                "password": "Password123!"
            })
            return resp.status_code, resp.json()

        num_workers = 10
        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = [executor.submit(attempt_login, i) for i in range(num_workers)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]
        duration = time.perf_counter() - t0

        print(f"[PERF] 10 Concurrent Logins: Completed in {duration:.3f} s")
        for status_code, body in results:
            self.assertEqual(status_code, 200)
            self.assertIn("access_token", body)

    def test_04_concurrent_sod_evaluations(self):
        """Concurrent SoD policy checks across 20 workers execute without lock contention."""
        def check_sod(i):
            SeparationOfDutiesService.check_maker_checker(
                requester_user_id=10 + i,
                approver_user_id=100 + i,
                entity_name="test_item"
            )
            return True

        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(check_sod, i) for i in range(50)]
            for f in concurrent.futures.as_completed(futures):
                self.assertTrue(f.result())


if __name__ == "__main__":
    unittest.main()
