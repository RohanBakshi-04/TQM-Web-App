# Structured Logging & Sensitive Data Masking Guide

## Overview
This guide defines the logging standards, structured JSON payload schemas, sensitive data redaction policies, and query mechanisms for the Hostel Management System.

---

## 1. Structured JSON Log Schema

All structured logs emitted by `backend/app/utils/structured_logger.py` follow the standardized JSON schema:

```json
{
  "timestamp": "2026-11-19T06:50:00.123456+00:00",
  "level": "INFO",
  "component": "auth_service",
  "module": "auth",
  "message": "User login authenticated successfully",
  "request_id": "REQ-20261119-A1B2C3D4",
  "correlation_id": "CORR-8F9E0D1A2B3C",
  "user_id": 142,
  "duration_ms": 12.45,
  "metadata": {
    "role": "warden",
    "auth_method": "password_mfa"
  }
}
```

### Log Levels
- `DEBUG`: Granular internal diagnostics and step-by-step function traces (disabled in high-load production).
- `INFO`: Normal operational events (successful login, job submission, batch sync complete).
- `WARNING`: Recoverable anomalies (cache miss fallback, rate-limit threshold near, slow query warning).
- `ERROR`: Subsystem failures or unhandled exceptions impacting single requests (database constraint violation, external API timeout).
- `CRITICAL`: Severe conditions threatening overall system stability (database unavailable, storage exhausted).

---

## 2. Sensitive Data Redaction Policies

The system enforces automated regex and key-based masking across all structured logs:

| Sensitive Category | Patterns / Keys Masked | Redaction Output |
| :--- | :--- | :--- |
| **Passwords & Credentials** | `password`, `passwd`, `secret`, `pin` | `[REDACTED]` |
| **Authentication Tokens** | `token`, `jwt`, `api_key`, `Bearer ...` | `Bearer [REDACTED_TOKEN]`, `[REDACTED_JWT]` |
| **Payment Information** | `credit_card`, `card_number`, `cvv` | `[REDACTED_CARD]` |
| **Government Identifiers** | `ssn`, `aadhaar`, `national_id` | `[REDACTED]` |
| **Database URLs** | `postgres://user:pass@...`, `sqlite:///...` | `[REDACTED]` |

---

## 3. Querying Structured Logs via REST API

Authorized administrators (`observability.view` or `observability.logs_export`) can query logs via:

`GET /api/v1/observability/logs`

### Query Parameters
- `level`: Filter by log severity (`INFO`, `WARNING`, `ERROR`, `CRITICAL`).
- `component`: Filter by origin component (e.g., `PaymentService`, `BackgroundWorkers`).
- `correlation_id`: Trace a specific request or background job lifecycle across all modules.
- `search`: Keyword search within message or error category.
- `limit` / `offset`: Standard pagination parameters.
