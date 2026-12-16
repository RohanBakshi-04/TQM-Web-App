# Bank Account Management & Bank Reconciliation Guide

## 1. Multi-Bank Account Infrastructure

The HMS manages physical and escrow banking facilities through `bank_accounts`, mapping each bank or cash account to an underlying asset GL code (`gl_account_id`).

### 1.1 Supported Account Types
1. **`Current`**: Primary institutional operating bank account for collections and vendor payouts.
2. **`Savings`**: Secondary reserve accounts earning interest.
3. **`Escrow`**: Dedicated student fee collection accounts linked to online payment gateways.
4. **`Cash_In_Hand`**: Departmental petty cash floats and cash registers.

---

## 2. Bank Statement Ingestion Engine

Administrators import periodic bank statements in structured CSV format:
`date,reference_number,description,transaction_type,amount_paise`

Validation Rules:
- Enforces chronological ordering and non-negative amount constraints.
- Duplicate statement references (`statement_reference`) are rejected.
- Transactions are stored under `bank_statement_transactions` with initial status `Unmatched`.

---

## 3. Reconciliation Workspace & Auto-Matching Engine

When an accounting period closes, the reconciliation engine matches the physical statement with the General Ledger book records:

$$\text{Reconciled Balance} = \text{Statement Balance} + \text{Outstanding Deposits} - \text{Unpresented Payments}$$

$$\text{Discrepancy} = \text{Book Balance} - \text{Reconciled Balance}$$

### 3.1 Reconciliation Elements
1. **Book Balance**: Current balance of the corresponding asset account in the general ledger.
2. **Outstanding Deposits**: Receipts recorded in HMS books that have not yet cleared on the bank statement.
3. **Unpresented Checks / Payments**: Payments posted in HMS that have not yet been debited by the bank.
4. **Bank Charges / Interest**: Unbooked bank fees or interest credits imported from the statement, requiring automatic adjustment journals.

### 3.2 Automated Matching Logic
The auto-match algorithm scans `bank_statement_transactions` and pairs them with open `journal_entry_lines` based on:
1. Exact amount in paise (`amount_paise`).
2. Reference number match (`reference_number` matching `source_reference_id` or narration).
3. Matched lines are marked `Reconciled` with timestamps, preventing double-matching.
