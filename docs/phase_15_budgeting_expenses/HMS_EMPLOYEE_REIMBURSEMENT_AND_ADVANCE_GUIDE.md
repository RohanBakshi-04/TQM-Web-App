# Employee Reimbursement & Advance Settlement Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Employee Reimbursements
Staff and wardens frequently incur out-of-pocket expenses for hostel operations (e.g. emergency student medical transit, minor hardware repairs, hostel day supplies).

#### Workflow:
1. **Submission (`HMS-REIMB-YYYYMM-XXXXXX`)**:
   - Requester submits claim with date, category, cost centre, integer amount in paise, purpose, and digital receipt URL.
   - Status: `Submitted`.
2. **Maker-Checker Review**:
   - Accounts clerk or warden supervisor reviews legitimacy and receipt authenticity.
   - Status transitions to `Approved` or `Rejected`.
3. **Disbursement & GL Posting**:
   - Payment processed via bank transfer or petty cash.
   - Posts balanced journal entry:
     - **Debit**: Operational Expense Account (e.g. `5080 Miscellaneous Operating Expense`)
     - **Credit**: `1020 Primary Bank Account (SBI)` (or `1010 Cash in Hand`)
   - Linked budget's `utilized_paise` increases; status transitions to `Paid`.

---

### 2. Operational & Staff Advances
For bulk event organization or field procurement, institutional advances are issued subject to strict settlement deadlines.

#### Advance Lifecycle:
1. **Requisition (`HMS-ADV-YYYYMM-XXXXXX`)**:
   - Requisitioned by staff member specifying purpose, requested amount in paise, and target settlement deadline.
   - Status: `Requested`.
2. **Approval & Disbursement**:
   - Upon checker approval, funds are disbursed via bank transfer.
   - Double-entry posting:
     - **Debit**: `1210 Prepaid Expenses / Employee Advances` (Asset Account)
     - **Credit**: `1020 Primary Bank Account (SBI)`
   - Status: `Disbursed`.
3. **Advance Settlement (`HMS-ADVSET-YYYYMM-XXXXXX`)**:
   - The recipient submits bills and vouchers for approved expenditure and returns any unspent cash balance:
     $$\text{Total Settlement} = \text{Settlement Expense Amount} + \text{Return Cash Amount}$$
   - Guard invariant: $\text{Total Settlement} \le \text{Outstanding Advance Balance}$.
   - Double-entry posting:
     - **Debit**: Operational Expense Account (`5080`) for verified expenses.
     - **Debit**: `1020 Bank Account` (or `1010 Cash`) for surplus cash returned.
     - **Credit**: `1210 Prepaid Expenses / Employee Advances` for full settlement sum.
   - When remaining balance reaches $0$, status automatically transitions to `Settled`.
