# HMS Enterprise Edition v2.4.0 — Payroll Calculation Mathematical Rules
**Document Reference:** `HMS-DOC-P18-003`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. Calendar Day Proration & Loss of Pay (LOP)

For any given payroll period (start date $D_s$, end date $D_e$), total calendar days $N$ is:
$$N = (D_e - D_s) + 1$$

From the workforce attendance summary (Prompt 17), payable days $P \le N$ is evaluated:
$$P = \text{Present Days} + \text{Half Days} \times 0.5 + \text{Paid Leave Days} + \text{Weekly Offs} + \text{Holidays}$$

Unpaid leave (loss of pay) days $U$:
$$U = \max(0, N - P)$$

### Prorated Basic Salary Formula
$$\text{Basic Pay (Paise)} = \text{round}\left( \text{Base Salary} \times \frac{P}{N} \right)$$

If an employee has zero payable days ($P = 0$), basic pay is 0 paise.

---

## 2. Earnings Calculations

### Allowances
1. **Dearness Allowance (DA):**
   $$\text{DA} = \text{round}\left( \text{Basic Pay} \times \frac{\text{DA\_PCT}}{100} \right)$$
2. **House Rent Allowance (HRA):**
   $$\text{HRA} = \text{round}\left( \text{Basic Pay} \times \frac{\text{HRA\_PCT}}{100} \right)$$
3. **Fixed Allowances (Conveyance, Medical, Special):**
   $$\text{Allowance} = \text{round}\left( \text{Structure Fixed Allowance} \times \frac{P}{N} \right)$$

### Overtime Pay
From Prompt 17 approved overtime records, overtime hours $H_{ot}$ is derived.
Hourly standard rate $R_{hr}$:
$$R_{hr} = \frac{\text{Base Salary}}{30 \times 8} \times \text{Multiplier}$$
$$\text{Overtime Pay} = \text{round}\left( H_{ot} \times R_{hr} \right)$$

### Gross Earnings Formula
$$\text{Gross Earnings} = \text{Basic Pay} + \text{DA} + \text{HRA} + \text{Conveyance} + \text{Medical} + \text{Special} + \text{Overtime Pay} + \text{Arrears}$$

---

## 3. Statutory & Voluntary Deductions

### 1. Employees' Provident Fund (EPF)
Applicable if `pf_eligible == True`:
$$\text{PF (Employee)} = \text{round}\left( \text{Basic Pay} \times \frac{\text{PF\_RATE\_EE}}{100} \right)$$
$$\text{PF (Employer)} = \text{round}\left( \text{Basic Pay} \times \frac{\text{PF\_RATE\_ER}}{100} \right)$$

### 2. Employees' State Insurance (ESIC)
Applicable if `esi_eligible == True` and $\text{Gross Earnings} \le 2,100,000\text{ paise}$ (₹21,000):
$$\text{ESI (Employee)} = \text{round}\left( \text{Gross Earnings} \times \frac{\text{ESI\_RATE\_EE}}{100} \right)$$
$$\text{ESI (Employer)} = \text{round}\left( \text{Gross Earnings} \times \frac{\text{ESI\_RATE\_ER}}{100} \right)$$

### 3. Professional Tax (PT)
Applicable if `pt_eligible == True`:
- If $\text{Gross Earnings} > 1,500,000\text{ paise}$ (₹15,000): $\text{PT} = 20,000\text{ paise}$ (₹200)
- Otherwise: $\text{PT} = 0\text{ paise}$

### 4. Tax Deducted at Source (TDS)
$$\text{TDS} = \text{round}\left( \text{Gross Earnings} \times \frac{\text{Tax Slab Pct}}{100} \right)$$

### 5. Staff Advance Recovery Cap
$$\text{Statutory Deductions} = \text{PF}_{ee} + \text{ESI}_{ee} + \text{PT} + \text{TDS}$$
$$\text{Available for Recovery} = \max(0, \text{Gross Earnings} - \text{Statutory Deductions})$$
$$\text{Advance Recovery} = \min(\text{Scheduled Installment}, \text{Remaining Balance}, \text{Available for Recovery})$$

### Net Salary Calculation
$$\text{Total Deductions} = \min(\text{Gross Earnings}, \text{Statutory Deductions} + \text{Advance Recovery})$$
$$\text{Net Salary Payable} = \text{Gross Earnings} - \text{Total Deductions}$$

This guarantees $\text{Net Salary} \ge 0$ under all operational scenarios.
