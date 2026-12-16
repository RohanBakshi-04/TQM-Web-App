# KPI Registry, Mathematical Formulations & Threshold Standards

## 1. Registry Architecture

The central metric catalog is governed by table `analytics_kpis`. Each registered KPI possesses:
- **`kpi_code`**: Unique mnemonic identifier (e.g., `KPI-BED-OCC`).
- **`kpi_name`**: Human-readable descriptive title.
- **`category`**: Domain classification (`Student_Admissions`, `Accommodation_Infrastructure`, `Financial_Management`, `Workforce_HR`, `Operations_Maintenance`, `Student_Welfare_Security`, `TQM_Quality`, `Institutional_Compliance`).
- **`formula_definition`**: Mathematical specification and database selection criteria.
- **`data_source`**: Source table or entity.
- **`measurement_unit`**: Unit of measure (`Percentage`, `Count`, `Currency_INR`, `Duration_Hours`, `Duration_Days`, `Score_1_to_5`, `Rate_Per_100`).
- **`target_value`**: Institutional benchmark goal.
- **`warning_threshold`**: Early warning demarcation.
- **`critical_threshold`**: Severe operational breach threshold.
- **`reporting_frequency`**: Computation cadence (`Real_Time`, `Daily`, `Weekly`, `Monthly`).
- **`status`**: Current automated health evaluation (`On_Track`, `Needs_Attention`, `Critical_Breach`).

---

## 2. Standard Operational KPI Catalog (Seeded Baseline)

| KPI Code | Metric Name | Category | Unit | Target | Warning | Critical | Calculation Method |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **KPI-STUD-ENROLL** | Active Student Enrollment | Student_Admissions | Count | 250 | 230 | 200 | `COUNT(id) FROM students WHERE id = 1 OR student_id LIKE '26%HMS%'` |
| **KPI-BED-OCC** | Bed Occupancy Percentage | Accommodation_Infrastructure | Percentage | 85.0% | 75.0% | 65.0% | `(COUNT(occupied_beds) / COUNT(total_beds)) * 100` |
| **KPI-BED-UTIL** | Bed Utilization Efficiency | Accommodation_Infrastructure | Percentage | 90.0% | 80.0% | 70.0% | `(COUNT(occupied_beds) / (COUNT(total_beds) - COUNT(maintenance_beds))) * 100` |
| **KPI-ROOM-AVAIL** | Available Ready Rooms | Accommodation_Infrastructure | Count | 25 | 15 | 5 | `COUNT(DISTINCT r.id) FROM rooms r JOIN beds b ON b.room_id = r.id WHERE b.status = 'Available'` |
| **KPI-FIN-COLLRATE** | Fee Collection Realization | Financial_Management | Percentage | 95.0% | 85.0% | 75.0% | `(SUM(paid_amount) / SUM(total_amount)) * 100 FROM invoices` |
| **KPI-FIN-DUES** | Outstanding Balance Dues | Financial_Management | Currency_INR | 250,000 | 500,000 | 1,000,000 | `SUM(total_amount - paid_amount) FROM invoices WHERE status != 'Paid'` |
| **KPI-HR-ATTEND** | Workforce Attendance Rate | Workforce_HR | Percentage | 95.0% | 90.0% | 80.0% | `(COUNT(present_records) / COUNT(scheduled_shifts)) * 100` |
| **KPI-MAINT-SLA** | Facilities SLA Compliance | Operations_Maintenance | Percentage | 90.0% | 80.0% | 70.0% | `(COUNT(resolved_within_sla) / COUNT(total_requests)) * 100` |
| **KPI-GRIEV-RES** | Resident Grievance Closure | Student_Welfare_Security | Percentage | 90.0% | 80.0% | 65.0% | `(COUNT(resolved_complaints) / COUNT(total_complaints)) * 100` |
| **KPI-TQM-SCORE** | Total Quality Health Score | TQM_Quality | Percentage | 85.0% | 75.0% | 65.0% | Aggregated composite audit score across quality objectives and CAPAs |
| **KPI-COMP-SCORE** | Statutory Compliance Rate | Institutional_Compliance | Percentage | 95.0% | 85.0% | 70.0% | `(COUNT(compliant_reqs) / COUNT(applicable_reqs)) * 100` |
| **KPI-SEC-INC** | Open Security Incidents | Student_Welfare_Security | Count | 0 | 3 | 5 | `COUNT(id) FROM security_incidents WHERE status != 'Closed'` |
| **KPI-HLTH-VISITS** | Monthly Medical Visits | Student_Welfare_Security | Count | 50 | 100 | 150 | `COUNT(id) FROM medical_prescriptions WHERE strftime('%Y-%m', created_at) = strftime('%Y-%m', 'now')` |
| **KPI-SAT-AVG** | Average Student Satisfaction | TQM_Quality | Score_1_to_5 | 4.50 | 4.00 | 3.50 | `AVG(overall_rating) FROM tqm_satisfaction_responses` |

---

## 3. Mathematical Formula Formulations & SQL Implementation

### 3.1 Bed Occupancy Percentage (`KPI-BED-OCC`)
$$\text{Occupancy Rate} = \left( \frac{\sum \text{Occupied Beds}}{\sum \text{Total Beds}} \right) \times 100$$
```sql
SELECT 
    COUNT(id) as total_beds,
    SUM(CASE WHEN status = 'Occupied' THEN 1 ELSE 0 END) as occupied_beds,
    ROUND((SUM(CASE WHEN status = 'Occupied' THEN 1.0 ELSE 0.0 END) / COUNT(id)) * 100, 2) as occupancy_pct
FROM beds;
```
*Current System Value: $\frac{250}{321} \times 100 = 77.88\%$ (Status: Needs_Attention relative to 85.0% target).*

### 3.2 Fee Collection Realization Rate (`KPI-FIN-COLLRATE`)
$$\text{Collection Rate} = \left( \frac{\sum \text{Paid Amount}}{\sum \text{Billed Amount}} \right) \times 100$$
```sql
SELECT 
    SUM(total_amount) as total_invoiced,
    SUM(paid_amount) as total_collected,
    ROUND((SUM(paid_amount) / SUM(total_amount)) * 100, 2) as collection_rate_pct
FROM invoices;
```

### 3.3 Statutory Compliance Score (`KPI-COMP-SCORE`)
$$\text{Compliance Rate} = \left( \frac{\sum \text{Compliant Applicable Requirements}}{\sum \text{Total Applicable Requirements}} \right) \times 100$$
```sql
SELECT 
    COUNT(id) as total_applicable,
    SUM(CASE WHEN current_status = 'Compliant' THEN 1 ELSE 0 END) as compliant_count,
    ROUND((SUM(CASE WHEN current_status = 'Compliant' THEN 1.0 ELSE 0.0 END) / COUNT(id)) * 100, 1) as compliance_pct
FROM compliance_requirements
WHERE applicability_status = 'Applicable';
```
*Current System Value: $\frac{10}{25} \times 100 = 40.0\%$ (Reflects verified state across all 17 regulatory frameworks).*

---

## 4. Status Determination Algorithm

The `ExecutiveAnalyticsService` applies deterministic direction-aware status rules:

1. **For Metrics Where Higher Is Better** (e.g. Occupancy, Collection Rate, SLA Compliance):
   - $\text{Actual} \ge \text{Target} \implies \textbf{On\_Track}$
   - $\text{Warning} \le \text{Actual} < \text{Target} \implies \textbf{Needs\_Attention}$
   - $\text{Actual} < \text{Critical} \implies \textbf{Critical\_Breach}$

2. **For Metrics Where Lower Is Better** (e.g. Dues, Open Security Incidents, Defect Counts):
   - $\text{Actual} \le \text{Target} \implies \textbf{On\_Track}$
   - $\text{Target} < \text{Actual} \le \text{Warning} \implies \textbf{Needs\_Attention}$
   - $\text{Actual} > \text{Critical} \implies \textbf{Critical\_Breach}$
