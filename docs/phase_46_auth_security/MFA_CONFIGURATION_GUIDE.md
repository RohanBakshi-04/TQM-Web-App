# Module 4.31: Multi-Factor Authentication (MFA) Configuration Guide

### 1. Overview of MFA Engine

The Hostel Management System implements standard RFC 6238 Time-based One-Time Passwords (TOTP). It operates with zero external dependencies, leveraging Python's native standard library (`hmac`, `hashlib`, `struct`, `base64`, `secrets`, `time`).

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Admin
    participant Client as Frontend / App
    participant API as /api/v1/auth/mfa
    participant MFASvc as MFAService
    participant DB as SQLite DB

    User->>Client: Click "Enable Two-Factor Authentication"
    Client->>API: POST /api/v1/auth/mfa/enroll/initiate
    API->>MFASvc: initiate_mfa_enrollment(user_id)
    MFASvc->>MFASvc: Generate 20-byte Base32 secret
    MFASvc->>DB: Upsert secret (mfa_enabled=0)
    MFASvc-->>Client: Return secret & otpauth:// URI
    Client->>User: Display QR Code & Manual Secret Key
    User->>Client: Enter 6-digit Code from Authenticator
    Client->>API: POST /api/v1/auth/mfa/enroll/confirm
    API->>MFASvc: confirm_mfa_enrollment(user_id, code)
    MFASvc->>MFASvc: Verify TOTP against stored secret (drift ±1 step)
    MFASvc->>MFASvc: Generate 8 alphanumeric recovery codes (XXXX-XXXX)
    MFASvc->>DB: Store SHA-256 hashed codes & activate (mfa_enabled=1)
    MFASvc-->>Client: Return verified=True & 8 plaintext recovery codes
    Client->>User: Display recovery codes for secure backup
```

---

### 2. RFC 6238 Algorithm Specification

1. **Secret Generation**:
   - 20 random cryptographically secure bytes generated via `secrets.token_bytes(20)`.
   - Encoded as RFC 4648 Base32 string (padding characters stripped).
2. **Time Step Window**:
   - Step interval: $T_0 = 30$ seconds.
   - Counter: $C = \lfloor \frac{\text{unix\_time}}{30} \rfloor$.
3. **HMAC-SHA1 Computation**:
   - $K = \text{Base32Decode}(\text{secret})$.
   - $H = \text{HMAC-SHA1}(K, \text{struct.pack}(">Q", C))$.
4. **Dynamic Truncation**:
   - $\text{offset} = H[19] \& 0x0F$.
   - $\text{binary} = (H[\text{offset}] \& 0x7F) \ll 24 \mid (H[\text{offset}+1] \& 0xFF) \ll 16 \mid (H[\text{offset}+2] \& 0xFF) \ll 8 \mid (H[\text{offset}+3] \& 0xFF)$.
   - $\text{OTP} = (\text{binary} \pmod{10^6})$ formatted as a zero-padded 6-digit string.
5. **Drift Tolerance**:
   - Verified for intervals $C-1$, $C$, and $C+1$, allowing for up to $\pm 30$ seconds of clock desynchronization between user device and server.

---

### 3. Backup Recovery Codes

- **Quantity**: 8 single-use codes per enrollment.
- **Format**: `[A-Z0-9]{4}-[A-Z0-9]{4}` (e.g., `A9F2-K89D`).
- **Storage**: Plaintext codes are displayed to the user exactly once during enrollment or regeneration. The database stores only the hex digest of `SHA-256(code.strip().upper())`.
- **Consumption Lifecycle**:
  - When a recovery code is presented, the system calculates its SHA-256 hash.
  - Queries `user_mfa_recovery_codes` where `user_id = :uid`, `code_hash = :hash`, and `is_used = 0`.
  - Upon successful match, immediately updates `is_used = 1` and `used_at = CURRENT_TIMESTAMP`.
  - Re-use of any previously consumed recovery code is rejected.

---

### 4. Recovery Code Regeneration & Disablement

- **Regeneration**: Calling `POST /api/v1/auth/mfa/recovery-codes/regenerate` invalidates all existing recovery codes for the user and generates 8 fresh codes.
- **Secure Disablement**: Calling `POST /api/v1/auth/mfa/disable` requires the user's current account password. If password verification passes, `mfa_enabled` is set to `0`, the secret is purged, and all recovery codes are deleted.
