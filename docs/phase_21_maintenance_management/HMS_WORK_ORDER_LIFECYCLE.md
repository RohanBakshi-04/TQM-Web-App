# Work Order Lifecycle & Execution Protocol (Module 4.6 - Phase 21)
## Enterprise Hostel Management System (HMS)

---

## 1. State Machine & Transitions

The Work Order is the core transactional execution unit within the Maintenance Management module. Its status machine transitions through strict operational phases:

```mermaid
stateDiagram-v2
    [*] --> Draft: Generation / Creation
    Draft --> Scheduled: Plan or Schedule Assigned
    Scheduled --> Assigned: Technician Assigned
    Draft --> Assigned: Direct Assign
    Assigned --> In_Progress: Technician Starts Work
    In_Progress --> Awaiting_Parts: Inventory Item Depleted
    Awaiting_Parts --> In_Progress: Parts Issued from Store
    In_Progress --> On_Hold: Operational Interruption / Vendor Delay
    On_Hold --> In_Progress: Work Resumed
    In_Progress --> Completed: Work Execution Finished
    Completed --> Verified_Closed: QA / Warden Verifies & Closes
    Completed --> In_Progress: Verification Rejected / Rework
    Draft --> Cancelled: Superceded / Erroneous
    Scheduled --> Cancelled: Cancelled by Admin
    Assigned --> Cancelled: Cancelled by Admin
    Verified_Closed --> [*]
    Cancelled --> [*]
```

### Transition Matrix & Permitted Next States:

| Current Status | Allowed Target States | Trigger Endpoint / Action |
| :--- | :--- | :--- |
| **Draft** | `Scheduled`, `Assigned`, `Cancelled` | Schedule or Assign endpoint |
| **Scheduled** | `Assigned`, `Cancelled` | Assign technician |
| **Assigned** | `In_Progress`, `Cancelled` | `update_status` -> In_Progress |
| **In_Progress** | `Awaiting_Parts`, `On_Hold`, `Completed` | Parts shortage, pause, complete |
| **Awaiting_Parts**| `In_Progress`, `Cancelled` | Issue parts or resume work |
| **On_Hold** | `In_Progress`, `Cancelled` | Resume work |
| **Completed** | `Verified_Closed`, `In_Progress` | Verification & closure or rework |
| **Verified_Closed**| *Terminal* | Immutable record |
| **Cancelled** | *Terminal* | Immutable record |

---

## 2. Technician Assignment & Workload Balancing

Work orders can be assigned either to an internal maintenance team (`maintenance_teams`) or an individual technician (`technician_id`).

### Workload Matrix Verification:
Before assigning work orders, the maintenance coordinator consults the workload distribution matrix:
`GET /api/v1/maintenance/workload-matrix`
- Lists active technician count, assigned work orders, in-progress tasks, and availability status.
- Prevents assigning emergency high-priority tickets to technicians currently engaged in critical infrastructure tasks.

---

## 3. Checklist Execution & Quality Gate

Prior to completion and closure, technician teams execute the pre-linked inspection items:
1. `POST /api/v1/maintenance/work-orders/{id}/inspect`: Records Pass/Fail/NA, measurements, remarks, and photos.
2. **Quality Invariant**:
   - When `verify_and_close_work_order` is invoked, the engine checks:
     ```sql
     SELECT COUNT(*) FROM work_order_inspection_items 
     WHERE work_order_id = ? AND is_critical = 1 AND status = 'Fail'
     ```
   - If any critical item has failed:
     - Rejection: Returns `400 Bad Request` with `Cannot close work order with failed critical checklist items`.
     - Exception Path: Allows closure ONLY if `override_checklist_failures=True` AND `override_reason` is supplied with supervisor authorization.

---

## 4. Spare Parts Integration & Costing

Technicians request and record spare parts using the store inventory integration:
- **Part Reservation**: `POST /api/v1/maintenance/work-orders/{id}/parts/reserve` validates inventory stock and reserves required units.
- **Part Issue**: `POST /api/v1/maintenance/work-orders/{id}/parts/issue` decrements stock from `inventory_items` and logs a `Stock_Out` record in `inventory_transactions`.
- **Part Return**: `POST /api/v1/maintenance/work-orders/{id}/parts/return` increments stock in `inventory_items` and logs a `Stock_In` record in `inventory_transactions`.
- **Cost Accumulation**: Every issued part multiplies `quantity_used * unit_cost_paise` and adds to `work_orders.parts_cost_paise`.

---

## 5. External Vendor Maintenance & Contracts

When internal technical teams lack specialized tools, warranty coverage, or certifications (e.g., Otis elevator maintenance, Cummins generator overhauls):
1. **Purchase Order Linkage**: Work orders link to `purchase_orders.id` (Prompt 19).
2. **Vendor Assignment**: Assigns to approved `suppliers.id` (Prompt 19).
3. **Vendor Report & Cost**: Records vendor service engineer report, invoice number, and `vendor_cost_paise`.
4. **Total Cost Formula**:
   $$\text{Total Cost (paise)} = \text{labor\_cost\_paise} + \text{parts\_cost\_paise} + \text{vendor\_cost\_paise}$$

---

## 6. Fixed Asset Synchronization

When a work order targets an institutional fixed asset (`fixed_assets.id` from Prompt 20):
1. **Initiation**: When work starts (`In_Progress`), `fixed_assets.operational_status` is updated to `'Under_Maintenance'`.
2. **Closure**: When the work order is verified and closed (`Verified_Closed`):
   - `fixed_assets.operational_status` is restored to `'Available'`.
   - `fixed_assets.asset_condition` is updated to `'Good'`.
   - A permanent record is inserted into `asset_maintenance_records`:
     - `asset_id`: Asset ID
     - `maintenance_date`: Completion date
     - `maintenance_type`: Corrective / Preventive / Emergency
     - `cost`: Total cost in INR ($\text{paise} / 100.0$)
     - `performed_by`: Technician / Vendor Name
     - `remarks`: Work order summary and closure comments
