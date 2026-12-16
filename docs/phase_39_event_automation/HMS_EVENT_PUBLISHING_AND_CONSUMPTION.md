# Phase 39 — Event Publishing & Consumption Guide

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Publishing Event Envelopes

Events are published via `POST /api/v1/events/publish` or internally through `EventIntegrationEngine.publish_event(envelope, current_user)`.

### Event Envelope Format
```json
{
  "event_code": "FINANCE.PAYMENT_VERIFIED",
  "source_module": "Finance",
  "source_record_reference": "PAY-202611-0082",
  "institution_id": 1,
  "campus_id": 1,
  "priority": "High",
  "correlation_id": "EVT-20261118-912A34F0",
  "causation_id": null,
  "idempotency_key": "IDEMP-PAY-20261118-0082",
  "payload": {
    "payment_id": 8801,
    "invoice_id": 401,
    "student_id": 5,
    "amount": 22000.0,
    "receipt_no": "REC-8801"
  },
  "metadata": {
    "client_ip": "10.0.1.20",
    "gateway_provider": "Razorpay"
  }
}
```

---

## 2. Transactional Outbox Pattern

To eliminate race conditions between source database commits and event delivery:
1. `published_events` and `event_outbox` write in the same atomic database transaction.
2. The Outbox processor marks events `Pending` $\to$ `Processing` $\to$ `Delivered`.
3. In the event of system restart or transient crash, pending outbox records are resumed with exponential backoff.

---

## 3. Consumer Subscriptions

Registered consumers (`event_consumers`) subscribe to specific event codes via `event_subscriptions`:
- **Handler Mapping**: Dispatches directly to approved Python service callables or internal routes.
- **Consumption History**: Records each consumer invocation in `event_consumption_history` with execution latency, status (`Success`, `Failed`), and error diagnostics.
