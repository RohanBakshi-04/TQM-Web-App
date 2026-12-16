# Financial Statements Generation & Mathematical Formulas Guide

## 1. Trial Balance Generation

The **Trial Balance** aggregates all active general ledger accounts up to a specified valuation date, verifying that overall debits equal overall credits.

### 1.1 Computation Rules
For each active account $i$:
- **Assets & Expenses**:
  $$\text{Closing Balance}_i = \text{Opening Balance}_i + \sum \text{Period Debits}_i - \sum \text{Period Credits}_i$$
  If $\text{Closing Balance}_i \ge 0 \implies \text{Closing Debit} = \text{Closing Balance}_i, \text{Closing Credit} = 0$.
  If $\text{Closing Balance}_i < 0 \implies \text{Closing Debit} = 0, \text{Closing Credit} = |\text{Closing Balance}_i|$.
- **Liabilities, Equity & Revenue**:
  $$\text{Closing Balance}_i = \text{Opening Balance}_i + \sum \text{Period Credits}_i - \sum \text{Period Debits}_i$$
  If $\text{Closing Balance}_i \ge 0 \implies \text{Closing Credit} = \text{Closing Balance}_i, \text{Closing Debit} = 0$.
  If $\text{Closing Balance}_i < 0 \implies \text{Closing Credit} = 0, \text{Closing Debit} = |\text{Closing Balance}_i|$.

Verification Invariant:
$$\sum_{i} \text{Closing Debit}_i = \sum_{i} \text{Closing Credit}_i$$

---

## 2. Statement of Surplus or Deficit (Profit & Loss)

Measures net institutional operational results across residential fee billing, mess services, and operating expenditures.

$$\text{Net Operating Surplus / Deficit} = \text{Total Operating Revenue} - \text{Total Operating Expenses}$$

- **Operating Revenue**: Hostel Accommodation Fees (`4010`) $+$ Dining & Mess Revenue (`4020`) $+$ Admission Charges (`4030`) $+$ Fines (`4040`) $+$ Misc (`4050`).
- **Operating Expenses**: Mess Food Provisions (`5010`) $+$ Utilities (`5020`) $+$ Maintenance (`5030`) $+$ Scholarships (`5040`) $+$ Concessions (`5050`) $+$ Gateway Fees (`5060`) $+$ Housekeeping (`5070`) $+$ Depreciation (`5080`).

---

## 3. Balance Sheet (Statement of Financial Position)

Presents institutional assets, liabilities, and fund balances satisfying:

$$\text{Total Assets} = \text{Total Liabilities} + \text{Total Equity}$$

Where:
- **Total Assets** = Current Assets (Cash $+$ Bank Accounts $+$ Receivables $+$ Prepayments) $+$ Non-Current Assets (Hostel Furniture & Capitalized Assets).
- **Total Liabilities** = Current Liabilities (Caution Deposits $+$ Refund Payables $+$ Sundry Creditors $+$ Accruals) $+$ Non-Current Liabilities.
- **Total Equity** = Institutional Fund Balance $+$ Restricted Welfare Reserves $+$ Current Period Net Surplus/Deficit.

---

## 4. Cash Flow Statement

Reports cash movements across three defined operational categories:
1. **Operating Activities**: Cash received from students, payments to food suppliers, utility bill settlements, scholarship payouts, and fee refunds.
2. **Investing Activities**: Fixed asset purchases and capitalization of hostel fixtures.
3. **Financing Activities**: Capital endowments, donor fund additions, and institutional debt servicing.

Verification:
$$\text{Opening Cash Balance} + \text{Net Cash Movement} = \text{Closing Cash Balance}$$
