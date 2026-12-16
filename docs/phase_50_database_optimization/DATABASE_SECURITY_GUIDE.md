# Database Security, Access Control & Hardening Guide

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Security Standard:** Principle of Least Privilege & Cryptographic Guardrails

---

### 1. Role-Based Access Control (RBAC) Mapping

Under Schema Migration 080, five granular permissions govern database diagnostics and maintenance:

| Permission Code | Name | Description | Authorized Stakeholder Roles |
| :--- | :--- | :--- | :--- |
| `database.read` | View Database Metrics | Inspects PRAGMA status, diagnostics, and query plans | Super Admin (1), Institution Admin (2), IT Support (12), Auditor (22), Quality Coordinator (44) |
| `database.manage` | Manage Advisory Locks | Controls advisory locks and inspects idempotency records | Super Admin (1), Institution Admin (2), IT Support (12) |
| `database.checkpoint` | Trigger WAL Checkpoint | Initiates WAL synchronization into `.db` file | Super Admin (1), IT Support (12) |
| `database.vacuum` | Execute Database Vacuum | Runs off-peak database rebuild and freelist recovery | Super Admin (1), IT Support (12) |
| `database.audit` | Execute Integrity Audits | Triggers full relational and invariant audits | Super Admin (1), Institution Admin (2), Auditor (22), Quality Coordinator (44) |

---

### 2. Filesystem & Storage Hardening

1. **POSIX / ACL File Permissions**: The primary file `hostel_web.db`, `-wal`, and `-shm` are restricted to `0600` (read/write only by the application service account).
2. **Directory Isolation**: Database files reside in the dedicated `data/` subdirectory, excluded from web-accessible static paths.
3. **Backup Encryption**: Automated backup files are encrypted with AES-256 before transmission to disaster recovery storage targets.

---

### 3. SQL Injection Defense

- **100% Parameterized Queries**: All backend services strictly use parameter substitution (`?` placeholders) across all queries and commands. Direct string interpolation or formatting (`f"SELECT * FROM {user_input}"`) is prohibited by static code analysis and lint rules.
- **Strict DTO Validation**: FastAPI Pydantic models validate input types, regex boundaries, and enum sets before queries reach the service layer.
