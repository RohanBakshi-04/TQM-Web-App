"""Regression test suite for DEF-002 and DEF-006: Financial Data Authorization & Isolation.
Verifies that bank challans, cashier shifts, and fee waiver requests are strictly protected
against unauthorized access, privilege escalation, cross-role leaks, and student IDOR.
"""

import os
import unittest
from typing import Dict, Any
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.main import app

class TestDEF002FinancialAuthorization(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

        def login(username: str) -> Dict[str, str]:
            res = cls.client.post("/api/v1/auth/login", json={"username_or_email": username, "password": "Password123!"})
            assert res.status_code == 200, f"Login failed for {username}: {res.text}"
            return {"Authorization": f"Bearer {res.json()['access_token']}"}

        cls.superadmin_h = login("superadmin")
        cls.accountant_h = login("accountant")
        cls.warden_h = login("warden")
        cls.security_guard_h = login("security")
        cls.security_supervisor_h = login("secsupervisor")
        cls.student_rohan_h = login("rohan") # student_id = 1

    def test_01_unauthenticated_requests_blocked(self):
        """Unauthenticated requests to financial endpoints return 401 Unauthorized."""
        endpoints = [
            "/api/v1/fees/challans",
            "/api/v1/fees/challans/1",
            "/api/v1/fees/cashier/shifts",
            "/api/v1/fees/cashier/shifts/1",
            "/api/v1/fees/waivers",
            "/api/v1/fees/waivers/1",
        ]
        for ep in endpoints:
            res = self.client.get(ep)
            self.assertEqual(res.status_code, 401, f"Expected 401 for unauthenticated {ep}, got {res.status_code}")

    def test_02_security_guard_blocked_from_all_financial_records(self):
        """Security Guard must be rejected with 403 Forbidden on all financial routes."""
        endpoints = [
            "/api/v1/fees/challans",
            "/api/v1/fees/challans/1",
            "/api/v1/fees/cashier/shifts",
            "/api/v1/fees/cashier/shifts/1",
            "/api/v1/fees/waivers",
            "/api/v1/fees/waivers/1",
        ]
        for ep in endpoints:
            res = self.client.get(ep, headers=self.security_guard_h)
            self.assertEqual(res.status_code, 403, f"Security Guard accessed {ep}: got {res.status_code}")

    def test_03_security_supervisor_blocked_from_all_financial_records(self):
        """Security Supervisor must be rejected with 403 Forbidden on all financial routes."""
        endpoints = [
            "/api/v1/fees/challans",
            "/api/v1/fees/challans/1",
            "/api/v1/fees/cashier/shifts",
            "/api/v1/fees/cashier/shifts/1",
            "/api/v1/fees/waivers",
            "/api/v1/fees/waivers/1",
        ]
        for ep in endpoints:
            res = self.client.get(ep, headers=self.security_supervisor_h)
            self.assertEqual(res.status_code, 403, f"Security Supervisor accessed {ep}: got {res.status_code}")

    def test_04_warden_blocked_from_treasury_shifts_and_challans(self):
        """Warden is restricted to operational residential records and cannot view cashier shifts."""
        res_shift = self.client.get("/api/v1/fees/cashier/shifts", headers=self.warden_h)
        self.assertEqual(res_shift.status_code, 403, f"Warden accessed cashier shifts: {res_shift.status_code}")

        res_chl = self.client.get("/api/v1/fees/challans", headers=self.warden_h)
        self.assertEqual(res_chl.status_code, 403, f"Warden accessed challans without treasury authority: {res_chl.status_code}")

    def test_05_student_cannot_access_cashier_shifts(self):
        """Student cannot query cashier register shifts or cash drawer balances."""
        res = self.client.get("/api/v1/fees/cashier/shifts", headers=self.student_rohan_h)
        self.assertEqual(res.status_code, 403, f"Student accessed cashier shifts: {res.status_code}")

    def test_06_student_cannot_access_other_students_challan(self):
        """Student IDOR Defense: Rohan (ID 1) cannot query a challan belonging to student 2."""
        # Query challan by ID for another student if exists
        with get_db_connection() as conn:
            cursor = conn.cursor()
            other_chl = cursor.execute("SELECT id, student_id FROM bank_challans WHERE student_id != 1 LIMIT 1").fetchone()

        if other_chl:
            res = self.client.get(f"/api/v1/fees/challans/{other_chl['id']}", headers=self.student_rohan_h)
            self.assertEqual(res.status_code, 403, f"Student accessed other student's challan #{other_chl['id']}")

    def test_07_invalid_or_tampered_token_rejected(self):
        """Tampered or forged JWT Bearer tokens return 401 Unauthorized."""
        tampered_headers = {"Authorization": self.accountant_h["Authorization"] + "_tampered"}
        res = self.client.get("/api/v1/fees/challans", headers=tampered_headers)
        self.assertEqual(res.status_code, 401)

    def test_08_authorized_accountant_can_access_financial_records(self):
        """Authorized Accountant receives HTTP 200 on challans and shifts."""
        res_chl = self.client.get("/api/v1/fees/challans", headers=self.accountant_h)
        self.assertEqual(res_chl.status_code, 200)

        res_shifts = self.client.get("/api/v1/fees/cashier/shifts", headers=self.accountant_h)
        self.assertEqual(res_shifts.status_code, 200)

    def test_09_authorized_student_can_access_own_challans_only(self):
        """Authorized Student receives HTTP 200 on /fees/challans automatically scoped to self."""
        res = self.client.get("/api/v1/fees/challans", headers=self.student_rohan_h)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        for item in data:
            self.assertEqual(item.get("student_id"), 1, "Challan list leaked another student's record!")

    def test_10_student_cannot_generate_challan_for_others_invoice(self):
        """Student cannot generate a bank challan for an invoice not owned by them."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            other_inv = cursor.execute("SELECT id, student_id FROM invoices WHERE student_id != 1 AND status = 'Pending' LIMIT 1").fetchone()

        if other_inv:
            res = self.client.post(
                "/api/v1/fees/challans",
                json={"invoice_id": other_inv["id"], "bank_name": "State Bank of India"},
                headers=self.student_rohan_h
            )
            self.assertEqual(res.status_code, 403, "Student was able to generate challan for another student's invoice!")

if __name__ == "__main__":
    unittest.main()
