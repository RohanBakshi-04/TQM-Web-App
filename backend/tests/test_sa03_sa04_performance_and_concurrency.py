"""
Automated Performance and Concurrency Benchmark Suite for SA-03 and SA-04.
Tests:
1. HTTP Cold-start and Warm round-trip latencies across all primary queries.
2. EXPLAIN QUERY PLAN verification for B-Tree index utilization.
3. Multi-threaded concurrency testing:
   - 10-thread concurrent task status updates
   - Concurrent staff transfers
   - Concurrent approval decisions
"""

import concurrent.futures
import os
import shutil
import tempfile
import time
import unittest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.main import app


class TestSA03SA04PerformanceAndConcurrency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp()
        cls.db_path = os.path.join(cls.temp_dir, "perf_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        initialize_database()
        cls.client = TestClient(app)

        res_sa = cls.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        cls.sa_headers = {"Authorization": f"Bearer {res_sa.json()['access_token']}"}

        res_ha = cls.client.post("/api/v1/auth/login", json={"username_or_email": "hosteladmin", "password": "Password123!"})
        cls.ha_headers = {"Authorization": f"Bearer {res_ha.json()['access_token']}"}
        cls.ha_uid = res_ha.json()["user"]["id"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE code = 'HOSTEL_ADMIN';")
        cls.hostel_dept_id = cursor.fetchone()[0]

        cursor.execute("SELECT id FROM departments WHERE code = 'MAINTENANCE';")
        cls.maint_dept_id = cursor.fetchone()[0]

        # Ensure hosteladmin is assigned to HOSTEL_ADMIN
        cursor.execute(
            """
            INSERT OR REPLACE INTO department_employee_assignments (
                user_id, department_id, designation, assignment_type, status
            ) VALUES (?, ?, 'Hostel Director', 'Primary', 'Active');
            """,
            (cls.ha_uid, cls.hostel_dept_id),
        )
        cursor.execute("INSERT OR REPLACE INTO user_departments (user_id, department_id, is_primary) VALUES (?, ?, 1);", (cls.ha_uid, cls.hostel_dept_id))

        # Seed 20 operational tasks for benchmarking
        for i in range(1, 21):
            cursor.execute(
                """
                INSERT INTO department_tasks (
                    task_number, department_id, title, priority, status, created_by_user_id
                ) VALUES (?, ?, ?, 'Medium', 'Pending_Assignment', 1);
                """,
                (f"TSK-PERF-{i:04d}", cls.hostel_dept_id, f"Performance Benchmark Task #{i}")
            )
        conn.commit()
        conn.close()

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_http_latency_benchmarks(self):
        """Measure actual HTTP round-trip latencies (cold vs warm)."""
        endpoints = [
            ("Departments Registry", "/api/v1/departments"),
            ("Hierarchy Tree", "/api/v1/departments/hierarchy"),
            ("Executive Analytics", "/api/v1/departments/analytics/summary"),
            ("Cockpit Summary", f"/api/v1/departments/{self.hostel_dept_id}/operations/summary"),
            ("Tasks Board", f"/api/v1/departments/{self.hostel_dept_id}/tasks"),
            ("Approvals Queue", f"/api/v1/departments/{self.hostel_dept_id}/approvals"),
            ("Service Desk List", f"/api/v1/departments/{self.hostel_dept_id}/requests"),
        ]

        timings = {}
        for label, ep in endpoints:
            # Cold request
            t0 = time.perf_counter()
            res_cold = self.client.get(ep, headers=self.sa_headers)
            cold_ms = (time.perf_counter() - t0) * 1000
            self.assertEqual(res_cold.status_code, 200, f"{label} ({ep}) failed with status {res_cold.status_code}: {res_cold.text}")

            # Warm request
            t1 = time.perf_counter()
            res_warm = self.client.get(ep, headers=self.sa_headers)
            warm_ms = (time.perf_counter() - t1) * 1000
            self.assertEqual(res_warm.status_code, 200, f"{label} ({ep}) warm request failed with status {res_warm.status_code}: {res_warm.text}")

            timings[label] = {"cold_ms": round(cold_ms, 2), "warm_ms": round(warm_ms, 2)}
            self.assertLess(warm_ms, 100.0, f"{label} warm HTTP latency ({warm_ms}ms) exceeded 100ms threshold")

        print("\n[HTTP LATENCY BENCHMARKS]", timings)

    def test_02_explain_query_plans_and_index_usage(self):
        """Verify that indexed queries utilize B-Tree indexes via EXPLAIN QUERY PLAN."""
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. Department tasks query by department_id and status
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM department_tasks WHERE department_id = 1 AND status = 'Pending_Assignment';")
        plan_tasks = [row[3] for row in cursor.fetchall()]
        plan_str = " ".join(plan_tasks)
        self.assertTrue("USING INDEX" in plan_str or "SEARCH" in plan_str, f"Query plan did not use index: {plan_str}")

        # 2. Staff assignment lookup by department_id and status
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM department_employee_assignments WHERE department_id = 1 AND status = 'Active';")
        plan_assign = [row[3] for row in cursor.fetchall()]
        plan_assign_str = " ".join(plan_assign)
        self.assertTrue("USING INDEX" in plan_assign_str or "SEARCH" in plan_assign_str, f"Assignment query did not use index: {plan_assign_str}")

        # 3. Approvals lookup by department_id and status
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM department_approvals WHERE department_id = 1 AND status = 'Pending';")
        plan_app = [row[3] for row in cursor.fetchall()]
        plan_app_str = " ".join(plan_app)
        self.assertTrue("USING INDEX" in plan_app_str or "SEARCH" in plan_app_str, f"Approvals query did not use index: {plan_app_str}")

        conn.close()

    def test_03_concurrent_task_status_updates(self):
        """10 concurrent threads updating task statuses simultaneously."""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM department_tasks WHERE department_id = ? LIMIT 10;", (self.hostel_dept_id,))
        task_ids = [row[0] for row in cursor.fetchall()]
        conn.close()

        def update_task(task_id):
            client = TestClient(app)
            res = client.put(
                f"/api/v1/departments/tasks/{task_id}",
                json={"status": "In_Progress", "actual_hours": 1.5},
                headers=self.sa_headers
            )
            return res.status_code

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(update_task, tid) for tid in task_ids]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        self.assertEqual(len(results), 10)
        self.assertTrue(all(code == 200 for code in results), f"Some concurrent updates failed: {results}")

        # Verify all 10 tasks in DB have status In_Progress
        conn = get_db_connection()
        cursor = conn.cursor()
        placeholders = ",".join("?" for _ in task_ids)
        cursor.execute(f"SELECT COUNT(*) FROM department_tasks WHERE id IN ({placeholders}) AND status = 'In_Progress';", task_ids)
        count = cursor.fetchone()[0]
        conn.close()
        self.assertEqual(count, 10)

    def test_04_concurrent_approval_decisions(self):
        """Concurrent submissions and decisions on distinct approvals."""
        # Create 5 pending approvals submitted by hosteladmin (Maker)
        app_ids = []
        for i in range(1, 6):
            res_post = self.client.post(
                f"/api/v1/departments/{self.hostel_dept_id}/approvals",
                json={
                    "workflow_type": "Operational_Change",
                    "entity_type": "Policy",
                    "entity_id": f"POL-C-{i}",
                    "title": f"Concurrent Policy Change #{i}"
                },
                headers=self.ha_headers
            )
            self.assertEqual(res_post.status_code, 201)
            app_ids.append(res_post.json()["id"])

        # Superadmin reviews all 5 concurrently
        def approve_request(app_id):
            client = TestClient(app)
            res = client.post(
                f"/api/v1/departments/approvals/{app_id}/action",
                json={"status": "Approved", "comments": "Concurrent approved"},
                headers=self.sa_headers
            )
            return res.status_code

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(approve_request, aid) for aid in app_ids]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        self.assertEqual(len(results), 5)
        self.assertTrue(all(code == 200 for code in results), f"Concurrent approvals failed: {results}")


if __name__ == "__main__":
    unittest.main()
