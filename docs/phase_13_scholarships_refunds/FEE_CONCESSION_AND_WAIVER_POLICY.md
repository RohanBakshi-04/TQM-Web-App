# Fee Concession & Waiver Policy and Implementation Guide

## 1. Overview & Policy Framework

Fee concessions and waivers provide structured fee relief for defined institutional categories, hardship scenarios, and sibling enrollments.

### 1.1 Concession Categories

1. **Staff Ward Concession (`Staff_Ward`)**: Fixed percentage or lump-sum deduction for children of permanent university employees.
2. **Sibling Concession (`Sibling`)**: Concession applicable when two or more siblings are concurrently accommodated in the hostel system.
3. **Sports & Cultural Excellence (`Sports`)**: Merit concessions for students representing the institution at state, national, or international competitions.
4. **Economic Hardship & Need (`Need_Based`)**: Relief granted to families suffering unexpected financial catastrophes or bereavement.
5. **Special Category / Discretionary (`Discretionary`)**: Institutional leadership / director's discretionary waivers.

---

## 2. Concession Request & Validation Workflow

```
[Student / Admin Initiates Request]
                │
                ▼
  [Validate Target Invoice]
  - Invoice must exist
  - Invoice status must not be Paid or Cancelled
  - Concession amount cannot exceed unpaid invoice balance
                │
                ▼
  [Maker-Checker Decision]
  - Approver cannot be the applicant student
  - If Rejected: mandatory rejection reason
  - If Approved: compute final concession amount
                │
                ▼
  [Invoice Recalculation & Adjustment Posting]
  - Update invoices.discount_amount_paise
  - If remaining balance == 0: status = 'Paid'
  - If remaining balance > 0: status = 'Partially_Paid'
  - Insert record into fee_adjustments
```

---

## 3. Data Integrity & Financial Precision

- All concessions calculate amounts strictly in integer paise.
- Concessions specify maximum limits either as a percentage of total invoice liabilities (`concession_percentage`) or as an absolute cap (`max_concession_paise`).
- Once applied, the concession reference (`HMS-CONC-YYYYMM-XXXXXX`) is stamped across both the concession request and the corresponding ledger adjustment.
