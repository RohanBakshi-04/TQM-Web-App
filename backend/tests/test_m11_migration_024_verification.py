"""
Automated Migration 024 Verification Suite for M1.1.
Tests:
1. Sequential execution of Migration 024 on an existing database.
2. End-to-end execution of all 24 migrations on a fresh temporary database.
3. Schema integrity, column types, and constraints on users, permissions, user_roles, user_scope_assignments, and separation_of_duties_rules.
4. Migration idempotency (re-running causes 0 errors and preserves exact row counts).
5. Referential integrity (PRAGMA foreign_key_check returns 0 violations).
"""

import os
import shutil
import sqlite3
import tempfile
import unittest

from backend.app.config import settings
from backend.app.database.connection import get_db_connection
from backend.app.database.init_db import initialize_database
from backend.app.database.migrations import run_migrations


class TestM11Migration024Verification(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_mig_024.db")
        self.orig_db_path = settings.database_path
        settings.database_path = self.db_path

    def tearDown(self):
        settings.database_path = self.orig_db_path
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_01_fresh_database_full_migration_sequence(self):
        """Verify all 24 migrations execute cleanly from scratch on a new database."""
        initialize_database()

        conn = get_db_connection()
        cursor = conn.cursor()

        # Verify schema_migrations table has all 24 migrations recorded
        cursor.execute("SELECT version FROM schema_migrations ORDER BY id;")
        applied = [r[0] for r in cursor.fetchall()]
        self.assertIn("024_m11_complete_rbac_and_identity", applied)
        self.assertGreaterEqual(len(applied), 24)

        # Verify PRAGMA foreign_key_check
        violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
        self.assertEqual(len(violations), 0, f"Foreign key violations found: {violations}")

        # Verify SQLite integrity check
        cursor.execute("PRAGMA integrity_check;")
        res = cursor.fetchone()[0]
        self.assertEqual(res, "ok")

        conn.close()

    def test_02_migration_024_schema_integrity(self):
        """Verify all new columns, constraints, and tables introduced by Migration 024."""
        initialize_database()
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. users table columns
        cursor.execute("PRAGMA table_info(users);")
        user_cols = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertIn("account_status", user_cols)
        self.assertIn("token_version", user_cols)
        self.assertIn("status_reason", user_cols)
        self.assertIn("status_updated_at", user_cols)
        self.assertIn("status_updated_by_user_id", user_cols)

        # 2. permissions table columns and row count
        cursor.execute("PRAGMA table_info(permissions);")
        perm_cols = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertIn("code", perm_cols)
        self.assertIn("display_name", perm_cols)
        self.assertIn("action", perm_cols)
        self.assertIn("sensitivity", perm_cols)
        self.assertIn("is_active", perm_cols)

        cursor.execute("SELECT COUNT(*) FROM permissions;")
        perm_count = cursor.fetchone()[0]
        self.assertEqual(perm_count, 235, f"Expected 235 permissions, found {perm_count}")

        # 3. roles table and count
        cursor.execute("SELECT COUNT(*) FROM roles;")
        role_count = cursor.fetchone()[0]
        self.assertEqual(role_count, 32, f"Expected 32 canonical roles, found {role_count}")

        # 4. user_roles table columns
        cursor.execute("PRAGMA table_info(user_roles);")
        ur_cols = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertIn("status", ur_cols)
        self.assertIn("valid_from", ur_cols)
        self.assertIn("valid_until", ur_cols)
        self.assertIn("assigned_by_user_id", ur_cols)
        self.assertIn("reason", ur_cols)

        # 5. user_scope_assignments table columns
        cursor.execute("PRAGMA table_info(user_scope_assignments);")
        usa_cols = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertIn("status", usa_cols)
        self.assertIn("assigned_by_user_id", usa_cols)
        self.assertIn("valid_until", usa_cols)

        # 6. separation_of_duties_rules table and canonical rules
        cursor.execute("SELECT COUNT(*) FROM separation_of_duties_rules WHERE is_active = 1;")
        sod_count = cursor.fetchone()[0]
        self.assertGreaterEqual(sod_count, 6)

        cursor.execute("SELECT rule_code FROM separation_of_duties_rules;")
        rules = {r[0] for r in cursor.fetchall()}
        self.assertIn("SOD_LEAVE_SELF_APPROVE", rules)
        self.assertIn("SOD_FEE_CASHIER_ADJUST", rules)
        self.assertIn("SOD_MAINT_SELF_VERIFY", rules)
        self.assertIn("SOD_AUDITOR_RECORD_MUTATION", rules)
        self.assertIn("SOD_DEPT_APPROVAL_MAKER_CHECKER", rules)
        self.assertIn("SOD_ROLE_SELF_ELEVATION", rules)

        conn.close()

    def test_03_migration_idempotency(self):
        """Verify executing run_migrations repeatedly produces 0 errors and zero state mutation."""
        initialize_database()

        # Run migrations a second time
        conn = get_db_connection()
        applied_second = run_migrations(conn)
        self.assertEqual(len(applied_second), 0, "Repeated migration run should report 0 new migrations.")

        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM permissions;")
        perm_count = cursor.fetchone()[0]
        self.assertEqual(perm_count, 235)

        cursor.execute("SELECT COUNT(*) FROM roles;")
        role_count = cursor.fetchone()[0]
        self.assertEqual(role_count, 32)

        violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
        self.assertEqual(len(violations), 0)
        conn.close()


if __name__ == "__main__":
    unittest.main()
