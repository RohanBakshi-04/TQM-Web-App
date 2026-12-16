# HMS Enterprise Edition v2.4.0 — Salary Structures, Pay Grades & Components
**Document Reference:** `HMS-DOC-P18-002`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. Pay Grade Hierarchy & Designations

The HMS payroll system defines 6 institutional pay grades mapped directly to employee designations:

| Pay Grade | Target Designation / Role | Default Base Salary (INR) | Default Base Salary (Paise) | Applicable Category |
|---|---|---|---|---|
| `Executive` | Chief Warden, Estate Officer | ₹85,000 / month | 8,500,000 paise | Permanent / Salaried |
| `Grade_A` | Senior Hostel Warden, Systems Lead | ₹60,000 / month | 6,000,000 paise | Permanent / Salaried |
| `Grade_B` | Assistant Warden, Accounts Officer | ₹45,000 / month | 4,500,000 paise | Permanent / Salaried |
| `Grade_C` | Hostel Supervisor, Clerk, Electrician | ₹32,000 / month | 3,200,000 paise | Permanent / Salaried |
| `Grade_D` | Housekeeping Staff, Security Guard | ₹22,000 / month | 2,200,000 paise | Regular / Operational |
| `Contractual` | Temporary Mess Cooks, Seasonal Attendants | ₹18,000 / month | 1,800,000 paise | Contractual / Fixed Term |

---

## 2. Seeded Default Salary Structures

Migration `048_m43_payroll_salary_processing_compliance` provisions 4 default production salary structures:

```
1. STR-EXEC-L1 (Executive Leadership Structure)
   ├── Base Salary: 8,500,000 paise (₹85,000)
   ├── Dearness Allowance (DA): 15% of Basic
   ├── House Rent Allowance (HRA): 25% of Basic
   ├── Conveyance Allowance: 500,000 paise (₹5,000)
   ├── Medical Allowance: 300,000 paise (₹3,000)
   ├── Special Allowance: 500,000 paise (₹5,000)
   ├── PF Rate (Employee/Employer): 12.0% / 12.0%
   └── ESI Rate (Employee/Employer): 0.0% (Exempt due to salary ceiling)

2. STR-WARDEN-L1 (Hostel Warden Operational Structure)
   ├── Base Salary: 4,500,000 paise (₹45,000)
   ├── Dearness Allowance (DA): 10% of Basic
   ├── House Rent Allowance (HRA): 20% of Basic
   ├── Conveyance Allowance: 200,000 paise (₹2,000)
   ├── Medical Allowance: 150,000 paise (₹1,500)
   ├── Special Allowance: 250,000 paise (₹2,500)
   ├── PF Rate (Employee/Employer): 12.0% / 12.0%
   └── ESI Rate (Employee/Employer): 0.0% (Exempt due to salary ceiling)

3. STR-STAFF-L1 (Hostel Maintenance & Administrative Staff)
   ├── Base Salary: 2,800,000 paise (₹28,000)
   ├── Dearness Allowance (DA): 8% of Basic
   ├── House Rent Allowance (HRA): 15% of Basic
   ├── Conveyance Allowance: 150,000 paise (₹1,500)
   ├── Medical Allowance: 100,000 paise (₹1,000)
   ├── Special Allowance: 150,000 paise (₹1,500)
   ├── PF Rate (Employee/Employer): 12.0% / 12.0%
   └── ESI Rate (Employee/Employer): 0.0% (Exempt due to salary ceiling)

4. STR-SECURITY-L1 (Hostel Security & Housekeeping Tier)
   ├── Base Salary: 1,800,000 paise (₹18,000)
   ├── Dearness Allowance (DA): 5% of Basic
   ├── House Rent Allowance (HRA): 10% of Basic
   ├── Conveyance Allowance: 100,000 paise (₹1,000)
   ├── Medical Allowance: 50,000 paise (₹500)
   ├── Special Allowance: 100,000 paise (₹1,000)
   ├── PF Rate (Employee/Employer): 12.0% / 12.0%
   └── ESI Rate (Employee/Employer): 0.75% / 3.25% (Applicable, Gross <= ₹21,000)
```

---

## 3. Salary Component Classification & Taxability

Components are cataloged into three strict domain categories:

### Earnings
- **Basic Pay (`basic_pay_paise`):** Subject to calendar day attendance proration. Taxable. Basis for PF calculation.
- **Dearness Allowance (`da_paise`):** Percentage of basic pay. Taxable. Included in PF wages.
- **House Rent Allowance (`hra_paise`):** Percentage of basic pay. Taxable (subject to Sec 10(13A) exemption claims).
- **Conveyance Allowance (`conveyance_paise`):** Prorated operational transport reimbursement.
- **Medical Allowance (`medical_paise`):** Prorated medical support reimbursement.
- **Special Allowance (`special_allowance_paise`):** Additional institutional allowance.
- **Overtime Pay (`overtime_pay_paise`):** Computed from approved Prompt 17 overtime hours $\times$ structured multiplier.
- **Arrears Pay (`arrears_pay_paise`):** Retroactive salary hike or missed pay payout.

### Deductions
- **Provident Fund (Employee) (`pf_employee_paise`):** 12% of basic pay. Credited to EPFO.
- **ESI (Employee) (`esi_employee_paise`):** 0.75% of gross wages for employees earning $\le ₹21,000$.
- **Professional Tax (`professional_tax_paise`):** State-specific slab deduction (₹200/month for earnings $> ₹15,000$).
- **Tax Deducted at Source (`tds_tax_paise`):** Monthly income tax deduction per Old/New Tax regime.
- **Advance Recovery (`advance_recovery_paise`):** Scheduled recovery installment from Prompt 15 staff advances.

### Employer Contributions
- **Provident Fund (Employer) (`pf_employer_paise`):** 12% of basic pay (split into EPF and EPS).
- **ESI (Employer) (`esi_employer_paise`):** 3.25% of gross wages for covered employees.
