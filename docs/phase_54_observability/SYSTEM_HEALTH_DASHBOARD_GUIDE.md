# Centralized System Health Dashboard Guide

## Overview
The Centralized System Health Dashboard provides an executive and operational view of whole-system reliability, uptime KPIs, resource consumption, active alerts, and real-time performance trends.

---

## 1. Dashboard API Endpoint (`GET /api/v1/observability/dashboard`)

### Telemetry Sections Provided
1. **System Banner**: Overall operational status (`HEALTHY`, `DEGRADED`, `CRITICAL`), uptime hours, and data freshness timestamp.
2. **Executive KPI Cards**:
   - `uptime_hours`: Continuous uptime since last restart.
   - `total_api_requests_1h`: Request volume in the preceding 60 minutes.
   - `api_error_rate_pct`: Current error rate percentage.
   - `p95_latency_ms`: 95th percentile response latency.
   - `active_alerts_count`: Active alerts currently demanding attention.
   - `disk_free_pct`: Percentage of free host disk space.
3. **Subsystems Status Grid**: Status cards for all 11 core application subsystems with latencies and diagnostics.
4. **Active Alerts Queue**: Real-time list of triggered alerts with severity badges and direct action buttons.
5. **Recent Operational Errors**: Top recent `ERROR` level log entries for rapid diagnosis.
6. **Host Resource Telemetry**: Process RSS memory in MB, CPU utilization %, and total disk usage.

---

## 2. Dashboard Sample Output
```json
{
  "overall_status": "HEALTHY",
  "timestamp": "2026-11-19T06:50:00Z",
  "uptime_seconds": 3600.0,
  "summary_kpis": {
    "uptime_hours": 1.0,
    "total_api_requests_1h": 450,
    "api_error_rate_pct": 0.0,
    "p95_latency_ms": 12.4,
    "active_alerts_count": 0,
    "disk_free_pct": 28.5
  },
  "subsystems": [ ... ],
  "active_alerts": [ ... ],
  "recent_errors": [ ... ]
}
```

---

## 3. Prometheus / Grafana Open Telemetry Integration
In addition to the REST JSON endpoint, metrics are exposed in Prometheus text exposition format at:

`GET /api/v1/observability/metrics/prometheus`

Standard gauges and counters:
- `hms_system_uptime_seconds`
- `hms_api_requests_total`
- `hms_api_error_rate_percent`
- `hms_api_latency_p95_ms`
- `hms_database_size_bytes`
- `hms_database_wal_size_bytes`
- `hms_active_alerts_total`
- `hms_disk_free_percent`
