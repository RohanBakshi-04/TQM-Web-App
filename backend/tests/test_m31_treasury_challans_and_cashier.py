"""Unit and Integration Test Suite for Milestone 3.1:
Treasury, Bank Challans, Cashier Reconciliation, Fee Waivers & Gateway.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms), Zero Defect Production Gate
"""

import hashlib
import hmac
import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.main import app
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.services.auth_service import hash_password
from backend.app.services.treasury_service import GATEWAY_SECRET


class TestMilestone31TreasuryAndFinance(unittest.TestCase):
    """Exhaustive test suite for M3.1 treasury, challan, cashier shift and waiver operations."""

    challan_id = None
    shift_id = None

    @classmethod
    def setUpClass(cls):
        """Set up clean database fixtures with M1.1/M1.2/M2.1/M2.2 and M3.1 tables."""
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m31_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m31_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        initialize_database(conn)

        cls.client = TestClient(app)

        cls.cashier_email = "m31_cashier@hms.edu"
        cls.accountant_email = "m31_accountant@hms.edu"
        cls.student_email = "m31_student@hms.edu"
        cls.password = "Test@123456"

        cursor = conn.cursor()
        hashed = hash_password(cls.password)

        # 1. Create Cashier user
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (311, 'm31_cashier', ?, ?, 'salt31', 'Cashier', 'User', '9876543101', 1, 'Active')
        """, (cls.cashier_email, hashed))
        cls.cashier_id = 311

        # 2. Create Accountant user
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (312, 'm31_accountant', ?, ?, 'salt31', 'Accountant', 'Officer', '9876543102', 1, 'Active')
        """, (cls.accountant_email, hashed))
        cls.accountant_id = 312

        # 3. Create Student user & student record
        cursor.execute("""
            INSERT INTO users (id, username, email, password_hash, salt, first_name, last_name, phone, is_active, account_status)
            VALUES (313, 'm31_student', ?, ?, 'salt31', 'Student', 'Resident', '9876543103', 1, 'Active')
        """, (cls.student_email, hashed))
        cls.student_user_id = 313

        # Assign roles
        cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, (SELECT id FROM roles WHERE name = 'cashier'))", (cls.cashier_id,))
        cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, (SELECT id FROM roles WHERE name = 'accountant'))", (cls.accountant_id,))
        cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, (SELECT id FROM roles WHERE name = 'student'))", (cls.student_user_id,))

        # Ensure hostel
        cursor.execute("INSERT OR IGNORE INTO hostels (id, name, code, hostel_type) VALUES (91, 'Treasury Hostel', 'TH-91', 'Boys')")

        # Student record
        cursor.execute("""
            INSERT INTO students (id, student_id, user_id, first_name, last_name, email, phone, gender, branch, academic_year, admission_date, status)
            VALUES (91, 'STU-M31-01', ?, 'Student', 'Resident', ?, '9876543103', 'Male', 'Computer Science', '2026-2027', '2026-08-01', 'Active')
        """, (cls.student_user_id, cls.student_email))

        # Fee Structure
        cursor.execute("""
            INSERT INTO fee_structures (id, name, fee_category, amount, amount_paise, academic_year, payment_frequency, is_active)
            VALUES (91, 'Term 1 Hostel Fee', 'Hostel Accommodation Fee', 50000.0, 5000000, '2026-2027', 'Semester', 1)
        """)

        # Invoice
        cursor.execute("""
            INSERT INTO invoices (
                id, invoice_number, student_id, fee_structure_id, issue_date, due_date,
                total_amount, paid_amount, discount_amount, total_amount_paise, paid_amount_paise,
                discount_amount_paise, status
            ) VALUES (
                91, 'INV-M31-0001', 91, 91, '2026-11-01', '2026-12-01',
                50000.0, 0.0, 0.0, 5000000, 0, 0, 'Issued'
            )
        """)
        conn.commit()
        conn.close()

        # Login tokens
        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": cls.cashier_email, "password": cls.password})
        cls.cashier_token = res.json()["access_token"]

        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": cls.accountant_email, "password": cls.password})
        cls.accountant_token = res.json()["access_token"]

        res = cls.client.post("/api/v1/auth/login", json={"username_or_email": cls.student_email, "password": cls.password})
        cls.student_token = res.json()["access_token"]

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_generate_bank_challan(self):
        """Test generation of 3-part bank challan with student, bank, and institution copies."""
        headers = {"Authorization": f"Bearer {self.student_token}"}
        payload = {
            "invoice_id": 91,
            "bank_name": "State Bank of India",
            "expiry_days": 14
        }
        res = self.client.post("/api/v1/fees/challans", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertTrue(data["challan_number"].startswith("CHL-"))
        self.assertEqual(data["amount"], 50000.0)
        self.assertEqual(data["status"], "Generated")
        self.assertIn("copies", data)
        self.assertIn("student_copy", data["copies"])
        self.assertIn("bank_copy", data["copies"])
        self.assertIn("institution_copy", data["copies"])

        TestMilestone31TreasuryAndFinance.challan_id = data["id"]

    def test_02_verify_bank_challan_teller_payment(self):
        """Test cashier verification of teller-paid challan with bank scroll number."""
        headers = {"Authorization": f"Bearer {self.cashier_token}"}
        payload = {
            "bank_scroll_number": "SBI-SCROLL-88491",
            "paid_date": date.today().isoformat(),
            "notes": "Stamped and received at campus counter"
        }
        res = self.client.post(f"/api/v1/fees/challans/{self.challan_id}/verify", json=payload, headers=headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "Verified_Paid")
        self.assertEqual(data["bank_scroll_number"], "SBI-SCROLL-88491")

        # Verify invoice is now paid
        inv_res = self.client.get("/api/v1/fees/invoices/91", headers=headers)
        self.assertEqual(inv_res.status_code, 200)
        self.assertEqual(inv_res.json()["status"], "Paid")

    def test_03_prevent_double_challan_verification(self):
        """Verify duplicate verification on already paid challan is rejected."""
        headers = {"Authorization": f"Bearer {self.cashier_token}"}
        payload = {"bank_scroll_number": "SBI-SCROLL-DUP"}
        res = self.client.post(f"/api/v1/fees/challans/{self.challan_id}/verify", json=payload, headers=headers)
        self.assertEqual(res.status_code, 400)
        self.assertIn("already verified", res.json()["detail"].lower())

    def test_04_cashier_shift_lifecycle_and_variance(self):
        """Test cashier shift opening, cash counting, closing, and automatic variance calculation."""
        headers = {"Authorization": f"Bearer {self.cashier_token}"}

        # 1. Open shift with 500.00 float
        open_res = self.client.post("/api/v1/fees/cashier/shifts/open", json={"opening_balance": 500.0, "notes": "Morning float"}, headers=headers)
        self.assertEqual(open_res.status_code, 201)
        shift = open_res.json()
        self.assertEqual(shift["status"], "Open")
        self.assertEqual(shift["opening_balance"], 500.0)
        shift_id = shift["id"]

        # 2. Prevent opening another shift while one is open
        dup_res = self.client.post("/api/v1/fees/cashier/shifts/open", json={"opening_balance": 200.0}, headers=headers)
        self.assertEqual(dup_res.status_code, 400)
        self.assertIn("already has active open shift", dup_res.json()["detail"].lower())

        # 3. Close shift with slight cash discrepancy (counted 490 instead of 500)
        close_res = self.client.post(f"/api/v1/fees/cashier/shifts/{shift_id}/close", json={
            "actual_cash_counted": 490.0,
            "notes": "₹10 shortage noted"
        }, headers=headers)
        self.assertEqual(close_res.status_code, 200)
        closed_shift = close_res.json()
        self.assertEqual(closed_shift["status"], "Discrepancy_Flagged")
        self.assertEqual(closed_shift["variance"], -10.0)

        TestMilestone31TreasuryAndFinance.shift_id = shift_id

    def test_05_cashier_shift_reconciliation_sod(self):
        """Test Maker-Checker SoD on shift reconciliation (operating cashier cannot reconcile own shift)."""
        # Cashier attempts self-reconciliation -> Blocked by SoD
        cashier_headers = {"Authorization": f"Bearer {self.cashier_token}"}
        res_blocked = self.client.post(f"/api/v1/fees/cashier/shifts/{self.shift_id}/reconcile", json={
            "reconcile_status": "Reconciled",
            "notes": "Self auditing"
        }, headers=cashier_headers)
        self.assertEqual(res_blocked.status_code, 403)
        self.assertIn("sod violation", res_blocked.json()["detail"].lower())

        # Supervisory Accountant reconciles shift -> Allowed
        accountant_headers = {"Authorization": f"Bearer {self.accountant_token}"}
        res_ok = self.client.post(f"/api/v1/fees/cashier/shifts/{self.shift_id}/reconcile", json={
            "reconcile_status": "Reconciled",
            "notes": "Verified and shortage adjusted against cashier imprest"
        }, headers=accountant_headers)
        self.assertEqual(res_ok.status_code, 200)
        self.assertEqual(res_ok.json()["status"], "Reconciled")

    def test_06_fee_waiver_maker_checker_workflow(self):
        """Test fee waiver request, balance validation, SoD blockage, and independent approval."""
        # Create a fresh invoice with balance
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO invoices (
                    id, invoice_number, student_id, fee_structure_id, issue_date, due_date,
                    total_amount, paid_amount, discount_amount, total_amount_paise, paid_amount_paise,
                    discount_amount_paise, status
                ) VALUES (
                    92, 'INV-M31-0002', 91, 91, '2026-11-01', '2026-12-01',
                    20000.0, 0.0, 0.0, 2000000, 0, 0, 'Issued'
                )
            """)
            conn.commit()

        # 1. Staff submits waiver request
        accountant_headers = {"Authorization": f"Bearer {self.accountant_token}"}
        waiver_req = {
            "invoice_id": 92,
            "requested_amount": 5000.0,
            "waiver_category": "Financial_Hardship",
            "justification": "Parent loss of employment; BPL card provided"
        }
        res = self.client.post("/api/v1/fees/waivers", json=waiver_req, headers=accountant_headers)
        self.assertEqual(res.status_code, 201)
        waiver = res.json()
        self.assertEqual(waiver["status"], "Pending")
        self.assertEqual(waiver["requested_amount"], 5000.0)
        waiver_id = waiver["id"]

        # 2. SoD: Requesting accountant cannot self-approve
        self_res = self.client.post(f"/api/v1/fees/waivers/{waiver_id}/decision", json={
            "decision": "Approved",
            "decision_notes": "Self approved"
        }, headers=accountant_headers)
        self.assertEqual(self_res.status_code, 403)
        self.assertIn("sod violation", self_res.json()["detail"].lower())

        # 3. Super Admin logs in and approves waiver
        admin_res = self.client.post("/api/v1/auth/login", json={"username_or_email": "superadmin", "password": "Password123!"})
        admin_headers = {"Authorization": f"Bearer {admin_res.json()['access_token']}"}

        dec_res = self.client.post(f"/api/v1/fees/waivers/{waiver_id}/decision", json={
            "decision": "Approved",
            "decision_notes": "Reviewed hardship proof and approved waiver"
        }, headers=admin_headers)
        self.assertEqual(dec_res.status_code, 200)
        self.assertEqual(dec_res.json()["status"], "Approved")

        # Verify discount applied to invoice
        inv_res = self.client.get("/api/v1/fees/invoices/92", headers=admin_headers)
        self.assertEqual(inv_res.status_code, 200)
        self.assertEqual(inv_res.json()["discount_amount"], 5000.0)

    def test_07_payment_gateway_order_and_hmac_capture(self):
        """Test online payment gateway order initiation, signature verification, and invoice settlement."""
        student_headers = {"Authorization": f"Bearer {self.student_token}"}

        # 1. Create gateway checkout order
        order_res = self.client.post("/api/v1/fees/gateway/order", json={"invoice_id": 92}, headers=student_headers)
        self.assertEqual(order_res.status_code, 201)
        order = order_res.json()
        self.assertEqual(order["amount"], 15000.0)  # 20000 - 5000 waiver = 15000 due
        self.assertEqual(order["status"], "Created")
        order_id = order["order_id"]

        # 2. Tampered signature rejected
        bad_capture = {
            "order_id": order_id,
            "gateway_payment_id": "pay_test_991823",
            "gateway_signature": "tampered_invalid_hex_signature"
        }
        res_bad = self.client.post("/api/v1/fees/gateway/capture", json=bad_capture, headers=student_headers)
        self.assertEqual(res_bad.status_code, 400)
        self.assertIn("signature mismatch", res_bad.json()["detail"].lower())

        # 3. Valid HMAC-SHA256 signature accepted
        payment_id = "pay_test_991823"
        valid_sig = hmac.new(
            GATEWAY_SECRET.encode("utf-8"),
            f"{order_id}|{payment_id}".encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        good_capture = {
            "order_id": order_id,
            "gateway_payment_id": payment_id,
            "gateway_signature": valid_sig
        }
        res_good = self.client.post("/api/v1/fees/gateway/capture", json=good_capture, headers=student_headers)
        self.assertEqual(res_good.status_code, 200)
        self.assertEqual(res_good.json()["status"], "Captured")

        # 4. Verify invoice is now fully settled
        inv_res = self.client.get("/api/v1/fees/invoices/92", headers=student_headers)
        self.assertEqual(inv_res.status_code, 200)
        self.assertEqual(inv_res.json()["status"], "Paid")

    def test_08_negative_authorization_checks(self):
        """Verify student cannot verify challans, close cashier shifts, or approve waivers."""
        student_headers = {"Authorization": f"Bearer {self.student_token}"}

        # Student cannot verify challan
        res1 = self.client.post("/api/v1/fees/challans/1/verify", json={"bank_scroll_number": "SBI-1"}, headers=student_headers)
        self.assertEqual(res1.status_code, 403)

        # Student cannot open cashier shift
        res2 = self.client.post("/api/v1/fees/cashier/shifts/open", json={"opening_balance": 100.0}, headers=student_headers)
        self.assertEqual(res2.status_code, 403)

        # Student cannot approve fee waiver
        res3 = self.client.post("/api/v1/fees/waivers/1/decision", json={"decision": "Approved", "decision_notes": "Approved by authority"}, headers=student_headers)
        self.assertEqual(res3.status_code, 403)


if __name__ == "__main__":
    unittest.main()
