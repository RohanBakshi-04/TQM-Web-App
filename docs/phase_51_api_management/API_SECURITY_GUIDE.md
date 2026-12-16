# HMS API Security & Hardening Guide

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Security Standard:** Defense-in-Depth, Principle of Least Privilege & Threat Mitigation

---

### 1. Multi-Tier API Security Envelope

API traffic into HMS is filtered through a rigorous 6-stage security pipeline:

```mermaid
flowchart LR
    REQ[Inbound Request] --> M1[Security Headers Middleware]
    M1 --> M2[Request Size Limiter: 10MB Max]
    M2 --> M3[Sliding Window Rate Limiter]
    M3 --> M4[JWT / API Key Authentication]
    M4 --> M5[RBAC & Scope Authorization]
    M5 --> M6[Input Validation & Sanitization]
    M6 --> SVC[FastAPI Service Execution]
```

---

### 2. Authentication Enforcement

HMS supports two mutually exclusive, strictly authenticated identity mechanisms:
1. **User JWT Authentication**:
   - Transmitted via `Authorization: Bearer <JWT>`.
   - Validated against active user sessions, MFA verification status (Module 4.31), and token revocation blacklists.
2. **Machine-to-Machine (M2M) API Key Authentication**:
   - Transmitted via `X-API-Key: hms_live_...` header.
   - Evaluated using constant-time cryptographic hash comparison (`key_hash`).
   - Checks expiration, revocation state, IP whitelist boundaries, and requested scope permissions.

---

### 3. Server-Side Scope Enforcement

Every administrative and programmatic endpoint declares explicit role and scope dependencies. Relying on client-side routing guards is strictly forbidden.

| Scope Identifier | Permitted Operations |
| :--- | :--- |
| `api.read` | Read-only inspection of API metadata, version catalogs, and integration registry. |
| `api.keys_manage` | Creation, rotation, and revocation of M2M API keys. |
| `api.integrations_manage`| Configuration, testing, and synchronization of external service adapters. |
| `api.webhooks_manage` | Registration of outbound webhook subscriptions and delivery inspection. |
| `api.analytics_view` | Inspection of API telemetry dashboards, throughput graphs, and error metrics. |
| `api.inbound_receive` | Reception of signed external webhook payloads. |

---

### 4. Input Sanitization & Information Leakage Prevention

- **100% Parameterized SQL Execution**: Parameter substitution prevents SQL injection attacks across all database access layers.
- **Defensive Error Sanitization**: Internal database paths (`hostel_web.db`), stack traces, and credential dumps are caught and masked by global middleware before delivery to clients.
- **CORS Hardening**: Strict origin whitelisting prevents unauthorized browser-based cross-site API access.
