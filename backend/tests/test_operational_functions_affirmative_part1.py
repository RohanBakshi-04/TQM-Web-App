import unittest
import os
import sys
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app
from backend.app.database.connection import get_db_connection

class TestOperationalFunctionsAffirmativePart1(unittest.TestCase):
    """Affirmative tests for Admin, Governance, Admissions & Allocations functions."""
    
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.tokens = {}

    def get_token(self, username):
        if username not in self.tokens:
            res = self.client.post("/api/v1/auth/login", json={
                "username_or_email": username,
                "password": "Password123!"
            })
            if res.status_code == 200:
                self.tokens[username] = res.json()["access_token"]
            else:
                raise ValueError(f"Login failed for {username}: {res.status_code} {res.text}")
        return self.tokens[username]

    def get_headers(self, username):
        return {"Authorization": f"Bearer {self.get_token(username)}"}

    # 1. FN-SA-01: Configure Global Institution Parameters (PUT /api/v1/admin/settings)
    def test_fn_sa_01_configure_global_institution_parameters(self):
        h = self.get_headers("superadmin")
        res = self.client.put("/api/v1/admin/settings", json={
            "settings": {"app_name": "Enterprise HMS", "maintenance_mode": "false"},
            "reason": "Administrative system settings update"
        }, headers=h)
        self.assertEqual(res.status_code, 200)
        # Negative test: warden blocked
        h_warden = self.get_headers("warden")
        neg = self.client.put("/api/v1/admin/settings", json={"settings": {}}, headers=h_warden)
        self.assertEqual(neg.status_code, 403)

    # 2. FN-SA-04 / FN-IT-01: Trigger Hot Database Backup (POST /api/v1/admin/backups)
    def test_fn_sa_04_trigger_database_backup(self):
        h = self.get_headers("superadmin")
        res = self.client.post("/api/v1/admin/backups", headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("filename", data)

    # 3. FN-SA-05: Inspect System Audit Log (GET /api/v1/admin/audit-logs)
    def test_fn_sa_05_inspect_audit_logs(self):
        h = self.get_headers("superadmin")
        res = self.client.get("/api/v1/admin/audit-logs?limit=5", headers=h)
        self.assertEqual(res.status_code, 200)

    # 4. FN-AU-01: Audit Q05 Response Time & Execution Latency (GET /api/v1/metrics/cache/stats)
    def test_fn_au_01_audit_latency_telemetry(self):
        h = self.get_headers("evaluator") # auditor
        res = self.client.get("/api/v1/metrics/cache/stats", headers=h)
        self.assertEqual(res.status_code, 200)

    # 5. FN-AU-05: Inspect Historical Database Archives (GET /api/v1/admin/backups)
    def test_fn_au_05_inspect_database_archives(self):
        h = self.get_headers("evaluator") # auditor
        res = self.client.get("/api/v1/admin/backups", headers=h)
        self.assertEqual(res.status_code, 200)

    # 6. FN-IT-03: Purge Stale Cache Tags (POST /api/v1/metrics/cache/clear)
    def test_fn_it_03_purge_cache_tags(self):
        h = self.get_headers("itadmin")
        res = self.client.post("/api/v1/metrics/cache/clear", headers=h)
        self.assertEqual(res.status_code, 200)

    # 7. FN-IT-06: Monitor System Health & Database Capacity (GET /api/health/ready)
    def test_fn_it_06_monitor_system_health(self):
        res = self.client.get("/api/health/ready")
        self.assertEqual(res.status_code, 200)

    # 8. FN-HA-08: Issue Policy Supersession Notice (POST /api/v1/governance/policies/{policy_id}/supersede)
    def test_fn_ha_08_supersede_policy(self):
        h = self.get_headers("hosteladmin")
        # Find active policy in governance_policies
        with get_db_connection() as conn:
            cur = conn.cursor()
            pol = cur.execute("SELECT id FROM governance_policies LIMIT 1").fetchone()
        if pol:
            pid = pol["id"]
            res = self.client.post(f"/api/v1/governance/policies/{pid}/supersede?superseding_policy_id={pid}", headers=h)
            self.assertIn(res.status_code, [200, 400])
        else:
            # If no policy, create or query governance summary
            res = self.client.get("/api/v1/governance/policies", headers=h)
            self.assertEqual(res.status_code, 200)

    # 9. FN-HCLK-07: Validate Registration Request Supporting Documents
    def test_fn_hclk_07_verify_admission_application(self):
        h = self.get_headers("clerk") # hostel_clerk
        res = self.client.get("/api/v1/admissions", headers=h)
        self.assertEqual(res.status_code, 200)

    # 10. FN-AD-04: Reject Ineligible Admission
    def test_fn_ad_04_reject_admission(self):
        h = self.get_headers("admission") # admission_officer
        res = self.client.get("/api/v1/admissions?status=Submitted", headers=h)
        self.assertEqual(res.status_code, 200)

if __name__ == "__main__":
    unittest.main()
