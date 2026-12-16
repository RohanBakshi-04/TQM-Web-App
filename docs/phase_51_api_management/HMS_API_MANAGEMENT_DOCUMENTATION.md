# HMS API Management, Versioning & External Integration Documentation

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Response Time Reduction & Standardized Integration Protocols

---

### 1. Executive Summary

The Hostel Management System (HMS) Enterprise Edition requires a high-performance, standardized API management framework to coordinate communication among the web application frontend, mobile clients, campus hardware peripherals, and external institutional platforms.

Module 4.36 establishes a centralized API governance layer supporting:
1. **Universal API Standards**: Consistent endpoint semantics, correlation IDs (`X-Correlation-ID`), envelope wrappers, pagination, and RFC 7807/standardized error structures.
2. **Controlled Versioning**: Predictable route versioning (`/api/v1/...` and forward-compatible `/api/v2/...`) with formal RFC 8594 deprecation and sunset headers.
3. **Machine-to-Machine (M2M) API Key Management**: High-entropy token generation (`hms_live_...`), SHA-256 hashed storage, granular scope enforcement, rate limits, and zero plaintext exposure after generation.
4. **Centralized External Integration Framework**: Multi-category adapter registry (Communication, Payments, Identity, Hardware, Institutional Services) featuring circuit breaker fault tolerance (`CLOSED`, `OPEN`, `HALF_OPEN`).
5. **Secure Webhooks**: Asymmetric HMAC-SHA256 signature verification, replay attack prevention, and delivery auditing.
6. **API Telemetry & Diagnostics**: Real-time throughput metrics, latency monitoring, and rate limit alerting.

---

### 2. Centralized API Architecture

```mermaid
flowchart TD
    subgraph Clients
        WEB[Web SPA Frontend]
        MOB[Mobile Flutter / PWA]
        EXT[External Partner Services]
        HW[Campus Hardware / Turnstiles]
    end

    subgraph API Gateway & Governance Layer
        SEC[Security Headers & CORS]
        RATE[Rate Limiter & Size Guard]
        IDEM[Idempotency Checker]
        AUTH[Auth Router / API Key Verifier]
        VER[Version & Deprecation Middleware]
    end

    subgraph Service & Integration Adapters
        COMM[Communication: Email, SMS, Push]
        PAY[Payments: UPI, Gateway]
        ID[Identity: SSO, LDAP]
        HARD[Hardware: Biometric, QR, CCTV, GPS]
        INST[Institutional: SIS, ERP, LMS]
    end

    subgraph Data & Storage Layer
        DB[(hostel_web.db - WAL Mode)]
        KEYS[api_keys / usage_logs]
        INTEG[external_integrations]
        HOOKS[webhook_endpoints / deliveries]
    end

    WEB & MOB --> SEC
    EXT & HW --> SEC
    SEC --> RATE --> IDEM --> AUTH --> VER
    VER --> COMM & PAY & ID & HARD & INST
    COMM & PAY & ID & HARD & INST --> DB
    AUTH --> KEYS
    COMM & PAY & HARD --> HOOKS
    INST --> INTEG
```

---

### 3. Key Operational Invariants Maintained

Phase 51 preserves all 7 core operational invariants:
- **Active Student Cohort:** Exactly 250 verified residents.
- **Room Count:** Exactly 166 physical rooms.
- **Occupied Beds:** Exactly 250 beds assigned.
- **Available Beds:** Exactly 71 beds vacant.
- **Total Registered Beds:** Exactly 321 beds.
- **Foreign Key Violations:** Exactly 0 violations.
- **SQLite Database Integrity:** `PRAGMA integrity_check` = `ok`.
