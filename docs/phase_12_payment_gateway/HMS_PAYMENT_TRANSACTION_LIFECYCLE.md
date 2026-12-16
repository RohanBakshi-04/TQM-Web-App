# HMS Enterprise Edition — Payment Transaction Status Lifecycle

## 1. Scope
This document specifies the transaction status lifecycle engine implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**.

---

## 2. Finite State Machine (FSM)

```mermaid
stateDiagram-v2
    [*] --> Created: POST /orders
    Created --> Initiated: POST /orders/{ref}/upi-initiate
    Created --> Cancelled: POST /orders/{ref}/cancel (timeout / user action)
    Initiated --> Cancelled: Manual Cancel / Timeout
    Initiated --> Pending: Provider Collect Dispatched
    Pending --> Captured: Successful Verification / Webhook
    Initiated --> Captured: Successful Verification / Webhook
    Initiated --> Failed: Signature Mismatch / Gateway Decline
    Pending --> Failed: Gateway Expiry / Bank Decline
    Captured --> Partially_Refunded: POST /refunds (Partial)
    Partially_Refunded --> Refunded: Full Balance Refunded
    Captured --> Refunded: POST /refunds (Full)
    Failed --> [*]
    Cancelled --> [*]
    Refunded --> [*]
```

---

## 3. Status Definitions & Invariants
- `Created`: Payment order initialized on the server with authoritative due balance calculated. No money transferred.
- `Initiated`: Student has chosen payment method (UPI, Card, Net Banking) and opened checkout.
- `Pending`: Asynchronous payment authorization in progress (e.g., UPI collect request sent to student mobile app).
- `Captured`: Gateway confirmed successful payment, HMAC verified, ledger updated, and official receipt generated.
- `Failed`: Gateway declined payment, signature mismatch, or bank rejected authorization.
- `Cancelled`: Student explicitly cancelled order or order validity window expired (default: 30 minutes).
- `Partially_Refunded`: A verified partial refund was processed back to the student via the payment gateway.
- `Refunded`: Total refunds match or exceed the original payment amount.
- **Audit Logging:** Every transition records an entry in `payment_status_history` with timestamp, previous status, new status, change source, and notes.
