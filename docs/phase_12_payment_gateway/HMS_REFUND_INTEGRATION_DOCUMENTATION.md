# HMS Enterprise Edition — Refund Management Integration Manual

## 1. Scope
This document details the payment gateway refund integration implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**. It establishes the transaction capabilities for executing full and partial refunds back to the student's original payment method via the payment gateway adapter.

---

## 2. Refund Governance & Rules
1. **Original Transaction Verification:**
   Refunds may only be initiated against payments in `Completed` status in the `payments` table.
2. **Refund Limit Enforcement (Poka-Yoke):**
   The system calculates the maximum refundable balance:
   $$\text{Max Refundable} = \text{Payment Amount} - \sum \text{Previous Processed/Pending Refunds}$$
   Any refund request exceeding `Max Refundable` is rejected with `400 Bad Request`.
3. **Ledger Adjustment:**
   When a refund is successfully processed by the gateway:
   - Invoice `paid_amount_paise` is decremented by the refunded amount.
   - Invoice status transitions to `Partially_Paid` (if remaining paid $> 0$) or `Unpaid` (if remaining paid $= 0$).
   - If the entire original payment is refunded, payment status transitions to `Refunded`.
4. **Audit Trail:**
   All refunds are tracked in `refund_transactions` with `HMS-REF-YYYYMM-XXXXXX` references, gateway refund references, and audit logs.
