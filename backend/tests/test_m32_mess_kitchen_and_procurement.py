"""Unit and Integration Test Suite for Milestone 3.2:
Mess Rebates, Kitchen Ops, Recipes BOM & Procurement Purchase Orders.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms), Zero Defect Production Gate
"""

import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.main import app
from backend.app.database.init_db import initialize_database
from backend.app.services.auth_service import hash_password


class TestMilestone32MessKitchenAndProcurement(unittest.TestCase):
    """Exhaustive test suite for M3.2 mess rebates, kitchen recipes, ration requisitions, hygiene audits, and POs."""

    rebate_id = None
    recipe_id = None
    requisition_id = None
    po_id = None

    @classmethod
    def setUpClass(cls):
        """Set up isolated clean database fixtures with M1.1 through M3.2 migrations."""
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m32_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m32_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        initialize_database(conn)

        cls.client = TestClient(app)

        cls.chef_email = "m32_chef@hms.edu"
        cls.messmgr_email = "m32_messmgr@hms.edu"
        cls.storekeeper_email = "m32_storekeeper@hms.edu"
        cls.procure_email = "m32_procure@hms.edu"
        cls.admin_email = "m32_admin@hms.edu"
        cls.student_email = "m32_student@hms.edu"
        cls.password = "Test@123456"

        cursor = conn.cursor()
        hashed = hash_password(cls.password)

        # 1. Create Head Chef
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (321, 'm32_chef', ?, ?, 'salt321', 'Chef', 'Master', '9876543201', 1, 'Active')
        """, (cls.chef_email, hashed))
        chef_role = cursor.execute("SELECT id FROM roles WHERE name = 'head_chef'").fetchone()[0]
        cursor.execute("INSERT INTO user_roles (user_id, role_id) VALUES (321, ?)", (chef_role,))

        # 2. Create Mess Manager
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (322, 'm32_messmgr', ?, ?, 'salt322', 'Mess', 'Manager', '9876543202', 1, 'Active')
        """, (cls.messmgr_email, hashed))
        mess_role = cursor.execute("SELECT id FROM roles WHERE name = 'mess_manager'").fetchone()[0]
        cursor.execute("INSERT INTO user_roles (user_id, role_id) VALUES (322, ?)", (mess_role,))

        # 3. Create Storekeeper / Inventory Manager
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (323, 'm32_storekeeper', ?, ?, 'salt323', 'Store', 'Keeper', '9876543203', 1, 'Active')
        """, (cls.storekeeper_email, hashed))
        inv_role = cursor.execute("SELECT id FROM roles WHERE name = 'inventory_manager'").fetchone()[0]
        cursor.execute("INSERT INTO user_roles (user_id, role_id) VALUES (323, ?)", (inv_role,))

        # 4. Create Procurement Officer
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (324, 'm32_procure', ?, ?, 'salt324', 'Procure', 'Officer', '9876543204', 1, 'Active')
        """, (cls.procure_email, hashed))
        proc_role = cursor.execute("SELECT id FROM roles WHERE name = 'procurement_manager'").fetchone()[0]
        cursor.execute("INSERT INTO user_roles (user_id, role_id) VALUES (324, ?)", (proc_role,))

        # 5. Create Super Admin
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (325, 'm32_admin', ?, ?, 'salt325', 'Super', 'Admin', '9876543205', 1, 'Active')
        """, (cls.admin_email, hashed))
        admin_role = cursor.execute("SELECT id FROM roles WHERE name = 'super_admin'").fetchone()[0]
        cursor.execute("INSERT INTO user_roles (user_id, role_id) VALUES (325, ?)", (admin_role,))

        # 6. Create Student User & Record
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (326, 'm32_student', ?, ?, 'salt326', 'Student', 'Resident', '9876543206', 1, 'Active')
        """, (cls.student_email, hashed))
        student_role = cursor.execute("SELECT id FROM roles WHERE name = 'student'").fetchone()[0]
        cursor.execute("INSERT INTO user_roles (user_id, role_id) VALUES (326, ?)", (student_role,))

        # 7. Create Hostel, Student, Mess Subscription & Inventory Fixtures
        cursor.execute("""
            INSERT INTO hostels (id, name, code, hostel_type, address, is_active)
            VALUES (32, 'Hostel M32 Operations', 'H32', 'Boys', 'North Campus', 1)
            ON CONFLICT(id) DO NOTHING;
        """)

        cursor.execute("""
            INSERT INTO students (
                id, user_id, student_id, first_name, last_name, email,
                phone, gender, branch, academic_year, admission_date, status
            ) VALUES (
                32, 326, 'ENR-M32-001', 'Student', 'Resident', ?,
                '9876543206', 'Male', 'Computer Science', '3rd Year', '2026-08-01', 'Active'
            ) ON CONFLICT(id) DO NOTHING;
        """, (cls.student_email,))

        cursor.execute("""
            INSERT INTO mess_subscriptions (id, subscription_reference, student_id, hostel_id, plan_type, diet_type, start_date, end_date, monthly_fee, status)
            VALUES (32, 'SUB-M32-001', 32, 32, 'Monthly', 'Regular', '2026-11-01', '2026-11-30', 3000.0, 'Active')
            ON CONFLICT(id) DO NOTHING;
        """)

        cursor.execute("""
            INSERT INTO inventory_categories (id, name, description)
            VALUES (32, 'Kitchen Provisions', 'Raw rations and groceries')
            ON CONFLICT(id) DO NOTHING;
        """)

        cursor.execute("""
            INSERT INTO suppliers (id, name, contact_person, phone, email, category, is_active)
            VALUES (32, 'Heritage Foods & Grains Ltd', 'Rajesh Gupta', '9876543210', 'rajesh@heritage.com', 'Ration & Groceries', 1)
            ON CONFLICT(id) DO NOTHING;
        """)

        cursor.execute("""
            INSERT INTO inventory_items (id, item_code, name, category_id, unit, quantity_in_stock, min_reorder_level, unit_price, supplier_id, status)
            VALUES 
                (321, 'RATION-DAL', 'Arhar / Toor Dal', 32, 'kg', 100.0, 20.0, 120.0, 32, 'Active'),
                (322, 'RATION-GHEE', 'Pure Cow Desi Ghee', 32, 'kg', 25.0, 5.0, 650.0, 32, 'Active'),
                (323, 'RATION-RICE', 'Basmati Rice Premium', 32, 'kg', 200.0, 50.0, 80.0, 32, 'Active')
            ON CONFLICT(id) DO NOTHING;
        """)

        conn.commit()
        conn.close()

        # Obtain Auth JWTs
        cls.chef_token = cls._login(cls.chef_email)
        cls.messmgr_token = cls._login(cls.messmgr_email)
        cls.storekeeper_token = cls._login(cls.storekeeper_email)
        cls.procure_token = cls._login(cls.procure_email)
        cls.admin_token = cls._login(cls.admin_email)
        cls.student_token = cls._login(cls.student_email)

    @classmethod
    def _login(cls, email: str) -> str:
        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": email, "password": cls.password})
        assert res.status_code == 200, f"Login failed for {email}: {res.text}"
        return res.json()["access_token"]

    @classmethod
    def tearDownClass(cls):
        """Restore database path and remove temporary directory."""
        settings.database_path = cls.orig_db_path
        if os.path.exists(cls.temp_dir):
            shutil.rmtree(cls.temp_dir, ignore_errors=True)

    # =========================================================================
    # TEST 1: Mess Rebate Creation and Calculation
    # =========================================================================
    def test_01_mess_rebate_creation_and_calculation(self):
        """Student requests mess rebate for 5 days: auto-computes daily rate and total paise."""
        payload = {
            "student_id": 32,
            "start_date": "2026-11-10",
            "end_date": "2026-11-14",
            "reason": "Attending university national sports meet"
        }
        res = self.client.post(
            "/api/v1/mess/rebates",
            json=payload,
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.__class__.rebate_id = data["id"]
        self.assertEqual(data["total_days"], 5)
        self.assertEqual(data["daily_rebate_rate_paise"], 10000)  # 3000 monthly fee / 30 = 100 Rs = 10000 paise
        self.assertEqual(data["total_rebate_paise"], 50000)        # 5 * 10000 = 50000 paise (Rs 500)
        self.assertEqual(data["status"], "Requested")
        self.assertIn("REB-", data["rebate_reference"])

    # =========================================================================
    # TEST 2: Mess Rebate Maker-Checker SoD Enforcement
    # =========================================================================
    def test_02_mess_rebate_maker_checker_sod(self):
        """Officer who requests rebate cannot approve it (SOD_MESS_REBATE_APPROVAL)."""
        # Mess manager creates a rebate on behalf of student
        res_req = self.client.post(
            "/api/v1/mess/rebates",
            json={
                "student_id": 32,
                "start_date": "2026-11-20",
                "end_date": "2026-11-23",
                "reason": "Medical quarantine leave approved by doctor"
            },
            headers={"Authorization": f"Bearer {self.messmgr_token}"}
        )
        self.assertEqual(res_req.status_code, 201)
        mgr_rebate_id = res_req.json()["id"]

        # Mess manager attempts self-approval -> FORBIDDEN (Maker-Checker violation)
        res_self = self.client.put(
            f"/api/v1/mess/rebates/{mgr_rebate_id}/decision",
            json={"status": "Approved", "decision_notes": "Self approved"},
            headers={"Authorization": f"Bearer {self.messmgr_token}"}
        )
        self.assertEqual(res_self.status_code, 403)
        self.assertIn("SOD_MESS_REBATE_APPROVAL", res_self.json()["detail"])

        # Super Admin approves -> SUCCESS
        res_admin = self.client.put(
            f"/api/v1/mess/rebates/{mgr_rebate_id}/decision",
            json={"status": "Approved", "decision_notes": "Verified medical documentation"},
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(res_admin.status_code, 200)
        self.assertEqual(res_admin.json()["status"], "Approved")

        # Credit the rebate
        res_credit = self.client.post(
            f"/api/v1/mess/rebates/{mgr_rebate_id}/credit",
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(res_credit.status_code, 200)
        self.assertEqual(res_credit.json()["status"], "Credited")

    # =========================================================================
    # TEST 3: Kitchen Recipe Creation and Bill of Materials (BOM) Calculation
    # =========================================================================
    def test_03_kitchen_recipe_creation_and_bom_calculation(self):
        """Chef creates recipe with ingredients; computes BOM for 250 headcount."""
        payload = {
            "recipe_name": "Royal Shahi Dal Tadka",
            "meal_type": "Lunch",
            "category": "Main Course",
            "diet_type": "Regular",
            "base_yield_servings": 100,
            "preparation_instructions": "Pressure cook dal with turmeric, temper with desi ghee and spices.",
            "allergens": "Dairy (Ghee)",
            "is_active": True,
            "ingredients": [
                {"item_id": 321, "quantity_per_yield": 8.0, "unit": "kg", "notes": "Toor dal washed"},
                {"item_id": 322, "quantity_per_yield": 2.0, "unit": "kg", "notes": "Desi ghee tadka"}
            ]
        }
        res = self.client.post(
            "/api/v1/mess/kitchen/recipes",
            json=payload,
            headers={"Authorization": f"Bearer {self.chef_token}"}
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.__class__.recipe_id = data["id"]
        self.assertEqual(data["recipe_name"], "Royal Shahi Dal Tadka")
        self.assertEqual(len(data["ingredients"]), 2)

        # Calculate BOM for target headcount = 250
        res_bom = self.client.post(
            f"/api/v1/mess/kitchen/recipes/{self.recipe_id}/calculate-bom",
            json={"target_headcount": 250},
            headers={"Authorization": f"Bearer {self.chef_token}"}
        )
        self.assertEqual(res_bom.status_code, 200)
        bom = res_bom.json()
        self.assertEqual(bom["scaling_factor"], 2.5)
        # Dal: 8 kg * 2.5 = 20.0 kg required (stock available = 100.0 kg -> sufficient)
        dal_bom = next(it for it in bom["calculated_ingredients"] if it["item_id"] == 321)
        self.assertEqual(dal_bom["required_quantity"], 20.0)
        self.assertTrue(dal_bom["is_sufficient"])
        self.assertEqual(dal_bom["shortage_quantity"], 0.0)

        # Ghee: 2 kg * 2.5 = 5.0 kg required (stock available = 25.0 kg -> sufficient)
        ghee_bom = next(it for it in bom["calculated_ingredients"] if it["item_id"] == 322)
        self.assertEqual(ghee_bom["required_quantity"], 5.0)
        self.assertTrue(ghee_bom["is_sufficient"])

    # =========================================================================
    # TEST 4: Kitchen Production Logs and Food Waste Tracking
    # =========================================================================
    def test_04_kitchen_production_logs(self):
        """Chef logs daily meal preparation and leftover quantity in kg."""
        payload = {
            "production_date": "2026-11-14",
            "meal_type": "Lunch",
            "hostel_id": 32,
            "expected_headcount": 250,
            "actual_portions_prepared": 250,
            "actual_portions_served": 242,
            "actual_headcount": 242,
            "leftover_portions": 8,
            "food_waste_kg": 3.2,
            "leftover_quantity_kg": 3.2,
            "recipe_ids": [self.recipe_id],
            "wastage_notes": "Rice and dal slight excess, safely donated or refrigerated",
            "status": "Completed"
        }
        res = self.client.post(
            "/api/v1/mess/kitchen/production-logs",
            json=payload,
            headers={"Authorization": f"Bearer {self.chef_token}"}
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertEqual(data["expected_headcount"], 250)
        self.assertEqual(data["actual_portions_served"], 242)
        self.assertEqual(data["food_waste_kg"], 3.2)
        self.assertEqual(data["status"], "Completed")

    # =========================================================================
    # TEST 5: Kitchen Ration Requisitions and Storekeeper FIFO Issuance
    # =========================================================================
    def test_05_kitchen_ration_requisitions_and_storekeeper_issuance(self):
        """Chef submits ration requisition; Storekeeper issues items; stock is deducted."""
        payload = {
            "requisition_date": "2026-11-14",
            "meal_type": "Lunch",
            "hostel_id": 32,
            "shift": "Morning Prep",
            "remarks": "Requisition for lunch service",
            "items": [
                {"item_id": 321, "requested_quantity": 20.0, "unit": "kg", "notes": "Toor Dal"},
                {"item_id": 322, "requested_quantity": 5.0, "unit": "kg", "notes": "Desi Ghee"}
            ]
        }
        res_req = self.client.post(
            "/api/v1/mess/kitchen/ration-requisitions",
            json=payload,
            headers={"Authorization": f"Bearer {self.chef_token}"}
        )
        self.assertEqual(res_req.status_code, 201, res_req.text)
        req_data = res_req.json()
        self.__class__.requisition_id = req_data["id"]
        self.assertEqual(req_data["status"], "Submitted")

        # Storekeeper issues ration requisition
        res_issue = self.client.post(
            f"/api/v1/mess/kitchen/ration-requisitions/{self.requisition_id}/issue",
            json={
                "issued_items": [
                    {"item_id": 321, "requested_quantity": 20.0, "issued_quantity": 20.0, "unit": "kg"},
                    {"item_id": 322, "requested_quantity": 5.0, "issued_quantity": 5.0, "unit": "kg"}
                ],
                "notes": "Verified and dispatched from main dry rations store"
            },
            headers={"Authorization": f"Bearer {self.storekeeper_token}"}
        )
        self.assertEqual(res_issue.status_code, 200, res_issue.text)
        issued_data = res_issue.json()
        self.assertEqual(issued_data["status"], "Issued")

        # Verify inventory stock was deducted:
        # Dal initial: 100.0 - 20.0 = 80.0
        # Ghee initial: 25.0 - 5.0 = 20.0
        res_dal = self.client.get(
            "/api/v1/inventory/items/321",
            headers={"Authorization": f"Bearer {self.storekeeper_token}"}
        )
        self.assertEqual(res_dal.json()["quantity_in_stock"], 80.0)

        res_ghee = self.client.get(
            "/api/v1/inventory/items/322",
            headers={"Authorization": f"Bearer {self.storekeeper_token}"}
        )
        self.assertEqual(res_ghee.json()["quantity_in_stock"], 20.0)

    # =========================================================================
    # TEST 6: Food Safety & Kitchen Hygiene Audits
    # =========================================================================
    def test_06_kitchen_hygiene_audits(self):
        """Mess manager or auditor records food safety and hygiene audit."""
        payload = {
            "audit_date": "2026-11-14",
            "hostel_id": 32,
            "cleanliness_score": 94,
            "food_storage_score": 90,
            "pest_control_status": "Compliant",
            "staff_hygiene_score": 92,
            "temperature_logs_compliant": True,
            "overall_rating": "Excellent",
            "observations": "Kitchen spotlessly maintained; hairnets and gloves worn by all cooks.",
            "corrective_actions_required": "None"
        }
        res = self.client.post(
            "/api/v1/mess/kitchen/hygiene-audits",
            json=payload,
            headers={"Authorization": f"Bearer {self.messmgr_token}"}
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertEqual(data["overall_rating"], "Excellent")
        self.assertEqual(data["cleanliness_score"], 94)

    # =========================================================================
    # TEST 7: Purchase Order Creation & Maker-Checker SoD
    # =========================================================================
    def test_07_purchase_order_creation_and_maker_checker_sod(self):
        """Procurement officer creates PO; Maker-Checker restricts self-approval."""
        payload = {
            "supplier_id": 32,
            "hostel_id": 32,
            "order_date": "2026-11-14",
            "expected_delivery_date": "2026-11-18",
            "delivery_address": "Hostel 32 Main Kitchen Store",
            "terms_and_conditions": "Payment within 30 days of GRN inward verification",
            "tax_amount_paise": 50000,  # Rs 500 tax
            "items": [
                {"item_id": 321, "ordered_quantity": 50.0, "unit_price_paise": 12000, "unit": "kg"},  # 50 * 120 = 6000 Rs = 600,000 paise
                {"item_id": 322, "ordered_quantity": 10.0, "unit_price_paise": 65000, "unit": "kg"}   # 10 * 650 = 6500 Rs = 650,000 paise
            ]
        }
        res_po = self.client.post(
            "/api/v1/inventory/purchase-orders",
            json=payload,
            headers={"Authorization": f"Bearer {self.procure_token}"}
        )
        self.assertEqual(res_po.status_code, 201, res_po.text)
        po_data = res_po.json()
        self.__class__.po_id = po_data["id"]
        # Subtotal: 600,000 + 650,000 = 1,250,000 paise + 50,000 tax = 1,300,000 paise (Rs 13,000)
        self.assertEqual(po_data["total_amount_paise"], 1300000)
        self.assertEqual(po_data["status"], "Submitted")

        # Procurement officer attempts self-approval -> FORBIDDEN (SOD_PURCHASE_ORDER_APPROVAL)
        res_self = self.client.put(
            f"/api/v1/inventory/purchase-orders/{self.po_id}/decision",
            json={"action": "Approve", "notes": "Self approved"},
            headers={"Authorization": f"Bearer {self.procure_token}"}
        )
        self.assertEqual(res_self.status_code, 403)
        self.assertIn("SOD_PURCHASE_ORDER_APPROVAL", res_self.json()["detail"])

        # Super Admin approves -> SUCCESS
        res_admin = self.client.put(
            f"/api/v1/inventory/purchase-orders/{self.po_id}/decision",
            json={"action": "Approve", "notes": "Approved under institutional kitchen procurement budget"},
            headers={"Authorization": f"Bearer {self.admin_token}"}
        )
        self.assertEqual(res_admin.status_code, 200)
        self.assertEqual(res_admin.json()["status"], "Approved")

    # =========================================================================
    # TEST 8: Goods Receipt Note (GRN) Inward Stock Replenishment
    # =========================================================================
    def test_08_purchase_order_goods_receipt(self):
        """Storekeeper receives goods; stock increments; inward transaction logged."""
        # Initial Dal stock after requisition was 80.0; Initial Ghee was 20.0
        grn_payload = {
            "received_items": [
                {"item_id": 321, "ordered_quantity": 50.0, "received_quantity": 50.0, "unit_price_paise": 12000, "unit": "kg"},
                {"item_id": 322, "ordered_quantity": 10.0, "received_quantity": 10.0, "unit_price_paise": 65000, "unit": "kg"}
            ],
            "invoice_reference": "INV-HERITAGE-8821",
            "notes": "Quality check passed, sacks sealed and verified."
        }
        res_grn = self.client.post(
            f"/api/v1/inventory/purchase-orders/{self.po_id}/receive",
            json=grn_payload,
            headers={"Authorization": f"Bearer {self.storekeeper_token}"}
        )
        self.assertEqual(res_grn.status_code, 200, res_grn.text)
        po = res_grn.json()
        self.assertEqual(po["status"], "Completed")

        # Verify stock incremented:
        # Dal: 80.0 + 50.0 = 130.0
        # Ghee: 20.0 + 10.0 = 30.0
        res_dal = self.client.get(
            "/api/v1/inventory/items/321",
            headers={"Authorization": f"Bearer {self.storekeeper_token}"}
        )
        self.assertEqual(res_dal.json()["quantity_in_stock"], 130.0)

        res_ghee = self.client.get(
            "/api/v1/inventory/items/322",
            headers={"Authorization": f"Bearer {self.storekeeper_token}"}
        )
        self.assertEqual(res_ghee.json()["quantity_in_stock"], 30.0)

    # =========================================================================
    # TEST 9: Unauthorized RBAC Boundary Enforcement
    # =========================================================================
    def test_09_unauthorized_rbac_boundaries(self):
        """Student cannot create recipes or approve purchase orders."""
        res_recipe = self.client.post(
            "/api/v1/mess/kitchen/recipes",
            json={"recipe_name": "Unauthorized Dish", "meal_type": "Lunch", "ingredients": []},
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(res_recipe.status_code, 403)

        res_po = self.client.post(
            "/api/v1/inventory/purchase-orders",
            json={"supplier_id": 32, "order_date": "2026-11-14", "items": [{"item_id": 321, "ordered_quantity": 5.0, "unit_price_paise": 100, "unit": "kg"}]},
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        self.assertEqual(res_po.status_code, 403)


if __name__ == "__main__":
    unittest.main()
