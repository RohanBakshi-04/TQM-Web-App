# HMS Enterprise Edition v2.4.0 — General Ledger & Budget Integration
**Document Reference:** `HMS-DOC-P18-008`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. General Ledger Account Mapping (Prompt 14 Integration)

Migration `048_m43_payroll_salary_processing_compliance` introduces 10 dedicated accounts into the Chart of Accounts (`chart_of_accounts`):

```
EXPENSES (5000 Series)
├── 5110: Basic Salaries & Wages Expense (Category: Operating Expense)
├── 5120: Staff Allowances Expense (DA, HRA, Conveyance, Medical, Special)
├── 5130: Overtime & Duty Incentive Expense
└── 5140: Employer Statutory Contributions Expense (PF & ESI)

LIABILITIES (2000 Series)
├── 2120: Net Salaries Payable
├── 2121: Provident Fund (PF) Payable (Employee + Employer)
├── 2122: Employee State Insurance (ESI) Payable (Employee + Employer)
├── 2123: Professional Tax Payable
├── 2124: TDS Payable
└── 2125: Salary Advance Recovery Clearing
```

---

## 2. Double-Entry Invariant & Balanced Journal Posting

Every approved payroll cycle generates a balanced `General_Journal` entry via `AccountingService.create_journal_entry(payload, auto_post=True)`:

$$\sum \text{Debits} == \sum \text{Credits} > 0$$

### Journal Voucher Structure

| Account Code | Account Title | Type | Entry Nature | Calculation Source |
|---|---|---|---|---|
| `5110` | Basic Salaries & Wages Expense | Expense | **Debit** | $\sum \text{basic\_pay\_paise}$ |
| `5120` | Staff Allowances Expense | Expense | **Debit** | $\sum (\text{da} + \text{hra} + \text{conv} + \text{med} + \text{spec})$ |
| `5130` | Overtime & Duty Incentive Expense | Expense | **Debit** | $\sum (\text{overtime} + \text{arrears})$ |
| `5140` | Employer Statutory Contributions | Expense | **Debit** | $\sum (\text{pf\_er} + \text{esi\_er})$ |
| `2120` | Net Salaries Payable | Liability | **Credit** | $\sum \text{net\_salary\_paise}$ |
| `2121` | Provident Fund Payable | Liability | **Credit** | $\sum (\text{pf\_ee} + \text{pf\_er})$ |
| `2122` | ESI Payable | Liability | **Credit** | $\sum (\text{esi\_ee} + \text{esi\_er})$ |
| `2123` | Professional Tax Payable | Liability | **Credit** | $\sum \text{pt\_paise}$ |
| `2124` | TDS Payable | Liability | **Credit** | $\sum \text{tds\_tax\_paise}$ |
| `2125` | Advance Recovery Clearing | Liability | **Credit** | $\sum \text{adv\_rec\_paise}$ |

### Mathematical Proof of Balance
$$\text{Debits} = \text{Gross Earnings} + (\text{PF}_{\text{er}} + \text{ESI}_{\text{er}})$$
$$\text{Credits} = \text{Net Salaries} + (\text{PF}_{\text{ee}} + \text{ESI}_{\text{ee}} + \text{PT} + \text{TDS} + \text{Adv. Rec.}) + (\text{PF}_{\text{er}} + \text{ESI}_{\text{er}})$$
$$\text{Since } \text{Gross Earnings} = \text{Net Salaries} + \text{Total Deductions}, \quad \text{Total Debits} \equiv \text{Total Credits} \quad \blacksquare$$

---

## 3. Idempotency Protection

To protect financial records against duplicate ledger creation:
- Each period stores its assigned `journal_entry_id` in `payroll_periods.journal_entry_id`.
- If `post_payroll_journal_entry()` is invoked multiple times for the same period, subsequent calls return status `Already_Posted` alongside the existing journal entry ID, without creating duplicate lines.

---

## 4. Institutional Budget Utilization (Prompt 15 Integration)

Institutional budgets in Prompt 15 monitor institutional expenditures against approved allocations.
- Budget Category ID: `4` (`HR-STAFF`, "Staff Salaries & Operations").
- Automatic Utilization: Calling `PayrollService.update_payroll_budget_utilization(period_id)` increments `utilized_paise` by:
  $$\text{Total Cost} = \text{Gross Earnings} + \text{Employer Contributions}$$
- Alerts: Automatically triggers warning threshold alerts if `utilized_paise / allocated_paise > warning_threshold_pct` (85%).
