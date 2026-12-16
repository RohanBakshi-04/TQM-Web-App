# HMS Enterprise Edition — Asset Accounting & General Ledger Integration (Phase 20)

## 1. Overview
The Fixed Asset Module is deeply integrated with the Double-Entry General Ledger (Prompt 14) and Chart of Accounts (`chart_of_accounts`), ensuring complete auditability, statutory compliance, and balance sheet reconciliation.

## 2. Dedicated Fixed Asset Chart of Accounts
Migration 050 verified and provisioned the following dedicated GL accounts:

| Account Code | Account Name | Account Type | Balance Normal | Description |
| :--- | :--- | :--- | :--- | :--- |
| `1510` | Furniture and Fixtures | Asset | Debit | Hostel cots, study tables, wardrobes, dining chairs |
| `1520` | Electrical & Electronic Equipment| Asset | Debit | Air conditioners, water coolers, CCTV, biometric turnstiles |
| `1530` | Computer Hardware & IT Equipment | Asset | Debit | Desktop PCs, servers, routers, switches, printers |
| `1540` | Machinery, Plant & Kitchen Eqpt | Asset | Debit | Diesel generators, laundry washers, kitchen mixers, pumps |
| `1550` | Vehicles & Fleet Equipment | Asset | Debit | Institutional vans, ambulances, campus utility vehicles |
| `1590` | Accumulated Depreciation | Contra-Asset | Credit | Total historical amortization offset against fixed assets |
| `4090` | Gain on Disposal of Assets | Income | Credit | Net realized surplus from asset auction/sale |
| `5080` | Depreciation Expense | Expense | Debit | Periodic operational amortization charge |
| `5090` | Loss on Disposal of Assets | Expense | Debit | Net realized deficit from asset retirement or scrapping |

## 3. General Ledger Transaction Summary

### A. Asset Capitalization
```
Debit:   1510-1550  Fixed Asset Account                  ₹[Cost]
Credit:  2010       Accounts Payable / Capital Clearing  ₹[Cost]
```

### B. Periodic Monthly / Annual Depreciation Run
```
Debit:   5080       Depreciation Expense                 ₹[Depreciation]
Credit:  1590       Accumulated Depreciation (Contra)    ₹[Depreciation]
```

### C. Asset Disposal (Gain Scenario)
```
Debit:   1020       Bank / Cash Account (Proceeds)       ₹[Proceeds]
Debit:   1590       Accumulated Depreciation             ₹[Acc_Dep]
Credit:  1510-1550  Fixed Asset Account (Original Cost)  ₹[Original_Cost]
Credit:  4090       Gain on Disposal of Fixed Assets     ₹[Gain]
```

### D. Asset Disposal (Loss Scenario)
```
Debit:   1020       Bank / Cash Account (Proceeds)       ₹[Proceeds]
Debit:   1590       Accumulated Depreciation             ₹[Acc_Dep]
Debit:   5090       Loss on Disposal of Fixed Assets     ₹[Loss]
Credit:  1510-1550  Fixed Asset Account (Original Cost)  ₹[Original_Cost]
```

## 4. Integer Arithmetic & Balancing Verification
All calculations use integer paise ($1\text{ INR} = 100\text{ paise}$).
Every journal voucher generated is validated by `AccountingService` ensuring $\sum \text{Debits} == \sum \text{Credits}$ before posting.
