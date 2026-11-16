# HMS Advanced Room, Bed, Infrastructure & Facility Management Guide
**Document ID:** HMS-PHASE08-DOC-01  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Executive Summary
Phase 08 implements an enterprise-grade Room, Bed, Infrastructure & Facility Management engine for the Hostel Management System (HMS). It unifies the physical operational structure across institutions, campuses, hostels, buildings, floors, rooms, and individual beds with strict relational integrity, Poka-Yoke capacity protection, comprehensive operational status tracking, facility blocking controls, itemized room inventory, and automated condition inspection workflows.

---

## 2. Architectural Overview

```
Institution (Enterprise Root)
  └── Campus (e.g., Main Campus, Tech Campus)
       └── Hostel (e.g., Boys Hostel, Girls Hostel)
            └── Building (e.g., Block A, Block B)
                 └── Floor (e.g., Floor 1, Floor 2)
                      └── Room (e.g., Room 101, Room 102)
                           └── Bed (e.g., Bed 101-A, Bed 101-B)
```

### Core Tenets:
1. **Full Physical Hierarchy Traversal:** Immediate drill-down from enterprise institution to individual bed nodes.
2. **Poka-Yoke Capacity Protection:** Strict refusal to reduce room capacity below the number of currently active occupants.
3. **8-State Bed Operational Lifecycle:** `Available`, `Occupied`, `Reserved`, `Under Maintenance`, `Blocked`, `Out of Service`, `Temporarily Unavailable`, `Decommissioned`.
4. **Facility Blocking & Restoration:** Controlled operational blocking of beds, rooms, and facilities with conflict detection, reason codes, expected completion dates, and full historical auditing.
5. **Itemized Room Amenities Inventory:** Real-time tracking of furniture, electrical assets, fixtures, serial numbers, condition ratings, and responsible departments.
6. **Automated Inspection-to-Maintenance Engine:** Inspections rated `Critical` or `High` automatically spawn assigned, prioritized maintenance tasks in the core maintenance module.
7. **Real-time Capacity & Utilization Analytics:** Real database-driven KPIs calculating exact capacities, occupancy percentages, and facility health distributions.
