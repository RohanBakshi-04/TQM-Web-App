"""Unit and Integration Tests for M1.1 7-Tier Data Scopes, Separation of Duties (SoD), and Role Assignment Lifecycle.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Authorization, Poka-Yoke & Least-Privilege
Milestone: M1.1 - Complete RBAC, Identity & Permission Architecture
"""

import os
import shutil
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.migrations import run_migrations
from backend.app.database.seeder import seed_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from backend.app.services.data_scope_service import DataScopeService
from backend.app.services.sod_service import SeparationOfDutiesService


class TestM11RbacAndScopes(unittest.TestCase):
    """Rigorous verification suite for M1.1 Data Scopes, SoD, and Role Lifecycle."""

    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.mkdtemp(prefix="hms_m11_rbac_")
        cls.db_path = os.path.join(cls.temp_dir, "m11_rbac.db")
        cls.orig_db_path = settings.database_path
        settings.database_path = cls.db_path

        conn = sqlite3.connect(cls.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        run_migrations(conn)
        seed_database(conn)
        conn.close()

        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        settings.database_path = cls.orig_db_path
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def test_01_global_scope_bypasses_all_tiers(self):
        """Global Super Admin has unrestricted access across all 7 data scope tiers."""
        superadmin_ctx = {
            "id": 1,
            "username": "superadmin",
            "active_role": "super_admin",
            "role_code": "SUPER_ADMIN",
            "roles": ["super_admin"],
            "user_scopes": []
        }

        # None of these should raise HTTPException
        DataScopeService.verify_scope(superadmin_ctx, "institution", 1)
        DataScopeService.verify_scope(superadmin_ctx, "campus", 999)
        DataScopeService.verify_scope(superadmin_ctx, "hostel", 1)
        DataScopeService.verify_scope(superadmin_ctx, "hostel", 2)
        DataScopeService.verify_scope(superadmin_ctx, "block", 1)
        DataScopeService.verify_scope(superadmin_ctx, "floor", 1)
        DataScopeService.verify_scope(superadmin_ctx, "department", 17)
        DataScopeService.verify_scope(superadmin_ctx, "record", 9999)

    def test_02_hostel_and_campus_scope_isolation(self):
        """Hostel-scoped user cannot access hostels outside their assigned scope."""
        warden_ctx = {
            "id": 3,
            "username": "warden",
            "active_role": "warden",
            "role_code": "CHIEF_WARDEN",
            "roles": ["warden"],
            "linked_hostel_id": 1,
            "user_scopes": [{"type": "hostel", "id": 1}]
        }

        # Access to authorized hostel succeeds
        DataScopeService.verify_scope(warden_ctx, "hostel", 1)

        # Access to unauthorized hostel raises HTTP 403
        with self.assertRaises(HTTPException) as ctx:
            DataScopeService.verify_scope(warden_ctx, "hostel", 2)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("outside your authorized operational scope", ctx.exception.detail)

    def test_03_department_scope_isolation(self):
        """Department-scoped staff can only access their designated department records."""
        dept_staff_ctx = {
            "id": 55,
            "username": "dept_staff",
            "active_role": "sports_coordinator",
            "role_code": "SPORTS_COORDINATOR",
            "roles": ["sports_coordinator"],
            "user_scopes": [{"type": "department", "id": 5}]
        }

        # Designated department succeeds
        DataScopeService.verify_scope(dept_staff_ctx, "department", 5)

        # Other department raises HTTP 403
        with self.assertRaises(HTTPException) as ctx:
            DataScopeService.verify_scope(dept_staff_ctx, "department", 2)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("outside your authorized operational scope", ctx.exception.detail)

    def test_04_record_level_isolation(self):
        """Record-level scope restricts user to explicitly permitted record IDs."""
        student_ctx = {
            "id": 10,
            "user_id": 10,
            "username": "rohan",
            "active_role": "student",
            "role_code": "STUDENT",
            "roles": ["student"],
            "user_scopes": []
        }

        # Own record succeeds
        DataScopeService.verify_scope(student_ctx, "record", 10)

        # Other student's record raises HTTP 403
        with self.assertRaises(HTTPException) as ctx:
            DataScopeService.verify_scope(student_ctx, "record", 99)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("not authorized to access or mutate this private record", ctx.exception.detail)

    def test_05_sod_maker_checker_rule_enforced(self):
        """Separation of Duties forbids the creator of an entity from approving or verifying it."""
        maker_id = 100
        checker_id = 101

        # Different users: Allowed (no exception)
        SeparationOfDutiesService.check_maker_checker(
            requester_user_id=maker_id,
            approver_user_id=checker_id,
            entity_name="purchase requisition"
        )

        # Same user: Forbidden (HTTP 400 Maker-Checker violation)
        with self.assertRaises(HTTPException) as ctx:
            SeparationOfDutiesService.check_maker_checker(
                requester_user_id=maker_id,
                approver_user_id=maker_id,
                entity_name="purchase requisition"
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("SOD_DEPT_APPROVAL_MAKER_CHECKER", ctx.exception.detail)

    def test_06_sod_specialized_poka_yoke_rules(self):
        """Verify all canonical Separation of Duties Poka-Yoke rules."""
        # 1. Leave Self-Approval
        with self.assertRaises(HTTPException) as ctx1:
            SeparationOfDutiesService.check_leave_self_approval(student_user_id=5, approver_user_id=5)
        self.assertEqual(ctx1.exception.status_code, 403)
        self.assertIn("SOD_LEAVE_SELF_APPROVE", ctx1.exception.detail)

        # 2. Cashier Fee Adjustment
        with self.assertRaises(HTTPException) as ctx2:
            SeparationOfDutiesService.check_fee_cashier_adjustment(active_role="cashier", action="waive")
        self.assertEqual(ctx2.exception.status_code, 403)
        self.assertIn("SOD_FEE_CASHIER_ADJUST", ctx2.exception.detail)

        # 3. Privileged Role Self-Elevation
        with self.assertRaises(HTTPException) as ctx3:
            SeparationOfDutiesService.check_role_self_assignment(
                actor_user_id=1,
                target_user_id=1,
                role_to_assign="super_admin"
            )
        self.assertEqual(ctx3.exception.status_code, 400)
        self.assertIn("SOD_ROLE_SELF_ELEVATION", ctx3.exception.detail)

        # 4. Maintenance Self-Verification
        with self.assertRaises(HTTPException) as ctx4:
            SeparationOfDutiesService.check_maintenance_self_verification(technician_user_id=8, verifier_user_id=8)
        self.assertEqual(ctx4.exception.status_code, 400)
        self.assertIn("SOD_MAINT_SELF_VERIFY", ctx4.exception.detail)

        # 5. Auditor Operational Mutation
        with self.assertRaises(HTTPException) as ctx5:
            SeparationOfDutiesService.check_auditor_operational_mutation(active_role="auditor", operation="delete")
        self.assertEqual(ctx5.exception.status_code, 403)
        self.assertIn("SOD_AUDITOR_RECORD_MUTATION", ctx5.exception.detail)

        # 6. Active Rules in Database
        rules = SeparationOfDutiesService.get_active_rules()
        self.assertGreaterEqual(len(rules), 6)
        codes = {r["rule_code"] for r in rules}
        self.assertIn("SOD_LEAVE_SELF_APPROVE", codes)
        self.assertIn("SOD_FEE_CASHIER_ADJUST", codes)
        self.assertIn("SOD_MAINT_SELF_VERIFY", codes)
        self.assertIn("SOD_AUDITOR_RECORD_MUTATION", codes)
        self.assertIn("SOD_DEPT_APPROVAL_MAKER_CHECKER", codes)
        self.assertIn("SOD_ROLE_SELF_ELEVATION", codes)

    def test_07_role_assignment_lifecycle_and_expiration(self):
        """Expired or suspended role assignments are excluded from active user permissions."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Create user with valid salt
            cursor.execute(
                "INSERT INTO users (username, email, password_hash, salt, first_name, last_name, account_status) "
                "VALUES ('temp_role_user', 'temp@univ.edu', 'hash', '', 'Temp', 'User', 'Active');"
            )
            u_id = cursor.lastrowid

            # Get role IDs
            r_accountant = conn.execute("SELECT id FROM roles WHERE name = 'accountant'").fetchone()["id"]
            r_mess = conn.execute("SELECT id FROM roles WHERE name = 'mess_manager'").fetchone()["id"]

            # 1. Assign accountant role with expired valid_until
            yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
            cursor.execute(
                "INSERT INTO user_roles (user_id, role_id, status, valid_until) "
                "VALUES (?, ?, 'Active', ?);",
                (u_id, r_accountant, yesterday)
            )

            # 2. Assign mess_manager role with Suspended status
            cursor.execute(
                "INSERT INTO user_roles (user_id, role_id, status) "
                "VALUES (?, ?, 'Suspended');",
                (u_id, r_mess)
            )
            conn.commit()

            # Resolve roles and permissions
            roles, perms = AuthService.get_user_roles_and_permissions(conn, u_id)
            # Both roles should be excluded because one is expired and one is suspended
            self.assertNotIn("accountant", roles)
            self.assertNotIn("mess_manager", roles)

            # 3. Reactivate accountant role with future valid_until
            tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
            cursor.execute(
                "UPDATE user_roles SET valid_until = ? WHERE user_id = ? AND role_id = ?",
                (tomorrow, u_id, r_accountant)
            )
            conn.commit()

            roles2, perms2 = AuthService.get_user_roles_and_permissions(conn, u_id)
            self.assertIn("accountant", roles2)
            self.assertIn("finance:read", perms2)


if __name__ == "__main__":
    unittest.main()
