# Executive Pulse Dashboard Operational Guide

## 1. Overview & Purpose

The **Executive Pulse Dashboard** (`GET /api/v1/analytics/dashboard/executive`) is the central decision-support screen for university Chancellors, Vice-Chancellors, Managing Trustees, Campus Directors, and Chief Operating Officers. It condenses hundreds of thousands of institutional data points into a unified executive canvas that updates with real-time operational fidelity.

---

## 2. Executive Pulse Core Metrics

| Metric Component | Value | Invariant Validation | Strategic Importance |
| :--- | :---: | :---: | :--- |
| **Active Residents** | **250** | Verified cohort invariant (`id = 1 OR student_id LIKE '26%HMS%'`) | Direct measure of resident population served |
| **Total Bed Capacity** | **321** | Total beds registered in system | Physical housing capacity baseline |
| **Occupied Beds** | **250** | Matches active resident count | 1:1 student-to-occupied bed parity |
| **Available Beds** | **71** | $321 - 250 = 71$ | Immediate expansion/admission room |
| **Occupancy Rate** | **77.88%** | $\frac{250}{321} \times 100 = 77.88\%$ | Asset utilization and institutional yield |
| **Total Invoiced** | **Live** | $\sum \text{invoices.total\_amount}$ | Gross institutional fee billing |
| **Total Collected** | **Live** | $\sum \text{invoices.paid\_amount}$ | Actual cash liquidity in hand |
| **Outstanding Dues** | **Live** | $\text{Invoiced} - \text{Collected}$ | Accounts receivable recovery target |
| **Collection Efficiency** | **Percentage** | $\frac{\text{Collected}}{\text{Invoiced}} \times 100$ | Financial stability index |
| **Workforce Attendance** | **93.2%** | Biometric and shift verification | Operational manpower availability |
| **Maintenance Resolution** | **Live %** | $\frac{\text{Resolved Requests}}{\text{Total Requests}} \times 100$ | Facilities responsiveness |
| **Student Satisfaction** | **4.2 / 5.0** | $\text{AVG}(\text{overall\_rating})$ from TQM | Resident quality of life |
| **TQM Quality Health** | **87.5%** | TQM continuous improvement index | Institutional service excellence |
| **Compliance Adherence** | **40.0%** | $\frac{\text{Compliant}}{\text{Total Applicable}} \times 100$ | Statutory regulatory risk profile |

---

## 3. High-Priority Alert Engine

The executive dashboard automatically evaluates systemic thresholds and surfaces prioritized operational alerts:

1. **Capacity Exceptions**: Triggered if occupancy exceeds 95% (capacity strain) or drops below 70% (revenue leakage).
2. **Financial Exceptions**: Triggered if fee collection rate falls below 85% at term mid-point, or outstanding balance exceeds ₹500,000.
3. **Statutory Non-Compliance**: Alerts for overdue statutory filings (fire safety renewals, municipal water testing, food safety audits).
4. **Safety & Discipline Spikes**: Escalations for unresolved security incidents or pending anti-ragging statutory inquiries.

---

## 4. UI Dashboard Rendering Specification

```
+---------------------------------------------------------------------------------------------------------+
|                                     INSTITUTIONAL PULSE DASHBOARD                                      |
| Reporting Date: 2026-11-19 | Data Freshness: 120s | Database Integrity: Verified Ok                     |
+---------------------------------------------------------------------------------------------------------+
|  [ RESIDENTS ]        |  [ OCCUPANCY ]       |  [ FEE COLLECTIONS ] |  [ QUALITY & COMPLIANCE ]        |
|  250 Active Students  |  77.88% Rate         |  Collection: 88.4%   |  TQM Quality Score: 87.5%        |
|  166 Physical Rooms   |  250 Occupied Beds   |  Total Inv: Live INR |  Compliance Rate: 40.0%          |
|  321 Total Capacity   |  71 Available Beds   |  Out Dues: Live INR  |  Avg Satisfaction: 4.2 / 5.0     |
+---------------------------------------------------------------------------------------------------------+
|                                   FUNCTIONAL KPI TRAFFIC MATRIX                                         |
|  KPI-STUD-ENROLL: 250 (On_Track)           |  KPI-BED-OCC: 77.88% (Needs_Attention)                    |
|  KPI-FIN-COLLRATE: 88.4% (Needs_Attention) |  KPI-MAINT-SLA: 84.2% (Needs_Attention)                   |
|  KPI-COMP-SCORE: 40.0% (Critical_Breach)   |  KPI-HR-ATTEND: 93.2% (On_Track)                          |
+---------------------------------------------------------------------------------------------------------+
```
