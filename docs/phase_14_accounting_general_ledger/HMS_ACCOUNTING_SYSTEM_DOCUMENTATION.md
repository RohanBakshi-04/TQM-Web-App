# HMS Enterprise Accounting & General Ledger System Architecture

## 1. Executive Overview

The **Accounting, General Ledger (GL), Chart of Accounts, Journal Management, and Financial Statements Module** (Module 3.7 / Phase 14) elevates the **Hostel Management System (HMS) Enterprise Edition v2.4.0** into an auditable, enterprise-grade financial management platform powered by strict double-entry bookkeeping.

The system ensures that every financial transaction across residential operations (fee billing, online payment gateway collections, scholarship disbursements, fee concessions, and refunds) flows into an immutable, double-entry general ledger with complete audit trails.

---

## 2. Core Architectural Principles

```
  Operational Events (Invoices, Payments, Scholarships, Concessions, Refunds)
                                  │
                                  ▼
                     [Accounting Mapping Engine]
                                  │
                                  ▼
                   [Double-Entry Validation Rule]
                    (Total Debits == Total Credits)
                                  │
                                  ▼
                   [Voucher & Journal Entry System]
                    (Draft -> Review -> Approved -> Posted)
                                  │
                                  ▼
                        [General Ledger Engine]
                         (Running Balances in Paise)
                                  │
          ┌───────────────────────┼───────────────────────┐
          ▼                       ▼                       ▼
   [Trial Balance]     [Profit & Loss Statement]   [Balance Sheet]
   (Debits == Credits)  (Surplus / Deficit)         (Assets = Liab + Equity)
```

### 2.1 Integer Paise Representation
To eliminate IEEE-754 floating-point rounding errors and ensure exact mathematical balancing, all currency calculations and database fields are denominated in integer **paise** ($1\text{ INR} = 100\text{ paise}$).

### 2.2 Strict Double-Entry Invariant
Every posted journal transaction must contain at least two lines and satisfy:
$$\sum \text{Debits} = \sum \text{Credits} > 0$$
Any unbalanced journal entry is atomically rejected before database commitment.

### 2.3 Ledger Immutability & Reversal Vouchers
Once a journal entry transitions to `Posted`, its records cannot be updated or deleted. Corrections are executed through audited **Reversal Vouchers** (`Reversal_Voucher`), which create a reciprocal balanced entry in an open accounting period, restoring account balances and linking back to the original voucher ID.

---

## 3. Module Hierarchy & Key Components

1. **Financial Years & Accounting Periods (`financial_years`, `accounting_periods`)**: Supports 12 monthly periods per financial year with lifecycle statuses (`Open`, `Closed`, `Locked`). Transactions are blocked in closed or locked periods.
2. **Chart of Accounts (`chart_of_accounts`)**: Configurable 5-category hierarchical ledger:
   - **Assets** (1000 series): Cash, Banks, Fee Receivables, Fixed Assets.
   - **Liabilities** (2000 series): Caution Deposits, Refund Payables, Sundry Creditors.
   - **Equity / Fund Balance** (3000 series): Institutional General Fund Balance, Endowments.
   - **Revenue** (4000 series): Hostel Accommodation Fees, Mess Fees, Late Fines, Misc Income.
   - **Expenses** (5000 series): Food & Provisions, Electricity & Utilities, Repairs & Maintenance, Financial Aid, Concessions, Depreciation.
3. **Journal & Voucher System (`journal_entries`, `journal_entry_lines`, `voucher_sequences`)**: Unique voucher references e.g. `HMS-JV-YYYYMM-XXXXXX`, supporting Maker-Checker workflows and attachments.
4. **Bank Account Management & Bank Reconciliation (`bank_accounts`, `bank_statements`, `bank_reconciliations`)**: Multi-bank account tracking, CSV statement ingestion, and automated transaction matching.
5. **Financial Statements Generator**: Real-time generation of Trial Balance, Statement of Surplus/Deficit (P&L), Balance Sheet, and Cash Flow Statement.
6. **Ageing Analytics & Dashboards**: Real-time receivables ageing (0-30, 31-60, 61-90, >90 days), payables ageing, and executive metrics.
