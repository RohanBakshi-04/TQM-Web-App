# Financial Control, Vendor Ageing & Internal Audit Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Internal Financial Controls
The module implements enterprise internal controls across five essential dimensions:
1. **Segregation of Duties (SoD)**: Enforces Maker-Checker separation across budget allocation, reallocation, expense approval, reimbursement disbursement, and vendor payments.
2. **Encumbrance / Commitment Accounting**: Approved Purchase Orders lock budget funds prior to invoice receipt, preventing commitment overruns.
3. **Audit Trail Completeness**: Every record stores user IDs, exact ISO timestamps, change rationales, and corresponding immutable General Ledger journal entry IDs.
4. **Tolerance Controls**: 3-Way matching strictly flags any price variance $> 2.0\%$ between PO and vendor invoice.
5. **Double-Entry Reconciliation**: Every expense, reimbursement, advance disbursement, advance settlement, and vendor payment generates balanced debit and credit entries.

---

### 2. Vendor Payables Ageing Analysis
To optimize working capital and maintain vendor goodwill, outstanding liabilities in `vendor_invoices` are bucketed based on overdue calendar days:
- **Current (0–30 Days)**: Freshly verified invoices within agreed credit terms.
- **31–60 Days**: Approaching due date or mildly overdue.
- **61–90 Days**: Overdue; flagged for payment scheduling.
- **>90 Days (Critical)**: High-risk overdue invoices requiring immediate financial officer intervention.

#### Endpoint: `GET /api/v1/budget-expenses/reports/vendor-ageing`
Returns structured ageing schedules grouped by vendor with detailed bucketed values in integer paise.

---

### 3. Role-Based Financial Dashboards
The dashboard API (`GET /api/v1/budget-expenses/dashboard/overview`) provides role-tailored metrics:
- **Finance Manager / Management**: Overall budget utilization rate, approved vs utilized paise, committed balances, overspent warnings.
- **Chief Accountant**: Pending invoice approvals, unliquidated advances, overdue settlement alerts, ageing liability summary.
- **Hostel Warden / Cost Centre Head**: Active cost centre remaining capacity, submitted reimbursement claims.
