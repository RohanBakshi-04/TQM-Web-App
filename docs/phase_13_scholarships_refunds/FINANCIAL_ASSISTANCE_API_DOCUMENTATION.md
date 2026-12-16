# Financial Assistance, Concession & Refund API Reference

Base Endpoint: `/api/v1/financial-aid`

All endpoints require authentication via Bearer JWT token. Financial amounts in payloads and responses are in integer **paise** (1 INR = 100 paise) unless suffixed with `_inr`.

---

## 1. Funding Sources Endpoints

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/funding-sources` | `Admin`, `Superadmin`, `Accountant` | Create funding source / budget allocation. |
| `GET` | `/funding-sources` | `Admin`, `Superadmin`, `Accountant`, `Warden` | List funding sources with filtering. |
| `GET` | `/funding-sources/{id}` | Any Authorized User | Retrieve details of specific funding source. |

---

## 2. Scholarship Programmes Endpoints

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/programmes` | `Admin`, `Superadmin` | Formulate a new scholarship scheme. |
| `GET` | `/programmes` | All Roles | List published/active scholarship schemes. |
| `GET` | `/programmes/{id}` | All Roles | Scheme details, eligibility criteria & documents. |
| `PATCH` | `/programmes/{id}/status` | `Admin`, `Superadmin` | Transition status (`Draft`, `Published`, `Active`, `Closed`). |

---

## 3. Scholarship Applications & Documents

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/applications` | `Student` | Submit new scholarship application. |
| `GET` | `/applications` | All Roles | List applications (filtered by student/status). |
| `GET` | `/applications/{id}` | All Roles | Complete application details & document tree. |
| `POST` | `/applications/{id}/assign-reviewer`| `Admin`, `Accountant` | Assign reviewer user to application. |
| `POST` | `/applications/{id}/decision` | `Admin`, `Accountant` | Maker-Checker decision (`Approve` / `Reject`). |
| `POST` | `/applications/{id}/documents` | `Student` | Upload supporting document. |
| `POST` | `/documents/{id}/verify` | `Admin`, `Warden`, `Accountant`| Verify, reject or request resubmission of doc. |

---

## 4. Awards, Disbursements & Renewals

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/awards` | `Admin`, `Accountant` | Create formal award record. |
| `GET` | `/awards` | All Roles | List scholarship awards. |
| `GET` | `/awards/{id}` | All Roles | Award details & disbursement history. |
| `POST` | `/awards/{id}/disburse` | `Admin`, `Accountant` | Disburse via Fee Adjustment or Direct Payout. |
| `POST` | `/renewals` | `Student`, `Admin` | Submit scholarship renewal request. |
| `POST` | `/renewals/{id}/decision` | `Admin`, `Accountant` | Approve/reject renewal and spawn new award. |

---

## 5. Fee Concessions & Waivers

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/concessions/policies` | `Admin`, `Superadmin` | Configure concession policy. |
| `GET` | `/concessions/policies` | All Roles | List active concession policies. |
| `POST` | `/concessions/requests` | `Student`, `Admin` | Submit concession request for an unpaid invoice. |
| `GET` | `/concessions/requests` | All Roles | List concession requests. |
| `POST` | `/concessions/requests/{id}/decision`| `Admin`, `Accountant` | Maker-Checker decision & invoice recalculation. |

---

## 6. Refunds & Gateway Settlements

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/refunds/policies` | `Admin`, `Superadmin` | Define refund policy. |
| `GET` | `/refunds/policies` | All Roles | List refund policies. |
| `GET` | `/refunds/calculate` | All Roles | Calculate eligible refund preview. |
| `POST` | `/refunds/requests` | `Student`, `Admin` | Submit fee refund request. |
| `GET` | `/refunds/requests` | All Roles | List refund requests. |
| `POST` | `/refunds/requests/{id}/decision` | `Admin`, `Accountant` | Approve or reject refund request. |
| `POST` | `/refunds/requests/{id}/process` | `Admin`, `Accountant` | Execute refund via Gateway Adapter or Bank Payout. |

---

## 7. Dashboards & Reports

| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/dashboard/metrics` | `Admin`, `Superadmin`, `Accountant` | Real-time institutional financial assistance summary. |
| `GET` | `/student/summary` | `Student` | Student personal financial assistance overview. |
| `GET` | `/reports/export-csv` | `Admin`, `Accountant` | Export CSV report (`awards`, `disbursements`, `refunds`, `concessions`). |
