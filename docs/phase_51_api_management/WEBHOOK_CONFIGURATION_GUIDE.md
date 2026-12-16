# Webhook Configuration & Security Guide

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Standard:** Cryptographic HMAC Signatures, Replay Defense & Guaranteed Delivery

---

### 1. Inbound Webhook Defense

Inbound webhooks (e.g. from payment gateways or external turnstiles) are received at:
```http
POST /api/v1/api-management/webhooks/inbound/{provider}
```

```mermaid
sequenceDiagram
    participant PG as External Gateway (Razorpay/Turnstile)
    participant WH as Inbound Webhook Receiver
    participant LOG as inbound_webhook_logs Table

    PG->>WH: POST /webhooks/inbound/razorpay (Headers: X-Signature, X-Timestamp)
    WH->>LOG: Check event_id for replay
    alt Event ID already exists
        LOG-->>WH: Duplicate detected
        WH-->>PG: 400 Bad Request (Duplicate Event)
    else Event ID is fresh
        WH->>WH: Verify timestamp within 300s
        WH->>WH: Verify HMAC-SHA256 signature against secret
        alt Signature Valid
            WH->>LOG: Log Processed event
            WH-->>PG: 200 OK (Accepted)
        else Signature Invalid
            WH->>LOG: Log Rejected event
            WH-->>PG: 400 Bad Request (Signature Mismatch)
        end
    end
```

#### 1.1 Inbound Verification Rules
1. **Cryptographic Validation**: Inbound payloads MUST include an `X-Signature` header matching `HMAC_SHA256(secret, payload)`.
2. **Timestamp Freshness**: Payloads MUST include an `X-Timestamp` header. Any request with skew $> 300\text{ seconds}$ is rejected to eliminate replay windows.
3. **Idempotent Replay Prevention**: The `event_id` is validated against `inbound_webhook_logs(event_id)`. Reused event IDs are flagged as duplicates and rejected.

---

### 2. Outbound Webhook Subscriptions

Authorized administrators can register webhook receivers at:
```http
POST /api/v1/api-management/webhooks/endpoints
```
Payload:
```json
{
  "target_url": "https://audit.university.edu/events",
  "description": "Enterprise Audit Integration",
  "event_subscriptions": [
    "student.admitted",
    "payment.received",
    "outpass.approved"
  ],
  "secret_key": "custom_shared_hmac_secret"
}
```

#### 2.1 Outbound Event Delivery Dispatch
When an event triggers inside HMS:
1. Active endpoints subscribed to the event type are queried.
2. The payload is signed with the endpoint's secret key (`X-HMS-Signature: <HMAC-SHA256>`).
3. The delivery attempt is logged in `webhook_deliveries` with latency, HTTP status code, and response preview.
4. Automatic retries with exponential backoff are attempted up to `max_retries`.
