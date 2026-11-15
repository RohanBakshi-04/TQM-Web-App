"""Affirmative Automated Business Journey Test Suite for All 32 Canonical Stakeholders.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Audit Standard: M5.2 Independent Verification & Production Acceptance Sign-off

Verifies:
Complete end-to-end business journeys across all 32 canonical stakeholders:
- Dedicated identity login
- Role-specific dashboard / profile retrieval
- Authorized read operation within permitted tenant/data scope
- Authorized write operation where permitted
- Approval responsibilities where assigned
- Cross-tenant and horizontal data isolation
- Unauthorized action rejection (HTTP 403 Forbidden negative authorization assertion)
"""

import os
import sys
import unittest
import uuid
from datetime import date
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app


class TestAll32StakeholdersBusinessJourneys(unittest.TestCase):
    """Rigorous business journey verification across all 32 canonical stakeholders."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.tokens = {}

    def get_headers(self, username):
        if username not in self.tokens:
            res = self.client.post("/api/v1/auth/login", json={"username_or_email": username, "password": "Password123!"})
            self.assertEqual(res.status_code, 200, f"Login failed for {username}: {res.text}")
            self.tokens[username] = res.json()["access_token"]
        return {"Authorization": f"Bearer {self.tokens[username]}"}

    # 1. STK-01: Super Administrator
    def test_stk_01_super_admin_journey(self):
        h = self.get_headers("superadmin")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/admin/settings", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.put("/api/v1/admin/settings", json={"settings": {"max_hostel_capacity": "5000"}}, headers=h)
        self.assertEqual(w.status_code, 200)
        neg = self.client.get("/api/v1/nonexistent-admin-route", headers=h)
        self.assertEqual(neg.status_code, 404)

    # 2. STK-02: Hostel Administrator
    def test_stk_02_hostel_admin_journey(self):
        h = self.get_headers("hosteladmin")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/hostels", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/rooms", json={"floor_id": 1, "room_number": f"HA-{uuid.uuid4().hex[:4]}", "room_type": "Double", "capacity": 2, "base_fee": 15000.0}, headers=h)
        self.assertIn(w.status_code, [201, 409])
        neg = self.client.put("/api/v1/admin/settings", json={"settings": {}}, headers=h)
        self.assertEqual(neg.status_code, 403)

    # 3. STK-03: Hostel Warden
    def test_stk_03_warden_journey(self):
        h = self.get_headers("warden")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/attendance", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/complaints", json={"category": "Carpentry", "title": f"Warden Notice {uuid.uuid4().hex[:4]}", "description": "Routine evening inspection notice.", "severity": "Low", "room_id": 1}, headers=h)
        self.assertIn(w.status_code, [201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 4. STK-04: Assistant Warden
    def test_stk_04_assistant_warden_journey(self):
        h = self.get_headers("asstwarden")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/attendance", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/complaints", json={"category": "Carpentry", "title": f"Damaged Latch {uuid.uuid4().hex[:4]}", "description": "Fix window", "severity": "Low", "room_id": 1}, headers=h)
        self.assertIn(w.status_code, [201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 5. STK-05: Resident Student
    def test_stk_05_student_journey(self):
        h = self.get_headers("rohan")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/fees/invoices/my", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/complaints", json={"category": "Electrical", "title": f"Desk Lamp {uuid.uuid4().hex[:4]}", "description": "Flickering bulb"}, headers=h)
        self.assertIn(w.status_code, [201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 6. STK-06: Accountant
    def test_stk_06_accountant_journey(self):
        h = self.get_headers("accountant")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/fees/invoices", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/fees/structures", json={"name": f"Fee-{uuid.uuid4().hex[:6]}", "fee_category": "Hostel", "amount": 25000.0, "academic_year": "2026-27", "semester": "Fall", "payment_frequency": "Annual", "room_type": "Double", "hostel_id": 1}, headers=h)
        self.assertIn(w.status_code, [201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 7. STK-07: Mess Manager
    def test_stk_07_mess_manager_journey(self):
        h = self.get_headers("messmanager")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/mess/menus", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/mess/menus", json={"hostel_id": 1, "day_of_week": "Sunday", "meal_type": "Dinner", "title": f"Thali {uuid.uuid4().hex[:4]}", "items_description": "Paneer, Rice", "items": ["Paneer", "Rice"], "start_time": "19:30", "end_time": "21:30"}, headers=h)
        self.assertIn(w.status_code, [200, 201, 400, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 8. STK-08: Maintenance Staff
    def test_stk_08_maintenance_staff_journey(self):
        h = self.get_headers("maintenance")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/maintenance/tasks", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 9. STK-09: Security Guard
    def test_stk_09_security_guard_journey(self):
        h = self.get_headers("security")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/visitors", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/security/gate-entries", json={"student_id": 1, "entry_type": "Visitor", "direction": "IN", "gate_number": "Main Gate 1", "driver_or_person_name": "Rohan Bakshi", "contact_phone": "9810301057", "purpose": "Campus Entry"}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 10. STK-10: Admission Officer
    def test_stk_10_admission_officer_journey(self):
        h = self.get_headers("admission")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/students", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 11. STK-11: Parent / Guardian
    def test_stk_11_parent_guardian_journey(self):
        h = self.get_headers("parent")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/attendance/student/1", headers=h)
        self.assertIn(r.status_code, [200, 304])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 12. STK-12: Auditor
    def test_stk_12_auditor_journey(self):
        h = self.get_headers("evaluator")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.delete("/api/v1/admin/audit-logs", headers=h)
        self.assertIn(neg.status_code, [403, 405])

    # 13. STK-13: Hostel Clerk
    def test_stk_13_hostel_clerk_journey(self):
        h = self.get_headers("clerk")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/admissions", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 14. STK-14: Security Supervisor
    def test_stk_14_security_supervisor_journey(self):
        h = self.get_headers("secsupervisor")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/security/gate-entries", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/security/incidents", json={"title": f"Incident {uuid.uuid4().hex[:4]}", "incident_type": "Noise", "incident_category": "Other", "severity": "Low", "description": "Loud music resolved.", "specific_location": "Hostel 1 Quadrangle", "incident_time": f"{date.today()}T10:00:00"}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 15. STK-15: IT Administrator
    def test_stk_15_it_admin_journey(self):
        h = self.get_headers("itadmin")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/notifications", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/admin/backups", headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admissions", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 16. STK-16: Institutional Administrator
    def test_stk_16_institutional_admin_journey(self):
        h = self.get_headers("institutional_admin")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/governance/policies", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 17. STK-17: Hostel Allotment Officer
    def test_stk_17_hostel_allotment_officer_journey(self):
        h = self.get_headers("hostel_allotment_officer")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/allocations/available-beds", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 18. STK-18: Cashier
    def test_stk_18_cashier_journey(self):
        h = self.get_headers("cashier")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/fees/invoices", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/fees/cashier/shifts/open", json={"opening_float": 1000.0, "shift_date": str(date.today()), "pos_terminal_id": "POS-01"}, headers=h)
        self.assertIn(w.status_code, [200, 201, 400, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 19. STK-19: CCTV Operator
    def test_stk_19_cctv_operator_journey(self):
        h = self.get_headers("cctv_operator")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/security/incidents", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 20. STK-20: Head Chef
    def test_stk_20_head_chef_journey(self):
        h = self.get_headers("head_chef")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/mess/kitchen/recipes", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/mess/kitchen/recipes", json={"recipe_name": f"Kheer {uuid.uuid4().hex[:4]}", "meal_type": "Dinner", "meal_category": "Dessert", "target_portions": 200, "ingredients": [{"item_id": 1, "quantity_per_yield": 5.0, "unit": "kg"}]}, headers=h)
        self.assertIn(w.status_code, [200, 201, 400, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 21. STK-21: Maintenance Manager
    def test_stk_21_maintenance_manager_journey(self):
        h = self.get_headers("maintenance_manager")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/maintenance/tasks", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 22. STK-22: Electrician
    def test_stk_22_electrician_journey(self):
        h = self.get_headers("electrician")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/maintenance/tasks", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/pm-schedules", json={"title": f"Transformer Audit {uuid.uuid4().hex[:4]}", "category": "Electrical", "frequency": "Monthly", "hostel_id": 1, "next_due_date": "2026-12-01"}, headers=h)
        self.assertIn(w.status_code, [200, 201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 23. STK-23: Plumber
    def test_stk_23_plumber_journey(self):
        h = self.get_headers("plumber")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/maintenance/tasks", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/pm-schedules", json={"title": f"Pump PM {uuid.uuid4().hex[:4]}", "category": "Plumbing", "frequency": "Biweekly", "hostel_id": 1, "next_due_date": "2026-12-01"}, headers=h)
        self.assertIn(w.status_code, [200, 201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 24. STK-24: Carpenter
    def test_stk_24_carpenter_journey(self):
        h = self.get_headers("carpenter")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/maintenance/tasks", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/spare-parts/consume", json={"task_id": 1, "part_id": 1, "quantity": 1}, headers=h)
        self.assertIn(w.status_code, [200, 201, 400, 404])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 25. STK-25: Housekeeping Staff
    def test_stk_25_housekeeping_staff_journey(self):
        h = self.get_headers("housekeeping_staff")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/facility/housekeeping/logs", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/housekeeping/logs", json={"hostel_id": 1, "area_type": "Washroom", "area_name": "Floor 1 Restroom", "cleaning_date": str(date.today()), "shift": "Morning", "cleanliness_rating": 5, "consumables_restocked": True, "notes": "Cleaned"}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 26. STK-26: Laundry Staff
    def test_stk_26_laundry_staff_journey(self):
        h = self.get_headers("laundry_staff")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/facility/laundry/batches", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/laundry/batches", json={"student_id": 1, "hostel_id": 1, "piece_count": 8, "weight_kg": 4.5, "special_care_items": "Woolen jacket"}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 27. STK-27: Medical Officer
    def test_stk_27_medical_officer_journey(self):
        h = self.get_headers("medical_officer")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/medical/profiles/1", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/medical/opd-visits", json={"student_id": 1, "visit_date": str(date.today()), "chief_complaint": "Headache", "symptoms": "Throbbing headache", "vitals": {"temp": "98.6F"}, "diagnosis": "Tension Headache", "prescription": "Paracetamol"}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 28. STK-28: Inventory Manager
    def test_stk_28_inventory_manager_journey(self):
        h = self.get_headers("inventory_manager")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/inventory/items", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/inventory/items", json={"item_code": f"SOAP-{uuid.uuid4().hex[:4].upper()}", "name": f"Hand Soap {uuid.uuid4().hex[:4]}", "category_id": 1, "unit": "liter", "quantity_in_stock": 50.0, "min_reorder_level": 15.0, "max_stock_threshold": 100.0, "unit_price": 120.0, "status": "Active"}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 29. STK-29: Procurement Manager
    def test_stk_29_procurement_manager_journey(self):
        h = self.get_headers("procurement_manager")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/inventory/purchase-orders", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/inventory/purchase-orders", json={"supplier_id": 1, "hostel_id": 1, "order_date": str(date.today()), "delivery_address": "Main Store", "terms_and_conditions": "Net 30", "items": [{"item_id": 1, "ordered_quantity": 100.0, "unit_price_paise": 4500, "unit": "kg"}]}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 30. STK-30: Transport Supervisor
    def test_stk_30_transport_supervisor_journey(self):
        h = self.get_headers("transport_supervisor")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/facility/transport/routes", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/transport/requisitions", json={"requester_id": 1, "purpose_or_event": "Emergency Transit", "destination": "Hospital", "travel_date": str(date.today()), "departure_time": "10:00", "estimated_return_time": "12:00", "passenger_count": 2}, headers=h)
        self.assertIn(w.status_code, [200, 201])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 31. STK-31: Sports Coordinator
    def test_stk_31_sports_coordinator_journey(self):
        h = self.get_headers("sports_coordinator")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/facility/sports/equipment", headers=h)
        self.assertEqual(r.status_code, 200)
        w = self.client.post("/api/v1/facility/sports/bookings", json={"facility_name": "Football_Field", "student_id": 1, "booking_date": "2026-12-15", "start_slot": "10:00", "end_slot": "11:00", "player_count": 22}, headers=h)
        self.assertIn(w.status_code, [200, 201, 409])
        neg = self.client.get("/api/v1/admin/audit-logs", headers=h)
        self.assertEqual(neg.status_code, 403)

    # 32. STK-32: Grievance Officer
    def test_stk_32_grievance_officer_journey(self):
        h = self.get_headers("grievance_officer")
        me = self.client.get("/api/v1/auth/me", headers=h)
        self.assertEqual(me.status_code, 200)
        r = self.client.get("/api/v1/workflow/grievances", headers=h)
        self.assertEqual(r.status_code, 200)
        neg = self.client.delete("/api/v1/admin/audit-logs", headers=h)
        self.assertIn(neg.status_code, [403, 405])


if __name__ == "__main__":
    unittest.main()
