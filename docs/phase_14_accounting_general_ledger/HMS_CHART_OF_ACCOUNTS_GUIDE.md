# Chart of Accounts (COA) Architectural Specification & Operational Guide

## 1. Classification & Code Numbering System

The HMS Chart of Accounts adopts a 4-digit hierarchical coding structure designed for institutional educational residences.

| Code Range | Primary Classification | Normal Balance | Definition |
| :--- | :--- | :--- | :--- |
| **`1000 - 1999`** | **Assets** | **Debit** | Economic resources owned or controlled by the hostel system. |
| **`2000 - 2999`** | **Liabilities** | **Credit** | Current and non-current financial obligations owed to external parties. |
| **`3000 - 3999`** | **Equity / Fund Balance** | **Credit** | Net institutional capital reserves, endowments, and retained surpluses. |
| **`4000 - 4999`** | **Revenue / Income** | **Credit** | Inflows derived from residential accommodations, mess, and penalties. |
| **`5000 - 5999`** | **Expenses** | **Debit** | Costs incurred in hostel operations, utilities, maintenance, and aid. |

---

## 2. Standard Institutional Account Directory

### 2.1 Assets (`1000s`)
- **`1010` — Cash in Hand**: Physical petty cash float held at campus administration office.
- **`1020` — Primary Bank Account (SBI)**: Main operational university bank account for receipts/disbursements.
- **`1030` — Payment Gateway Clearing Account**: In-transit clearing ledger for online gateway settlements.
- **`1110` — Student Fee Receivables**: Control account tracking uncollected student fee liabilities.
- **`1210` — Prepaid Expenses**: Prepaid insurance, municipal rates, and license fees.
- **`1510` — Hostel Furniture & Fixtures**: Capitalized non-current assets (beds, almirahs, study desks).

### 2.2 Liabilities (`2000s`)
- **`2010` — Student Caution & Security Deposits**: Refundable deposits received at admission.
- **`2020` — Fee Refund Payables**: Approved fee and deposit refunds pending disbursement.
- **`2110` — Sundry Creditors & Vendor Payables**: Trade payables to mess contractors and suppliers.
- **`2210` — Outstanding Expenses & Accruals**: Accrued power, water, and staff obligations.

### 2.3 Equity & Reserves (`3000s`)
- **`3010` — Institutional Fund Balance**: Accumulated institutional capital and retained surpluses.
- **`3020` — Scholarship & Welfare Reserve**: Dedicated endowment reserve for student aid.

### 2.4 Revenue Accounts (`4000s`)
- **`4010` — Hostel Accommodation Fee Revenue**: Income from student room occupancy.
- **`4020` — Mess & Food Service Revenue**: Dining hall subscription revenue.
- **`4030` — Admission & Registration Fee**: Non-refundable admission enrollment charges.
- **`4040` — Late Fines & Penalties**: Income from late fee surcharges and damage penalties.
- **`4050` — Miscellaneous Income**: Guest accommodation, laundry facilities, scrap sales.

### 2.5 Expense Accounts (`5000s`)
- **`5010` — Mess Food & Provision Expenses**: Direct food procurement costs.
- **`5020` — Electricity & Utility Expenses**: Power grid and municipal water bills.
- **`5030` — Facility Repairs & Maintenance**: Plumbing, electrical, carpentry upkeep.
- **`5040` — Scholarship & Financial Aid Expense**: Institutional financial assistance grants.
- **`5050` — Fee Concessions & Waivers**: Policy-driven fee discounts.
- **`5060` — Payment Gateway & Bank Charges**: Gateway merchant rates and banking fees.
- **`5070` — Housekeeping & Sanitation Expenses**: Cleaning and pest management contracts.
- **`5080` — Depreciation Expense**: Amortization of residential fixed assets.

---

## 3. Account Rules & Integrity Enforcements

1. **Uniqueness**: Account codes are strictly unique within each institution scope.
2. **Deletion Protection**: Accounts with posted journal history cannot be deleted; they must be marked inactive (`is_active = 0`).
3. **Double-Entry Opening Balances**: Creating an account with an opening balance automatically adjusts the Institutional Fund Balance (`3010`) to preserve mathematical equality.
