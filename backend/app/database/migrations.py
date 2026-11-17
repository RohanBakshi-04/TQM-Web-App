"""Database Migration and Version Tracking Engine.



Course: BBAT104 - Fundamentals of Total Quality Management (TQM)

Quality Goal: Q05 - Reduce Response Time

"""



import json
from datetime import datetime

import sqlite3

from typing import List, Optional

from backend.app.database.connection import get_db_connection

from backend.app.database.indexes import create_initial_indexes

from backend.app.database.schema import initialize_all_tables

from backend.app.database.schema_auth import AUTH_TABLES_SQL

from backend.app.services.rbac_data import (
    ROLES_LIST,
    ROLE_METADATA,
    PERMISSIONS_LIST,
    ROLE_PERMISSIONS_MAP,
    DEPARTMENTS_LIST,
    DASHBOARDS_LIST
)

from backend.app.utils.logger import logger



MIGRATIONS_TABLE_SQL = """

CREATE TABLE IF NOT EXISTS schema_migrations (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    version TEXT NOT NULL UNIQUE,

    name TEXT NOT NULL,

    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

);

"""



HISTORICAL_ORPHAN_ARCHIVES_SQL = """

CREATE TABLE IF NOT EXISTS historical_orphan_archives (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    source_table TEXT NOT NULL,

    source_record_id INTEGER,

    broken_foreign_key_column TEXT NOT NULL,

    original_referenced_id INTEGER,

    record_payload_json TEXT NOT NULL,

    archival_reason TEXT NOT NULL,

    migration_version TEXT NOT NULL,

    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

);

CREATE INDEX IF NOT EXISTS idx_orphan_archives_table ON historical_orphan_archives(source_table);

CREATE INDEX IF NOT EXISTS idx_orphan_archives_col ON historical_orphan_archives(broken_foreign_key_column);

"""





def row_to_dict(cursor: sqlite3.Cursor, row: tuple) -> dict:
    """Safely convert a sqlite3 row (Row object or tuple) to a python dictionary."""
    if hasattr(row, 'keys'):
        return {k: row[k] for k in row.keys()}
    if cursor and cursor.description is not None:
        col_names = [d[0] for d in cursor.description]
        return {col_names[i]: row[i] for i in range(min(len(col_names), len(row)))}
    return {}


def archive_orphan_record(
    cursor: sqlite3.Cursor,
    source_table: str,
    source_record_id: Optional[int],
    broken_col: str,
    orig_ref_id: Optional[int],
    payload: dict,
    reason: str,
    migration_version: str
) -> None:
    """Persist historical orphaned record and FK diagnostic metadata prior to remediation."""
    archive_cur = cursor.connection.cursor()
    archive_cur.execute("""
        INSERT INTO historical_orphan_archives (
            source_table, source_record_id, broken_foreign_key_column, original_referenced_id,
            record_payload_json, archival_reason, migration_version
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
    """, (
        source_table,
        source_record_id,
        broken_col,
        orig_ref_id,
        json.dumps(payload, default=str),
        reason,
        migration_version
    ))





def ensure_migrations_table(conn: sqlite3.Connection) -> None:

    """Ensure the schema_migrations tracking table exists."""

    cursor = conn.cursor()

    cursor.execute(MIGRATIONS_TABLE_SQL)

    conn.commit()





def get_applied_migrations(conn: sqlite3.Connection) -> List[str]:

    """Return list of applied migration version identifiers."""

    cursor = conn.cursor()

    cursor.execute("SELECT version FROM schema_migrations ORDER BY id ASC;")

    return [r[0] for r in cursor.fetchall()]





def begin_migration_transaction(conn: sqlite3.Connection) -> None:
    """Ensure an explicit immediate write transaction is active for atomic DDL/DML execution."""
    if not conn.in_transaction:
        try:
            conn.execute("BEGIN IMMEDIATE;")
        except sqlite3.OperationalError:
            pass


def execute_sql_statements(cursor: sqlite3.Cursor, script_sql: str) -> None:
    """Execute semicolon-delimited SQL statements individually inside the active transaction without implicit COMMIT."""
    statements = [stmt.strip() for stmt in script_sql.split(";") if stmt.strip()]
    for stmt in statements:
        cursor.execute(stmt)


def record_migration(conn: sqlite3.Connection, version: str, name: str, commit: bool = False) -> None:
    """Log an applied migration into the version tracking table inside the current transaction."""
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO schema_migrations (version, name) VALUES (?, ?);",
        (version, name)
    )
    if commit:
        conn.commit()






def run_migrations(conn: Optional[sqlite3.Connection] = None) -> List[str]:

    """Execute all pending database schema migrations in atomic order."""

    should_close = False

    if conn is None:

        conn = get_db_connection()

        should_close = True



    applied_now = []

    try:

        ensure_migrations_table(conn)

        applied = set(get_applied_migrations(conn))
        cursor = conn.cursor()



        # Migration 001: Comprehensive 39-Table Normalized Relational Schema

        if "001_initial_schema" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 001_initial_schema (39 tables & initial indexes)...")
            begin_migration_transaction(conn)
            initialize_all_tables(conn)
            create_initial_indexes(conn)
            record_migration(conn, "001_initial_schema", "Complete 39-Table Normalized Architecture", commit=False)
            
            conn.commit()
            applied_now.append("001_initial_schema")
            logger.info("Migration 001_initial_schema applied successfully.")



        # Migration 002: Authentication & Security Tables (Tokens, Resets, Login History)

        if "002_auth_tables" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 002_auth_tables (refresh_tokens, password_resets, login_history)...")

            cursor = conn.cursor()

            execute_sql_statements(cursor, AUTH_TABLES_SQL)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user ON refresh_tokens(user_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash ON refresh_tokens(token_hash);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_login_history_user ON login_history(user_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_login_history_time ON login_history(timestamp);")

            record_migration(conn, "002_auth_tables", "Auth Tokens, Password Resets & Login Audit History", commit=False)


            


            conn.commit()

            applied_now.append("002_auth_tables")

            logger.info("Migration 002_auth_tables applied successfully.")



        # Migration 003: Poka-Yoke Room Allocations & Transfer Lifecycle Engine

        if "003_poka_yoke_allocation_tables" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 003_poka_yoke_allocation_tables (Poka-Yoke constraints, transfers, lifecycle)...")

            cursor = conn.cursor()



            # Ensure additional lifecycle columns in room_allocations

            col_info = [col[1] for col in cursor.execute("PRAGMA table_info(room_allocations);").fetchall()]

            if "approval_status" not in col_info:

                cursor.execute("ALTER TABLE room_allocations ADD COLUMN approval_status TEXT NOT NULL DEFAULT 'Approved' CHECK(approval_status IN ('Pending', 'Approved', 'Rejected'));")

            if "checkin_date" not in col_info:

                cursor.execute("ALTER TABLE room_allocations ADD COLUMN checkin_date TEXT NULL;")

            if "checkout_date" not in col_info:

                cursor.execute("ALTER TABLE room_allocations ADD COLUMN checkout_date TEXT NULL;")

            if "checkout_reason" not in col_info:

                cursor.execute("ALTER TABLE room_allocations ADD COLUMN checkout_reason TEXT NULL;")



            # Poka-Yoke Database-Enforced Partial Unique Indexes

            cursor.execute("""

                CREATE UNIQUE INDEX IF NOT EXISTS uq_active_bed_allocation

                ON room_allocations(bed_id)

                WHERE allocation_status = 'Active';

            """)

            cursor.execute("""

                CREATE UNIQUE INDEX IF NOT EXISTS uq_active_student_allocation

                ON room_allocations(student_id)

                WHERE allocation_status = 'Active';

            """)



            # Room Transfers Table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS room_transfers (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id) ON DELETE RESTRICT,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,

                    from_bed_id INTEGER NOT NULL REFERENCES beds(id) ON DELETE RESTRICT,

                    to_bed_id INTEGER NOT NULL REFERENCES beds(id) ON DELETE RESTRICT,

                    reason TEXT NOT NULL,

                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected')),

                    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    reviewed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    reviewed_at TIMESTAMP NULL,

                    remarks TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            # Performance indexes

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_allocations_student ON room_allocations(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_allocations_room ON room_allocations(room_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_allocations_bed ON room_allocations(bed_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_allocations_status ON room_allocations(allocation_status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_transfers_alloc ON room_transfers(allocation_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_transfers_status ON room_transfers(status);")



            record_migration(conn, "003_poka_yoke_allocation_tables", "Poka-Yoke Allocation Constraints & Transfer Lifecycle", commit=False)




            




            conn.commit()

            applied_now.append("003_poka_yoke_allocation_tables")

            logger.info("Migration 003_poka_yoke_allocation_tables applied successfully.")



        # Migration 004: Q05 Fast Search & Database Indexes Optimization

        if "004_q05_search_and_indexes" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 004_q05_search_and_indexes (B-Tree composite indexes & FTS5 search engine)...")

            cursor = conn.cursor()



            # 1. High-Performance B-Tree Composite and Single-Column Indexes

            b_tree_indexes = [

                "CREATE INDEX IF NOT EXISTS idx_students_name ON students(first_name, last_name);",

                "CREATE INDEX IF NOT EXISTS idx_rooms_number ON rooms(room_number);",

                "CREATE INDEX IF NOT EXISTS idx_complaints_created_at ON complaints(created_at DESC);",

                "CREATE INDEX IF NOT EXISTS idx_complaints_status_date ON complaints(status, created_at DESC);",

                "CREATE INDEX IF NOT EXISTS idx_maintenance_status ON maintenance_tasks(status);",

                "CREATE INDEX IF NOT EXISTS idx_payments_ref_tx ON payments(payment_reference, transaction_id);",

                "CREATE INDEX IF NOT EXISTS idx_allocations_status_date ON room_allocations(allocation_status, start_date DESC);",

                "CREATE INDEX IF NOT EXISTS idx_hostels_active_type ON hostels(is_active, hostel_type);",

                "CREATE INDEX IF NOT EXISTS idx_visitors_name_phone ON visitors(name, phone);"

            ]

            for idx_sql in b_tree_indexes:

                cursor.execute(idx_sql)



            # 2. SQLite FTS5 Full-Text Virtual Table

            cursor.execute("""

                CREATE VIRTUAL TABLE IF NOT EXISTS search_index_fts USING fts5(

                    entity_type UNINDEXED,

                    entity_id UNINDEXED,

                    title,

                    subtitle,

                    content,

                    tags,

                    hostel_id UNINDEXED,

                    tokenize = 'porter unicode61'

                );

            """)



            record_migration(conn, "004_q05_search_and_indexes", "B-Tree Indexes & SQLite FTS5 Full-Text Acceleration", commit=False)




            




            conn.commit()

            applied_now.append("004_q05_search_and_indexes")

            logger.info("Migration 004_q05_search_and_indexes applied successfully.")



        # Migration 005: Complaints Lifecycle & Maintenance Work Orders

        if "005_complaints_and_maintenance_workflow" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 005_complaints_and_maintenance_workflow (rebuilding complaints & maintenance schemas)...")

            cursor = conn.cursor()

            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")



            # 1. Rebuild complaints table

            cursor.execute("""

                CREATE TABLE complaints_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    complaint_id TEXT NOT NULL UNIQUE,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,

                    room_id INTEGER NULL REFERENCES rooms(id) ON DELETE SET NULL,

                    bed_id INTEGER NULL REFERENCES beds(id) ON DELETE SET NULL,

                    category TEXT NOT NULL CHECK(category IN ('Electrical', 'Plumbing', 'Carpentry', 'Wi-Fi and Internet', 'Cleanliness', 'Water Supply', 'Furniture', 'Security', 'Mess', 'Other', 'Internet')),

                    title TEXT NOT NULL,

                    description TEXT NOT NULL,

                    severity TEXT NOT NULL DEFAULT 'Medium' CHECK(severity IN ('Low', 'Medium', 'High', 'Critical', 'Emergency')),

                    status TEXT NOT NULL DEFAULT 'Submitted' CHECK(status IN ('Submitted', 'Pending', 'Assigned', 'In Progress', 'In_Progress', 'On Hold', 'Resolved', 'Closed', 'Rejected', 'Reopened')),

                    assigned_to INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    attachment_url TEXT NULL,

                    internal_remarks TEXT NULL,

                    rejection_reason TEXT NULL,

                    escalated INTEGER NOT NULL DEFAULT 0,

                    escalated_at TIMESTAMP NULL,

                    escalation_reason TEXT NULL,

                    feedback_rating INTEGER NULL CHECK(feedback_rating IS NULL OR (feedback_rating >= 1 AND feedback_rating <= 5)),

                    feedback_comment TEXT NULL,

                    reopened_count INTEGER NOT NULL DEFAULT 0,

                    affects_occupancy INTEGER NOT NULL DEFAULT 0,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    resolved_at TIMESTAMP NULL,

                    closed_at TIMESTAMP NULL

                );

            """)



            old_cols = [c[1] for c in cursor.execute("PRAGMA table_info(complaints);").fetchall()]

            common_cols = [c for c in ['id', 'complaint_id', 'student_id', 'room_id', 'category', 'title', 'description', 'severity', 'status', 'assigned_to', 'created_at', 'resolved_at'] if c in old_cols]

            if common_cols:

                cols_str = ", ".join(common_cols)

                cursor.execute(f"INSERT INTO complaints_new ({cols_str}) SELECT {cols_str} FROM complaints;")



            cursor.execute("DROP TABLE IF EXISTS complaints;")

            cursor.execute("ALTER TABLE complaints_new RENAME TO complaints;")



            # 2. Rebuild maintenance_tasks table

            cursor.execute("""

                CREATE TABLE maintenance_tasks_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    task_code TEXT NOT NULL UNIQUE,

                    complaint_id INTEGER NULL REFERENCES complaints(id) ON DELETE SET NULL,

                    room_id INTEGER NULL REFERENCES rooms(id) ON DELETE SET NULL,

                    building_id INTEGER NULL REFERENCES buildings(id) ON DELETE SET NULL,

                    bed_id INTEGER NULL REFERENCES beds(id) ON DELETE SET NULL,

                    category TEXT NOT NULL,

                    title TEXT NOT NULL,

                    description TEXT NOT NULL,

                    priority TEXT NOT NULL DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High', 'Critical', 'Urgent')),

                    status TEXT NOT NULL DEFAULT 'Assigned' CHECK(status IN ('Open', 'Assigned', 'Accepted', 'In Progress', 'In_Progress', 'On Hold', 'Completed', 'Verified', 'Cancelled')),

                    assigned_worker TEXT DEFAULT '',

                    assigned_to INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    resolution_notes TEXT DEFAULT '',

                    completion_photo_url TEXT NULL,

                    hold_reason TEXT NULL,

                    deadline TEXT NULL,

                    estimated_cost REAL NOT NULL DEFAULT 0.0 CHECK(estimated_cost >= 0),

                    actual_cost REAL NOT NULL DEFAULT 0.0 CHECK(actual_cost >= 0),

                    scheduled_date TEXT DEFAULT '',

                    verified_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    verified_at TIMESTAMP NULL,

                    completed_at TIMESTAMP NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            old_m_cols = [c[1] for c in cursor.execute("PRAGMA table_info(maintenance_tasks);").fetchall()]

            common_m_cols = [c for c in ['id', 'task_code', 'room_id', 'building_id', 'category', 'title', 'description', 'priority', 'status', 'assigned_worker', 'estimated_cost', 'actual_cost', 'scheduled_date', 'completed_at', 'created_at'] if c in old_m_cols]

            if common_m_cols:

                m_cols_str = ", ".join(common_m_cols)

                cursor.execute(f"INSERT INTO maintenance_tasks_new ({m_cols_str}) SELECT {m_cols_str} FROM maintenance_tasks;")



            cursor.execute("DROP TABLE IF EXISTS maintenance_tasks;")

            cursor.execute("ALTER TABLE maintenance_tasks_new RENAME TO maintenance_tasks;")



            # 3. Performance indexes

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_ticket ON complaints(complaint_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_student ON complaints(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_created_at ON complaints(created_at DESC);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_status_date ON complaints(status, created_at DESC);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_maintenance_room ON maintenance_tasks(room_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_maintenance_status ON maintenance_tasks(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_maintenance_complaint ON maintenance_tasks(complaint_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_maintenance_assigned ON maintenance_tasks(assigned_to);")



            cursor.execute("PRAGMA foreign_keys = ON;")

            record_migration(conn, "005_complaints_and_maintenance_workflow", "Expanded Complaints Lifecycle & Work Order Engine", commit=False)


            


            conn.commit()

            applied_now.append("005_complaints_and_maintenance_workflow")

            logger.info("Migration 005_complaints_and_maintenance_workflow applied successfully.")



        # Migration 006: Attendance, Leave & Outpass, and Visitor Management

        if "006_attendance_leave_visitor_enhancements" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 006_attendance_leave_visitor_enhancements...")

            cursor = conn.cursor()

            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")



            # 1. Attendance Corrections Table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS attendance_corrections (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    attendance_id INTEGER NOT NULL REFERENCES attendance(id) ON DELETE CASCADE,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,

                    previous_status TEXT NOT NULL,

                    new_status TEXT NOT NULL,

                    reason TEXT NOT NULL,

                    corrected_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,

                    corrected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            # Ensure columns in attendance

            att_cols = [c[1] for c in cursor.execute("PRAGMA table_info(attendance);").fetchall()]

            if "marked_at" not in att_cols:

                cursor.execute("ALTER TABLE attendance ADD COLUMN marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")



            # 2. Rebuild leave_requests for robust workflow & types

            cursor.execute("""

                CREATE TABLE leave_requests_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,

                    leave_type TEXT NOT NULL DEFAULT 'Personal Leave' CHECK(leave_type IN ('Home Leave', 'Personal Leave', 'Medical Leave', 'Emergency Leave', 'Other')),

                    start_date TEXT NOT NULL,

                    end_date TEXT NOT NULL,

                    departure_time TEXT NULL,

                    expected_return_time TEXT NULL,

                    reason TEXT NOT NULL,

                    destination TEXT NOT NULL,

                    emergency_contact TEXT NOT NULL,

                    guardian_contact TEXT NULL,

                    document_url TEXT NULL,

                    status TEXT NOT NULL DEFAULT 'Submitted' CHECK(status IN ('Draft', 'Submitted', 'Under Review', 'Approved', 'Rejected', 'Cancelled')),

                    approved_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    rejection_reason TEXT NULL,

                    reviewed_at TIMESTAMP NULL,

                    remarks TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    CHECK(end_date >= start_date)

                );

            """)

            old_leave_cols = [c[1] for c in cursor.execute("PRAGMA table_info(leave_requests);").fetchall()]

            common_l_cols = [c for c in ['id', 'student_id', 'start_date', 'end_date', 'reason', 'destination', 'emergency_contact', 'status', 'approved_by', 'reviewed_at', 'remarks', 'created_at'] if c in old_leave_cols]

            if common_l_cols:

                l_str = ", ".join(common_l_cols)

                cursor.execute(f"INSERT INTO leave_requests_new ({l_str}) SELECT {l_str} FROM leave_requests;")

            cursor.execute("DROP TABLE IF EXISTS leave_requests;")

            cursor.execute("ALTER TABLE leave_requests_new RENAME TO leave_requests;")



            # 3. Outpasses Table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS outpasses (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    outpass_number TEXT NOT NULL UNIQUE,

                    leave_request_id INTEGER NOT NULL UNIQUE REFERENCES leave_requests(id) ON DELETE CASCADE,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,

                    status TEXT NOT NULL DEFAULT 'Issued' CHECK(status IN ('Issued', 'Departed', 'Returned', 'Overdue', 'Cancelled')),

                    expected_exit_time TEXT NOT NULL,

                    expected_return_time TEXT NOT NULL,

                    actual_exit_time TIMESTAMP NULL,

                    actual_return_time TIMESTAMP NULL,

                    exit_verified_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    return_verified_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    exit_remarks TEXT DEFAULT '',

                    return_remarks TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            # 4. Enhance visitor_logs table

            cursor.execute("""

                CREATE TABLE visitor_logs_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    pass_number TEXT NOT NULL UNIQUE,

                    visitor_id INTEGER NOT NULL REFERENCES visitors(id) ON DELETE CASCADE,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,

                    hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,

                    room_id INTEGER NULL REFERENCES rooms(id) ON DELETE SET NULL,

                    check_in_time TIMESTAMP NULL,

                    check_out_time TIMESTAMP NULL,

                    expected_exit_time TIMESTAMP NULL,

                    purpose TEXT NOT NULL,

                    approval_status TEXT NOT NULL DEFAULT 'Approved' CHECK(approval_status IN ('Pending', 'Approved', 'Rejected')),

                    status TEXT NOT NULL DEFAULT 'Approved' CHECK(status IN ('Pending', 'Approved', 'Rejected', 'Checked_In', 'Checked_Out', 'Overdue', 'Cancelled')),

                    approved_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    rejection_reason TEXT NULL,

                    remarks TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_vl_cols = [c[1] for c in cursor.execute("PRAGMA table_info(visitor_logs);").fetchall()]

            if 'visitor_id' in old_vl_cols:

                # Copy existing records with generated pass numbers

                existing = cursor.execute("SELECT id, visitor_id, student_id, check_in_time, check_out_time, purpose, approved_by, remarks FROM visitor_logs;").fetchall()

                for row in existing:

                    pass_no = f"VP-LEGACY-{row[0]:04d}"

                    status = 'Checked_Out' if row[4] else ('Checked_In' if row[3] else 'Approved')

                    cursor.execute("""

                        INSERT INTO visitor_logs_new (id, pass_number, visitor_id, student_id, check_in_time, check_out_time, purpose, approved_by, remarks, status, approval_status)

                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Approved')

                    """, (row[0], pass_no, row[1], row[2], row[3], row[4], row[5], row[6], row[7], status))

            cursor.execute("DROP TABLE IF EXISTS visitor_logs;")

            cursor.execute("ALTER TABLE visitor_logs_new RENAME TO visitor_logs;")



            # 5. High performance indexes

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_student_date ON attendance(student_id, date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_status ON attendance(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_corrections_att ON attendance_corrections(attendance_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leave_student ON leave_requests(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leave_status ON leave_requests(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leave_dates ON leave_requests(start_date, end_date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_outpasses_number ON outpasses(outpass_number);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_outpasses_student ON outpasses(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_outpasses_status ON outpasses(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_outpasses_leave ON outpasses(leave_request_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitor_logs_pass ON visitor_logs(pass_number);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitor_logs_student ON visitor_logs(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitor_logs_visitor ON visitor_logs(visitor_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitor_logs_status ON visitor_logs(status);")



            cursor.execute("PRAGMA foreign_keys = ON;")

            record_migration(conn, "006_attendance_leave_visitor_enhancements", "Attendance Corrections, Outpass Workflow & Visitor Passes", commit=False)


            


            conn.commit()

            applied_now.append("006_attendance_leave_visitor_enhancements")

            logger.info("Migration 006_attendance_leave_visitor_enhancements applied successfully.")



        # ---------------------------------------------------------

        # Migration 007: Fee & Financial Management Enhancements

        # ---------------------------------------------------------

        if "007_fee_and_financial_enhancements" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 007_fee_and_financial_enhancements...")

            cursor = conn.cursor()

            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")



            # 1. Enhance fee_structures

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS fee_structures_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    name TEXT NOT NULL,

                    fee_category TEXT NOT NULL DEFAULT 'Hostel Accommodation Fee',

                    hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,

                    room_type TEXT NOT NULL DEFAULT 'All' CHECK(room_type IN ('Single', 'Double', 'Triple', 'Dormitory', 'All')),

                    academic_year TEXT NOT NULL,

                    semester TEXT NOT NULL DEFAULT 'All',

                    amount REAL NOT NULL CHECK(amount >= 0),

                    payment_frequency TEXT NOT NULL DEFAULT 'Semester' CHECK(payment_frequency IN ('Monthly', 'Quarterly', 'Semester', 'Annual', 'One_Time')),

                    is_mandatory INTEGER NOT NULL DEFAULT 1 CHECK(is_mandatory IN (0, 1)),

                    late_fine_amount REAL NOT NULL DEFAULT 0.0 CHECK(late_fine_amount >= 0),

                    description TEXT DEFAULT '',

                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_fs_cols = [c[1] for c in cursor.execute("PRAGMA table_info(fee_structures);").fetchall()]

            common_fs = [c for c in ['id', 'name', 'room_type', 'academic_year', 'semester', 'amount', 'payment_frequency', 'description', 'is_active', 'created_at', 'updated_at'] if c in old_fs_cols]

            if common_fs:

                c_str = ", ".join(common_fs)

                cursor.execute(f"INSERT INTO fee_structures_new ({c_str}) SELECT {c_str} FROM fee_structures;")

            cursor.execute("DROP TABLE IF EXISTS fee_structures;")

            cursor.execute("ALTER TABLE fee_structures_new RENAME TO fee_structures;")



            # 2. Enhance invoices

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS invoices_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    invoice_number TEXT NOT NULL UNIQUE,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,

                    fee_structure_id INTEGER NULL REFERENCES fee_structures(id) ON DELETE SET NULL,

                    issue_date TEXT NOT NULL,

                    due_date TEXT NOT NULL,

                    total_amount REAL NOT NULL CHECK(total_amount >= 0),

                    paid_amount REAL NOT NULL DEFAULT 0.0 CHECK(paid_amount >= 0),

                    discount_amount REAL NOT NULL DEFAULT 0.0 CHECK(discount_amount >= 0),

                    discount_reason TEXT DEFAULT '',

                    fine_amount REAL NOT NULL DEFAULT 0.0 CHECK(fine_amount >= 0),

                    status TEXT NOT NULL DEFAULT 'Issued' CHECK(status IN ('Draft', 'Issued', 'Unpaid', 'Partially_Paid', 'Partially Paid', 'Paid', 'Cancelled', 'Overdue')),

                    cancellation_reason TEXT DEFAULT '',

                    remarks TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    CHECK(due_date >= issue_date)

                );

            """)

            old_inv_cols = [c[1] for c in cursor.execute("PRAGMA table_info(invoices);").fetchall()]

            common_inv = [c for c in ['id', 'invoice_number', 'student_id', 'fee_structure_id', 'issue_date', 'due_date', 'total_amount', 'paid_amount', 'status', 'created_at', 'updated_at'] if c in old_inv_cols]

            if common_inv:

                c_str = ", ".join(common_inv)

                cursor.execute(f"INSERT INTO invoices_new ({c_str}) SELECT {c_str} FROM invoices;")

            cursor.execute("DROP TABLE IF EXISTS invoices;")

            cursor.execute("ALTER TABLE invoices_new RENAME TO invoices;")



            # 3. Enhance payments

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS payments_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    payment_reference TEXT NOT NULL UNIQUE,

                    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE RESTRICT,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,

                    amount REAL NOT NULL CHECK(amount > 0),

                    payment_method TEXT NOT NULL CHECK(payment_method IN ('UPI', 'Credit_Card', 'Debit_Card', 'Net_Banking', 'Cash', 'Demand_Draft', 'Demand Draft', 'Card', 'Bank Transfer', 'Bank_Transfer', 'Cheque', 'Other')),

                    payment_date TEXT NOT NULL,

                    transaction_id TEXT DEFAULT '',

                    receipt_number TEXT NULL,

                    status TEXT NOT NULL DEFAULT 'Completed' CHECK(status IN ('Completed', 'Pending', 'Failed', 'Refunded', 'Reversed')),

                    notes TEXT DEFAULT '',

                    reversal_reason TEXT DEFAULT '',

                    reversed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    recorded_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_pay_cols = [c[1] for c in cursor.execute("PRAGMA table_info(payments);").fetchall()]

            common_pay = [c for c in ['id', 'payment_reference', 'invoice_id', 'student_id', 'amount', 'payment_method', 'payment_date', 'transaction_id', 'status', 'notes', 'recorded_by', 'created_at'] if c in old_pay_cols]

            if common_pay:

                c_str = ", ".join(common_pay)

                cursor.execute(f"INSERT INTO payments_new ({c_str}) SELECT {c_str} FROM payments;")

            cursor.execute("DROP TABLE IF EXISTS payments;")

            cursor.execute("ALTER TABLE payments_new RENAME TO payments;")



            # 4. Enhance refunds

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS refunds_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    refund_reference TEXT NOT NULL UNIQUE,

                    payment_id INTEGER NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,

                    invoice_id INTEGER NULL REFERENCES invoices(id) ON DELETE SET NULL,

                    student_id INTEGER NULL REFERENCES students(id) ON DELETE SET NULL,

                    amount REAL NOT NULL CHECK(amount > 0),

                    reason TEXT NOT NULL,

                    refund_method TEXT NOT NULL DEFAULT 'Bank_Transfer',

                    rejection_reason TEXT DEFAULT '',

                    status TEXT NOT NULL DEFAULT 'Requested' CHECK(status IN ('Requested', 'Initiated', 'Under_Review', 'Under Review', 'Approved', 'Rejected', 'Processed', 'Cancelled')),

                    requested_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    reviewed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    approved_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    processed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    transaction_reference TEXT DEFAULT '',

                    processed_at TIMESTAMP NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_ref_cols = [c[1] for c in cursor.execute("PRAGMA table_info(refunds);").fetchall()]

            common_ref = [c for c in ['id', 'refund_reference', 'payment_id', 'amount', 'reason', 'status', 'approved_by', 'processed_at', 'created_at'] if c in old_ref_cols]

            if common_ref:

                c_str = ", ".join(common_ref)

                cursor.execute(f"INSERT INTO refunds_new ({c_str}) SELECT {c_str} FROM refunds;")

            cursor.execute("DROP TABLE IF EXISTS refunds;")

            cursor.execute("ALTER TABLE refunds_new RENAME TO refunds;")



            # 5. Financial B-Tree Indexes

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fee_structures_hostel ON fee_structures(hostel_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fee_structures_category ON fee_structures(fee_category);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fee_structures_year ON fee_structures(academic_year, is_active);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_student ON invoices(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_due ON invoices(due_date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_number ON invoices(invoice_number);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_invoice ON payments(invoice_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_student ON payments(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_ref ON payments(payment_reference);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_date ON payments(payment_date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_refunds_payment ON refunds(payment_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_refunds_status ON refunds(status);")



            cursor.execute("PRAGMA foreign_keys = ON;")

            record_migration(conn, "007_fee_and_financial_enhancements", "Fee Structures, Invoicing, Payments & Refund Workflows", commit=False)


            


            conn.commit()

            applied_now.append("007_fee_and_financial_enhancements")

            logger.info("Migration 007_fee_and_financial_enhancements applied successfully.")





        # =========================================================================

        # MIGRATION 008: Mess & Inventory Operations

        # =========================================================================

        if "008_mess_and_inventory_enhancements" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 008_mess_and_inventory_enhancements...")

            cursor = conn.cursor()

            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")



            # 1. Suppliers Table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS suppliers (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    name TEXT NOT NULL UNIQUE,

                    contact_person TEXT DEFAULT '',

                    phone TEXT DEFAULT '',

                    email TEXT DEFAULT '',

                    address TEXT DEFAULT '',

                    category TEXT DEFAULT 'General',

                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            # 2. Enhance mess_menus

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS mess_menus_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE CASCADE,

                    menu_date TEXT NULL,

                    day_of_week TEXT NOT NULL CHECK(day_of_week IN ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')),

                    meal_type TEXT NOT NULL CHECK(meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Snacks', 'Dinner')),

                    title TEXT DEFAULT '',

                    items_description TEXT NOT NULL,

                    items TEXT NOT NULL DEFAULT '[]',

                    start_time TEXT DEFAULT '',

                    end_time TEXT DEFAULT '',

                    is_special INTEGER NOT NULL DEFAULT 0 CHECK(is_special IN (0, 1)),

                    status TEXT NOT NULL DEFAULT 'Published' CHECK(status IN ('Draft', 'Published', 'Cancelled')),

                    cancelled_reason TEXT DEFAULT '',

                    created_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_mm_cols = [c[1] for c in cursor.execute("PRAGMA table_info(mess_menus);").fetchall()]

            common_mm = [c for c in ['id', 'day_of_week', 'meal_type', 'items_description', 'is_special', 'created_at', 'updated_at'] if c in old_mm_cols]

            if common_mm:

                c_str = ", ".join(common_mm)

                cursor.execute(f"INSERT INTO mess_menus_new ({c_str}) SELECT {c_str} FROM mess_menus;")

            cursor.execute("DROP TABLE IF EXISTS mess_menus;")

            cursor.execute("ALTER TABLE mess_menus_new RENAME TO mess_menus;")



            # 3. Enhance mess_subscriptions

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS mess_subscriptions_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    subscription_reference TEXT NOT NULL UNIQUE,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,

                    hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,

                    plan_type TEXT NOT NULL CHECK(plan_type IN ('Monthly', 'Semester', 'Custom', 'Annual')),

                    diet_type TEXT NOT NULL DEFAULT 'Regular' CHECK(diet_type IN ('Regular', 'Vegetarian', 'Non-Vegetarian', 'Jain', 'Special')),

                    start_date TEXT NOT NULL,

                    end_date TEXT NOT NULL,

                    monthly_fee REAL NOT NULL CHECK(monthly_fee >= 0),

                    total_fee REAL NOT NULL DEFAULT 0.0 CHECK(total_fee >= 0),

                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Pending', 'Active', 'Suspended', 'Expired', 'Cancelled')),

                    invoice_id INTEGER NULL REFERENCES invoices(id) ON DELETE SET NULL,

                    is_exempted INTEGER NOT NULL DEFAULT 0 CHECK(is_exempted IN (0, 1)),

                    exemption_reason TEXT DEFAULT '',

                    remarks TEXT DEFAULT '',

                    approved_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    CHECK(end_date >= start_date)

                );

            """)

            old_sub_cols = [c[1] for c in cursor.execute("PRAGMA table_info(mess_subscriptions);").fetchall()]

            if 'id' in old_sub_cols:

                cursor.execute("""

                    INSERT INTO mess_subscriptions_new (

                        id, subscription_reference, student_id, plan_type, start_date, end_date,

                        monthly_fee, total_fee, status, created_at, updated_at

                    )

                    SELECT

                        id, 'SUB-LEGACY-' || id, student_id, plan_type, start_date, end_date,

                        monthly_fee, monthly_fee, status, created_at, updated_at

                    FROM mess_subscriptions;

                """)

            cursor.execute("DROP TABLE IF EXISTS mess_subscriptions;")

            cursor.execute("ALTER TABLE mess_subscriptions_new RENAME TO mess_subscriptions;")



            # 4. Enhance meal_attendance

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS meal_attendance_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,

                    subscription_id INTEGER NULL REFERENCES mess_subscriptions(id) ON DELETE SET NULL,

                    hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,

                    date TEXT NOT NULL,

                    meal_type TEXT NOT NULL CHECK(meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Snacks', 'Dinner')),

                    verification_method TEXT NOT NULL DEFAULT 'Manual' CHECK(verification_method IN ('Manual', 'QR_Scan', 'Biometric', 'RFID')),

                    status TEXT NOT NULL DEFAULT 'Present' CHECK(status IN ('Present', 'Absent', 'Corrected', 'Cancelled')),

                    marked_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    correction_reason TEXT DEFAULT '',

                    corrected_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    UNIQUE(student_id, date, meal_type)

                );

            """)

            old_att_cols = [c[1] for c in cursor.execute("PRAGMA table_info(meal_attendance);").fetchall()]

            common_att = [c for c in ['id', 'student_id', 'date', 'meal_type', 'marked_at'] if c in old_att_cols]

            if common_att:

                c_str = ", ".join(common_att)

                cursor.execute(f"INSERT OR IGNORE INTO meal_attendance_new ({c_str}) SELECT {c_str} FROM meal_attendance;")

            cursor.execute("DROP TABLE IF EXISTS meal_attendance;")

            cursor.execute("ALTER TABLE meal_attendance_new RENAME TO meal_attendance;")



            # 5. Enhance inventory_categories default records

            default_cats = [

                ("Food Grains", "Rice, wheat, pulses, oats, and cereals"),

                ("Vegetables", "Fresh vegetables, tubers, and greens"),

                ("Fruits", "Fresh seasonal fruits"),

                ("Dairy Products", "Milk, curd, paneer, butter, and cheese"),

                ("Cooking Oil and Spices", "Edible oils, ghee, ground spices, and herbs"),

                ("Cleaning Supplies", "Detergents, floor cleaners, disinfectants, and sanitizers"),

                ("Kitchen Equipment", "Utensils, cookers, pans, and appliances"),

                ("Furniture", "Beds, study tables, chairs, and cupboards"),

                ("Maintenance Materials", "Pipes, plumbing fixtures, cement, and paint"),

                ("Other", "Miscellaneous institutional hostel items")

            ]

            for cat_name, cat_desc in default_cats:

                cursor.execute("""

                    INSERT INTO inventory_categories (name, description)

                    SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM inventory_categories WHERE name = ?);

                """, (cat_name, cat_desc, cat_name))



            # 6. Enhance inventory_items

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS inventory_items_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    item_code TEXT NOT NULL UNIQUE,

                    name TEXT NOT NULL,

                    category_id INTEGER NOT NULL REFERENCES inventory_categories(id) ON DELETE RESTRICT,

                    supplier_id INTEGER NULL REFERENCES suppliers(id) ON DELETE SET NULL,

                    hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,

                    description TEXT DEFAULT '',

                    unit TEXT NOT NULL,

                    quantity_in_stock REAL NOT NULL DEFAULT 0.0 CHECK(quantity_in_stock >= 0),

                    min_reorder_level REAL NOT NULL DEFAULT 0.0 CHECK(min_reorder_level >= 0),

                    max_stock_threshold REAL NULL,

                    unit_price REAL NOT NULL DEFAULT 0.0 CHECK(unit_price >= 0),

                    storage_location TEXT NOT NULL DEFAULT 'Main Store',

                    expiry_date TEXT NULL,

                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Available', 'Inactive', 'Discontinued', 'Low_Stock', 'Out_of_Stock')),

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_item_cols = [c[1] for c in cursor.execute("PRAGMA table_info(inventory_items);").fetchall()]

            common_items = [c for c in ['id', 'category_id', 'item_code', 'name', 'description', 'unit', 'quantity_in_stock', 'min_reorder_level', 'unit_price', 'status', 'created_at', 'updated_at'] if c in old_item_cols]

            if common_items:

                c_str = ", ".join(common_items)

                cursor.execute(f"INSERT INTO inventory_items_new ({c_str}) SELECT {c_str} FROM inventory_items;")

            cursor.execute("DROP TABLE IF EXISTS inventory_items;")

            cursor.execute("ALTER TABLE inventory_items_new RENAME TO inventory_items;")



            # 7. Enhance inventory_transactions

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS inventory_transactions_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    transaction_reference TEXT NOT NULL UNIQUE,

                    item_id INTEGER NOT NULL REFERENCES inventory_items(id) ON DELETE RESTRICT,

                    transaction_type TEXT NOT NULL CHECK(transaction_type IN ('Stock_In', 'Stock_Out', 'Adjustment', 'Transfer', 'Damaged', 'Wastage', 'Expired')),

                    quantity REAL NOT NULL CHECK(quantity > 0),

                    unit_price REAL NOT NULL DEFAULT 0.0 CHECK(unit_price >= 0),

                    total_amount REAL NOT NULL DEFAULT 0.0 CHECK(total_amount >= 0),

                    supplier_id INTEGER NULL REFERENCES suppliers(id) ON DELETE SET NULL,

                    invoice_reference TEXT DEFAULT '',

                    purchase_date TEXT NULL,

                    department_destination TEXT DEFAULT '',

                    purpose TEXT DEFAULT '',

                    issued_to_user INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    source_location TEXT DEFAULT '',

                    target_location TEXT DEFAULT '',

                    adjustment_reason TEXT DEFAULT '',

                    approval_status TEXT NOT NULL DEFAULT 'Approved' CHECK(approval_status IN ('Pending_Approval', 'Approved', 'Rejected')),

                    approved_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    related_maintenance_task_id INTEGER NULL REFERENCES maintenance_tasks(id) ON DELETE SET NULL,

                    performed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    notes TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            old_tx_cols = [c[1] for c in cursor.execute("PRAGMA table_info(inventory_transactions);").fetchall()]

            if 'id' in old_tx_cols:

                cursor.execute("""

                    INSERT INTO inventory_transactions_new (

                        id, transaction_reference, item_id, transaction_type, quantity,

                        unit_price, total_amount, related_maintenance_task_id, performed_by, notes, created_at

                    )

                    SELECT

                        id, 'TX-LEGACY-' || id, item_id, transaction_type, quantity,

                        unit_price, ROUND(quantity * unit_price, 2), related_maintenance_task_id, performed_by, notes, created_at

                    FROM inventory_transactions;

                """)

            cursor.execute("DROP TABLE IF EXISTS inventory_transactions;")

            cursor.execute("ALTER TABLE inventory_transactions_new RENAME TO inventory_transactions;")



            # 8. Composite B-Tree Indexes

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_menus_hostel ON mess_menus(hostel_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_menus_date ON mess_menus(menu_date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_menus_day_meal ON mess_menus(day_of_week, meal_type);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_subs_student ON mess_subscriptions(student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_subs_status ON mess_subscriptions(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_subs_dates ON mess_subscriptions(start_date, end_date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_meal_att_student_date ON meal_attendance(student_id, date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_meal_att_date_meal ON meal_attendance(date, meal_type);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_items_code ON inventory_items(item_code);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_items_cat ON inventory_items(category_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_items_stock ON inventory_items(quantity_in_stock);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_items_expiry ON inventory_items(expiry_date);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_tx_item ON inventory_transactions(item_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_tx_type ON inventory_transactions(transaction_type);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_tx_date ON inventory_transactions(created_at);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_suppliers_name ON suppliers(name);")



            cursor.execute("PRAGMA foreign_keys = ON;")

            record_migration(conn, "008_mess_and_inventory_enhancements", "Mess Menus, Subscriptions, Meal Attendance, Inventory & Suppliers", commit=False)


            


            conn.commit()

            applied_now.append("008_mess_and_inventory_enhancements")

            logger.info("Migration 008_mess_and_inventory_enhancements applied successfully.")



        # Migration 009: Notifications, Announcements & System Administration Enhancements

        if "009_notifications_announcements_and_admin_enhancements" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 009_notifications_announcements_and_admin_enhancements...")

            cursor = conn.cursor()

            cursor.execute("PRAGMA foreign_keys = OFF;")



            # 1. Enhance notifications table

            cursor.execute("PRAGMA table_info(notifications);")

            notif_cols = [c[1] for c in cursor.fetchall()]

            if "category" not in notif_cols:

                cursor.execute("ALTER TABLE notifications ADD COLUMN category TEXT DEFAULT 'general';")

            if "priority" not in notif_cols:

                cursor.execute("ALTER TABLE notifications ADD COLUMN priority TEXT DEFAULT 'Normal';")

            if "related_entity_type" not in notif_cols:

                cursor.execute("ALTER TABLE notifications ADD COLUMN related_entity_type TEXT DEFAULT '';")

            if "related_entity_id" not in notif_cols:

                cursor.execute("ALTER TABLE notifications ADD COLUMN related_entity_id TEXT DEFAULT '';")

            if "event_key" not in notif_cols:

                cursor.execute("ALTER TABLE notifications ADD COLUMN event_key TEXT DEFAULT '';")

            if "delivery_channel" not in notif_cols:

                cursor.execute("ALTER TABLE notifications ADD COLUMN delivery_channel TEXT DEFAULT 'in_app';")



            # 2. Create notification_preferences table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS notification_preferences (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,

                    in_app_enabled INTEGER DEFAULT 1 CHECK(in_app_enabled IN (0, 1)),

                    email_enabled INTEGER DEFAULT 0 CHECK(email_enabled IN (0, 1)),

                    browser_enabled INTEGER DEFAULT 0 CHECK(browser_enabled IN (0, 1)),

                    disabled_categories TEXT DEFAULT '[]',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            # 3. Enhance announcements table schema

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS announcements_new (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    title TEXT NOT NULL,

                    content TEXT NOT NULL,

                    category TEXT NOT NULL DEFAULT 'General Notice',

                    priority TEXT NOT NULL DEFAULT 'Normal' CHECK(priority IN ('Low', 'Normal', 'High', 'Critical', 'Emergency', 'low', 'normal', 'high', 'urgent')),

                    target_audience TEXT NOT NULL DEFAULT 'All Users',

                    target_hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,

                    target_roles TEXT DEFAULT '',

                    status TEXT NOT NULL DEFAULT 'Published' CHECK(status IN ('Draft', 'Scheduled', 'Published', 'Expired', 'Archived')),

                    publish_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    expires_at TIMESTAMP NULL,

                    attachment_url TEXT DEFAULT '',

                    attachment_name TEXT DEFAULT '',

                    created_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    published_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    published_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    archived_at TIMESTAMP NULL,

                    archived_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            cursor.execute("""

                INSERT INTO announcements_new (

                    id, title, content, target_audience, priority, published_by, published_at, expires_at, is_active, created_at

                )

                SELECT id, title, content, target_audience, priority, published_by, published_at, expires_at, is_active, created_at

                FROM announcements;

            """)

            cursor.execute("DROP TABLE IF EXISTS announcements;")

            cursor.execute("ALTER TABLE announcements_new RENAME TO announcements;")



            # 4. Create announcement_views table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS announcement_views (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    announcement_id INTEGER NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,

                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,

                    viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    acknowledged_at TIMESTAMP NULL,

                    UNIQUE(announcement_id, user_id)

                );

            """)



            # 5. Create system_setting_history table

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS system_setting_history (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    setting_key TEXT NOT NULL,

                    old_value TEXT,

                    new_value TEXT NOT NULL,

                    changed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,

                    reason TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)



            # 6. Seed standard system settings

            standard_settings = [

                ('app_name', 'Hostel Management System TQM', 'general', 'Application display name'),

                ('institution_name', 'University College of Engineering', 'general', 'Institute name'),

                ('institution_contact', '+91-20-25507000, contact@uce.edu.in', 'general', 'Institute official contact details'),

                ('institution_logo', '/static/img/logo.png', 'general', 'Institution logo URL'),

                ('default_timezone', 'Asia/Kolkata', 'localization', 'Default system timezone'),

                ('date_format', 'YYYY-MM-DD', 'localization', 'Standard date display format'),

                ('time_format', 'HH:mm', 'localization', 'Standard time display format'),

                ('currency', 'INR', 'finance', 'Standard billing currency'),

                ('currency_symbol', '₹', 'finance', 'Billing currency symbol'),

                ('academic_session', '2026-27', 'academic', 'Current academic operational session'),

                ('admission_auto_approval', 'false', 'admission', 'Enable automatic admission review approval'),

                ('max_applications_per_student', '1', 'admission', 'Maximum active admission applications per candidate'),

                ('auto_allocation_enabled', 'true', 'allocation', 'Allow algorithmic smart room suggestions'),

                ('room_transfer_cooldown_days', '14', 'allocation', 'Minimum days before subsequent room transfer request'),

                ('attendance_cutoff_time', '22:00', 'attendance', 'Nightly attendance curfew reporting cutoff'),

                ('min_attendance_percentage', '75.0', 'attendance', 'Minimum academic attendance threshold'),

                ('max_leave_duration_days', '15', 'leave', 'Maximum permissible consecutive leave span'),

                ('require_parent_consent', 'true', 'leave', 'Require guardian verification for overnight leaves'),

                ('visiting_hours_start', '09:00', 'visitor', 'Campus visitor entry opening time'),

                ('visiting_hours_end', '19:00', 'visitor', 'Campus visitor departure closing time'),

                ('max_visitor_stay_hours', '4', 'visitor', 'Maximum authorized duration per visitor pass'),

                ('late_fine_grace_period_days', '7', 'finance', 'Grace period days before late payment penalties apply'),

                ('daily_late_fine_rate', '50.0', 'finance', 'Daily penalty amount for overdue fee payments'),

                ('email_notifications_enabled', 'false', 'notification', 'Enable outbound email dispatch via SMTP'),

                ('browser_notifications_enabled', 'true', 'notification', 'Enable web push / browser notifications'),

                ('session_timeout_minutes', '30', 'security', 'JWT user session idle timeout window'),

                ('max_login_attempts', '5', 'security', 'Consecutive failed login attempts before lockout'),

                ('lockout_duration_minutes', '15', 'security', 'Account lock duration in minutes upon brute force')

            ]

            for key, val, cat, desc in standard_settings:

                cursor.execute("""

                    INSERT INTO system_settings (setting_key, setting_value, category, description, updated_at)

                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)

                    ON CONFLICT(setting_key) DO UPDATE SET

                        category = excluded.category,

                        description = excluded.description;

                """, (key, val, cat, desc))



            # 7. Seed sample announcements (defer user/hostel references until seeded)

            cursor.execute("""

                INSERT OR IGNORE INTO announcements (

                    id, title, content, category, priority, target_audience, target_hostel_id,

                    status, publish_at, created_by, published_by, is_active, created_at

                ) VALUES

                (1, 'Hostel Annual Maintenance & Wi-Fi Upgrade', 'Hostel Wi-Fi access points and electrical switchboards will undergo routine maintenance this weekend from 10:00 AM to 02:00 PM.', 'Maintenance Notice', 'Normal', 'All Users', NULL, 'Published', CURRENT_TIMESTAMP, (SELECT id FROM users WHERE id = 1), (SELECT id FROM users WHERE id = 1), 1, CURRENT_TIMESTAMP),

                (2, 'Semester Fee Payment Deadline Notice', 'All residential students are hereby reminded to clear their semester hostel and mess dues before November 15, 2026 to avoid late payment fines.', 'Fee Notice', 'High', 'All Students', NULL, 'Published', CURRENT_TIMESTAMP, (SELECT id FROM users WHERE id = 1), (SELECT id FROM users WHERE id = 1), 1, CURRENT_TIMESTAMP),

                (3, 'Emergency Water Pipeline Repair', 'Emergency maintenance is in progress on the central water supply line of Nilgiri Boys Hostel. Tanker backup has been deployed on ground floor.', 'Emergency Notice', 'Critical', 'Hostel Residents', (SELECT id FROM hostels WHERE id = 1), 'Published', CURRENT_TIMESTAMP, (SELECT id FROM users WHERE id = 1), (SELECT id FROM users WHERE id = 1), 1, CURRENT_TIMESTAMP);

            """)



            # 8. Composite B-Tree Indexes for Sub-10ms Q05 SLA

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id, is_read, created_at);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_category ON notifications(category, priority);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_event_key ON notifications(event_key);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_announcements_status_publish ON announcements(status, publish_at, expires_at);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_announcements_target ON announcements(target_audience, target_hostel_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_announcement_views_user ON announcement_views(user_id, announcement_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_user_action ON audit_logs(user_id, action, created_at);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_entity ON audit_logs(entity_name, entity_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_role_status ON users(is_active, username);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_settings_key ON system_settings(setting_key);")



            cursor.execute("PRAGMA foreign_keys = ON;")

            record_migration(conn, "009_notifications_announcements_and_admin_enhancements", "Notifications, Preferences, Announcements, Views, Settings & Audit Indexes", commit=False)


            


            conn.commit()

            applied_now.append("009_notifications_announcements_and_admin_enhancements")

            logger.info("Migration 009_notifications_announcements_and_admin_enhancements applied successfully.")



        # Migration 010: Registration Approval Workflow (Student, Staff, Parent Multi-Party Approvals)

        if "010_registration_approval_workflow" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 010_registration_approval_workflow...")

            cursor = conn.cursor()

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS registration_requests (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,

                    username TEXT NOT NULL,

                    email TEXT NOT NULL,

                    first_name TEXT NOT NULL,

                    last_name TEXT NOT NULL,

                    phone TEXT,

                    requested_role TEXT NOT NULL,

                    specialization TEXT,

                    student_roll_no TEXT,

                    branch TEXT,

                    linked_student_id INTEGER REFERENCES students(id),

                    relationship TEXT,

                    status TEXT NOT NULL DEFAULT 'Pending',

                    admin_warden_approval_status TEXT NOT NULL DEFAULT 'Pending',

                    admin_warden_approved_by INTEGER REFERENCES users(id),

                    admin_warden_approved_at TEXT,

                    admin_warden_role TEXT,

                    student_approval_status TEXT NOT NULL DEFAULT 'Pending',

                    student_approved_by INTEGER REFERENCES users(id),

                    student_approved_at TEXT,

                    rejection_reason TEXT,

                    created_at TEXT NOT NULL DEFAULT (datetime('now')),

                    updated_at TEXT NOT NULL DEFAULT (datetime('now'))

                );

            """)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reg_req_user ON registration_requests(user_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reg_req_status ON registration_requests(status);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reg_req_linked_student ON registration_requests(linked_student_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reg_req_role ON registration_requests(requested_role);")

            record_migration(conn, "010_registration_approval_workflow", "Multi-party registration approval tables and indexes", commit=False)


            


            conn.commit()

            applied_now.append("010_registration_approval_workflow")

            logger.info("Migration 010_registration_approval_workflow applied successfully.")



        # Migration 011: Staff ID and Student ID Unique Identifiers

        if "011_staff_ids_and_unique_identifiers" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 011_staff_ids_and_unique_identifiers...")

            cursor = conn.cursor()



            # 1. Add staff_id to users if not present

            user_cols = [c[1] for c in cursor.execute("PRAGMA table_info(users);").fetchall()]

            if "staff_id" not in user_cols:

                cursor.execute("ALTER TABLE users ADD COLUMN staff_id TEXT;")



            # 2. Add staff_id to registration_requests if not present

            reg_cols = [c[1] for c in cursor.execute("PRAGMA table_info(registration_requests);").fetchall()]

            if "staff_id" not in reg_cols:

                cursor.execute("ALTER TABLE registration_requests ADD COLUMN staff_id TEXT;")



            # 3. Create unique index for staff_id on users

            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_staff_id ON users(staff_id) WHERE staff_id IS NOT NULL;")



            # 4. Backfill unique Staff IDs for all existing staff members

            staff_roles = ('super_admin', 'hostel_admin', 'warden', 'assistant_warden', 'accountant', 'mess_manager', 'maintenance_staff', 'security_guard', 'admission_officer', 'auditor')

            cursor.execute("""

                SELECT DISTINCT u.id

                FROM users u

                JOIN user_roles ur ON u.id = ur.user_id

                JOIN roles r ON ur.role_id = r.id

                WHERE r.name IN (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) AND (u.staff_id IS NULL OR u.staff_id = '')

                ORDER BY u.id ASC;

            """, staff_roles)

            staff_user_ids = [row[0] for row in cursor.fetchall()]

            for uid in staff_user_ids:

                s_id = f"STF-{uid:04d}"

                cursor.execute("UPDATE users SET staff_id = ? WHERE id = ?;", (s_id, uid))



            record_migration(conn, "011_staff_ids_and_unique_identifiers", "Add staff_id column, unique indexes, and backfill staff and student unique identifiers", commit=False)




            




            conn.commit()

            applied_now.append("011_staff_ids_and_unique_identifiers")

            logger.info("Migration 011_staff_ids_and_unique_identifiers applied successfully.")



        # 12. Migration 012: Gender support for users and registration requests

        if "012_gender_support_for_users_and_registrations" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 012_gender_support_for_users_and_registrations...")

            cursor = conn.cursor()



            # 1. Add gender to users if not present

            user_cols = [c[1] for c in cursor.execute("PRAGMA table_info(users);").fetchall()]

            if "gender" not in user_cols:

                cursor.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT 'Male';")



            # 2. Add gender to registration_requests if not present

            reg_cols = [c[1] for c in cursor.execute("PRAGMA table_info(registration_requests);").fetchall()]

            if "gender" not in reg_cols:

                cursor.execute("ALTER TABLE registration_requests ADD COLUMN gender TEXT DEFAULT 'Male';")



            # 3. Synchronize existing students' gender to users table

            cursor.execute("""

                UPDATE users

                SET gender = (SELECT s.gender FROM students s WHERE s.id = users.linked_student_id)

                WHERE users.linked_student_id IS NOT NULL AND EXISTS (SELECT 1 FROM students s WHERE s.id = users.linked_student_id);

            """)



            record_migration(conn, "012_gender_support_for_users_and_registrations", "Add gender column to users and registration_requests tables", commit=False)




            




            conn.commit()

            applied_now.append("012_gender_support_for_users_and_registrations")

            logger.info("Migration 012_gender_support_for_users_and_registrations applied successfully.")



        # 13. Migration 013: Hostel Warden hostel allocation constraint & Mother Teresa Girls Hostel (Single Rooms)

        if "013_hostel_warden_allocation_and_girls_single_hostel" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 013_hostel_warden_allocation_and_girls_single_hostel...")

            cursor = conn.cursor()



            # 1. Add hostel_id to registration_requests if not present

            reg_cols = [c[1] for c in cursor.execute("PRAGMA table_info(registration_requests);").fetchall()]

            if "hostel_id" not in reg_cols:

                cursor.execute("ALTER TABLE registration_requests ADD COLUMN hostel_id INTEGER REFERENCES hostels(id);")



            record_migration(conn, "013_hostel_warden_allocation_and_girls_single_hostel", "Add hostel_id to registration_requests", commit=False)




            




            conn.commit()

            applied_now.append("013_hostel_warden_allocation_and_girls_single_hostel")

            logger.info("Migration 013_hostel_warden_allocation_and_girls_single_hostel applied successfully.")



        # 14. Migration 014: Authoritative Integer Paise Monetary Storage

        if "014_monetary_paise_migration" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 014_monetary_paise_migration (authoritative integer paise storage)...")

            from backend.app.utils.currency import to_paise

            cursor = conn.cursor()



            # 1. fee_structures: amount_paise, late_fine_amount_paise

            cols = [c[1] for c in cursor.execute("PRAGMA table_info(fee_structures);").fetchall()]

            if "amount_paise" not in cols:

                cursor.execute("ALTER TABLE fee_structures ADD COLUMN amount_paise INTEGER DEFAULT 0;")

            if "late_fine_amount_paise" not in cols:

                cursor.execute("ALTER TABLE fee_structures ADD COLUMN late_fine_amount_paise INTEGER DEFAULT 0;")



            cursor.execute("SELECT id, amount, COALESCE(late_fine_amount, 0) FROM fee_structures;")

            for row in cursor.fetchall():

                fs_id, amt, late_amt = row

                cursor.execute(

                    "UPDATE fee_structures SET amount_paise = ?, late_fine_amount_paise = ? WHERE id = ?;",

                    (to_paise(amt), to_paise(late_amt), fs_id)

                )



            # 2. invoices: total_amount_paise, paid_amount_paise, discount_amount_paise, fine_amount_paise

            cols = [c[1] for c in cursor.execute("PRAGMA table_info(invoices);").fetchall()]

            if "total_amount_paise" not in cols:

                cursor.execute("ALTER TABLE invoices ADD COLUMN total_amount_paise INTEGER DEFAULT 0;")

            if "paid_amount_paise" not in cols:

                cursor.execute("ALTER TABLE invoices ADD COLUMN paid_amount_paise INTEGER DEFAULT 0;")

            if "discount_amount_paise" not in cols:

                cursor.execute("ALTER TABLE invoices ADD COLUMN discount_amount_paise INTEGER DEFAULT 0;")

            if "fine_amount_paise" not in cols:

                cursor.execute("ALTER TABLE invoices ADD COLUMN fine_amount_paise INTEGER DEFAULT 0;")



            cursor.execute("SELECT id, total_amount, COALESCE(paid_amount, 0), COALESCE(discount_amount, 0), COALESCE(fine_amount, 0) FROM invoices;")

            for row in cursor.fetchall():

                inv_id, total, paid, discount, fine = row

                cursor.execute(

                    "UPDATE invoices SET total_amount_paise = ?, paid_amount_paise = ?, discount_amount_paise = ?, fine_amount_paise = ? WHERE id = ?;",

                    (to_paise(total), to_paise(paid), to_paise(discount), to_paise(fine), inv_id)

                )



            # 3. invoice_items: amount_paise

            cols = [c[1] for c in cursor.execute("PRAGMA table_info(invoice_items);").fetchall()]

            if "amount_paise" not in cols:

                cursor.execute("ALTER TABLE invoice_items ADD COLUMN amount_paise INTEGER DEFAULT 0;")



            cursor.execute("SELECT id, amount FROM invoice_items;")

            for row in cursor.fetchall():

                item_id, amt = row

                cursor.execute(

                    "UPDATE invoice_items SET amount_paise = ? WHERE id = ?;",

                    (to_paise(amt), item_id)

                )



            # 4. payments: amount_paise

            cols = [c[1] for c in cursor.execute("PRAGMA table_info(payments);").fetchall()]

            if "amount_paise" not in cols:

                cursor.execute("ALTER TABLE payments ADD COLUMN amount_paise INTEGER DEFAULT 0;")



            cursor.execute("SELECT id, amount FROM payments;")

            for row in cursor.fetchall():

                pay_id, amt = row

                cursor.execute(

                    "UPDATE payments SET amount_paise = ? WHERE id = ?;",

                    (to_paise(amt), pay_id)

                )



            # 5. refunds: amount_paise

            cols = [c[1] for c in cursor.execute("PRAGMA table_info(refunds);").fetchall()]

            if "amount_paise" not in cols:

                cursor.execute("ALTER TABLE refunds ADD COLUMN amount_paise INTEGER DEFAULT 0;")



            cursor.execute("SELECT id, amount FROM refunds;")

            for row in cursor.fetchall():

                ref_id, amt = row

                cursor.execute(

                    "UPDATE refunds SET amount_paise = ? WHERE id = ?;",

                    (to_paise(amt), ref_id)

                )



            record_migration(conn, "014_monetary_paise_migration", "Authoritative Integer Paise Monetary Storage", commit=False)




            




            conn.commit()

            applied_now.append("014_monetary_paise_migration")

            logger.info("Migration 014_monetary_paise_migration applied successfully.")



        # 15. Migration 015: Enforce Referential Integrity and Clean Orphans with Archival

        if "015_enforce_referential_integrity_and_clean_orphans" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 015_enforce_referential_integrity_and_clean_orphans...")

            cursor = conn.cursor()

            execute_sql_statements(cursor, HISTORICAL_ORPHAN_ARCHIVES_SQL)



            # 1. Hostels: Nullify dangling warden_id without fabricating fake warden user

            cursor.execute("SELECT * FROM hostels WHERE warden_id IS NOT NULL AND warden_id NOT IN (SELECT id FROM users);")

            hostels = cursor.fetchall()

            for h in hostels:

                h_dict = row_to_dict(cursor, h)

                archive_orphan_record(

                    cursor,

                    source_table="hostels",

                    source_record_id=h_dict.get("id"),

                    broken_col="warden_id",

                    orig_ref_id=h_dict.get("warden_id"),

                    payload=h_dict,

                    reason="Referenced warden_id does not exist in users table; nullified to maintain referential integrity without fabricating warden assignment",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE hostels

                SET warden_id = NULL

                WHERE warden_id IS NOT NULL AND warden_id NOT IN (SELECT id FROM users);

            """)



            # 2. Visitors & visitor_logs: Clean and archive any dangling visitor logs without fabricating fake visitor identities

            cursor.execute("SELECT * FROM visitor_logs WHERE visitor_id IS NOT NULL AND visitor_id NOT IN (SELECT id FROM visitors);")

            dangling_vl = cursor.fetchall()

            for vl in dangling_vl:

                vl_dict = row_to_dict(cursor, vl)

                archive_orphan_record(

                    cursor,

                    source_table="visitor_logs",

                    source_record_id=vl_dict.get("id"),

                    broken_col="visitor_id",

                    orig_ref_id=vl_dict.get("visitor_id"),

                    payload=vl_dict,

                    reason="Historical visitor log with non-existent visitor_id archived before removal to preserve referential integrity without fabricating visitor identity",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                DELETE FROM visitor_logs

                WHERE visitor_id IS NOT NULL AND visitor_id NOT IN (SELECT id FROM visitors);

            """)



            # 3. Registration requests

            cursor.execute("SELECT * FROM registration_requests WHERE admin_warden_approved_by IS NOT NULL AND admin_warden_approved_by NOT IN (SELECT id FROM users);")

            for r in cursor.fetchall():

                r_dict = row_to_dict(cursor, r)

                archive_orphan_record(

                    cursor,

                    source_table="registration_requests",

                    source_record_id=r_dict.get("id"),

                    broken_col="admin_warden_approved_by",

                    orig_ref_id=r_dict.get("admin_warden_approved_by"),

                    payload=r_dict,

                    reason="Referenced admin_warden_approved_by user does not exist; nullified to preserve registration application",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE registration_requests

                SET admin_warden_approved_by = NULL

                WHERE admin_warden_approved_by IS NOT NULL AND admin_warden_approved_by NOT IN (SELECT id FROM users);

            """)



            cursor.execute("SELECT * FROM registration_requests WHERE student_approved_by IS NOT NULL AND student_approved_by NOT IN (SELECT id FROM users);")

            for r in cursor.fetchall():

                r_dict = row_to_dict(cursor, r)

                archive_orphan_record(

                    cursor,

                    source_table="registration_requests",

                    source_record_id=r_dict.get("id"),

                    broken_col="student_approved_by",

                    orig_ref_id=r_dict.get("student_approved_by"),

                    payload=r_dict,

                    reason="Referenced student_approved_by user does not exist; nullified to preserve registration application",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE registration_requests

                SET student_approved_by = NULL

                WHERE student_approved_by IS NOT NULL AND student_approved_by NOT IN (SELECT id FROM users);

            """)



            # 3b. Announcements: Nullify dangling references

            cursor.execute("UPDATE announcements SET created_by = NULL WHERE created_by IS NOT NULL AND created_by NOT IN (SELECT id FROM users);")

            cursor.execute("UPDATE announcements SET published_by = NULL WHERE published_by IS NOT NULL AND published_by NOT IN (SELECT id FROM users);")

            cursor.execute("UPDATE announcements SET target_hostel_id = NULL WHERE target_hostel_id IS NOT NULL AND target_hostel_id NOT IN (SELECT id FROM hostels);")



            # 4. Leave requests: Nullify dangling approved_by

            cursor.execute("SELECT * FROM leave_requests WHERE approved_by IS NOT NULL AND approved_by NOT IN (SELECT id FROM users);")

            for l in cursor.fetchall():

                l_dict = row_to_dict(cursor, l)

                archive_orphan_record(

                    cursor,

                    source_table="leave_requests",

                    source_record_id=l_dict.get("id"),

                    broken_col="approved_by",

                    orig_ref_id=l_dict.get("approved_by"),

                    payload=l_dict,

                    reason="Referenced approved_by user does not exist; nullified to preserve historical leave request",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE leave_requests

                SET approved_by = NULL

                WHERE approved_by IS NOT NULL AND approved_by NOT IN (SELECT id FROM users);

            """)



            # 5. Complaint updates: Nullify dangling updated_by

            cursor.execute("SELECT * FROM complaint_updates WHERE updated_by IS NOT NULL AND updated_by NOT IN (SELECT id FROM users);")

            for c in cursor.fetchall():

                c_dict = row_to_dict(cursor, c)

                archive_orphan_record(

                    cursor,

                    source_table="complaint_updates",

                    source_record_id=c_dict.get("id"),

                    broken_col="updated_by",

                    orig_ref_id=c_dict.get("updated_by"),

                    payload=c_dict,

                    reason="Referenced updated_by user does not exist; nullified to preserve complaint resolution history",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE complaint_updates

                SET updated_by = NULL

                WHERE updated_by IS NOT NULL AND updated_by NOT IN (SELECT id FROM users);

            """)



            # 6. Audit logs: Nullify dangling user_id

            cursor.execute("SELECT * FROM audit_logs WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);")

            for a in cursor.fetchall():

                a_dict = row_to_dict(cursor, a)

                archive_orphan_record(

                    cursor,

                    source_table="audit_logs",

                    source_record_id=a_dict.get("id"),

                    broken_col="user_id",

                    orig_ref_id=a_dict.get("user_id"),

                    payload=a_dict,

                    reason="Historical audit trail record user_id nullified to preserve audit history",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE audit_logs

                SET user_id = NULL

                WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);

            """)



            # 7. Login history: Nullify dangling user_id

            cursor.execute("SELECT * FROM login_history WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);")

            for lh in cursor.fetchall():

                lh_dict = row_to_dict(cursor, lh)

                archive_orphan_record(

                    cursor,

                    source_table="login_history",

                    source_record_id=lh_dict.get("id"),

                    broken_col="user_id",

                    orig_ref_id=lh_dict.get("user_id"),

                    payload=lh_dict,

                    reason="Historical login attempt record user_id nullified to preserve login telemetry",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                UPDATE login_history

                SET user_id = NULL

                WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);

            """)



            # 8. Notifications: Archive before deletion

            cursor.execute("SELECT * FROM notifications WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);")

            for n in cursor.fetchall():

                n_dict = row_to_dict(cursor, n)

                archive_orphan_record(

                    cursor,

                    source_table="notifications",

                    source_record_id=n_dict.get("id"),

                    broken_col="user_id",

                    orig_ref_id=n_dict.get("user_id"),

                    payload=n_dict,

                    reason="Orphaned notification for deleted user archived before removal",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                DELETE FROM notifications

                WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);

            """)



            # 9. Refresh tokens: Archive before deletion

            cursor.execute("SELECT * FROM refresh_tokens WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);")

            for rt in cursor.fetchall():

                rt_dict = row_to_dict(cursor, rt)

                archive_orphan_record(

                    cursor,

                    source_table="refresh_tokens",

                    source_record_id=rt_dict.get("id"),

                    broken_col="user_id",

                    orig_ref_id=rt_dict.get("user_id"),

                    payload=rt_dict,

                    reason="Dangling refresh token for deleted user archived before removal",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                DELETE FROM refresh_tokens

                WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);

            """)



            # 10. User roles: Archive before deletion

            cursor.execute("SELECT * FROM user_roles WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);")

            for ur in cursor.fetchall():

                ur_dict = row_to_dict(cursor, ur)

                archive_orphan_record(

                    cursor,

                    source_table="user_roles",

                    source_record_id=ur_dict.get("user_id"),

                    broken_col="user_id",

                    orig_ref_id=ur_dict.get("user_id"),

                    payload=ur_dict,

                    reason="Orphaned user role assignment for deleted user archived before removal",

                    migration_version="015_enforce_referential_integrity_and_clean_orphans"

                )

            cursor.execute("""

                DELETE FROM user_roles

                WHERE user_id IS NOT NULL AND user_id NOT IN (SELECT id FROM users);

            """)



            record_migration(conn, "015_enforce_referential_integrity_and_clean_orphans", "Enforce Referential Integrity and Clean Orphans with Archival", commit=False)




            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                logger.info(f"Migration 015 intermediate foreign key check: {len(violations)} records pending reconciliation in Migration 016.")
            conn.commit()

            applied_now.append("015_enforce_referential_integrity_and_clean_orphans")

            logger.info("Migration 015_enforce_referential_integrity_and_clean_orphans applied successfully.")



        # 16. Migration 016: Reconcile Archival and Operational Records

        if "016_reconcile_archival_and_operational_records" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 016_reconcile_archival_and_operational_records...")

            cursor = conn.cursor()

            execute_sql_statements(cursor, HISTORICAL_ORPHAN_ARCHIVES_SQL)



            # Reconcile synthetic warden assignment on Mother Teresa Girls Hostel if set previously

            cursor.execute("SELECT id, name, warden_id FROM hostels WHERE id = 3;")

            h3 = cursor.fetchone()

            if h3:

                h3_dict = row_to_dict(cursor, h3)

                cursor.execute("SELECT id FROM users WHERE username = 'warden';")

                w_row = cursor.fetchone()

                warden_user_id = w_row[0] if w_row else None

                if h3_dict.get("warden_id") == warden_user_id and warden_user_id is not None:

                    archive_orphan_record(

                        cursor,

                        source_table="hostels",

                        source_record_id=3,

                        broken_col="warden_id",

                        orig_ref_id=15,

                        payload=h3_dict,

                        reason="Reconciled erroneous synthetic warden assignment on Mother Teresa Girls Hostel; nullified to reflect true unassigned state and prevent unauthorized access",

                        migration_version="016_reconcile_archival_and_operational_records"

                    )

                    cursor.execute("UPDATE hostels SET warden_id = NULL WHERE id = 3;")



            # Nullify any dangling announcements references

            cursor.execute("UPDATE announcements SET created_by = NULL WHERE created_by IS NOT NULL AND created_by NOT IN (SELECT id FROM users);")

            cursor.execute("UPDATE announcements SET published_by = NULL WHERE published_by IS NOT NULL AND published_by NOT IN (SELECT id FROM users);")

            cursor.execute("UPDATE announcements SET target_hostel_id = NULL WHERE target_hostel_id IS NOT NULL AND target_hostel_id NOT IN (SELECT id FROM hostels);")



            # Validate 0 remaining foreign key violations (Fail-Closed Integrity Check)

            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()

            if violations:

                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]

                err_msg = f"Migration 016 foreign key validation failed with {len(violations)} unresolved violations: {violation_summary}"

                logger.error(err_msg)

                raise RuntimeError(err_msg)



            record_migration(conn, "016_reconcile_archival_and_operational_records", "Reconcile Archival and Operational Records", commit=False)




            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()




            if violations:




                raise RuntimeError(f"Foreign key validation failed for migration 016_reconcile_archival_and_operational_records: {violations}")




            conn.commit()

            applied_now.append("016_reconcile_archival_and_operational_records")

            logger.info("Migration 016_reconcile_archival_and_operational_records applied successfully.")

        # 17. Migration 017: Second-Pass Remediation, Safe Visitor History Repair & Staff Profiles

        if "017_second_pass_remediation_and_profile_tables" not in applied:
            begin_migration_transaction(conn)

            logger.info("Applying Migration 017_second_pass_remediation_and_profile_tables...")

            cursor = conn.cursor()

            execute_sql_statements(cursor, HISTORICAL_ORPHAN_ARCHIVES_SQL)



            # Reconcile and safely archive previously inserted synthetic visitor 101 ('Ramesh Sharma')

            cursor.execute("SELECT * FROM visitors WHERE id = 101 AND name = 'Ramesh Sharma' AND phone = '+91 9876543210';")

            synth_v = cursor.fetchone()

            if synth_v:

                synth_dict = row_to_dict(cursor, synth_v)

                cursor.execute("SELECT COUNT(*) FROM visitor_logs WHERE visitor_id = 101;")

                ref_count = cursor.fetchone()[0]

                if ref_count == 0:

                    archive_orphan_record(

                        cursor,

                        source_table="visitors",

                        source_record_id=101,

                        broken_col="id",

                        orig_ref_id=101,

                        payload=synth_dict,

                        reason="Reconciled and safely archived previously generated synthetic visitor identity (Ramesh Sharma) with 0 active log references",

                        migration_version="017_second_pass_remediation_and_profile_tables"

                    )

                    cursor.execute("DELETE FROM visitors WHERE id = 101;")

                    logger.info("Migration 017: Archived and removed synthetic visitor 101 record.")

                else:

                    logger.warning(f"Migration 017: Visitor 101 has {ref_count} active log references; preserving record.")



            # Expand students table with additional institutional profile fields and support status='Pending'
            cursor.execute("PRAGMA foreign_keys = OFF;")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    user_id INTEGER UNIQUE REFERENCES users(id) ON DELETE SET NULL,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT NOT NULL,
                    gender TEXT NOT NULL CHECK(gender IN ('Male', 'Female', 'Other')),
                    date_of_birth TEXT,
                    blood_group TEXT,
                    branch TEXT NOT NULL,
                    academic_year TEXT NOT NULL,
                    semester INTEGER DEFAULT 1,
                    address TEXT,
                    admission_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Graduated', 'Suspended', 'Withdrawn', 'Pending')),
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now')),
                    course TEXT DEFAULT 'B.Tech',
                    permanent_address TEXT DEFAULT '',
                    current_address TEXT DEFAULT '',
                    city TEXT DEFAULT '',
                    state TEXT DEFAULT '',
                    postal_code TEXT DEFAULT '',
                    country TEXT DEFAULT 'India',
                    guardian_name TEXT DEFAULT '',
                    guardian_relation TEXT DEFAULT 'Parent',
                    guardian_phone TEXT DEFAULT '',
                    guardian_email TEXT DEFAULT '',
                    emergency_contact_name TEXT DEFAULT '',
                    emergency_contact_phone TEXT DEFAULT ''
                );
            """)
            existing_cols = [c[1] for c in cursor.execute("PRAGMA table_info(students);").fetchall()]
            new_target_cols = [c[1] for c in cursor.execute("PRAGMA table_info(students_new);").fetchall()]
            common_cols = [c for c in existing_cols if c in new_target_cols]
            common_str = ", ".join(common_cols)
            cursor.execute(f"INSERT INTO students_new ({common_str}) SELECT {common_str} FROM students;")
            cursor.execute("DROP TABLE students;")
            cursor.execute("ALTER TABLE students_new RENAME TO students;")
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_students_student_id ON students(student_id);")
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_students_email ON students(email);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_name ON students(first_name, last_name);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_user_id ON students(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_status ON students(status);")
            cursor.execute("PRAGMA foreign_keys = ON;\n\n            ")# Create staff_profiles table to persist complete employment and personal details

            cursor.execute("""

                CREATE TABLE IF NOT EXISTS staff_profiles (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,

                    employee_id TEXT UNIQUE,

                    category TEXT NOT NULL DEFAULT 'staff',

                    designation TEXT DEFAULT '',

                    department TEXT DEFAULT '',

                    specialization TEXT DEFAULT '',

                    employment_type TEXT DEFAULT 'Full-Time',

                    date_of_joining TEXT NULL,

                    assigned_location TEXT DEFAULT '',

                    permanent_address TEXT DEFAULT '',

                    current_address TEXT DEFAULT '',

                    city TEXT DEFAULT '',

                    state TEXT DEFAULT '',

                    postal_code TEXT DEFAULT '',
                    country TEXT DEFAULT 'India',

                    emergency_contact_name TEXT DEFAULT '',

                    emergency_contact_phone TEXT DEFAULT '',

                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

                );

            """)

            staff_cols = [c[1] for c in cursor.execute("PRAGMA table_info(staff_profiles);").fetchall()]
            if "country" not in staff_cols:
                cursor.execute("ALTER TABLE staff_profiles ADD COLUMN country TEXT DEFAULT 'India';")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_profiles_user ON staff_profiles(user_id);")

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_profiles_emp ON staff_profiles(employee_id);")



            # Validate zero foreign key violations

            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()

            if violations:

                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]

                err_msg = f"Migration 017 foreign key validation failed with {len(violations)} unresolved violations: {violation_summary}"

                logger.error(err_msg)

                raise RuntimeError(err_msg)



            record_migration(conn, "017_second_pass_remediation_and_profile_tables", "Second-Pass Remediation, Safe Visitor History Repair & Staff Profiles", commit=False)




            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()




            if violations:




                raise RuntimeError(f"Foreign key validation failed for migration 017_second_pass_remediation_and_profile_tables: {violations}")




            conn.commit()

            applied_now.append("017_second_pass_remediation_and_profile_tables")

            logger.info("Migration 017_second_pass_remediation_and_profile_tables applied successfully.")





        
        # 18. Migration 018: Multi-Ward Parent Relationship and Multi-Party Approvals
        if "018_multi_ward_parent_relationship_and_approvals" not in applied:
            begin_migration_transaction(conn)
            logger.info("Applying Migration 018_multi_ward_parent_relationship_and_approvals...")
            cursor = conn.cursor()

            # Create registration_request_wards table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS registration_request_wards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    registration_request_id INTEGER NOT NULL REFERENCES registration_requests(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    relationship TEXT NOT NULL DEFAULT 'Parent',
                    student_approval_status TEXT NOT NULL DEFAULT 'Pending' CHECK(student_approval_status IN ('Pending', 'Approved', 'Rejected')),
                    student_approved_by INTEGER NULL REFERENCES users(id),
                    student_approved_at TIMESTAMP NULL,
                    administrative_approval_status TEXT NOT NULL DEFAULT 'Pending' CHECK(administrative_approval_status IN ('Pending', 'Approved', 'Rejected')),
                    administrative_approved_by INTEGER NULL REFERENCES users(id),
                    administrative_approved_at TIMESTAMP NULL,
                    rejection_reason TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # Create parent_student_links table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS parent_student_links (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    parent_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    guardian_id INTEGER NULL REFERENCES guardians(id) ON DELETE SET NULL,
                    relationship TEXT NOT NULL DEFAULT 'Parent',
                    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    approved_by INTEGER NULL REFERENCES users(id),
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive', 'Revoked')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(parent_user_id, student_id)
                );
            """)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_req_wards_req_id ON registration_request_wards(registration_request_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_req_wards_student_id ON registration_request_wards(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_parent_student_links_parent ON parent_student_links(parent_user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_parent_student_links_student ON parent_student_links(student_id);")

            # Backfill existing approved registration requests into registration_request_wards
            cursor.execute("""
                SELECT id, linked_student_id, relationship, student_approval_status,
                       student_approved_by, student_approved_at, admin_warden_approval_status,
                       admin_warden_approved_by, admin_warden_approved_at, rejection_reason, created_at
                FROM registration_requests
                WHERE requested_role = 'parent_guardian' AND linked_student_id IS NOT NULL;
            """)
            existing_reqs = cursor.fetchall()
            for r in existing_reqs:
                req_id_val = r[0]
                st_id_val = r[1]
                cursor.execute("SELECT id FROM students WHERE id = ?;", (st_id_val,))
                if cursor.fetchone():
                    cursor.execute("""
                        SELECT id FROM registration_request_wards
                        WHERE registration_request_id = ? AND student_id = ?;
                    """, (req_id_val, st_id_val))
                    if not cursor.fetchone():
                        cursor.execute("""
                            INSERT INTO registration_request_wards (
                                registration_request_id, student_id, relationship,
                                student_approval_status, student_approved_by, student_approved_at,
                                administrative_approval_status, administrative_approved_by, administrative_approved_at,
                                rejection_reason, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
                        """, (
                            req_id_val, st_id_val, r[2] or 'Parent',
                            r[3] or 'Pending', r[4], r[5],
                            r[6] or 'Pending', r[7], r[8],
                            r[9], r[10] or datetime.now().isoformat()
                        ))

            # Backfill existing active parent users into parent_student_links
            cursor.execute("""
                SELECT u.id, u.linked_student_id, u.first_name, u.last_name, u.phone, u.email
                FROM users u
                JOIN user_roles ur ON u.id = ur.user_id
                JOIN roles r ON ur.role_id = r.id
                WHERE r.name = 'parent_guardian' AND u.linked_student_id IS NOT NULL AND u.is_active = 1;
            """)
            existing_parents = cursor.fetchall()
            for p in existing_parents:
                p_uid = p[0]
                p_sid = p[1]
                cursor.execute("SELECT id FROM students WHERE id = ?;", (p_sid,))
                if cursor.fetchone():
                    cursor.execute("""
                        SELECT id FROM parent_student_links
                        WHERE parent_user_id = ? AND student_id = ?;
                    """, (p_uid, p_sid))
                    if not cursor.fetchone():
                        cursor.execute("SELECT id FROM guardians WHERE (phone = ? AND ? != '') OR (LOWER(email) = ? AND ? != '') LIMIT 1;",
                                       (p[4] or '', p[4] or '', (p[5] or '').lower(), (p[5] or '').lower()))
                        g_row = cursor.fetchone()
                        g_id = g_row[0] if g_row else None
                        cursor.execute("""
                            INSERT INTO parent_student_links (
                                parent_user_id, student_id, guardian_id, relationship, status
                            ) VALUES (?, ?, ?, 'Parent', 'Active');
                        """, (p_uid, p_sid, g_id))

            # Validate zero foreign key violations
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 018 foreign key validation failed with {len(violations)} unresolved violations: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "018_multi_ward_parent_relationship_and_approvals", "Multi-Ward Parent Relationship and Multi-Party Approvals", commit=False)


            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()


            if violations:


                raise RuntimeError(f"Foreign key validation failed for migration 018_multi_ward_parent_relationship_and_approvals: {violations}")


            conn.commit()
            applied_now.append("018_multi_ward_parent_relationship_and_approvals")
            logger.info("Migration 018_multi_ward_parent_relationship_and_approvals applied successfully.")


        # Migration 019: Notification Deliveries Tracking, Multi-Worker Leases, and Push Subscriptions
        if "019_notification_deliveries_and_leases" not in applied:
            logger.info("Applying Migration 019_notification_deliveries_and_leases...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Create notification_deliveries table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notification_deliveries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    notification_id INTEGER,
                    user_id INTEGER NOT NULL,
                    channel TEXT NOT NULL CHECK(channel IN ('in_app', 'email', 'browser_push', 'sms')),
                    provider TEXT NOT NULL,
                    delivery_status TEXT NOT NULL CHECK(delivery_status IN ('Sent', 'Failed', 'Disabled', 'Unconfigured_Channel', 'Pending')),
                    attempt_count INTEGER DEFAULT 1,
                    error_code TEXT DEFAULT '',
                    safe_error_message TEXT DEFAULT '',
                    provider_message_id TEXT DEFAULT '',
                    attempted_at TEXT NOT NULL,
                    completed_at TEXT,
                    FOREIGN KEY (notification_id) REFERENCES notifications(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notif_deliv_nid ON notification_deliveries(notification_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notif_deliv_uid ON notification_deliveries(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notif_deliv_status ON notification_deliveries(delivery_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_notif_deliv_channel ON notification_deliveries(channel);")

            # 2. Create background_job_leases table for multi-worker coordination
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS background_job_leases (
                    job_name TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    acquired_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    heartbeat_at TEXT NOT NULL,
                    last_completed_at TEXT
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_bg_leases_expires ON background_job_leases(expires_at);")

            # 3. Create web_push_subscriptions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS web_push_subscriptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    endpoint TEXT NOT NULL UNIQUE,
                    p256dh_key TEXT NOT NULL,
                    auth_key TEXT NOT NULL,
                    user_agent TEXT DEFAULT '',
                    is_active INTEGER DEFAULT 1 CHECK(is_active IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_sub_user ON web_push_subscriptions(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_sub_active ON web_push_subscriptions(is_active);")

            # 4. Reconcile and backfill active parent-student links for legacy approved parents
            cursor.execute("""
                SELECT u.id, u.linked_student_id, g.id
                FROM users u
                JOIN user_roles ur ON u.id = ur.user_id
                JOIN roles r ON ur.role_id = r.id
                LEFT JOIN guardians g ON (LOWER(g.email) = LOWER(u.email) AND u.email != '') OR (g.phone = u.phone AND u.phone != '')
                WHERE r.name = 'parent' AND u.is_active = 1 AND u.linked_student_id IS NOT NULL;
            """)
            legacy_parents = cursor.fetchall()
            for p_uid, p_sid, g_id in legacy_parents:
                cursor.execute("""
                    INSERT INTO parent_student_links (parent_user_id, student_id, guardian_id, relationship, status)
                    VALUES (?, ?, ?, 'Parent', 'Active')
                    ON CONFLICT(parent_user_id, student_id) DO UPDATE SET status = 'Active', updated_at = CURRENT_TIMESTAMP;
                """, (p_uid, p_sid, g_id))

            # 5. Validate zero foreign key violations
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 019 foreign key validation failed with {len(violations)} unresolved violations: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "019_notification_deliveries_and_leases", "Notification Deliveries Tracking, Multi-Worker Leases, and Push Subscriptions", commit=False)
            conn.commit()
            applied_now.append("019_notification_deliveries_and_leases")
            logger.info("Migration 019_notification_deliveries_and_leases applied successfully.")

        # Migration 020: Enterprise RBAC, 10 Core Administrative Stakeholders and Data Scoping
        if "020_enterprise_rbac_and_10_stakeholders" not in applied:
            logger.info("Applying Migration 020_enterprise_rbac_and_10_stakeholders...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Add metadata columns to roles table if missing
            cursor.execute("PRAGMA table_info(roles);")
            role_cols = {col[1] for col in cursor.fetchall()}
            if "code" not in role_cols:
                cursor.execute("ALTER TABLE roles ADD COLUMN code TEXT;")
            if "stakeholder_category" not in role_cols:
                cursor.execute("ALTER TABLE roles ADD COLUMN stakeholder_category TEXT DEFAULT 'Operational / Student Life';")
            if "is_system_role" not in role_cols:
                cursor.execute("ALTER TABLE roles ADD COLUMN is_system_role INTEGER DEFAULT 1;")

            # 2. Insert or update all 15 system roles with canonical codes and categories
            for r_name, r_desc in ROLES_LIST:
                meta = ROLE_METADATA.get(r_name, {})
                r_code = meta.get("code", r_name.upper())
                r_cat = meta.get("category", "Operational / Student Life")
                cursor.execute("""
                    INSERT INTO roles (name, code, description, stakeholder_category, is_system, is_system_role)
                    VALUES (?, ?, ?, ?, 1, 1)
                    ON CONFLICT(name) DO UPDATE SET
                        code = excluded.code,
                        description = excluded.description,
                        stakeholder_category = excluded.stakeholder_category,
                        is_system = 1,
                        is_system_role = 1,
                        updated_at = CURRENT_TIMESTAMP;
                """, (r_name, r_code, r_desc, r_cat))

            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_roles_code ON roles(code);")

            # 3. Create user_scope_assignments table for fine-grained multi-scope authorization
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_scope_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    scope_type TEXT NOT NULL CHECK(scope_type IN ('institution', 'campus', 'hostel', 'block', 'floor', 'department', 'record', 'gate', 'financial', 'global')),
                    scope_id TEXT NOT NULL,
                    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    UNIQUE(user_id, scope_type, scope_id)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_scope_user ON user_scope_assignments(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_scope_lookup ON user_scope_assignments(scope_type, scope_id);")

            # 4. Insert or update granular permissions
            for p_name, p_mod, p_desc in PERMISSIONS_LIST:
                cursor.execute("""
                    INSERT INTO permissions (name, module, description)
                    VALUES (?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        module = excluded.module,
                        description = excluded.description;
                """, (p_name, p_mod, p_desc))

            # 5. Populate role_permissions for all 15 roles
            cursor.execute("SELECT id, name FROM roles;")
            role_id_map = {r[1]: r[0] for r in cursor.fetchall()}
            cursor.execute("SELECT id, name FROM permissions;")
            perm_id_map = {p[1]: p[0] for p in cursor.fetchall()}

            for r_name, p_names in ROLE_PERMISSIONS_MAP.items():
                r_id = role_id_map.get(r_name)
                if not r_id:
                    continue
                for p_name in p_names:
                    p_id = perm_id_map.get(p_name)
                    if p_id:
                        cursor.execute("""
                            INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                            VALUES (?, ?);
                        """, (r_id, p_id))

            # 6. Seed demo accounts for the 3 new roles if running on an existing seeded database
            cursor.execute("SELECT id FROM users WHERE username = 'superadmin';")
            if cursor.fetchone():
                from backend.app.services.security import hash_password
                default_pw = "Password123!"
                hashed_pw = hash_password(default_pw)
                new_demo_users = [
                    ("clerk", "clerk@univ.edu", "Amit", "Patel", "9800000013", "hostel_clerk", 1, "STF-0013"),
                    ("secsupervisor", "secsupervisor@univ.edu", "Gurpreet", "Singh", "9800000014", "security_supervisor", 1, "STF-0014"),
                    ("itadmin", "itadmin@univ.edu", "Neha", "Verma", "9800000015", "it_admin", None, "STF-0015"),
                ]
                for uname, uemail, ufn, uln, uph, rname, l_hid, stf_id in new_demo_users:
                    cursor.execute("SELECT id FROM users WHERE username = ? OR email = ?;", (uname, uemail))
                    existing_u = cursor.fetchone()
                    if not existing_u:
                        cursor.execute("""
                            INSERT INTO users (username, email, password_hash, salt, first_name, last_name, phone, linked_hostel_id, staff_id, is_active)
                            VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, 1);
                        """, (uname, uemail, hashed_pw, ufn, uln, uph, l_hid, stf_id))
                        u_id = cursor.lastrowid
                        r_id = role_id_map.get(rname)
                        if r_id:
                            cursor.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?);", (u_id, r_id))
                        if l_hid:
                            cursor.execute("INSERT OR IGNORE INTO user_scope_assignments (user_id, scope_type, scope_id) VALUES (?, 'hostel', ?);", (u_id, str(l_hid)))

            # 7. Validate zero foreign key violations
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 020 foreign key validation failed with {len(violations)} unresolved violations: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "020_enterprise_rbac_and_10_stakeholders", "Enterprise RBAC, 10 Core Administrative Stakeholders and Data Scoping", commit=False)
            conn.commit()
            applied_now.append("020_enterprise_rbac_and_10_stakeholders")
            logger.info("Migration 020_enterprise_rbac_and_10_stakeholders applied successfully.")

        # Migration 021: Enterprise 28 Dashboard Groups, 17 Departments, Extended Stakeholder Role Templates & Audit History
        if "021_enterprise_28_dashboards_and_departments" not in applied:
            logger.info("Applying Migration 021_enterprise_28_dashboards_and_departments...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Create departments table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    head_user_id INTEGER NULL,
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (head_user_id) REFERENCES users(id) ON DELETE SET NULL
                );
            """)
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_departments_code ON departments(code);")

            # 2. Create dashboards table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dashboard_id TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    department_id INTEGER NOT NULL,
                    description TEXT,
                    route TEXT NOT NULL DEFAULT 'dashboard',
                    icon TEXT NOT NULL DEFAULT 'fa-chart-pie',
                    layout_type TEXT NOT NULL DEFAULT 'standard',
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE CASCADE
                );
            """)
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_dashboards_id ON dashboards(dashboard_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dashboards_dept ON dashboards(department_id);")

            # 3. Create dashboard_roles table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dashboard_id TEXT NOT NULL,
                    role_id INTEGER NOT NULL,
                    is_default INTEGER NOT NULL DEFAULT 0 CHECK(is_default IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
                    UNIQUE(dashboard_id, role_id)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dash_roles_lookup ON dashboard_roles(dashboard_id, role_id);")

            # 4. Create user_departments table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    department_id INTEGER NOT NULL,
                    role_in_department TEXT,
                    is_primary INTEGER NOT NULL DEFAULT 1 CHECK(is_primary IN (0, 1)),
                    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE CASCADE,
                    UNIQUE(user_id, department_id)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_depts_user ON user_departments(user_id);")

            # 5. Create role_change_history & permission_change_history tables
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS role_change_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    changed_by_user_id INTEGER,
                    old_role TEXT,
                    new_role TEXT,
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS permission_change_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_id INTEGER NOT NULL,
                    permission_id INTEGER NOT NULL,
                    action TEXT NOT NULL CHECK(action IN ('assigned', 'revoked')),
                    changed_by_user_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
                    FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
                );
            """)

            # 6. Ensure department_code column on roles table
            cursor.execute("PRAGMA table_info(roles);")
            role_cols = {col[1] for col in cursor.fetchall()}
            if "department_code" not in role_cols:
                cursor.execute("ALTER TABLE roles ADD COLUMN department_code TEXT;")

            # 7. Seed all 17 departments
            for d_code, d_name, d_desc in DEPARTMENTS_LIST:
                cursor.execute("""
                    INSERT INTO departments (code, name, description, is_active)
                    VALUES (?, ?, ?, 1)
                    ON CONFLICT(code) DO UPDATE SET
                        name = excluded.name,
                        description = excluded.description;
                """, (d_code, d_name, d_desc))

            cursor.execute("SELECT id, code FROM departments;")
            dept_id_map = {row[1]: row[0] for row in cursor.fetchall()}

            # 8. Seed all 28 dashboards
            for dash in DASHBOARDS_LIST:
                dept_id = dept_id_map.get(dash["department_code"])
                if dept_id:
                    cursor.execute("""
                        INSERT INTO dashboards (dashboard_id, title, department_id, description, route, icon, is_active)
                        VALUES (?, ?, ?, ?, ?, ?, 1)
                        ON CONFLICT(dashboard_id) DO UPDATE SET
                            title = excluded.title,
                            department_id = excluded.department_id,
                            description = excluded.description,
                            route = excluded.route,
                            icon = excluded.icon;
                    """, (dash["dashboard_id"], dash["title"], dept_id, dash["description"], dash["route"], dash["icon"]))

            # 9. Insert/update all roles (32 roles total)
            for r_name, r_desc in ROLES_LIST:
                meta = ROLE_METADATA.get(r_name, {})
                r_code = meta.get("code", r_name.upper())
                r_cat = meta.get("category", "Operational / Student Life")
                r_dept = meta.get("department_code", "EXEC_ADMIN")
                cursor.execute("""
                    INSERT INTO roles (name, code, description, stakeholder_category, department_code, is_system, is_system_role)
                    VALUES (?, ?, ?, ?, ?, 1, 1)
                    ON CONFLICT(name) DO UPDATE SET
                        code = excluded.code,
                        description = excluded.description,
                        stakeholder_category = excluded.stakeholder_category,
                        department_code = excluded.department_code,
                        is_system = 1,
                        is_system_role = 1,
                        updated_at = CURRENT_TIMESTAMP;
                """, (r_name, r_code, r_desc, r_cat, r_dept))

            cursor.execute("SELECT id, name FROM roles;")
            role_id_map = {r[1]: r[0] for r in cursor.fetchall()}

            # 10. Seed/update all permissions
            for p_name, p_mod, p_desc in PERMISSIONS_LIST:
                cursor.execute("""
                    INSERT INTO permissions (name, module, description)
                    VALUES (?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        module = excluded.module,
                        description = excluded.description;
                """, (p_name, p_mod, p_desc))

            cursor.execute("SELECT id, name FROM permissions;")
            perm_id_map = {p[1]: p[0] for p in cursor.fetchall()}

            # 11. Populate role_permissions for all roles
            for r_name, p_names in ROLE_PERMISSIONS_MAP.items():
                r_id = role_id_map.get(r_name)
                if not r_id:
                    continue
                for p_name in p_names:
                    p_id = perm_id_map.get(p_name)
                    if p_id:
                        cursor.execute("""
                            INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                            VALUES (?, ?);
                        """, (r_id, p_id))

            # 12. Populate dashboard_roles mappings
            for dash in DASHBOARDS_LIST:
                d_id = dash["dashboard_id"]
                default_role = dash.get("default_role")
                for r_name in dash.get("roles", []):
                    r_id = role_id_map.get(r_name)
                    if r_id:
                        is_def = 1 if r_name == default_role else 0
                        cursor.execute("""
                            INSERT INTO dashboard_roles (dashboard_id, role_id, is_default)
                            VALUES (?, ?, ?)
                            ON CONFLICT(dashboard_id, role_id) DO UPDATE SET
                                is_default = excluded.is_default;
                        """, (d_id, r_id, is_def))

            # 13. Map existing users into user_departments based on primary role
            cursor.execute("""
                SELECT u.id, r.department_code
                FROM users u
                JOIN user_roles ur ON u.id = ur.user_id
                JOIN roles r ON ur.role_id = r.id
                WHERE r.department_code IS NOT NULL;
            """)
            user_role_rows = cursor.fetchall()
            for u_id, d_code in user_role_rows:
                d_id = dept_id_map.get(d_code)
                if d_id:
                    cursor.execute("""
                        INSERT OR IGNORE INTO user_departments (user_id, department_id, is_primary)
                        VALUES (?, ?, 1);
                    """, (u_id, d_id))

            # 14. Validate foreign key integrity
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 021 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "021_enterprise_28_dashboards_and_departments", "Enterprise 28 Dashboard Groups, 17 Departments, Extended Stakeholders & Audit", commit=False)
            conn.commit()
            applied_now.append("021_enterprise_28_dashboards_and_departments")
            logger.info("Migration 021_enterprise_28_dashboards_and_departments applied successfully.")

        # Migration 022: SA-02 Complete Institution, Campus, Hostel, Building, Block, Floor, Room and Bed Management
        if "022_sa02_institution_campus_hostel_management" not in applied:
            logger.info("Applying Migration 022_sa02_institution_campus_hostel_management...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Create institutions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS institutions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    code TEXT NOT NULL UNIQUE,
                    legal_name TEXT,
                    established_year INTEGER,
                    affiliation TEXT,
                    website TEXT,
                    contact_email TEXT,
                    contact_phone TEXT,
                    address TEXT,
                    city TEXT,
                    state TEXT,
                    country TEXT DEFAULT 'India',
                    postal_code TEXT,
                    logo_url TEXT,
                    timezone TEXT DEFAULT 'Asia/Kolkata',
                    academic_year_start TEXT DEFAULT '07-01',
                    academic_year_end TEXT DEFAULT '06-30',
                    currency TEXT DEFAULT 'INR',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 2. Create campuses table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS campuses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    institution_id INTEGER NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    code TEXT NOT NULL UNIQUE,
                    address TEXT NOT NULL,
                    city TEXT,
                    state TEXT,
                    country TEXT DEFAULT 'India',
                    postal_code TEXT,
                    contact_person TEXT,
                    contact_email TEXT,
                    contact_phone TEXT,
                    admin_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    emergency_contact TEXT,
                    operating_status TEXT DEFAULT 'Active' CHECK(operating_status IN ('Active', 'Inactive', 'Under_Maintenance')),
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 3. Create blocks table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS blocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    building_id INTEGER NOT NULL REFERENCES buildings(id) ON DELETE CASCADE,
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    code TEXT NOT NULL,
                    description TEXT,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(building_id, code)
                );
            """)

            # 4. Alter hostels table
            hostel_cols = [c[1] for c in cursor.execute("PRAGMA table_info(hostels);").fetchall()]
            if "institution_id" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN institution_id INTEGER REFERENCES institutions(id) ON DELETE CASCADE;")
            if "campus_id" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN campus_id INTEGER REFERENCES campuses(id) ON DELETE CASCADE;")
            if "category" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN category TEXT DEFAULT 'General';")
            if "assistant_warden_id" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN assistant_warden_id INTEGER REFERENCES users(id) ON DELETE SET NULL;")
            if "supervisor_id" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN supervisor_id INTEGER REFERENCES users(id) ON DELETE SET NULL;")
            if "curfew_time" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN curfew_time TEXT DEFAULT '22:00';")
            if "visitor_hours" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN visitor_hours TEXT DEFAULT '16:00 - 19:00';")
            if "mess_type" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN mess_type TEXT DEFAULT 'Veg and Non-Veg';")
            if "amenities" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN amenities TEXT DEFAULT '[]';")
            if "rules_policies" not in hostel_cols:
                cursor.execute("ALTER TABLE hostels ADD COLUMN rules_policies TEXT DEFAULT '';")

            # 5. Alter buildings table
            bld_cols = [c[1] for c in cursor.execute("PRAGMA table_info(buildings);").fetchall()]
            if "campus_id" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN campus_id INTEGER REFERENCES campuses(id) ON DELETE CASCADE;")
            if "construction_year" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN construction_year INTEGER;")
            if "condition_rating" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN condition_rating TEXT DEFAULT 'Good';")
            if "fire_safety_cert_date" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN fire_safety_cert_date TEXT;")
            if "emergency_exits_count" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN emergency_exits_count INTEGER DEFAULT 2;")
            if "elevators_count" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN elevators_count INTEGER DEFAULT 0;")
            if "latitude" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN latitude REAL;")
            if "longitude" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN longitude REAL;")
            if "updated_at" not in bld_cols:
                cursor.execute("ALTER TABLE buildings ADD COLUMN updated_at TIMESTAMP;")
                cursor.execute("UPDATE buildings SET updated_at = CURRENT_TIMESTAMP WHERE updated_at IS NULL;")

            # 6. Alter floors table
            flr_cols = [c[1] for c in cursor.execute("PRAGMA table_info(floors);").fetchall()]
            if "block_id" not in flr_cols:
                cursor.execute("ALTER TABLE floors ADD COLUMN block_id INTEGER REFERENCES blocks(id) ON DELETE SET NULL;")
            if "is_active" not in flr_cols:
                cursor.execute("ALTER TABLE floors ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;")
            if "updated_at" not in flr_cols:
                cursor.execute("ALTER TABLE floors ADD COLUMN updated_at TIMESTAMP;")
                cursor.execute("UPDATE floors SET updated_at = CURRENT_TIMESTAMP WHERE updated_at IS NULL;")

            # 7. Alter rooms table
            rm_cols = [c[1] for c in cursor.execute("PRAGMA table_info(rooms);").fetchall()]
            if "maintenance_status" not in rm_cols:
                cursor.execute("ALTER TABLE rooms ADD COLUMN maintenance_status TEXT NOT NULL DEFAULT 'Operational';")
            if "condition_rating" not in rm_cols:
                cursor.execute("ALTER TABLE rooms ADD COLUMN condition_rating TEXT DEFAULT 'Good';")
            if "amenities" not in rm_cols:
                cursor.execute("ALTER TABLE rooms ADD COLUMN amenities TEXT DEFAULT '[]';")
            if "is_ac" not in rm_cols:
                cursor.execute("ALTER TABLE rooms ADD COLUMN is_ac INTEGER NOT NULL DEFAULT 0;")
            if "attached_washroom" not in rm_cols:
                cursor.execute("ALTER TABLE rooms ADD COLUMN attached_washroom INTEGER NOT NULL DEFAULT 0;")

            # 8. Alter beds table
            bd_cols = [c[1] for c in cursor.execute("PRAGMA table_info(beds);").fetchall()]
            if "is_active" not in bd_cols:
                cursor.execute("ALTER TABLE beds ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;")
            if "maintenance_status" not in bd_cols:
                cursor.execute("ALTER TABLE beds ADD COLUMN maintenance_status TEXT NOT NULL DEFAULT 'Operational';")
            if "monthly_rate" not in bd_cols:
                cursor.execute("ALTER TABLE beds ADD COLUMN monthly_rate REAL DEFAULT 0.0;")

            # 9. Seed default institution
            cursor.execute("""
                INSERT OR IGNORE INTO institutions (id, name, code, legal_name, established_year, affiliation, website, contact_email, contact_phone, address, city, state, country, postal_code, timezone, currency, is_active)
                VALUES (1, 'University Campus of Excellence', 'UCE-01', 'University Campus of Excellence Trust', 1985, 'State Technical University', 'https://uce.edu.in', 'admin@uce.edu.in', '+91-11-23456789', 'Institutional Area, Knowledge Park', 'New Delhi', 'Delhi', 'India', '110001', 'Asia/Kolkata', 'INR', 1);
            """)

            # 10. Seed default campuses
            default_campuses = [
                (1, 1, 'North Campus', 'NC-01', 'North Campus, Tech Avenue', 'New Delhi', 'Delhi', 'Dr. Ramesh Sharma', 'north.admin@uce.edu.in', '+91-11-23456701', 'Active'),
                (2, 1, 'South Campus', 'SC-01', 'South Campus, Green Way', 'New Delhi', 'Delhi', 'Dr. Sunita Rao', 'south.admin@uce.edu.in', '+91-11-23456702', 'Active'),
                (3, 1, 'East Campus', 'EC-01', 'East Campus, Innovation Hub', 'New Delhi', 'Delhi', 'Dr. Anil Mehta', 'east.admin@uce.edu.in', '+91-11-23456703', 'Active'),
                (4, 1, 'Main Campus', 'MC-01', 'Main Campus Enclave', 'New Delhi', 'Delhi', 'Dr. K. S. Verma', 'main.admin@uce.edu.in', '+91-11-23456704', 'Active'),
            ]
            for c_id, inst_id, c_name, c_code, c_addr, c_city, c_state, c_contact, c_email, c_phone, c_status in default_campuses:
                cursor.execute("""
                    INSERT OR IGNORE INTO campuses (id, institution_id, name, code, address, city, state, contact_person, contact_email, contact_phone, operating_status, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
                """, (c_id, inst_id, c_name, c_code, c_addr, c_city, c_state, c_contact, c_email, c_phone, c_status))

            # 11. Backfill hostels campus_id and institution_id
            cursor.execute("UPDATE hostels SET institution_id = 1 WHERE institution_id IS NULL;")
            cursor.execute("UPDATE hostels SET campus_id = 1 WHERE campus_id IS NULL AND (address LIKE '%North%' OR name LIKE '%North%');")
            cursor.execute("UPDATE hostels SET campus_id = 2 WHERE campus_id IS NULL AND (address LIKE '%South%' OR name LIKE '%South%');")
            cursor.execute("UPDATE hostels SET campus_id = 3 WHERE campus_id IS NULL AND (address LIKE '%East%' OR name LIKE '%East%');")
            cursor.execute("UPDATE hostels SET campus_id = 4 WHERE campus_id IS NULL;")

            # 12. Backfill buildings campus_id
            cursor.execute("""
                UPDATE buildings
                SET campus_id = (SELECT h.campus_id FROM hostels h WHERE h.id = buildings.hostel_id)
                WHERE campus_id IS NULL;
            """)
            cursor.execute("UPDATE buildings SET campus_id = 1 WHERE campus_id IS NULL;")

            # 13. Seed default blocks for existing buildings and map floors
            buildings_rows = cursor.execute("SELECT id, hostel_id, name, code FROM buildings;").fetchall()
            for b_id, h_id, b_name, b_code in buildings_rows:
                cursor.execute("""
                    INSERT OR IGNORE INTO blocks (building_id, hostel_id, name, code, description, is_active)
                    VALUES (?, ?, ?, ?, ?, 1);
                """, (b_id, h_id, f"{b_name} - Main Wing", "BLK-MAIN", "Primary residential wing"))

            cursor.execute("""
                UPDATE floors
                SET block_id = (SELECT b.id FROM blocks b WHERE b.building_id = floors.building_id LIMIT 1)
                WHERE block_id IS NULL;
            """)

            # 14. Seed B-Tree indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_campuses_institution ON campuses(institution_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_campuses_code ON campuses(code);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_hostels_campus ON hostels(campus_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_hostels_institution ON hostels(institution_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_buildings_campus ON buildings(campus_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_blocks_building ON blocks(building_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_blocks_hostel ON blocks(hostel_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_floors_block ON floors(block_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_rooms_floor ON rooms(floor_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_rooms_maintenance ON rooms(maintenance_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_beds_room ON beds(room_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_beds_status_active ON beds(status, is_active);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_beds_maintenance ON beds(maintenance_status);")

            # 15. Synchronize permissions & role_permissions
            cursor.execute("SELECT id, name FROM roles;")
            role_id_map = {r[1]: r[0] for r in cursor.fetchall()}

            for p_name, p_mod, p_desc in PERMISSIONS_LIST:
                cursor.execute("""
                    INSERT INTO permissions (name, module, description)
                    VALUES (?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        module = excluded.module,
                        description = excluded.description;
                """, (p_name, p_mod, p_desc))

            cursor.execute("SELECT id, name FROM permissions;")
            perm_id_map = {p[1]: p[0] for p in cursor.fetchall()}

            for r_name, p_names in ROLE_PERMISSIONS_MAP.items():
                r_id = role_id_map.get(r_name)
                if not r_id:
                    continue
                for p_name in p_names:
                    p_id = perm_id_map.get(p_name)
                    if p_id:
                        cursor.execute("""
                            INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                            VALUES (?, ?);
                        """, (r_id, p_id))

            # 16. Create backup metadata telemetry table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS backup_metadata (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL UNIQUE,
                    file_path TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    checksum_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Completed',
                    initiated_by TEXT NOT NULL DEFAULT 'system',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 17. Validate foreign key integrity
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 022 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "022_sa02_institution_campus_hostel_management", "SA-02 Complete Institution, Campus, Hostel, Building, Block, Floor, Room and Bed Management", commit=False)
            conn.commit()
            applied_now.append("022_sa02_institution_campus_hostel_management")
            logger.info("Migration 022_sa02_institution_campus_hostel_management applied successfully.")

        # Migration 023: SA-03 & SA-04 Department Management & Operations
        if "023_sa03_sa04_department_management_and_operations" not in applied:
            logger.info("Applying Migration 023_sa03_sa04_department_management_and_operations...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Extend departments table with missing SA-03 metadata columns
            cursor.execute("PRAGMA table_info(departments);")
            existing_dept_cols = {col[1] for col in cursor.fetchall()}

            dept_cols_to_add = [
                ("category", "TEXT DEFAULT 'Administration'"),
                ("parent_department_id", "INTEGER REFERENCES departments(id) ON DELETE SET NULL"),
                ("institution_id", "INTEGER REFERENCES institutions(id)"),
                ("campus_id", "INTEGER REFERENCES campuses(id) ON DELETE SET NULL"),
                ("deputy_head_user_id", "INTEGER REFERENCES users(id) ON DELETE SET NULL"),
                ("admin_user_id", "INTEGER REFERENCES users(id) ON DELETE SET NULL"),
                ("contact_email", "TEXT DEFAULT ''"),
                ("contact_phone", "TEXT DEFAULT ''"),
                ("physical_location", "TEXT DEFAULT ''"),
                ("operating_hours", "TEXT DEFAULT '09:00 - 17:00'"),
                ("budget_code", "TEXT DEFAULT ''"),
                ("status", "TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive', 'Suspended', 'Under_Review', 'Archived'))")
            ]

            for col_name, col_type in dept_cols_to_add:
                if col_name not in existing_dept_cols:
                    cursor.execute(f"ALTER TABLE departments ADD COLUMN {col_name} {col_type};")

            cursor.execute("UPDATE departments SET institution_id = 1 WHERE institution_id IS NULL;")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_parent ON departments(parent_department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_campus ON departments(campus_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_status ON departments(status);")

            # 2. department_leadership_history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_leadership_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    role_type TEXT NOT NULL CHECK(role_type IN ('Head', 'Deputy', 'Admin', 'Acting')),
                    appointment_status TEXT NOT NULL DEFAULT 'Active' CHECK(appointment_status IN ('Active', 'Expired', 'Revoked', 'Pending_Approval')),
                    start_date TEXT NOT NULL,
                    end_date TEXT,
                    notes TEXT,
                    appointed_by_user_id INTEGER REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_lead_dept ON department_leadership_history(department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_lead_user ON department_leadership_history(user_id);")

            # 3. department_employee_assignments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_employee_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    designation TEXT DEFAULT 'Staff',
                    assignment_type TEXT NOT NULL DEFAULT 'Primary' CHECK(assignment_type IN ('Primary', 'Secondary', 'Temporary')),
                    reporting_manager_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    joining_date TEXT,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Transferred', 'Inactive', 'On_Leave')),
                    transfer_reason TEXT,
                    assigned_by_user_id INTEGER REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_emp_user ON department_employee_assignments(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_emp_dept ON department_employee_assignments(department_id);")

            # 4. department_responsibilities
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_responsibilities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    code TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    category TEXT DEFAULT 'Operations',
                    primary_owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    secondary_owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approval_required INTEGER NOT NULL DEFAULT 0 CHECK(approval_required IN (0, 1)),
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Under_Review', 'Deprecated')),
                    review_date TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(department_id, code)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_resp_dept ON department_responsibilities(department_id);")

            # 5. department_tasks (SA-04)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_number TEXT UNIQUE NOT NULL,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    description TEXT,
                    category TEXT DEFAULT 'General',
                    priority TEXT NOT NULL DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High', 'Urgent')),
                    status TEXT NOT NULL DEFAULT 'Pending_Assignment' CHECK(status IN ('Draft', 'Pending_Assignment', 'Assigned', 'Accepted', 'In_Progress', 'On_Hold', 'Under_Review', 'Completed', 'Rejected', 'Cancelled', 'Overdue')),
                    assigned_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    assigned_team TEXT,
                    created_by_user_id INTEGER NOT NULL REFERENCES users(id),
                    reviewer_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    start_date TEXT,
                    due_date TEXT,
                    completed_at TIMESTAMP,
                    estimated_hours REAL DEFAULT 0.0,
                    actual_hours REAL DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_tasks_dept ON department_tasks(department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_tasks_assignee ON department_tasks(assigned_user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_tasks_status ON department_tasks(status);")

            # 6. department_task_comments (SA-04)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_task_comments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL REFERENCES department_tasks(id) ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    comment_text TEXT NOT NULL,
                    is_internal INTEGER NOT NULL DEFAULT 0 CHECK(is_internal IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_tcomments_task ON department_task_comments(task_id);")

            # 7. department_requests (SA-04 Cross-Department Service Desk)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_number TEXT UNIQUE NOT NULL,
                    requesting_department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    receiving_department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    category TEXT NOT NULL DEFAULT 'General',
                    priority TEXT NOT NULL DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High', 'Urgent')),
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Submitted' CHECK(status IN ('Submitted', 'Acknowledged', 'Assigned', 'In_Progress', 'Waiting_For_Info', 'Escalated', 'Resolved', 'Verified', 'Closed', 'Rejected')),
                    requested_by_user_id INTEGER NOT NULL REFERENCES users(id),
                    assigned_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    due_date TEXT,
                    resolved_at TIMESTAMP,
                    resolution_notes TEXT,
                    sla_hours INTEGER DEFAULT 48,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_req_recv ON department_requests(receiving_department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_req_req ON department_requests(requesting_department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_req_status ON department_requests(status);")

            # 8. department_approvals (SA-04 Workflow & Approval Engine)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_approvals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    approval_number TEXT UNIQUE NOT NULL,
                    workflow_type TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    step_number INTEGER NOT NULL DEFAULT 1,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected', 'Returned')),
                    requested_by_user_id INTEGER NOT NULL REFERENCES users(id),
                    approver_user_id INTEGER REFERENCES users(id),
                    comments TEXT,
                    decision_at TIMESTAMP,
                    deadline TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_appr_dept ON department_approvals(department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_appr_approver ON department_approvals(approver_user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_appr_status ON department_approvals(status);")

            # 9. department_announcements (SA-04 Communications)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_announcements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'Normal' CHECK(priority IN ('Normal', 'Important', 'Urgent')),
                    target_scope TEXT NOT NULL DEFAULT 'Department' CHECK(target_scope IN ('Department', 'Cross_Department', 'Institution')),
                    expires_at TEXT,
                    created_by_user_id INTEGER NOT NULL REFERENCES users(id),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_ann_dept ON department_announcements(department_id);")

            # 10. department_resources (SA-04 Resource Management)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_resources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    resource_name TEXT NOT NULL,
                    resource_type TEXT NOT NULL,
                    asset_tag TEXT UNIQUE,
                    serial_number TEXT,
                    assigned_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    condition_status TEXT NOT NULL DEFAULT 'Good' CHECK(condition_status IN ('New', 'Good', 'Fair', 'Needs_Repair', 'Damaged', 'Disposed')),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    allocated_at TIMESTAMP,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_res_dept ON department_resources(department_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_res_user ON department_resources(assigned_user_id);")

            # 11. department_meetings (SA-04 Meetings & Scheduling)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_meetings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    agenda TEXT,
                    scheduled_at TIMESTAMP NOT NULL,
                    duration_minutes INTEGER DEFAULT 60,
                    location TEXT DEFAULT 'Conference Room',
                    meeting_link TEXT,
                    organizer_user_id INTEGER NOT NULL REFERENCES users(id),
                    minutes_of_meeting TEXT,
                    status TEXT NOT NULL DEFAULT 'Scheduled' CHECK(status IN ('Scheduled', 'In_Progress', 'Completed', 'Cancelled', 'Postponed')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_mtg_dept ON department_meetings(department_id);")

            # 12. department_documents (SA-04 Documents & Records)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    document_type TEXT NOT NULL DEFAULT 'SOP' CHECK(document_type IN ('Policy', 'SOP', 'Minutes', 'Report', 'Notice', 'Manual')),
                    file_path TEXT NOT NULL,
                    version TEXT DEFAULT '1.0',
                    uploaded_by_user_id INTEGER NOT NULL REFERENCES users(id),
                    is_public_to_department INTEGER NOT NULL DEFAULT 1 CHECK(is_public_to_department IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_docs_dept ON department_documents(department_id);")

            # 13. department_sla_policies (SA-04 SLA & Escalations)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS department_sla_policies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE CASCADE,
                    priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High', 'Urgent')),
                    response_time_hours INTEGER NOT NULL DEFAULT 4,
                    resolution_time_hours INTEGER NOT NULL DEFAULT 48,
                    escalation_contact_user_id INTEGER REFERENCES users(id),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(department_id, priority)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dept_sla_dept ON department_sla_policies(department_id);")

            # 14. Seed Default Category Mapping for the 17 Canonical Departments if needed
            cursor.execute("""
                UPDATE departments SET category = 'Hostel Administration' WHERE code = 'HOSTEL_ADMIN';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Admissions' WHERE code = 'ADMISSIONS';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Finance and Accounts' WHERE code = 'FINANCE';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Quality Assurance' WHERE code = 'AUDIT_COMPLIANCE';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Security' WHERE code = 'SECURITY_SAFETY';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Mess and Food Services' WHERE code = 'MESS_FOOD';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Maintenance' WHERE code = 'MAINTENANCE';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Housekeeping' WHERE code = 'HOUSEKEEPING';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Laundry' WHERE code = 'LAUNDRY';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Medical and Health Services' WHERE code = 'MEDICAL_WELFARE';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'IT Administration' WHERE code = 'IT_SYSTEMS';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Inventory' WHERE code = 'INVENTORY_ASSET';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Procurement' WHERE code = 'PROCUREMENT_VENDOR';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Student Affairs' WHERE code = 'STUDENT_SERVICES';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Transport' WHERE code = 'TRANSPORT_RECREATION';
            """)
            cursor.execute("""
                UPDATE departments SET category = 'Grievance and Compliance' WHERE code = 'GRIEVANCE_PROTECTION';
            """)

            # Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 023 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "023_sa03_sa04_department_management_and_operations", "SA-03 & SA-04 Complete Department Management and Operations", commit=False)
            conn.commit()
            applied_now.append("023_sa03_sa04_department_management_and_operations")
            logger.info("Migration 023_sa03_sa04_department_management_and_operations applied successfully.")

        # Migration 024: M1.1 Complete RBAC, Identity & Permission Architecture
        if "024_m11_complete_rbac_and_identity" not in applied:
            logger.info("Applying Migration 024_m11_complete_rbac_and_identity...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Extend users table for Account Lifecycle & Token Versioning
            cursor.execute("PRAGMA table_info(users);")
            user_cols = {col[1] for col in cursor.fetchall()}
            if "account_status" not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN account_status TEXT DEFAULT 'Active';")
            if "token_version" not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN token_version INTEGER DEFAULT 1;")
            if "status_reason" not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN status_reason TEXT;")
            if "status_updated_at" not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN status_updated_at TIMESTAMP;")
            if "status_updated_by_user_id" not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN status_updated_by_user_id INTEGER REFERENCES users(id);")

            # Backfill users account_status & token_version
            cursor.execute("""
                UPDATE users
                SET account_status = CASE WHEN is_active = 1 THEN 'Active' ELSE 'Deactivated' END
                WHERE account_status IS NULL OR account_status = '';
            """)
            cursor.execute("""
                UPDATE users
                SET token_version = 1
                WHERE token_version IS NULL OR token_version < 1;
            """)

            # 2. Extend permissions table with granular metadata (action, sensitivity, code, is_active)
            cursor.execute("PRAGMA table_info(permissions);")
            perm_cols = {col[1] for col in cursor.fetchall()}
            if "code" not in perm_cols:
                cursor.execute("ALTER TABLE permissions ADD COLUMN code TEXT;")
            if "display_name" not in perm_cols:
                cursor.execute("ALTER TABLE permissions ADD COLUMN display_name TEXT;")
            if "action" not in perm_cols:
                cursor.execute("ALTER TABLE permissions ADD COLUMN action TEXT DEFAULT 'view';")
            if "sensitivity" not in perm_cols:
                cursor.execute("ALTER TABLE permissions ADD COLUMN sensitivity TEXT DEFAULT 'Internal';")
            if "is_active" not in perm_cols:
                cursor.execute("ALTER TABLE permissions ADD COLUMN is_active INTEGER DEFAULT 1;")
            if "updated_at" not in perm_cols:
                cursor.execute("ALTER TABLE permissions ADD COLUMN updated_at TIMESTAMP;")

            # Synchronize all canonical permissions from PERMISSIONS_LIST
            for p_name, p_mod, p_desc in PERMISSIONS_LIST:
                raw_act = p_name.split(":")[-1].split(".")[-1].lower()
                action_map = {
                    "create": "create", "read": "read", "view": "view", "update": "update",
                    "delete": "delete", "manage": "manage", "assign": "assign", "export": "export",
                    "approve": "approve", "reject": "reject", "verify": "verify", "action": "action",
                    "review": "review", "submit": "submit", "restore": "restore", "download": "download"
                }
                action_val = action_map.get(raw_act, raw_act if raw_act else "view")
                
                if any(k in raw_act for k in ("delete", "manage", "admin", "restore", "config", "purge")):
                    sensitivity = "Critical"
                elif any(k in raw_act for k in ("create", "update", "approve", "reject", "action", "assign", "export")):
                    sensitivity = "Restricted"
                else:
                    sensitivity = "Internal"

                disp_words = [w.capitalize() for w in p_name.replace(":", " ").replace(".", " ").replace("_", " ").split()]
                display_name = " ".join(disp_words)

                cursor.execute("""
                    INSERT INTO permissions (name, code, display_name, module, description, action, sensitivity, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                    ON CONFLICT(name) DO UPDATE SET
                        code = COALESCE(permissions.code, excluded.code),
                        display_name = COALESCE(permissions.display_name, excluded.display_name),
                        module = excluded.module,
                        description = excluded.description,
                        action = excluded.action,
                        sensitivity = excluded.sensitivity,
                        is_active = 1;
                """, (p_name, p_name, display_name, p_mod, p_desc, action_val, sensitivity))

            cursor.execute("UPDATE permissions SET code = name WHERE code IS NULL OR code = '';")
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_permissions_code ON permissions(code);")

            # 3. Synchronize roles and build lookup maps
            cursor.execute("SELECT id, name FROM roles;")
            role_id_map = {name: r_id for r_id, name in cursor.fetchall()}

            for name, desc in ROLES_LIST:
                meta = ROLE_METADATA.get(name, {})
                r_code = meta.get("code", name.upper())
                r_cat = meta.get("category", "Operational / Student Life")
                r_dept = meta.get("department_code", "EXEC_ADMIN")
                if name not in role_id_map:
                    cursor.execute("""
                        INSERT INTO roles (name, code, description, stakeholder_category, department_code, is_system, is_system_role)
                        VALUES (?, ?, ?, ?, ?, 1, 1);
                    """, (name, r_code, desc, r_cat, r_dept))
                    role_id_map[name] = cursor.lastrowid
                else:
                    cursor.execute("""
                        UPDATE roles
                        SET code = COALESCE(code, ?),
                            description = ?,
                            stakeholder_category = COALESCE(stakeholder_category, ?),
                            department_code = COALESCE(department_code, ?),
                            is_system = 1,
                            is_system_role = 1
                        WHERE name = ?;
                    """, (r_code, desc, r_cat, r_dept, name))

            # 4. Synchronize role_permissions mappings for all 32 roles
            cursor.execute("SELECT id, name FROM permissions;")
            perm_id_map = {name: p_id for p_id, name in cursor.fetchall()}

            role_perm_rows = []
            for role_name, perm_names in ROLE_PERMISSIONS_MAP.items():
                r_id = role_id_map.get(role_name)
                if not r_id:
                    continue
                for p_name in perm_names:
                    p_id = perm_id_map.get(p_name)
                    if p_id:
                        role_perm_rows.append((r_id, p_id))

            cursor.executemany(
                "INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?);",
                role_perm_rows
            )

            # 5. Extend user_roles table for role lifecycle & multi-role governance
            cursor.execute("PRAGMA table_info(user_roles);")
            ur_cols = {col[1] for col in cursor.fetchall()}
            if "status" not in ur_cols:
                cursor.execute("ALTER TABLE user_roles ADD COLUMN status TEXT DEFAULT 'Active';")
            if "valid_from" not in ur_cols:
                cursor.execute("ALTER TABLE user_roles ADD COLUMN valid_from TIMESTAMP;")
            if "valid_until" not in ur_cols:
                cursor.execute("ALTER TABLE user_roles ADD COLUMN valid_until TIMESTAMP;")
            if "assigned_by_user_id" not in ur_cols:
                cursor.execute("ALTER TABLE user_roles ADD COLUMN assigned_by_user_id INTEGER REFERENCES users(id);")
            if "reason" not in ur_cols:
                cursor.execute("ALTER TABLE user_roles ADD COLUMN reason TEXT;")
            if "updated_at" not in ur_cols:
                cursor.execute("ALTER TABLE user_roles ADD COLUMN updated_at TIMESTAMP;")

            cursor.execute("UPDATE user_roles SET status = 'Active' WHERE status IS NULL OR status = '';")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_roles_status ON user_roles(user_id, role_id, status);")

            # 6. Extend user_scope_assignments table for 7-tier data scopes and rebuild if CHECK constraint is outdated
            cursor.execute("PRAGMA table_info(user_scope_assignments);")
            usa_cols = {col[1] for col in cursor.fetchall()}
            if "status" not in usa_cols:
                cursor.execute("ALTER TABLE user_scope_assignments ADD COLUMN status TEXT DEFAULT 'Active';")
            if "assigned_by_user_id" not in usa_cols:
                cursor.execute("ALTER TABLE user_scope_assignments ADD COLUMN assigned_by_user_id INTEGER REFERENCES users(id);")
            if "valid_until" not in usa_cols:
                cursor.execute("ALTER TABLE user_scope_assignments ADD COLUMN valid_until TIMESTAMP;")
            if "notes" not in usa_cols:
                cursor.execute("ALTER TABLE user_scope_assignments ADD COLUMN notes TEXT;")

            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='user_scope_assignments';")
            usa_sql_row = cursor.fetchone()
            if usa_sql_row and usa_sql_row[0] and "'institution'" not in usa_sql_row[0]:
                cursor.execute("""
                    CREATE TABLE user_scope_assignments_rebuilt (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        scope_type TEXT NOT NULL CHECK(scope_type IN ('institution', 'campus', 'hostel', 'block', 'floor', 'department', 'record', 'gate', 'financial', 'global')),
                        scope_id TEXT NOT NULL,
                        assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        status TEXT DEFAULT 'Active',
                        assigned_by_user_id INTEGER REFERENCES users(id),
                        valid_until TIMESTAMP,
                        notes TEXT,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                        UNIQUE(user_id, scope_type, scope_id)
                    );
                """)
                cursor.execute("""
                    INSERT INTO user_scope_assignments_rebuilt (id, user_id, scope_type, scope_id, assigned_at, status, assigned_by_user_id, valid_until, notes)
                    SELECT id, user_id, scope_type, scope_id, assigned_at,
                           COALESCE(status, 'Active'), assigned_by_user_id, valid_until, notes
                    FROM user_scope_assignments;
                """)
                cursor.execute("DROP TABLE user_scope_assignments;")
                cursor.execute("ALTER TABLE user_scope_assignments_rebuilt RENAME TO user_scope_assignments;")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_scope_user ON user_scope_assignments(user_id);")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_scope_lookup ON user_scope_assignments(scope_type, scope_id);")

            cursor.execute("UPDATE user_scope_assignments SET status = 'Active' WHERE status IS NULL OR status = '';")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_scopes_type ON user_scope_assignments(user_id, scope_type, status);")

            # 7. Create Separation of Duties (SoD) Rules table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS separation_of_duties_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_code TEXT NOT NULL UNIQUE,
                    rule_name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    module TEXT NOT NULL,
                    conflicting_action_a TEXT NOT NULL,
                    conflicting_action_b TEXT NOT NULL,
                    enforcement_level TEXT DEFAULT 'Strict',
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            sod_rules = [
                ("SOD_LEAVE_SELF_APPROVE", "Leave Self-Approval Restriction", "Students cannot approve or verify their own leave applications or outpasses.", "leave", "leave:submit", "leave:approve"),
                ("SOD_FEE_CASHIER_ADJUST", "Cashier Ledger Adjustment Restriction", "Cashiers cannot authorize fee waivers, ledger write-offs, or refunds.", "finance", "finance:collect", "finance:waive"),
                ("SOD_MAINT_SELF_VERIFY", "Maintenance Technician Self-Verification Restriction", "Technicians cannot independently verify and close their own high-risk repairs.", "maintenance", "maintenance:execute", "maintenance:verify"),
                ("SOD_AUDITOR_RECORD_MUTATION", "Auditor Mutation Prohibition", "Auditors cannot mutate operational attendance, billing, or student records.", "audit", "audit:inspect", "operational:mutate"),
                ("SOD_DEPT_APPROVAL_MAKER_CHECKER", "Maker-Checker Department Approvals", "The creator of an operational change or budget request cannot approve it.", "department_operations", "approval:request", "approval:decide"),
                ("SOD_ROLE_SELF_ELEVATION", "Privilege Self-Elevation Prohibition", "Users cannot assign or elevate privileged roles or scopes to themselves.", "admin", "user:identity", "role:assign")
            ]

            for r_code, r_name, r_desc, r_mod, r_a, r_b in sod_rules:
                cursor.execute("""
                    INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, 'Strict', 1)
                    ON CONFLICT(rule_code) DO UPDATE SET
                        rule_name = excluded.rule_name,
                        description = excluded.description,
                        conflicting_action_a = excluded.conflicting_action_a,
                        conflicting_action_b = excluded.conflicting_action_b;
                """, (r_code, r_name, r_desc, r_mod, r_a, r_b))

            # Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 024 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "024_m11_complete_rbac_and_identity", "M1.1 Complete RBAC, Identity, Permission & Scope Architecture", commit=False)
            conn.commit()
            applied_now.append("024_m11_complete_rbac_and_identity")
            logger.info("Migration 024_m11_complete_rbac_and_identity applied successfully.")

        # Migration 025: M1.2 Institutional Governance & Administrative Management
        if "025_m12_institutional_governance_and_administration" not in applied:
            logger.info("Applying Migration 025_m12_institutional_governance_and_administration...")
            begin_migration_transaction(conn)
            cursor = conn.cursor()

            # 1. Institutional Leadership Assignments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS institutional_leadership_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entity_type TEXT NOT NULL CHECK(entity_type IN ('institution', 'campus', 'hostel', 'department', 'unit')),
                    entity_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    position_title TEXT NOT NULL,
                    role_code TEXT NOT NULL,
                    appointment_status TEXT NOT NULL DEFAULT 'Active' CHECK(appointment_status IN ('Active', 'Suspended', 'Terminated', 'Expired', 'Replaced')),
                    is_exclusive INTEGER NOT NULL DEFAULT 1 CHECK(is_exclusive IN (0, 1)),
                    start_date TEXT NOT NULL,
                    end_date TEXT,
                    appointed_by_user_id INTEGER REFERENCES users(id),
                    termination_reason TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leadership_entity ON institutional_leadership_assignments(entity_type, entity_id, appointment_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_leadership_user ON institutional_leadership_assignments(user_id, appointment_status);")

            # 2. Institutional Staff Assignments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS institutional_staff_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    entity_type TEXT NOT NULL CHECK(entity_type IN ('institution', 'campus', 'hostel', 'department', 'unit')),
                    entity_id INTEGER NOT NULL,
                    designation TEXT NOT NULL DEFAULT 'Administrative Staff',
                    assignment_type TEXT NOT NULL DEFAULT 'Primary' CHECK(assignment_type IN ('Primary', 'Secondary', 'Temporary')),
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Transferred', 'Suspended', 'Terminated', 'On_Leave')),
                    start_date TEXT NOT NULL,
                    end_date TEXT,
                    assigned_by_user_id INTEGER REFERENCES users(id),
                    transfer_reason TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_assignments_user ON institutional_staff_assignments(user_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_assignments_entity ON institutional_staff_assignments(entity_type, entity_id, status);")

            # 3. Governance Policies
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS governance_policies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    policy_code TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL CHECK(category IN ('Institutional_Admin', 'Hostel_Admin', 'Residential_Life', 'Administrative_Approvals', 'Staff_Responsibilities', 'Campus_Governance', 'Hostel_Standards', 'Security_Admin', 'Financial_Admin', 'Mess_Admin', 'Maintenance_Admin', 'Emergency_Procedures')),
                    description TEXT,
                    content TEXT NOT NULL,
                    scope_type TEXT NOT NULL DEFAULT 'institution' CHECK(scope_type IN ('institution', 'campus', 'hostel', 'department', 'global')),
                    scope_id TEXT NOT NULL DEFAULT '1',
                    version_number INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN ('Draft', 'Submitted', 'Under_Review', 'Approved', 'Published', 'Active', 'Superseded', 'Archived')),
                    effective_date TEXT,
                    review_date TEXT,
                    author_user_id INTEGER NOT NULL REFERENCES users(id),
                    reviewer_user_id INTEGER REFERENCES users(id),
                    approver_user_id INTEGER REFERENCES users(id),
                    approved_at TIMESTAMP,
                    published_at TIMESTAMP,
                    superseded_by_policy_id INTEGER REFERENCES governance_policies(id),
                    change_summary TEXT,
                    attachment_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_policies_scope ON governance_policies(scope_type, scope_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_policies_code ON governance_policies(policy_code);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_policies_author ON governance_policies(author_user_id);")

            # 4. Governance Policy Versions (Immutable History)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS governance_policy_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    policy_id INTEGER NOT NULL REFERENCES governance_policies(id) ON DELETE CASCADE,
                    version_number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    change_summary TEXT,
                    effective_date TEXT,
                    approved_by_user_id INTEGER REFERENCES users(id),
                    approved_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(policy_id, version_number)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_policy_versions ON governance_policy_versions(policy_id, version_number);")

            # 5. Institutional Configurations (Hierarchical Scope Inheritance)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS institutional_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scope_type TEXT NOT NULL CHECK(scope_type IN ('institution', 'campus', 'hostel', 'department')),
                    scope_id TEXT NOT NULL,
                    config_key TEXT NOT NULL,
                    config_value TEXT NOT NULL,
                    is_secret INTEGER NOT NULL DEFAULT 0 CHECK(is_secret IN (0, 1)),
                    description TEXT,
                    updated_by_user_id INTEGER REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(scope_type, scope_id, config_key)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_configs_lookup ON institutional_configs(scope_type, scope_id, config_key);")

            # 6. Institutional Administrative Calendar Events
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS institutional_calendar_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL CHECK(category IN ('Institutional_Event', 'Campus_Event', 'Hostel_Event', 'Admin_Deadline', 'Policy_Review', 'Inspection_Date', 'Governance_Meeting', 'Reporting_Deadline', 'Admin_Notice')),
                    description TEXT,
                    start_time TIMESTAMP NOT NULL,
                    end_time TIMESTAMP NOT NULL,
                    scope_type TEXT NOT NULL DEFAULT 'institution' CHECK(scope_type IN ('institution', 'campus', 'hostel', 'department', 'global')),
                    scope_id TEXT NOT NULL DEFAULT '1',
                    responsible_department_id INTEGER REFERENCES departments(id),
                    responsible_user_id INTEGER REFERENCES users(id),
                    status TEXT NOT NULL DEFAULT 'Scheduled' CHECK(status IN ('Scheduled', 'In_Progress', 'Completed', 'Postponed', 'Cancelled')),
                    reminder_lead_hours INTEGER DEFAULT 24,
                    is_recurring INTEGER DEFAULT 0,
                    created_by_user_id INTEGER REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_calendar_scope_time ON institutional_calendar_events(scope_type, scope_id, start_time);")

            # 7. Governance Inspections
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS governance_inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inspection_code TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL CHECK(category IN ('Hostel_Sanitation', 'Safety_Security', 'Mess_Hygiene', 'Structural_Maintenance', 'Student_Welfare', 'Fire_Safety', 'Regulatory_Compliance', 'Inventory_Audit')),
                    scope_type TEXT NOT NULL CHECK(scope_type IN ('institution', 'campus', 'hostel', 'block', 'floor')),
                    scope_id TEXT NOT NULL,
                    scheduled_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Scheduled' CHECK(status IN ('Scheduled', 'In_Progress', 'Completed', 'Findings_Identified', 'Corrective_Action_Pending', 'Verified_Closed', 'Escalated', 'Cancelled')),
                    lead_inspector_user_id INTEGER NOT NULL REFERENCES users(id),
                    secondary_inspector_user_id INTEGER REFERENCES users(id),
                    checklist_json TEXT NOT NULL DEFAULT '[]',
                    score_percent REAL,
                    overall_remarks TEXT,
                    completed_at TIMESTAMP,
                    closed_at TIMESTAMP,
                    closed_by_user_id INTEGER REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inspections_scope ON governance_inspections(scope_type, scope_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inspections_code ON governance_inspections(inspection_code);")

            # 8. Inspection Corrective Actions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS inspection_corrective_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inspection_id INTEGER NOT NULL REFERENCES governance_inspections(id) ON DELETE CASCADE,
                    item_description TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'Medium' CHECK(severity IN ('Low', 'Medium', 'High', 'Critical')),
                    corrective_action_required TEXT NOT NULL,
                    assigned_owner_user_id INTEGER REFERENCES users(id),
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'In_Progress', 'Remediated', 'Verified', 'Escalated')),
                    remediation_notes TEXT,
                    remediated_at TIMESTAMP,
                    verified_by_user_id INTEGER REFERENCES users(id),
                    verified_at TIMESTAMP,
                    evidence_attachment_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_corrective_actions_insp ON inspection_corrective_actions(inspection_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_corrective_actions_owner ON inspection_corrective_actions(assigned_owner_user_id);")

            # 9. SoD Maker-Checker rule for Governance Policy Approval
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES ('SOD_POLICY_MAKER_CHECKER', 'Governance Policy Maker-Checker Rule', 'The author or submitter of a governance policy cannot independently approve or publish it.', 'governance', 'policy:submit', 'policy:approve', 'Strict', 1)
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 025 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "025_m12_institutional_governance_and_administration", "M1.2 Institutional Governance & Administrative Management", commit=False)
            conn.commit()
            applied_now.append("025_m12_institutional_governance_and_administration")
            logger.info("Migration 025_m12_institutional_governance_and_administration applied successfully.")

        # =========================================================================
        # MIGRATION 026: M2.1 Admissions, Room Allocation & Student Records
        # =========================================================================
        if "026_m21_admissions_allocations_and_student_records" not in applied:
            begin_migration_transaction(conn)
            logger.info("Applying Migration 026_m21_admissions_allocations_and_student_records...")
            cursor = conn.cursor()

            # 1. Enhance admission_applications table with enterprise workflow columns
            cursor.execute("PRAGMA foreign_keys = OFF;")
            adm_cols = [c[1] for c in cursor.execute("PRAGMA table_info(admission_applications);").fetchall()]

            new_adm_columns = [
                ("guardian_name", "TEXT DEFAULT ''"),
                ("guardian_phone", "TEXT DEFAULT ''"),
                ("permanent_address", "TEXT DEFAULT ''"),
                ("merit_score", "REAL DEFAULT 0.0"),
                ("category", "TEXT DEFAULT 'General'"),
                ("preferred_hostel_id", "INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL"),
                ("verification_status", "TEXT DEFAULT 'Pending'"),
                ("verification_notes", "TEXT DEFAULT ''"),
                ("verified_by", "INTEGER NULL REFERENCES users(id) ON DELETE SET NULL"),
                ("verified_at", "TIMESTAMP NULL"),
                ("decision_status", "TEXT DEFAULT 'Pending'"),
                ("decision_by", "INTEGER NULL REFERENCES users(id) ON DELETE SET NULL"),
                ("decision_at", "TIMESTAMP NULL"),
                ("offer_letter_code", "TEXT NULL"),
                ("offer_generated_at", "TIMESTAMP NULL"),
                ("offer_accepted_at", "TIMESTAMP NULL"),
                ("registered_student_id", "INTEGER NULL REFERENCES students(id) ON DELETE SET NULL"),
                ("registered_by", "INTEGER NULL REFERENCES users(id) ON DELETE SET NULL"),
                ("registered_at", "TIMESTAMP NULL"),
                ("updated_at", "TIMESTAMP NULL"),
            ]

            for col_name, col_def in new_adm_columns:
                if col_name not in adm_cols:
                    cursor.execute(f"ALTER TABLE admission_applications ADD COLUMN {col_name} {col_def};")

            # 2. Create student_letters table (bonafide, clearance, allotment letters, conduct)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_letters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    letter_type TEXT NOT NULL CHECK(letter_type IN ('bonafide', 'clearance', 'hostel_allotment', 'warning', 'recommendation', 'conduct', 'other')),
                    title TEXT NOT NULL,
                    reference_number TEXT NOT NULL UNIQUE,
                    content TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Issued' CHECK(status IN ('Draft', 'Pending_Approval', 'Issued', 'Revoked')),
                    issued_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    valid_until TEXT NULL,
                    metadata_json TEXT DEFAULT '{}',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 3. Create room_handovers table (check-in / check-out inspection checklists)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS room_handovers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                    bed_id INTEGER NOT NULL REFERENCES beds(id) ON DELETE CASCADE,
                    handover_type TEXT NOT NULL CHECK(handover_type IN ('check_in', 'check_out')),
                    handover_date TEXT NOT NULL,
                    inspected_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    items_checklist_json TEXT NOT NULL DEFAULT '[]',
                    cleanliness_score INTEGER DEFAULT 5 CHECK(cleanliness_score BETWEEN 1 AND 5),
                    damages_notes TEXT DEFAULT '',
                    damage_assessed_amount REAL DEFAULT 0.0 CHECK(damage_assessed_amount >= 0),
                    acknowledged_by_student INTEGER NOT NULL DEFAULT 1 CHECK(acknowledged_by_student IN (0, 1)),
                    student_remarks TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 4. Indexes for M2.1 performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_adm_app_status ON admission_applications(application_status, decision_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_adm_app_merit ON admission_applications(merit_score DESC);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_adm_app_offer ON admission_applications(offer_letter_code);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_student_letters_student ON student_letters(student_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_student_letters_ref ON student_letters(reference_number);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_room_handovers_alloc ON room_handovers(allocation_id, handover_type);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_room_handovers_student ON room_handovers(student_id);")

            # 5. Separation of Duties rules for Admissions & Allocations
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES 
                    ('SOD_ADMISSION_MAKER_CHECKER', 'Admission Maker-Checker Verification & Approval', 'The user who verifies or recommends an admission application cannot be the same user who gives final approval.', 'admissions', 'admission:verify', 'admission:approve', 'Strict', 1),
                    ('SOD_ALLOCATION_APPROVAL', 'Room Allocation Maker-Checker Rule', 'The officer who prepares or requests room allocation cannot be the sole unverified authority without proper allotment authorization.', 'rooms', 'allocation:create', 'allocation:approve', 'Strict', 1)
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 6. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 026 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            cursor.execute("PRAGMA foreign_keys = ON;")
            record_migration(conn, "026_m21_admissions_allocations_and_student_records", "M2.1 Admissions, Room Allocation & Student Records", commit=False)
            conn.commit()
            applied_now.append("026_m21_admissions_allocations_and_student_records")
            logger.info("Migration 026_m21_admissions_allocations_and_student_records applied successfully.")

        if "027_m22_wardens_attendance_leave_discipline_welfare" not in applied:
            logger.info("Applying Migration 027_m22_wardens_attendance_leave_discipline_welfare...")
            cursor.execute("PRAGMA foreign_keys = OFF;")

            # 1. Enhance attendance table with session, verification method and parent alert tracking
            attendance_cols = [c[1] for c in cursor.execute("PRAGMA table_info(attendance);").fetchall()]
            new_attendance_cols = [
                ("session", "TEXT DEFAULT 'Night Roll-Call'"),
                ("verification_method", "TEXT DEFAULT 'manual'"),
                ("geo_lat", "REAL NULL"),
                ("geo_lng", "REAL NULL"),
                ("qr_token", "TEXT NULL"),
                ("parent_alert_sent", "INTEGER DEFAULT 0"),
                ("parent_alert_at", "TIMESTAMP NULL")
            ]
            for col_name, col_def in new_attendance_cols:
                if col_name not in attendance_cols:
                    cursor.execute(f"ALTER TABLE attendance ADD COLUMN {col_name} {col_def};")

            # 2. Enhance leave_requests with multi-tier parent consent and chief warden escalation
            leave_cols = [c[1] for c in cursor.execute("PRAGMA table_info(leave_requests);").fetchall()]
            new_leave_cols = [
                ("parent_consent_status", "TEXT DEFAULT 'Not_Required'"),
                ("parent_consent_by", "INTEGER NULL REFERENCES users(id)"),
                ("parent_consent_at", "TIMESTAMP NULL"),
                ("parent_remarks", "TEXT NULL"),
                ("chief_warden_approval_required", "INTEGER DEFAULT 0"),
                ("chief_warden_approved_by", "INTEGER NULL REFERENCES users(id)"),
                ("chief_warden_approved_at", "TIMESTAMP NULL")
            ]
            for col_name, col_def in new_leave_cols:
                if col_name not in leave_cols:
                    cursor.execute(f"ALTER TABLE leave_requests ADD COLUMN {col_name} {col_def};")

            # 3. Enhance outpasses with curfew violation and infraction linkage
            outpass_cols = [c[1] for c in cursor.execute("PRAGMA table_info(outpasses);").fetchall()]
            new_outpass_cols = [
                ("curfew_time", "TEXT NULL"),
                ("is_curfew_violation", "INTEGER DEFAULT 0"),
                ("infraction_id", "INTEGER NULL"),
                ("qr_code", "TEXT NULL")
            ]
            for col_name, col_def in new_outpass_cols:
                if col_name not in outpass_cols:
                    cursor.execute(f"ALTER TABLE outpasses ADD COLUMN {col_name} {col_def};")

            # 4. Create disciplinary_incidents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS disciplinary_incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_number TEXT UNIQUE NOT NULL,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    reported_by INTEGER NOT NULL REFERENCES users(id),
                    category TEXT NOT NULL CHECK(category IN ('Curfew Breach', 'Noise', 'Unauthorized Guest', 'Property Damage', 'Substance Abuse', 'Ragging', 'Violence', 'Academic Dishonesty', 'Other')),
                    severity TEXT NOT NULL CHECK(severity IN ('Low', 'Medium', 'High', 'Critical')),
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    incident_date TEXT NOT NULL,
                    incident_time TEXT,
                    location TEXT,
                    witness_statements TEXT,
                    evidence_urls TEXT,
                    status TEXT NOT NULL DEFAULT 'Reported' CHECK(status IN ('Reported', 'Under_Investigation', 'Hearing_Scheduled', 'Action_Taken', 'Dismissed', 'Appealed', 'Closed')),
                    investigating_officer_id INTEGER REFERENCES users(id),
                    findings TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 5. Create disciplinary_actions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS disciplinary_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action_number TEXT UNIQUE NOT NULL,
                    incident_id INTEGER NOT NULL REFERENCES disciplinary_incidents(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    action_type TEXT NOT NULL CHECK(action_type IN ('Verbal Warning', 'Written Warning', 'Monetary Fine', 'Community Service', 'Hostel Suspension', 'Hostel Expulsion', 'Counseling Referral')),
                    description TEXT NOT NULL,
                    fine_amount_paise INTEGER DEFAULT 0,
                    suspension_start_date TEXT,
                    suspension_end_date TEXT,
                    issued_by INTEGER NOT NULL REFERENCES users(id),
                    issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    hearing_date TEXT,
                    defense_statement TEXT,
                    appeal_status TEXT DEFAULT 'None' CHECK(appeal_status IN ('None', 'Appealed', 'Under_Review', 'Upheld', 'Overturned', 'Modified')),
                    appeal_reason TEXT,
                    appeal_reviewed_by INTEGER REFERENCES users(id),
                    appeal_decision_at TIMESTAMP,
                    appeal_remarks TEXT,
                    status TEXT DEFAULT 'Active' CHECK(status IN ('Active', 'Served', 'Cancelled', 'Overturned'))
                );
            """)

            # 6. Create warden_shift_handovers table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS warden_shift_handovers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    handover_number TEXT UNIQUE NOT NULL,
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id),
                    outgoing_warden_id INTEGER NOT NULL REFERENCES users(id),
                    incoming_warden_id INTEGER REFERENCES users(id),
                    shift_name TEXT NOT NULL CHECK(shift_name IN ('Morning', 'Evening', 'Night')),
                    shift_date TEXT NOT NULL,
                    present_students_count INTEGER DEFAULT 0,
                    absent_students_count INTEGER DEFAULT 0,
                    on_leave_students_count INTEGER DEFAULT 0,
                    active_outpasses_count INTEGER DEFAULT 0,
                    overdue_curfew_count INTEGER DEFAULT 0,
                    open_incidents_summary TEXT,
                    notes_and_instructions TEXT,
                    status TEXT NOT NULL DEFAULT 'Pending_Ack' CHECK(status IN ('Pending_Ack', 'Acknowledged')),
                    acknowledged_at TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 7. Create room_inspections table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS room_inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inspection_number TEXT UNIQUE NOT NULL,
                    room_id INTEGER NOT NULL REFERENCES rooms(id),
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id),
                    inspected_by INTEGER NOT NULL REFERENCES users(id),
                    inspection_date TEXT NOT NULL,
                    cleanliness_score INTEGER CHECK(cleanliness_score BETWEEN 1 AND 5),
                    safety_compliance_score INTEGER CHECK(safety_compliance_score BETWEEN 1 AND 5),
                    unauthorized_items_found TEXT,
                    maintenance_issues_noted TEXT,
                    action_required TEXT,
                    status TEXT NOT NULL DEFAULT 'Completed' CHECK(status IN ('Scheduled', 'Completed', 'Follow_Up_Required')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 8. Create student_welfare_records table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_welfare_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_number TEXT UNIQUE NOT NULL,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    recorded_by INTEGER NOT NULL REFERENCES users(id),
                    category TEXT NOT NULL CHECK(category IN ('Academic', 'Mental Health', 'Physical Health', 'Adjustment/Homesick', 'Financial Distress', 'Routine Welfare Check', 'Special Needs')),
                    summary TEXT NOT NULL,
                    detailed_notes TEXT,
                    follow_up_date TEXT,
                    referral_to TEXT CHECK(referral_to IN ('None', 'Counselor', 'Medical Officer', 'Warden', 'Academic Advisor', 'Parents')),
                    confidentiality_level TEXT NOT NULL DEFAULT 'Confidential' CHECK(confidentiality_level IN ('Standard', 'Confidential', 'Strictly_Confidential')),
                    status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open', 'In_Progress', 'Resolved', 'Closed')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 9. Create anti_ragging_complaints table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS anti_ragging_complaints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_number TEXT UNIQUE NOT NULL,
                    complainant_student_id INTEGER REFERENCES students(id) ON DELETE SET NULL,
                    is_anonymous INTEGER NOT NULL DEFAULT 0,
                    anonymous_token TEXT,
                    accused_description TEXT NOT NULL,
                    incident_date TEXT NOT NULL,
                    incident_location TEXT NOT NULL,
                    details TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'High' CHECK(severity IN ('Medium', 'High', 'Critical')),
                    evidence_urls TEXT,
                    status TEXT NOT NULL DEFAULT 'Submitted' CHECK(status IN ('Submitted', 'Investigation_Underway', 'Committee_Formed', 'Action_Enforced', 'Dismissed', 'Closed')),
                    assigned_committee_head_id INTEGER REFERENCES users(id),
                    findings_report TEXT,
                    action_taken_summary TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    escalated_to_director INTEGER DEFAULT 1,
                    escalated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    closed_at TIMESTAMP NULL
                );
            """)

            # 10. Performance Indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_session_date ON attendance(date, session, student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_disc_incidents_student ON disciplinary_incidents(student_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_disc_actions_student ON disciplinary_actions(student_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_welfare_student ON student_welfare_records(student_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ragging_status ON anti_ragging_complaints(status, severity);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inspections_hostel ON room_inspections(hostel_id, inspection_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_handovers_hostel ON warden_shift_handovers(hostel_id, shift_date);")

            # 11. Register SoD rules in separation_of_duties_rules
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES 
                    ('SOD_DISCIPLINE_HEARING_APPEAL', 'Disciplinary Sanction vs Appeal Decision Rule', 'The officer who issued a disciplinary sanction cannot be the sole deciding authority on an appeal against that sanction.', 'discipline', 'discipline:action', 'discipline:appeal_decision', 'Strict', 1),
                    ('SOD_WARDEN_LEAVE_APPROVAL', 'Student Self-Approval and Warden Leave Check Rule', 'A student resident cannot self-approve their own leave application.', 'leave', 'leave:create', 'leave:approve', 'Strict', 1)
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 12. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 027 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "027_m22_wardens_attendance_leave_discipline_welfare", "M2.2 Wardens, Attendance, Leave, Discipline & Welfare", commit=False)
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON;")
            applied_now.append("027_m22_wardens_attendance_leave_discipline_welfare")
            logger.info("Migration 027_m22_wardens_attendance_leave_discipline_welfare applied successfully.")

        if "028_m31_challans_cashier_reconciliation_fine_waivers_gateway" not in applied:
            logger.info("Applying Migration 028_m31_challans_cashier_reconciliation_fine_waivers_gateway...")
            cursor.execute("PRAGMA foreign_keys = OFF;")

            # 1. Bank Challans (3-part bank challans with barcode/QR verification)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bank_challans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    challan_number TEXT UNIQUE NOT NULL,
                    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    bank_name TEXT NOT NULL DEFAULT 'State Bank of India',
                    account_number TEXT NOT NULL DEFAULT '38491029481',
                    ifsc_code TEXT NOT NULL DEFAULT 'SBIN0001234',
                    branch_name TEXT NOT NULL DEFAULT 'University Campus Branch',
                    amount_paise INTEGER NOT NULL,
                    generated_date TEXT NOT NULL,
                    expiry_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Generated' CHECK(status IN ('Generated', 'Submitted_At_Bank', 'Verified_Paid', 'Expired', 'Cancelled')),
                    bank_scroll_number TEXT,
                    paid_date TEXT,
                    verified_by INTEGER REFERENCES users(id),
                    verified_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 2. Cashier Shifts & Daily Reconciliation Register
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cashier_shifts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    shift_number TEXT UNIQUE NOT NULL,
                    cashier_id INTEGER NOT NULL REFERENCES users(id),
                    shift_date TEXT NOT NULL,
                    opening_balance_paise INTEGER NOT NULL DEFAULT 0,
                    cash_collected_paise INTEGER NOT NULL DEFAULT 0,
                    cash_refunded_paise INTEGER NOT NULL DEFAULT 0,
                    closing_balance_paise INTEGER NOT NULL DEFAULT 0,
                    actual_cash_counted_paise INTEGER NOT NULL DEFAULT 0,
                    variance_paise INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open', 'Closed', 'Reconciled', 'Discrepancy_Flagged')),
                    handover_to_user_id INTEGER REFERENCES users(id),
                    reconciled_by INTEGER REFERENCES users(id),
                    reconciled_at TIMESTAMP,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 3. Fee Waiver & Concession Requests (Maker-Checker Workflow)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fee_waiver_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    waiver_code TEXT UNIQUE NOT NULL,
                    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    requested_by INTEGER NOT NULL REFERENCES users(id),
                    requested_amount_paise INTEGER NOT NULL,
                    waiver_category TEXT NOT NULL CHECK(waiver_category IN ('Merit_Scholarship', 'Financial_Hardship', 'Disciplinary_Leniency', 'Administrative_Correction', 'Sports_Quota', 'Special_Concession')),
                    justification TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected', 'Cancelled')),
                    approved_by INTEGER REFERENCES users(id),
                    decision_date TEXT,
                    decision_notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 4. Payment Gateway Orders & Webhooks (Simulated & Production-ready Gateway Integration)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payment_gateway_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT UNIQUE NOT NULL,
                    invoice_id INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    amount_paise INTEGER NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'INR',
                    gateway_provider TEXT NOT NULL DEFAULT 'Razorpay',
                    gateway_order_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Created' CHECK(status IN ('Created', 'Attempted', 'Captured', 'Failed', 'Refunded')),
                    gateway_payment_id TEXT,
                    gateway_signature TEXT,
                    callback_payload TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 5. Composite B-Tree Indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_challans_invoice ON bank_challans(invoice_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_challans_student ON bank_challans(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_challans_status ON bank_challans(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_cashier_shifts_date ON cashier_shifts(shift_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_cashier_shifts_cashier ON cashier_shifts(cashier_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fee_waivers_invoice ON fee_waiver_requests(invoice_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fee_waivers_student ON fee_waiver_requests(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fee_waivers_status ON fee_waiver_requests(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_gateway_orders_invoice ON payment_gateway_orders(invoice_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_gateway_orders_order_id ON payment_gateway_orders(order_id);")

            # 6. Register SoD Rule
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES 
                    ('SOD_FEE_WAIVER_APPROVAL', 'Fee Waiver Maker-Checker Approval Rule', 'The officer who requested or submitted a fee waiver cannot be the deciding approval authority for that waiver.', 'finance', 'finance:waive_request', 'finance:waive_approve', 'Strict', 1)
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 7. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 028 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "028_m31_challans_cashier_reconciliation_fine_waivers_gateway", "M3.1 Challans, Cashier Reconciliation, Fee Waivers & Gateway", commit=False)
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON;")
            applied_now.append("028_m31_challans_cashier_reconciliation_fine_waivers_gateway")
            logger.info("Migration 028_m31_challans_cashier_reconciliation_fine_waivers_gateway applied successfully.")

        # =========================================================================
        # MIGRATION 029: M3.2 - Mess Rebates, Kitchen Ops, Recipes & Procurement PO
        # =========================================================================
        if "029_m32_mess_rebates_kitchen_ops_recipes_and_procurement_po" not in applied:
            logger.info("Applying Migration 029_m32_mess_rebates_kitchen_ops_recipes_and_procurement_po...")
            conn.execute("PRAGMA foreign_keys = OFF;")

            # 1. Mess Rebates Table (Automated leave rebate credit & Maker-Checker)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mess_rebates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rebate_reference TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                    subscription_id INTEGER REFERENCES mess_subscriptions(id) ON DELETE SET NULL,
                    leave_id INTEGER REFERENCES leave_requests(id) ON DELETE SET NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    total_days INTEGER NOT NULL CHECK (total_days > 0),
                    daily_rebate_rate_paise INTEGER NOT NULL CHECK (daily_rebate_rate_paise >= 0),
                    total_rebate_paise INTEGER NOT NULL CHECK (total_rebate_paise >= 0),
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Requested' CHECK (status IN ('Requested', 'Approved', 'Credited', 'Rejected')),
                    requested_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    decision_date TEXT,
                    decision_notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 2. Kitchen Recipes Table (BOM Master)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kitchen_recipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipe_name TEXT NOT NULL UNIQUE,
                    meal_type TEXT NOT NULL CHECK (meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Snacks', 'Dinner')),
                    category TEXT NOT NULL DEFAULT 'Main Course',
                    diet_type TEXT NOT NULL DEFAULT 'Regular' CHECK (diet_type IN ('Regular', 'Vegetarian', 'Non-Vegetarian', 'Jain', 'Special')),
                    base_yield_servings INTEGER NOT NULL DEFAULT 100 CHECK (base_yield_servings > 0),
                    preparation_instructions TEXT,
                    allergens TEXT,
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 3. Kitchen Recipe Ingredients Table (BOM Components)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kitchen_recipe_ingredients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipe_id INTEGER NOT NULL REFERENCES kitchen_recipes(id) ON DELETE CASCADE,
                    item_id INTEGER NOT NULL REFERENCES inventory_items(id) ON DELETE RESTRICT,
                    quantity_per_yield REAL NOT NULL CHECK (quantity_per_yield > 0),
                    unit TEXT NOT NULL,
                    notes TEXT,
                    UNIQUE(recipe_id, item_id)
                );
            """)

            # 4. Kitchen Production & Meal Preparation Logs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kitchen_production_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    production_date TEXT NOT NULL,
                    hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                    meal_type TEXT NOT NULL CHECK (meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Snacks', 'Dinner')),
                    expected_headcount INTEGER NOT NULL CHECK (expected_headcount >= 0),
                    actual_portions_prepared INTEGER NOT NULL CHECK (actual_portions_prepared >= 0),
                    actual_portions_served INTEGER NOT NULL CHECK (actual_portions_served >= 0),
                    leftover_portions INTEGER NOT NULL DEFAULT 0 CHECK (leftover_portions >= 0),
                    food_waste_kg REAL NOT NULL DEFAULT 0.0 CHECK (food_waste_kg >= 0),
                    cooking_start_time TEXT,
                    cooking_end_time TEXT,
                    head_chef_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    supervisor_notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(production_date, hostel_id, meal_type)
                );
            """)

            # 5. Kitchen Ration Requisitions (Head Chef -> Storekeeper)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kitchen_ration_requisitions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requisition_number TEXT NOT NULL UNIQUE,
                    hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                    requisition_date TEXT NOT NULL,
                    meal_type TEXT NOT NULL CHECK (meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Snacks', 'Dinner', 'All_Day')),
                    status TEXT NOT NULL DEFAULT 'Submitted' CHECK (status IN ('Submitted', 'Approved', 'Partially_Issued', 'Issued', 'Rejected')),
                    requested_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    issued_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    issued_at TIMESTAMP,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 6. Kitchen Ration Requisition Items
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kitchen_ration_requisition_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requisition_id INTEGER NOT NULL REFERENCES kitchen_ration_requisitions(id) ON DELETE CASCADE,
                    item_id INTEGER NOT NULL REFERENCES inventory_items(id) ON DELETE RESTRICT,
                    requested_quantity REAL NOT NULL CHECK (requested_quantity > 0),
                    issued_quantity REAL NOT NULL DEFAULT 0.0 CHECK (issued_quantity >= 0),
                    unit TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Issued', 'Unavailable')),
                    UNIQUE(requisition_id, item_id)
                );
            """)

            # 7. Kitchen Food Safety & Hygiene Audits
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kitchen_hygiene_audits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    audit_reference TEXT NOT NULL UNIQUE,
                    hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                    audit_date TEXT NOT NULL,
                    refrigerator_temp_c REAL,
                    deep_freezer_temp_c REAL,
                    hot_holding_temp_c REAL,
                    food_sanitation_rating INTEGER CHECK (food_sanitation_rating BETWEEN 1 AND 5),
                    personal_hygiene_rating INTEGER CHECK (personal_hygiene_rating BETWEEN 1 AND 5),
                    pest_control_status TEXT NOT NULL DEFAULT 'Compliant' CHECK (pest_control_status IN ('Compliant', 'Action_Required', 'Critical_Infestation')),
                    water_testing_status TEXT NOT NULL DEFAULT 'Potable' CHECK (water_testing_status IN ('Potable', 'Testing_Pending', 'Non_Potable')),
                    compliance_score REAL NOT NULL CHECK (compliance_score BETWEEN 0.0 AND 100.0),
                    corrective_actions TEXT,
                    audited_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 8. Purchase Orders (Procurement Manager & Storekeeper)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS purchase_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    po_number TEXT NOT NULL UNIQUE,
                    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE RESTRICT,
                    hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                    order_date TEXT NOT NULL,
                    expected_delivery_date TEXT,
                    total_amount_paise INTEGER NOT NULL DEFAULT 0 CHECK (total_amount_paise >= 0),
                    tax_amount_paise INTEGER NOT NULL DEFAULT 0 CHECK (tax_amount_paise >= 0),
                    status TEXT NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft', 'Submitted', 'Approved', 'Ordered', 'Partially_Received', 'Completed', 'Cancelled')),
                    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_at TIMESTAMP,
                    delivery_address TEXT,
                    terms_and_conditions TEXT,
                    cancellation_reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NULL
                );
            """)

            # 9. Purchase Order Items
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS purchase_order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    po_id INTEGER NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
                    item_id INTEGER NOT NULL REFERENCES inventory_items(id) ON DELETE RESTRICT,
                    ordered_quantity REAL NOT NULL CHECK (ordered_quantity > 0),
                    unit_price_paise INTEGER NOT NULL CHECK (unit_price_paise >= 0),
                    total_paise INTEGER NOT NULL CHECK (total_paise >= 0),
                    received_quantity REAL NOT NULL DEFAULT 0.0 CHECK (received_quantity >= 0),
                    unit TEXT NOT NULL,
                    UNIQUE(po_id, item_id)
                );
            """)

            # 10. Composite B-Tree Indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_rebates_student ON mess_rebates(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mess_rebates_status ON mess_rebates(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kitchen_recipes_meal ON kitchen_recipes(meal_type);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kitchen_production_date ON kitchen_production_logs(production_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kitchen_requisitions_date ON kitchen_ration_requisitions(requisition_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kitchen_requisitions_status ON kitchen_ration_requisitions(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kitchen_audits_date ON kitchen_hygiene_audits(audit_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_purchase_orders_supplier ON purchase_orders(supplier_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_purchase_orders_status ON purchase_orders(status);")

            # 11. Register SoD Rules
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES 
                    ('SOD_MESS_REBATE_APPROVAL', 'Mess Rebate Maker-Checker Approval Rule', 'The user or staff member who requested a mess rebate cannot be the approving authority.', 'mess', 'mess:rebate_request', 'mess:rebate_approve', 'Strict', 1),
                    ('SOD_PURCHASE_ORDER_APPROVAL', 'Purchase Order Maker-Checker Approval Rule', 'The procurement officer who drafted or submitted a purchase order cannot approve that purchase order.', 'inventory', 'procure:po_create', 'procure:po_approve', 'Strict', 1)
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 12. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 029 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "029_m32_mess_rebates_kitchen_ops_recipes_and_procurement_po", "M3.2 Mess Rebates, Kitchen Ops, Recipes & Procurement PO", commit=False)
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON;")
            applied_now.append("029_m32_mess_rebates_kitchen_ops_recipes_and_procurement_po")
            logger.info("Migration 029_m32_mess_rebates_kitchen_ops_recipes_and_procurement_po applied successfully.")

        # =====================================================================
        # MIGRATION 030: M4.1 SECURITY, SURVEILLANCE, MEDICAL & EMERGENCY
        # =====================================================================
        if "030_m41_security_surveillance_medical_and_emergency" not in applied:
            logger.info("Applying Migration 030_m41_security_surveillance_medical_and_emergency...")

            # 1. Gate In/Out Logs
            conn.execute("""
                CREATE TABLE IF NOT EXISTS gate_entry_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_number TEXT NOT NULL UNIQUE,
                    entry_type TEXT NOT NULL CHECK(entry_type IN ('Vehicle', 'Delivery', 'Staff', 'Student_Gate', 'Contractor', 'Visitor')),
                    driver_or_person_name TEXT NOT NULL,
                    contact_phone TEXT NOT NULL,
                    vehicle_number TEXT NULL,
                    company_or_agency TEXT NULL,
                    purpose TEXT NOT NULL,
                    destination_hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,
                    gate_number TEXT NOT NULL DEFAULT 'Main Gate',
                    entry_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    exit_time TIMESTAMP NULL,
                    status TEXT NOT NULL DEFAULT 'Inside' CHECK(status IN ('Inside', 'Exited', 'Overstay')),
                    security_guard_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    remarks TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_gate_entry_status ON gate_entry_logs(status, entry_time);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_gate_entry_vehicle ON gate_entry_logs(vehicle_number);")

            # 2. Security Incidents
            conn.execute("""
                CREATE TABLE IF NOT EXISTS security_incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_number TEXT NOT NULL UNIQUE,
                    incident_category TEXT NOT NULL CHECK(incident_category IN ('Theft', 'Trespassing', 'Physical_Altercation', 'Unauthorized_Entry', 'Property_Damage', 'Substance_Violation', 'Other')),
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    location_hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,
                    specific_location TEXT NOT NULL,
                    incident_time TIMESTAMP NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'Medium' CHECK(severity IN ('Low', 'Medium', 'High', 'Critical')),
                    reported_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    status TEXT NOT NULL DEFAULT 'Reported' CHECK(status IN ('Reported', 'Under_Investigation', 'Resolved', 'Escalated', 'Dismissed')),
                    investigating_officer_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    findings TEXT NULL,
                    corrective_action TEXT NULL,
                    resolved_at TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_security_incidents_status ON security_incidents(status, severity);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_security_incidents_date ON security_incidents(incident_time);")

            # 3. Night Patrol Logs
            conn.execute("""
                CREATE TABLE IF NOT EXISTS night_patrol_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patrol_date DATE NOT NULL,
                    shift TEXT NOT NULL CHECK(shift IN ('Night_1', 'Night_2', 'Day_Patrol')),
                    route_name TEXT NOT NULL,
                    checkpoint_name TEXT NOT NULL,
                    scanned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    security_guard_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    status TEXT NOT NULL DEFAULT 'Normal' CHECK(status IN ('Normal', 'Incident_Observed', 'Secured_Tampered')),
                    observations TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_night_patrol_date ON night_patrol_logs(patrol_date, shift);")

            # 4. Visitor Blacklist
            conn.execute("""
                CREATE TABLE IF NOT EXISTS visitor_blacklist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    visitor_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    id_proof_number TEXT NULL,
                    reason_for_ban TEXT NOT NULL,
                    banned_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    banned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_visitor_blacklist_phone ON visitor_blacklist(phone, is_active);")

            # 5. Student Medical Profiles
            conn.execute("""
                CREATE TABLE IF NOT EXISTS student_medical_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL UNIQUE REFERENCES students(id) ON DELETE CASCADE,
                    blood_group TEXT NOT NULL CHECK(blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
                    known_allergies TEXT DEFAULT '',
                    chronic_conditions TEXT DEFAULT '',
                    emergency_contact_name TEXT NOT NULL,
                    emergency_contact_phone TEXT NOT NULL,
                    current_medications TEXT DEFAULT '',
                    dietary_restrictions TEXT DEFAULT '',
                    insurance_policy_no TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_student_medical_blood ON student_medical_profiles(blood_group);")

            # 6. Clinic OPD Visits
            conn.execute("""
                CREATE TABLE IF NOT EXISTS clinic_opd_visits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    visit_number TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    visit_date DATE NOT NULL,
                    vitals_bp TEXT DEFAULT '',
                    vitals_pulse INTEGER DEFAULT 0,
                    vitals_temp_f REAL DEFAULT 98.6,
                    vitals_spo2 INTEGER DEFAULT 99,
                    symptoms TEXT NOT NULL,
                    diagnosis TEXT NOT NULL,
                    prescription TEXT DEFAULT '',
                    doctor_notes TEXT DEFAULT '',
                    requires_bed_rest INTEGER NOT NULL DEFAULT 0,
                    bed_rest_days INTEGER NOT NULL DEFAULT 0,
                    medical_officer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    follow_up_date DATE NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_opd_visits_student ON clinic_opd_visits(student_id, visit_date);")

            # 7. Sick Leave Certificates
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sick_leave_certificates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    certificate_number TEXT NOT NULL UNIQUE,
                    opd_visit_id INTEGER NOT NULL REFERENCES clinic_opd_visits(id) ON DELETE CASCADE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    leave_request_id INTEGER NULL REFERENCES leave_requests(id) ON DELETE SET NULL,
                    recommended_start_date DATE NOT NULL,
                    recommended_end_date DATE NOT NULL,
                    diagnosis_summary TEXT NOT NULL,
                    hospital_admit INTEGER NOT NULL DEFAULT 0,
                    issued_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    status TEXT NOT NULL DEFAULT 'Issued' CHECK(status IN ('Issued', 'Revoked')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sick_certificates_student ON sick_leave_certificates(student_id);")

            # 8. Clinic Dispensations
            conn.execute("""
                CREATE TABLE IF NOT EXISTS clinic_dispensations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    opd_visit_id INTEGER NOT NULL REFERENCES clinic_opd_visits(id) ON DELETE CASCADE,
                    medicine_name TEXT NOT NULL,
                    dosage TEXT NOT NULL,
                    quantity_dispensed INTEGER NOT NULL CHECK(quantity_dispensed > 0),
                    batch_number TEXT DEFAULT '',
                    expiry_date DATE NULL,
                    dispensed_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 9. Emergency SOS Alarms
            conn.execute("""
                CREATE TABLE IF NOT EXISTS emergency_sos_alarms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alarm_code TEXT NOT NULL UNIQUE,
                    alarm_type TEXT NOT NULL CHECK(alarm_type IN ('Medical_Emergency', 'Fire_Smoke', 'Security_Threat', 'Violence_Assault', 'Natural_Disaster', 'Other')),
                    location_hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,
                    specific_location TEXT NOT NULL,
                    triggered_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    triggered_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Dispatched', 'Resolved', 'False_Alarm')),
                    response_notes TEXT DEFAULT '',
                    resolved_at TIMESTAMP NULL,
                    resolved_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_emergency_sos_status ON emergency_sos_alarms(status, triggered_at);")

            # 10. Emergency Broadcasts
            conn.execute("""
                CREATE TABLE IF NOT EXISTS emergency_broadcasts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    broadcast_code TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'Urgent' CHECK(severity IN ('Advisory', 'Urgent', 'Critical')),
                    target_scope TEXT NOT NULL DEFAULT 'Campus_Wide' CHECK(target_scope IN ('Campus_Wide', 'Hostel_Specific')),
                    target_hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,
                    broadcast_channels TEXT NOT NULL DEFAULT 'In-App,Web-Push',
                    issued_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    issued_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_emergency_broadcast_active ON emergency_broadcasts(is_active, issued_at);")

            # 11. SoD Rules
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES (
                    'SOD_SECURITY_INCIDENT_RESOLUTION',
                    'Security Incident Resolution Maker-Checker Rule',
                    'A security guard who reported an incident cannot single-handedly mark it Resolved/Dismissed without Supervisor review',
                    'security',
                    'security:incident_report',
                    'security:incident_resolve',
                    'Strict',
                    1
                )
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 12. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 030 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "030_m41_security_surveillance_medical_and_emergency", "M4.1 Security, Surveillance, Medical & Emergency", commit=False)
            applied_now.append("030_m41_security_surveillance_medical_and_emergency")
            logger.info("Migration 030_m41_security_surveillance_medical_and_emergency applied successfully.")


        # =========================================================================
        # MIGRATION 031: M4.2 Facility Operations (Maintenance, Housekeeping, Laundry, Transport & Sports)
        # =========================================================================
        if "031_m42_facility_operations_maintenance_housekeeping_laundry_transport_sports" not in applied:
            logger.info("Applying Migration 031_m42_facility_operations_maintenance_housekeeping_laundry_transport_sports...")

            # 1. Preventive Maintenance Schedules
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS preventive_maintenance_schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schedule_code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('Electrical', 'Plumbing', 'HVAC', 'Carpentry', 'Fire_Safety', 'Civil', 'General')),
                frequency TEXT NOT NULL CHECK(frequency IN ('Daily', 'Weekly', 'Biweekly', 'Monthly', 'Quarterly', 'Biannual', 'Annual')),
                hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,
                last_run_date TEXT NULL,
                next_due_date TEXT NOT NULL,
                assigned_specialist_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Paused', 'Decommissioned')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_pm_schedules_next_due ON preventive_maintenance_schedules(next_due_date, status);")

            # 2. Room Asset Audits
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS room_asset_audits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                audit_code TEXT NOT NULL UNIQUE,
                room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                audited_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                audit_date TEXT NOT NULL,
                fan_condition TEXT NOT NULL DEFAULT 'Good' CHECK(fan_condition IN ('Good', 'Faulty', 'Missing')),
                lights_condition TEXT NOT NULL DEFAULT 'Good' CHECK(lights_condition IN ('Good', 'Faulty', 'Missing')),
                switches_condition TEXT NOT NULL DEFAULT 'Good' CHECK(switches_condition IN ('Good', 'Faulty', 'Damaged')),
                furniture_condition TEXT NOT NULL DEFAULT 'Good' CHECK(furniture_condition IN ('Good', 'Minor_Wear', 'Damaged', 'Broken')),
                plumbing_condition TEXT NOT NULL DEFAULT 'Good' CHECK(plumbing_condition IN ('Good', 'Leaking', 'Clogged', 'Damaged')),
                overall_rating TEXT NOT NULL DEFAULT 'Good' CHECK(overall_rating IN ('Excellent', 'Good', 'Requires_Maintenance', 'Critical_Damage')),
                repair_job_created INTEGER NOT NULL DEFAULT 0,
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_room_asset_audits_room ON room_asset_audits(room_id, audit_date);")

            # 3. Spare Parts Inventory
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS spare_parts_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                part_code TEXT NOT NULL UNIQUE,
                part_name TEXT NOT NULL,
                trade_category TEXT NOT NULL CHECK(trade_category IN ('Electrical', 'Plumbing', 'HVAC', 'Carpentry', 'Civil', 'General')),
                stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK(stock_quantity >= 0),
                unit_cost_paise INTEGER NOT NULL DEFAULT 0 CHECK(unit_cost_paise >= 0),
                reorder_level INTEGER NOT NULL DEFAULT 5 CHECK(reorder_level >= 0),
                unit_of_measure TEXT NOT NULL DEFAULT 'Units',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_spare_parts_category ON spare_parts_inventory(trade_category, is_active);")

            # 4. Maintenance Parts Consumed
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_parts_consumed (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL REFERENCES maintenance_tasks(id) ON DELETE CASCADE,
                part_id INTEGER NOT NULL REFERENCES spare_parts_inventory(id) ON DELETE RESTRICT,
                quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity > 0),
                unit_cost_paise INTEGER NOT NULL DEFAULT 0,
                total_cost_paise INTEGER NOT NULL DEFAULT 0,
                consumed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                recorded_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_maint_parts_task ON maintenance_parts_consumed(task_id);")

            # 5. Housekeeping Cleaning Logs
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS housekeeping_cleaning_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                log_code TEXT NOT NULL UNIQUE,
                hostel_id INTEGER NULL REFERENCES hostels(id) ON DELETE SET NULL,
                area_type TEXT NOT NULL CHECK(area_type IN ('Student_Room', 'Washroom', 'Corridor', 'Common_Room', 'Mess_Dining', 'Staircase', 'Premises')),
                room_id INTEGER NULL REFERENCES rooms(id) ON DELETE SET NULL,
                area_name TEXT NOT NULL,
                assigned_cleaner_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                cleaning_date TEXT NOT NULL,
                cleaning_shift TEXT NOT NULL DEFAULT 'Morning' CHECK(cleaning_shift IN ('Morning', 'Afternoon', 'Evening', 'Night')),
                status TEXT NOT NULL DEFAULT 'Scheduled' CHECK(status IN ('Scheduled', 'In_Progress', 'Completed', 'Inspected', 'Rejected')),
                cleanliness_rating INTEGER NULL CHECK(cleanliness_rating BETWEEN 1 AND 5),
                supervisor_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                inspection_notes TEXT DEFAULT '',
                completed_at TIMESTAMP NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_housekeeping_date_status ON housekeeping_cleaning_logs(cleaning_date, status);")

            # 6. Room Turnaround Logs
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS room_turnaround_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                previous_allocation_id INTEGER NULL REFERENCES room_allocations(id) ON DELETE SET NULL,
                turnaround_stage TEXT NOT NULL DEFAULT 'Vacant' CHECK(turnaround_stage IN ('Vacant', 'Deep_Cleaning', 'Repairs_Needed', 'Inspected', 'Ready_For_Allocation')),
                is_sanitized INTEGER NOT NULL DEFAULT 0,
                readiness_date TEXT NULL,
                certified_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_room_turnaround_stage ON room_turnaround_logs(turnaround_stage);")

            # 7. Laundry Batches
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS laundry_batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_number TEXT NOT NULL UNIQUE,
                student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                hostel_id INTEGER NOT NULL REFERENCES hostels(id) ON DELETE RESTRICT,
                piece_count INTEGER NOT NULL CHECK(piece_count > 0),
                weight_kg REAL NOT NULL DEFAULT 0.0 CHECK(weight_kg >= 0.0),
                special_care_items TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Received' CHECK(status IN ('Received', 'In_Washing', 'Drying', 'Ironing', 'Ready_For_Pickup', 'Delivered', 'Disputed')),
                intake_staff_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                delivered_staff_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                delivered_at TIMESTAMP NULL
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_laundry_student_status ON laundry_batches(student_id, status);")

            # 8. Linen Inventory Logs
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS linen_inventory_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hostel_id INTEGER NOT NULL REFERENCES hostels(id) ON DELETE RESTRICT,
                linen_type TEXT NOT NULL CHECK(linen_type IN ('Bedsheet', 'Pillow_Cover', 'Blanket', 'Curtain', 'Mattress_Protector')),
                total_stock INTEGER NOT NULL DEFAULT 0 CHECK(total_stock >= 0),
                issued_to_students INTEGER NOT NULL DEFAULT 0 CHECK(issued_to_students >= 0),
                in_laundry INTEGER NOT NULL DEFAULT 0 CHECK(in_laundry >= 0),
                condemned_damaged INTEGER NOT NULL DEFAULT 0 CHECK(condemned_damaged >= 0),
                last_audited_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_linen_hostel_type ON linen_inventory_logs(hostel_id, linen_type);")

            # 9. Campus Vehicles
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS campus_vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_number TEXT NOT NULL UNIQUE,
                vehicle_model TEXT NOT NULL,
                vehicle_type TEXT NOT NULL CHECK(vehicle_type IN ('Bus', 'Mini_Bus', 'Van', 'Ambulance', 'Electric_Shuttle', 'Utility_Truck')),
                seating_capacity INTEGER NOT NULL CHECK(seating_capacity > 0),
                fuel_type TEXT NOT NULL DEFAULT 'Electric' CHECK(fuel_type IN ('Electric', 'Diesel', 'Petrol', 'CNG')),
                assigned_driver_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                status TEXT NOT NULL DEFAULT 'Available' CHECK(status IN ('Available', 'On_Route', 'Reserved', 'Maintenance', 'Out_Of_Service')),
                odometer_reading_km REAL NOT NULL DEFAULT 0.0 CHECK(odometer_reading_km >= 0),
                fitness_expiry_date TEXT NOT NULL,
                insurance_expiry_date TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_campus_vehicles_status ON campus_vehicles(status);")

            # 10. Transport Routes
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS transport_routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                route_code TEXT NOT NULL UNIQUE,
                route_name TEXT NOT NULL,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                scheduled_departure TEXT NOT NULL,
                frequency TEXT NOT NULL DEFAULT 'Daily' CHECK(frequency IN ('Daily', 'Weekdays', 'Hourly', 'Special_Schedule')),
                assigned_vehicle_id INTEGER NULL REFERENCES campus_vehicles(id) ON DELETE SET NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # 11. Transport Requisitions
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS transport_requisitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requisition_code TEXT NOT NULL UNIQUE,
                requested_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                purpose_or_event TEXT NOT NULL,
                destination TEXT NOT NULL,
                travel_date TEXT NOT NULL,
                departure_time TEXT NOT NULL,
                estimated_return_time TEXT NOT NULL,
                passenger_count INTEGER NOT NULL CHECK(passenger_count > 0),
                assigned_vehicle_id INTEGER NULL REFERENCES campus_vehicles(id) ON DELETE SET NULL,
                status TEXT NOT NULL DEFAULT 'Submitted' CHECK(status IN ('Submitted', 'Approved', 'Rejected', 'In_Transit', 'Completed', 'Cancelled')),
                approved_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                approval_remarks TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_transport_requisitions_date ON transport_requisitions(travel_date, status);")

            # 12. Sports Equipment
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS sports_equipment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                equipment_code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                sport_category TEXT NOT NULL CHECK(sport_category IN ('Cricket', 'Badminton', 'Football', 'Table_Tennis', 'Gym_Weights', 'Basketball', 'Volleyball', 'Chess_Carrom')),
                total_quantity INTEGER NOT NULL CHECK(total_quantity >= 0),
                available_quantity INTEGER NOT NULL CHECK(available_quantity >= 0),
                condition_status TEXT NOT NULL DEFAULT 'Good' CHECK(condition_status IN ('New', 'Good', 'Fair', 'Needs_Repair')),
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sports_equipment_cat ON sports_equipment(sport_category, is_active);")

            # 13. Sports Equipment Issuances
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS sports_equipment_issuances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                issue_code TEXT NOT NULL UNIQUE,
                equipment_id INTEGER NOT NULL REFERENCES sports_equipment(id) ON DELETE RESTRICT,
                student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity > 0),
                issued_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expected_return_at NOT NULL,
                returned_at TIMESTAMP NULL,
                return_condition TEXT NULL CHECK(return_condition IN ('Good', 'Fair', 'Damaged', 'Lost')),
                penalty_fine_paise INTEGER NOT NULL DEFAULT 0 CHECK(penalty_fine_paise >= 0),
                issued_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                status TEXT NOT NULL DEFAULT 'Issued' CHECK(status IN ('Issued', 'Returned', 'Overdue', 'Lost_or_Damaged'))
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sports_issuance_student ON sports_equipment_issuances(student_id, status);")

            # 14. Sports Facility Bookings
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS sports_facility_bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_code TEXT NOT NULL UNIQUE,
                facility_name TEXT NOT NULL CHECK(facility_name IN ('Cricket_Ground', 'Football_Field', 'Badminton_Court_A', 'Badminton_Court_B', 'Table_Tennis_Arena', 'Gymnasium_Floor', 'Basketball_Court')),
                student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                booking_date TEXT NOT NULL,
                start_slot TEXT NOT NULL,
                end_slot TEXT NOT NULL,
                player_count INTEGER NOT NULL DEFAULT 1 CHECK(player_count > 0),
                status TEXT NOT NULL DEFAULT 'Confirmed' CHECK(status IN ('Confirmed', 'Cancelled', 'Completed', 'No_Show')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sports_booking_date_fac ON sports_facility_bookings(facility_name, booking_date);")

            # 15. SoD Rules
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES (
                    'SOD_HOUSEKEEPING_SELF_INSPECTION',
                    'Housekeeping Cleaning Self-Inspection SoD Rule',
                    'A staff member who performed cleaning in an area cannot act as the supervisor who inspects and rates the cleanliness',
                    'housekeeping',
                    'housekeeping:clean',
                    'housekeeping:inspect',
                    'Strict',
                    1
                )
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES (
                    'SOD_SPORTS_EQUIPMENT_RETURN_PENALTY',
                    'Sports Equipment Loss/Damage Fine SoD Rule',
                    'The borrowing student cannot inspect their own returned equipment or waive damage fines',
                    'sports',
                    'sports:borrow',
                    'sports:assess_penalty',
                    'Strict',
                    1
                )
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 16. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 031 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "031_m42_facility_operations_maintenance_housekeeping_laundry_transport_sports", "M4.2 Facility Operations (Maintenance, Housekeeping, Laundry, Transport & Sports)", commit=False)
            applied_now.append("031_m42_facility_operations_maintenance_housekeeping_laundry_transport_sports")
            logger.info("Migration 031_m42_facility_operations_maintenance_housekeeping_laundry_transport_sports applied successfully.")


        # =========================================================================
        # MIGRATION 032: M5.1 Unified Workflow Engine, Multi-Tier Grievances, Anti-Ragging & SLA Escalations
        # =========================================================================
        if "032_m51_unified_workflow_engine_grievance_anti_ragging_and_sla_escalations" not in applied:
            logger.info("Applying Migration 032_m51_unified_workflow_engine_grievance_anti_ragging_and_sla_escalations...")

            # 1. Grievance Cases
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS grievance_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                grievance_code TEXT NOT NULL UNIQUE,
                complainant_type TEXT NOT NULL CHECK(complainant_type IN ('Student', 'Staff', 'Parent', 'Anonymous')),
                student_id INTEGER NULL REFERENCES students(id) ON DELETE SET NULL,
                category TEXT NOT NULL CHECK(category IN ('Academic_Hostel', 'Mess_Food', 'Ragging_Harassment', 'Discipline_Unfairness', 'Fee_Dispute', 'Facility_Neglect', 'Staff_Misconduct', 'Security_Safety', 'General')),
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High', 'Urgent', 'Critical')),
                current_tier TEXT NOT NULL DEFAULT 'Tier_1_Warden' CHECK(current_tier IN ('Tier_1_Warden', 'Tier_2_Dean_DSW', 'Tier_3_Disciplinary_Ombudsman')),
                status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Open', 'Under_Investigation', 'Hearing_Scheduled', 'ATR_Filed', 'Resolved', 'Escalated', 'Appealed', 'Closed')),
                assigned_officer_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                sla_deadline TEXT NOT NULL,
                is_anonymous INTEGER NOT NULL DEFAULT 0,
                anonymous_token TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP NULL
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_grievance_status_tier ON grievance_cases(status, current_tier);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_grievance_student ON grievance_cases(student_id);")

            # 2. Grievance Hearings
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS grievance_hearings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                grievance_id INTEGER NOT NULL REFERENCES grievance_cases(id) ON DELETE CASCADE,
                hearing_date TEXT NOT NULL,
                hearing_time TEXT NOT NULL,
                venue_or_meeting_link TEXT NOT NULL,
                committee_members_summary TEXT NOT NULL,
                hearing_notes TEXT DEFAULT '',
                complainant_present INTEGER NOT NULL DEFAULT 1,
                accused_present INTEGER NOT NULL DEFAULT 1,
                conducted_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_grievance_hearings_gid ON grievance_hearings(grievance_id);")

            # 3. Grievance Witness Statements
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS grievance_witness_statements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                grievance_id INTEGER NOT NULL REFERENCES grievance_cases(id) ON DELETE CASCADE,
                witness_name TEXT NOT NULL,
                witness_role TEXT NOT NULL,
                statement_text TEXT NOT NULL,
                recorded_by INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # 4. Action Taken Reports (ATR)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS grievance_action_taken_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_code TEXT NOT NULL UNIQUE,
                grievance_id INTEGER NOT NULL REFERENCES grievance_cases(id) ON DELETE CASCADE,
                investigation_findings TEXT NOT NULL,
                disciplinary_verdict TEXT NOT NULL CHECK(disciplinary_verdict IN ('Warning', 'Fine', 'Hostel_Suspension', 'Expulsion', 'Exonerated', 'Mutual_Resolution', 'Apology_Recorded')),
                fine_amount_paise INTEGER NOT NULL DEFAULT 0 CHECK(fine_amount_paise >= 0),
                action_summary TEXT NOT NULL,
                approved_by_authority INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_grievance_atr_gid ON grievance_action_taken_reports(grievance_id);")

            # 5. Grievance Appeals
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS grievance_appeals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                grievance_id INTEGER NOT NULL REFERENCES grievance_cases(id) ON DELETE CASCADE,
                appellant_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                appeal_reason TEXT NOT NULL,
                escalated_to_tier TEXT NOT NULL CHECK(escalated_to_tier IN ('Tier_2_Dean_DSW', 'Tier_3_Disciplinary_Ombudsman')),
                status TEXT NOT NULL DEFAULT 'Submitted' CHECK(status IN ('Submitted', 'Under_Review', 'Upheld', 'Overturned', 'Modified')),
                review_verdict TEXT DEFAULT '',
                reviewed_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                appealed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                decided_at TIMESTAMP NULL
            );
            """)

            # 6. Multi-Department Clearance / No Dues Requests
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS no_dues_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_code TEXT NOT NULL UNIQUE,
                student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                academic_year TEXT NOT NULL,
                reason TEXT NOT NULL CHECK(reason IN ('Graduation', 'Semester_Break', 'Hostel_Vacation', 'Program_Withdrawal', 'Room_Transfer')),
                overall_status TEXT NOT NULL DEFAULT 'Pending_Approvals' CHECK(overall_status IN ('Pending_Approvals', 'Approved', 'Rejected')),
                requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP NULL
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_no_dues_student ON no_dues_requests(student_id, overall_status);")

            # 7. No Dues Clearances (8 Departments)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS no_dues_clearances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL REFERENCES no_dues_requests(id) ON DELETE CASCADE,
                department_name TEXT NOT NULL CHECK(department_name IN ('Library', 'Mess', 'Hostel', 'Sports', 'Finance', 'Laboratory', 'Transport', 'Warden')),
                status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Cleared', 'Dues_Pending')),
                dues_amount_paise INTEGER NOT NULL DEFAULT 0 CHECK(dues_amount_paise >= 0),
                clearance_remarks TEXT DEFAULT '',
                cleared_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                cleared_at TIMESTAMP NULL,
                UNIQUE(request_id, department_name)
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_no_dues_clearance_dept ON no_dues_clearances(department_name, status);")

            # 8. Automated SLA Escalation Logs
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS sla_escalation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type TEXT NOT NULL CHECK(entity_type IN ('Complaint', 'Grievance', 'Maintenance_Task', 'Anti_Ragging')),
                entity_id INTEGER NOT NULL,
                previous_tier TEXT NOT NULL,
                escalated_to_tier TEXT NOT NULL,
                trigger_reason TEXT NOT NULL CHECK(trigger_reason IN ('SLA_Breached_Timer', 'Manual_Warden_Escalation', 'Emergency_Trigger', 'Appellant_Escalation')),
                escalated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                acknowledged_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                acknowledged_at TIMESTAMP NULL
            );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sla_escalation_entity ON sla_escalation_logs(entity_type, entity_id);")

            # 9. SoD Rules
            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES (
                    'SOD_GRIEVANCE_INVESTIGATION_VERDICT',
                    'Grievance Redressal Committee SoD Rule',
                    'The complainant or accused individual cannot act as committee officer, sign off on hearings, or file Action Taken Reports for their own case',
                    'grievance',
                    'grievance:complain',
                    'grievance:verdict',
                    'Strict',
                    1
                )
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            cursor.execute("""
                INSERT INTO separation_of_duties_rules (rule_code, rule_name, description, module, conflicting_action_a, conflicting_action_b, enforcement_level, is_active)
                VALUES (
                    'SOD_NO_DUES_SELF_CLEARANCE',
                    'Multi-Department Clearance No-Dues SoD Rule',
                    'A student or staff member requesting clearance cannot approve their own departmental clearance sign-off',
                    'clearance',
                    'clearance:request',
                    'clearance:approve',
                    'Strict',
                    1
                )
                ON CONFLICT(rule_code) DO NOTHING;
            """)

            # 10. Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 032 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "032_m51_unified_workflow_engine_grievance_anti_ragging_and_sla_escalations", "M5.1 Unified Workflow Engine, Multi-Tier Grievances & SLA Escalations", commit=False)
            applied_now.append("032_m51_unified_workflow_engine_grievance_anti_ragging_and_sla_escalations")
            logger.info("Migration 032_m51_unified_workflow_engine_grievance_anti_ragging_and_sla_escalations applied successfully.")


        # Migration 033: Master Data Management & Institutional Configuration Engine
        if "033_m13_master_data_management_and_institutional_configuration" not in applied:
            begin_migration_transaction(conn)
            logger.info("Applying Migration 033_m13_master_data_management_and_institutional_configuration...")
            cursor = conn.cursor()

            # 1. Academic Years
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS academic_years (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year_code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                is_current INTEGER NOT NULL DEFAULT 0 CHECK(is_current IN (0, 1)),
                status TEXT NOT NULL DEFAULT 'Upcoming' CHECK(status IN ('Upcoming', 'Active', 'Closed')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_academic_years_status ON academic_years(status, is_current);")

            # 2. Academic Semesters
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS academic_semesters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                academic_year_id INTEGER NOT NULL REFERENCES academic_years(id) ON DELETE RESTRICT,
                semester_code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                semester_number INTEGER NOT NULL CHECK(semester_number BETWEEN 1 AND 12),
                term_type TEXT NOT NULL CHECK(term_type IN ('Autumn', 'Spring', 'Summer', 'Winter')),
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                is_current INTEGER NOT NULL DEFAULT 0 CHECK(is_current IN (0, 1)),
                status TEXT NOT NULL DEFAULT 'Upcoming' CHECK(status IN ('Upcoming', 'Active', 'Completed')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_academic_semesters_year ON academic_semesters(academic_year_id, status);")

            # 3. Academic Programmes
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS academic_programmes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
                degree_level TEXT NOT NULL CHECK(degree_level IN ('Undergraduate', 'Postgraduate', 'Doctorate', 'Diploma')),
                duration_years INTEGER NOT NULL DEFAULT 4 CHECK(duration_years BETWEEN 1 AND 6),
                total_semesters INTEGER NOT NULL DEFAULT 8 CHECK(total_semesters BETWEEN 1 AND 12),
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_academic_programmes_dept ON academic_programmes(department_id, is_active);")

            # 4. Designations
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS designations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
                category TEXT NOT NULL CHECK(category IN ('Executive', 'Academic', 'Residential_Administration', 'Technical', 'Support', 'Security', 'Medical', 'Culinary')),
                hierarchy_level INTEGER NOT NULL DEFAULT 5 CHECK(hierarchy_level BETWEEN 1 AND 10),
                responsibility_summary TEXT DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_designations_dept ON designations(department_id, is_active);")

            # 5. Service Catalog
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS service_catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('Plumbing', 'Electrical', 'Carpentry', 'Housekeeping', 'Laundry', 'Medical', 'Transport', 'Pest_Control', 'General_Maintenance')),
                department_id INTEGER NOT NULL REFERENCES departments(id) ON DELETE RESTRICT,
                standard_sla_hours INTEGER NOT NULL DEFAULT 24 CHECK(standard_sla_hours > 0),
                unit_rate_paise INTEGER NOT NULL DEFAULT 0 CHECK(unit_rate_paise >= 0),
                description TEXT DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NULL
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_service_catalog_cat ON service_catalog(category, is_active);")

            # 6. Master Data Change Logs
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS master_data_change_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type TEXT NOT NULL CHECK(entity_type IN ('Institution', 'Campus', 'Hostel', 'Building', 'Floor', 'Room', 'Bed', 'Department', 'Academic_Year', 'Semester', 'Programme', 'Designation', 'Service', 'Vendor', 'Setting')),
                entity_id INTEGER NOT NULL,
                action TEXT NOT NULL CHECK(action IN ('CREATE', 'UPDATE', 'DEACTIVATE', 'ACTIVATE', 'ARCHIVE', 'MERGE')),
                old_values_json TEXT DEFAULT NULL,
                new_values_json TEXT NOT NULL,
                changed_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                change_reason TEXT DEFAULT '',
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mdm_change_entity ON master_data_change_logs(entity_type, entity_id);")

            # Seed Standard Academic & Operational Master Data
            cursor.execute("""
            INSERT INTO academic_years (year_code, name, start_date, end_date, is_current, status)
            VALUES 
                ('2025-26', 'Academic Year 2025-26', '2025-08-01', '2026-05-31', 0, 'Closed'),
                ('2026-27', 'Academic Year 2026-27', '2026-08-01', '2027-05-31', 1, 'Active'),
                ('2027-28', 'Academic Year 2027-28', '2027-08-01', '2028-05-31', 0, 'Upcoming')
            ON CONFLICT(year_code) DO NOTHING;
            """)

            cursor.execute("""
            INSERT INTO academic_semesters (academic_year_id, semester_code, name, semester_number, term_type, start_date, end_date, is_current, status)
            VALUES 
                (2, 'SEM-2026-AUTUMN', 'Autumn 2026 (Odd Semester)', 1, 'Autumn', '2026-08-01', '2026-12-20', 1, 'Active'),
                (2, 'SEM-2027-SPRING', 'Spring 2027 (Even Semester)', 2, 'Spring', '2027-01-05', '2027-05-31', 0, 'Upcoming')
            ON CONFLICT(semester_code) DO NOTHING;
            """)

            cursor.execute("""
            INSERT INTO academic_programmes (code, name, department_id, degree_level, duration_years, total_semesters)
            VALUES 
                ('BTECH-CSE', 'B.Tech in Computer Science & Engineering', 1, 'Undergraduate', 4, 8),
                ('BTECH-ECE', 'B.Tech in Electronics & Communication', 1, 'Undergraduate', 4, 8),
                ('BTECH-MECH', 'B.Tech in Mechanical Engineering', 1, 'Undergraduate', 4, 8),
                ('MBA-GEN', 'Master of Business Administration', 1, 'Postgraduate', 2, 4),
                ('BSC-NURS', 'B.Sc in Nursing & Health Sciences', 1, 'Undergraduate', 4, 8)
            ON CONFLICT(code) DO NOTHING;
            """)

            cursor.execute("""
            INSERT INTO designations (code, name, department_id, category, hierarchy_level, responsibility_summary)
            VALUES 
                ('CHIEF_WARDEN', 'Chief Warden', 2, 'Residential_Administration', 2, 'Overall oversight of residential welfare, wardens, discipline, and admissions.'),
                ('HOSTEL_WARDEN', 'Hostel Warden', 2, 'Residential_Administration', 3, 'Direct administrative and disciplinary control over assigned hostel building.'),
                ('ASST_WARDEN', 'Assistant Warden', 2, 'Residential_Administration', 4, 'Assists warden with daily roll-calls, curfew adherence, and student grievances.'),
                ('SR_ACCOUNTANT', 'Senior Accountant', 4, 'Executive', 3, 'Fee structure modeling, treasury receipts, bank reconciliation, and caution refunds.'),
                ('MESS_MANAGER', 'Mess Operations Manager', 6, 'Culinary', 3, 'Kitchen inventory, menu scheduling, BOM calculation, food quality, and staff rosters.'),
                ('CHIEF_SECURITY', 'Chief Security Officer', 7, 'Security', 3, 'Campus gate security, night patrol logbooks, visitor passes, and emergency drills.'),
                ('MAINT_SUPERVISOR', 'Maintenance Supervisor', 8, 'Technical', 4, 'Dispatches work orders, manages trade spares, and oversees repairs.'),
                ('SR_PLUMBER', 'Senior Plumber', 8, 'Technical', 5, 'Plumbing repairs, water tank maintenance, sanitary fitting replacement.'),
                ('SR_ELECTRICIAN', 'Senior Electrician', 8, 'Technical', 5, 'Electrical distribution maintenance, geyser repairs, generator inspections.'),
                ('MEDICAL_OFFICER', 'Resident Medical Officer', 13, 'Medical', 3, 'Outpatient clinical consultation, emergency care, infirmary sick-bay admissions.')
            ON CONFLICT(code) DO NOTHING;
            """)

            cursor.execute("""
            INSERT INTO service_catalog (service_code, name, category, department_id, standard_sla_hours, description)
            VALUES 
                ('SRV-PLUMB-LEAK', 'Water Pipe / Tap Leak Repair', 'Plumbing', 8, 12, 'Repair of leaking faucets, flush valves, exposed pipes and drainage clogs.'),
                ('SRV-ELEC-SHORT', 'Electrical Short Circuit / MCB Trip', 'Electrical', 8, 4, 'Urgent diagnosis and restoration of tripped circuit breakers and power sockets.'),
                ('SRV-ELEC-GEYSER', 'Geyser / Water Heater Repair', 'Electrical', 8, 24, 'Heating element replacement, thermostat adjustment, and power cable testing.'),
                ('SRV-CARP-DOOR', 'Door Lock / Handle / Hinge Repair', 'Carpentry', 8, 24, 'Lock cylinder replacement, door realignment, study desk and cot repair.'),
                ('SRV-CLEAN-ROOM', 'Deep Room Sanitization & Cleaning', 'Housekeeping', 8, 24, 'Floor scrubbing, cobweb removal, washroom sanitization, window glass wipe.'),
                ('SRV-PEST-CONTROL', 'Quarterly Pest Control Fumigation', 'Pest_Control', 8, 48, 'Spraying and gel treatment for cockroaches, mosquitoes, and rodents in living blocks.')
            ON CONFLICT(service_code) DO NOTHING;
            """)

            # Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 033 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "033_m13_master_data_management_and_institutional_configuration", "M1.3 Master Data Management & Institutional Configuration Engine", commit=False)
            applied_now.append("033_m13_master_data_management_and_institutional_configuration")
            logger.info("Migration 033_m13_master_data_management_and_institutional_configuration applied successfully.")

        # =========================================================================
        # MIGRATION 034: Advanced RBAC, PAM, Delegation & Security Audit History (Phase 04)
        # =========================================================================
        if "034_m14_advanced_rbac_pam_and_delegation" not in applied:
            logger.info("Applying Migration 034_m14_advanced_rbac_pam_and_delegation...")

            # 1. User Delegations (Temporary Role/Authority Delegation)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_delegations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                delegator_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                delegatee_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                role_id INTEGER REFERENCES roles(id) ON DELETE SET NULL,
                permissions_json TEXT,
                scope_type TEXT,
                scope_id TEXT,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Active',
                reason TEXT NOT NULL,
                approved_by_user_id INTEGER REFERENCES users(id),
                revoked_by_user_id INTEGER REFERENCES users(id),
                revoked_at DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_delegations_delegator ON user_delegations(delegator_user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_delegations_delegatee ON user_delegations(delegatee_user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_user_delegations_status ON user_delegations(status);")

            # 2. Temporary Access Grants (Time-bound Granular Access)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS temporary_access_grants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
                permission_id INTEGER REFERENCES permissions(id) ON DELETE CASCADE,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Active',
                granted_by_user_id INTEGER NOT NULL REFERENCES users(id),
                justification TEXT NOT NULL,
                revoked_by_user_id INTEGER REFERENCES users(id),
                revoked_at DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_temp_access_user ON temporary_access_grants(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_temp_access_status ON temporary_access_grants(status);")

            # 3. Privileged Access Logs (PAM & Break-Glass Audit)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS privileged_access_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                action TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                resource_id TEXT,
                is_break_glass INTEGER NOT NULL DEFAULT 0,
                justification TEXT NOT NULL,
                step_up_verified INTEGER NOT NULL DEFAULT 0,
                ip_address TEXT,
                user_agent TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_pam_logs_user ON privileged_access_logs(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_pam_logs_action ON privileged_access_logs(action);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_pam_logs_break_glass ON privileged_access_logs(is_break_glass);")

            # 4. Central Authorization Audit Logs (Decisions, Failures & Sensitive Access)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS authorization_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                username TEXT,
                event_type TEXT NOT NULL,
                requested_resource TEXT NOT NULL,
                requested_action TEXT NOT NULL,
                active_role TEXT,
                target_id TEXT,
                outcome TEXT NOT NULL,
                reason TEXT,
                ip_address TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_auth_audit_user ON authorization_audit_logs(user_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_auth_audit_event ON authorization_audit_logs(event_type);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_auth_audit_outcome ON authorization_audit_logs(outcome);")

            # 5. Seed New Granular Permissions
            new_perms = [
                ("delegation:create", "delegation", "Create temporary delegation of role authority"),
                ("delegation:read", "delegation", "View active and historical role delegations"),
                ("delegation:revoke", "delegation", "Revoke active delegation before expiry"),
                ("delegation.role.create", "delegation", "Create temporary role delegation"),
                ("delegation.role.read", "delegation", "View active and historical role delegations"),
                ("delegation.role.revoke", "delegation", "Revoke active role delegation"),
                ("temporary_access:grant", "temporary_access", "Grant time-bound granular access privilege"),
                ("temporary_access:read", "temporary_access", "View active temporary access grants"),
                ("temporary_access:revoke", "temporary_access", "Revoke temporary access grant"),
                ("access.temporary.grant", "temporary_access", "Grant time-bound access privilege"),
                ("access.temporary.read", "temporary_access", "View active temporary access grants"),
                ("access.temporary.revoke", "temporary_access", "Revoke temporary access grant"),
                ("pam:break_glass", "pam", "Initiate break-glass emergency administrative access"),
                ("pam:logs_read", "pam", "Inspect privileged access and break-glass event logs"),
                ("pam.access.break_glass", "pam", "Initiate emergency break-glass privileged session"),
                ("pam.logs.read", "pam", "Read privileged access management audit logs"),
                ("rbac:matrix_read", "roles", "View centralized 32-role permission matrix"),
                ("rbac:audit_read", "audit", "View authorization decisions and access security audit logs"),
                ("rbac.matrix.read", "roles", "View enterprise 32-role permission matrix"),
                ("rbac.audit.read", "audit", "View authorization decisions and access security audit logs"),
                ("sensitive:medical_read", "medical", "Access confidential resident medical and clinic records"),
                ("sensitive:grievance_read", "grievances", "Access confidential anti-ragging and witness records"),
                ("sensitive:finance_audit", "finance", "Audit raw financial ledgers and sensitive refund transactions")
            ]

            for p_name, p_mod, p_desc in new_perms:
                cursor.execute("""
                INSERT INTO permissions (name, module, description, code, display_name, action, sensitivity)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET description = excluded.description;
                """, (p_name, p_mod, p_desc, p_name, p_desc, p_name.split(":")[-1].split(".")[-1], "Sensitive" if "sensitive" in p_name or "pam" in p_name else "Standard"))

            # 6. Map new permissions to high-tier administrative roles
            role_mappings = [
                ("super_admin", ["delegation:create", "delegation:read", "delegation:revoke", "temporary_access:grant", "temporary_access:read", "temporary_access:revoke", "pam:break_glass", "pam:logs_read", "rbac:matrix_read", "rbac:audit_read", "sensitive:medical_read", "sensitive:grievance_read", "sensitive:finance_audit"]),
                ("institutional_admin", ["delegation:create", "delegation:read", "delegation:revoke", "temporary_access:grant", "temporary_access:read", "temporary_access:revoke", "pam:logs_read", "rbac:matrix_read", "rbac:audit_read", "sensitive:grievance_read"]),
                ("hostel_admin", ["delegation:create", "delegation:read", "delegation:revoke", "temporary_access:read", "rbac:matrix_read"]),
                ("warden", ["delegation:create", "delegation:read", "delegation:revoke", "temporary_access:read"]),
                ("it_admin", ["pam:logs_read", "rbac:matrix_read", "rbac:audit_read"]),
                ("auditor", ["rbac:matrix_read", "rbac:audit_read", "pam:logs_read", "sensitive:finance_audit"]),
                ("medical_officer", ["sensitive:medical_read"]),
                ("grievance_officer", ["sensitive:grievance_read"])
            ]

            for r_name, p_list in role_mappings:
                cursor.execute("SELECT id FROM roles WHERE name = ?;", (r_name,))
                r_row = cursor.fetchone()
                if r_row:
                    r_id = r_row[0]
                    for p_name in p_list:
                        cursor.execute("SELECT id FROM permissions WHERE name = ?;", (p_name,))
                        p_row = cursor.fetchone()
                        if p_row:
                            p_id = p_row[0]
                            cursor.execute("""
                            INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                            VALUES (?, ?);
                            """, (r_id, p_id))

            # 7. Seed baseline sample records
            # Find super_admin, warden, and assistant_warden IDs
            cursor.execute("SELECT id FROM users WHERE username = 'superadmin' LIMIT 1;")
            sa_user = cursor.fetchone()
            sa_id = sa_user[0] if sa_user else 1

            cursor.execute("SELECT id FROM users WHERE username = 'warden' LIMIT 1;")
            w_user = cursor.fetchone()
            w_id = w_user[0] if w_user else 3

            cursor.execute("SELECT id FROM users WHERE username = 'asstwarden' LIMIT 1;")
            aw_user = cursor.fetchone()
            aw_id = aw_user[0] if aw_user else 4

            cursor.execute("SELECT id FROM roles WHERE name = 'warden' LIMIT 1;")
            w_role = cursor.fetchone()
            w_role_id = w_role[0] if w_role else 3

            # Seed sample delegation: Chief Warden delegates leave approval to Assistant Warden
            cursor.execute("""
            INSERT OR IGNORE INTO user_delegations (id, delegator_user_id, delegatee_user_id, role_id, scope_type, scope_id, start_date, end_date, status, reason, approved_by_user_id)
            VALUES (1, ?, ?, ?, 'hostel', '1', '2026-11-15 00:00:00', '2026-11-30 23:59:59', 'Active', 'Official warden leave delegation for inspection cycle', ?)
            ON CONFLICT(id) DO NOTHING;
            """, (w_id, aw_id, w_role_id, sa_id))

            # Seed sample privileged access log
            cursor.execute("""
            INSERT OR IGNORE INTO privileged_access_logs (id, user_id, action, resource_type, resource_id, is_break_glass, justification, step_up_verified, ip_address)
            VALUES (1, ?, 'ELEVATED_CONFIG_AUDIT', 'SYSTEM_SETTINGS', 'ALL', 0, 'Routine Phase 04 Security Configuration Review', 1, '127.0.0.1')
            ON CONFLICT(id) DO NOTHING;
            """, (sa_id,))

            # Seed baseline authorization audit log
            cursor.execute("""
            INSERT OR IGNORE INTO authorization_audit_logs (id, user_id, username, event_type, requested_resource, requested_action, active_role, outcome, reason, ip_address)
            VALUES (1, ?, 'superadmin', 'AUTH_SUCCESS', 'api/v1/admin/settings', 'READ', 'super_admin', 'ALLOW', 'Authorized administrative access', '127.0.0.1')
            ON CONFLICT(id) DO NOTHING;
            """, (sa_id,))

            # Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 034 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "034_m14_advanced_rbac_pam_and_delegation", "M1.4 Advanced RBAC, PAM, Delegation & Security Audit History", commit=False)
            applied_now.append("034_m14_advanced_rbac_pam_and_delegation")
            logger.info("Migration 034_m14_advanced_rbac_pam_and_delegation applied successfully.")

        # -------------------------------------------------------------
        # Migration 035: M1.5 Multi-Institution, Multi-Campus & Multi-Hostel Architecture
        # -------------------------------------------------------------
        if "035_m15_multi_institution_campus_hostel" not in applied:
            logger.info("Applying Migration 035_m15_multi_institution_campus_hostel...")

            # 1. Enhance institutions table with institution_type, registration_number, status, operating_status
            inst_cols = [c[1] for c in cursor.execute("PRAGMA table_info(institutions);").fetchall()]
            if "institution_type" not in inst_cols:
                cursor.execute("ALTER TABLE institutions ADD COLUMN institution_type TEXT DEFAULT 'University';")
            if "registration_number" not in inst_cols:
                cursor.execute("ALTER TABLE institutions ADD COLUMN registration_number TEXT DEFAULT 'REG-UNIV-1985-001';")
            if "status" not in inst_cols:
                cursor.execute("ALTER TABLE institutions ADD COLUMN status TEXT DEFAULT 'Active';")
            if "operating_status" not in inst_cols:
                cursor.execute("ALTER TABLE institutions ADD COLUMN operating_status TEXT DEFAULT 'Active';")

            # 2. Enhance campuses table with description, geographical_location, capacity
            campus_cols = [c[1] for c in cursor.execute("PRAGMA table_info(campuses);").fetchall()]
            if "description" not in campus_cols:
                cursor.execute("ALTER TABLE campuses ADD COLUMN description TEXT DEFAULT '';")
            if "geographical_location" not in campus_cols:
                cursor.execute("ALTER TABLE campuses ADD COLUMN geographical_location TEXT DEFAULT '';")
            if "capacity" not in campus_cols:
                cursor.execute("ALTER TABLE campuses ADD COLUMN capacity INTEGER DEFAULT 0;")

            # 3. Ensure all hostels have non-null institution_id and campus_id (specifically hostel 91)
            cursor.execute("UPDATE hostels SET institution_id = 1, campus_id = 1 WHERE id = 91 AND (institution_id IS NULL OR campus_id IS NULL);")

            # 4. Enhance students table with explicit institution_id
            stud_cols = [c[1] for c in cursor.execute("PRAGMA table_info(students);").fetchall()]
            if "institution_id" not in stud_cols:
                cursor.execute("ALTER TABLE students ADD COLUMN institution_id INTEGER REFERENCES institutions(id);")
                cursor.execute("UPDATE students SET institution_id = 1 WHERE institution_id IS NULL;")

            # 5. Create institutional_documents table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS institutional_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                institution_id INTEGER NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
                campus_id INTEGER REFERENCES campuses(id) ON DELETE SET NULL,
                hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                document_type TEXT NOT NULL,
                title TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER DEFAULT 0,
                mime_type TEXT DEFAULT 'application/pdf',
                version TEXT DEFAULT '1.0',
                verification_status TEXT DEFAULT 'Verified' CHECK(verification_status IN ('Pending', 'Verified', 'Rejected', 'Expired')),
                expiry_date TEXT,
                uploaded_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                verified_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # 6. Create institutional_transfers table (student & staff transfers across hostels, campuses, institutions)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS institutional_transfers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transfer_type TEXT NOT NULL CHECK(transfer_type IN ('student_hostel', 'student_campus', 'student_institution', 'staff_reassignment')),
                student_id INTEGER REFERENCES students(id) ON DELETE SET NULL,
                staff_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                from_institution_id INTEGER REFERENCES institutions(id) ON DELETE SET NULL,
                to_institution_id INTEGER REFERENCES institutions(id) ON DELETE SET NULL,
                from_campus_id INTEGER REFERENCES campuses(id) ON DELETE SET NULL,
                to_campus_id INTEGER REFERENCES campuses(id) ON DELETE SET NULL,
                from_hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                to_hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                from_bed_id INTEGER REFERENCES beds(id) ON DELETE SET NULL,
                to_bed_id INTEGER REFERENCES beds(id) ON DELETE SET NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected', 'Completed', 'Cancelled')),
                approval_step INTEGER DEFAULT 1,
                requested_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                reviewed_at TEXT,
                effective_date TEXT,
                remarks TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # Indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inst_doc_scope ON institutional_documents (institution_id, campus_id, hostel_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inst_trans_status ON institutional_transfers (status, transfer_type);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inst_trans_student ON institutional_transfers (student_id);")

            # 7. Seed secondary institution and campus to support multi-institution operation
            cursor.execute("""
            INSERT OR IGNORE INTO institutions (
                id, name, code, legal_name, established_year, affiliation, website,
                contact_email, contact_phone, address, city, state, country, postal_code,
                timezone, academic_year_start, academic_year_end, currency, is_active,
                institution_type, registration_number, status, operating_status
            ) VALUES (
                2, 'Apex Institute of Technology & Sciences', 'AITS-02', 'Apex Educational Foundation Trust',
                1998, 'National Board of Technical Accreditation', 'https://apex.edu.in',
                'registrar@apex.edu.in', '+91-11-29876543', 'Apex Knowledge City, Sector 62',
                'Noida', 'Uttar Pradesh', 'India', '201309',
                'Asia/Kolkata', '08-01', '07-31', 'INR', 1,
                'Engineering & Technology Institute', 'REG-AITS-1998-042', 'Active', 'Active'
            );
            """)

            # Seed campus for Institution 2
            cursor.execute("""
            INSERT OR IGNORE INTO campuses (
                id, institution_id, name, code, address, city, state, country,
                postal_code, contact_person, contact_email, contact_phone,
                operating_status, is_active, description, capacity
            ) VALUES (
                5, 2, 'Apex Technology Campus', 'ATC-01', 'Sector 62, Institutional Area', 'Noida', 'Uttar Pradesh', 'India',
                '201309', 'Dr. Sunil K. Sharma', 'campus.admin@apex.edu.in', '+91-11-29876501',
                'Active', 1, 'Main technology, research, and residential campus for Apex Institute', 450
            );
            """)

            # Seed hostel for Institution 2 (hostel id 4)
            cursor.execute("""
            INSERT OR IGNORE INTO hostels (
                id, institution_id, campus_id, name, code, hostel_type, address,
                contact_phone, contact_email, is_active, category, curfew_time,
                visitor_hours, mess_type, amenities, rules_policies
            ) VALUES (
                4, 2, 5, 'Dr. A.P.J. Abdul Kalam Hostel', 'AKH-01', 'Boys',
                'Block B, Apex Technology Campus, Sector 62',
                '+91-11-29876520', 'kalam.hostel@apex.edu.in', 1, 'General',
                '22:30', '16:00 - 19:30', 'Veg and Non-Veg',
                '["High-Speed Wi-Fi", "Study Lounge", "Gymnasium", "Cafeteria", "Solar Water Heating"]',
                'Mandatory biometric entry, strict anti-ragging compliance, quiet hours 23:00-06:00'
            );
            """)

            # Seed sample institutional document
            cursor.execute("""
            INSERT OR IGNORE INTO institutional_documents (
                id, institution_id, campus_id, hostel_id, document_type, title,
                file_path, file_size, mime_type, version, verification_status, expiry_date, notes
            ) VALUES (
                1, 1, 1, 1, 'Fire_Safety', 'Rabindranath Tagore Hostel Annual Fire Safety Certificate',
                '/docs/compliance/fire_safety_rth_2026.pdf', 1450200, 'application/pdf', '2026.1', 'Verified',
                '2027-11-30', 'Certified by Delhi Fire Service Directorate under Code DFS/HQ/2026/892'
            );
            """)

            # Seed granular permissions for multi-institution management
            new_perms = [
                ("institution:create", "institutions", "Register and onboard new institutions"),
                ("institution:update", "institutions", "Edit institution profiles and legal records"),
                ("institution:status", "institutions", "Activate, suspend, or archive institutions"),
                ("institution:delete", "institutions", "Decommission institutions with zero-loss checks"),
                ("campus:create", "campuses", "Create new campuses under institutions"),
                ("campus:update", "campuses", "Update campus parameters, capacity, and contact info"),
                ("campus:delete", "campuses", "Decommission empty campuses"),
                ("hostel:create", "hostels", "Create new hostel residential facilities"),
                ("hostel:update", "hostels", "Update hostel rules, curfews, and categories"),
                ("hostel:delete", "hostels", "Decommission empty hostel facilities"),
                ("transfer:create", "transfers", "Initiate student or staff campus/hostel transfers"),
                ("transfer:approve", "transfers", "Approve or reject campus/hostel transfers"),
                ("document:create", "documents", "Upload and version institutional compliance documents"),
                ("document:verify", "documents", "Verify and approve institutional documents")
            ]

            for p_name, p_mod, p_desc in new_perms:
                cursor.execute("""
                INSERT INTO permissions (name, module, description, code, display_name, action, sensitivity)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET description = excluded.description;
                """, (p_name, p_mod, p_desc, p_name, p_desc, p_name.split(":")[-1], "Standard"))

            # Grant permissions to super_admin and institutional_admin
            for role_name in ["super_admin", "institutional_admin"]:
                cursor.execute("SELECT id FROM roles WHERE name = ?;", (role_name,))
                r_row = cursor.fetchone()
                if r_row:
                    r_id = r_row[0]
                    for p_name, _, _ in new_perms:
                        cursor.execute("SELECT id FROM permissions WHERE name = ?;", (p_name,))
                        p_row = cursor.fetchone()
                        if p_row:
                            cursor.execute("INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES (?, ?);", (r_id, p_row[0]))

            # Foreign key validation
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 035 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "035_m15_multi_institution_campus_hostel", "M1.5 Multi-Institution, Multi-Campus & Multi-Hostel Architecture", commit=False)
            applied_now.append("035_m15_multi_institution_campus_hostel")
            logger.info("Migration 035_m15_multi_institution_campus_hostel applied successfully.")

        # Migration 036: M2.1 Complete Admission, Application & Enrollment Management Lifecycle
        if "036_m21_complete_admission_enrollment_lifecycle" not in applied:
            logger.info("Applying Migration 036_m21_complete_admission_enrollment_lifecycle...")

            # 1. Create admission_cycles table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admission_cycles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cycle_code TEXT NOT NULL UNIQUE,
                    cycle_name TEXT NOT NULL,
                    institution_id INTEGER NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
                    campus_id INTEGER NULL REFERENCES campuses(id) ON DELETE SET NULL,
                    academic_year TEXT NOT NULL,
                    application_open_date DATE NOT NULL,
                    application_close_date DATE NOT NULL,
                    admission_start_date DATE NOT NULL,
                    admission_end_date DATE NOT NULL,
                    applicable_programmes TEXT DEFAULT '["All"]',
                    eligible_hostels TEXT DEFAULT '["All"]',
                    available_capacity INTEGER NOT NULL DEFAULT 100,
                    application_fee_amount REAL NOT NULL DEFAULT 500.0,
                    eligibility_requirements TEXT DEFAULT '{}',
                    required_documents TEXT DEFAULT '["photograph", "identity_proof", "academic_certificate", "address_proof"]',
                    selection_rules TEXT DEFAULT '{}',
                    offer_validity_days INTEGER NOT NULL DEFAULT 7,
                    status TEXT NOT NULL DEFAULT 'Open' CHECK(status IN ('Draft', 'Scheduled', 'Open', 'Paused', 'Closed', 'Archived')),
                    created_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_admission_cycles_inst ON admission_cycles(institution_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_admission_cycles_dates ON admission_cycles(application_open_date, application_close_date);")

            # 2. Add columns to admission_applications if not exists
            app_cols = [c[1] for c in cursor.execute("PRAGMA table_info(admission_applications);").fetchall()]
            new_app_cols = [
                ("cycle_id", "INTEGER NULL REFERENCES admission_cycles(id) ON DELETE SET NULL"),
                ("institution_id", "INTEGER NULL REFERENCES institutions(id) ON DELETE SET NULL"),
                ("campus_id", "INTEGER NULL REFERENCES campuses(id) ON DELETE SET NULL"),
                ("date_of_birth", "TEXT NULL"),
                ("nationality", "TEXT DEFAULT 'Indian'"),
                ("previous_institution", "TEXT NULL"),
                ("previous_qualification", "TEXT NULL"),
                ("course_applied", "TEXT NULL"),
                ("guardian_relation", "TEXT DEFAULT 'Parent'"),
                ("guardian_email", "TEXT NULL"),
                ("emergency_contact_name", "TEXT NULL"),
                ("emergency_contact_phone", "TEXT NULL"),
                ("special_requirements", "TEXT NULL"),
                ("eligibility_status", "TEXT DEFAULT 'Pending'"),
                ("eligibility_notes", "TEXT NULL"),
                ("offer_expiry_date", "DATE NULL"),
                ("offer_declined_at", "TIMESTAMP NULL"),
                ("offer_decline_reason", "TEXT NULL"),
                ("withdrawn_at", "TIMESTAMP NULL"),
                ("withdraw_reason", "TEXT NULL"),
                ("application_fee_status", "TEXT DEFAULT 'Unpaid'"),
                ("application_fee_paid_at", "TIMESTAMP NULL"),
                ("application_fee_receipt_no", "TEXT NULL"),
                ("duplicate_flag", "BOOLEAN DEFAULT 0"),
                ("duplicate_review_notes", "TEXT NULL"),
            ]
            for col_name, col_def in new_app_cols:
                if col_name not in app_cols:
                    cursor.execute(f"ALTER TABLE admission_applications ADD COLUMN {col_name} {col_def};")

            # 3. Create admission_documents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admission_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    application_id INTEGER NOT NULL REFERENCES admission_applications(id) ON DELETE CASCADE,
                    document_type TEXT NOT NULL,
                    document_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_size INTEGER DEFAULT 0,
                    mime_type TEXT DEFAULT 'application/pdf',
                    file_hash_sha256 TEXT NULL,
                    verification_status TEXT NOT NULL DEFAULT 'Submitted' CHECK(verification_status IN ('Not_Submitted', 'Submitted', 'Under_Review', 'Verified', 'Rejected', 'Resubmission_Required')),
                    rejection_reason TEXT NULL,
                    verification_remarks TEXT NULL,
                    verified_by INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    verified_at TIMESTAMP NULL,
                    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_adm_docs_app ON admission_documents(application_id, verification_status);")

            # 4. Create admission_merit_reviews table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admission_merit_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    application_id INTEGER NOT NULL REFERENCES admission_applications(id) ON DELETE CASCADE,
                    reviewer_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    score REAL NOT NULL DEFAULT 0.0,
                    decision TEXT NOT NULL CHECK(decision IN ('Shortlist', 'Select', 'Waitlist', 'Reject')),
                    remarks TEXT NULL,
                    reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_adm_reviews_app ON admission_merit_reviews(application_id);")

            # 5. Seed default active admission cycle for Institution 1
            existing_cycle = cursor.execute("SELECT id FROM admission_cycles WHERE cycle_code = 'ADM-CYC-2026-01';").fetchone()
            if not existing_cycle:
                cursor.execute("""
                    INSERT INTO admission_cycles (
                        cycle_code, cycle_name, institution_id, campus_id, academic_year,
                        application_open_date, application_close_date,
                        admission_start_date, admission_end_date,
                        applicable_programmes, eligible_hostels, available_capacity,
                        application_fee_amount, status
                    ) VALUES (
                        'ADM-CYC-2026-01', 'Academic Year 2026-2027 General Admission',
                        1, 1, '2026-2027',
                        '2026-01-01', '2026-12-31',
                        '2026-07-01', '2026-12-31',
                        '["Computer Science", "Electronics", "Mechanical", "Civil", "AI-DS"]',
                        '["Rabindranath Tagore Boys Hostel", "Sarojini Naidu Girls Hostel", "Mother Teresa Girls Hostel"]',
                        150, 500.0, 'Open'
                    );
                """)

            # Backfill existing admission_applications to cycle 1 and institution 1
            cursor.execute("UPDATE admission_applications SET cycle_id = 1, institution_id = 1, campus_id = 1 WHERE cycle_id IS NULL;")

            # 6. Verify foreign key integrity
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 036 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            record_migration(conn, "036_m21_complete_admission_enrollment_lifecycle", "M2.1 Complete Admission, Application & Enrollment Management Lifecycle", commit=False)
            applied_now.append("036_m21_complete_admission_enrollment_lifecycle")
            logger.info("Migration 036_m21_complete_admission_enrollment_lifecycle applied successfully.")

        # Migration 037: M2.2 Advanced Student Lifecycle, Academic Progression & Exit Management
        if "037_m22_student_lifecycle_progression_exit" not in applied:
            logger.info("Applying Migration 037_m22_student_lifecycle_progression_exit...")

            # 1. Expand students table status CHECK constraint and add campus_id
            cursor.execute("PRAGMA foreign_keys = OFF;")
            cursor.execute("""
                CREATE TABLE students_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    user_id INTEGER UNIQUE REFERENCES users(id) ON DELETE SET NULL,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    phone TEXT NOT NULL,
                    gender TEXT NOT NULL CHECK(gender IN ('Male', 'Female', 'Other')),
                    date_of_birth TEXT,
                    blood_group TEXT,
                    branch TEXT NOT NULL,
                    academic_year TEXT NOT NULL,
                    semester INTEGER DEFAULT 1,
                    address TEXT,
                    admission_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN (
                        'Applicant', 'Admitted', 'Enrolled', 'Active', 'On Leave', 
                        'Academic Hold', 'Suspended', 'Transferred', 'Programme Changed', 
                        'Graduated', 'Withdrawn', 'Expelled', 'Deceased', 'Alumni', 'Pending'
                    )),
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now')),
                    course TEXT DEFAULT 'B.Tech',
                    permanent_address TEXT DEFAULT '',
                    current_address TEXT DEFAULT '',
                    city TEXT DEFAULT '',
                    state TEXT DEFAULT '',
                    postal_code TEXT DEFAULT '',
                    country TEXT DEFAULT 'India',
                    guardian_name TEXT DEFAULT '',
                    guardian_relation TEXT DEFAULT 'Parent',
                    guardian_phone TEXT DEFAULT '',
                    guardian_email TEXT DEFAULT '',
                    emergency_contact_name TEXT DEFAULT '',
                    emergency_contact_phone TEXT DEFAULT '',
                    institution_id INTEGER REFERENCES institutions(id),
                    campus_id INTEGER REFERENCES campuses(id) ON DELETE SET NULL
                );
            """)

            cursor.execute("""
                INSERT INTO students_v2 (
                    id, student_id, user_id, first_name, last_name, email, phone, gender,
                    date_of_birth, blood_group, branch, academic_year, semester, address,
                    admission_date, status, created_at, updated_at, course, permanent_address,
                    current_address, city, state, postal_code, country, guardian_name,
                    guardian_relation, guardian_phone, guardian_email, emergency_contact_name,
                    emergency_contact_phone, institution_id, campus_id
                )
                SELECT 
                    id, student_id, user_id, first_name, last_name, email, phone, gender,
                    date_of_birth, blood_group, branch, academic_year, semester, address,
                    admission_date, status, created_at, updated_at, course, permanent_address,
                    current_address, city, state, postal_code, country, guardian_name,
                    guardian_relation, guardian_phone, guardian_email, emergency_contact_name,
                    emergency_contact_phone, COALESCE(institution_id, 1), 1
                FROM students;
            """)

            cursor.execute("DROP TABLE students;")
            cursor.execute("ALTER TABLE students_v2 RENAME TO students;")

            # Recreate indices on students
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_inst ON students(institution_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_campus ON students(campus_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_status ON students(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_roll ON students(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_students_email ON students(email);")

            # 2. Student Status History Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_status_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    previous_status TEXT,
                    new_status TEXT NOT NULL,
                    effective_date DATE NOT NULL,
                    reason TEXT NOT NULL,
                    changed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    remarks TEXT,
                    supporting_document_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ssh_student ON student_status_history(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ssh_status ON student_status_history(new_status);")

            # 3. Promotion Batches Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS promotion_batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_code TEXT NOT NULL UNIQUE,
                    institution_id INTEGER NOT NULL DEFAULT 1 REFERENCES institutions(id) ON DELETE RESTRICT,
                    campus_id INTEGER NULL REFERENCES campuses(id) ON DELETE SET NULL,
                    department_id INTEGER NULL,
                    programme_id INTEGER NULL REFERENCES academic_programmes(id) ON DELETE SET NULL,
                    from_academic_year TEXT NOT NULL,
                    to_academic_year TEXT NOT NULL,
                    from_semester INTEGER NOT NULL,
                    to_semester INTEGER NOT NULL,
                    total_candidates INTEGER NOT NULL DEFAULT 0,
                    promoted_count INTEGER NOT NULL DEFAULT 0,
                    ineligible_count INTEGER NOT NULL DEFAULT 0,
                    hold_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN ('Draft', 'Previewed', 'Executed', 'Rolled_Back')),
                    preview_data_json TEXT DEFAULT '[]',
                    execution_summary_json TEXT DEFAULT '{}',
                    executed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    executed_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_pb_inst ON promotion_batches(institution_id, status);")

            # 4. Student Academic Progression History Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_progression_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    batch_id INTEGER NULL REFERENCES promotion_batches(id) ON DELETE SET NULL,
                    previous_academic_year TEXT,
                    new_academic_year TEXT NOT NULL,
                    previous_semester INTEGER,
                    new_semester INTEGER NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN (
                        'Promoted', 'Repeated_Semester', 'Repeated_Year', 'Academic_Hold', 
                        'Programme_Completed', 'Progression_Exception'
                    )),
                    effective_date DATE NOT NULL,
                    decision_maker_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    credits_completed REAL DEFAULT 0.0,
                    gpa_score REAL DEFAULT 0.0,
                    remarks TEXT,
                    supporting_references TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sph_student ON student_progression_history(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sph_decision ON student_progression_history(decision);")

            # 5. Student Transfers Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_transfers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transfer_number TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    transfer_type TEXT NOT NULL CHECK(transfer_type IN ('Campus', 'Department', 'Programme', 'Hostel', 'Institution')),
                    from_institution_id INTEGER REFERENCES institutions(id) ON DELETE SET NULL,
                    to_institution_id INTEGER REFERENCES institutions(id) ON DELETE SET NULL,
                    from_campus_id INTEGER REFERENCES campuses(id) ON DELETE SET NULL,
                    to_campus_id INTEGER REFERENCES campuses(id) ON DELETE SET NULL,
                    from_department_id INTEGER,
                    to_department_id INTEGER,
                    from_programme_id INTEGER REFERENCES academic_programmes(id) ON DELETE SET NULL,
                    to_programme_id INTEGER REFERENCES academic_programmes(id) ON DELETE SET NULL,
                    from_hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                    to_hostel_id INTEGER REFERENCES hostels(id) ON DELETE SET NULL,
                    from_bed_id INTEGER REFERENCES beds(id) ON DELETE SET NULL,
                    to_bed_id INTEGER REFERENCES beds(id) ON DELETE SET NULL,
                    reason TEXT NOT NULL,
                    requested_effective_date DATE NOT NULL,
                    supporting_documents_json TEXT DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected', 'Completed', 'Cancelled')),
                    approval_step TEXT DEFAULT 'Initial_Review',
                    requested_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    reviewed_at TIMESTAMP,
                    completion_date DATE,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_st_student ON student_transfers(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_st_status ON student_transfers(status);")

            # 6. Student Programme Changes Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_programme_changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_number TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    from_programme_id INTEGER REFERENCES academic_programmes(id) ON DELETE SET NULL,
                    to_programme_id INTEGER NOT NULL REFERENCES academic_programmes(id) ON DELETE RESTRICT,
                    from_branch TEXT,
                    to_branch TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    eligibility_status TEXT DEFAULT 'Pending' CHECK(eligibility_status IN ('Pending', 'Eligible', 'Ineligible')),
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected', 'Completed', 'Cancelled')),
                    requested_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    effective_date DATE,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_spc_student ON student_programme_changes(student_id);")

            # 7. Student Academic Interruptions & Rejoining Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_academic_interruptions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    interruption_number TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    interruption_type TEXT NOT NULL CHECK(interruption_type IN ('Medical', 'Personal', 'Approved_Academic_Break', 'Institutional_Leave', 'Other')),
                    start_date DATE NOT NULL,
                    expected_return_date DATE NOT NULL,
                    actual_return_date DATE,
                    reason TEXT NOT NULL,
                    supporting_document_url TEXT,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Active', 'Rejoining_Requested', 'Rejoined', 'Rejected', 'Cancelled')),
                    academic_impact_notes TEXT,
                    requested_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    rejoining_requested_at TIMESTAMP,
                    rejoining_approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    rejoining_approved_at TIMESTAMP,
                    revised_semester INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sai_student ON student_academic_interruptions(student_id);")

            # 8. Student Exit & Clearance Records Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_exit_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exit_number TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    exit_type TEXT NOT NULL CHECK(exit_type IN (
                        'Voluntary_Withdrawal', 'Admission_Cancellation', 'Institution_Initiated', 
                        'Expulsion', 'Transfer_Out', 'Programme_Discontinuation', 'Graduation', 'Deceased'
                    )),
                    reason TEXT NOT NULL,
                    initiated_by TEXT NOT NULL CHECK(initiated_by IN ('Student', 'Institution', 'Guardian', 'Disciplinary_Committee')),
                    effective_date DATE NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Initiated' CHECK(status IN ('Initiated', 'Under_Clearance', 'Clearance_Completed', 'Approved', 'Completed', 'Rejected', 'Cancelled')),
                    hostel_clearance_status TEXT DEFAULT 'Pending' CHECK(hostel_clearance_status IN ('Pending', 'Cleared', 'Waived')),
                    finance_clearance_status TEXT DEFAULT 'Pending' CHECK(finance_clearance_status IN ('Pending', 'Cleared', 'Waived')),
                    inventory_clearance_status TEXT DEFAULT 'Pending' CHECK(inventory_clearance_status IN ('Pending', 'Cleared', 'Waived')),
                    library_clearance_status TEXT DEFAULT 'Pending' CHECK(library_clearance_status IN ('Pending', 'Cleared', 'Waived')),
                    security_clearance_status TEXT DEFAULT 'Pending' CHECK(security_clearance_status IN ('Pending', 'Cleared', 'Waived')),
                    all_clearances_completed INTEGER NOT NULL DEFAULT 0,
                    final_approved_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    final_approved_at TIMESTAMP,
                    exit_documentation_ref TEXT,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ser_student ON student_exit_records(student_id);")

            # 9. Chronological Student Lifecycle Events Timeline Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_lifecycle_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    event_type TEXT NOT NULL,
                    event_date DATE NOT NULL,
                    previous_value TEXT,
                    new_value TEXT,
                    actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    actor_role TEXT,
                    reference_table TEXT,
                    reference_id TEXT,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sle_student ON student_lifecycle_events(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sle_date ON student_lifecycle_events(event_date);")

            # Seed initial Enrollment timeline event for existing students if not already present
            cursor.execute("""
                INSERT INTO student_lifecycle_events (student_id, event_type, event_date, new_value, actor_role, remarks)
                SELECT id, 'Enrollment', COALESCE(admission_date, '2026-08-01'), status, 'admission_officer', 'Initial student admission and institutional onboarding'
                FROM students
                WHERE id NOT IN (SELECT student_id FROM student_lifecycle_events WHERE event_type = 'Enrollment');
            """)

            # Verify foreign key integrity
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 037 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            cursor.execute("PRAGMA foreign_keys = ON;")
            record_migration(conn, "037_m22_student_lifecycle_progression_exit", "M2.2 Advanced Student Lifecycle, Academic Progression & Exit Management", commit=False)
            applied_now.append("037_m22_student_lifecycle_progression_exit")
            logger.info("Migration 037_m22_student_lifecycle_progression_exit applied successfully.")

        # Migration 038: M3.1 Advanced Room, Bed, Infrastructure & Facility Management
        if "038_m31_advanced_infrastructure_facility_management" not in applied:
            logger.info("Applying Migration 038_m31_advanced_infrastructure_facility_management...")
            cursor.execute("PRAGMA foreign_keys = OFF;")

            # 1. Update rooms table schema (expand status CHECK constraint, add code, accessibility, occupancy_type, special_purpose)
            cursor.execute("""
                CREATE TABLE rooms_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    floor_id INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
                    room_number TEXT NOT NULL,
                    room_type TEXT NOT NULL CHECK(room_type IN ('Single', 'Double', 'Triple', 'Dormitory')),
                    capacity INTEGER NOT NULL CHECK(capacity BETWEEN 1 AND 10),
                    base_fee REAL NOT NULL CHECK(base_fee >= 0),
                    status TEXT NOT NULL DEFAULT 'Available' CHECK(status IN (
                        'Available', 'Partially_Occupied', 'Full', 'Maintenance', 
                        'Under Maintenance', 'Blocked', 'Decommissioned', 'Out of Service'
                    )),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    maintenance_status TEXT NOT NULL DEFAULT 'Operational',
                    condition_rating TEXT DEFAULT 'Good',
                    amenities TEXT DEFAULT '[]',
                    is_ac INTEGER NOT NULL DEFAULT 0,
                    attached_washroom INTEGER NOT NULL DEFAULT 0,
                    code TEXT NULL,
                    accessibility_type TEXT DEFAULT 'Standard' CHECK(accessibility_type IN ('Standard', 'Wheelchair_Accessible', 'Ground_Floor_Priority', 'Sensory_Adapted')),
                    occupancy_type TEXT DEFAULT 'General' CHECK(occupancy_type IN ('General', 'Single_Occupancy', 'Shared', 'Special_Needs', 'Guest_Faculty', 'Quarantine')),
                    special_purpose TEXT NULL,
                    UNIQUE(floor_id, room_number)
                );
            """)

            cursor.execute("""
                INSERT INTO rooms_v2 (
                    id, floor_id, room_number, room_type, capacity, base_fee, status, is_active, 
                    created_at, updated_at, maintenance_status, condition_rating, amenities, is_ac, attached_washroom,
                    code, accessibility_type, occupancy_type, special_purpose
                )
                SELECT 
                    id, floor_id, room_number, room_type, capacity, base_fee, status, is_active, 
                    created_at, updated_at, maintenance_status, condition_rating, amenities, is_ac, attached_washroom,
                    'RM-' || room_number, 'Standard', 'General', NULL
                FROM rooms;
            """)

            cursor.execute("DROP TABLE rooms;")
            cursor.execute("ALTER TABLE rooms_v2 RENAME TO rooms;")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_rooms_floor ON rooms(floor_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_rooms_status ON rooms(status);")

            # 2. Update beds table schema (expand status CHECK constraint, add bed_code, bed_category, bed_condition)
            cursor.execute("""
                CREATE TABLE beds_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                    bed_number TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Available' CHECK(status IN (
                        'Available', 'Occupied', 'Maintenance', 'Under Maintenance', 
                        'Reserved', 'Blocked', 'Out of Service', 'Temporarily Unavailable'
                    )),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    maintenance_status TEXT NOT NULL DEFAULT 'Operational',
                    monthly_rate REAL DEFAULT 0.0,
                    bed_code TEXT NULL,
                    bed_category TEXT DEFAULT 'Standard' CHECK(bed_category IN ('Standard', 'Bunk_Lower', 'Bunk_Upper', 'Single_Cot', 'Orthopedic', 'Special_Access')),
                    bed_condition TEXT DEFAULT 'Good' CHECK(bed_condition IN ('Excellent', 'Good', 'Fair', 'Poor', 'Damaged', 'Under_Repair')),
                    UNIQUE(room_id, bed_number)
                );
            """)

            cursor.execute("""
                INSERT INTO beds_v2 (
                    id, room_id, bed_number, status, created_at, updated_at, is_active, 
                    maintenance_status, monthly_rate, bed_code, bed_category, bed_condition
                )
                SELECT 
                    id, room_id, bed_number, status, created_at, updated_at, is_active, 
                    maintenance_status, monthly_rate, 'BED-' || id, 'Standard', 'Good'
                FROM beds;
            """)

            cursor.execute("DROP TABLE beds;")
            cursor.execute("ALTER TABLE beds_v2 RENAME TO beds;")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_beds_room ON beds(room_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_beds_status ON beds(status);")

            # Recreate partial unique index on room_allocations
            cursor.execute("DROP INDEX IF EXISTS uq_active_bed_allocation;")
            cursor.execute("""
                CREATE UNIQUE INDEX uq_active_bed_allocation 
                ON room_allocations(bed_id) 
                WHERE allocation_status = 'Active';
            """)

            # 3. Create infrastructure_categories
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS infrastructure_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            categories = [
                ("HOSTEL", "Hostel Facilities", "Student residential accommodations and dormitories"),
                ("ACADEMIC", "Academic Buildings", "Lecture halls, classrooms, laboratories, and departmental offices"),
                ("ADMIN", "Administrative Buildings", "Central administration, registrar, and dean offices"),
                ("DINING", "Dining Facilities", "Central mess halls, cafeterias, and food courts"),
                ("MEDICAL", "Medical Facilities", "Campus health center, infirmary, and pharmacy"),
                ("SPORTS", "Sports Facilities", "Gymnasiums, indoor sports complex, and sports arenas"),
                ("RECREATION", "Recreation Facilities", "Student activity center, music club, and hobby rooms"),
                ("UTILITY", "Utility Buildings", "Power substations, water treatment plants, and maintenance depots"),
                ("COMMON_AREA", "Common Areas", "Study gazebos, courtyards, and open-air amphitheatres"),
            ]
            cursor.executemany("""
                INSERT OR IGNORE INTO infrastructure_categories (code, name, description)
                VALUES (?, ?, ?);
            """, categories)

            # 4. Create facility_blocks
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS facility_blocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    block_reference TEXT UNIQUE NOT NULL,
                    entity_type TEXT NOT NULL CHECK(entity_type IN ('hostel', 'building', 'floor', 'room', 'bed')),
                    entity_id INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    block_type TEXT NOT NULL DEFAULT 'Maintenance' CHECK(block_type IN ('Maintenance', 'Damage', 'Renovation', 'Disciplinary', 'Pest_Control', 'Administrative_Hold', 'Safety_Hazard')),
                    effective_date TEXT NOT NULL,
                    expected_restoration_date TEXT NULL,
                    actual_restoration_date TEXT NULL,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Resolved', 'Cancelled')),
                    blocked_by_user_id INTEGER NOT NULL REFERENCES users(id),
                    unblocked_by_user_id INTEGER NULL REFERENCES users(id),
                    unblock_remarks TEXT NULL,
                    has_active_allocations_impact INTEGER NOT NULL DEFAULT 0,
                    affected_students_count INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fac_blocks_entity ON facility_blocks(entity_type, entity_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fac_blocks_status ON facility_blocks(status);")

            # 5. Create facility_operational_status_history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS facility_operational_status_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entity_type TEXT NOT NULL CHECK(entity_type IN ('institution', 'campus', 'hostel', 'building', 'floor', 'room', 'bed')),
                    entity_id INTEGER NOT NULL,
                    previous_status TEXT NULL,
                    new_status TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    remarks TEXT NULL,
                    changed_by_user_id INTEGER NULL REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fac_status_hist ON facility_operational_status_history(entity_type, entity_id);")

            # 6. Create infrastructure_inspections
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS infrastructure_inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inspection_code TEXT UNIQUE NOT NULL,
                    entity_type TEXT NOT NULL CHECK(entity_type IN ('hostel', 'building', 'floor', 'room', 'bed', 'common_area')),
                    entity_id INTEGER NOT NULL,
                    inspection_date TEXT NOT NULL,
                    inspector_user_id INTEGER NOT NULL REFERENCES users(id),
                    condition_rating TEXT NOT NULL CHECK(condition_rating IN ('Excellent', 'Good', 'Fair', 'Poor', 'Critical', 'Not Inspected')),
                    risk_level TEXT NOT NULL DEFAULT 'Low' CHECK(risk_level IN ('Low', 'Medium', 'High', 'Critical')),
                    cleanliness_score INTEGER NULL CHECK(cleanliness_score BETWEEN 1 AND 5),
                    safety_compliance_score INTEGER NULL CHECK(safety_compliance_score BETWEEN 1 AND 5),
                    findings TEXT NULL,
                    defects_identified TEXT NULL,
                    recommended_action TEXT NULL,
                    checklist_json TEXT DEFAULT '[]',
                    evidence_urls_json TEXT DEFAULT '[]',
                    maintenance_task_id INTEGER NULL REFERENCES maintenance_tasks(id),
                    next_inspection_date TEXT NULL,
                    status TEXT NOT NULL DEFAULT 'Completed' CHECK(status IN ('Scheduled', 'In_Progress', 'Completed', 'Follow_Up_Required', 'Closed')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_infra_insp_entity ON infrastructure_inspections(entity_type, entity_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_infra_insp_status ON infrastructure_inspections(status);")

            # 7. Create room_amenities_inventory
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS room_amenities_inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                    item_code TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    category TEXT NOT NULL CHECK(category IN ('Furniture', 'Bedding', 'Electrical', 'Fixtures', 'HVAC', 'Safety', 'Networking', 'Plumbing')),
                    quantity INTEGER NOT NULL DEFAULT 1 CHECK(quantity >= 1),
                    condition_rating TEXT NOT NULL DEFAULT 'Good' CHECK(condition_rating IN ('Excellent', 'Good', 'Fair', 'Poor', 'Damaged', 'Missing')),
                    installation_date TEXT NULL,
                    responsible_department TEXT DEFAULT 'Maintenance',
                    asset_tag TEXT NULL,
                    maintenance_status TEXT DEFAULT 'Operational',
                    notes TEXT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(room_id, item_code)
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_room_amenities_room ON room_amenities_inventory(room_id);")

            # Seed baseline room amenities for rooms
            cursor.execute("""
                INSERT OR IGNORE INTO room_amenities_inventory (room_id, item_code, item_name, category, quantity, condition_rating, installation_date, asset_tag)
                SELECT id, 'AMN-BED-01', 'Single Steel Cot Frame', 'Furniture', 1, 'Good', '2026-07-01', 'AST-BED-' || id FROM rooms;
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO room_amenities_inventory (room_id, item_code, item_name, category, quantity, condition_rating, installation_date, asset_tag)
                SELECT id, 'AMN-MAT-01', 'Coir Orthopedic Mattress', 'Bedding', 1, 'Good', '2026-07-01', 'AST-MAT-' || id FROM rooms;
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO room_amenities_inventory (room_id, item_code, item_name, category, quantity, condition_rating, installation_date, asset_tag)
                SELECT id, 'AMN-TAB-01', 'Engineered Wood Study Desk', 'Furniture', 1, 'Good', '2026-07-01', 'AST-TAB-' || id FROM rooms;
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO room_amenities_inventory (room_id, item_code, item_name, category, quantity, condition_rating, installation_date, asset_tag)
                SELECT id, 'AMN-FAN-01', 'Ceiling Fan 1200mm 5-Speed', 'Electrical', 1, 'Good', '2026-07-01', 'AST-FAN-' || id FROM rooms;
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO room_amenities_inventory (room_id, item_code, item_name, category, quantity, condition_rating, installation_date, asset_tag)
                SELECT id, 'AMN-LGT-01', 'LED Batten 20W DayWhite', 'Electrical', 2, 'Good', '2026-07-01', 'AST-LGT-' || id FROM rooms;
            """)

            # Verify foreign key integrity
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 038 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            cursor.execute("PRAGMA foreign_keys = ON;")
            record_migration(conn, "038_m31_advanced_infrastructure_facility_management", "M3.1 Advanced Room, Bed, Infrastructure & Facility Management", commit=False)
            applied_now.append("038_m31_advanced_infrastructure_facility_management")
            logger.info("Migration 038_m31_advanced_infrastructure_facility_management applied successfully.")

        # --- MIGRATION 039: M3.2 Room Reservation, Transfer, Inspection & Occupancy Management ---
        if "039_m32_room_reservation_transfer_occupancy_management" not in applied:
            logger.info("Applying Migration 039_m32_room_reservation_transfer_occupancy_management...")
            cursor.execute("PRAGMA foreign_keys = OFF;")

            # 1. Create room_reservations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS room_reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reservation_code TEXT UNIQUE NOT NULL,
                    student_id INTEGER NOT NULL REFERENCES students(id),
                    institution_id INTEGER NULL REFERENCES institutions(id),
                    campus_id INTEGER NULL REFERENCES campuses(id),
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id),
                    building_id INTEGER NULL REFERENCES buildings(id),
                    floor_id INTEGER NULL REFERENCES floors(id),
                    room_id INTEGER NOT NULL REFERENCES rooms(id),
                    bed_id INTEGER NOT NULL REFERENCES beds(id),
                    reservation_category TEXT NOT NULL CHECK(reservation_category IN (
                        'New Admission', 'Returning Student', 'Temporary', 'Priority', 'Special Accommodation', 'General'
                    )),
                    start_date TEXT NOT NULL,
                    end_date TEXT NULL,
                    expiration_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN (
                        'Draft', 'Pending Approval', 'Approved', 'Confirmed', 'Waitlisted', 
                        'Converted to Allocation', 'Rejected', 'Cancelled', 'Expired'
                    )),
                    priority INTEGER NOT NULL DEFAULT 3 CHECK(priority BETWEEN 1 AND 5),
                    allocation_id INTEGER NULL REFERENCES room_allocations(id),
                    created_by_user_id INTEGER NULL REFERENCES users(id),
                    reviewed_by_user_id INTEGER NULL REFERENCES users(id),
                    reviewed_at TEXT NULL,
                    review_remarks TEXT NULL,
                    rejection_reason TEXT NULL,
                    cancellation_reason TEXT NULL,
                    notes TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservations_bed ON room_reservations(bed_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservations_student ON room_reservations(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservations_status ON room_reservations(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservations_dates ON room_reservations(start_date, end_date, expiration_date);")

            # 2. Create reservation_status_history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservation_status_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reservation_id INTEGER NOT NULL REFERENCES room_reservations(id) ON DELETE CASCADE,
                    previous_status TEXT NULL,
                    new_status TEXT NOT NULL,
                    reason TEXT NULL,
                    changed_by_user_id INTEGER NULL REFERENCES users(id),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_res_history_res ON reservation_status_history(reservation_id);")

            # 3. Create accommodation_waitlist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS accommodation_waitlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    waitlist_code TEXT UNIQUE NOT NULL,
                    student_id INTEGER NOT NULL REFERENCES students(id),
                    institution_id INTEGER NULL REFERENCES institutions(id),
                    campus_id INTEGER NULL REFERENCES campuses(id),
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id),
                    preferred_room_type TEXT NULL,
                    priority INTEGER NOT NULL DEFAULT 3 CHECK(priority BETWEEN 1 AND 5),
                    request_date TEXT NOT NULL,
                    position INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN (
                        'Active', 'Offered', 'Allocated', 'Expired', 'Cancelled'
                    )),
                    offered_bed_id INTEGER NULL REFERENCES beds(id),
                    offer_expires_at TEXT NULL,
                    decision_notes TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_waitlist_hostel ON accommodation_waitlist(hostel_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_waitlist_student ON accommodation_waitlist(student_id);")

            # 4. Enhance room_transfers table with enterprise columns if not present
            existing_rt_cols = [r[1] for r in cursor.execute("PRAGMA table_info(room_transfers);").fetchall()]
            if "transfer_code" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN transfer_code TEXT;")
            if "transfer_type" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN transfer_type TEXT DEFAULT 'Room Change';")
            if "category" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN category TEXT DEFAULT 'Student Preference';")
            if "priority" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN priority INTEGER DEFAULT 3;")
            if "requested_effective_date" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN requested_effective_date TEXT;")
            if "supporting_documents" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN supporting_documents TEXT;")
            if "destination_hostel_id" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN destination_hostel_id INTEGER REFERENCES hostels(id);")
            if "destination_room_id" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN destination_room_id INTEGER REFERENCES rooms(id);")
            if "execution_allocation_id" not in existing_rt_cols:
                cursor.execute("ALTER TABLE room_transfers ADD COLUMN execution_allocation_id INTEGER REFERENCES room_allocations(id);")

            # 5. Create transfer_approval_history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transfer_approval_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transfer_id INTEGER NOT NULL REFERENCES room_transfers(id) ON DELETE CASCADE,
                    stage TEXT NOT NULL DEFAULT 'Initial Review',
                    action TEXT NOT NULL CHECK(action IN ('Submitted', 'Approved', 'Rejected', 'Executed', 'Cancelled')),
                    reviewed_by_user_id INTEGER NULL REFERENCES users(id),
                    remarks TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_trf_history_trf ON transfer_approval_history(transfer_id);")

            # 6. Create occupancy_snapshots
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS occupancy_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snapshot_date TEXT NOT NULL,
                    institution_id INTEGER NULL REFERENCES institutions(id),
                    campus_id INTEGER NULL REFERENCES campuses(id),
                    hostel_id INTEGER NULL REFERENCES hostels(id),
                    total_rooms INTEGER NOT NULL DEFAULT 0,
                    total_beds INTEGER NOT NULL DEFAULT 0,
                    operational_beds INTEGER NOT NULL DEFAULT 0,
                    occupied_beds INTEGER NOT NULL DEFAULT 0,
                    reserved_beds INTEGER NOT NULL DEFAULT 0,
                    available_beds INTEGER NOT NULL DEFAULT 0,
                    blocked_beds INTEGER NOT NULL DEFAULT 0,
                    under_maintenance_beds INTEGER NOT NULL DEFAULT 0,
                    occupancy_rate_pct REAL NOT NULL DEFAULT 0.0,
                    utilization_rate_pct REAL NOT NULL DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_occ_snapshots_date ON occupancy_snapshots(snapshot_date);")

            # 7. Create checkin_confirmations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checkin_confirmations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id),
                    student_id INTEGER NOT NULL REFERENCES students(id),
                    expected_checkin_date TEXT NULL,
                    actual_checkin_date TEXT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Checked In', 'Temporarily Absent', 'Checked Out')),
                    verified_by_user_id INTEGER NULL REFERENCES users(id),
                    inspection_id INTEGER NULL REFERENCES infrastructure_inspections(id),
                    remarks TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkin_alloc ON checkin_confirmations(allocation_id);")

            # Verify foreign key integrity
            violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if violations:
                violation_summary = [f"table={v[0]}, rowid={v[1]}, target={v[2]}, fkid={v[3]}" for v in violations]
                err_msg = f"Migration 039 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            cursor.execute("PRAGMA foreign_keys = ON;")
            record_migration(conn, "039_m32_room_reservation_transfer_occupancy_management", "M3.2 Room Reservation, Transfer, Inspection & Occupancy Management", commit=False)
            applied_now.append("039_m32_room_reservation_transfer_occupancy_management")
            logger.info("Migration 039_m32_room_reservation_transfer_occupancy_management applied successfully.")


        # --- MIGRATION 040: M3.3 Student Check-In, Check-Out, Clearance & No-Dues Management ---
        if "040_m33_checkin_checkout_clearance_nodues_management" not in applied:
            logger.info("Applying Migration 040_m33_checkin_checkout_clearance_nodues_management...")

            # 1. accommodation_checkins
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS accommodation_checkins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    checkin_code TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id) ON DELETE RESTRICT,
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id) ON DELETE RESTRICT,
                    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
                    bed_id INTEGER NOT NULL REFERENCES beds(id) ON DELETE RESTRICT,
                    checkin_type TEXT NOT NULL DEFAULT 'Scheduled' CHECK(checkin_type IN ('Scheduled', 'Walk-in', 'Early', 'Delayed')),
                    scheduled_date TEXT NOT NULL,
                    actual_checkin_time TIMESTAMP NULL,
                    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK(verification_status IN ('Pending', 'In_Progress', 'Verified', 'Rejected')),
                    checkin_status TEXT NOT NULL DEFAULT 'Scheduled' CHECK(checkin_status IN ('Scheduled', 'Arrived', 'Verified', 'Completed', 'Delayed', 'Cancelled', 'Failed')),
                    verified_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    remarks TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 2. checkin_verification_items
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checkin_verification_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    checkin_id INTEGER NOT NULL REFERENCES accommodation_checkins(id) ON DELETE CASCADE,
                    item_key TEXT NOT NULL CHECK(item_key IN ('student_identity', 'photograph', 'admission_confirmation', 'student_id_card', 'guardian_info', 'allocation_verification', 'required_documents', 'fee_payment', 'room_readiness', 'bed_readiness', 'inventory_handover')),
                    title TEXT NOT NULL,
                    is_mandatory INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Verified', 'Rejected', 'Not_Applicable')),
                    remarks TEXT NULL,
                    verified_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    verified_at TIMESTAMP NULL
                );
            """)

            # 3. accommodation_checkouts
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS accommodation_checkouts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    checkout_code TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id) ON DELETE RESTRICT,
                    hostel_id INTEGER NOT NULL REFERENCES hostels(id) ON DELETE RESTRICT,
                    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
                    bed_id INTEGER NOT NULL REFERENCES beds(id) ON DELETE RESTRICT,
                    checkout_category TEXT NOT NULL CHECK(checkout_category IN ('Permanent Hostel Departure', 'Temporary Approved Departure', 'Academic Year Completion', 'Graduation Departure', 'Student Withdrawal', 'Institution Transfer', 'Hostel Transfer', 'Administrative Departure')),
                    requested_departure_date TEXT NOT NULL,
                    expected_departure_date TEXT NOT NULL,
                    actual_departure_time TIMESTAMP NULL,
                    initiator_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN ('Draft', 'Requested', 'Under Review', 'Clearance Pending', 'Inspection Pending', 'Ready for Final Approval', 'Approved', 'Checked Out', 'Cancelled', 'Rejected')),
                    rejection_reason TEXT NULL,
                    cancellation_reason TEXT NULL,
                    final_approved_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    final_approved_at TIMESTAMP NULL,
                    certificate_id INTEGER NULL,
                    remarks TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 4. checkout_departmental_clearances
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checkout_departmental_clearances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    checkout_id INTEGER NOT NULL REFERENCES accommodation_checkouts(id) ON DELETE CASCADE,
                    department TEXT NOT NULL CHECK(department IN ('Hostel Administration', 'Finance and Accounts', 'Inventory and Assets', 'Library', 'IT Administration', 'Security')),
                    is_mandatory INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'Not Started' CHECK(status IN ('Not Started', 'Pending', 'Under Review', 'Blocked', 'Cleared', 'Rejected', 'Waived')),
                    pending_obligations TEXT NULL,
                    outstanding_dues_paise INTEGER NOT NULL DEFAULT 0,
                    remarks TEXT NULL,
                    evidence_ref TEXT NULL,
                    cleared_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    cleared_at TIMESTAMP NULL,
                    waiver_justification TEXT NULL,
                    waived_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(checkout_id, department)
                );
            """)

            # 5. checkout_exit_inspections
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checkout_exit_inspections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    checkout_id INTEGER NOT NULL REFERENCES accommodation_checkouts(id) ON DELETE CASCADE,
                    inspection_code TEXT NOT NULL UNIQUE,
                    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
                    bed_id INTEGER NOT NULL REFERENCES beds(id) ON DELETE RESTRICT,
                    inspector_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    inspection_date TEXT NOT NULL,
                    condition_assessment TEXT NOT NULL CHECK(condition_assessment IN ('No Damage', 'Normal Wear and Tear', 'Damage Requiring Repair', 'Missing Property', 'Cleaning Required')),
                    furniture_condition TEXT NOT NULL DEFAULT 'Good' CHECK(furniture_condition IN ('Good', 'Minor Wear', 'Damaged', 'Missing')),
                    electrical_condition TEXT NOT NULL DEFAULT 'Good' CHECK(electrical_condition IN ('Good', 'Faulty', 'Damaged')),
                    civil_sanitary_condition TEXT NOT NULL DEFAULT 'Good' CHECK(civil_sanitary_condition IN ('Good', 'Leakage', 'Broken')),
                    cleanliness_status TEXT NOT NULL DEFAULT 'Clean' CHECK(cleanliness_status IN ('Clean', 'Satisfactory', 'Needs Deep Cleaning')),
                    keys_returned INTEGER NOT NULL DEFAULT 1,
                    damage_description TEXT NULL,
                    estimated_charge_paise INTEGER NOT NULL DEFAULT 0,
                    approved_charge_paise INTEGER NOT NULL DEFAULT 0,
                    charge_status TEXT NOT NULL DEFAULT 'None' CHECK(charge_status IN ('None', 'Pending_Approval', 'Approved', 'Billed', 'Waived')),
                    remarks TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 6. no_dues_certificates
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS no_dues_certificates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    certificate_number TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id) ON DELETE RESTRICT,
                    checkout_id INTEGER NOT NULL REFERENCES accommodation_checkouts(id) ON DELETE CASCADE,
                    issue_date TEXT NOT NULL,
                    verification_hash TEXT NOT NULL,
                    clearance_summary_json TEXT NOT NULL,
                    financial_clearance_confirmed INTEGER NOT NULL DEFAULT 1,
                    exit_inspection_confirmed INTEGER NOT NULL DEFAULT 1,
                    issued_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
                    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Revoked', 'Reissued')),
                    qr_payload TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 7. temporary_departures
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS temporary_departures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    departure_code TEXT NOT NULL UNIQUE,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
                    allocation_id INTEGER NOT NULL REFERENCES room_allocations(id) ON DELETE RESTRICT,
                    departure_type TEXT NOT NULL CHECK(departure_type IN ('Approved Leave', 'Outpass', 'Emergency Departure', 'Academic Fieldwork', 'Weekend Visit')),
                    departure_date TEXT NOT NULL,
                    expected_return_date TEXT NOT NULL,
                    actual_return_date TEXT NULL,
                    status TEXT NOT NULL DEFAULT 'Departed' CHECK(status IN ('Departed', 'Returned', 'Extended', 'Late_Return', 'Overdue')),
                    leave_request_id INTEGER NULL REFERENCES leave_requests(id) ON DELETE SET NULL,
                    outpass_id INTEGER NULL REFERENCES outpasses(id) ON DELETE SET NULL,
                    verified_by_user_id INTEGER NULL REFERENCES users(id) ON DELETE SET NULL,
                    remarks TEXT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 8. Indices
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkins_student ON accommodation_checkins(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkins_status ON accommodation_checkins(checkin_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkins_date ON accommodation_checkins(scheduled_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkouts_student ON accommodation_checkouts(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkouts_status ON accommodation_checkouts(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_clearances_checkout ON checkout_departmental_clearances(checkout_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_clearances_dept_status ON checkout_departmental_clearances(department, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inspections_checkout ON checkout_exit_inspections(checkout_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_certificates_student ON no_dues_certificates(student_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_certificates_hash ON no_dues_certificates(verification_hash);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_temp_departures_student ON temporary_departures(student_id, status);")

            # Validate foreign keys
            fk_violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if fk_violations:
                violation_summary = [f"Table '{v[0]}' row {v[1]} references missing key in '{v[2]}'" for v in fk_violations[:5]]
                err_msg = f"Migration 040 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            cursor.execute("PRAGMA foreign_keys = ON;")
            record_migration(conn, "040_m33_checkin_checkout_clearance_nodues_management", "M3.3 Student Check-In, Check-Out, Clearance & No-Dues Management", commit=False)
            applied_now.append("040_m33_checkin_checkout_clearance_nodues_management")
            logger.info("Migration 040_m33_checkin_checkout_clearance_nodues_management applied successfully.")

        # --- Migration 041: Advanced Fee Structure, Billing & Invoice Management ---
        if "041_m34_fee_structure_billing_invoice_management" not in applied:
            logger.info("Applying migration 041_m34_fee_structure_billing_invoice_management...")
            cursor.execute("PRAGMA foreign_keys = OFF;")

            # 1. Augment fee_structures safely
            fs_cols = [col[1] for col in cursor.execute("PRAGMA table_info(fee_structures)").fetchall()]
            new_fs_cols = [
                ("code", "TEXT"),
                ("institution_id", "INTEGER"),
                ("campus_id", "INTEGER"),
                ("programme", "TEXT"),
                ("student_category", "TEXT"),
                ("effective_start_date", "DATE"),
                ("effective_end_date", "DATE"),
                ("version", "INTEGER DEFAULT 1"),
                ("approval_status", "TEXT DEFAULT 'Active'"),
                ("created_by_user_id", "INTEGER")
            ]
            for col_name, col_type in new_fs_cols:
                if col_name not in fs_cols:
                    cursor.execute(f"ALTER TABLE fee_structures ADD COLUMN {col_name} {col_type};")

            # 2. Augment invoices safely
            inv_cols = [col[1] for col in cursor.execute("PRAGMA table_info(invoices)").fetchall()]
            new_inv_cols = [
                ("institution_id", "INTEGER"),
                ("campus_id", "INTEGER"),
                ("programme", "TEXT"),
                ("academic_year", "TEXT"),
                ("semester", "TEXT"),
                ("billing_period_id", "INTEGER"),
                ("tax_amount_paise", "INTEGER DEFAULT 0"),
                ("installment_plan_active", "INTEGER DEFAULT 0")
            ]
            for col_name, col_type in new_inv_cols:
                if col_name not in inv_cols:
                    cursor.execute(f"ALTER TABLE invoices ADD COLUMN {col_name} {col_type};")

            # 3. fee_categories
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fee_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    category_type TEXT NOT NULL,
                    description TEXT,
                    accounting_code TEXT,
                    institution_id INTEGER,
                    campus_id INTEGER,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 4. fee_structure_versions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fee_structure_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fee_structure_id INTEGER NOT NULL,
                    version_number INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    total_amount_paise INTEGER NOT NULL,
                    components_json TEXT NOT NULL,
                    effective_start_date DATE,
                    effective_end_date DATE,
                    created_by_user_id INTEGER,
                    change_summary TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (fee_structure_id) REFERENCES fee_structures(id) ON DELETE CASCADE
                );
            """)

            # 5. fee_components
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fee_components (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fee_structure_id INTEGER NOT NULL,
                    category_id INTEGER,
                    name TEXT NOT NULL,
                    amount_paise INTEGER NOT NULL,
                    currency TEXT DEFAULT 'INR',
                    billing_frequency TEXT NOT NULL,
                    is_mandatory INTEGER DEFAULT 1,
                    is_refundable INTEGER DEFAULT 0,
                    is_taxable INTEGER DEFAULT 0,
                    tax_rate_percent REAL DEFAULT 0.0,
                    late_fee_applicable INTEGER DEFAULT 1,
                    installment_eligible INTEGER DEFAULT 1,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (fee_structure_id) REFERENCES fee_structures(id) ON DELETE CASCADE,
                    FOREIGN KEY (category_id) REFERENCES fee_categories(id) ON DELETE SET NULL
                );
            """)

            # 6. student_fee_assignments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_fee_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    assignment_code TEXT UNIQUE NOT NULL,
                    student_id INTEGER NOT NULL,
                    fee_structure_id INTEGER NOT NULL,
                    academic_year TEXT NOT NULL,
                    semester TEXT,
                    billing_period_id INTEGER,
                    status TEXT DEFAULT 'Active',
                    assigned_by_user_id INTEGER,
                    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE RESTRICT,
                    FOREIGN KEY (fee_structure_id) REFERENCES fee_structures(id) ON DELETE RESTRICT
                );
            """)

            # 7. billing_periods
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS billing_periods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    period_code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    institution_id INTEGER,
                    campus_id INTEGER,
                    academic_year TEXT NOT NULL,
                    cycle_type TEXT NOT NULL,
                    start_date DATE NOT NULL,
                    end_date DATE NOT NULL,
                    invoice_generation_date DATE,
                    payment_due_date DATE NOT NULL,
                    status TEXT DEFAULT 'Open',
                    created_by_user_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 8. billing_runs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS billing_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_code TEXT UNIQUE NOT NULL,
                    billing_period_id INTEGER,
                    executed_by_user_id INTEGER,
                    filter_criteria_json TEXT,
                    total_eligible INTEGER DEFAULT 0,
                    total_generated INTEGER DEFAULT 0,
                    total_skipped INTEGER DEFAULT 0,
                    total_billed_paise INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'Completed',
                    execution_log_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (billing_period_id) REFERENCES billing_periods(id) ON DELETE SET NULL
                );
            """)

            # 9. invoice_installments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS invoice_installments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    installment_reference TEXT UNIQUE NOT NULL,
                    invoice_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    installment_number INTEGER NOT NULL,
                    due_date DATE NOT NULL,
                    amount_due_paise INTEGER NOT NULL,
                    amount_paid_paise INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'Scheduled',
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE RESTRICT
                );
            """)

            # 10. late_fee_rules
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS late_fee_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_name TEXT NOT NULL,
                    institution_id INTEGER,
                    calculation_type TEXT NOT NULL,
                    rate_paise_or_percent REAL NOT NULL,
                    grace_period_days INTEGER DEFAULT 0,
                    maximum_cap_paise INTEGER DEFAULT 0,
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 11. late_fee_assessments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS late_fee_assessments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    assessment_code TEXT UNIQUE NOT NULL,
                    invoice_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    assessed_date DATE NOT NULL,
                    days_overdue INTEGER NOT NULL,
                    amount_paise INTEGER NOT NULL,
                    calculation_basis TEXT,
                    status TEXT DEFAULT 'Applied',
                    waived_by_user_id INTEGER,
                    waiver_reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE RESTRICT
                );
            """)

            # 12. fee_adjustments
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fee_adjustments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    adjustment_code TEXT UNIQUE NOT NULL,
                    invoice_id INTEGER NOT NULL,
                    student_id INTEGER NOT NULL,
                    adjustment_type TEXT NOT NULL,
                    amount_paise INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    supporting_document_ref TEXT,
                    requested_by_user_id INTEGER NOT NULL,
                    approved_by_user_id INTEGER,
                    approval_status TEXT DEFAULT 'Pending',
                    decision_date TIMESTAMP,
                    decision_notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE RESTRICT
                );
            """)

            # 13. payment_allocations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payment_allocations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payment_id INTEGER NOT NULL,
                    invoice_id INTEGER NOT NULL,
                    installment_id INTEGER,
                    allocated_amount_paise INTEGER NOT NULL,
                    allocation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    allocated_by_user_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (payment_id) REFERENCES payments(id) ON DELETE CASCADE,
                    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
                    FOREIGN KEY (installment_id) REFERENCES invoice_installments(id) ON DELETE SET NULL
                );
            """)

            # 14. invoice_status_history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS invoice_status_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_id INTEGER NOT NULL,
                    previous_status TEXT,
                    new_status TEXT NOT NULL,
                    change_reason TEXT,
                    changed_by_user_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
                );
            """)

            # Indices
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fc_cat_type ON fee_categories(category_type, is_active);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fsv_fs ON fee_structure_versions(fee_structure_id, version_number);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fcomp_fs ON fee_components(fee_structure_id, is_mandatory);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sfa_student ON student_fee_assignments(student_id, academic_year, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_bp_cycle ON billing_periods(academic_year, cycle_type, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_brun_period ON billing_runs(billing_period_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ins_inv ON invoice_installments(invoice_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ins_student ON invoice_installments(student_id, due_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_lfa_inv ON late_fee_assessments(invoice_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fadj_inv ON fee_adjustments(invoice_id, approval_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_palloc_inv ON payment_allocations(invoice_id, payment_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inv_hist ON invoice_status_history(invoice_id);")

            # Seed standard categories if empty
            cat_count = cursor.execute("SELECT COUNT(*) FROM fee_categories;").fetchone()[0]
            if cat_count == 0:
                seed_categories = [
                    ('FC-ACAD-TUI', 'Tuition Fee', 'Academic', 'Standard semester academic tuition charges', 'ACC-1001'),
                    ('FC-ACAD-ADM', 'Admission & Registration Fee', 'Academic', 'One-time admission and registration processing fee', 'ACC-1002'),
                    ('FC-ACAD-EXAM', 'Examination Fee', 'Academic', 'Semester board examination and assessment charges', 'ACC-1003'),
                    ('FC-ACAD-LAB', 'Laboratory & Computer Facility Fee', 'Academic', 'Specialized laboratory equipment and materials charges', 'ACC-1004'),
                    ('FC-HOSTEL-ACCOM', 'Hostel Accommodation Charges', 'Hostel', 'Standard room rent and residential utility charges', 'ACC-2001'),
                    ('FC-HOSTEL-SEC', 'Hostel Caution & Security Deposit', 'Deposit', 'Refundable security deposit against damages', 'ACC-2002'),
                    ('FC-HOSTEL-MAINT', 'Hostel Maintenance & Amenity Charges', 'Hostel', 'Common area maintenance, security, and amenities', 'ACC-2003'),
                    ('FC-MESS-MONTH', 'Monthly Mess Dining Fee', 'Mess', 'Standard dining facility meal charges per month', 'ACC-3001'),
                    ('FC-MESS-SPEC', 'Special Dining Charges', 'Mess', 'Festival banquets, guest coupons, and special diet', 'ACC-3002'),
                    ('FC-MISC-LATE', 'Late Payment Penalty', 'Penalty', 'Administrative fee for overdue settlement past grace period', 'ACC-4001'),
                    ('FC-MISC-ID', 'Student Identity & Access Card Fee', 'Other', 'Smart ID card issuance and RFID access pass', 'ACC-4002'),
                    ('FC-MISC-DAMAGE', 'Asset Damage & Repair Charges', 'Other', 'Recovery of costs for verified facility or room damage', 'ACC-4003')
                ]
                for code, name, cat_type, desc, acc in seed_categories:
                    cursor.execute("""
                        INSERT OR IGNORE INTO fee_categories (category_code, name, category_type, description, accounting_code, is_active)
                        VALUES (?, ?, ?, ?, ?, 1);
                    """, (code, name, cat_type, desc, acc))

            # Foreign key validation
            fk_violations = cursor.execute("PRAGMA foreign_key_check;").fetchall()
            if fk_violations:
                violation_summary = [f"Table '{v[0]}' row {v[1]} references missing key in '{v[2]}'" for v in fk_violations[:5]]
                err_msg = f"Migration 041 foreign key validation failed: {violation_summary}"
                logger.error(err_msg)
                raise RuntimeError(err_msg)

            cursor.execute("PRAGMA foreign_keys = ON;")
            record_migration(conn, "041_m34_fee_structure_billing_invoice_management", "M3.4 Advanced Fee Structure, Billing & Invoice Management", commit=False)
            applied_now.append("041_m34_fee_structure_billing_invoice_management")
            logger.info("Migration 041_m34_fee_structure_billing_invoice_management applied successfully.")


        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON;")
        return applied_now

    except Exception as e:

        conn.rollback()

        logger.error(f"Schema migration failed. Transaction rolled back: {e}", exc_info=True)

        raise

    finally:

        if should_close:

            conn.close()





if __name__ == "__main__":

    run_migrations()

