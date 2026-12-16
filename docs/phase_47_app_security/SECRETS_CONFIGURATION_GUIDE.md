# Module 4.32: Secrets Management & Environment Configuration Guide

### 1. Configuration Architecture

The HMS configuration engine (`backend.app.config.Settings`) manages environment-driven secrets, database parameters, and network policies with strict validation.

```mermaid
graph TD
    Env[.env / Environment Variables] --> Settings[Settings Object]
    Settings --> Val{validate_production_secrets}
    
    Val -->|APP_ENV=development| AllowDev[Safe Dev Defaults Permitted]
    Val -->|APP_ENV=production| EnforceProd{Check Secret Strength & Demo Seeding}
    
    EnforceProd -->|Key < 32 chars or Default Placeholder| Fail[Raise ValueError: Halts Boot]
    EnforceProd -->|Demo Seeding Enabled| Fail2[Raise ValueError: Disallow Demo in Prod]
    EnforceProd -->|Strong Random Key >= 32 chars| Pass[Production Boot Approved]
```

---

### 2. Configuration Profiles

| Setting Parameter | Development Profile | Testing Profile | Production Profile |
| :--- | :--- | :--- | :--- |
| `APP_ENV` | `development` | `testing` | `production` |
| `DEBUG` | `True` | `False` | `False` (Enforced) |
| `SECRET_KEY` | Development default permitted | Dynamic test key | **Cryptographically strong >= 32 chars** |
| `JWT_SECRET_KEY` | Development default permitted | Dynamic test key | **Cryptographically strong >= 32 chars** |
| `ENABLE_DEMO_SEEDING` | `auto` / `True` | `False` | **`False` (Enforced: Cannot be True)** |
| `ENABLE_SQLITE_WAL` | `True` | `True` | `True` |
| `CORS_ORIGINS` | `localhost`, `127.0.0.1` | Local test mock | Explicit institutional domain only |
| `ACCESS_TOKEN_EXPIRE` | 30 minutes | 60 minutes | 15 minutes |

---

### 3. Secret Rotation Protocols

#### 3.1 JWT Secret Key Rotation
When rotating `JWT_SECRET_KEY`:
1. Generate a new 64-character hex key: `python -c "import secrets; print(secrets.token_hex(32))"`.
2. Update environment variable `JWT_SECRET_KEY` on production deployment.
3. Users authenticate and receive fresh tokens signed with the new key.
4. To force immediate re-authentication across all active users, increment `token_version` in the `users` table:
   ```sql
   UPDATE users SET token_version = token_version + 1;
   ```

#### 3.2 Accidental Secret Exposure Remediation
If any production secret or credential is inadvertently exposed in logs, commits, or tickets:
1. **Never Merely Delete**: Deleting or editing a secret file does not invalidate keys that may have been copied.
2. **Immediate Key Invalidation**: The exposed credential must be treated as fully compromised and immediately replaced in production environment configurations.
3. **Session Revocation**: Execute `UPDATE users SET token_version = token_version + 1;` to terminate all active sessions.
4. **Audit Review**: Query `enterprise_audit_events` for unauthorized administrative or login activity during the exposure window.
