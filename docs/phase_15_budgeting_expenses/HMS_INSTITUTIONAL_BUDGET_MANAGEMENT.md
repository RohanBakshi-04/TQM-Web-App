# Institutional Budget Management Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Architectural Overview
The **Institutional Budget Management Module** establishes a centralized, auditable financial planning framework across multiple institutional levels:
- **Institution Level**: University or Trust central operational and capital allocations.
- **Campus Level**: North/South/East/Central campus distributed allocations.
- **Hostel Level**: Individual residence halls (Boys/Girls wings, mess, housekeeping, maintenance).
- **Department Level**: Facilities, Security, Catering, Student Welfare.
- **Cost Centre Level**: Granular cost-bearing units (e.g. `CC-MESS-01`, `CC-MAINT-01`, `CC-ADMIN-01`).

All financial figures are strictly calculated and stored as **integer paise** ($1\text{ INR} = 100\text{ paise}$) to eliminate IEEE 754 floating-point rounding inaccuracies.

---

### 2. Multi-Level Budget Model
Each institutional budget entity tracks:
- `budget_reference`: Unique system-generated identifier (`HMS-BDG-YYYY-XXXXXX`).
- `financial_year_id`: Foreign key reference to active accounting financial year.
- `budget_category_id`: Foreign key to `budget_categories` (`Operational`, `Capital_Expenditure`, `Human_Resources`, `Student_Welfare`, `Infrastructure`, `Contingency`).
- `cost_centre_id`: Foreign key to `cost_centres`.
- `period_type`: `Annual`, `Quarterly`, `Monthly`, or `Custom`.
- `allocated_paise`: Initial allocated funding proposed by cost centre owner.
- `approved_paise`: Final authorized amount after Maker-Checker review.
- `revised_paise`: Dynamic ceiling modified via approved reallocations and budget amendments.
- `committed_paise`: Encumbered funds locked for approved purchase orders, work orders, and contracts.
- `utilized_paise`: Liquidated funds posted to General Ledger via approved expense vouchers, vendor payments, and reimbursement disbursements.
- `remaining_paise`: Dynamic available spending capacity calculated as:
  $$\text{Remaining} = \max(0, \text{Revised} - \text{Committed} - \text{Utilized})$$
- `warning_threshold_pct`: Configurable utilization warning alert threshold (default 80.0%).
- `status`: Lifecycle stage (`Draft`, `Submitted`, `Under_Review`, `Approved`, `Active`, `Closed`, `Rejected`).

---

### 3. Cost Centre Architecture
Cost centres represent dedicated organizational units with clear accountability:
| Code | Cost Centre Name | Department | Primary GL Account |
| :--- | :--- | :--- | :--- |
| `CC-MESS-01` | Central Hostel Dining Hall & Kitchen | Catering / Mess Operations | `5010` Mess Food & Provisions |
| `CC-MAINT-01` | Hostel Infrastructure Maintenance Unit | Facilities & Engineering | `5030` Repairs & Maintenance |
| `CC-ADMIN-01` | Central Campus Administration | Administration & Operations | `5020` Utilities / `5070` Housekeeping |

---

### 4. Integration with Prompt 14 General Ledger
Budget utilization is not a detached operational counter; every approved expenditure, vendor invoice, advance settlement, and employee reimbursement triggers automated balanced double-entry vouchers via `AccountingService.create_journal_entry` with `auto_post=True`.
Commitments prevent over-allocation prior to PO liquidation, ensuring 100% financial discipline.
