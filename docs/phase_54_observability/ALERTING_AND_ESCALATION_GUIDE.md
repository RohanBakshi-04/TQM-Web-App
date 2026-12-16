# Alerting, Cooldown & Incident Escalation Guide

## Overview
The HMS Alerting Engine monitors system health, performance thresholds, and security incidents. It automatically generates operational alert events, suppresses duplicate alerts via configurable cooldown windows, and routes notifications via Prompt 36 (Notification Engine) and Prompt 38 (Task SLA Escalation).

---

## 1. Built-In Alert Rules Matrix

| Rule Code | Monitored Metric | Condition | Severity | Cooldown | Default Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `RULE_HIGH_ERROR_RATE` | `api_error_rate_pct` | `> 5.0%` | ERROR | 15 mins | Dispatches admin notification; logs error incident. |
| `RULE_SLOW_API_P95` | `api_p95_latency_ms` | `> 500ms` | WARNING | 15 mins | Emits performance advisory; flags slow endpoints. |
| `RULE_DATABASE_BUSY` | `db_busy_count` | `> 3` | CRITICAL | 10 mins | Alerts database admin; triggers automated diagnostic snapshot. |
| `RULE_JOB_DEAD_LETTER` | `dead_letter_count` | `> 0` | ERROR | 30 mins | Emits DLQ alert requiring administrative review. |
| `RULE_NO_ACTIVE_WORKERS`| `active_worker_count`| `< 1` | CRITICAL | 10 mins | Escalates worker outage to IT administrator. |
| `RULE_LOW_DISK_SPACE` | `disk_free_pct` | `< 10.0%` | WARNING | 60 mins | Advises storage cleanup; purges expired debug logs. |
| `RULE_AUTH_FAILURES_SPIKE`| `auth_failures_5m`| `> 10` | WARNING | 15 mins | Flags potential brute-force attack on login routes. |
| `RULE_UNVERIFIED_BACKUP`| `backup_age_hours` | `> 26 hrs` | WARNING | 120 mins | Alerts system owner of missed daily backup verification. |

---

## 2. Cooldown & Deduplication Mechanics

To prevent alert fatigue and notification storms during continuous failure states:
1. When an alert rule fires, `observability_alert_events` records the trigger event.
2. If subsequent evaluations detect the same metric condition before `cooldown_minutes` has elapsed, the event is marked **SUPPRESSED**.
3. Once the metric returns within safe thresholds or the cooldown window expires, new evaluations can fire.

---

## 3. Alert Resolution Lifecycle

Alerts remain in `TRIGGERED` status until an authorized user resolves them:
- **API Endpoint**: `POST /api/v1/observability/alerts/{alert_id}/resolve`
- **Payload**:
```json
{
  "notes": "Verified root cause: Network hiccup resolved by upstream provider.",
  "confirmation": true
}
```
- Resolution updates `status = 'RESOLVED'`, sets `resolved_at`, and binds `resolved_by_user_id` for compliance audits.
