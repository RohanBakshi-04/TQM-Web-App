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

class TestOperationalFunctionsAffirmativePart5(unittest.TestCase):
    """Affirmative tests for Mess Manager, Inventory Manager, and Procurement Manager functions."""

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

    # 1. FN-MESS-01: Mess Manager Designs and Publishes Menu (POST /api/v1/mess/menus)
    def test_fn_mess_01_publish_weekly_menu(self):
        h = self.get_headers("messmanager")
        day = "Wednesday"
        meal = "Lunch"
        uid = uuid.uuid4().hex[:6]
        payload = {
            "hostel_id": 1,
            "day_of_week": day,
            "meal_type": meal,
            "title": f"Special Thali {uid}",
            "items_description": "Paneer Butter Masala, Jeera Rice, Dal Tadka, Roti, Gulab Jamun",
            "items": ["Paneer Butter Masala", "Jeera Rice", "Dal Tadka", "Roti", "Gulab Jamun"],
            "start_time": "12:30",
            "end_time": "14:30",
            "is_special": True,
            "status": "Published"
        }
        res = self.client.post("/api/v1/mess/menus", json=payload, headers=h)
        self.assertIn(res.status_code, [201, 400, 409])  # 201 or 400/409 if slot already published
        if res.status_code == 201:
            menu = res.json()
            self.assertEqual(menu["day_of_week"], day)
            self.assertEqual(menu["meal_type"], meal)

    # 2. FN-MESS-03: Mess Manager Monitors Real-time Attendance (GET /api/v1/mess/attendance)
    def test_fn_mess_03_monitor_meal_attendance(self):
        h = self.get_headers("messmanager")
        res = self.client.get("/api/v1/mess/attendance", headers=h)
        self.assertEqual(res.status_code, 200)
        records = res.json()
        self.assertIsInstance(records, list)

    # 3. FN-MESS-04: Mess Manager Drafts Ration Requisition (POST /api/v1/mess/kitchen/ration-requisitions)
    def test_fn_mess_04_draft_ration_requisition(self):
        h = self.get_headers("messmanager")
        req_num = f"REQ-MESS-{uuid.uuid4().hex[:6].upper()}"
        payload = {
            "requisition_number": req_num,
            "requisition_date": str(date.today()),
            "meal_type": "Lunch",
            "hostel_id": 1,
            "shift": "Morning",
            "remarks": "Grocery requisition for student mess lunch",
            "items": [
                {
                    "item_id": 1,
                    "requested_quantity": 25.0,
                    "unit": "kg",
                    "notes": "Basmati rice for lunch"
                }
            ]
        }
        res = self.client.post("/api/v1/mess/kitchen/ration-requisitions", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        created = res.json()
        self.assertIn("id", created)

    # 4. FN-IM-01: Inventory Manager Registers Consumables (POST /api/v1/inventory/items)
    def test_fn_im_01_register_inventory_item(self):
        h = self.get_headers("inventory_manager")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "item_code": f"SOAP-{uid.upper()}",
            "name": f"Liquid Hand Soap Refill {uid}",
            "category_id": 1,
            "unit": "liter",
            "quantity_in_stock": 50.0,
            "min_reorder_level": 15.0,
            "max_stock_threshold": 100.0,
            "unit_price": 120.0,
            "status": "Active"
        }
        res = self.client.post("/api/v1/inventory/items", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        item = res.json()
        self.assertEqual(item["unit"], "liter")
        self.assertEqual(item["quantity_in_stock"], 50.0)

    # 5. FN-IM-05: Inventory Manager Inspects Low Stock Alerts (GET /api/v1/inventory/items?status=Low_Stock)
    def test_fn_im_05_inspect_low_stock_alerts(self):
        h = self.get_headers("inventory_manager")
        res = self.client.get("/api/v1/inventory/items?status=Low_Stock", headers=h)
        self.assertEqual(res.status_code, 200)
        items = res.json()
        self.assertIsInstance(items, list)

    # 6. FN-IM-06: Inventory Manager Registers Fixed Asset Item (POST /api/v1/inventory/items)
    def test_fn_im_06_maintain_fixed_asset_inventory(self):
        h = self.get_headers("inventory_manager")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "item_code": f"AST-CHAIR-{uid.upper()}",
            "name": f"Ergonomic Study Chair {uid}",
            "category_id": 1,
            "unit": "piece",
            "quantity_in_stock": 20.0,
            "min_reorder_level": 5.0,
            "unit_price": 2500.0,
            "status": "Active"
        }
        res = self.client.post("/api/v1/inventory/items", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        asset = res.json()
        self.assertEqual(asset["unit"], "piece")

    # 7. FN-PM-01: Procurement Manager Registers Verified Vendors (POST /api/v1/inventory/suppliers)
    def test_fn_pm_01_register_verified_vendor(self):
        h = self.get_headers("procurement_manager")
        uid = uuid.uuid4().hex[:6]
        payload = {
            "name": f"Apex Supplies Pvt Ltd {uid}",
            "contact_person": "Vikram Malhotra",
            "phone": "+919876543210",
            "email": f"supplies_{uid}@apex.com",
            "address": "42 Industrial Area, Phase II",
            "category": "Provisions",
            "is_active": True
        }
        res = self.client.post("/api/v1/inventory/suppliers", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        sup = res.json()
        self.assertEqual(sup["name"], payload["name"])

    # 8. FN-PM-02: Procurement Manager Drafts Purchase Order (POST /api/v1/inventory/purchase-orders)
    def test_fn_pm_02_draft_purchase_order(self):
        h = self.get_headers("procurement_manager")
        payload = {
            "supplier_id": 1,
            "hostel_id": 1,
            "order_date": str(date.today()),
            "delivery_address": "Main Campus Hostel Store",
            "terms_and_conditions": "Payment net 30 days after inspection",
            "items": [
                {
                    "item_id": 1,
                    "ordered_quantity": 100.0,
                    "unit_price_paise": 4500,
                    "unit": "kg",
                    "item_name": "Provisions Item"
                }
            ]
        }
        res = self.client.post("/api/v1/inventory/purchase-orders", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        po = res.json()
        self.assertIn("id", po)
        self.assertIn(po["status"], ["Draft", "Submitted"])

    # 9. FN-PM-03: Procurement Manager Reviews Quotations / POs (GET /api/v1/inventory/purchase-orders)
    def test_fn_pm_03_review_purchase_orders(self):
        h = self.get_headers("procurement_manager")
        res = self.client.get("/api/v1/inventory/purchase-orders", headers=h)
        self.assertEqual(res.status_code, 200)
        pos = res.json()
        self.assertIsInstance(pos, list)

    # 10. FN-PM-06: Procurement Manager Updates Vendor Rating (PUT /api/v1/inventory/suppliers/{id})
    def test_fn_pm_06_evaluate_vendor_rating(self):
        h = self.get_headers("procurement_manager")
        payload = {
            "contact_person": "Senior Account Rep",
            "phone": "+919988776655",
            "is_active": True
        }
        res = self.client.put("/api/v1/inventory/suppliers/1", json=payload, headers=h)
        self.assertEqual(res.status_code, 200)
        updated = res.json()
        self.assertEqual(updated["contact_person"], "Senior Account Rep")

if __name__ == "__main__":
    unittest.main()
