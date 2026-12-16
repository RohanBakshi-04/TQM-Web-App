# HMS Enterprise Edition v2.4.0 — Payroll Approval & Disbursement Workflow
**Document Reference:** `HMS-DOC-P18-006`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. Maker-Checker Review Protocol

To prevent unauthorized financial leakage and ensure regulatory governance, the HMS payroll system enforces a formal Maker-Checker dual control workflow:

```
[HR / Payroll Specialist] ──> Initiates Calculation ──> Period State: "Under_Review"
                                                               |
                                                               v
[Accounts Officer / Warden] ──> Formal Review ─────────> Action: Approved OR Rejected
                                                               |
                +----------------------------------------------+
                |                                              |
                v (Approved)                                   v (Rejected)
        State: "Approved"                              State: "Draft"
                |                                      (Requires re-calculation)
                v
        Payslip Generation
        Disbursement Batch Creation
                |
                v
        Disbursement Execution
        State: "Paid"
```

1. **Maker Action (`POST /api/v1/payroll/calculate`):**
   - Executed by HR or Payroll Specialist.
   - Calculates line-item earnings, statutory deductions, and employer costs for all active employees.
   - Updates period state to `Under_Review`.
   - Emits audit log in `payroll_approval_records` with action `Calculated`.
2. **Checker Action (`POST /api/v1/payroll/review/{period_id}`):**
   - Executed by authorized supervisor (Warden, Finance Officer, or SuperAdmin).
   - If `Approved`: Updates `payroll_periods.status = 'Approved'` and all employee line records to `Approved`.
   - If `Rejected`: Reverts period to `Draft` and resets calculated run lines.
   - Emits timestamped audit trail in `payroll_approval_records`.

---

## 2. Salary Disbursement Batches & Bank Settlement

Once a payroll period is in `Approved` status:
1. **Batch Assembly (`POST /api/v1/payroll/disbursements/batches`):**
   - Aggregates all pending payslips for the period.
   - Generates batch reference `HMS-BAT-YYYYMM-XXXX`.
   - Resolves target bank account details (`bank_account_number`, `bank_ifsc_code`) from employee payroll profiles.
   - Creates individual transactions in `payroll_payment_transactions` with status `Pending`.
2. **Bank File Export:**
   - Generates corporate banking NEFT/RTGS batch upload format (SBI Corporate Portal / HDFC Enet format).
3. **UTR Settlement (`POST /api/v1/payroll/disbursements/settle`):**
   - Accounts Officer inputs the Unique Transaction Reference (UTR) provided by the bank (e.g. `UTR-HDFC-20261130-998811`).
   - Marks all batch transactions as `Settled`.
   - Updates all employee payslips to `payment_status = 'Paid'` and attaches payment reference.
   - Updates `payroll_periods.status = 'Paid'` with `disbursement_date = CURRENT_DATE`.
