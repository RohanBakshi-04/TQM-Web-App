# Vehicle Fleet & Fixed Asset Lifecycle Management Guide
## Standard Operating Procedures for Institutional Fleet Operations (Module 4.10)

---

### 1. Fleet Registry & Asset Integration

Every institutional vehicle (buses, shuttles, ambulances, maintenance vans, administrative cars) represents a high-value capitalized institutional asset. Under the Phase 25 architecture:
1. **Asset Tagging**: Vehicles automatically map to a Prompt 20 fixed asset (`fixed_assets`). If an `asset_id` is not supplied during registration, an asset tag (`AST-VEH-XXXXXX`) is generated and registered under `classification = 'Vehicle'` with category `AST-VEHI` (`category_id = 10`).
2. **Operational Statuses**:
   - `Available`: Certified fit, fueled, and parked at the institutional depot ready for dispatch.
   - `Assigned`: Designated to a specific scheduled route or recurring duty.
   - `On_Trip`: Currently in transit with passengers or cargo.
   - `Under_Maintenance`: Grounded due to routine servicing, inspection defect, or breakdown.
   - `Out_Of_Service`: Temporarily sidelined awaiting major repairs or insurance clearance.
   - `Restricted`: Restricted to campus grounds (e.g. electric buggies).
   - `Retired`: Disposed or decommissioned.

---

### 2. Regulatory Compliance & Expiry Safeguards

Institutional vehicles must adhere to state and national transport safety mandates. The system tracks 9 document categories:
1. **Registration Certificate (RC)**: Official vehicle ownership and engine/chassis verification.
2. **Comprehensive Motor Insurance**: Third-party and collision coverage.
3. **Fitness Certificate (FC)**: Mandatory annual physical inspection certification by state transport authority.
4. **Pollution Under Control (PUC)**: Mandatory emissions certification.
5. **National / State Transit Permit**: Authorizing passenger transit across municipal and state boundaries.
6. **Road Tax Receipts**: Annual or lifetime road tax compliance records.
7. **Speed Governor Calibration Certificate**: Verification of mechanical speed limitation (mandatory for school/college buses).

#### Advance Renewal Notifications
The background compliance daemon audits all active vehicle documents daily:
- Documents expiring within 30 days trigger an advance alert on the Executive Transport Dashboard.
- Documents expiring within 7 days flag the vehicle for priority supervisor action.
- Expired documents automatically shift the vehicle's operational status to `Restricted` or `Out_Of_Service`, preventing illegal dispatch.

---

### 3. Fuel Logging, Cost Calculation & Efficiency Analysis

Fuel consumption is tracked on every refueling event to detect fuel theft, engine degradation, and abnormal route consumption:
- **Integer Paise Accounting**: Fuel rates and total costs are stored strictly in integer paise ($1\text{ INR} = 100\text{ paise}$) to eliminate floating-point rounding errors across accounting ledgers.
- **Consumption Efficiency**: Calculated automatically on subsequent fuelings:
$$\text{Fuel Efficiency (km/L)} = \frac{\text{Current Odometer} - \text{Previous Odometer}}{\text{Fuel Quantity (Litres)}}$$
- **Expense Management**: Toll receipts, parking fees, highway permits, driver allowances, and routine cleaning are logged under `transport_expenses` and attributed directly to vehicle cost centers.
