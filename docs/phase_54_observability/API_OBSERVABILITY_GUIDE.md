# API Observability & Performance Metrics Guide

## Overview
API observability captures request-level execution metrics, calculates rolling latency percentiles, error rates, and endpoint distribution to satisfy Total Quality Management Goal Q05 (Response Time Reduction).

---

## 1. Metrics Monitored

- **Request Volume**: Total requests processed within sliding time windows (1h, 24h).
- **Latency Percentiles**:
  - `P50` (Median Response Time): Typical user-experienced latency.
  - `P95` (95th Percentile): Quality indicator for complex lookups and reports.
  - `P99` (99th Percentile): Boundary latency identifying edge-case bottlenecks.
  - `avg_ms` & `max_ms`: Overall arithmetic average and peak duration.
- **Error Rates**:
  - Total 4xx client errors (validation, unauthenticated, unauthorized).
  - Total 5xx server errors (internal exceptions).
  - `error_rate_pct`: Percentage of requests resulting in failures.
- **Slow Requests**: Count of requests taking longer than 500ms.
- **Top Endpoints**: Most heavily utilized paths sorted by volume and latency.

---

## 2. API Endpoint (`GET /api/v1/observability/metrics/api`)

### Query Parameters
- `window_minutes`: Evaluation window in minutes (default `60`, max `1440`).

### Sample Response
```json
{
  "window_minutes": 60,
  "total_requests": 1250,
  "error_rate_pct": 0.48,
  "status_distribution": {
    "2xx": 1214,
    "3xx": 30,
    "4xx": 4,
    "5xx": 2
  },
  "latency": {
    "p50_ms": 3.45,
    "p95_ms": 18.20,
    "p99_ms": 45.10,
    "avg_ms": 5.12,
    "max_ms": 112.40
  },
  "slow_requests_count": 0,
  "top_endpoints": [
    { "endpoint": "/api/v1/dashboard", "requests": 340, "avg_latency_ms": 4.12 },
    { "endpoint": "/api/v1/attendance", "requests": 210, "avg_latency_ms": 6.80 },
    { "endpoint": "/api/v1/rooms", "requests": 185, "avg_latency_ms": 2.90 }
  ]
}
```

---

## 3. Response Headers Injection
Every API response from the HMS backend includes:
- `X-Response-Time-Ms`: Precise execution duration (e.g., `4.120`).
- `X-Correlation-ID`: Universal tracing token.
- `X-Request-ID`: Unique identifier for the individual HTTP request.
