# Log Retention, Archival & Access Control Policy

## Overview
Operational logs (`observability_logs`) and performance metrics (`observability_request_metrics`) are governed by strict retention lifecycles to prevent storage exhaustion while preserving necessary operational context for post-incident investigations.

---

## 1. Retention Windows

- **Operational Debug Logs (`DEBUG`, `INFO`)**: Retained for **14 days**.
- **Error & Exception Traces (`WARNING`, `ERROR`, `CRITICAL`)**: Retained for **30 days**.
- **Request Performance Metrics**: Retained for **7 days** (summarized into hourly rollups).
- **Frontend Error Logs**: Retained for **30 days**.
- **Formal Audit Logs (`audit_logs`)**: Retained for **7 years** (governed separately by Prompt 48 Data Retention & Privacy Policy).

---

## 2. Controlled Purge Protocol (`POST /api/v1/observability/logs/purge`)

To execute a controlled purge:
1. **Access Restricted**: Only Super Admin (`role 1`) and IT Admin (`role 22`) with `observability.manage` permission can invoke the purge API.
2. **Explicit Confirmation**: The payload must include `confirmation: true`.
3. **Audit Trail**: Every execution logs the number of deleted records, cutoff timestamp, and operator user ID.

```json
{
  "older_than_days": 30,
  "confirmation": true
}
```

---

## 3. Log Redaction & Security Enforcement

- **No Plaintext Passwords or Tokens**: All request strings, messages, and payloads pass through `redact_sensitive_value` prior to persistence.
- **Traceback Sanitization**: Error responses returned over HTTP exclude raw file paths and system details. Full structured tracebacks are restricted to authenticated database logs.
- **Export Control**: Downloading raw log dumps requires `observability.logs_export` permission.
