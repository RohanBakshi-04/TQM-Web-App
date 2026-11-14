import os
import shutil
import tempfile
import unittest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.migrations import run_migrations
from backend.app.database.seeder import seed_database
from backend.app.main import app
from backend.app.services.auth_service import hash_password, create_access_token


class TestM42FacilityOperationsAndSports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m42_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m42_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        from backend.app.database.init_db import initialize_database
        conn = get_db_connection()
        initialize_database(conn)
        conn.close()

        cls.client = TestClient(app)

        # Create test users:
        # User 101: Maintenance Specialist (Technician)
        # User 102: Housekeeping Cleaner
        # User 103: Housekeeping Supervisor
        # User 104: Student Resident
        # User 105: Transport Driver / Supervisor
        with get_db_connection() as conn:
            cur = conn.cursor()
            pw = hash_password("Password@123")
            cur.execute("""
                INSERT OR IGNORE INTO users (id, username, email, password_hash, salt, first_name, last_name, is_active, token_version, account_status)
                VALUES (101, 'tech_bob', 'bob@test.com', ?, 'salt101', 'Bob', 'Technician', 1, 1, 'Active'),
                       (102, 'cleaner_raj', 'raj@test.com', ?, 'salt102', 'Raj', 'Cleaner', 1, 1, 'Active'),
                       (103, 'supervisor_sita', 'sita@test.com', ?, 'salt103', 'Sita', 'Supervisor', 1, 1, 'Active'),
                       (104, 'student_kavya', 'kavya@test.com', ?, 'salt104', 'Kavya', 'Student', 1, 1, 'Active'),
                       (105, 'transport_mohan', 'mohan@test.com', ?, 'salt105', 'Mohan', 'Transport', 1, 1, 'Active');
            """, (pw, pw, pw, pw, pw))

            # Student record for user 104
            cur.execute("""
                INSERT OR IGNORE INTO students (
                    id, user_id, student_id, first_name, last_name, email,
                    phone, gender, branch, academic_year, admission_date, status
                ) VALUES (
                    104, 104, 'STU-M42-01', 'Kavya', 'Student', 'kavya@test.com',
                    '9876543210', 'Female', 'Computer Science', '2026', '2026-08-01', 'Active'
                );
            """)

            # Ensure a maintenance task exists
            cur.execute("""
                INSERT INTO maintenance_tasks (id, task_code, category, title, description, priority, status)
                VALUES (201, 'TASK-M42-01', 'Electrical', 'Ceiling Fan Broken', 'Bearing noisy', 'Medium', 'In_Progress')
                ON CONFLICT(id) DO NOTHING;
            """)
            conn.commit()

        cls.tech_token = create_access_token({"sub": "tech_bob", "user_id": 101, "token_version": 1})
        cls.cleaner_token = create_access_token({"sub": "cleaner_raj", "user_id": 102, "token_version": 1})
        cls.supervisor_token = create_access_token({"sub": "supervisor_sita", "user_id": 103, "token_version": 1})
        cls.student_token = create_access_token({"sub": "student_kavya", "user_id": 104, "token_version": 1})
        cls.transport_token = create_access_token({"sub": "transport_mohan", "user_id": 105, "token_version": 1})

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_preventive_maintenance_schedules(self):
        # 1. Create PM Schedule
        payload = {
            "title": "Quarterly Transformer & DG Set Inspection",
            "category": "Electrical",
            "frequency": "Quarterly",
            "hostel_id": 1,
            "next_due_date": "2026-12-01",
            "assigned_specialist_id": 101
        }
        resp = self.client.post(
            "/api/v1/facility/pm-schedules",
            json=payload,
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["schedule_code"].startswith("PM-"))
        sched_id = data["id"]

        # 2. Update PM schedule
        update_payload = {
            "last_run_date": "2026-11-14",
            "next_due_date": "2027-02-14",
            "status": "Active"
        }
        resp_up = self.client.put(
            f"/api/v1/facility/pm-schedules/{sched_id}",
            json=update_payload,
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp_up.status_code, 200)
        self.assertEqual(resp_up.json()["next_due_date"], "2027-02-14")

        # 3. List schedules
        resp_list = self.client.get(
            "/api/v1/facility/pm-schedules?category=Electrical",
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp_list.status_code, 200)
        self.assertGreaterEqual(len(resp_list.json()), 1)

    def test_02_room_asset_audits(self):
        payload = {
            "room_id": 1,
            "audit_date": "2026-11-14",
            "fan_condition": "Good",
            "lights_condition": "Good",
            "switches_condition": "Faulty",
            "furniture_condition": "Minor_Wear",
            "plumbing_condition": "Good",
            "overall_rating": "Requires_Maintenance",
            "repair_job_created": True,
            "notes": "Switchboard socket 2 loose"
        }
        resp = self.client.post(
            "/api/v1/facility/room-asset-audits",
            json=payload,
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["audit_code"].startswith("RAA-"))
        self.assertEqual(data["overall_rating"], "Requires_Maintenance")

        # List audits
        resp_list = self.client.get(
            "/api/v1/facility/room-asset-audits?room_id=1",
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp_list.status_code, 200)
        self.assertGreaterEqual(len(resp_list.json()), 1)

    def test_03_spare_parts_inventory_and_consumption(self):
        # 1. Add spare part
        part_payload = {
            "part_name": "LED Tube Light 20W",
            "trade_category": "Electrical",
            "stock_quantity": 25,
            "unit_cost_paise": 25000,  # Rs. 250
            "reorder_level": 5,
            "unit_of_measure": "Pieces"
        }
        resp = self.client.post(
            "/api/v1/facility/spare-parts",
            json=part_payload,
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        part = resp.json()
        part_id = part["id"]
        self.assertEqual(part["stock_quantity"], 25)

        # 2. Consume spare part in maintenance task 201
        consume_payload = {
            "task_id": 201,
            "part_id": part_id,
            "quantity": 2
        }
        resp_c = self.client.post(
            "/api/v1/facility/spare-parts/consume",
            json=consume_payload,
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        self.assertEqual(resp_c.status_code, 201)
        consumed = resp_c.json()
        self.assertEqual(consumed["total_cost_paise"], 50000)

        # 3. Verify stock decremented
        resp_parts = self.client.get(
            "/api/v1/facility/spare-parts?trade_category=Electrical",
            headers={"Authorization": f"Bearer {self.tech_token}"}
        )
        parts_list = resp_parts.json()
        p = [x for x in parts_list if x["id"] == part_id][0]
        self.assertEqual(p["stock_quantity"], 23)

    def test_04_housekeeping_logs_and_sod_inspection(self):
        # 1. Cleaner Raj creates cleaning log
        hk_payload = {
            "hostel_id": 1,
            "area_type": "Student_Room",
            "room_id": 1,
            "area_name": "Room 101 Deep Clean",
            "assigned_cleaner_id": 102,
            "cleaning_date": "2026-11-14",
            "cleaning_shift": "Morning"
        }
        resp = self.client.post(
            "/api/v1/facility/housekeeping/logs",
            json=hk_payload,
            headers={"Authorization": f"Bearer {self.cleaner_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        hk_log = resp.json()
        log_id = hk_log["id"]
        self.assertEqual(hk_log["status"], "Scheduled")

        # 2. Cleaner Raj attempts to self-inspect (SoD violation SOD_HOUSEKEEPING_SELF_INSPECTION)
        inspect_payload = {
            "cleanliness_rating": 5,
            "status": "Inspected",
            "inspection_notes": "Self approved"
        }
        resp_self = self.client.post(
            f"/api/v1/facility/housekeeping/logs/{log_id}/inspect",
            json=inspect_payload,
            headers={"Authorization": f"Bearer {self.cleaner_token}"}
        )
        self.assertEqual(resp_self.status_code, 403)
        self.assertIn("SOD_HOUSEKEEPING_SELF_INSPECTION", resp_self.json()["detail"])

        # 3. Supervisor Sita inspects and rates cleanliness (Success)
        resp_sup = self.client.post(
            f"/api/v1/facility/housekeeping/logs/{log_id}/inspect",
            json=inspect_payload,
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp_sup.status_code, 200)
        self.assertEqual(resp_sup.json()["status"], "Inspected")
        self.assertEqual(resp_sup.json()["cleanliness_rating"], 5)

    def test_05_room_turnaround_workflow(self):
        turnaround_payload = {
            "room_id": 1,
            "turnaround_stage": "Ready_For_Allocation",
            "is_sanitized": True,
            "readiness_date": "2026-11-14"
        }
        resp = self.client.post(
            "/api/v1/facility/housekeeping/room-turnaround",
            json=turnaround_payload,
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["turnaround_stage"], "Ready_For_Allocation")
        self.assertEqual(data["is_sanitized"], 1)

    def test_06_laundry_batches_and_linen_inventory(self):
        # 1. Intake laundry batch for Student Kavya
        batch_payload = {
            "student_id": 104,
            "hostel_id": 1,
            "piece_count": 8,
            "weight_kg": 4.5,
            "special_care_items": "Woolen pullover wash delicate"
        }
        resp = self.client.post(
            "/api/v1/facility/laundry/batches",
            json=batch_payload,
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        batch = resp.json()
        batch_id = batch["id"]
        self.assertEqual(batch["status"], "Received")

        # 2. Update to Delivered
        resp_up = self.client.patch(
            f"/api/v1/facility/laundry/batches/{batch_id}/status",
            json={"status": "Delivered"},
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp_up.status_code, 200)
        self.assertEqual(resp_up.json()["status"], "Delivered")
        self.assertIsNotNone(resp_up.json()["delivered_at"])

        # 3. Upsert linen inventory
        linen_payload = {
            "hostel_id": 1,
            "linen_type": "Bedsheet",
            "total_stock": 200,
            "issued_to_students": 150,
            "in_laundry": 30,
            "condemned_damaged": 5
        }
        resp_linen = self.client.post(
            "/api/v1/facility/laundry/linen-inventory",
            json=linen_payload,
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp_linen.status_code, 200)
        self.assertEqual(resp_linen.json()["total_stock"], 200)

    def test_07_campus_transport_fleet_and_requisitions(self):
        # 1. Register vehicle
        veh_payload = {
            "vehicle_number": "UP-32-HMS-1001",
            "vehicle_model": "Tata Starbus EV",
            "vehicle_type": "Electric_Shuttle",
            "seating_capacity": 32,
            "fuel_type": "Electric",
            "assigned_driver_id": 105,
            "fitness_expiry_date": "2028-05-01",
            "insurance_expiry_date": "2027-05-01"
        }
        resp_v = self.client.post(
            "/api/v1/facility/transport/vehicles",
            json=veh_payload,
            headers={"Authorization": f"Bearer {self.transport_token}"}
        )
        self.assertEqual(resp_v.status_code, 201)
        veh = resp_v.json()
        veh_id = veh["id"]

        # 2. Create shuttle route
        route_payload = {
            "route_name": "Hostel Ring to Main Academic Quad",
            "origin": "Ganga & Yamuna Hostels",
            "destination": "Academic Quad",
            "scheduled_departure": "08:15",
            "frequency": "Hourly",
            "assigned_vehicle_id": veh_id
        }
        resp_r = self.client.post(
            "/api/v1/facility/transport/routes",
            json=route_payload,
            headers={"Authorization": f"Bearer {self.transport_token}"}
        )
        self.assertEqual(resp_r.status_code, 201)
        self.assertEqual(resp_r.json()["frequency"], "Hourly")

        # 3. Transport requisition by student
        req_payload = {
            "purpose_or_event": "Inter-Collegiate Robotics Contest",
            "destination": "State Technology University",
            "travel_date": "2026-11-20",
            "departure_time": "07:00",
            "estimated_return_time": "20:00",
            "passenger_count": 12,
            "assigned_vehicle_id": veh_id
        }
        resp_req = self.client.post(
            "/api/v1/facility/transport/requisitions",
            json=req_payload,
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(resp_req.status_code, 201)
        req_id = resp_req.json()["id"]

        # 4. Student attempts to approve own requisition (SoD violation)
        action_payload = {
            "status": "Approved",
            "assigned_vehicle_id": veh_id,
            "approval_remarks": "Self approved"
        }
        resp_self_app = self.client.post(
            f"/api/v1/facility/transport/requisitions/{req_id}/action",
            json=action_payload,
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(resp_self_app.status_code, 403)
        self.assertIn("Requester cannot approve their own transport booking", resp_self_app.json()["detail"])

        # 5. Transport supervisor approves requisition
        resp_app = self.client.post(
            f"/api/v1/facility/transport/requisitions/{req_id}/action",
            json=action_payload,
            headers={"Authorization": f"Bearer {self.transport_token}"}
        )
        self.assertEqual(resp_app.status_code, 200)
        self.assertEqual(resp_app.json()["status"], "Approved")

    def test_08_sports_equipment_and_issuance(self):
        # 1. Add sports equipment
        eq_payload = {
            "name": "Yonex Carbonex Badminton Racquet",
            "sport_category": "Badminton",
            "total_quantity": 10,
            "available_quantity": 10,
            "condition_status": "Good"
        }
        resp = self.client.post(
            "/api/v1/facility/sports/equipment",
            json=eq_payload,
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        eq = resp.json()
        eq_id = eq["id"]

        # 2. Issue to student Kavya
        issue_payload = {
            "equipment_id": eq_id,
            "student_id": 104,
            "quantity": 2,
            "expected_return_at": "2026-11-14T20:00:00"
        }
        resp_i = self.client.post(
            "/api/v1/facility/sports/issuances",
            json=issue_payload,
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp_i.status_code, 201)
        issuance = resp_i.json()
        issuance_id = issuance["id"]
        self.assertEqual(issuance["status"], "Issued")

        # 3. Student attempts to self-return with fine assessment (SoD check)
        ret_payload = {
            "return_condition": "Damaged",
            "penalty_fine_paise": 50000  # Rs. 500
        }
        resp_self_ret = self.client.post(
            f"/api/v1/facility/sports/issuances/{issuance_id}/return",
            json=ret_payload,
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(resp_self_ret.status_code, 403)
        self.assertIn("SOD_SPORTS_EQUIPMENT_RETURN_PENALTY", resp_self_ret.json()["detail"])

        # 4. Staff records return (Success)
        resp_ret = self.client.post(
            f"/api/v1/facility/sports/issuances/{issuance_id}/return",
            json={"return_condition": "Good", "penalty_fine_paise": 0},
            headers={"Authorization": f"Bearer {self.supervisor_token}"}
        )
        self.assertEqual(resp_ret.status_code, 200)
        self.assertEqual(resp_ret.json()["status"], "Returned")

    def test_09_sports_facility_court_booking_and_conflict(self):
        # 1. Book Badminton Court A for 18:00 slot
        book_payload = {
            "facility_name": "Badminton_Court_A",
            "student_id": 104,
            "booking_date": "2026-11-15",
            "start_slot": "18:00",
            "end_slot": "19:00",
            "player_count": 4
        }
        resp = self.client.post(
            "/api/v1/facility/sports/bookings",
            json=book_payload,
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["booking_code"].startswith("SFB-"))
        self.assertEqual(data["status"], "Confirmed")

        # 2. Conflicting booking on same facility and slot (409 Conflict)
        resp_conflict = self.client.post(
            "/api/v1/facility/sports/bookings",
            json=book_payload,
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(resp_conflict.status_code, 409)
        self.assertIn("already booked", resp_conflict.json()["detail"])

        # 3. List bookings
        resp_list = self.client.get(
            "/api/v1/facility/sports/bookings?facility_name=Badminton_Court_A",
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(resp_list.status_code, 200)
        self.assertGreaterEqual(len(resp_list.json()), 1)


if __name__ == "__main__":
    unittest.main()
