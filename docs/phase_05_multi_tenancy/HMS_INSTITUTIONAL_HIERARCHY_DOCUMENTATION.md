# Institutional Hierarchy Documentation & Tree Engine
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Architectural Structure of the 7-Tier Tree
The physical and organizational structure of the entire enterprise is modeled as a 7-tier hierarchical graph. Each tier represents an operational domain with distinct responsibilities and metrics:

```
[Tier 1: Institution]  e.g. University College of Engineering
       │
       ├── [Tier 2: Campus]  e.g. North Campus
       │         │
       │         └── [Tier 3: Hostel]  e.g. Rabindranath Tagore Boys Hostel
       │                   │
       │                   └── [Tier 4: Building]  e.g. Aryabhata Block
       │                             │
       │                             └── [Tier 5: Floor]  e.g. Floor 1
       │                                       │
       │                                       └── [Tier 6: Room]  e.g. Room 101
       │                                                 │
       │                                                 └── [Tier 7: Bed]  e.g. Bed 101-A
```

---

### 2. Entity Relational Mapping & Schema Linkage

| Tier | Entity Table | Primary Key | Foreign Key to Parent | Key Metadata Attributes |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1** | `institutions` | `id` | None | `name`, `code`, `status`, `institution_type` |
| **Tier 2** | `campuses` | `id` | `institution_id` | `name`, `code`, `capacity`, `location` |
| **Tier 3** | `hostels` | `id` | `campus_id`, `institution_id` | `name`, `code`, `hostel_type`, `curfew_time` |
| **Tier 4** | `buildings` | `id` | `hostel_id`, `campus_id` | `name`, `block_code`, `total_floors` |
| **Tier 5** | `floors` | `id` | `building_id` | `floor_number`, `floor_name`, `warden_id` |
| **Tier 6** | `rooms` | `id` | `floor_id` | `room_number`, `room_type`, `base_price` |
| **Tier 7** | `beds` | `id` | `room_id` | `bed_label`, `status`, `is_active` |

---

### 3. Hierarchical Tree Traversal & Query Engine
The tree engine (`MultiTenantService.get_hierarchy_tree`) executes an optimized multi-tier join to construct the full recursive JSON tree:
- Nodes contain nested `children: List[HierarchyNode]`.
- Nodes aggregate occupancy statistics (`total_beds`, `occupied_beds`, `occupancy_rate`).
- Leaf nodes (Beds) report resident occupancy details (student ID, student name, roll number, allotment certificate hash).

API Endpoint: `GET /api/v1/tenancy/hierarchy?institution_id={id}`  
Returns the full interactive hierarchy for UI navigation trees and capacity analytics.
