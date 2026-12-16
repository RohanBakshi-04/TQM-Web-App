# HMS Enterprise Edition v2.4.0 — Payroll REST API Specification
**Document Reference:** `HMS-DOC-P18-009`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. Endpoint Overview

All endpoints are mounted under prefix `/api/v1/payroll` with Bearer token authorization and RBAC verification:

| HTTP Method | Route Path | Access Role | Description |
|---|---|---|---|
| `GET` | `/api/v1/payroll/structures` | Admin, Warden, HR | List configured salary structures |
| `POST` | `/api/v1/payroll/structures` | Admin, SuperAdmin | Create new salary structure |
| `GET` | `/api/v1/payroll/structures/{id}` | Admin, Warden | Get salary structure details |
| `GET` | `/api/v1/payroll/profiles` | Admin, Warden, HR | List employee payroll profiles |
| `POST` | `/api/v1/payroll/profiles` | Admin, HR | Create or link employee payroll profile |
| `GET` | `/api/v1/payroll/profiles/{emp_id}` | Admin, Self | Get single employee payroll profile |
| `GET` | `/api/v1/payroll/periods` | Admin, Warden, Accounts | List payroll period cycles |
| `POST` | `/api/v1/payroll/periods` | Admin, HR | Create new payroll cycle |
| `GET` | `/api/v1/payroll/periods/{id}` | Admin, Warden | Get payroll period details |
| `POST` | `/api/v1/payroll/calculate` | HR, Admin | Execute monthly payroll computation |
| `POST` | `/api/v1/payroll/review/{period_id}` | Warden, Finance, Admin | Maker-Checker review (Approve / Reject) |
| `POST` | `/api/v1/payroll/payslips/generate-and-publish` | Finance, Admin | Generate and publish official payslips |
| `GET` | `/api/v1/payroll/payslips/{emp_id}/{period_id}` | Admin, Self | View employee itemized payslip |
| `POST` | `/api/v1/payroll/revisions` | SuperAdmin, HR Head | Record authorized salary revision |
| `POST` | `/api/v1/payroll/arrears` | Finance, Admin | Log retroactive salary arrears |
| `POST` | `/api/v1/payroll/recoveries` | Finance, Admin | Record staff advance recovery instruction |
| `POST` | `/api/v1/payroll/disbursements/batches` | Finance Officer | Assemble salary disbursement batch |
| `POST` | `/api/v1/payroll/disbursements/settle` | Accounts Head | Settle payment batch with bank UTR |
| `POST` | `/api/v1/payroll/accounting/post-journal` | Accounts Head | Post double-entry journal to GL |
| `POST` | `/api/v1/payroll/budget/utilize` | Finance Officer | Update institutional budget utilization |
| `GET` | `/api/v1/payroll/reports/register/{period_id}` | Admin, Finance, Auditor | Download full payroll register report |

---

## 2. Sample Payloads & Schemas

### 2.1 Calculate Payroll Request
`POST /api/v1/payroll/calculate`
```json
{
  "payroll_period_id": 1,
  "run_type": "Standard",
  "executed_by_user_id": 1
}
```
**Response:** `200 OK`
```json
{
  "run_id": 1,
  "run_reference": "HMS-RUN-202611-0001",
  "payroll_period_id": 1,
  "total_employees": 93,
  "gross_pay_paise": 328500000,
  "total_deductions_paise": 38400000,
  "net_salaries_paise": 290100000,
  "employer_cost_paise": 367200000,
  "status": "Under_Review"
}
```

### 2.2 Maker-Checker Review Request
`POST /api/v1/payroll/review/1`
```json
{
  "action_type": "Approved",
  "action_by_user_id": 2,
  "remarks": "Verified attendance summaries, overtime records, and statutory deductions for all 93 staff."
}
```
**Response:** `200 OK`
```json
{
  "id": 1,
  "period_code": "PR-2026-11",
  "period_name": "November 2026 Payroll Cycle",
  "status": "Approved",
  "approved_by_user_id": 2,
  "approved_at": "2026-11-18T07:15:00"
}
```

### 2.3 Settle Payment Batch Request
`POST /api/v1/payroll/disbursements/settle`
```json
{
  "batch_id": 1,
  "utr_reference": "UTR-HDFC-20261130-998811",
  "settled_by_user_id": 1
}
```
**Response:** `200 OK`
```json
{
  "id": 1,
  "batch_reference": "HMS-BAT-202611-0001",
  "batch_status": "Settled",
  "payroll_period_status": "Paid",
  "total_disbursed_paise": 290100000,
  "status": "Completed"
}
```
