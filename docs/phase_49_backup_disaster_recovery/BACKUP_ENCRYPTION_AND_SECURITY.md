# Backup Encryption, Key Security & Protection Standards

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Cryptographic Standards

To protect personal, financial, and academic records contained in backup archives, backups may be encrypted using AES-256 standard encryption:

1. **Algorithm:** AES-256-GCM / Fernet (Authenticated 128-bit AES in CBC mode with HMAC-SHA256 signature verification).
2. **Key Derivation:**
   - Keys are derived via SHA-256 over institutional master secrets or administrator passphrases.
   - The raw encryption key is **never written to disk beside the backup file**.
   - An identifier hash (`encryption_key_id = hashlib.sha256(key).hexdigest()[:16]`) is recorded in `backup_records` to identify which key unlocks the archive during recovery.

---

## 2. Secrets Redaction in Configuration Backups

When creating `CONFIG_METADATA` backups:
- All system environment variables and configuration files are filtered.
- Sensitive keys (`SECRET_KEY`, `JWT_SECRET`, `DATABASE_PASSWORD`, API tokens, private certificates) are masked with `[REDACTED_BY_GOVERNANCE_POLICY]`.
- This ensures configuration snapshots can be distributed safely for debugging or environment recreation without compromising credentials.

---

## 3. Separation of Privilege & Access Control

- Backup creation, verification, and restoration are governed by fine-grained permissions:
  - `backup.view`: View backup catalog, verification status, and disaster recovery dashboard.
  - `backup.create`: Trigger manual, scheduled, or emergency backups.
  - `backup.verify`: Execute integrity checks and checksum validations.
  - `backup.restore`: Authorize and execute sandbox restore drills or production restores.
  - `backup.retention`: Configure retention policies and prune expired backups.
  - `backup.config`: Modify destination storage and schedule configurations.
  - `backup.drill`: Execute automated disaster recovery exercises.
- These permissions are restricted to Roles 1 (Super Admin), 2 (Hostel Admin), 22 (IT Admin), and 44 (Institutional Admin). Auditors (Role 12) have read-only access (`backup.view`).
