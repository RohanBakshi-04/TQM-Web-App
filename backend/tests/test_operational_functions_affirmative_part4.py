import unittest
import os
import sys
import uuid
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app

class TestOperationalFunctionsAffirmativePart4(unittest.TestCase):
    """Affirmative tests for Finance, Fees, Accountant & Cashier stakeholder functions."""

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

    # 1. FN-ST-06: Student Inspects Invoices (GET /api/v1/fees/invoices/my)
    def test_fn_st_06_student_inspect_invoices(self):
        h = self.get_headers("rohan")
        res = self.client.get("/api/v1/fees/invoices/my", headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("records", data)
        records = data["records"]
        self.assertIsInstance(records, list)
        self.assertGreater(len(records), 0)
        self.assertEqual(records[0]["student_id"], 1)

    # 2. FN-PG-04: Parent Downloads Official Fee Receipt (GET /api/v1/fees/payments/{id}/receipt)
    def test_fn_pg_04_parent_download_fee_receipt(self):
        h = self.get_headers("parent")
        res = self.client.get("/api/v1/fees/payments/1/receipt", headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("receipt_number", data)
        self.assertEqual(data["receipt_title"], "OFFICIAL FEE PAYMENT RECEIPT")

    # 3. FN-AC-01: Accountant Configures Fee Structure (POST /api/v1/fees/structures)
    def test_fn_ac_01_accountant_configure_fee_structure(self):
        h = self.get_headers("accountant")
        unique_name = f"Term Accommodation Fee {uuid.uuid4().hex[:6]}"
        payload = {
            "name": unique_name,
            "fee_category": "Hostel Accommodation Fee",
            "hostel_id": 1,
            "room_type": "Double",
            "academic_year": "2026-2027",
            "semester": "Odd",
            "amount": 25000.0,
            "payment_frequency": "Semester",
            "is_mandatory": True,
            "late_fine_amount": 500.0,
            "description": "Standard double room hostel accommodation fee in paise"
        }
        res = self.client.post("/api/v1/fees/structures", json=payload, headers=h)
        self.assertEqual(res.status_code, 201)
        created = res.json()
        self.assertEqual(created["name"], unique_name)
        self.assertEqual(created["amount"], 25000.0)

    # 4. FN-AC-06: Accountant Reconciles Cashier Shift (POST /api/v1/fees/cashier/shifts/{id}/reconcile)
    def test_fn_ac_06_accountant_reconcile_cashier_shift(self):
        # 1. Cashier opens a shift
        h_cashier = self.get_headers("cashier")
        # Ensure any open shift is closed or open new
        open_res = self.client.post("/api/v1/fees/cashier/shifts/open", json={
            "opening_balance": 1000.0,
            "notes": "Shift open for affirmative test"
        }, headers=h_cashier)
        if open_res.status_code == 201:
            shift_id = open_res.json()["id"]
        else:
            # Active shift exists, let's list/find it
            shifts_res = self.client.get("/api/v1/fees/cashier/shifts", headers=h_cashier)
            open_shifts = [s for s in shifts_res.json() if s.get("status") == "Open"]
            shift_id = open_shifts[0]["id"]

        # 2. Cashier closes the shift
        close_res = self.client.post(f"/api/v1/fees/cashier/shifts/{shift_id}/close", json={
            "actual_cash_counted": 1000.0,
            "notes": "Day end closing"
        }, headers=h_cashier)
        self.assertIn(close_res.status_code, [200, 400])

        # 3. Accountant reconciles the shift (Maker-Checker SoD)
        h_acct = self.get_headers("accountant")
        rec_res = self.client.post(f"/api/v1/fees/cashier/shifts/{shift_id}/reconcile", json={
            "reconcile_status": "Reconciled",
            "notes": "Affirmative verification by Supervisory Accountant"
        }, headers=h_acct)
        self.assertEqual(rec_res.status_code, 200)
        self.assertEqual(rec_res.json()["status"], "Reconciled")

    # 5. FN-CS-03: Cashier Searches Student Fee Ledger (GET /api/v1/fees/invoices/student/{id})
    def test_fn_cs_03_cashier_search_student_invoices(self):
        h = self.get_headers("cashier")
        res = self.client.get("/api/v1/fees/invoices/student/1", headers=h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("records", data)
        records = data["records"]
        self.assertIsInstance(records, list)
        self.assertGreater(len(records), 0)

    # 6. FN-CS-04: Cashier Prints Official Stamped Cash Receipt Slip (GET /api/v1/fees/payments/{id}/receipt)
    def test_fn_cs_04_cashier_print_official_receipt(self):
        h = self.get_headers("cashier")
        res = self.client.get("/api/v1/fees/payments/1/receipt", headers=h)
        self.assertEqual(res.status_code, 200)
        receipt = res.json()
        self.assertIn("receipt_number", receipt)
        self.assertEqual(receipt["receipt_title"], "OFFICIAL FEE PAYMENT RECEIPT")

if __name__ == "__main__":
    unittest.main()
