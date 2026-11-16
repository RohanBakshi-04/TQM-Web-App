# HMS Infrastructure Capacity & Utilization Analytics Engine
**Document ID:** HMS-PHASE08-DOC-04  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Analytics Architecture

The Capacity & Utilization Analytics Engine computes real-time metrics directly from relational database tables without cached stale states or hardcoded figures.

### Core Metrics Formulae:
- **Total Room Capacity:** $\sum \text{rooms.capacity}$
- **Total Physical Beds:** $\text{COUNT}(\text{beds.id})$
- **Occupied Beds:** $\text{COUNT}(\text{beds}) \text{ WHERE status} = \text{'Occupied'}$
- **Available Beds:** $\text{COUNT}(\text{beds}) \text{ WHERE status} = \text{'Available'}$
- **Under Maintenance Beds:** $\text{COUNT}(\text{beds}) \text{ WHERE status} = \text{'Under Maintenance'}$
- **Blocked / Out of Service Beds:** $\text{COUNT}(\text{beds}) \text{ WHERE status IN ('Blocked', 'Out of Service', 'Temporarily Unavailable')}$
- **Occupancy Rate (%):** $\frac{\text{Occupied Beds}}{\text{Total Beds}} \times 100$
- **Capacity Utilization (%):** $\frac{\text{Occupied Beds}}{\text{Total Room Capacity}} \times 100$

---

## 2. Institutional Baseline Verification

- **Total Rooms:** 166
- **Total Beds:** 321
- **Occupied Beds (Baseline Cohort):** 250
- **Available Beds:** 71
- **Occupancy Rate:** ~77.88%
- **Utilization Rate:** ~77.88%

---

## 3. Discrepancy & Health Breakdown

The analytics endpoint (`GET /api/v1/infrastructure/analytics/overview`) delivers structured breakdowns across:
1. **Hostel Breakdown:** Capacity, occupied beds, available beds, occupancy rate per hostel.
2. **Campus Breakdown:** Aggregate campus metrics and distribution.
3. **Condition Distribution:** Real-time count of rooms in `Excellent`, `Good`, `Fair`, `Poor`, `Critical`, or `Not Inspected` states.
4. **Operational Status Distribution:** Breakdown of all 8 bed operational statuses.
