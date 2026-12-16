# HMS Enterprise Edition v2.4.0 — Payroll & Salary Management Architecture
**Document Reference:** `HMS-DOC-P18-001`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60  
**Security Level:** Enterprise Restricted (Finance & HR Division)

---

## 1. Executive Summary & Purpose

The **Hostel Management System (HMS) Enterprise Edition v2.4.0** Payroll, Salary, Allowance & Statutory Deduction Management Module establishes an institutional-grade, highly automated payroll calculation, statutory compliance, disbursement, and general ledger accounting system.

Designed specifically for multi-campus university hostels and residential educational institutions, this system unifies:
- **Workforce Profile Administration:** Employee pay structures, statutory registration (PF UAN, ESIC IP, PAN, PT), and disbursement bank details.
- **Dynamic Salary Structures:** Tiered pay grades (`Grade_A`, `Grade_B`, `Grade_C`, `Grade_D`, `Contractual`, `Executive`) with integer paise arithmetic ($1\text{ INR} = 100\text{ paise}$).
- **Automated Workforce Ingestion:** Real-time link to Prompt 17 Employee Attendance summaries, shift logs, overtime records, and approved leave.
- **Statutory Deduction Compliance:** Complete automated computation of Indian labor compliances including Employees' Provident Fund (EPF), Employees' State Insurance (ESIC), Professional Tax (PT), and Tax Deducted at Source (TDS).
- **Maker-Checker Governance:** Two-man review protocol ensuring strict administrative verification prior to financial settlement.
- **Employee Self-Service (ESS):** Transparent, confidential payslip publishing with number-to-words currency generation and data masking.
- **Double-Entry General Ledger Posting:** Automated balanced journal creation into Prompt 14 General Ledger and budget utilization tracking into Prompt 15 Institutional Budgets.

---

## 2. Core Domain Architecture & Entity Model

```
+----------------------------------------------------------------------------------------------------+
|                                    HMS ENTERPRISE CORE                                             |
+----------------------------------------------------------------------------------------------------+
                                                |
                   +----------------------------+----------------------------+
                   |                                                         |
         [Prompt 16 HR Master]                                     [Prompt 17 Attendance]
       employee_profiles (93 Staff)                              workforce_payroll_summaries
                   |                                                         |
                   +----------------------------+----------------------------+
                                                |
                                                v
                            +----------------------------------------+
                            |       employee_payroll_profiles        |
                            | - pay_grade, payment_mode              |
                            | - bank_account_number, ifsc            |
                            | - pf_uan_number, esi_number            |
                            | - base_salary_paise, structure_id      |
                            +----------------------------------------+
                                                |
                                                | Links Structure
                                                v
                            +----------------------------------------+
                            |           salary_structures            |
                            | - basic_salary_paise, da_pct, hra_pct  |
                            | - conveyance, medical, special allow.  |
                            | - pf_rate_ee/er, esi_rate_ee/er        |
                            +----------------------------------------+
                                                |
                                                | Monthly Calculation
                                                v
                            +----------------------------------------+
                            |            payroll_periods             |
                            | Draft -> Under_Review -> Approved ->   |
                            | Processed -> Paid -> Closed            |
                            +----------------------------------------+
                                                |
                        +-----------------------+-----------------------+
                        |                                               |
                        v                                               v
            [payroll_run_employees]                           [payroll_approval_records]
       - Gross Earnings, Net Pay                         - Maker / Checker audit log
       - PF, ESI, PT, TDS, Adv. Rec.                     - Timestamped approvals
                        |                                               |
                        +-----------------------+-----------------------+
                                                |
                   +----------------------------+----------------------------+
                   |                                                         |
                   v                                                         v
         [employee_payslips]                                   [payroll_payment_batches]
    - Sequence: HMS-PSL-YYYYMM-XXXX                               - Bank disbursements
    - Number-to-Words INR Converter                               - UTR settlement tracking
    - ESS RBAC Confidentiality                                    - Real-time reconciliation
                   |                                                         |
                   +----------------------------+----------------------------+
                                                |
                                                v
                               +---------------------------------+
                               |    Financial GL & Budget Link   |
                               | - Prompt 14 Journal Entries     |
                               | - Debits == Credits Invariant   |
                               | - Prompt 15 Budget Category 4   |
                               +---------------------------------+
```

---

## 3. Database Normalization & Schema Overview

Phase 18 introduces **14 normalized tables** engineered with foreign key constraints, composite unique indexes, and audit timestamps:

| # | Table Name | Description | Key Foreign Keys |
|---|---|---|---|
| 1 | `salary_structures` | Configurable pay grade rules and component percentages | Self-contained |
| 2 | `salary_components` | Individual earning, deduction, and contribution master definitions | `salary_structure_id` |
| 3 | `employee_payroll_profiles` | Financial and statutory profile per employee | `employee_id` $\rightarrow$ `employee_profiles(id)` |
| 4 | `payroll_periods` | Monthly/periodic payroll execution lifecycle | `financial_year_id`, `journal_entry_id` |
| 5 | `payroll_runs` | Individual execution runs per payroll period | `payroll_period_id` |
| 6 | `payroll_run_employees` | Line-item calculation breakdown per employee | `run_id`, `employee_id`, `payroll_profile_id` |
| 7 | `payroll_approval_records` | Maker-checker review comments and state transitions | `payroll_period_id`, `action_by_user_id` |
| 8 | `employee_payslips` | Official published payslips with word representations | `payroll_run_employee_id`, `payroll_period_id` |
| 9 | `salary_revisions` | Formal salary amendment records with audit trail | `employee_id`, `new_structure_id` |
| 10 | `payroll_arrears` | Retroactive adjustment ledger for prior pay periods | `employee_id`, `payout_period_id` |
| 11 | `payroll_recovery_instructions` | Staff advance installment recoveries from Prompt 15 | `employee_id`, `advance_request_id` |
| 12 | `payroll_payment_batches` | Bank disbursement batch master records | `payroll_period_id`, `bank_account_id` |
| 13 | `payroll_payment_transactions` | Individual employee bank disbursement lines | `batch_id`, `payslip_id`, `employee_id` |
| 14 | `payroll_statutory_filings` | Monthly compliance return headers (EPF ECR, ESIC Monthly) | `payroll_period_id` |

---

## 4. Key Architectural Invariants

1. **Integer Arithmetic Invariant:**  
   Every currency amount is stored as an exact 64-bit signed integer representing paise ($100\text{ paise} = 1.00\text{ INR}$). Floating-point currency representation is completely prohibited in persistent storage.
2. **Double-Entry Accounting Invariant:**  
   $\sum \text{Debits} == \sum \text{Credits} > 0$. Every approved payroll accrual posts an equal debit across expense accounts (`5110`, `5120`, `5130`, `5140`) and credit across liability accounts (`2120`, `2121`, `2122`, `2123`, `2124`, `2125`).
3. **Recovery Cap Invariant:**  
   Voluntary staff deductions (advance recoveries) cannot exceed $\max(0, \text{Gross Earnings} - \text{Statutory Deductions})$. Total deductions are capped at gross earnings, ensuring net payable salary is non-negative.
4. **Confidentiality Invariant:**  
   Individual employee payslips can only be retrieved by the authenticated employee themselves or privileged administrative stakeholders (`SuperAdmin`, `Admin`, `Warden`). Direct horizontal access between employees is rejected.
