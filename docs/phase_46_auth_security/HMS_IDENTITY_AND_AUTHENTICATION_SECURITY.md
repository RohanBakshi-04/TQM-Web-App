# Hostel Management System (HMS) Enterprise Edition
## Module 4.31: Identity, Authentication & Session Security Architecture Manual

### 1. Architectural Overview

Module 4.31 establishes an enterprise-grade Identity Security, Multi-Factor Authentication (MFA), and Session Management framework across the Hostel Management System. It safeguards all 32 stakeholder roles, enforces zero-trust identity verification, and provides real-time visibility into active access vectors.

```mermaid
flowchart TD
    User([User / Stakeholder]) -->|1. Credentials| AuthRouter[/api/v1/auth/login]
    AuthRouter --> IdentityService[IdentitySecurityService]
    IdentityService -->|Validate Status & Lockout| DB[(hostel_web.db)]
    AuthRouter -->|Password Verified| MFACheck{MFA Required & Enabled?}
    
    MFACheck -->|Yes| TempToken[Issue Temporary MFA Challenge Token]
    MFACheck -->|No| IssueJWT[Issue Access + Refresh Tokens]
    
    TempToken --> MFARouter[/api/v1/auth/mfa/verify]
    MFARouter --> MFAService[MFAService: TOTP / Recovery Code]
    MFAService -->|Verified| IssueJWT
    
    IssueJWT --> SessionService[SessionManagementService]
    SessionService -->|Register Session| ActiveSessions[(active_user_sessions)]
    SessionService --> AuditEngine[Prompt 45 Audit Trail]
    SessionService --> NotifEngine[Prompt 36 Notifications]
```

---

### 2. Core Pillars of Identity Security

1. **RFC 6238 Standard Time-Based One-Time Passwords (TOTP)**:
   - Compatible with Google Authenticator, Microsoft Authenticator, 1Password, and Authy.
   - 160-bit (20-byte) Base32 cryptographically secure secrets.
   - 30-second time window with drift tolerance ($\pm 1$ step, spanning 90 seconds).
   - Rate limiting and brute-force prevention on challenge verification.

2. **Single-Use Hashed Recovery Codes**:
   - 8 cryptographically generated backup recovery codes per user (format `XXXX-XXXX`).
   - Stored hashed via SHA-256 (`code_hash`) in `user_mfa_recovery_codes`.
   - Single-use consumption flag (`is_used = 1`) timestamped upon invocation.
   - Complete regeneration capability invalidating previous code sets.

3. **Active Multi-Device Session Management**:
   - Tracking device type (desktop, mobile, tablet, bot), operating system, browser engine, client IP, and last activity timestamp.
   - Sliding idle session timeout (configurable, default 15 minutes) and absolute session lifetime (default 12 hours).
   - Selective single session revocation and "Logout from all other devices" operation.
   - Instant token invalidation via `token_version` incrementing in the `users` table.

4. **Institutional Password & Account Policy**:
   - Minimum 10 characters with uppercase, lowercase, numeric, and symbol enforcement.
   - Historical password reuse prevention (default last 5 passwords retained in `user_password_history`).
   - Account lockout threshold (default 5 consecutive failed login attempts).
   - Mandatory MFA enforcement based on role privilege tiers.

---

### 3. Integrated Security Governance

- **Prompt 45 Audit Trail**: Every authentication lifecycle event (`AUTH_LOGIN_SUCCESS`, `AUTH_MFA_ENROLLED`, `AUTH_MFA_DISABLED`, `AUTH_SESSION_REVOKED`, `AUTH_POLICY_UPDATED`) is recorded in `enterprise_audit_events` with SHA-256 chain verification.
- **Prompt 36 Notification Engine**: Real-time multi-channel alerts (SMS/Email/In-App) dispatched on new device login, MFA status alterations, and session revocations.
- **Role-Based Access Control**: Granular permissions (`auth.sessions.view`, `auth.sessions.revoke`, `auth.mfa.manage`, `auth.security.dashboard`, `auth.policy.manage`) assigned across administrative roles.
