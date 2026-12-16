# HMS Enterprise Edition — Payment Settlement Tracking Manual

## 1. Scope & Objective
This specification details the payment settlement and bank transfer tracking capabilities implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**.

---

## 2. Payer Capture vs Bank Settlement Separation
HMS strictly distinguishes between:
1. **Payer Captured Amount:** Gross funds authorized and captured from the student or parent's card/UPI via the payment gateway (`payments.amount_paise`).
2. **Provider Deductions:** Merchant discount rates (MDR), gateway processing fees (`fee_amount_paise`), and applicable GST/taxes (`tax_amount_paise`).
3. **Settled Bank Funds:** Actual net liquidity deposited by the acquiring bank into the university hostel bank account (`settlement_records.net_amount_paise`).

---

## 3. Settlement Entity Schema (`settlement_records`)
- `id`: Unique primary key.
- `settlement_reference`: Unique merchant payout identifier (e.g. `HMS-SETL-202611-001` or bank UTR).
- `gateway_provider`: Payment provider executing the payout (`MockSandbox`, `Razorpay`, `Cashfree`).
- `settlement_date`: Date when funds were credited to university bank account.
- `gross_amount_paise`: Gross sum of transactions included in the payout batch.
- `fee_amount_paise`: Merchant fee deducted by provider.
- `tax_amount_paise`: Applicable tax deducted on fee.
- `net_amount_paise`: Net deposited amount:
  $$\text{Net Amount} = \text{Gross Amount} - \text{Fee Amount} - \text{Tax Amount}$$
- `utr_number`: Bank Unique Transaction Reference (UTR) for independent auditing.
- `status`: Settlement state (`Initiated`, `Settled`, `Failed`).
