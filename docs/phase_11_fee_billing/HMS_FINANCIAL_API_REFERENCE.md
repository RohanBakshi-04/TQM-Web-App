# HMS Enterprise Edition — Financial API Reference

## 1. Overview
All Phase 11 endpoints are mounted under `/api/v1/billing` with full role-based authorization, Pydantic DTO validation, and decimal-safe monetary arithmetic in paise.

## 2. Endpoints Summary
| Method | Path | Required Role | Summary |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/billing/categories` | Authenticated | List fee categories |
| `POST` | `/api/v1/billing/categories` | Finance Staff | Create fee category |
| `PUT` | `/api/v1/billing/categories/{cat_id}` | Finance Staff | Update fee category |
| `GET` | `/api/v1/billing/structures` | Authenticated | List fee structures |
| `POST` | `/api/v1/billing/structures` | Finance Staff | Create advanced fee structure |
| `GET` | `/api/v1/billing/structures/{id}` | Authenticated | Get structure details & versions |
| `PUT` | `/api/v1/billing/structures/{id}` | Finance Staff | Update structure with auto-versioning |
| `POST` | `/api/v1/billing/assignments` | Finance Staff | Assign student fee structure |
| `POST` | `/api/v1/billing/assignments/bulk` | Finance Staff | Bulk assign fee structures |
| `GET` | `/api/v1/billing/assignments` | Authenticated | List student fee assignments |
| `POST` | `/api/v1/billing/periods` | Finance Staff | Create billing period |
| `GET` | `/api/v1/billing/periods` | Authenticated | List billing periods |
| `POST` | `/api/v1/billing/runs/preview` | Finance Staff | Preview billing run totals |
| `POST` | `/api/v1/billing/runs/execute` | Finance Staff | Execute transactional billing run |
| `POST` | `/api/v1/billing/invoices/{id}/installments` | Finance Staff | Create installment schedule |
| `GET` | `/api/v1/billing/invoices/{id}/installments` | Authenticated | Get invoice installment plans |
| `POST` | `/api/v1/billing/late-fees/rules` | Executive Admin | Create late fee policy rule |
| `GET` | `/api/v1/billing/late-fees/rules` | Authenticated | List late fee rules |
| `POST` | `/api/v1/billing/late-fees/assess` | Finance Staff | Assess penalties on overdue invoices |
| `POST` | `/api/v1/billing/late-fees/assessments/{id}/waive` | Executive Admin | Waive late fee assessment |
| `POST` | `/api/v1/billing/adjustments` | Finance Staff | Request concession / discount |
| `GET` | `/api/v1/billing/adjustments` | Authenticated | List adjustments |
| `POST` | `/api/v1/billing/adjustments/{id}/decision` | Executive Admin | Approve/Reject adjustment (Maker-Checker) |
| `POST` | `/api/v1/billing/allocations` | Finance Staff | Allocate verified payment |
| `POST` | `/api/v1/billing/invoices/{id}/status` | Finance Staff | Transition invoice status |
| `GET` | `/api/v1/billing/portal/summary` | Student/Staff | Student fee summary |
| `GET` | `/api/v1/billing/portal/statement/{student_id}` | Student/Staff | Student detailed fee statement |
| `GET` | `/api/v1/billing/clearance/check/{student_id}` | Authenticated | Check financial clearance status |
| `GET` | `/api/v1/billing/dashboard/metrics` | Authenticated | Real-time financial metrics |
| `GET` | `/api/v1/billing/reports/{report_type}` | Finance Staff | Export 18 reports (JSON / CSV) |
