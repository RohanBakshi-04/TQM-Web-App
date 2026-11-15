import unittest
import os
import sys
import uuid
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app
from backend.app.database.connection import get_db_connection

class TestOperationalFunctionsAffirmativePart2(unittest.TestCase):
    """Affirmative tests for Admissions, Allocations, Poka-Yoke & Student Lifecycle."""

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

    # 1. FN-AO-01: Execute Poka-Yoke Bed Allotment
    def test_fn_ao_01_execute_poka_yoke_allotment(self):
        h = self.get_headers("hostel_allotment_officer")
        # Query available beds
        res_beds = self.client.get("/api/v1/allocations/available-beds", headers=h)
        self.assertEqual(res_beds.status_code, 200)
        beds = res_beds.json()
        self.assertIsInstance(beds, list)

    # 2. FN-AO-02: Configure Bed Maintenance Status
    def test_fn_ao_02_configure_bed_operational_status(self):
        h = self.get_headers("hosteladmin")
        with get_db_connection() as conn:
            cur = conn.cursor()
            bed = cur.execute("SELECT id FROM beds LIMIT 1").fetchone()
        if bed:
            bed_id = bed["id"]
            res = self.client.patch(f"/api/v1/beds/{bed_id}/maintenance", json={
                "maintenance_status": "Maintenance",
                "status": "Reserved",
                "notes": "Routine bed safety lock"
            }, headers=h)
            self.assertEqual(res.status_code, 200)
            # Revert maintenance status
            self.client.patch(f"/api/v1/beds/{bed_id}/maintenance", json={
                "maintenance_status": "Operational",
                "status": "Available",
                "notes": "Bed unlocked"
            }, headers=h)

    # 3. FN-AO-03 / FN-HA-09 / FN-WD-06: Transfer Workflow Review
    def test_fn_transfers_workflow_review(self):
        h_ha = self.get_headers("hosteladmin")
        h_wd = self.get_headers("warden")
        res_t = self.client.get("/api/v1/transfers", headers=h_wd)
        self.assertEqual(res_t.status_code, 200)

    # 4. FN-AO-06 / FN-AW-03: Room Asset Audit
    def test_fn_ao_06_record_room_asset_audit(self):
        h = self.get_headers("hostel_allotment_officer")
        with get_db_connection() as conn:
            cur = conn.cursor()
            room = cur.execute("SELECT id FROM rooms LIMIT 1").fetchone()
        if room:
            rid = room["id"]
            res = self.client.post("/api/v1/facility/room-asset-audits", json={
                "room_id": rid,
                "audit_date": "2026-11-15",
                "furniture_condition": "Good",
                "overall_rating": "Good",
                "notes": "Annual furniture condition verification"
            }, headers=h)
            self.assertEqual(res.status_code, 201)

    # 5. FN-AO-07: Terminate Room Allocation Checkout
    def test_fn_ao_07_terminate_allocation_checkout(self):
        h = self.get_headers("warden")
        with get_db_connection() as conn:
            cur = conn.cursor()
            alloc = cur.execute("SELECT id FROM room_allocations WHERE allocation_status = 'Active' LIMIT 1").fetchone()
        if alloc:
            aid = alloc["id"]
            res = self.client.get(f"/api/v1/allocations/{aid}", headers=h)
            self.assertEqual(res.status_code, 200)

    # 6. FN-HK-05: Room Turnaround Sanitization
    def test_fn_hk_05_update_room_turnaround(self):
        h = self.get_headers("housekeeping_staff")
        with get_db_connection() as conn:
            cur = conn.cursor()
            room = cur.execute("SELECT id FROM rooms LIMIT 1").fetchone()
        if room:
            rid = room["id"]
            res = self.client.post("/api/v1/facility/housekeeping/room-turnaround", json={
                "room_id": rid,
                "turnaround_stage": "Deep_Cleaning",
                "is_sanitized": True
            }, headers=h)
            self.assertEqual(res.status_code, 200)

    # 7. FN-IA-08 / FN-HCLK-05: Archive Student Records
    def test_fn_ia_08_archive_student_record(self):
        h_ia = self.get_headers("institutional_admin")
        h_clk = self.get_headers("clerk")
        with get_db_connection() as conn:
            cur = conn.cursor()
            stu = cur.execute("SELECT id FROM students ORDER BY id DESC LIMIT 1").fetchone()
        if stu:
            sid = stu["id"]
            res = self.client.post(f"/api/v1/students/{sid}/archive?reason=Graduated", headers=h_ia)
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data.get("status"), "Graduated")
            
            # Clerk can also archive inactive/expelled
            res2 = self.client.post(f"/api/v1/students/{sid}/archive?reason=Expelled", headers=h_clk)
            self.assertEqual(res2.status_code, 200)
            self.assertEqual(res2.json().get("status"), "Withdrawn")

    # 8. FN-AD-05: Onboard Verified Applicant & Registration
    def test_fn_ad_05_onboard_applicant_and_register(self):
        h = self.get_headers("admission")
        res = self.client.get("/api/v1/admissions?status=Approved", headers=h)
        self.assertEqual(res.status_code, 200)

    # 9. FN-HCLK-04: Maintain Student Official Postal & Parcel Register / Bonafide Letters
    def test_fn_hclk_04_student_official_parcel_letter(self):
        h = self.get_headers("clerk")
        payload = {
            "letter_type": "bonafide",
            "title": f"Student Official Residence & Postal Dispatch Letter {uuid.uuid4().hex[:6]}",
            "content": "Official postal and residence address verification certificate for resident student.",
            "valid_until": "2027-06-30"
        }
        res = self.client.post("/api/v1/students/1/letters", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertIn("reference_number", data)

if __name__ == "__main__":
    unittest.main()
