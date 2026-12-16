# Operational Accounting Integration & Transaction Mapping Guide

## 1. Event-to-Account Mapping Matrix

The `accounting_mappings` table establishes the rules converting operational business events into balanced double-entry vouchers:

| Event Type | Operational Trigger | Debit Account | Credit Account | Default Voucher Type |
| :--- | :--- | :--- | :--- | :---: |
| **`INVOICE_ISSUED`** | Prompt 11: Fee billing invoice created | **`1110`** Student Fee Receivables | **`4010`** Hostel Accommodation Revenue | `General_Journal` |
| **`MESS_INVOICE_ISSUED`**| Prompt 11: Mess billing invoice created | **`1110`** Student Fee Receivables | **`4020`** Mess & Food Service Revenue | `General_Journal` |
| **`PAYMENT_RECEIVED`** | Prompt 12: Offline or direct bank fee collection | **`1020`** Primary Bank Account (SBI) | **`1110`** Student Fee Receivables | `Receipt_Voucher` |
| **`GATEWAY_PAYMENT_RECEIVED`**| Prompt 12: Online gateway payment success | **`1030`** Gateway Clearing Account | **`1110`** Student Fee Receivables | `Receipt_Voucher` |
| **`GATEWAY_SETTLEMENT`**| Prompt 12: Gateway batch settlement to bank | **`1020`** Primary Bank Account (SBI) | **`1030`** Gateway Clearing Account | `Contra_Voucher` |
| **`SCHOLARSHIP_ADJUSTED`**| Prompt 13: Method A fee adjustment | **`5040`** Scholarship & Financial Aid | **`1110`** Student Fee Receivables | `Adjustment_Voucher` |
| **`SCHOLARSHIP_PAID`** | Prompt 13: Method B direct bank payout | **`5040`** Scholarship & Financial Aid | **`1020`** Primary Bank Account (SBI) | `Payment_Voucher` |
| **`CONCESSION_APPLIED`**| Prompt 13: Fee concession approved | **`5050`** Fee Concessions & Waivers | **`1110`** Student Fee Receivables | `Credit_Note` |
| **`REFUND_PROCESSED`** | Prompt 13: Fee or caution deposit refund | **`2020`** Fee Refund Payables | **`1020`** Primary Bank Account (SBI) | `Payment_Voucher` |
| **`LATE_FEE_ASSESSED`** | Prompt 11: Late payment fine levied | **`1110`** Student Fee Receivables | **`4040`** Late Fines & Penalties | `Debit_Note` |
| **`BANK_CHARGES`** | Prompt 12: Merchant gateway or bank charge | **`5060`** Payment Gateway & Bank Charges | **`1020`** Primary Bank Account (SBI) | `Payment_Voucher` |

---

## 2. Integration Service Triggers & Endpoints

| Operational Module | Event API Hook | Integration Logic |
| :--- | :--- | :--- |
| **Prompt 11: Billing** | `POST /api/v1/accounting/integrations/invoice/{id}` | Fetches invoice; verifies total amount $>0$; generates balanced journal debiting receivables and crediting revenue. |
| **Prompt 12: Payments** | `POST /api/v1/accounting/integrations/payment/{id}` | Fetches payment record; debits primary bank account and credits student fee receivables. |
| **Prompt 13: Aid Offset**| `POST /api/v1/accounting/integrations/scholarship-adjustment/{id}` | Debits scholarship expense and credits receivables, reducing student outstanding debt. |
| **Prompt 13: Aid Payout**| `POST /api/v1/accounting/integrations/scholarship-payout/{id}` | Debits scholarship expense and credits primary bank account, logging student bank UTR. |
| **Prompt 13: Concession**| `POST /api/v1/accounting/integrations/concession/{id}` | Debits concession expense and credits receivables via formal Credit Note. |
| **Prompt 13: Refund** | `POST /api/v1/accounting/integrations/refund/{id}` | Debits refund payables and credits bank account via Payment Voucher. |

---

## 3. Concurrency, Idempotency & Rollback Guarantees

1. **Idempotent Calling**:
   Before creating an automatic voucher, the engine queries:
   `SELECT id FROM journal_entries WHERE source_module = ? AND source_reference_id = ?`
   If an entry already exists, it returns the existing voucher record rather than generating duplicate entries.
2. **ACID Transaction Wrapping**:
   If an integration trigger fails mid-execution (e.g. inactive account, closed accounting period), all modifications to journal tables and account balances are rolled back cleanly.
