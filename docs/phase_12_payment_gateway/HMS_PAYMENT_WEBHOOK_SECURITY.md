# HMS Enterprise Edition — Payment Webhook Security & Idempotency Manual

## 1. Overview
This specification details the server-to-server webhook ingestion pipeline implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**. Webhooks ensure that asynchronous payment events (e.g., student completes UPI payment in background, closes browser window before redirection) are authoritatively captured without data loss or duplicate crediting.

---

## 2. Webhook Ingestion & Security Rules
1. **Cryptographic Signature Verification:**
   Every incoming webhook header (`X-Razorpay-Signature`, `x-webhook-signature`, or `signature`) is validated using HMAC-SHA256 computed over the raw request body with the provider's configured webhook secret. Invalid signatures are rejected with `400 Bad Request`.
2. **Strict Idempotency:**
   Each event carries a unique `event_id`. The database table `webhook_events` maintains a `UNIQUE` constraint on `event_id`. If an event arrives that has already been processed, the system returns `200 OK` with status `already_processed` immediately, preventing double-credit of student invoices.
3. **Out-of-Order Resiliency:**
   If a webhook event arrives before or after the client callback, the state machine transitions safely:
   - If order is already `Captured`, the webhook updates audit logs without modifying balances.
   - If order is `Created` or `Initiated`, the webhook captures the payment, settles the invoice, updates installments, and notifies the student.
4. **Failure Logging:**
   Failed or malformed webhook events are logged in `webhook_events` with error descriptions for administrative audit and troubleshooting.
