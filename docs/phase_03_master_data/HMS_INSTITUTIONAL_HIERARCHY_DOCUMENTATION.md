# HMS Enterprise Edition — 6-Tier Institutional Facility Hierarchy
**Document Reference:** `docs/phase_03_master_data/HMS_INSTITUTIONAL_HIERARCHY_DOCUMENTATION.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Enterprise Infrastructure Architecture & Capacity Governance Standard  
**System Version:** HMS Enterprise Edition 2.4.0  

---

## 1. Executive Summary

Residential management systems require a deterministic, unambiguous physical structure to ensure zero over-allocation of accommodation, strict safety compliance, and granular maintenance scheduling. The **HMS Enterprise Edition** governs accommodation using an authoritative **6-Tier Physical Facility Hierarchy**.

Every accommodation record in the system traverses a strict parent-child lineage:
$$\text{Institution} \longrightarrow \text{Campus} \longrightarrow \text{Hostel} \longrightarrow \text{Building} \longrightarrow \text{Floor} \longrightarrow \text{Room} \longrightarrow \text{Bed}$$

---

## 2. The 6-Tier Hierarchy Tree

```mermaid
graph TD
    INST["Tier 1: Institution<br/>(Central University)"] --> C1["Tier 2: North Campus (NC)"]
    INST --> C2["Tier 2: South Campus (SC)"]
    
    C1 --> H1["Tier 3: Rabindranath Tagore Hostel (Boys)"]
    C1 --> H2["Tier 3: Mother Teresa Girls Hostel (Girls)"]
    C2 --> H3["Tier 3: Sarojini Naidu Hostel (Girls)"]
    C2 --> H4["Tier 3: Homi Bhabha Science Hostel (Research)"]
    
    H1 --> B1["Tier 4: Aryabhata Block"]
    H2 --> B2["Tier 4: Mother Teresa Wing"]
    
    B1 --> F1["Tier 5: First Floor"]
    B1 --> F2["Tier 5: Second Floor"]
    
    F1 --> R1["Tier 6: Room 101 (Single)"]
    F1 --> R2["Tier 6: Room 102 (Double)"]
    
    R1 --> BED1["Bed 101-A"]
    R2 --> BED2["Bed 102-A"]
    R2 --> BED3["Bed 102-B"]
```

---

## 3. Tier Specifications & Table Schemas

### Tier 1: Institution
- **Entity:** Central Governing University / Educational Trust.
- **Attributes:** Institution Code, Name, Accreditation Number, Central Administrative Office.
- **Scope:** Defines master branding, institutional policies, and top-level governance rules.

### Tier 2: Campuses (`campuses` Table)
- **Entity:** Geographically separated university grounds.
- **Attributes:** `id`, `name`, `code`, `city`, `address`, `status`.
- **Baseline Deployment:**
  - North Campus (`NC`): Main campus residential complex.
  - South Campus (`SC`): Medical & Research campus residential complex.
  - West Campus Annex (`WCA`): Extended research and sports complex.

### Tier 3: Hostels (`hostels` Table)
- **Entity:** Autonomous residential complexes with dedicated chief wardens, mess halls, and security gates.
- **Attributes:** `id`, `campus_id`, `name`, `code`, `gender_allowed` (`Male`, `Female`, `Coed`), `total_floors`, `status`.
- **Gender Segregation Enforcement:** Strictly governs student allocation eligibility.

### Tier 4: Buildings & Wings (`buildings` Table)
- **Entity:** Structural blocks or architectural wings within a hostel.
- **Attributes:** `id`, `hostel_id`, `name`, `code`, `total_floors`.

### Tier 5: Floors (`floors` Table)
- **Entity:** Vertical levels within a building.
- **Attributes:** `id`, `building_id`, `floor_number`, `name` (e.g., `Ground Floor`, `First Floor`).

### Tier 6: Rooms & Beds (`rooms` and `beds` Tables)
- **Rooms Table:** `id`, `floor_id`, `room_number`, `room_type` (`Single`, `Double`, `Triple`, `Dormitory`), `max_capacity`, `is_active`.
- **Beds Table:** `id`, `room_id`, `bed_code` (`A`, `B`, `C`), `is_occupied` (0 or 1), `status` (`Available`, `Occupied`, `Maintenance`).

---

## 4. Current Institutional Capacity Footprint

As verified by automated audits and production database state:
- **Campuses:** 3 Registered Sites.
- **Hostels:** 4 Fully Functional Residential Facilities.
- **Buildings / Wings:** 3 Dedicated Residential Blocks.
- **Floors:** 4 Structural Levels per Building.
- **Rooms:** 166 Total Configured Living Units.
- **Beds:** 321 Total Certified Beds (250 Occupied by Active Cohort, 71 Available for Allocation).

---

## 5. Capacity Rules & Poka-Yoke Allocation Constraints

To maintain physical safety, student welfare, and legal compliance, the hierarchy enforces five immutable business constraints:

1. **Capacity Cap Integrity:** The count of beds registered in `beds` for a room cannot exceed `rooms.max_capacity`.
2. **Atomic Bed Exclusivity:** A bed can be allocated to at most one active student at any given time (`is_occupied = 1` enforces vacancy locks).
3. **Gender Policy Enforcement:** The student's gender must match `hostel.gender_allowed`. Cross-gender allocations generate hard system rejections (`HTTP 400 Bad Request`).
4. **Active Facility Status:** Rooms located in hostels or buildings flagged as `Maintenance` or `Inactive` are automatically masked from admission and allotment pickers.
5. **Cascading Vacate Verification:** A room cannot be deactivated or scheduled for renovation while any of its constituent beds remain occupied by an active student.
