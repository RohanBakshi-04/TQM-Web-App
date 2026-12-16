# Machine-to-Machine API Key Management Guide

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Standard:** Cryptographic Storage & Zero Plaintext Exposure

---

### 1. API Key Architecture & Design

Machine-to-Machine (M2M) API keys provide programmatic access for external partners, mobile applications, hardware peripherals, and campus services.

```mermaid
sequenceDiagram
    participant Admin as Authorized Administrator
    participant API as API Management Service
    participant DB as SQLite api_keys Table
    participant Client as M2M External Client

    Admin->>API: POST /api/v1/api-management/keys (name, scopes, rate_limit)
    API->>API: Generate raw key: hms_live_<32 hex bytes>
    API->>API: Compute SHA-256 hash
    API->>DB: INSERT prefix (hms_live_7a8b...), hash, scopes, expiry
    API-->>Admin: 201 Created: {raw_api_key, prefix, scopes} (SHOWN ONCE)
    
    Note over Client,API: Subsequent Programmatic Request
    Client->>API: GET /api/v1/students (Header X-API-Key: hms_live_...)
    API->>API: Compute SHA-256 hash of incoming key
    API->>DB: SELECT WHERE key_hash = ? AND is_active = 1
    DB-->>API: Key Verified: Scopes ['students.read']
    API-->>Client: 200 OK Resident Data
```

---

### 2. Security Guarantees & Lifecycle Rules

1. **Format & Entropy**:
   - Keys follow the standard prefix format: `hms_live_<32 hex chars>` (128 bits of entropy generated via OS CSPRNG).
2. **Cryptographic Storage**:
   - Plaintext keys are **never stored** in the database, memory caches, or log files.
   - Only the SHA-256 digest (`key_hash`) is persisted.
3. **Prefix Display**:
   - The UI and API listings expose only the first 14 characters followed by an ellipsis (`hms_live_7a8b...`) for auditing identification.
4. **Immediate Revocation**:
   - Revoking a key sets `is_active = 0` with an explicit administrative justification (`revocation_reason`).
   - Cached sessions are invalidated instantly.
5. **Seamless Rotation**:
   - Calling `/keys/{id}/rotate` revokes the predecessor key and provisions an identically scoped replacement without manual schema reconfiguration.
6. **Usage Auditing**:
   - Every request authenticated via API key records endpoint path, response timing, HTTP status, and client IP into `api_key_usage_logs`.
