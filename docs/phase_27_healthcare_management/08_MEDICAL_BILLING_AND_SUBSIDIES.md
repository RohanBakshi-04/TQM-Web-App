# Medical Billing, Expenses & Institutional Subsidies Guide

**Milestone:** Module 4.12 — Medical, Healthcare, Pharmacy & Emergency Management (Phase 27)  
**Course Context:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Exact Integer Paise Precision, Zero Floating-Point Drift & Transparent Subsidies  

---

## 1. Healthcare Financial Architecture

The Medical Billing Subsystem manages institutional financial accounting for outpatient visits, pharmacy items, observation admissions, ambulance transport, and medical consumables.

To maintain absolute accounting integrity across institutional audits, all financial amounts are strictly calculated and stored in **integer paise** ($1\text{ INR} = 100\text{ paise}$), completely eliminating floating-point rounding errors.

$$\text{Net Amount (paise)} = \max(0, \text{Gross Amount} - \text{Institutional Subsidy} - \text{Discount})$$

```mermaid
flowchart TD
    A["Healthcare Service Delivered"] --> B["Calculate Gross Amount (Paise)"]
    B --> C{"Institutional Policy"}
    C -->|"Free Primary Care"| D["Subsidy = Gross Amount -> Net = 0 (Free Institutional)"]
    C -->|"Subsidized Care"| E["Apply Percentage / Fixed Subsidy -> Net Amount"]
    C -->|"Chargeable / Consumable"| F["Net = Gross Amount"]
    D --> G["Post to Medical Expenses Ledger"]
    E --> G
    F --> G
    G --> H{"Settlement Status"}
    H -->|"Institutional Absorption"| I["Marked Paid (Institutional)"]
    H -->|"Student Account"| J["Debited from Campus Wallet / Fee Account"]
```

---

## 2. Service Classifications & Billing Categories

### Service Classifications
- `Consultation`: General doctor OPD consultation or specialist review.
- `Pharmacy`: Prescribed medications and sterile wound dressings.
- `Sick_Bay`: Inpatient observation bed per-day charges and nursing care.
- `Ambulance_Transport`: Fuel and paramedic escort charges for hospital dispatch.
- `Diagnostic_Test`: Rapid point-of-care diagnostics (blood glucose, urine dipstick, rapid antigen).
- `Consumables`: Syringes, IV cannulas, infusion sets, bandages, splints.
- `Emergency_Care`: Crash cart stabilization supplies and defibrillator pads.

### Billing Categories
- `Institutional_Free`: Completely subsidized by university student welfare funds; zero out-of-pocket cost to student.
- `Subsidized`: Highly discounted pricing for specialized or high-cost pharmaceuticals.
- `Chargeable`: Standard fee applied for non-standard services or visitor treatments.
- `Covered_By_Insurance`: Claim submitted directly to student group health insurance policy.

---

## 3. Settlement Methods & Audit Integration

- `Paid`: Settlement completed via institutional subsidy, debit, or cash.
- `Pending`: Awaiting fee bill reconciliation or insurance settlement.
- `Waived`: Hardship waiver granted by Dean of Student Welfare or Chief Warden.
- `Student_Account_Debited`: Integrated directly with Module 4.6 (Fee Billing, Invoice Generation & Collection), debiting the student's campus ledger account.
