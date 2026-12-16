# Module 4.9: Utility Management REST API Reference
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-03*  
*Base Path: `/api/v1/utilities`*  

---

## 1. Authentication & Security Headers

All endpoints require JWT Bearer authentication:
```http
Authorization: Bearer <access_token>
```
Standard responses conform to JSON application payload structures. Validation failures return `422 Unprocessable Entity` with field-level details. Unauthorized access attempts return `401 Unauthorized` or `403 Forbidden`.

---

## 2. API Endpoint Catalog

### 2.1 Utility Master Types
- `GET /api/v1/utilities/types`: List active utility types. Supports query filters `category` and `active_only`.
- `GET /api/v1/utilities/types/{id}`: Retrieve utility type details by ID.
- `POST /api/v1/utilities/types`: Register a new utility category. Requires roles: `super_admin`, `hostel_admin`, `accountant`.
- `PUT /api/v1/utilities/types/{id}`: Update utility parameters. Requires roles: `super_admin`, `hostel_admin`, `accountant`.

### 2.2 Tariffs & Pricing Calculator
- `GET /api/v1/utilities/tariffs`: List active tariffs with optional filter `utility_type_id`.
- `GET /api/v1/utilities/tariffs/{id}`: Retrieve tariff details and slab configurations.
- `POST /api/v1/utilities/tariffs`: Create flat-rate or tiered slab-based tariffs. Requires roles: `super_admin`, `hostel_admin`, `accountant`.
- `PUT /api/v1/utilities/tariffs/{id}`: Update rates and effective date ranges.
- `GET /api/v1/utilities/tariffs/{id}/calculate?consumption={units}`: Real-time tariff calculation breakdown returning base cost, fixed charges, taxes, and total cost in integer paise.

### 2.3 Meter Infrastructure & Replacements
- `GET /api/v1/utilities/meters`: List meters with filters: `utility_type_id`, `hostel_id`, `meter_type`, `status`.
- `GET /api/v1/utilities/meters/{id}`: Retrieve full meter specification, current reading, and parent meter.
- `POST /api/v1/utilities/meters`: Register a new main incomer or room submeter. Requires roles: `super_admin`, `hostel_admin`, `maintenance_manager`, `electrician`, `plumber`.
- `PUT /api/v1/utilities/meters/{id}`: Update meter details and location.
- `POST /api/v1/utilities/meters/{id}/replace`: Execute physical meter replacement. Requires roles: `super_admin`, `hostel_admin`, `maintenance_manager`, `electrician`, `plumber`. Decommissions old meter with final reading, activates new meter, and links replacement history.

### 2.4 Meter Readings, Verification & Corrections
- `GET /api/v1/utilities/readings`: List readings with filters `meter_id`, `verification_status`, and `limit`.
- `GET /api/v1/utilities/readings/{id}`: Retrieve reading details, consumption units, and audit references.
- `POST /api/v1/utilities/readings`: Record a field reading. Automatically computes consumption difference, multiplier factor, dial rollover, and checks baseline deviations.
- `PUT /api/v1/utilities/readings/{id}/verify`: Supervisor verification. Accepts `verification_status` (`Verified` or `Rejected`) and remarks.
- `PUT /api/v1/utilities/readings/{id}/correct`: Super Admin authorized correction. Recalculates consumption, updates current meter dial, and creates immutable audit record.

### 2.5 Anomalies & Work Order Dispatch
- `GET /api/v1/utilities/anomalies`: List flagged anomalies with filters: `meter_id`, `status`, `severity`.
- `GET /api/v1/utilities/anomalies/{id}`: Retrieve anomaly details and linked work order.
- `POST /api/v1/utilities/anomalies`: Record an anomaly or suspected water leak.
- `PUT /api/v1/utilities/anomalies/{id}`: Update anomaly status. Setting `dispatch_maintenance = True` automatically dispatches a Corrective Work Order into Prompt 21 (`work_orders`).

### 2.6 Auxiliary Energy & Water Logistics
- `GET /api/v1/utilities/water/deliveries`: List water tanker receipts with `hostel_id` and `source_type` filters.
- `POST /api/v1/utilities/water/deliveries`: Record tanker consignment, kilolitres delivered, vehicle number, and cost in paise.
- `GET /api/v1/utilities/generator/logs`: List diesel generator run logs.
- `POST /api/v1/utilities/generator/logs`: Record generator run hours, diesel fuel litres, kWh output, and calculated generation efficiency.
- `GET /api/v1/utilities/solar/logs`: List solar PV rooftop generation logs.
- `POST /api/v1/utilities/solar/logs`: Log daily gross solar generation, internal consumption, and grid export kWh.

### 2.7 Bills, Cost Allocations & Conservation Targets
- `GET /api/v1/utilities/bills`: List institutional provider bills.
- `POST /api/v1/utilities/bills`: Register monthly utility bill with breakdown in paise.
- `POST /api/v1/utilities/bills/{id}/payment`: Settle utility bill with payment reference and payment date.
- `GET /api/v1/utilities/allocations`: List cost allocations apportioned across wings/departments.
- `POST /api/v1/utilities/allocations`: Apportion bill amount using Submeter, Fixed %, Floor Area, or Bed Occupancy.
- `GET /api/v1/utilities/targets`: List conservation targets.
- `POST /api/v1/utilities/targets`: Set target reduction percentages and budget limits.
- `GET /api/v1/utilities/dashboard`: Executive telemetry dashboard returning total meters, active meters, electricity/water consumption, generator fuel, solar generation, total bills in paise, and anomaly counts.
