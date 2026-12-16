# HMS Payment Security, Cryptography & RBAC Architecture (Phase 12)

## 1. Threat Model & Security Principles

Online payment flows are high-value targets for financial fraud, tampering, replay attacks, and privilege escalation. The Phase 12 architecture enforces defensive principles across every stage of the payment lifecycle:

1. **Server-Side Authoritative Calculations**: The client never calculates or dictates the amount due. The payable amount is calculated dynamically by the server:
   $$\text{Remaining Due} = \text{Total Amount} + \text{Fine} - \text{Discount} - \text{Paid}$$
   Any payment request exceeding remaining due is rejected with HTTP `400 Bad Request`.
2. **Cryptographic Signature Verification**: Payments captured via client gateways are not trusted until verified server-side using HMAC-SHA256 signatures with secret keys stored securely in the database.
3. **Poka-Yoke Controls**: Prevents accidental or intentional overpayment, duplicate order generation for already settled invoices, and duplicate processing of webhooks.
4. **Credential Masking**: API keys, merchant secrets, and webhook secrets are masked (`********`) on all list and get endpoints to prevent shoulder surfing and credential leakage.
5. **Auditing & Traceability**: All status transitions, refund operations, and manual reconciliation overrides are logged in immutable history tables with operator user IDs, timestamps, and IP addresses.

---

## 2. Cryptographic Verification & Webhook Integrity

### 2.1 HMAC-SHA256 Signature Verification
- **Razorpay**:
  $$\text{Payload} = \text{order\_id} + "|" + \text{payment\_id}$$
  $$\text{Expected Signature} = \text{HMAC-SHA256}(\text{key\_secret}, \text{Payload})$$
- **Cashfree**:
  $$\text{Payload} = \text{order\_id} + \text{order\_amount} + \text{reference\_id} + \text{tx\_status} + \text{payment\_mode}$$
  $$\text{Expected Signature} = \text{HMAC-SHA256}(\text{secret\_key}, \text{Payload})$$
- Verification uses constant-time string comparison (`hmac.compare_digest`) to prevent timing side-channel attacks.

### 2.2 Webhook Idempotency & Replay Defense
- Every incoming webhook must supply an event ID (e.g., `X-Razorpay-Event-Id` or JSON payload `event_id`).
- Before processing, the service checks the `webhook_events` table:
  - If `event_id` already exists with status `Processed`, the handler returns HTTP `200 OK` immediately with `{"status": "already_processed"}`.
  - If new, the event is recorded with status `Pending`, processed atomically within a database transaction, and updated to `Processed` upon completion.

---

## 3. Role-Based Access Control (RBAC) Matrix

| Endpoint Group | Resource / Action | Student | Accountant | Warden | Admin | Superadmin |
|---|---|:---:|:---:|:---:|:---:|:---:|
| **Gateway Configs** | `POST /gateways/configs` | ❌ | ❌ | ❌ | ✅ | ✅ |
| | `GET /gateways/configs` | ❌ | ✅ | ❌ | ✅ | ✅ |
| | `PUT /gateways/configs/{id}` | ❌ | ❌ | ❌ | ✅ | ✅ |
| | `POST /gateways/configs/{id}/validate` | ❌ | ❌ | ❌ | ✅ | ✅ |
| **Payment Orders** | `POST /orders` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| | `GET /orders` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| | `GET /orders/{id}` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| | `POST /orders/{id}/cancel` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| **UPI Integration** | `POST /orders/{id}/upi-initiate` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| **Verification** | `POST /orders/{id}/verify` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| | `POST /orders/{id}/refresh` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| **Webhooks** | `POST /webhooks/{provider}` | Public (HMAC Verified) |
| **Refunds** | `POST /refunds` | ❌ | ✅ | ❌ | ✅ | ✅ |
| | `GET /refunds` | ❌ | ✅ | ❌ | ✅ | ✅ |
| **Reconciliation** | `POST /reconciliation/run` | ❌ | ✅ | ❌ | ✅ | ✅ |
| | `GET /reconciliation/batches` | ❌ | ✅ | ❌ | ✅ | ✅ |
| | `POST /reconciliation/records/{id}/resolve` | ❌ | ✅ | ❌ | ✅ | ✅ |
| **Settlements** | `POST /settlements` | ❌ | ✅ | ❌ | ✅ | ✅ |
| | `GET /settlements` | ❌ | ✅ | ❌ | ✅ | ✅ |
| **Receipts** | `GET /receipts/{id}` | ✅ (Own) | ✅ | ❌ | ✅ | ✅ |
| **Dashboard** | `GET /dashboard/metrics` | ❌ | ✅ | ❌ | ✅ | ✅ |
| **Student Portal**| `GET /student/portal-summary` | ✅ (Own) | ❌ | ❌ | ❌ | ❌ |
| **Reports & CSV** | `GET /reports/transactions` | ❌ | ✅ | ❌ | ✅ | ✅ |
| | `GET /reports/transactions/export-csv` | ❌ | ✅ | ❌ | ✅ | ✅ |

---

## 4. Multi-Tenant Data Isolation

- Every gateway configuration, payment order, webhook event, refund transaction, reconciliation batch, and settlement record is partitioned by `institution_id` and optional `campus_id`.
- Students are restricted via token claims (`user_id`, `role == 'student'`) to view and initiate payments exclusively for invoices issued to their student record.
- Cross-tenant data inspection is strictly prohibited by SQL filters injected at the service layer.
