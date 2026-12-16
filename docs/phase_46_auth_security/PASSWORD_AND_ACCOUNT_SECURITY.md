# Module 4.31: Password Complexity, History & Account Security Policy

### 1. Password Complexity Standards

The HMS enforces institutional-grade password complexity on all user registrations, profile updates, and administrator resets:

| Requirement | Standard | Validation Rule |
| :--- | :--- | :--- |
| **Minimum Length** | 10 Characters | `len(password) >= 10` |
| **Uppercase Character** | At least 1 | `any(c.isupper() for c in password)` |
| **Lowercase Character** | At least 1 | `any(c.islower() for c in password)` |
| **Numeric Digit** | At least 1 | `any(c.isdigit() for c in password)` |
| **Special Symbol** | At least 1 | `any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)` |

---

### 2. Password History & Reuse Prevention

To prevent rotating between recent passwords, the system maintains historical records in `user_password_history`:

- **Retention Depth**: Configurable via security policy (default: **5 passwords**).
- **Verification**: When a user attempts to change their password:
  1. The new password hash is compared against current `users.password_hash`.
  2. The candidate password is tested via `bcrypt.checkpw()` against the last $N$ hashes in `user_password_history`.
  3. If any match occurs, the request fails with `HTTP 400: Password cannot be the same as any of your last 5 passwords`.
- **Automatic Pruning**: Upon saving a new password, the system inserts the previous hash into `user_password_history` and deletes records outside the retention window.

---

### 3. Account Lockout & Brute-Force Defense

1. **Failure Counter**:
   - Each failed authentication increment `failed_login_attempts` in `users`.
2. **Lockout Trigger**:
   - Default threshold: **5 consecutive failed attempts**.
   - Upon reaching 5 failures, `locked_until` is set to `CURRENT_TIMESTAMP + 15 minutes`.
   - Subsequent authentication attempts immediately reject with `HTTP 429: Account is temporarily locked due to excessive failed attempts. Try again in 15 minutes`.
3. **Success Reset**:
   - A successful login resets `failed_login_attempts = 0` and clears `locked_until = NULL`.

---

### 4. Account Lifecycle States

The HMS identity model supports 5 discrete account statuses:

```mermaid
stateDiagram-v2
    [*] --> PENDING_APPROVAL: Registration
    PENDING_APPROVAL --> ACTIVE: Admin Approval
    ACTIVE --> LOCKED: 5 Failed Logins
    LOCKED --> ACTIVE: 15 Min Expiry / Admin Unlock
    ACTIVE --> SUSPENDED: Disciplinary / Policy Violation
    SUSPENDED --> ACTIVE: Reinstatement
    ACTIVE --> DEACTIVATED: Graduation / Resignation
    DEACTIVATED --> [*]
```
