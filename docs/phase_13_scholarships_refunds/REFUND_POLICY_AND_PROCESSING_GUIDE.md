# Refund Policy Calculation Engine & Gateway Processing Guide

## 1. Overview & Regulatory Compliance

The **Refund Management Engine** provides dynamic, formula-driven calculation and automated payment gateway disbursement for student security deposits, excess fee collections, and withdrawal settlements.

It complies with university statutory regulations and consumer protection guidelines, ensuring transparent deductions and auditable refunds.

---

## 2. Dynamic Refund Calculation Engine

When a student or administrator requests a refund against a completed payment:

$$\text{Eligible Refund} = \max\left(0, \left(\text{Paid Amount} \times \frac{\text{Refund Percentage}}{100}\right) - \text{Deduction Fee} - \text{Past Refunds}\right)$$

### 2.1 Calculation Parameters

1. **Policy Rules**: Evaluated against policy types (`Withdrawal`, `Caution_Deposit`, `Excess_Payment`, `Mess_Rebate`).
2. **Elapsed Time Slabs**:
   - $\le 15$ days from payment: $100\%$ refundable minus administrative charge.
   - $16 - 30$ days: $80\%$ refundable.
   - $31 - 60$ days: $50\%$ refundable.
   - $> 60$ days: Non-refundable (or security deposit only).
3. **Non-Refundable Fee Heads**: Excludes admission processing fees, registration charges, or damage penalties.
4. **Historical Reconciliation**: Aggregates all previously processed refunds linked to the payment ID to prevent double refunding.

---

## 3. Payment Gateway Integration & Disbursement

The module interfaces with the Phase 12 `PaymentAdapterFactory` supporting multi-channel settlement:

1. **Mock Sandbox Gateway (`mock_sandbox`)**:
   - Generates simulated gateway refund identifiers (`MOCK-REF-...`).
   - Used for development, testing, and continuous integration environments.
2. **Razorpay Adapter (`razorpay`)**:
   - Calls the Razorpay Payments Refund API with `payment_id`, amount in paise, and speed options (`normal` / `optimum`).
3. **Cashfree Adapter (`cashfree`)**:
   - Calls Cashfree Orders Refund API.
4. **Direct Bank Transfer (`bank_transfer`)**:
   - Facilitates manual/NEFT institutional disbursements, recording bank reference/UTR and processing notes.

---

## 4. Invoice Balance Reopening & Ledger Reconciliation

When a refund is finalized:
- A new record is inserted into `refund_transactions` documenting the gateway transaction.
- If linked to an invoice, the invoice's `paid_amount_paise` is decremented by the refunded sum.
- If `paid_amount_paise` drops below `total_amount_paise`, invoice status is restored to `Partially_Paid` (or `Unpaid` if 0), accurately reflecting outstanding liabilities.
- Legacy `refunds` table is synchronized with status `'Processed'` for backwards compatibility.
