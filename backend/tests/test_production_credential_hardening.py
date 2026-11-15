"""Affirmative Automated Test Suite: Production Credential Hardening & Environment Isolation.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Security, RBAC & Credential Governance

Verifies:
1. Production mode (APP_ENV=production) refuses shared demo credentials ('Password123!').
2. Demo accounts cannot be authenticated with default credentials in production.
3. Seeder in production mode skips all demo accounts and shared passwords.
4. Production startup secrets validator rejects weak/default keys and insecure initial admin passwords.
5. Insecure demo credentials and secrets are quarantined from production exposure.
"""

import os
import sqlite3
import unittest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.database.connection import get_db_connection
from backend.app.database.seeder import seed_database
from backend.app.main import app
from backend.app.services.auth_service import AuthService
from fastapi import HTTPException


class TestProductionCredentialHardening(unittest.TestCase):
    """Test suite verifying production credential hardening, secret validation, and environment isolation."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_production_validator_rejects_weak_secret_key(self):
        """Verify that Settings.validate_production_secrets raises ValueError on weak secret key."""
        s = Settings(
            app_env="production",
            secret_key="tqm-q05-hms-secret-key-2026-dev-32bytes-min",
            jwt_secret_key="tqm-q05-hms-secret-key-2026-dev-32bytes-min",
            enable_demo_seeding=False
        )
        with self.assertRaises(ValueError) as ctx:
            s.validate_production_secrets()
        self.assertIn("CRITICAL SECURITY CONFIGURATION ERROR", str(ctx.exception))

    def test_production_validator_rejects_demo_seeding_enabled(self):
        """Verify that Settings.validate_production_secrets raises ValueError if demo seeding is enabled."""
        s = Settings(
            app_env="production",
            secret_key="A_Very_Strong_Production_Secret_Key_For_Testing_2026_!",
            jwt_secret_key="A_Very_Strong_Production_JWT_Key_For_Testing_2026_!",
            enable_demo_seeding=True
        )
        with self.assertRaises(ValueError) as ctx:
            s.validate_production_secrets()
        self.assertIn("Demo seeding cannot be enabled in production", str(ctx.exception))

    def test_production_validator_rejects_weak_initial_admin_password(self):
        """Verify that Settings.validate_production_secrets rejects weak or placeholder initial admin password."""
        s = Settings(
            app_env="production",
            secret_key="A_Very_Strong_Production_Secret_Key_For_Testing_2026_!",
            jwt_secret_key="A_Very_Strong_Production_JWT_Key_For_Testing_2026_!",
            enable_demo_seeding=False,
            initial_admin_password="Password123!"
        )
        with self.assertRaises(ValueError) as ctx:
            s.validate_production_secrets()
        self.assertIn("INITIAL_ADMIN_PASSWORD", str(ctx.exception))

    def test_production_validator_accepts_strong_credentials(self):
        """Verify that Settings.validate_production_secrets passes when supplied strong production keys."""
        s = Settings(
            app_env="production",
            secret_key="A_Very_Strong_Production_Secret_Key_For_Testing_2026_!",
            jwt_secret_key="A_Very_Strong_Production_JWT_Key_For_Testing_2026_!",
            enable_demo_seeding=False,
            initial_admin_password="Pr0d_Adm1n_Str0ng_P@ssw0rd_2026_Secure!"
        )
        # Should not raise
        s.validate_production_secrets()
        self.assertEqual(s.app_env, "production")
        self.assertFalse(s.enable_demo_seeding)

    def test_authenticate_user_blocks_default_password_in_production(self):
        """Verify that AuthService.authenticate_user blocks Password123! when APP_ENV=production."""
        from backend.app.config import settings
        original_env = settings.app_env
        try:
            settings.app_env = "production"
            conn = get_db_connection()
            with self.assertRaises(HTTPException) as ctx:
                AuthService.authenticate_user(
                    username_or_email="superadmin",
                    password="Password123!",
                    ip_address="127.0.0.1",
                    conn=conn
                )
            self.assertEqual(ctx.exception.status_code, 401)
            self.assertIn("Production security policy prohibits default demo credentials", ctx.exception.detail)
        finally:
            settings.app_env = original_env

    def test_seeder_skips_demo_users_in_production(self):
        """Verify that seed_database in an in-memory DB under production mode does not seed demo users."""
        from backend.app.config import settings
        original_env = settings.app_env
        original_demo = settings.enable_demo_seeding
        try:
            settings.app_env = "production"
            settings.enable_demo_seeding = False

            # Create in-memory database with schema
            mem_conn = sqlite3.connect(":memory:")
            mem_conn.row_factory = sqlite3.Row
            
            # Execute base schema tables needed for seeding
            mem_conn.executescript("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    salt VARCHAR(50) DEFAULT '',
                    first_name VARCHAR(50) NOT NULL,
                    last_name VARCHAR(50) NOT NULL,
                    phone VARCHAR(20),
                    is_active BOOLEAN DEFAULT 1,
                    staff_id VARCHAR(20),
                    account_status VARCHAR(20) DEFAULT 'Active',
                    linked_student_id INTEGER,
                    linked_hostel_id INTEGER
                );
                CREATE TABLE roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(50) UNIQUE NOT NULL,
                    code VARCHAR(50),
                    description TEXT,
                    stakeholder_category VARCHAR(100),
                    department_code VARCHAR(50),
                    is_system BOOLEAN DEFAULT 1,
                    is_system_role BOOLEAN DEFAULT 1
                );
                CREATE TABLE user_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    role_id INTEGER NOT NULL
                );
                CREATE TABLE departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code VARCHAR(50) UNIQUE NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    description TEXT,
                    is_active BOOLEAN DEFAULT 1
                );
                CREATE TABLE dashboards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dashboard_id VARCHAR(50) UNIQUE NOT NULL,
                    title VARCHAR(100) NOT NULL,
                    department_id INTEGER,
                    description TEXT,
                    route VARCHAR(100),
                    icon VARCHAR(50),
                    is_active BOOLEAN DEFAULT 1
                );
                CREATE TABLE dashboard_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dashboard_id INTEGER NOT NULL,
                    role_id INTEGER NOT NULL,
                    is_default BOOLEAN DEFAULT 0,
                    UNIQUE(dashboard_id, role_id)
                );
                CREATE TABLE permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(100) UNIQUE NOT NULL,
                    description TEXT,
                    module VARCHAR(50)
                );
                CREATE TABLE role_permissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_id INTEGER NOT NULL,
                    permission_id INTEGER NOT NULL,
                    UNIQUE(role_id, permission_id)
                );
                CREATE TABLE user_departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    department_id INTEGER NOT NULL,
                    is_primary BOOLEAN DEFAULT 1,
                    UNIQUE(user_id, department_id)
                );
            """)

            seed_database(conn=mem_conn)

            # Assert that no demo user 'superadmin' was created
            cursor = mem_conn.cursor()
            cnt = cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'superadmin';").fetchone()[0]
            self.assertEqual(cnt, 0, "Demo user 'superadmin' must not be seeded in production mode.")
            mem_conn.close()
        finally:
            settings.app_env = original_env
            settings.enable_demo_seeding = original_demo


if __name__ == "__main__":
    unittest.main()
