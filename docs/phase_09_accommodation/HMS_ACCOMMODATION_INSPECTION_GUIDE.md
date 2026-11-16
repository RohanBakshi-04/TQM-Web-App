# HMS Enterprise Edition — Accommodation Physical Check-In & Inspection Guide
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Scope:** Check-In Verification, Asset Inventories & Key Custody

---

## 1. Physical Check-In Verification Architecture
Physical check-in closes the operational gap between administrative room allocation and physical arrival on campus. While an allocation reserves the resident's right to occupy, physical check-in confirms bodily presence, receipt of physical assets, and key handover.

### Protocol Steps
1. **Identity & Allocation Verification:** The hostel warden or assistant warden looks up the student's active allocation `HMS-ALC-XXXXXX`.
2. **Room Condition Check:** Physical verification that room and bed fixtures meet safety, clean, and functioning standards.
3. **Asset Inventory Handover:** Delivery of bed frame, mattress, study desk, chair, wardrobe locker, and room key.
4. **Digital Check-In Confirmation:** Recording physical arrival in `checkin_confirmations` via `POST /api/v1/accommodation/checkin`.

---

## 2. Standard Inspection Checkpoints
During check-in and periodic hostel inspections, the following standard checklist is enforced:

| Checkpoint Category | Items Inspected | Tolerance / Standard |
| :--- | :--- | :--- |
| **Electrical** | Ceiling fan, study tube light, plug points | Zero sparking, functional switches |
| **Furniture** | Study table, chair, cot, wooden wardrobe | No structural cracks, functional hinges |
| **Civil & Plumbing** | Windows, latch, door lock, washroom tap | Smooth latching, zero water leaks |
| **Safety & Security** | Smoke detector, emergency exit access | Unobstructed exit, operational sensor |
| **Cleanliness** | Deep cleaned floor, sanitised mattress | Hygienic condition confirmed |

---

## 3. Discrepancy & Overstay Management
If an allocation expires (`end_date < CURRENT_DATE`) without a recorded departure or extension:
- System flags the resident in the `overstay_discrepancy` report.
- Automated notification is dispatched to hostel security and chief warden.
- Physical checkout confirmation with key return resolves the flag.
