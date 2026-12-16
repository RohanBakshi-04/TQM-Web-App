# HMS Enterprise Edition v2.4.0 — Statutory Deductions & Compliance Rules
**Document Reference:** `HMS-DOC-P18-005`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. Statutory Compliance Matrix

The HMS Payroll module implements standard Indian statutory labor laws and tax compliances:

| Compliance Code | Description | Governing Authority | Employee Rate | Employer Rate | Threshold / Ceiling |
|---|---|---|---|---|---|
| **EPF** | Employees' Provident Fund | EPFO | 12.0% of Basic Pay | 12.0% of Basic Pay (3.67% EPF + 8.33% EPS) | Standard ₹15,000 ceiling or actual basic |
| **ESIC** | Employees' State Insurance | ESIC | 0.75% of Gross Wages | 3.25% of Gross Wages | Gross salary $\le ₹21,000$ / month |
| **PT** | Professional Tax | State Govt. | Slabs (₹200/mo) | Nil | Applicable if Gross $> ₹15,000$ |
| **TDS** | Tax Deducted at Source | Income Tax Dept. | Slab-based (0%–30%) | Nil | Old & New Tax Regimes |

---

## 2. Employees' Provident Fund (EPF) Rules

- **Universal Account Number (UAN):** Stored in `employee_payroll_profiles.pf_uan_number`.
- **Eligibility Flag:** Controlled by `pf_eligible` boolean on employee profile.
- **Computation Base:** Basic Pay + Dearness Allowance (DA).
- **Calculation Formula:**
  $$\text{PF}_{\text{employee}} = \text{round}\left( \text{Basic Pay} \times 0.12 \right)$$
  $$\text{PF}_{\text{employer}} = \text{round}\left( \text{Basic Pay} \times 0.12 \right)$$
- **Accounting Posting:**
  - Employee deduction credited to Liability Account `2121` (Provident Fund Payable).
  - Employer contribution debited to Expense Account `5140` (Employer Statutory Contributions) and credited to Liability Account `2121`.

---

## 3. Employees' State Insurance (ESIC) Rules

- **ESIC IP Number:** Stored in `employee_payroll_profiles.esi_number`.
- **Wage Ceiling:** ESIC is strictly applicable only if employee's gross monthly earnings $\le ₹21,000$ (2,100,000 paise). Employees earning $> ₹21,000$ are automatically exempt.
- **Rates:**
  - Employee Contribution: $0.75\%$ of Gross Wages.
  - Employer Contribution: $3.25\%$ of Gross Wages.
- **Accounting Posting:**
  - Employee deduction credited to Liability Account `2122` (ESI Payable).
  - Employer contribution debited to Expense Account `5140` and credited to Liability Account `2122`.

---

## 4. Professional Tax (PT) Slabs

State professional tax slabs are applied automatically:
- Gross monthly salary $\le ₹15,000$: ₹0.
- Gross monthly salary $> ₹15,000$: ₹200 (20,000 paise).
- Account credited: Liability Account `2123` (Professional Tax Payable).

---

## 5. Tax Deducted at Source (TDS) & Tax Regimes

- Stored regime in `tds_regime` (`"New"` or `"Old"`).
- Percentage tax slab applied to gross earnings:
  $$\text{TDS} = \text{round}\left( \text{Gross Earnings} \times \frac{\text{tax\_slab\_pct}}{100} \right)$$
- Account credited: Liability Account `2124` (TDS Payable).
