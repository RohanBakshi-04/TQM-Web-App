# HMS Payment Gateway & Reconciliation API Reference (Phase 12)

## Base URL
`/api/v1/payments`

All endpoints require standard Bearer token authorization (`Authorization: Bearer <token>`) unless specified otherwise. Scopes and roles are enforced per endpoint via RBAC dependencies.

---

## 1. Gateway Configuration Endpoints

### 1.1 Create / Register Gateway Configuration
- **Endpoint**: `POST /api/v1/payments/gateways/configs`
- **RBAC**: `admin`, `superadmin`
- **Request Body**:
  ```json
  {
    "institution_id": 1,
    "campus_id": 1,
    "provider": "razorpay",
    "display_name": "Razorpay Main Account",
    "merchant_id": "mid_rzp_live_01",
    "key_id": "rzp_live_key123",
    "key_secret": "secret_abc456",
    "webhook_secret": "whsec_789xyz",
    "is_test_mode": true,
    "is_active": true
  }
  ```
- **Response**: `200 OK` (Masked secrets: `key_secret: "********"`, `webhook_secret: "********"`)

### 1.2 List Gateway Configurations
- **Endpoint**: `GET /api/v1/payments/gateways/configs`
- **RBAC**: `admin`, `superadmin`, `accountant`
- **Query Params**: `institution_id`, `campus_id`, `provider`, `is_active`
- **Response**: `200 OK` Array of configured payment gateways.

### 1.3 Get Gateway Configuration by ID
- **Endpoint**: `GET /api/v1/payments/gateways/configs/{config_id}`
- **RBAC**: `admin`, `superadmin`, `accountant`

### 1.4 Update Gateway Configuration
- **Endpoint**: `PUT /api/v1/payments/gateways/configs/{config_id}`
- **RBAC**: `admin`, `superadmin`

### 1.5 Validate Connectivity
- **Endpoint**: `POST /api/v1/payments/gateways/configs/{config_id}/validate`
- **RBAC**: `admin`, `superadmin`
- **Response**:
  ```json
  {
    "config_id": 1,
    "provider": "razorpay",
    "is_valid": true,
    "connectivity_status": "Connected",
    "message": "Gateway credentials and sandbox endpoints verified successfully.",
    "checked_at": "2026-11-17T15:00:00Z"
  }
  ```

---

## 2. Order Creation & Initiation Endpoints

### 2.1 Create Authoritative Payment Order
- **Endpoint**: `POST /api/v1/payments/orders`
- **RBAC**: `student`, `admin`, `accountant`, `superadmin`
- **Request Body**:
  ```json
  {
    "invoice_id": 105,
    "amount_paise": 500000,
    "gateway_provider": "mock_sandbox",
    "notes": "Semester 1 Hostel Fee"
  }
  ```
- **Validation**:
  - Rejects if `amount_paise <= 0`.
  - Rejects with `400 Bad Request` if `amount_paise > remaining_due`.
- **Response**: `200 OK` Order details with `order_reference` (`HMS-PAY-YYYYMM-XXXXXX`).

### 2.2 List Payment Orders
- **Endpoint**: `GET /api/v1/payments/orders`
- **RBAC**: `student` (scoped to self), `admin`, `accountant`, `superadmin`
- **Query Params**: `student_id`, `invoice_id`, `status`, `order_reference`, `limit`, `offset`

### 2.3 Get Payment Order by ID or Reference
- **Endpoint**: `GET /api/v1/payments/orders/{order_id_or_ref}`
- **RBAC**: `student` (must own order or be admin/accountant)

### 2.4 Initiate UPI Dynamic QR & Intent
- **Endpoint**: `POST /api/v1/payments/orders/{order_id_or_ref}/upi-initiate`
- **RBAC**: `student`, `admin`, `accountant`, `superadmin`
- **Response**:
  ```json
  {
    "order_id": 12,
    "order_reference": "HMS-PAY-202611-000012",
    "amount_inr": 5000.0,
    "upi_intent_uri": "upi://pay?pa=hostel@bank&pn=HMS+Hostel&am=5000.00&tr=HMS-PAY-202611-000012&cu=INR",
    "qr_code_svg": "<svg>...</svg>",
    "expires_at": "2026-11-17T15:15:00Z"
  }
  ```

---

## 3. Verification & Settlement Endpoints

### 3.1 Verify Gateway Signature & Capture
- **Endpoint**: `POST /api/v1/payments/orders/{order_id_or_ref}/verify`
- **RBAC**: `student`, `admin`, `accountant`, `superadmin`
- **Request Body**:
  ```json
  {
    "gateway_provider": "mock_sandbox",
    "gateway_payment_id": "pay_mock_123456",
    "gateway_signature": "mock_signature_valid",
    "payment_method": "UPI",
    "bank_reference": "UTR1234567890"
  }
  ```
- **Behavior**:
  - Cryptographically verifies signature against gateway configuration secret.
  - Updates order status to `Captured`.
  - Settles invoice, reducing `paid_amount` and clearing installments sequentially.
  - Generates immutable official receipt record (`REC-YYYYMM-XXXXXX`).
  - Emits student notification.

### 3.2 Refresh Order Status
- **Endpoint**: `POST /api/v1/payments/orders/{order_id_or_ref}/refresh`
- **RBAC**: `student`, `admin`, `accountant`, `superadmin`

### 3.3 Cancel Order
- **Endpoint**: `POST /api/v1/payments/orders/{order_id_or_ref}/cancel`
- **RBAC**: `student` (creator), `admin`, `accountant`

---

## 4. Webhook Processing

### 4.1 Process Gateway Webhook
- **Endpoint**: `POST /api/v1/payments/webhooks/{provider}`
- **RBAC**: Public endpoint secured by HMAC header (`X-Razorpay-Signature`, `X-Webhook-Signature`).
- **Idempotency**: Checked against `webhook_events.event_id`. Duplicate deliveries return `200 OK` with `{"status": "already_processed"}` without executing duplicate mutations.

---

## 5. Refunds & Reversals

### 5.1 Initiate Gateway Refund
- **Endpoint**: `POST /api/v1/payments/refunds`
- **RBAC**: `accountant`, `admin`, `superadmin`
- **Request Body**:
  ```json
  {
    "payment_id": 84,
    "amount_paise": 150000,
    "reason": "Overpayment excess refund",
    "notes": "Approved by chief warden"
  }
  ```
- **Response**: `200 OK` with `refund_reference` (`HMS-REF-YYYYMM-XXXXXX`). Updates invoice `paid_amount` and order status (`Partially_Refunded` or `Refunded`).

### 5.2 List Gateway Refunds
- **Endpoint**: `GET /api/v1/payments/refunds`
- **RBAC**: `accountant`, `admin`, `superadmin`

---

## 6. Reconciliation & Settlement Tracking

### 6.1 Execute Automated Reconciliation Batch
- **Endpoint**: `POST /api/v1/payments/reconciliation/run`
- **RBAC**: `accountant`, `admin`, `superadmin`
- **Request Body**:
  ```json
  {
    "gateway_provider": "razorpay",
    "start_date": "2026-11-01",
    "end_date": "2026-11-17",
    "auto_match_threshold_paise": 0
  }
  ```
- **Response**: Batch summary with count of `Matched`, `Amount_Mismatch`, `Status_Mismatch`, `Unmatched`.

### 6.2 List Reconciliation Batches
- **Endpoint**: `GET /api/v1/payments/reconciliation/batches`
- **RBAC**: `accountant`, `admin`, `superadmin`

### 6.3 Get Batch Details & Discrepancy Records
- **Endpoint**: `GET /api/v1/payments/reconciliation/batches/{batch_id}`
- **RBAC**: `accountant`, `admin`, `superadmin`

### 6.4 Resolve Reconciliation Discrepancy
- **Endpoint**: `POST /api/v1/payments/reconciliation/records/{record_id}/resolve`
- **RBAC**: `accountant`, `admin`, `superadmin`
- **Request Body**:
  ```json
  {
    "resolution_action": "Manual_Adjustment",
    "resolution_notes": "Bank statement confirms delayed UTR clearance."
  }
  ```

### 6.5 Record Bank Settlement
- **Endpoint**: `POST /api/v1/payments/settlements`
- **RBAC**: `accountant`, `admin`, `superadmin`
- **Request Body**:
  ```json
  {
    "gateway_provider": "razorpay",
    "settlement_ref": "SETTL-202611-001",
    "gross_paise": 500000,
    "gateway_fee_paise": 10000,
    "tax_paise": 1800,
    "net_paise": 488200,
    "bank_utr": "UTR9988776655",
    "settled_at": "2026-11-17T10:00:00Z"
  }
  ```

### 6.6 List Settlements
- **Endpoint**: `GET /api/v1/payments/settlements`
- **RBAC**: `accountant`, `admin`, `superadmin`

---

## 7. Reports, Receipts & Portal Summaries

### 7.1 Printable Receipt Payload
- **Endpoint**: `GET /api/v1/payments/receipts/{payment_id_or_ref}`
- **RBAC**: `student` (owner), `accountant`, `admin`, `superadmin`

### 7.2 Student Self-Service Summary
- **Endpoint**: `GET /api/v1/payments/student/portal-summary`
- **RBAC**: `student`

### 7.3 Payment & Reconciliation Dashboard Metrics
- **Endpoint**: `GET /api/v1/payments/dashboard/metrics`
- **RBAC**: `accountant`, `admin`, `superadmin`

### 7.4 Payment Reports (JSON & CSV Export)
- **Endpoint**: `GET /api/v1/payments/reports/transactions`
- **Endpoint**: `GET /api/v1/payments/reports/transactions/export-csv`
- **RBAC**: `accountant`, `admin`, `superadmin`
