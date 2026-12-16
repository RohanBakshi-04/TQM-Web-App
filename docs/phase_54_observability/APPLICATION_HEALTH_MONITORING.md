# Application Health & Dependency Monitoring Guide

## Overview
The HMS health check subsystem provides tiered visibility into process responsiveness, database connectivity, and the operational status of all critical dependencies.

---

## 1. Health Probe Endpoints

### 1.1 Liveness Probe (`GET /api/v1/observability/health/liveness`)
- **Purpose**: Verifies that the FastAPI process is alive, listening, and that the async event loop has not hung.
- **Success Criteria**: Returns HTTP 200 with process ID, uptime in seconds, and UTC timestamp.
- **Usage**: Configured as the Kubernetes/Container `livenessProbe`.

### 1.2 Readiness Probe (`GET /api/v1/observability/health/readiness`)
- **Purpose**: Confirms that the backend can connect to the SQLite database and execute read/write transactions.
- **Success Criteria**: Executes `SELECT 1;` within 100ms. Returns HTTP 200 with ping latency.
- **Failure Behavior**: Returns HTTP 503 `Service Unavailable` if database is locked or corrupted.
- **Usage**: Configured as the Kubernetes/Container `readinessProbe` to route traffic only to ready pods.

### 1.3 Subsystem Dependency Health (`GET /api/v1/observability/health/dependencies`)
- **Purpose**: Deep inspection of all 11 core application subsystems.
- **Payload Schema**:
```json
{
  "overall_status": "HEALTHY",
  "timestamp": "2026-11-19T06:50:00Z",
  "subsystems": [
    {
      "name": "Backend Application",
      "status": "HEALTHY",
      "latency_ms": 0.1,
      "details": { "uptime_seconds": 1420.5 }
    },
    {
      "name": "SQLite Database",
      "status": "HEALTHY",
      "latency_ms": 1.2,
      "details": {
        "engine": "SQLite v3.45.1",
        "journal_mode": "WAL",
        "db_size_mb": 42.15,
        "wal_size_mb": 1.05
      }
    },
    {
      "name": "Background Workers",
      "status": "HEALTHY",
      "details": { "total_registered": 2, "online_workers": 2 }
    },
    {
      "name": "Background Job Queues",
      "status": "HEALTHY",
      "details": { "pending": 0, "processing": 0, "failed": 0, "dead_letter_count": 0 }
    },
    {
      "name": "File Storage",
      "status": "HEALTHY",
      "details": { "total_gb": 476.2, "free_gb": 128.4, "free_percent": 27.0 }
    },
    {
      "name": "Backup Engine",
      "status": "HEALTHY",
      "details": { "status": "VERIFIED", "last_backup_id": "backup_20261118" }
    }
  ]
}
```

---

## 2. Health State Transitions

- `HEALTHY`: All 11 subsystems operating within normal SLAs.
- `DEGRADED`: Non-critical warnings detected (e.g., dead letters in DLQ, free disk space between 10% and 15%, offline sync conflicts pending). System continues serving user requests.
- `CRITICAL`: Vital core service failure (database disconnected, disk full < 5%). Triggers high-priority operational alerts.
