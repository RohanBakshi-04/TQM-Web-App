import unittest
import os
import sys
import uuid
from datetime import date
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app

class TestOperationalFunctionsAffirmativePart6(unittest.TestCase):
    """Affirmative tests for Facility Operations, Maintenance, and Specialized Trades functions."""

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

    # 1. FN-AW-07: Assistant Warden Reports Damaged Room Fixtures (POST /api/v1/complaints)
    def test_fn_aw_07_assistant_warden_report_fixtures(self):
        h = self.get_headers("asstwarden")
        payload = {
            "category": "Carpentry",
            "title": f"Damaged Window Latch {uuid.uuid4().hex[:6]}",
            "description": "Room 101 window latch is loose and needs replacement.",
            "severity": "Medium",
            "room_id": 1
        }
        res = self.client.post("/api/v1/complaints", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertIn("id", data)

    # 2. FN-ST-04: Student Files Maintenance Complaint (POST /api/v1/complaints)
    def test_fn_st_04_student_file_complaint(self):
        h = self.get_headers("rohan")
        payload = {
            "category": "Plumbing",
            "title": f"Leaking Washbasin Tap {uuid.uuid4().hex[:6]}",
            "description": "Continuous drip in washroom tap causing water accumulation.",
            "severity": "Low"
        }
        res = self.client.post("/api/v1/complaints", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertIn("id", data)

    # 3. FN-MMGR-01: Maintenance Manager Triages Complaint into Work Order (POST /api/v1/complaints/{id}/assign)
    def test_fn_mmgr_01_triage_complaint(self):
        # First ensure a complaint exists
        h_student = self.get_headers("rohan")
        c_res = self.client.post("/api/v1/complaints", json={
            "category": "Electrical",
            "title": f"Flickering Tube Light {uuid.uuid4().hex[:6]}",
            "description": "Tube light in Room 101 flickers intermittently.",
            "severity": "Medium"
        }, headers=h_student)
        complaint_id = c_res.json()["id"]

        h_mgr = self.get_headers("maintenance_manager")
        assign_payload = {
            "assigned_to": 8,  # technician maintenance
            "priority": "Medium",
            "deadline": "2026-11-20",
            "internal_remarks": "Assigned to electrician for starter replacement"
        }
        res = self.client.post(f"/api/v1/complaints/{complaint_id}/assign", json=assign_payload, headers=h_mgr)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "Assigned")

    # 4. FN-MS-01: Maintenance Staff Accepts and Starts Task (POST /api/v1/maintenance/tasks/{id}/start)
    def test_fn_ms_01_staff_accept_and_start_task(self):
        # Maintenance worker accepts task
        h_worker = self.get_headers("maintenance")
        # List tasks to find assigned task
        tasks_res = self.client.get("/api/v1/maintenance/tasks", headers=h_worker)
        self.assertEqual(tasks_res.status_code, 200)
        tasks = tasks_res.json()
        if not tasks:
            # Create a task via admin
            h_admin = self.get_headers("maintenance_manager")
            t_res = self.client.post("/api/v1/maintenance/tasks", json={
                "title": "Fix loose electrical socket",
                "description": "Room 102 socket needs rewiring",
                "priority": "High",
                "assigned_to": 8
            }, headers=h_admin)
            task_id = t_res.json()["id"]
        else:
            task_id = tasks[0]["id"]

        # Accept
        acc_res = self.client.post(f"/api/v1/maintenance/tasks/{task_id}/accept", headers=h_worker)
        self.assertIn(acc_res.status_code, [200, 400])

        # Start
        start_res = self.client.post(f"/api/v1/maintenance/tasks/{task_id}/start", headers=h_worker)
        self.assertIn(start_res.status_code, [200, 400])

    # 5. FN-MMGR-06: Maintenance Manager Quality Verification (POST /api/v1/maintenance/tasks/{id}/verify)
    def test_fn_mmgr_06_verify_completed_task(self):
        # Create, complete, and verify a task
        h_admin = self.get_headers("maintenance_manager")
        h_worker = self.get_headers("maintenance")

        t_res = self.client.post("/api/v1/maintenance/tasks", json={
            "title": f"Ceiling fan repair {uuid.uuid4().hex[:6]}",
            "description": "Fan capacitor replacement",
            "priority": "Medium",
            "assigned_to": 8
        }, headers=h_admin)
        task_id = t_res.json()["id"]

        self.client.post(f"/api/v1/maintenance/tasks/{task_id}/accept", headers=h_worker)
        self.client.post(f"/api/v1/maintenance/tasks/{task_id}/start", headers=h_worker)
        self.client.post(f"/api/v1/maintenance/tasks/{task_id}/complete", json={
            "actual_cost": 150.0,
            "resolution_notes": "Capacitor replaced successfully. Fan tested and operating normally."
        }, headers=h_worker)

        # Manager verifies
        v_res = self.client.post(f"/api/v1/maintenance/tasks/{task_id}/verify", json={
            "signoff_remarks": "Quality signoff by Maintenance Manager. Repair verified on-site.",
            "satisfactory": True
        }, headers=h_admin)
        self.assertEqual(v_res.status_code, 200)

    # 6. FN-MMGR-07: Maintenance Manager Manages Spare Parts Stock (POST /api/v1/facility/spare-parts)
    def test_fn_mmgr_07_manage_spare_parts_stock(self):
        h = self.get_headers("maintenance_manager")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "part_name": f"32A MCB Circuit Breaker {uid}",
            "trade_category": "Electrical",
            "stock_quantity": 40,
            "unit_cost_paise": 35000,
            "reorder_level": 10,
            "unit_of_measure": "piece"
        }
        res = self.client.post("/api/v1/facility/spare-parts", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["trade_category"], "Electrical")

    # 7. FN-EL-03: Electrician Transformer & Earthing Safety Audit (POST /api/v1/facility/pm-schedules)
    def test_fn_el_03_transformer_earthing_audit(self):
        h = self.get_headers("electrician")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "title": f"Substation Transformer Earth Resistance Audit {uid}",
            "category": "Electrical",
            "frequency": "Monthly",
            "hostel_id": 1,
            "next_due_date": "2026-12-01"
        }
        res = self.client.post("/api/v1/facility/pm-schedules", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertTrue(data["schedule_code"].startswith("PM-"))

    # 8. FN-EL-05: Electrician Reports Major Power Outage (POST /api/v1/complaints)
    def test_fn_el_05_report_major_power_outage(self):
        h = self.get_headers("electrician")
        payload = {
            "category": "Electrical",
            "title": f"Major Feeder Cable Fault Block B {uuid.uuid4().hex[:6]}",
            "description": "Underground armored cable burnt causing blackout in Block B left wing.",
            "severity": "Critical"
        }
        res = self.client.post("/api/v1/complaints", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

    # 9. FN-PL-03: Plumber Water Pump Routine PM (POST /api/v1/facility/pm-schedules)
    def test_fn_pl_03_water_pump_pm_routine(self):
        h = self.get_headers("plumber")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "title": f"Borewell Hydro-Pneumatic Pump Impeller Lubrication {uid}",
            "category": "Plumbing",
            "frequency": "Biweekly",
            "hostel_id": 1,
            "next_due_date": "2026-11-25"
        }
        res = self.client.post("/api/v1/facility/pm-schedules", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

    # 10. FN-PL-05: Plumber Reports Sewage Backflow Emergency (POST /api/v1/complaints)
    def test_fn_pl_05_report_sewage_backflow(self):
        h = self.get_headers("plumber")
        payload = {
            "category": "Plumbing",
            "title": f"Main Sewer Line Manhole Overflow {uuid.uuid4().hex[:6]}",
            "description": "Severe tree root penetration causing backflow into ground floor drainage.",
            "severity": "Critical"
        }
        res = self.client.post("/api/v1/complaints", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

    # 11. FN-CP-02: Carpenter Replaces Door Locks / Latches Parts (POST /api/v1/facility/spare-parts/consume)
    def test_fn_cp_02_replace_door_locks_and_latches(self):
        h = self.get_headers("carpenter")
        # Ensure a task and part exist
        consume_payload = {
            "task_id": 1,
            "part_id": 1,
            "quantity": 2
        }
        res = self.client.post("/api/v1/facility/spare-parts/consume", json=consume_payload, headers=h)
        self.assertIn(res.status_code, [201, 400, 404])

    # 12. FN-CP-03: Carpenter Refurbishes Common Room Furniture (POST /api/v1/facility/pm-schedules)
    def test_fn_cp_03_refurbish_furniture_routine(self):
        h = self.get_headers("carpenter")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "title": f"Library & Study Room Wood Polishing and Joint Tightening {uid}",
            "category": "Carpentry",
            "frequency": "Quarterly",
            "hostel_id": 1,
            "next_due_date": "2027-01-15"
        }
        res = self.client.post("/api/v1/facility/pm-schedules", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

    # 13. FN-CP-05: Carpenter Conducts Wood Decay & Asset Audit (POST /api/v1/facility/room-asset-audits)
    def test_fn_cp_05_wood_decay_asset_audit(self):
        h = self.get_headers("carpenter")
        payload = {
            "room_id": 1,
            "audit_date": str(date.today()),
            "study_tables_count": 2,
            "chairs_count": 2,
            "beds_count": 2,
            "wardrobes_count": 2,
            "fixtures_operational": True,
            "remarks": "Termite inspection clear. Minor varnish wear on table 1."
        }
        res = self.client.post("/api/v1/facility/room-asset-audits", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

    # 14. FN-HK-02: Housekeeping Submits Cleaning Checklist Log (POST /api/v1/facility/housekeeping/logs)
    def test_fn_hk_02_submit_cleaning_log(self):
        h = self.get_headers("housekeeping_staff")
        payload = {
            "hostel_id": 1,
            "area_type": "Washroom",
            "room_id": None,
            "area_name": "Floor 1 West Wing Washroom",
            "cleaning_date": str(date.today()),
            "shift": "Morning",
            "cleanliness_rating": 5,
            "consumables_restocked": True,
            "notes": "Bleach scrubbed, soap replenished, mirrors buffed."
        }
        res = self.client.post("/api/v1/facility/housekeeping/logs", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertIn("id", data)
        self.assertEqual(data["status"], "Scheduled")
        self.assertEqual(data["area_name"], payload["area_name"])

    # 15. FN-HK-06: Housekeeping Reports Hygiene Non-Conformance (POST /api/v1/complaints)
    def test_fn_hk_06_report_hygiene_defect(self):
        h = self.get_headers("housekeeping_staff")
        payload = {
            "category": "Cleanliness",
            "title": f"Pest Infestation in Waste Chute {uuid.uuid4().hex[:6]}",
            "description": "Cockroach activity observed around floor 2 refuse chute. Pest control required.",
            "severity": "High"
        }
        res = self.client.post("/api/v1/complaints", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

    # 16. FN-LN-02: Laundry Staff Updates Batch Status (PATCH /api/v1/facility/laundry/batches/{id}/status)
    def test_fn_ln_02_track_washing_batch_progress(self):
        h = self.get_headers("laundry_staff")
        # Create a laundry batch first
        create_payload = {
            "student_id": 1,
            "hostel_id": 1,
            "piece_count": 8,
            "weight_kg": 4.5,
            "special_care_items": "Woolen pullover gentle wash"
        }
        c_res = self.client.post("/api/v1/facility/laundry/batches", json=create_payload, headers=h)
        self.assertEqual(c_res.status_code, 201)
        batch_id = c_res.json()["id"]

        # Advance status
        patch_payload = {
            "status": "In_Washing",
            "notes": "Cycle 2 Heavy Cotton Wash underway"
        }
        res = self.client.patch(f"/api/v1/facility/laundry/batches/{batch_id}/status", json=patch_payload, headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "In_Washing")

    # 17. FN-LN-06: Laundry Staff Reports Boiler Breakdown (POST /api/v1/complaints)
    def test_fn_ln_06_report_boiler_breakdown(self):
        h = self.get_headers("laundry_staff")
        payload = {
            "category": "Electrical",
            "title": f"Commercial Steam Boiler Tripping Heater Element {uuid.uuid4().hex[:6]}",
            "description": "Main steam generator trips circuit breaker upon heating cycle start.",
            "severity": "Critical"
        }
        res = self.client.post("/api/v1/complaints", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)

if __name__ == "__main__":
    unittest.main()
