# HMS Enterprise Edition — Vendor Invoice & Three-Way Matching Workflow Guide

## 1. Overview
The Vendor Invoice Verification subsystem establishes watertight financial controls connecting procurement with Prompt 14 (Accounting & General Ledger) and Prompt 15 (Budgeting & Expenses).

---

## 2. The Three-Way Matching Protocol

```
┌─────────────────────────┐          ┌─────────────────────────┐          ┌─────────────────────────┐
│     Purchase Order      │          │    Goods Receipt Note   │          │     Vendor Invoice      │
│   (Authorized Amount,   │ <======> │   (Accepted Quantities, │ <======> │    (Billed Amount,      │
│      Line Items)        │          │    Inspection Status)   │          │     Tax, Line Items)    │
└─────────────────────────┘          └─────────────────────────┘          └─────────────────────────┘
                                                  │
                                                  ▼
                                 ┌─────────────────────────────────┐
                                 │      Automated 3-Way Match      │
                                 │    - Price Variance <= 2.0%     │
                                 │    - Quantities <= Accepted     │
                                 │    - Status: Matched / Mismatch │
                                 └────────────────┬────────────────┘
                                                  │
                                                  ▼
                                 ┌─────────────────────────────────┐
                                 │   General Ledger Auto-Journal   │
                                 │    - Cr. Accounts Payable 2010  │
                                 │    - Dr. Expense / Inventory    │
                                 └─────────────────────────────────┘
```

1. **Parameters Compared**:
   - **PO vs Invoice Price**: Checks whether the billed unit price and total amount exceed authorized PO terms. Variance above 2% flags an automatic mismatch requiring CFO approval.
   - **GRN vs Invoice Quantity**: Verifies that the billed quantity does not exceed the physically accepted quantity. Items rejected or held in quarantine cannot be approved for payment.
   - **Tax Consistency**: Compares GST calculations on base amounts against statutory HSN/SAC classifications.
2. **Double-Entry Journal Generation**:
   - Upon invoice approval, the system generates double-entry vouchers via `AccountingService`:
     - **Credit**: Accounts Payable (`Account 2010`) for the gross payable amount.
     - **Debit**: Operational Expense (`Account 5020`) or Inventory Asset (`Account 1050`) for the net amount.
     - **Debit**: Input Tax Credit (CGST/SGST/IGST Accounts) for eligible tax components.
