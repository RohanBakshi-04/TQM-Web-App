# Module 4.31: JWT Architecture & Token Security Specification

### 1. JSON Web Token Architecture

The Hostel Management System utilizes standard RFC 7519 JSON Web Tokens (JWT) signed with HMAC-SHA256 (`HS256`).

#### 1.1 Access Token Payload
```json
{
  "sub": 1,
  "username": "superadmin",
  "email": "superadmin@hostel.edu",
  "roles": ["super_admin"],
  "token_version": 4,
  "exp": 1731998400,
  "iat": 1731994800,
  "jti": "550e8400-e29b-41d4-a716-446655440000"
}
```

#### 1.2 Claims Breakdown
- `sub`: Integer Primary Key of the user in the `users` table.
- `username`: Unique username string.
- `roles`: List of assigned institutional stakeholder roles (from the 32 system roles).
- `token_version`: Monotonically increasing integer tracking session validity.
- `exp`: Epoch expiration timestamp (15 minutes for access tokens).
- `iat`: Issued-at epoch timestamp.
- `jti`: Cryptographically random UUID4 preventing token replay.

---

### 2. Immediate Token Invalidation via `token_version`

Stateless JWT architectures historically suffered from the inability to revoke tokens before their natural expiration. The HMS resolves this using database-backed `token_version` verification in `get_current_user`:

```python
# Token Verification in auth_dependencies.py
user_row = conn.execute("SELECT id, is_active, token_version FROM users WHERE id = ?;", (payload["sub"],)).fetchone()

if user_row["token_version"] != payload.get("token_version", 1):
    raise HTTPException(
        status_code=401,
        detail="Token has been invalidated due to session revocation or password change. Please log in again."
    )
```

#### Invalidation Triggers:
1. **Password Change / Reset**: Increments `token_version` by 1.
2. **Logout from All Devices**: Increments `token_version` by 1.
3. **Account Deactivation / Lockout**: Setting `is_active = 0` or `token_version = token_version + 1` immediately invalidates active tokens.
4. **MFA Disablement**: Increments `token_version` to prevent hijacking.

---

### 3. Token Transmission & Storage Security

- **Access Token**: Returned in JSON response for client-side Authorization header (`Bearer <access_token>`). Kept exclusively in-memory on frontend (never persisted to `localStorage`).
- **Refresh Token**: Stored in HTTP-only, Secure (in production), SameSite=Lax cookie (`refresh_token`). Accessible only by `/api/v1/auth/refresh` and `/api/v1/auth/logout`.
- **CSRF Protection**: SameSite cookie policy combined with application-level header verification prevents Cross-Site Request Forgery on token refresh flows.
