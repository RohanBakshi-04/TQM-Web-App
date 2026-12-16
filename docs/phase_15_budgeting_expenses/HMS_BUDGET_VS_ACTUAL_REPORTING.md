# Budget vs Actual Reporting & Variance Analysis Guide
## Module 3.8 / Phase 15 — Hostel Management System Enterprise Edition v2.4.0

### 1. Executive Overview
The **Budget vs Actual Report** provides real-time financial transparency across all organizational hierarchies. It aggregates allocated, approved, committed, utilized, and remaining figures, calculating variance percentages and triggering dynamic status alerts.

---

### 2. Variance & Alert Formulations
For each active budget entity:
- **Approved / Revised Ceiling**:
  $$\text{Ceiling} = \text{revised\_paise} \text{ if revised} > 0 \text{ else } \text{approved\_paise}$$
- **Utilization Rate**:
  $$\text{Rate} (\%) = \left( \frac{\text{utilized\_paise}}{\text{Ceiling}} \right) \times 100$$
- **Available Liquidity**:
  $$\text{Remaining} = \max(0, \text{Ceiling} - \text{committed\_paise} - \text{utilized\_paise})$$
- **Automated Status Alert Rules**:
  $$\text{Alert} = \begin{cases}
  \textbf{Overspent} & \text{if Rate} \ge 100.0\% \\
  \textbf{Warning} & \text{if Rate} \ge \text{warning\_threshold\_pct} \text{ (typically } 80.0\% \text{)} \\
  \textbf{Normal} & \text{otherwise}
  \end{cases}$$

---

### 3. API & Export Interfaces
1. **JSON Endpoint**: `GET /api/v1/budget-expenses/reports/budget-vs-actual`
   - Returns structured report object with totals and array of budget items.
2. **CSV Export Endpoint**: `GET /api/v1/budget-expenses/reports/budget-vs-actual/export-csv`
   - Generates RFC 4180-compliant CSV report with converted INR values ($100\text{ paise} = 1.00\text{ INR}$) and grand totals for immediate statutory audit submission.

---

### 4. Sample CSV Structure
```csv
Financial Year,FY 2026-2027

Budget Reference,Budget Name,Category,Cost Centre,Allocated (INR),Approved (INR),Committed (INR),Utilized (INR),Remaining (INR),Utilization %,Status Alert
HMS-BDG-2026-MESS,Annual Mess & Dining Budget,Operational,Central Hostel Dining Hall,5000000.00,5000000.00,10000.00,16500.00,4973500.00,0.33%,Normal
HMS-BDG-2026-UTIL,Hostel Power & Utilities Budget,Operational,Hostel Infrastructure,2500000.00,2500000.00,0.00,0.00,2500000.00,0.00%,Normal
HMS-BDG-2026-MAINT,Hostel Repairs & Upkeep Budget,Infrastructure,Central Campus Admin,1500000.00,1500000.00,0.00,0.00,1500000.00,0.00%,Normal

TOTAL,,,,,9000000.00,9000000.00,10000.00,16500.00,8973500.00,0.18%,
```
