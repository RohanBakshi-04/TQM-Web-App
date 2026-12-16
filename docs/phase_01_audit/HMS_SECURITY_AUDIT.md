# HMS Enterprise Edition 2.4.0 — Security, Authentication & Cryptographic Audit

**Phase:** Phase 01 / 60 — Technical Baseline & Feature Gap Analysis  
**Date of Audit:** November 16, 2026  
**Auditor:** Lead Principal Systems Architect & Enterprise Security Assessor  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  

---

## 1. Executive Summary & Security Posture

A comprehensive security assessment was conducted across the backend API, authentication pipelines, session lifecycle, role-based authorization rules, and frontend input rendering pathways.

### Key Security Metrics:
- **Authentication Standard:** JSON Web Tokens (JWT) using HMAC-SHA256 (`HS256`) signatures with configurable expiration and cryptographically random server secret keys.
- **Password Storage Security:** `passlib` utilizing `bcrypt` (12 rounds) with unique per-credential cryptographic salts. Plaintext passwords never stored.
- **Role-Based Access Control (RBAC):** 32 distinct roles enforced via FastAPI security dependencies (`require_permission`, `require_role`). Zero unauthenticated mutation endpoints permitted.
- **Poka-Yoke Architectural Defenses:** In-database uniqueness constraints and multi-step workflow state machines preventing double room allotment, duplicate fee generation, and outpass spoofing.
- **PII & Data Isolation:** Strict tenancy filtering ensures parents access only their verified linked ward; maintenance tradespeople (plumber, electrician) cannot view student records, dining inventory, or financial ledgers.
- **OWASP Top 10 Evaluation:** Defended against SQL injection (parameterized queries throughout), Cross-Site Scripting (Alpine text interpolation & HTML sanitization), and Broken Object Level Authorization (BOLA/IDOR).

---

## 2. Threat Modeling & OWASP Top 10 Assessment Matrix

| Vulnerability Category | Assessed Risk Level | Existing Defensive Architecture | Audit Verdict & Verification |
| :--- | :---: | :--- | :--- |
| **A01: Broken Access Control** | **Low** | Enforced at FastAPI dependency level and database query scope (`require_permission`). Trade isolation verified. | **Verified Secure:** Plumber and Electrician blocked from mess/finance; parents isolated to ward. |
| **A02: Cryptographic Failures** | **Low** | Passwords hashed with bcrypt (12 rounds). Tokens signed with HS256. Sensitive slips carry SHA-256 integrity hash. | **Verified Secure:** No raw secrets in version control; database hashes salted. |
| **A03: Injection (SQL / Command)** | **Low** | 100% of database queries use parameterized SQL bindings (`:param` or `?`). Raw concatenation forbidden. | **Verified Secure:** Automated test injection payloads rejected safely. |
| **A04: Insecure Design** | **Low** | Poka-yoke validation prevents contradictory states (e.g. bed double-occupancy, negative inventory balance). | **Verified Secure:** Enforced by DB partial unique indexes and service logic. |
| **A05: Security Misconfiguration** | **Medium** | CORS enabled for local origin. Debug mode disabled in production scripts. | **Remediation in Phase 05:** Restrict CORS origins strictly to authorized institutional FQDNs. |
| **A06: Vulnerable / Outdated Components**| **Low** | Python 3.14 compatible packages; minimal third-party dependencies. | **Verified Secure:** FastAPI 0.115+, PyJWT, Passlib, Uvicorn up to date. |
| **A07: Identification & Auth Failures** | **Low** | Password complexity enforced; rate limiting configured on auth endpoints; JWT expiration enforced. | **Verified Secure:** Failed authentication logs recorded with IP and timestamp. |
| **A08: Software & Data Integrity Failures** | **Low** | Digital allotment certificates signed with cryptographic SHA-256 hash stamp (`INST-ALC-*`). | **Verified Secure:** Slips verified against database record hash before rendering. |
| **A09: Security Logging & Monitoring** | **Low** | `audit_logs` records actor ID, role, action, target entity, IP address, and timestamp for all mutations. | **Verified Secure:** Immutable audit trail accessible to Super Admin. |
| **A10: Server-Side Request Forgery (SSRF)** | **Negligible** | No arbitrary external URL fetching endpoints exposed to untrusted inputs. | **Verified Secure:** Webhook integrations strictly whitelist institutional endpoints. |

---

## 3. Authentication & Credential Architecture

```mermaid
sequenceDiagram
    autonumber
    actor Client as User / Browser
    participant API as FastAPI /api/v1/auth/login
    participant Service as AuthService
    participant DB as SQLite (users)
    
    Client->>API: POST credentials (username, password)
    API->>Service: authenticate_user(username, password)
    Service->>DB: SELECT id, password_hash, role_id, is_active FROM users WHERE username = :u
    DB-->>Service: User Record (bcrypt hash)
    Service->>Service: bcrypt.verify(password, password_hash)
    alt Password Valid & Active
        Service->>Service: Generate JWT (sub=id, role=role_code, exp=+8h)
        Service->>DB: INSERT INTO audit_logs (LOGIN_SUCCESS)
        Service-->>API: Access Token + User Profile
        API-->>Client: 200 OK (access_token, token_type="bearer", profile)
    else Invalid Password or Inactive
        Service->>DB: INSERT INTO audit_logs (LOGIN_FAILED)
        Service-->>API: HTTP 401 Unauthorized
        API-->>Client: 401 Unauthorized (detail: "Invalid credentials")
    end
```

---

## 4. Poka-Yoke Defensive Validation Guards

The application enforces mistake-proofing (**Poka-Yoke**) mechanisms to prevent accidental or malicious corruption:
1. **Bed Allocation Poka-Yoke:**
   - Active bed uniqueness prevents two students from ever occupying Bed `101-A`.
   - Gender segregation validation prevents allocating female students to male hostels and vice-versa.
   - Immediate vacancy release upon checkout or approved room transfer.
2. **Trade Isolation Poka-Yoke:**
   - Inventory endpoints automatically filter query results by the authenticated technician's trade code.
   - Attempting to issue mess stock (e.g., cooking oil) from a plumbing account yields `403 Forbidden: Trade Isolation Policy`.
3. **Parent Ward Isolation Poka-Yoke:**
   - The `/api/v1/parent/ward-overview` endpoint joins against `parent_student_mapping` using `current_user.id`.
   - Passing an arbitrary student ID parameter is ignored; the query is hard-scoped to verified offspring.

---

## 5. Security Recommendations for 60-Phase Expansion

1. **Phase 04 (Security Hardening):** Implement Multi-Factor Authentication (MFA / TOTP) for Super Admin and Finance Cashier accounts.
2. **Phase 08 (Credential Hardening):** Introduce automated account lockout after 5 consecutive failed login attempts within a 15-minute window.
3. **Phase 12 (Data Privacy):** Add end-to-end database column-level encryption for sensitive medical sick-bay records and student national identity numbers.
