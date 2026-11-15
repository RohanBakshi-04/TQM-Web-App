import unittest
import os
import sys
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app
from backend.app.database.connection import get_db_connection

class TestOperationalFunctionsAffirmativePart3(unittest.TestCase):
    """Affirmative tests for Attendance, Leave, Visitors, Security & Emergency Operations."""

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

    # 1. FN-WD-05: Night Curfew Roll Call Inspection
    def test_fn_wd_05_curfew_roll_call_marking(self):
        h = self.get_headers("warden")
        res = self.client.get("/api/v1/attendance/students-for-marking?date=2026-11-15&hostel_id=1", headers=h)
        self.assertEqual(res.status_code, 200)

    # 2. FN-WD-09: Broadcast Urgent Block Advisory Announcement
    def test_fn_wd_09_broadcast_announcement(self):
        h = self.get_headers("warden")
        res = self.client.post("/api/v1/announcements", json={
            "title": "Block Advisory: Water Pipe Maintenance Notice",
            "content": "Water supply maintenance scheduled between 2 PM and 4 PM.",
            "target_role": "all",
            "priority": "high",
            "expires_at": "2026-11-20T18:00:00"
        }, headers=h)
        self.assertEqual(res.status_code, 201)

    # 3. FN-PG-02: Parent Digital Consent for Overnight Leave
    def test_fn_pg_02_parent_leave_consent(self):
        h = self.get_headers("parent")
        res = self.client.get("/api/v1/leave", headers=h)
        self.assertEqual(res.status_code, 200)

    # 4. FN-AW-08: Screen Visitor Entry Credentials at Wing Portal
    def test_fn_aw_08_screen_visitor_entry(self):
        h = self.get_headers("asstwarden")
        res = self.client.get("/api/v1/visitors", headers=h)
        self.assertEqual(res.status_code, 200)

    # 5. FN-SS-01: Security Guard Gate Roster & Entries
    def test_fn_ss_01_security_gate_entries(self):
        h = self.get_headers("secsupervisor")
        res = self.client.get("/api/v1/security/gate-entries", headers=h)
        self.assertEqual(res.status_code, 200)

    # 6. FN-SS-04: Automated Night Patrol Route Checks
    def test_fn_ss_04_review_night_patrol_checks(self):
        h = self.get_headers("secsupervisor")
        res = self.client.get("/api/v1/security/patrols", headers=h)
        self.assertEqual(res.status_code, 200)

    # 7. FN-SG-02: Scan and Verify Student Outpass
    def test_fn_sg_02_verify_student_outpass(self):
        h = self.get_headers("security")
        res = self.client.get("/api/v1/outpasses", headers=h)
        self.assertEqual(res.status_code, 200)

    # 8. FN-CO-01 / FN-CO-04: CCTV Surveillance & Video Retention
    def test_fn_co_01_cctv_surveillance_and_incidents(self):
        h = self.get_headers("cctv_operator")
        res = self.client.get("/api/v1/security/incidents", headers=h)
        self.assertEqual(res.status_code, 200)

    # 9. FN-CO-02: Tag Surveillance Footage to Active Incident
    def test_fn_co_02_action_security_incident(self):
        h = self.get_headers("cctv_operator")
        with get_db_connection() as conn:
            cur = conn.cursor()
            inc = cur.execute("SELECT id FROM security_incidents LIMIT 1").fetchone()
        if inc:
            iid = inc["id"]
            res = self.client.post(f"/api/v1/security/incidents/{iid}/action", json={
                "action": "Investigating",
                "resolution_notes": "Surveillance footage tagged and preserved."
            }, headers=h)
            self.assertEqual(res.status_code, 200)

    # 10. FN-CO-05: Acknowledge Emergency SOS
    def test_fn_co_05_acknowledge_emergency_sos(self):
        h = self.get_headers("cctv_operator")
        res = self.client.get("/api/v1/security/emergency/sos", headers=h)
        self.assertEqual(res.status_code, 200)

if __name__ == "__main__":
    unittest.main()
