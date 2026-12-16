# HMS Enterprise Edition — Payment Initiation & Verification Workflow

## 1. Overview
This guide documents the server-side payment order creation, amount validation, and cryptographic verification workflows implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**.

---

## 2. Payment Initiation Protocol
1. **Invoice Balance Verification:**
   The backend retrieves the invoice by ID and computes the exact outstanding balance:
   $$\text{Outstanding Balance} = \text{Total Amount} + \text{Late Fine} - \text{Discount} - \text{Paid Amount}$$
   If $\text{Outstanding Balance} \le 0$, the request is rejected with `400 Bad Request`.
2. **Partial vs Full Payment:**
   If `amount_paise` is provided, the backend enforces:
   $$0 < \text{Requested Amount} \le \text{Outstanding Balance}$$
   Any attempt to overpay or submit negative amounts is rejected with `400 Bad Request`.
3. **Payer Authorization & Isolation:**
   Students may only initiate payments against their own linked student profile (`linked_student_id` or `user_id`). Parents/guardians may only pay invoices for authorized linked wards.
4. **Order ID Generation:**
   Unique identifier formatted as `HMS-PAY-YYYYMM-XXXXXX` generated and linked to the external gateway order.

---

## 3. Server-Side Verification Protocol
```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant Portal as HMS Frontend
    participant Server as HMS Backend
    participant Gateway as Payment Gateway
    participant DB as SQLite DB (WAL)

    Student->>Portal: Submit Payment on Gateway Checkout
    Gateway-->>Portal: Return Payment ID & Cryptographic Signature
    Portal->>Server: POST /api/v1/payments/orders/{ref}/verify
    Note over Server: Compute Expected HMAC-SHA256(order_id | payment_id, secret)
    Server->>Server: Compare Expected Signature with Provided Signature
    alt Signature Valid
        Server->>DB: Begin Atomic Transaction
        Server->>DB: UPDATE payment_orders SET status = 'Captured'
        Server->>DB: INSERT INTO payments (amount_paise, receipt_number, ...)
        Server->>DB: UPDATE invoices SET paid_amount_paise += ..., status = ...
        Server->>DB: Commit Transaction
        Server-->>Portal: 200 OK (Payment Details, Receipt Number, Balance)
    else Signature Invalid
        Server->>DB: UPDATE payment_orders SET status = 'Failed'
        Server-->>Portal: 400 Bad Request (Cryptographic signature mismatch)
    end
```
