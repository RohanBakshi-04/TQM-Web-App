# HMS Infrastructure & Facility Management API Reference
**Document ID:** HMS-PHASE08-DOC-07  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Physical Hierarchy & Exploration

### `GET /api/v1/infrastructure/hierarchy`
- **Description:** Returns the complete physical hierarchy from institution root down through campuses, hostels, buildings, floors, and rooms.
- **Permissions:** `infrastructure:view`, `admin:access`, `warden:access`, `student:access`

---

## 2. Infrastructure Categories

### `GET /api/v1/infrastructure/categories`
- **Description:** Lists all active infrastructure categories (e.g., HVAC, Electrical, Plumbing).

### `POST /api/v1/infrastructure/categories`
- **Description:** Registers a new infrastructure category.
- **Body:** `{"code": "STRUC", "name": "Structural & Masonry", "description": "Building structure"}`

### `PUT /api/v1/infrastructure/categories/{category_id}`
- **Description:** Updates category metadata.

---

## 3. Facility Operational Blocking

### `POST /api/v1/infrastructure/blocks`
- **Description:** Initiates an operational block on a room, bed, or facility.
- **Body:**
  ```json
  {
    "entity_type": "room",
    "entity_id": 10,
    "block_type": "Maintenance",
    "reason": "Deep sanitization and repainting",
    "start_date": "2026-11-16",
    "expected_end_date": "2026-11-20"
  }
  ```
- **Poka-Yoke Validation:** Rejects block if target entity is already actively blocked or has unresolved active conflicts.

### `POST /api/v1/infrastructure/blocks/{block_id}/resolve`
- **Description:** Resolves an active block and restores the entity's operational status.
- **Body:** `{"resolution_notes": "Sanitization completed and inspected."}`

### `GET /api/v1/infrastructure/blocks`
- **Description:** Queries facility blocks with optional filtering by `entity_type`, `entity_id`, and `status`.

---

## 4. Facility Status History

### `GET /api/v1/infrastructure/history`
- **Description:** Fetches chronological operational state transitions for any physical entity.
- **Query Params:** `entity_type`, `entity_id`, `limit`

---

## 5. Infrastructure Inspections

### `POST /api/v1/infrastructure/inspections`
- **Description:** Submits a physical condition audit. If risk or condition is `Critical`/`High`, automatically spawns an assigned maintenance task.
- **Body:**
  ```json
  {
    "entity_type": "room",
    "entity_id": 101,
    "inspection_date": "2026-11-16",
    "condition_rating": "Critical",
    "risk_level": "Critical",
    "cleanliness_score": 2,
    "safety_compliance_score": 1,
    "findings": "Exposed high-voltage conduit.",
    "defects_identified": "Damaged conduit casing.",
    "recommended_action": "Isolate breaker and replace casing."
  }
  ```

### `GET /api/v1/infrastructure/inspections`
- **Description:** Lists all inspection records with filtering by entity and status.

### `GET /api/v1/infrastructure/inspections/{inspection_id}`
- **Description:** Retrieves detailed inspection report including linked maintenance task.

### `PUT /api/v1/infrastructure/inspections/{inspection_id}`
- **Description:** Updates inspection status (e.g., mark as `Follow_Up_Required`).

---

## 6. Room Amenities Inventory

### `GET /api/v1/infrastructure/rooms/{room_id}/amenities`
- **Description:** Retrieves itemized inventory of assets and furniture assigned to a room.

### `POST /api/v1/infrastructure/rooms/{room_id}/amenities`
- **Description:** Adds a tracked asset to a room.

### `PUT /api/v1/infrastructure/amenities/{amenity_id}`
- **Description:** Updates amenity condition or maintenance status.

### `DELETE /api/v1/infrastructure/amenities/{amenity_id}`
- **Description:** Deactivates or removes an asset item from room inventory.

---

## 7. Room & Bed Advanced Configuration

### `PATCH /api/v1/infrastructure/rooms/{room_id}/configure`
- **Description:** Reconfigures room capacity, accessibility, and operational status.
- **Poka-Yoke Guard:** Enforces `capacity >= active_occupant_count`.

### `PATCH /api/v1/infrastructure/beds/{bed_id}/configure`
- **Description:** Reconfigures bed status across all 8 operational states. Automatically creates status history.

---

## 8. Analytics & Standard Reports

### `GET /api/v1/infrastructure/analytics/overview`
- **Description:** Delivers full database-driven capacity, occupancy, and condition KPIs.

### `GET /api/v1/infrastructure/reports/{report_type}`
- **Description:** Exports one of 14 standard reports in JSON or CSV format.
- **Supported Report Types:**
  - `institutional_inventory`
  - `campus_infrastructure`
  - `hostel_capacity`
  - `building_floor`
  - `room_master`
  - `bed_inventory`
  - `occupancy_availability`
  - `room_utilization`
  - `hostel_utilization`
  - `blocked_unavailable`
  - `infrastructure_condition`
  - `inspection_history`
  - `room_amenities`
  - `capacity_discrepancy`
