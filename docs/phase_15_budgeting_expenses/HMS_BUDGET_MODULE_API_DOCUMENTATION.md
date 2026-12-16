# Budgeting, Expenses & Vendor Payments API Documentation
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### Base Route: `/api/v1/budget-expenses`

All endpoints enforce JWT Bearer authentication and role-based access control (RBAC).
Monetary values are strictly handled as integer paise ($100\text{ paise} = 1\text{ INR}$).

---

### Endpoint Reference Table

| Category | Method | Endpoint | Allowed Roles | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Categories** | `GET` | `/categories` | All Auth | List all budget categories |
| | `POST` | `/categories` | superadmin, admin, accountant | Create a new budget category |
| **Cost Centres** | `GET` | `/cost-centres` | All Auth | List all cost centres |
| | `POST` | `/cost-centres` | superadmin, admin, accountant | Create a new cost centre |
| **Budgets** | `GET` | `/budgets` | All Auth | List institutional budgets with filters |
| | `GET` | `/budgets/{id}` | All Auth | Get full budget detail and remaining balance |
| | `POST` | `/budgets` | superadmin, admin, accountant, warden, manager | Submit new budget proposal |
| | `POST` | `/budgets/{id}/approval` | superadmin, admin, accountant | Maker-Checker budget approval/rejection |
| **Reallocations** | `POST` | `/reallocations` | superadmin, admin, accountant, warden, manager | Request inter-budget transfer |
| | `POST` | `/reallocations/{id}/decision` | superadmin, admin, accountant | Approve/reject budget transfer |
| **Commitments** | `POST` | `/commitments` | superadmin, admin, accountant, warden, manager | Create commitment against budget |
| **Expenses** | `GET` | `/expenses` | All Auth | List expense records with filters |
| | `GET` | `/expenses/{id}` | All Auth | Get single expense record |
| | `POST` | `/expenses` | superadmin, admin, accountant, warden, manager | Submit operational expense |
| | `POST` | `/expenses/{id}/decision` | superadmin, admin, accountant | Approve expense and post to GL |
| **Reimbursements**| `GET` | `/reimbursements` | All Auth | List employee reimbursement claims |
| | `POST` | `/reimbursements` | All Auth | Submit reimbursement claim |
| | `POST` | `/reimbursements/{id}/decision`| superadmin, admin, accountant | Approve/reject reimbursement |
| | `POST` | `/reimbursements/{id}/pay` | superadmin, admin, accountant | Disburse reimbursement & post to GL |
| **Advances** | `GET` | `/advances` | All Auth | List operational advances |
| | `POST` | `/advances` | superadmin, admin, accountant, warden, manager | Request staff/operational advance |
| | `POST` | `/advances/{id}/decision` | superadmin, admin, accountant | Approve/reject advance request |
| | `POST` | `/advances/{id}/disburse` | superadmin, admin, accountant | Disburse advance & post Dr. 1210 / Cr. 1020 |
| | `POST` | `/advances/settlements` | superadmin, admin, accountant | Settle advance with bills/cash return |
| **Invoices** | `GET` | `/vendor-invoices` | All Auth | List vendor invoices |
| | `GET` | `/vendor-invoices/{id}` | All Auth | Get vendor invoice details |
| | `POST` | `/vendor-invoices` | superadmin, admin, accountant, warden, manager | Record incoming vendor invoice |
| | `POST` | `/vendor-invoices/{id}/three-way-match` | superadmin, admin, accountant, warden, manager | Execute 3-way match against PO and GRN |
| | `POST` | `/vendor-invoices/{id}/approve` | superadmin, admin, accountant | Approve invoice & post Dr. Expense / Cr. 2110 |
| **Payments** | `GET` | `/vendor-payments` | All Auth | List vendor payment requests |
| | `POST` | `/vendor-payments` | superadmin, admin, accountant, warden, manager | Create vendor payment request |
| | `POST` | `/vendor-payments/{id}/decision` | superadmin, admin, accountant | Approve/reject payment request |
| | `POST` | `/vendor-payments/{id}/settle` | superadmin, admin, accountant | Settle payment & post Dr. 2110 / Cr. 1020 |
| **Reports** | `GET` | `/reports/budget-vs-actual` | All Auth | Budget vs Actual variance summary |
| | `GET` | `/reports/budget-vs-actual/export-csv` | All Auth | CSV export of Budget vs Actual |
| | `GET` | `/reports/vendor-ageing` | All Auth | Vendor payables ageing schedule |
| | `GET` | `/dashboard/overview` | All Auth | Role-based dashboard overview KPIs |
