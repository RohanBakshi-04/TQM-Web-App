# Journal & Voucher Workflow and Maker-Checker Governance

## 1. Supported Voucher Types

The HMS journal engine standardizes transactions across 10 specialized voucher categories:

| Voucher Type | Prefix | Description | Typical Application |
| :--- | :---: | :--- | :--- |
| **`General_Journal`** | `JV` | Non-cash general journal entries | Accruals, balance reclassifications |
| **`Payment_Voucher`** | `PV` | Outgoing cash and bank disbursements | Vendor payments, direct refunds |
| **`Receipt_Voucher`** | `RV` | Incoming cash and bank deposits | Fee collections, miscellaneous receipts |
| **`Contra_Voucher`** | `CV` | Internal transfers between bank/cash | Bank deposits from petty cash |
| **`Adjustment_Voucher`** | `ADJ` | Inter-account adjustments | Scholarship fee offsets |
| **`Credit_Note`** | `CN` | Negative adjustments to receivables | Fee concessions, approved waivers |
| **`Debit_Note`** | `DN` | Additional charges to receivables | Disciplinary fines, damage assessments |
| **`Reversal_Voucher`** | `REV` | Reciprocal cancellation vouchers | Correcting erroneously posted entries |
| **`Opening_Balance_Voucher`**| `OBV` | Fiscal year balance rollovers | Initializing audited opening positions |
| **`Depreciation_Voucher`** | `DEP` | Amortization of residential assets | Period-end depreciation of furniture |

---

## 2. Voucher Lifecycle States

```
[Draft] ────────► [Submitted] ────────► [Under Review] ────────► [Approved] ────────► [Posted]
   │                                           │
   ▼                                           ▼
[Cancelled]                                [Rejected]
```

- **Draft**: Work in progress; lines and narrations can be modified.
- **Submitted / Under Review**: Locked for editing; pending financial review.
- **Approved & Posted**: Atomic commitment to General Ledger; running balances updated.
- **Rejected**: Maker-Checker rejection with audited feedback; remains in database for audit trail.

---

## 3. Maker-Checker Segregation

To comply with internal accounting controls and prevent unauthorized financial manipulation:
1. **No Self-Approval**: A user who drafts a manual journal voucher cannot approve or post it.
2. **Role Boundaries**:
   - `Accountant`: Formulates draft vouchers and submits for review.
   - `Finance Officer` / `Admin` / `Superadmin`: Reviews and approves vouchers exceeding operational thresholds.
3. **Automated Operational Vouchers**: Vouchers generated via verified system adapters (Prompt 11, Prompt 12, Prompt 13) are automatically verified and posted upon cryptographic proof of the underlying event.
