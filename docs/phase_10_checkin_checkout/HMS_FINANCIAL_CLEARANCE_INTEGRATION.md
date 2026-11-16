# HMS Financial Clearance & No-Dues Integration Guide

## 1. Overview
The Financial Clearance integration links the student departure lifecycle directly with the institutional finance and accounting ledger (`invoices` and `payments` tables). This guarantees that no resident can vacate or receive a No-Dues Certificate with outstanding pecuniary liabilities.

## 2. Live Dues Calculation Algorithm
During clearance evaluation for `Finance and Accounts`, the system computes real-time liabilities using the authoritative SQL formula:
```sql
SELECT COALESCE(SUM(total_amount_paise + fine_amount_paise - discount_amount_paise - paid_amount_paise), 0) AS outstanding_dues_paise
FROM invoices
WHERE student_id = ?
  AND status IN ('Pending', 'Partially_Paid', 'Overdue');
```

## 3. Security Deposit Reconciliation
1. **Deposit Audit**: Queries `student_deposits` for refundable caution deposit.
2. **Damage Offsets**: If the exit inspection identifies damage charges (`approved_charge_paise > 0`), an automated debit offset is generated against the caution deposit.
3. **Refund Authorization**: The residual deposit balance is queued for treasury disbursement (`Refund_Pending`).

## 4. Automated Clearance Synchronization
When all outstanding invoices reflect zero balance and damage offsets are accounted for, the `Finance and Accounts` clearance transitions to `Cleared`.
