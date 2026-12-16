# HMS Enterprise Edition — Online Payment Gateway Architecture

## 1. Executive Summary
This document specifies the provider-independent payment gateway integration architecture implemented in **Phase 12 of the 60-phase HMS Enterprise Edition v2.4.0 roadmap**. The architecture decouples the Hostel Management System from vendor-specific payment gateways (e.g., Razorpay, Cashfree, PayU) by establishing an abstract adapter contract, isolated gateway configuration management, and server-side authoritative transaction processing.

---

## 2. Architectural Design Principles
1. **Zero-Trust Client Pricing:** Client requests never dictate the payable amount. The backend calculates payable balances strictly from authoritative invoice and ledger records in integer paise (`1 INR = 100 paise`).
2. **Provider Agnosticism:** Core financial workflows interact exclusively with `BasePaymentGatewayAdapter`. Providers are plugged in dynamically via `PaymentAdapterFactory`.
3. **Cryptographic Integrity:** Client checkout responses and server webhooks require strict cryptographic HMAC-SHA256 signature verification prior to updating invoice or ledger balances.
4. **Idempotent Settlement:** All webhook deliveries and client verification callbacks are guarded by idempotency keys and unique event logs to prevent duplicate credits.
5. **Multi-Tenant Scoping:** Gateway configurations (`payment_gateway_configs`) can be scoped to specific institutions or campuses, supporting independent merchant onboarding across educational entities.

---

## 3. High-Level Architectural Flow

```mermaid
flowchart TD
    subgraph Student / Payer Flow
        A["Student/Guardian Portal"] -->|"1. Select Invoice"| B["HMS API: POST /orders"]
    end

    subgraph Core Payment Engine
        B -->|"2. Authoritative Due Calculation"| C["Invoice & Balance Validator"]
        C -->|"3. Resolve Active Config"| D["PaymentAdapterFactory"]
        D -->|"4. Call Provider Adapter"| E["Provider Adapter (Mock/Razorpay/Cashfree)"]
        E -->|"5. Generate Order & QR"| F["Payment Orders Table (HMS-PAY-...)"]
        F -->|"6. Return Checkout Payload"| A
        A -->|"7. Complete Payment on Gateway"| G["External Gateway Provider"]
    end

    subgraph Verification & Settlement
        G -->|"8a. Webhook Event"| H["HMS API: POST /webhooks/{provider}"]
        A -->|"8b. Client Callback"| I["HMS API: POST /orders/{ref}/verify"]
        H -->|"9a. HMAC Verification"| J["Server-Side Verification Engine"]
        I -->|"9b. HMAC Verification"| J
        J -->|"10. Settle Invoice & Generate Receipt"| K["Invoices & Payments Ledger"]
    end
```

---

## 4. Provider Adapter Interface Contract
The adapter contract (`BasePaymentGatewayAdapter`) defines six non-negotiable operations:
- `create_order(order_data, config) -> dict`: Creates an external order session, returning `gateway_order_id`, `checkout_url`, `qr_code_data`, and `upi_intent_uri`.
- `verify_signature(order_id, payment_id, signature, secret) -> bool`: Computes expected HMAC-SHA256 and compares using constant-time `hmac.compare_digest`.
- `fetch_payment_status(gateway_payment_id, config) -> dict`: Queries authoritative real-time transaction state.
- `verify_webhook_signature(payload_bytes, signature, webhook_secret) -> bool`: Authenticates incoming gateway webhooks.
- `initiate_refund(refund_data, config) -> dict`: Initiates partial or full refunds against captured payments.
- `fetch_settlements(start_date, end_date, config) -> list`: Retrieves merchant payout batches for bank reconciliation.
