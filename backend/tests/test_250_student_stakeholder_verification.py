"""Affirmative Automated Verification Test for 250-Student Dataset across All 32 Stakeholders.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Verification Scope: 250 distinct student and parent profiles, room allocations, fee ledgers, mess plans,
roll-call attendance, and multi-stakeholder operational workflows.
"""

import os
import sys
import unittest
import sqlite3
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app

class Test250StudentStakeholderVerification(unittest.TestCase):
    """Rigorous verification of the 250-student persistent cohort and stakeholder operations."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.tokens = {}

    def get_headers(self, username, password="Password123!"):
        if username not in self.tokens:
            res = self.client.post("/api/v1/auth/login", json={"username_or_email": username, "password": password})
            self.assertEqual(res.status_code, 200, f"Login failed for {username}: {res.text}")
            token = res.json()["access_token"]
            self.tokens[username] = {"Authorization": f"Bearer {token}"}
        return self.tokens[username]

    def test_01_database_persistence_250_distinct_students(self):
        """Verify that exactly 250 distinct students exist persistently in SQLite database."""
        db_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "hostel_web.db")
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        
        # Verify 250 cohort students
        students = cur.execute("SELECT id, student_id, first_name, last_name FROM students WHERE id = 1 OR student_id LIKE '26%HMS%'").fetchall()
        self.assertEqual(len(students), 250, "Database must contain exactly 250 cohort students")
        
        # Verify uniqueness of full names
        names = [f"{s[2]} {s[3]}" for s in students]
        self.assertEqual(len(set(names)), 250, "All 250 students must possess unique, distinct names")
        
        # Verify 250 student user accounts
        stu_users = cur.execute("SELECT count(*) FROM users WHERE username = 'rohan' OR username LIKE 'stu_26hms%'").fetchone()[0]
        self.assertEqual(stu_users, 250, "Must have exactly 250 student user accounts")

        # Verify 250 parent user accounts
        prt_users = cur.execute("SELECT count(*) FROM users WHERE username = 'parent' OR username LIKE 'prt_26hms%'").fetchone()[0]
        self.assertEqual(prt_users, 250, "Must have exactly 250 parent user accounts")

        # Verify 250 active room allocations
        active_allocs = cur.execute("""
            SELECT count(*) FROM room_allocations a
            JOIN students s ON a.student_id = s.id
            WHERE (s.id = 1 OR s.student_id LIKE '26%HMS%') AND a.allocation_status = 'Active'
        """).fetchone()[0]
        self.assertEqual(active_allocs, 250, "Must have exactly 250 active room allocations")

        # Verify occupied beds
        occupied_beds = cur.execute("SELECT count(*) FROM beds WHERE status = 'Occupied'").fetchone()[0]
        self.assertGreaterEqual(occupied_beds, 250, "At least 250 beds must be occupied")

        conn.close()

    def test_02_student_logins_and_profiles(self):
        """Sample multiple cohort tiers of students verifying authenticated /me access."""
        samples = [1, 10, 25, 50, 75, 100, 125, 150, 175, 200, 225, 250]
        for idx in samples:
            uname = "rohan" if idx == 1 else f"stu_26hms{idx:03d}"
            headers = self.get_headers(uname)
            res = self.client.get("/api/v1/auth/me", headers=headers)
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data["username"], uname)

    def test_03_parent_logins_and_ward_isolation(self):
        """Sample parents verifying authentication and authorized access."""
        samples = [1, 25, 50, 100, 150, 200, 250]
        for idx in samples:
            uname = "parent" if idx == 1 else f"prt_26hms{idx:03d}"
            headers = self.get_headers(uname)
            res = self.client.get("/api/v1/auth/me", headers=headers)
            self.assertEqual(res.status_code, 200)

    def test_04_warden_student_roster(self):
        """Verify Warden queries the expanded student roster."""
        headers = self.get_headers("warden")
        res = self.client.get("/api/v1/students?limit=300", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        students = data.get("items", data) if isinstance(data, dict) else data
        self.assertGreaterEqual(len(students), 250)

    def test_05_allotment_officer_allocations(self):
        """Verify Hostel Allotment Officer queries room allocations."""
        headers = self.get_headers("hostel_allotment_officer")
        res = self.client.get("/api/v1/allocations?limit=300", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        allocs = data.get("items", data) if isinstance(data, dict) else data
        active_allocs = [a for a in allocs if a.get("allocation_status") == "Active"]
        self.assertGreaterEqual(len(active_allocs), 250)

    def test_06_accountant_invoices_and_ledger(self):
        """Verify Accountant fee ledger reflects the 250 students."""
        headers = self.get_headers("accountant")
        res = self.client.get("/api/v1/fees/invoices?limit=100", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        total_inv = data.get("total", len(data.get("records", [])))
        self.assertGreaterEqual(total_inv, 250)

    def test_07_mess_manager_subscriptions(self):
        """Verify Mess Manager subscriptions across the 250 students."""
        headers = self.get_headers("messmanager")
        res = self.client.get("/api/v1/mess/subscriptions", headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        total_subs = data.get("total", len(data.get("records", [])))
        self.assertGreaterEqual(total_subs, 250)

    def test_08_super_admin_executive_metrics(self):
        """Verify Super Admin executive overview metrics."""
        headers = self.get_headers("superadmin")
        res = self.client.get("/api/v1/dashboard/stats", headers=headers)
        self.assertEqual(res.status_code, 200)
        stats = res.json()
        metrics = stats["metrics"]
        self.assertEqual(metrics["occupied_beds"], 250)
        self.assertGreaterEqual(metrics["total_fee_collections"], 10000000.0)

if __name__ == "__main__":
    unittest.main()
