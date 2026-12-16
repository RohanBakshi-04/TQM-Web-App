# Environment Configuration & Separation Guide

## Overview
The HMS defines four strictly isolated deployment environments. Each environment maintains separate database paths, logging configurations, security policies, and credential stores.

---

## 1. Environment Profiles Matrix

| Parameter | Development | Testing | Staging | Production |
| :--- | :--- | :--- | :--- | :--- |
| `APP_ENV` | `development` | `testing` | `staging` | `production` |
| `DEBUG` | `True` | `False` | `False` | `False` |
| `SECRET_KEY` | Min 32 chars (Local) | Min 32 chars (Isolated) | Secret Store Managed | Cryptographic Random (Vault) |
| `DATABASE_PATH` | `data/hostel_web.db` | `data/test_hms.db` | `data/staging_hms.db` | `data/hostel_web.db` |
| `ENABLE_DEMO_SEEDING`| `auto` | `True` | `False` | `False` |
| `LOG_LEVEL` | `DEBUG` / `INFO` | `INFO` | `INFO` | `WARNING` / `ERROR` |
| `CORS_ORIGINS` | `localhost:8000` | Mock clients | Staging domain | Strict institutional domain |

---

## 2. Configuration Best Practices

1. **No Committed Production Secrets**:
   - `.env` files are excluded from Git version control via `.gitignore`.
   - `.env.example` provides the authoritative structural template.
2. **Startup Secret Validation**:
   - The application strictly refuses to start in `production` if `SECRET_KEY` or `JWT_SECRET_KEY` contains placeholder strings or is less than 32 characters in length.
3. **Data Protection Across Environments**:
   - Production personal data (student records, medical notes, parental contacts) must never be copied to development or testing environments without explicit pseudonymization.
