import sqlite3
import os
import hashlib

def verify_backup():
    backup_path = os.path.abspath('data/backups/hostel_web_verified_backup_m52.db')
    size = os.path.getsize(backup_path)
    with open(backup_path, 'rb') as f:
        h = hashlib.sha256(f.read()).hexdigest()

    print("=== DATABASE BACKUP VERIFICATION ===")
    print(f"Path: {backup_path}")
    print(f"Size: {size:,} bytes")
    print(f"SHA-256: {h}")

    conn = sqlite3.connect(backup_path)
    c = conn.cursor()

    c.execute("PRAGMA integrity_check")
    integrity = c.fetchall()
    print(f"Integrity check: {integrity}")

    c.execute("PRAGMA foreign_key_check")
    fk = c.fetchall()
    print(f"Foreign key violations: {len(fk)}")

    c.execute("SELECT count(*) FROM sqlite_master WHERE type='table'")
    table_count = c.fetchone()[0]
    print(f"Total tables: {table_count}")

    c.execute("SELECT count(*) FROM roles")
    roles_count = c.fetchone()[0]
    print(f"Roles count: {roles_count}")

    c.execute("SELECT count(*) FROM users")
    users_count = c.fetchone()[0]
    print(f"Users count: {users_count}")

    conn.close()

    # Restoration test to a temporary database
    temp_restore = os.path.abspath('data/backups/restoration_test_temp.db')
    if os.path.exists(temp_restore):
        os.remove(temp_restore)

    print("\n=== RESTORATION TEST ===")
    src = sqlite3.connect(backup_path)
    dst = sqlite3.connect(temp_restore)
    src.backup(dst)
    src.close()
    dst.close()

    test_conn = sqlite3.connect(temp_restore)
    tc = test_conn.cursor()
    tc.execute("PRAGMA integrity_check")
    restore_integrity = tc.fetchall()
    tc.execute("PRAGMA foreign_key_check")
    restore_fk = tc.fetchall()
    tc.execute("SELECT count(*) FROM sqlite_master WHERE type='table'")
    restore_tables = tc.fetchone()[0]
    test_conn.close()

    print(f"Restoration Integrity: {restore_integrity}")
    print(f"Restoration Foreign Keys: {len(restore_fk)} violations")
    print(f"Restoration Table Count: {restore_tables}")

    if os.path.exists(temp_restore):
        os.remove(temp_restore)
    print("Temporary restoration test database cleaned up successfully!")

if __name__ == "__main__":
    verify_backup()
