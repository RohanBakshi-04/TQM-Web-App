# Phase 39 — API Reference: Event-Driven Automation

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  
**Router Base Path:** `/api/v1/events`  
**Security:** JWT Bearer Auth with RBAC permission enforcement  

---

## 1. Endpoints Summary

| Method | Endpoint | Description | Required Permission |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/events/registry` | List registered domain events | `events.view` |
| `POST` | `/api/v1/events/registry` | Register new event & schema | `events.manage` |
| `GET` | `/api/v1/events/registry/{event_code}` | Get event schema definition | `events.view` |
| `POST` | `/api/v1/events/registry/{event_code}/versions` | Add new schema version | `events.manage` |
| `POST` | `/api/v1/events/publish` | Publish event envelope with idempotency | `events.publish` |
| `GET` | `/api/v1/events/consumers` | List registered event consumers | `events.view` |
| `POST` | `/api/v1/events/consumers` | Register new event consumer | `events.manage` |
| `GET` | `/api/v1/events/subscriptions` | List consumer event subscriptions | `events.view` |
| `POST` | `/api/v1/events/subscriptions` | Create consumer event subscription | `events.manage` |
| `GET` | `/api/v1/events/rules` | List automation rules | `automation.view` |
| `POST` | `/api/v1/events/rules` | Create new automation rule | `automation.manage` |
| `GET` | `/api/v1/events/rules/{rule_id}` | Retrieve automation rule detail | `automation.view` |
| `POST` | `/api/v1/events/rules/dry-run` | Dry-run simulation of rule | `automation.dryrun` |
| `GET` | `/api/v1/events/dead-letters` | List dead-letter queue records | `events.view` |
| `POST` | `/api/v1/events/replay` | Trigger event replay | `events.replay` |
| `GET` | `/api/v1/events/integrations` | List integration registry items | `integrations.view` |
| `POST` | `/api/v1/events/integrations` | Register new integration | `integrations.manage` |
| `GET` | `/api/v1/events/monitoring/dashboard` | Executive integration & event KPIs | `events.view` |

---

## 2. Sample Request & Response

### Publish Event (`POST /api/v1/events/publish`)
**Request:**
```json
{
  "event_code": "FINANCE.PAYMENT_VERIFIED",
  "source_module": "Finance",
  "source_record_reference": "PAY-202611-0082",
  "idempotency_key": "IDEMP-PAY-202611-0082",
  "payload": {
    "payment_id": 8801,
    "invoice_id": 401,
    "student_id": 5,
    "amount": 22000.0,
    "receipt_no": "REC-8801"
  }
}
```

**Response (200 OK):**
```json
{
  "event_id": "EVT-20261118-8A31F022",
  "event_code": "FINANCE.PAYMENT_VERIFIED",
  "status": "Processed",
  "priority": "High",
  "correlation_id": "EVT-20261118-8A31F022",
  "idempotency_key": "IDEMP-PAY-202611-0082",
  "event_timestamp": "2026-11-18 23:00:00",
  "consumers_notified": 1,
  "rules_triggered": 1
}
```
