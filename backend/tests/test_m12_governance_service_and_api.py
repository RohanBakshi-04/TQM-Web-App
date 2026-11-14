"""Automated Test Suite for M1.2 Institutional Governance & Administrative Management.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Operational Governance & Fast Response
Milestone: M1.2 - Institutional Governance & Administrative Management
"""

import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import datetime

from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from backend.app.services.governance_service import GovernanceService


class TestM12InstitutionalGovernance(unittest.TestCase):
    """Rigorous verification suite for M1.2 Institutional Governance modules."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m12_test_")
        cls.db_path = os.path.join(cls.temp_dir, "m12_test.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        initialize_database(conn, seed=True)
        conn.close()

        cls.client = TestClient(app)

        # Authenticate superadmin
        resp = cls.client.post("/api/v1/auth/login", json={
            "username_or_email": "superadmin",
            "password": "Password123!"
        })
        assert resp.status_code == 200, f"Login failed: {resp.text}"
        cls.superadmin_token = resp.json()["access_token"]
        cls.superadmin_headers = {"Authorization": f"Bearer {cls.superadmin_token}"}

        # Authenticate warden
        resp = cls.client.post("/api/v1/auth/login", json={
            "username_or_email": "warden",
            "password": "Password123!"
        })
        assert resp.status_code == 200, f"Login failed: {resp.text}"
        cls.warden_token = resp.json()["access_token"]
        cls.warden_headers = {"Authorization": f"Bearer {cls.warden_token}"}

        # Authenticate student (unauthorized for admin governance)
        resp = cls.client.post("/api/v1/auth/login", json={
            "username_or_email": "rohan",
            "password": "Password123!"
        })
        assert resp.status_code == 200, f"Login failed: {resp.text}"
        cls.student_token = resp.json()["access_token"]
        cls.student_headers = {"Authorization": f"Bearer {cls.student_token}"}

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    # =========================================================================
    # TEST 1: SCHEMA MIGRATION 025 INTEGRITY
    # =========================================================================

    def test_01_migration_025_schema_and_sod_rules(self):
        """Verify Migration 025 tables, indexes, constraints, and Maker-Checker SoD rule."""
        with get_db_connection() as conn:
            cur = conn.cursor()

            # Verify tables exist
            m12_tables = [
                "institutional_leadership_assignments",
                "institutional_staff_assignments",
                "governance_policies",
                "governance_policy_versions",
                "institutional_configs",
                "institutional_calendar_events",
                "governance_inspections",
                "inspection_corrective_actions"
            ]
            for t in m12_tables:
                cur.execute(f"SELECT COUNT(*) FROM {t};")
                self.assertIsNotNone(cur.fetchone())

            # Verify SoD Policy Maker-Checker rule
            cur.execute("SELECT * FROM separation_of_duties_rules WHERE rule_code = 'SOD_POLICY_MAKER_CHECKER';")
            sod = cur.fetchone()
            self.assertIsNotNone(sod, "SOD_POLICY_MAKER_CHECKER rule must be registered")
            self.assertEqual(sod["enforcement_level"], "Strict")

            # Verify PRAGMA foreign_key_check and integrity_check
            fk = conn.execute("PRAGMA foreign_key_check;").fetchall()
            self.assertEqual(len(fk), 0, f"Foreign key violations found: {fk}")

            integ = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            self.assertEqual(integ, "ok")

    # =========================================================================
    # TEST 2: INSTITUTIONAL HIERARCHY & TELEMETRY
    # =========================================================================

    def test_02_hierarchy_summary_and_status(self):
        """Verify institutional summary, tree hierarchy traversal, and status updates."""
        # 1. Summary
        resp = self.client.get("/api/v1/governance/summary", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(data["institutions_count"], 1)
        self.assertGreaterEqual(data["campuses_count"], 1)
        self.assertGreaterEqual(data["hostels_count"], 1)
        self.assertGreaterEqual(data["departments_count"], 1)

        # 2. Hierarchy Tree
        resp = self.client.get("/api/v1/governance/hierarchy?institution_id=1", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        tree = resp.json()
        self.assertEqual(tree["id"], 1)
        self.assertIn("campuses", tree)
        self.assertGreaterEqual(len(tree["campuses"]), 1)
        first_campus = tree["campuses"][0]
        self.assertIn("hostels", first_campus)

        # 3. Status Transition
        resp = self.client.patch("/api/v1/governance/institutions/1/status", json={
            "is_active": 1,
            "reason": "Routine accreditation verification"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["is_active"], 1)

        # 4. Activity Audit Trail
        resp = self.client.get("/api/v1/governance/institutions/1/activity", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        activities = resp.json()
        self.assertIsInstance(activities, list)
        self.assertTrue(any(a["action"] == "institution.status.update" for a in activities))

    # =========================================================================
    # TEST 3: LEADERSHIP MANAGEMENT & EXCLUSIVITY
    # =========================================================================

    def test_03_leadership_appointment_exclusivity_and_replacement(self):
        """Verify leadership appointment, exclusive seat retirement, and replacement workflow."""
        # 1. Appoint Chief Warden on Hostel 1
        resp = self.client.post("/api/v1/governance/leadership", json={
            "entity_type": "hostel",
            "entity_id": 1,
            "user_id": 3, # warden
            "position_title": "Chief Warden",
            "role_code": "CHIEF_WARDEN",
            "start_date": "2026-01-01",
            "is_exclusive": 1,
            "notes": "Initial appointment for term"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 201)
        app1 = resp.json()
        self.assertEqual(app1["appointment_status"], "Active")
        app1_id = app1["id"]

        # 2. Appoint second Chief Warden with exclusivity -> First must be retired with status 'Replaced'
        resp = self.client.post("/api/v1/governance/leadership", json={
            "entity_type": "hostel",
            "entity_id": 1,
            "user_id": 1, # superadmin as acting
            "position_title": "Chief Warden",
            "role_code": "CHIEF_WARDEN",
            "start_date": "2026-06-01",
            "is_exclusive": 1,
            "notes": "Succession appointment"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 201)
        app2 = resp.json()
        app2_id = app2["id"]

        # Check that app1 was replaced
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT appointment_status, termination_reason FROM institutional_leadership_assignments WHERE id = ?;", (app1_id,))
            row = cur.fetchone()
            self.assertEqual(row["appointment_status"], "Replaced")
            self.assertIn("Replaced", row["termination_reason"])

        # 3. Replace app2 explicitly via /replace endpoint
        resp = self.client.post(f"/api/v1/governance/leadership/{app2_id}/replace", json={
            "new_user_id": 3,
            "start_date": "2026-09-01",
            "replacement_reason": "End of interim assignment"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        app3 = resp.json()
        self.assertEqual(app3["appointment_status"], "Active")

        # 4. Terminate appointment
        resp = self.client.delete(f"/api/v1/governance/leadership/{app3['id']}?reason=Rotational+transfer", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["appointment_status"], "Terminated")

    # =========================================================================
    # TEST 4: STAFF ASSIGNMENT & TRANSFER
    # =========================================================================

    def test_04_staff_assignment_and_transfer(self):
        """Verify staff assignment, transfer between entities, and termination."""
        # 1. Assign staff to Campus 1
        resp = self.client.post("/api/v1/governance/staff", json={
            "user_id": 2, # hostel_admin
            "entity_type": "campus",
            "entity_id": 1,
            "designation": "Campus Liaison Officer",
            "assignment_type": "Primary",
            "start_date": "2026-02-01"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 201)
        staff1 = resp.json()
        staff1_id = staff1["id"]
        self.assertEqual(staff1["status"], "Active")

        # 2. Transfer staff to Hostel 1
        resp = self.client.post(f"/api/v1/governance/staff/{staff1_id}/transfer", json={
            "target_entity_type": "hostel",
            "target_entity_id": 1,
            "new_designation": "Hostel Operations Specialist",
            "transfer_reason": "Operational rebalance"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        staff2 = resp.json()
        self.assertEqual(staff2["status"], "Active")
        self.assertEqual(staff2["entity_type"], "hostel")

        # Verify old staff record is Transferred
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT status FROM institutional_staff_assignments WHERE id = ?;", (staff1_id,))
            self.assertEqual(cur.fetchone()["status"], "Transferred")

        # 3. Terminate staff assignment
        resp = self.client.delete(f"/api/v1/governance/staff/{staff2['id']}?reason=Assignment+completed", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Terminated")

    # =========================================================================
    # TEST 5: GOVERNANCE POLICY LIFECYCLE & MAKER-CHECKER SoD ENFORCEMENT
    # =========================================================================

    def test_05_policy_lifecycle_and_maker_checker_sod(self):
        """Verify policy draft, submit, Maker-Checker self-approval block, approval, and publish."""
        # 1. Author (warden, id=3) creates policy draft
        resp = self.client.post("/api/v1/governance/policies", json={
            "title": "Night Curfew and Quiet Hours Regulation",
            "category": "Hostel_Standards",
            "content": "All residents must observe quiet hours between 22:00 and 06:00.",
            "description": "Standard hostel quiet hours policy",
            "scope_type": "hostel",
            "scope_id": "1",
            "effective_date": "2026-09-01"
        }, headers=self.warden_headers)
        self.assertEqual(resp.status_code, 201)
        policy = resp.json()
        policy_id = policy["id"]
        self.assertEqual(policy["status"], "Draft")
        self.assertEqual(policy["author_user_id"], 3)

        # 2. Submit policy for review
        resp = self.client.post(f"/api/v1/governance/policies/{policy_id}/submit", headers=self.warden_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Submitted")

        # 3. CRITICAL: Maker-Checker Enforcement - Author (warden) CANNOT approve their own policy!
        resp = self.client.post(f"/api/v1/governance/policies/{policy_id}/approve", json={
            "notes": "Attempting self-approval"
        }, headers=self.warden_headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Maker-Checker Violation", resp.json()["detail"])

        # 4. Independent approver (superadmin, id=1) approves policy -> Success
        resp = self.client.post(f"/api/v1/governance/policies/{policy_id}/approve", json={
            "notes": "Approved by Institutional Board"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Approved")

        # 5. Publish policy -> Active + Immutable version snapshot recorded
        resp = self.client.post(f"/api/v1/governance/policies/{policy_id}/publish", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Active")
        self.assertEqual(len(resp.json()["versions"]), 1)
        self.assertEqual(resp.json()["versions"][0]["version_number"], 1)

        # 6. Revise policy -> Bumps to version 2 in Draft
        resp = self.client.post(f"/api/v1/governance/policies/{policy_id}/revise", json={
            "new_content": "Quiet hours updated: 22:30 to 06:00.",
            "change_summary": "Extended study hall privileges by 30 minutes"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        revised = resp.json()
        self.assertEqual(revised["version_number"], 2)
        self.assertEqual(revised["status"], "Draft")
        # Prior approved version preserved
        self.assertEqual(len(revised["versions"]), 1)

        # 7. Archive policy
        resp = self.client.post(f"/api/v1/governance/policies/{policy_id}/archive", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Archived")

    # =========================================================================
    # TEST 6: HIERARCHICAL CONFIGURATION INHERITANCE
    # =========================================================================

    def test_06_configuration_inheritance_resolution(self):
        """Verify 4-tier configuration cascade: Department -> Hostel -> Campus -> Institution -> Default."""
        key = "curfew_grace_minutes"

        # 1. Set at Institution level (default fallback)
        self.client.post("/api/v1/governance/configs", json={
            "scope_type": "institution",
            "scope_id": "1",
            "config_key": key,
            "config_value": "15",
            "is_secret": 0
        }, headers=self.superadmin_headers)

        # Effective resolution for unconfigured campus falls back to institution: "15"
        resp = self.client.get(f"/api/v1/governance/configs/effective?key={key}&campus_id=2", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["effective_value"], "15")
        self.assertEqual(resp.json()["resolved_scope"], "institution")
        self.assertFalse(resp.json()["is_override"])

        # 2. Set override at Campus level: "20"
        self.client.post("/api/v1/governance/configs", json={
            "scope_type": "campus",
            "scope_id": "2",
            "config_key": key,
            "config_value": "20",
            "is_secret": 0
        }, headers=self.superadmin_headers)

        resp = self.client.get(f"/api/v1/governance/configs/effective?key={key}&campus_id=2", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["effective_value"], "20")
        self.assertEqual(resp.json()["resolved_scope"], "campus")
        self.assertTrue(resp.json()["is_override"])

        # 3. Set override at Hostel level: "25"
        self.client.post("/api/v1/governance/configs", json={
            "scope_type": "hostel",
            "scope_id": "3",
            "config_key": key,
            "config_value": "25",
            "is_secret": 0
        }, headers=self.superadmin_headers)

        resp = self.client.get(f"/api/v1/governance/configs/effective?key={key}&hostel_id=3&campus_id=2", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["effective_value"], "25")
        self.assertEqual(resp.json()["resolved_scope"], "hostel")

        # 4. Set override at Department level: "5"
        self.client.post("/api/v1/governance/configs", json={
            "scope_type": "department",
            "scope_id": "4",
            "config_key": key,
            "config_value": "5",
            "is_secret": 0
        }, headers=self.superadmin_headers)

        resp = self.client.get(f"/api/v1/governance/configs/effective?key={key}&department_id=4&hostel_id=3&campus_id=2", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["effective_value"], "5")
        self.assertEqual(resp.json()["resolved_scope"], "department")

        # 5. Non-existent key falls back to system_default
        resp = self.client.get("/api/v1/governance/configs/effective?key=unknown_custom_key&default=standard_val", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["effective_value"], "standard_val")
        self.assertEqual(resp.json()["resolved_scope"], "system_default")

    # =========================================================================
    # TEST 7: ADMINISTRATIVE CALENDAR
    # =========================================================================

    def test_07_calendar_event_scheduling(self):
        """Verify scheduling, updating, and cancelling administrative calendar events."""
        resp = self.client.post("/api/v1/governance/calendar", json={
            "title": "Annual Hostel Fire Safety & Emergency Evacuation Drill",
            "category": "Inspection_Date",
            "start_time": "2026-10-15 10:00:00",
            "end_time": "2026-10-15 12:00:00",
            "scope_type": "hostel",
            "scope_id": "1",
            "description": "Mandatory campus-wide evacuation drill with fire department"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 201)
        event = resp.json()
        event_id = event["id"]
        self.assertEqual(event["status"], "Scheduled")

        # List events
        resp = self.client.get("/api/v1/governance/calendar?scope_type=hostel&scope_id=1", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(len(resp.json()), 1)

        # Update event
        resp = self.client.put(f"/api/v1/governance/calendar/{event_id}", json={
            "status": "In_Progress"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "In_Progress")

        # Delete event
        resp = self.client.delete(f"/api/v1/governance/calendar/{event_id}", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)

    # =========================================================================
    # TEST 8: INSPECTION & COMPLIANCE FRAMEWORK
    # =========================================================================

    def test_08_inspection_and_corrective_action_workflow(self):
        """Verify scheduled inspection, recording checklist findings, auto-action generation, and closure."""
        # 1. Schedule inspection
        resp = self.client.post("/api/v1/governance/inspections", json={
            "title": "Hostel Block A Comprehensive Hygiene & Safety Audit",
            "category": "Hostel_Sanitation",
            "scope_type": "hostel",
            "scope_id": "1",
            "scheduled_date": "2026-11-20",
            "lead_inspector_user_id": 1,
            "checklist": [
                {"item": "Water filter cartridges replaced", "status": "Pending"},
                {"item": "Fire exits unblocked and illuminated", "status": "Pending"},
                {"item": "First aid box fully stocked", "status": "Pending"}
            ]
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 201)
        insp = resp.json()
        insp_id = insp["id"]
        self.assertEqual(insp["status"], "Scheduled")

        # 2. Record findings: 2 pass, 1 fails -> generates corrective action
        resp = self.client.post(f"/api/v1/governance/inspections/{insp_id}/findings", json={
            "checklist_results": [
                {"item": "Water filter cartridges replaced", "status": "Passed"},
                {"item": "Fire exits unblocked and illuminated", "status": "Failed", "severity": "High"},
                {"item": "First aid box fully stocked", "status": "Passed"}
            ],
            "overall_remarks": "Minor deficiency observed in fire exit corridor B"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        findings = resp.json()
        self.assertEqual(findings["status"], "Findings_Identified")
        self.assertEqual(findings["score_percent"], 66.7)
        self.assertEqual(len(findings["corrective_actions"]), 1)

        action_id = findings["corrective_actions"][0]["id"]

        # 3. Remediate and verify corrective action
        resp = self.client.patch(f"/api/v1/governance/inspections/actions/{action_id}", json={
            "status": "Verified",
            "remediation_notes": "Obstruction removed and exit light repaired by maintenance team"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Verified")

        # 4. Formally close inspection
        resp = self.client.post(f"/api/v1/governance/inspections/{insp_id}/close?remarks=All+deficiencies+cleared", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Verified_Closed")

    # =========================================================================
    # TEST 9: SECURITY & RBAC AUTHORIZATION
    # =========================================================================

    def test_09_rbac_unauthorized_access_rejection(self):
        """Verify unauthorized roles (e.g. student) cannot mutate governance entities (403 Forbidden)."""
        # Student cannot appoint leaders
        resp = self.client.post("/api/v1/governance/leadership", json={
            "entity_type": "hostel",
            "entity_id": 1,
            "user_id": 3,
            "position_title": "Rogue Leader",
            "role_code": "CHIEF_WARDEN",
            "start_date": "2026-01-01"
        }, headers=self.student_headers)
        self.assertEqual(resp.status_code, 403)

        # Student cannot approve policies
        resp = self.client.post("/api/v1/governance/policies/1/approve", json={}, headers=self.student_headers)
        self.assertEqual(resp.status_code, 403)

        # Student cannot schedule inspections
        resp = self.client.post("/api/v1/governance/inspections", json={
            "title": "Unauthorized Audit",
            "category": "Hostel_Sanitation",
            "scope_type": "hostel",
            "scope_id": "1",
            "scheduled_date": "2026-11-20",
            "lead_inspector_user_id": 1
        }, headers=self.student_headers)
        self.assertEqual(resp.status_code, 403)

        # Unauthenticated request rejected with 401
        resp = self.client.get("/api/v1/governance/summary")
        self.assertEqual(resp.status_code, 401)

    # =========================================================================
    # TEST 10: ADVANCED POLICY LIFECYCLE (REJECTION, REVISION, SUPERSESSION, ARCHIVAL)
    # =========================================================================

    def test_10_advanced_policy_lifecycle_and_concurrent_maker_checker(self):
        """Test full policy state machine: Draft -> Submitted -> Rejected -> Draft -> Submitted -> Approved -> Active -> Superseded -> Archived, plus concurrent Maker-Checker."""
        # 1. Author (warden, id=3) creates policy
        resp = self.client.post("/api/v1/governance/policies", json={
            "title": "Mess Food Hygiene Standards 2026",
            "category": "Mess_Admin",
            "content": "All kitchen staff must wear hairnets and gloves.",
            "description": "Hygiene standards for hostel mess",
            "scope_type": "institution",
            "scope_id": "1",
            "effective_date": "2026-10-01"
        }, headers=self.warden_headers)
        self.assertEqual(resp.status_code, 201)
        p_id = resp.json()["id"]

        # 2. Submit policy
        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/submit", headers=self.warden_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Submitted")

        # 3. Independent reviewer rejects policy
        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/reject", json={
            "notes": "Please specify temperature guidelines for cooked food."
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        rejected = resp.json()
        self.assertEqual(rejected["status"], "Draft")
        self.assertIn("Rejected: Please specify", rejected["change_summary"])

        # 4. Author updates policy and resubmits
        resp = self.client.put(f"/api/v1/governance/policies/{p_id}", json={
            "content": "All kitchen staff must wear hairnets and gloves. Hot food must be held at 60C or higher."
        }, headers=self.warden_headers)
        self.assertEqual(resp.status_code, 200)

        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/submit", headers=self.warden_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Submitted")

        # 5. Concurrent Maker-Checker race verification
        # 10 concurrent requests from author attempting self-approval must all fail (400)
        import concurrent.futures
        def attempt_self_approval():
            return self.client.post(f"/api/v1/governance/policies/{p_id}/approve", json={"notes": "Race"}, headers=self.warden_headers).status_code

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            results = list(ex.map(lambda _: attempt_self_approval(), range(5)))
        self.assertTrue(all(code == 400 for code in results), "All self-approval race attempts must be blocked with 400")

        # 6. Approver approves and publishes policy
        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/approve", json={"notes": "Looks good"}, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Approved")

        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/publish", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Active")

        # 7. Create policy 2 and supersede policy 1
        resp = self.client.post("/api/v1/governance/policies", json={
            "title": "Mess Food Hygiene Standards 2027 (Revised)",
            "category": "Mess_Admin",
            "content": "Updated guidelines for 2027.",
            "scope_type": "institution",
            "scope_id": "1"
        }, headers=self.superadmin_headers)
        p2_id = resp.json()["id"]

        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/supersede?superseding_policy_id={p2_id}", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Superseded")
        self.assertEqual(resp.json()["superseded_by_policy_id"], p2_id)

        # 8. Formal Archival
        resp = self.client.post(f"/api/v1/governance/policies/{p_id}/archive", json={"notes": "Historical record retained"}, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Archived")

    # =========================================================================
    # TEST 11: INSTITUTIONAL NOTICES LIFECYCLE, AUDIENCE & ACKNOWLEDGEMENT
    # =========================================================================

    def test_11_institutional_notices_full_lifecycle(self):
        """Verify institutional notices creation, scheduling, audience filtering, acknowledgement, and archiving."""
        # 1. Superadmin creates scheduled notice
        resp = self.client.post("/api/v1/announcements", json={
            "title": "Water Tank Maintenance Notice",
            "content": "Water supply will be suspended on Saturday 10:00 - 14:00.",
            "category": "Maintenance Notice",
            "priority": "High",
            "target_audience": "Hostel Residents",
            "target_hostel_id": 1,
            "status": "Draft"
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 201)
        notice = resp.json()
        n_id = notice["id"]

        # 2. Update notice fields
        resp = self.client.put(f"/api/v1/announcements/{n_id}", json={
            "title": "Water Tank Maintenance Notice (Updated)",
            "content": "Water supply suspended 09:00 - 13:00."
        }, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["title"], "Water Tank Maintenance Notice (Updated)")

        # 3. Publish notice
        resp = self.client.post(f"/api/v1/announcements/{n_id}/publish", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Published")

        # 4. Student reads and acknowledges notice
        resp = self.client.post(f"/api/v1/announcements/{n_id}/acknowledge", headers=self.student_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("acknowledged", resp.json()["message"])

        # 5. Admin inspects acknowledgement views
        resp = self.client.get(f"/api/v1/announcements/{n_id}/views", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        views = resp.json()
        self.assertGreaterEqual(len(views), 1)

        # 6. Archive notice
        resp = self.client.post(f"/api/v1/announcements/{n_id}/archive", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Archived")

    # =========================================================================
    # TEST 12: HIERARCHY DELETION RESTRICTIONS & SCOPE INTEGRITY
    # =========================================================================

    def test_12_hierarchy_deletion_restrictions_and_tampering(self):
        """Verify foreign-key ON DELETE RESTRICT on hierarchy and invalid scope combinations."""
        # 1. Attempting to delete institution with existing campus must be rejected
        with get_db_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute("DELETE FROM institutions WHERE id = 1;")
                conn.commit()
                deleted = True
            except sqlite3.IntegrityError:
                conn.rollback()
                deleted = False
            self.assertFalse(deleted, "Deleting institution with child campuses must violate foreign key restrict")

        # 2. Scope tampering with non-existent IDs
        resp = self.client.get("/api/v1/governance/configs/effective?key=curfew_hour&entity_type=hostel&entity_id=99999", headers=self.superadmin_headers)
        # Should cleanly return fallback institution default or 200 without crashing
        self.assertIn(resp.status_code, (200, 404))

    # =========================================================================
    # TEST 13: COMPREHENSIVE POLICY LIFECYCLE FSM & ALIAS RECONCILIATION
    # =========================================================================

    def test_13_policy_under_review_and_full_lifecycle_state_machine(self):
        """Authoritative test of full state machine: Draft -> Submitted -> Under_Review -> Approved -> Active -> Superseded -> Archived, plus Published alias handling."""
        # 1. Author (warden, id=3) creates draft policy
        resp = self.client.post("/api/v1/governance/policies", json={
            "title": "Comprehensive Campus Safety Code 2026",
            "category": "Emergency_Procedures",
            "content": "Mandatory safety protocols and fire extinguisher locations for all resident blocks.",
            "description": "Standardized safety code",
            "scope_type": "institution",
            "scope_id": "1",
            "effective_date": "2026-12-01"
        }, headers=self.warden_headers)
        self.assertEqual(resp.status_code, 201)
        pol_id = resp.json()["id"]

        # 2. Invalid Transition: Draft cannot jump directly to Under_Review (must be Submitted first)
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/review", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Only 'Submitted' policies can be put Under_Review", resp.json()["detail"])

        # 3. Submit policy (Draft -> Submitted)
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/submit", headers=self.warden_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Submitted")

        # 4. Maker-Checker SoD Violation: Author cannot claim review of their own policy
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/review", headers=self.warden_headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("SOD_POLICY_MAKER_CHECKER", resp.json()["detail"])

        # 5. Independent reviewer claims review (Submitted -> Under_Review)
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/review", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        under_review = resp.json()
        self.assertEqual(under_review["status"], "Under_Review")
        self.assertEqual(under_review["reviewer_user_id"], 1)

        # 6. Approver approves from Under_Review (Under_Review -> Approved)
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/approve", json={"notes": "Thoroughly reviewed and approved"}, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Approved")

        # 7. Publish policy (Approved -> Active)
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/publish", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        active_pol = resp.json()
        self.assertEqual(active_pol["status"], "Active")
        self.assertIsNotNone(active_pol["published_at"])

        # 8. Verify Published alias operational equivalence
        # If a policy is set to 'Published' in the database (schema alias), summary and supersession handle it identically to 'Active'
        with get_db_connection() as conn:
            conn.execute("UPDATE governance_policies SET status = 'Published' WHERE id = ?;", (pol_id,))
            conn.commit()

        summary_resp = self.client.get("/api/v1/governance/summary", headers=self.superadmin_headers)
        self.assertEqual(summary_resp.status_code, 200)
        self.assertGreaterEqual(summary_resp.json()["active_policies"], 1)

        # 9. Create successor policy and supersede the Published/Active policy
        resp = self.client.post("/api/v1/governance/policies", json={
            "title": "Comprehensive Campus Safety Code 2027",
            "category": "Emergency_Procedures",
            "content": "Successor safety code superseding 2026 version.",
            "scope_type": "institution",
            "scope_id": "1"
        }, headers=self.superadmin_headers)
        p2_id = resp.json()["id"]

        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/supersede?superseding_policy_id={p2_id}", headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Superseded")
        self.assertEqual(resp.json()["superseded_by_policy_id"], p2_id)

        # 10. Archive policy (Superseded -> Archived)
        resp = self.client.post(f"/api/v1/governance/policies/{pol_id}/archive", json={"notes": "Historical retirement"}, headers=self.superadmin_headers)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "Archived")


if __name__ == "__main__":
    unittest.main()
