# Expense Management & General Ledger Posting Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Expense Lifecycle Architecture
Operational expenses are captured systematically from generation through settlement and ledger posting:
1. **Creation**:
   - Unique reference identifier assigned: `HMS-EXP-YYYYMM-XXXXXX`.
   - Links to budget, cost centre, financial year, and category.
   - Captures subtotal paise, tax paise, payment method, payee details, and supporting document URL.
2. **Approval & Review**:
   - Maker-checker verification by designated finance officer.
3. **Double-Entry General Ledger Posting**:
   - Automated journal entry creation via `AccountingService.create_journal_entry`.
   - Balanced Debits and Credits posted directly into immutable GL tables.

---

### 2. Category-to-GL Mapping Matrix
| Operational Category | Category Code | Account Code | GL Account Name |
| :--- | :--- | :--- | :--- |
| Food & Dining | `OP-MESS` | `5010` | Mess Food & Provision Expenses |
| Power & Utilities | `OP-ELEC` | `5020` | Electricity & Utility Expenses |
| Infrastructure Upkeep | `OP-MAINT` | `5030` | Facility Repairs & Maintenance |
| Welfare & Student Aid | `WEL-AID` | `5040` | Scholarship & Financial Aid Expense |
| Sanitation & Staff | `HR-STAFF` | `5070` | Housekeeping & Sanitation Expenses |
| Miscellaneous Expenses | `OTHER` | `5080` | Miscellaneous Operating Expense |

---

### 3. Credit Account Selection Rules
- **Vendor Payee**: Credited to `2110 Sundry Creditors & Vendor Payables` (creating an open liability).
- **Cash Payment**: Credited to `1010 Cash in Hand`.
- **Bank / NEFT / RTGS / Cheque / UPI**: Credited to `1020 Primary Bank Account (SBI)`.

---

### 4. Expenditure Impact on Budget Capacity
Upon posting, the linked institutional budget is atomically updated:
$$\text{Utilized Paise} \leftarrow \text{Utilized Paise} + \text{Total Amount Paise}$$
$$\text{Remaining Paise} \leftarrow \max(0, \text{Revised Paise} - \text{Committed Paise} - \text{Utilized Paise})$$
If utilization crosses $80.0\%$, a `Warning` alert is triggered; if utilization reaches or exceeds $100.0\%$, an `Overspent` flag is permanently displayed on management dashboards.
