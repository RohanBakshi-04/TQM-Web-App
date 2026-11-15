import os
import sys
import unittest
from fastapi.testclient import TestClient

app_dir = os.path.abspath("Hostel Management System Web App")
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from backend.app.main import app

class TestTenFixesVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.tokens = {}

    def get_headers(self, username: str, password: str = "Password123!") -> dict:
        if username not in self.tokens:
            res = self.client.post("/api/v1/auth/login", json={"username_or_email": username, "password": password})
            self.assertEqual(res.status_code, 200, f"Login failed for {username}: {res.text}")
            token = res.json()["access_token"]
            self.tokens[username] = {"Authorization": f"Bearer {token}"}
        return self.tokens[username]

    def test_fix_01_plumber_inventory_scoping(self):
        """Verify Plumber only sees plumbing spares, never kitchen rations."""
        plumber_headers = self.get_headers("plumber")
        resp = self.client.get("/api/v1/inventory/items", headers=plumber_headers)
        self.assertEqual(resp.status_code, 200, resp.text)
        items = resp.json()
        self.assertGreater(len(items), 0, "Plumber should see plumbing items")
        for item in items:
            name = item["name"]
            cat_name = item.get("category_name", "")
            # Plumber must never see rice, dal, oil, eggs
            self.assertFalse(any(food in name.lower() for food in ["rice", "oil", "egg", "dal", "flour"]), f"Plumber saw food item: {name}")

        # Verify Super Admin sees all items
        admin_headers = self.get_headers("superadmin")
        resp_admin = self.client.get("/api/v1/inventory/items", headers=admin_headers)
        self.assertEqual(resp_admin.status_code, 200)
        all_items = resp_admin.json()
        self.assertGreater(len(all_items), len(items), "Super Admin must see all items")

    def test_fix_02_grievance_routing_target_authority(self):
        """Verify Student can file grievance with specific target_authority and admin retrieves it."""
        student_headers = self.get_headers("rohan")
        payload = {
            "title": "Bathroom tap dripping continuously in Room 101",
            "description": "The bathroom tap on floor 2 room 101 has a loose washer and is dripping water.",
            "category": "Plumbing",
            "severity": "Medium",
            "target_authority": "Maintenance Desk - Plumbing"
        }
        resp = self.client.post("/api/v1/complaints", json=payload, headers=student_headers)
        self.assertIn(resp.status_code, (200, 201), resp.text)
        created = resp.json()
        self.assertEqual(created.get("target_authority"), "Maintenance Desk - Plumbing")
        complaint_id = created["id"]

        # Admin oversight: verify warden sees complaint with target authority
        warden_headers = self.get_headers("warden")
        resp_list = self.client.get("/api/v1/complaints", headers=warden_headers)
        self.assertEqual(resp_list.status_code, 200, resp_list.text)
        items = resp_list.json()["items"]
        target_cmp = next((c for c in items if c["id"] == complaint_id), None)
        self.assertIsNotNone(target_cmp, "Warden should see the filed complaint")
        self.assertEqual(target_cmp["target_authority"], "Maintenance Desk - Plumbing")
        self.assertIsNotNone(target_cmp["student_name"])

    def test_fix_03_pwa_manifest_and_service_worker(self):
        """Verify PWA manifest and service worker are served with proper MIME types."""
        resp_manifest = self.client.get("/manifest.json")
        self.assertEqual(resp_manifest.status_code, 200, resp_manifest.text)
        self.assertIn("application/manifest+json", resp_manifest.headers.get("content-type", ""))
        manifest_data = resp_manifest.json()
        self.assertEqual(manifest_data["name"], "Hostel Management System - Enterprise TQM")
        self.assertEqual(manifest_data["display"], "standalone")

        resp_sw = self.client.get("/service-worker.js")
        self.assertEqual(resp_sw.status_code, 200, resp_sw.text)
        self.assertIn("javascript", resp_sw.headers.get("content-type", ""))
        self.assertIn("hms-tqm-cache", resp_sw.text)

    def test_fix_07_leadership_room_allocation_details(self):
        """Verify leadership can retrieve full allocation details (room, student, bed, fee status)."""
        warden_headers = self.get_headers("warden")
        resp = self.client.get("/api/v1/allocations?limit=100", headers=warden_headers)
        self.assertEqual(resp.status_code, 200, resp.text)
        allocations = resp.json()
        self.assertGreater(len(allocations), 0, "Warden should see allocations")
        first = allocations[0]
        required_fields = ["room_number", "bed_number", "student_name", "student_enrollment", "fee_status", "allocation_status"]
        for f in required_fields:
            self.assertIn(f, first, f"Missing field in allocation record: {f}")

    def test_fix_08_super_admin_total_visibility(self):
        """Verify Super Admin has total visibility across all domains."""
        admin_headers = self.get_headers("superadmin")
        routes_to_test = [
            "/api/v1/allocations",
            "/api/v1/complaints",
            "/api/v1/inventory/items",
            "/api/v1/inventory/dashboard",
            "/api/v1/fees/invoices",
            "/api/v1/attendance/summary",
            "/api/v1/leave",
            "/api/v1/visitors",
            "/api/v1/mess/menus",
            "/api/v1/admin/dashboards",
            "/api/v1/admin/users"
        ]
        for route in routes_to_test:
            r = self.client.get(route, headers=admin_headers)
            self.assertEqual(r.status_code, 200, f"Super Admin failed to access {route}: {r.status_code} {r.text}")

    def test_fix_09_clickable_metric_filtering(self):
        """Verify backend supports the query parameters driven by clicking metric blocks."""
        admin_headers = self.get_headers("superadmin")
        # Low stock query filter
        r_low = self.client.get("/api/v1/inventory/items?low_stock=true", headers=admin_headers)
        self.assertEqual(r_low.status_code, 200)
        for item in r_low.json():
            self.assertTrue(item["is_low_stock"])

        # Out of stock query filter
        r_out = self.client.get("/api/v1/inventory/items?status=Out_of_Stock", headers=admin_headers)
        self.assertEqual(r_out.status_code, 200)
        for item in r_out.json():
            self.assertTrue(item["quantity_in_stock"] == 0 or item["status"] == "Out_of_Stock")
