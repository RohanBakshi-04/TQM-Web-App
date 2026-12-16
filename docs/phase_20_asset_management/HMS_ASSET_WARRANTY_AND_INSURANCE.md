# HMS Enterprise Edition — Asset Warranty & Insurance Management (Phase 20)

## 1. Overview
The Warranty and Insurance subsystem (`asset_warranties`, `asset_insurances`) protects institutional capital investments against premature equipment failure, catastrophic breakdowns, theft, and natural disasters.

## 2. Warranty Tracking & Expiry Alerts
Each asset can be backed by manufacturer, dealer, or extended Annual Maintenance Contract (AMC) warranties:
- Tracks `warranty_type` (`Manufacturer`, `Dealer`, `Extended_AMC`), `provider_vendor_id`, policy numbers, start date, end date, and terms.
- System automatically evaluates active status (`CURRENT_DATE <= end_date`).
- Tracks warranty claims (`claim_number`, claim dates, defect descriptions, and claim statuses).

## 3. Asset Insurance Policies & Claims
Institutional assets of high value (generators, solar inverters, servers, vehicles, HVAC plants) are tracked with insurance coverage:
- `policy_number`: Insurance policy reference from underwriter.
- `insurance_company`: Registered insurer (e.g., New India Assurance, ICICI Lombard).
- `coverage_type`: `All_Risk`, `Fire_and_Perils`, `Theft_and_Burglary`, `Equipment_Breakdown`.
- `sum_insured_paise`: Insured declared value in integer paise.
- `premium_amount_paise`: Annual premium cost.
- `claim_status` & `claim_amount_settled_paise`: Complete lifecycle of insurance claims and recoveries.

## 4. Maintenance & Servicing Records (`asset_maintenance_records`)
Integrates with hostel maintenance workflows:
- Tracks maintenance types: `Preventive`, `Breakdown`, `AMC_Servicing`, `Calibration`.
- Captures granular costs in integer paise: `labor_cost_paise`, `parts_cost_paise`, and `total_cost_paise`.
- Logs service downtime in hours, technician name, replaced parts notes, and next scheduled maintenance date.
