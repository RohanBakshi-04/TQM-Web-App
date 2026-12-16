# Database Migration Safety & Deployment Guide

## Overview
Database schema evolution in the HMS is governed by strict safety principles integrating with Prompt 02 (Database Architecture), Prompt 49 (Backup & Disaster Recovery), and Prompt 50 (Concurrency & Integrity).

---

## 1. Migration Safety Principles

1. **Expand-and-Contract Architecture**:
   - Schema changes must be backward-compatible with preceding application releases.
   - New columns must be nullable or carry explicit default values.
   - Existing columns or tables are never dropped in the same release that introduces their replacements.
2. **Pre-Migration Integrity Verification**:
   - Every migration script must run `PRAGMA foreign_key_check` and `PRAGMA integrity_check` before and after execution.
   - Any violation triggers an immediate atomic rollback via `conn.rollback()`.
3. **Mandatory Pre-Deployment Backup**:
   - Before executing migrations against production, an automated backup is verified.
4. **Zero Destructive Migrations Without Recovery Runbook**:
   - Destructive operations (table drops, data transformations) require a documented, tested offline recovery script.

---

## 2. Migration Execution Architecture

```
[Release Pipeline Initiated]
             |
             v
+-------------------------------------------------------+
| 1. Backup Verification (backup_records)               |
+-------------------------------------------------------+
             |
             v
+-------------------------------------------------------+
| 2. Run Migration in Transaction (BEGIN IMMEDIATE)     |
|    - Apply DDL changes                                |
|    - Seed required RBAC permissions                   |
+-------------------------------------------------------+
             |
             v
+-------------------------------------------------------+
| 3. Foreign Key Check (PRAGMA foreign_key_check)       |
|    - Violations detected? -> ROLLBACK                 |
+-------------------------------------------------------+
             |
             v
+-------------------------------------------------------+
| 4. Record Migration (schema_migrations)               |
|    - Commit transaction (COMMIT)                      |
+-------------------------------------------------------+
```
