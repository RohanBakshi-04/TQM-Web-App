# HMS Enterprise Edition — Procurement & Double-Entry Accounting Integration Guide

## 1. Overview
The Procurement and Accounting Integration links operational purchasing events with financial ledgers. All commitments, liabilities, payments, and reversals reflect in Prompt 14 (Accounting & General Ledger) and Prompt 15 (Budgeting & Expenses).

---

## 2. Standard Chart of Accounts Mapping

| Account Code | Account Name | Account Type | Normal Balance | Procurement Role |
|--------------|--------------|--------------|----------------|-------------------|
| **1050** | Inventory Asset | Asset | Debit | Capitalized stores stock |
| **1060** | Goods Received Not Invoiced (GRNI) | Current Liability | Credit | Temporary clearing account |
| **2010** | Accounts Payable — Vendors | Current Liability | Credit | Final liability upon invoice approval |
| **2020** | Statutory GST Payable/Input Credit | Liability / Asset | Debit/Credit | Input Tax Credit (ITC) |
| **5020** | Hostel Maintenance & Repairs | Expense | Debit | Consumables / Maintenance |
| **5030** | Mess & Kitchen Provisions | Expense | Debit | Groceries, grains, perishable food |
| **5040** | Electrical & Utility Spares | Expense | Debit | Lighting, wiring, switchgear |

---

## 3. Double-Entry Voucher Flows

### 1. Purchase Order Approval (Budget Commitment)
- No GL journal is posted (commitment is an off-balance-sheet budgetary hold).
- Off-balance-sheet commitment entry in `institutional_budgets`:
  $$\text{committed\_paise} \mathrel{+}= \text{po.total\_amount\_paise}$$

### 2. Vendor Invoice Verification & Approval
- Billed gross amount recognized as official institution liability:
  - **Debit**: Expense Account (`5020` / `5030` / `5040`) for net item total.
  - **Debit**: Input GST Receivable (`1070`) for input tax credit.
  - **Credit**: Accounts Payable (`2010`) for gross invoice payable amount.
- Budget execution entry in `institutional_budgets`:
  $$\text{committed\_paise} \mathrel{-}= \text{invoice.subtotal\_paise}$$
  $$\text{utilized\_paise} \mathrel{+}= \text{invoice.total\_amount\_paise}$$

### 3. Vendor Payment Disbursement
- Payment cleared through bank or UPI:
  - **Debit**: Accounts Payable (`2010`) for amount paid.
  - **Credit**: Main Bank Operating Account (`1010`) or Cash.

### 4. Purchase Return & Vendor Credit Note Settlement
- Vendor credit note reduces outstanding payable:
  - **Debit**: Accounts Payable (`2010`) for credit note amount.
  - **Credit**: Expense Account (`5020`) or Inventory Asset (`1050`).
