# Module 4.9: Utility Cost & Consumption Allocation Guide
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-06*  
*Target Users: Institutional Financial Controllers, Facilities Accountants, Budget Planners*

---

## 1. Cost Apportionment Objectives

Large educational campuses often receive consolidated electricity, bulk municipal water, or fuel bills for an entire campus or cluster of buildings. The **Cost Allocation Engine** in Module 4.9 allows institutional accountants to systematically apportion these global bills to individual cost centres (hostels, buildings, floors, dining halls, or academic departments) for accurate departmental P&L and budgeting control.

---

## 2. Allocation Methodologies

Module 4.9 supports four distinct allocation methods (`allocation_method`):

### 2.1 `Submeter_Reading` (Direct Telemetry)
- **Principle**: Apportions the master bill based on the actual verified consumption recorded across subordinate submeters.
- **Formula**:
  $$\text{Allocated Units}_k = \text{Verified Submeter Units}_k$$
  $$\text{Allocated Cost}_k = \left( \frac{\text{Submeter Units}_k}{\sum \text{Submeter Units}} \right) \times \text{Total Bill Amount}$$
- **Best For**: Wings and hostels with dedicated electrical submeters.

### 2.2 `Fixed_Percentage` (Configured Apportionment)
- **Principle**: Distributes the total bill according to administratively approved fixed percentages.
- **Formula**:
  $$\text{Allocated Cost}_k = \text{Total Bill Amount (paise)} \times \left( \frac{\text{Allocated Percentage}_k}{100.0} \right)$$
- **Constraint**: Sum of allocated percentages must equal $100.0\%$.
- **Best For**: Facilities with shared utility lines (e.g., $60\%$ to Student Dining, $40\%$ to Hostel Resident Floors).

### 2.3 `Floor_Area` (Square Footage Pro-Rata)
- **Principle**: Allocates HVAC and common area consumption in direct proportion to the occupied floor area in square feet.
- **Formula**:
  $$\text{Allocated Cost}_k = \left( \frac{\text{Area}_k \ (\text{sq ft})}{\text{Total Area} \ (\text{sq ft})} \right) \times \text{Common Bill Amount}$$
- **Best For**: Centralized air conditioning and corridor illumination.

### 2.4 `Occupancy_Beds` (Resident Density)
- **Principle**: Distributes water consumption and domestic electricity based on active resident bed occupancy during the billing period.
- **Formula**:
  $$\text{Allocated Cost}_k = \left( \frac{\text{Occupied Beds}_k}{\text{Total Occupied Beds}} \right) \times \text{Bill Amount}$$
- **Best For**: Municipal water supply and laundry utility consumption.

---

## 3. Allocation Audit & General Ledger Booking

Every allocation record created via `POST /api/v1/utilities/allocations` stores:
- `bill_id`: Reference to parent `utility_bills` record
- `target_entity_type`: Target department or hostel level (`Hostel`, `Building`, `Floor`, `Department`, `Mess`, `Common_Area`)
- `allocated_percentage`: Fraction assigned to target
- `allocated_units`: Apportioned consumption units
- `allocated_cost_paise`: Exact integer paise allocated
- `allocated_by_user_id`: Timestamped user attribution for audit trails.
