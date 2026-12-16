# Module 4.31: Active Session Management Guide

### 1. Overview of Session Engine

The HMS Active Session Management engine tracks, audits, and controls all authenticated user sessions across heterogeneous devices and networks. It records client devices, browsers, operating systems, and IP addresses, enabling zero-trust monitoring and swift revocation.

```mermaid
flowchart LR
    subgraph ClientDevices [Client Devices]
        D1[Desktop Workstation]
        D2[Mobile Smartphone]
        D3[Tablet Browser]
    end

    subgraph SessionLayer [Session Management Service]
        Parser[User-Agent & IP Parser]
        DB_Sess[(active_user_sessions)]
        TokenVersion[users.token_version]
    end

    D1 -->|Login| Parser
    D2 -->|Login| Parser
    D3 -->|Login| Parser

    Parser -->|Register| DB_Sess
    DB_Sess -->|Query Active Sessions| D1

    D1 -->|Revoke Other Sessions| TokenVersion
    TokenVersion -->|Invalidate JWTs| D2
    TokenVersion -->|Invalidate JWTs| D3
```

---

### 2. Device Fingerprinting & Parsing

The `SessionManagementService` parses incoming HTTP `User-Agent` headers and client IP addresses into structured session metadata:

| Attribute | Extracted Values | Parsing Logic |
| :--- | :--- | :--- |
| **Browser** | Chrome, Edge, Firefox, Safari, Opera, Bot / Crawler, Standard Client | Case-insensitive inspection of engine tokens; distinguishes Edge (`Edg/`) from Chrome (`Chrome/`). |
| **Operating System** | Windows, macOS, iOS, Android, Linux, Unknown OS | Regex matches for platform identifiers (`Windows NT`, `iPhone`, `Android`, etc.). |
| **Device Type** | `desktop`, `mobile`, `tablet`, `bot` | Classifies based on mobility and tablet flags (`iPad`, `Tablet`). |
| **IP Address** | Client IPv4 / IPv6 | Evaluates `X-Forwarded-For` from trusted reverse proxies or falls back to direct client host. |

---

### 3. Session Lifecycles & Timeouts

1. **Sliding Idle Timeout**:
   - Default: **15 minutes** (900 seconds).
   - Each authorized API call refreshes `last_activity_at`. If `(now - last_activity_at) > idle_timeout_minutes`, the session is treated as expired.
2. **Absolute Session Lifetime**:
   - Default: **12 hours** (720 minutes).
   - Regardless of user activity, if `(now - created_at) > absolute_lifetime_hours`, the session expires, requiring fresh re-authentication.

---

### 4. Revocation Protocols

1. **Selective Single Session Revocation**:
   - User or administrator targets a specific `session_id`.
   - The session row is flagged `is_revoked = 1`, `revoked_at = CURRENT_TIMESTAMP`, and `revocation_reason` is recorded.
   - An audit event `AUTH_SESSION_REVOKED` is dispatched.
2. **Logout from All Other Devices**:
   - The user selects "Sign out of all other sessions".
   - All rows in `active_user_sessions` for that `user_id` where `session_id != current_session_id` and `is_revoked = 0` are marked revoked.
   - The user's `token_version` in the `users` table is incremented by 1.
   - All issued JWT access and refresh tokens stamped with earlier token versions are immediately rejected across all endpoints.
