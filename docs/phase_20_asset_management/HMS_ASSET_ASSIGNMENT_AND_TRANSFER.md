# HMS Enterprise Edition — Asset Location Hierarchy, Custody & Controlled Transfers (Phase 20)

## 1. Overview
The asset assignment and transfer subsystem governs the spatial deployment and custody of physical assets across the multi-campus institutional infrastructure.

## 2. Institutional Location Hierarchy
Fixed assets are cataloged along a strict spatial hierarchy:
$$\text{Campus} \longrightarrow \text{Hostel} \longrightarrow \text{Building} \longrightarrow \text{Floor} \longrightarrow \text{Room / Lab / Common Hall}$$
Assets may alternatively be assigned to an operational department (e.g., Mess, Maintenance, Administration) or a specific staff member / custodian.

## 3. Room & Custodian Assignment (`asset_assignments`)
- Assets can be assigned to a room, department, or designated user custodian with an expected return date.
- Upon assignment, the asset's `operational_status` transitions to `Assigned`.
- Every assignment change creates an immutable row in `asset_assignments` recording previous location/custodian, new location/custodian, assignment timestamp, authorizing user, and operational justification.
- When an asset is returned, `return_assigned_asset()` logs the actual return date, inspects physical condition (e.g. `Good`, `Fair`, `Damaged`), sets custody to `NULL`, and restores the asset's `operational_status` to `Available`.

## 4. Controlled Asset Transfer Lifecycle (`asset_transfers`)
Inter-hostel, inter-building, and inter-departmental equipment movements are governed by a multi-step workflow designed to prevent inventory shrinkage and loss during transit:

```
┌─────────────┐       Review       ┌──────────────┐      Approve      ┌────────────┐
│  Requested  │ ─────────────────> │ Under_Review │ ────────────────> │  Approved  │
└─────────────┘                    └──────────────┘                   └─────┬──────┘
                                                                            │ Dispatch
                                                                            ▼
┌─────────────┐     Finalize       ┌──────────────┐      Deliver      ┌────────────┐
│  Completed  │ <───────────────── │   Received   │ <──────────────── │ Dispatched │
└─────────────┘                    └──────────────┘                   └────────────┘
```

1. **Request (`Requested`)**: Initiated by source hostel warden or department head detailing source location, destination, reason, and pre-dispatch condition.
2. **Review & Approval (`Under_Review` $\to$ `Approved`)**: Facilities Manager or Central Estate Officer verifies feasibility and authorizes the movement.
3. **Dispatch (`Dispatched`)**: Asset is physically packed and handed over to logistics. The asset status becomes `Temporarily_Unavailable` (or `In_Transit`).
4. **Receipt Confirmation (`Received` $\to$ `Completed`)**:
   - Destination custodian inspects delivered items, verifies physical tags and condition, and acknowledges receipt.
   - **Crucial System Invariant**: The asset's location attributes (`hostel_id`, `room_id`) and custodian (`assigned_to_user_id`) in `fixed_assets` are **strictly updated only upon receiving confirmation** (`receive_asset_transfer()`). Location is never prematurely mutated during dispatch.
