# HMS Room & Bed Management Guide
**Document ID:** HMS-PHASE08-DOC-03  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Room Classification & Attributes

Each room record contains comprehensive operational and physical attributes:
- **Room Number & Unique Code:** e.g., `RM-101`, formatted with building and floor context.
- **Room Type:** `Single`, `Double`, `Triple`, `Quad`, `Dormitory`, `Suite`, `Studio`.
- **Occupancy Type:** `General`, `Deluxe`, `AC`, `Non-AC`, `Scholar`, `VIP`.
- **Accessibility Classification:** `Standard`, `Wheelchair Accessible`, `Ground Floor Priority`, `Hearing Impaired Equipped`.
- **Special Purpose Flags:** `Isolation Ward`, `Guest Room`, `Prefect Suite`, `Standard Resident`.
- **Operational Status:** `Available`, `Occupied`, `Maintenance`, `Reserved`, `Blocked`, `Out of Service`, `Decommissioned`.

---

## 2. Poka-Yoke Capacity Protection
The Room Configuration Engine implements strict validation rules:
- Any administrator or allotment officer attempting to patch room capacity (`PATCH /api/v1/infrastructure/rooms/{room_id}/configure`) cannot set `capacity < active_occupant_count`.
- If a room has 2 active resident allocations, setting capacity to 1 or 0 raises an immediate HTTP 400 rejection with an explicit violation message:
  > *"Poka-Yoke Violation: Cannot reduce room capacity to 1; room currently has 2 active resident(s)."*

---

## 3. Bed Operational Lifecycle & States

Every bed transitions through 8 managed operational states:
1. **Available:** Ready for immediate student allocation.
2. **Occupied:** Assigned to an active student with a valid room allocation.
3. **Reserved:** Held for provisional admissions, guest scholars, or emergency quotas.
4. **Under Maintenance:** Temporarily off-limits for active repairs or sanitization.
5. **Blocked:** Administratively locked (e.g., structural defect, fumigation).
6. **Out of Service:** Long-term decommissioned due to major overhaul.
7. **Temporarily Unavailable:** Short-term isolation or reserved utility hold.
8. **Decommissioned:** Permanently retired bed asset.

Any change to bed status automatically creates an immutable audit event in `facility_operational_status_history`.
