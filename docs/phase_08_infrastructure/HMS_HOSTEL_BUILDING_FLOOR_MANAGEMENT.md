# HMS Hostel, Building & Floor Infrastructure Guide
**Document ID:** HMS-PHASE08-DOC-02  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Hierarchy Modeling

The physical estate is organized into a strict hierarchical tree:
- **Campus:** Geographical or organizational campus division containing hostels and centralized facilities.
- **Hostel:** Operational residential facility, configured with gender constraints (e.g., Male, Female, Co-ed), warden assignments, and curfew policies.
- **Building:** Structural block within a hostel facility, defining physical entrances, utility risers, and structural boundaries.
- **Floor:** Horizontal level within a building block, housing residential rooms, common areas, washroom clusters, and emergency exits.

---

## 2. Capacity Aggregation Rules

1. **Floor Capacity:** $\sum \text{Capacity}(\text{Rooms on Floor})$
2. **Building Capacity:** $\sum \text{Capacity}(\text{Floors in Building})$
3. **Hostel Capacity:** $\sum \text{Capacity}(\text{Buildings in Hostel})$
4. **Campus Capacity:** $\sum \text{Capacity}(\text{Hostels in Campus})$

All metrics are dynamically aggregated from database records with no hardcoded assumptions, ensuring real-time consistency during structural reconfiguration or room additions.

---

## 3. Operational Supervision & Roles
- **Warden:** Superintends assigned hostel facilities, monitors occupancy rates, initiates periodic infrastructure audits, and reviews floor condition summaries.
- **Allotment Officer:** Analyzes available capacities across buildings and floors to optimize cohort distribution and student allocations.
- **Estate/Facility Manager:** Manages structural repairs, building-wide service shut-offs, and scheduled floor renovations.
