# HMS Enterprise Edition 2.4.0 — Database Security, Encryption & Access Control Guide

**Phase:** Phase 02 / 60 — Database Schema Audit, Normalization & Migration Management  
**Date of Audit:** November 16, 2026  
**Auditor:** Principal Database Architect, Senior Backend Engineer & Database Reliability Engineer  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  

---

## 1. Database Access Control Architecture

The HMS database security model is built on defensive isolation, credential hashing, parameterized SQL binding, and strict RBAC tenancy scoping.

```mermaid
graph TD
    Client["Client / User"] -->|Bearer JWT Token| FastAPI["FastAPI Gateway"]
    
    subgraph "Application Security Tier"
        FastAPI --> RBAC["RBAC Policy Scoping<br/>(require_permission, require_role)"]
        RBAC --> Tenancy["Tenancy & Trade Filters<br/>(Plumber vs Mess, Parent vs Ward)"]
        Tenancy --> Params["100% Parameterized SQL Binding<br/>(:param or ?)"]
    end
    
    subgraph "Storage & File System Tier"
        Params --> SQLite["SQLite Engine (WAL)"]
        SQLite --> File["data/hostel_web.db<br/>OS File ACLs: Read/Write Service Account Only"]
    end
```

---

## 2. Cryptographic Credential Protection

1. **Password Hashing:**
   - Framework: `passlib` with `bcrypt`.
   - Work Factor: 12 salt rounds.
   - Per-User Salt: Random 16-byte salt uniquely generated for each credential.
   - Plaintext passwords never stored in the database or server logs.
2. **Session & Token Verification:**
   - Stateless JWT tokens signed with HMAC-SHA256 (`HS256`).
   - Server-side secret key dynamically injected via environment variables.
3. **Allotment Slip Verification Hashes:**
   - Each allotment certificate contains a cryptographic SHA-256 digest (`INST-ALC-*`).
   - The digest hashes the student ID, bed ID, allocation start date, and institutional secret salt.

---

## 3. SQL Injection Defense Protocol

To completely eliminate SQL Injection vulnerabilities:
- **Zero Raw String Concatenation:** String interpolation (`f"SELECT ... {var}"`) in queries is strictly prohibited in all router and service code.
- **Mandatory Parameterized Binding:** All SQL statements execute with tuple or dictionary parameters:
  ```python
  cursor.execute(
      "SELECT id, room_number FROM rooms WHERE floor_id = ? AND status = ?;",
      (floor_id, status)
  )
  ```
- **Automated Scanning:** CI/CD test suites run static security analysis verifying zero unescaped SQL strings in `backend/app/services/`.

---

## 4. Sensitive Data Masking & PII Governance

1. **Parent-Ward Data Isolation:**
   - All guardian queries are hard-scoped by the authenticated user's parent record ID.
   - Parents cannot access student roll numbers, room numbers, or fee ledgers of unlinked students.
2. **Trade Isolation:**
   - Technicians (Plumber, Electrician, Carpenter) have database queries hard-scoped to their trade category code.
   - Mess pantry stocks and student fee accounts are invisible to facility maintenance accounts.
3. **Medical & Counseling Confidentiality:**
   - Outpatient consultations and sick bay vitals are accessible only by Medical Officer and Nurse roles.
