# Double-Entry Accounting Engine & Posting Rules

## 1. Mathematical Foundation

The double-entry engine enforces the fundamental accounting equation across all operations:

$$\text{Assets} = \text{Liabilities} + \text{Equity} + (\text{Revenue} - \text{Expenses})$$

### 1.1 Account Type Balance Effects

| Account Type | Normal Balance | Debit Effect ($+$ or $-$) | Credit Effect ($+$ or $-$) |
| :--- | :--- | :--- | :--- |
| **Asset** | Debit | **$+$ Increases** | **$-$ Decreases** |
| **Liability** | Credit | **$-$ Decreases** | **$+$ Increases** |
| **Equity** | Credit | **$-$ Decreases** | **$+$ Increases** |
| **Revenue** | Credit | **$-$ Decreases** | **$+$ Increases** |
| **Expense** | Debit | **$+$ Increases** | **$-$ Decreases** |

---

## 2. Invariant Rules Enforced by the Posting Engine

1. **Equivalence Constraint**:
   Every entry must satisfy $\sum \text{Debits} == \sum \text{Credits} > 0$. Unbalanced transactions are rejected with HTTP 400.
2. **Open Accounting Period**:
   The transaction date (`entry_date`) must fall within an accounting period with status `'Open'`.
3. **Active Accounts**:
   Every line must reference a valid, active account from `chart_of_accounts`.
4. **Atomic Commitment**:
   The voucher header, voucher lines, and account running balance updates are executed inside a single ACID SQLite transaction.
5. **Idempotent Operational Ingestion**:
   Operational modules pass `source_module`, `source_reference_id`, and `source_reference_type`. Duplicate submissions return the existing voucher ID without double-posting.

---

## 3. Reversal & Correction Architecture

To guarantee complete financial auditability, posted vouchers are immutable. When an error is identified:

1. A user calls `POST /api/v1/accounting/journals/{id}/reverse` with an audited reason.
2. The engine generates a **Reversal Voucher** (`Reversal_Voucher`, e.g. `HMS-REV-YYYYMM-XXXXXX`) in the current open period.
3. Debits and credits are reciprocally swapped:
   - Original Debit lines become Credits.
   - Original Credit lines become Debits.
4. The reversal voucher is posted, restoring account balances.
5. The original voucher is updated to `status = 'Reversed'` with a mutual reference.
