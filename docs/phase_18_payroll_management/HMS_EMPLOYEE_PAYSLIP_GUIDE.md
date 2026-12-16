# HMS Enterprise Edition v2.4.0 — Employee Payslip & ESS Guide
**Document Reference:** `HMS-DOC-P18-007`  
**Module:** 4.3 (Workforce & Financial Operations)  
**System Phase:** Prompt 18 of 60

---

## 1. Official Payslip Numbering Scheme

Every employee payslip generated in HMS receives a cryptographically safe, human-readable unique reference:
$$\text{HMS-PSL-} \langle \text{YYYYMM} \rangle - \langle \text{EMPLOYEE\_ID:04d} \rangle$$
*Example:* `HMS-PSL-202611-0001` (Employee ID 1, November 2026).

---

## 2. Number-to-Words Indian Rupee Currency Converter

The system includes a dedicated, zero-dependency Indian currency word converter (`number_to_words_inr`):
- Converts integer paise into words using Indian grouping: Crores, Lakhs, Thousands, Hundreds, Units.
- Includes paise suffix when paise $> 0$.
- Formats final text with "Rupees ... Only".
*Examples:*
- `4500000 paise` $\rightarrow$ `"Rupees Forty-Five Thousand Only"`
- `402700 paise` $\rightarrow$ `"Rupees Four Thousand Twenty-Seven Only"`
- `8500050 paise` $\rightarrow$ `"Rupees Eighty-Five Thousand and Fifty Paise Only"`

---

## 3. Payslip Layout & Line-Item Presentation

Each generated payslip itemizes:

```
========================================================================================
                      HOSTEL MANAGEMENT SYSTEM ENTERPRISE EDITION
                                  OFFICIAL PAYSLIP
========================================================================================
Payslip No: HMS-PSL-202611-0001                 Pay Period: November 2026 (PR-2026-11)
Employee: Dr. Rajesh Sharma (EMP-001)           Designation: Chief Warden
Department: Warden Administration               Bank Account: XXXX-XXXX-0098 (HDFC Bank)
Payable Days: 30.0 / 30                         UAN: 100987654321 | PAN: ABCDE1234F
----------------------------------------------------------------------------------------
EARNINGS (PAISE / INR)                          DEDUCTIONS (PAISE / INR)
----------------------------------------------------------------------------------------
Basic Salary:           ₹22,500.00              Provident Fund (EE):        ₹2,700.00
Dearness Allowance:      ₹2,250.00              ESI Contribution:               ₹0.00
House Rent Allowance:    ₹4,500.00              Professional Tax:             ₹200.00
Conveyance Allowance:    ₹2,000.00              TDS Income Tax:             ₹1,500.00
Medical Allowance:       ₹1,500.00              Advance Recovery:               ₹0.00
Special Allowance:       ₹2,500.00
Overtime Pay:                ₹0.00
Arrears Pay:                 ₹0.00
----------------------------------------------------------------------------------------
GROSS EARNINGS:         ₹35,250.00              TOTAL DEDUCTIONS:           ₹4,400.00
----------------------------------------------------------------------------------------
NET SALARY PAYABLE:     ₹30,850.00 (Thirty Thousand Eight Hundred Fifty Rupees Only)
Payment Status:         Paid (UTR: UTR-HDFC-20261130-998811)
========================================================================================
```

---

## 4. Role-Based Confidentiality & Self-Service Boundary

To protect sensitive employee compensation records:
1. **Self-Service Retrieval:** An authenticated employee can only view their own payslips (`employee_profiles.user_id == current_user_id`).
2. **Administrative Access:** Only users possessing `SuperAdmin`, `Admin`, or `Warden` roles can view payslips of other employees.
3. **Data Masking:** Disbursement bank account numbers are automatically masked (`XXXX-XXXX-XXXX`) to prevent account disclosure during transmission.
4. **Direct Horizontal Traversal Defense:** Unauthorized staff attempting to fetch other staff payslips receive an immediate `403 Forbidden / PermissionError: Access denied`.
