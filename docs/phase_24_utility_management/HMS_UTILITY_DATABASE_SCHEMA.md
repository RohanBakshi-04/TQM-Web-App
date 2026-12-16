# Module 4.9: Utility Management Database Schema & Data Dictionary
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-02*  
*Migration Reference: 054_m49_utilities_consumption_management*  

---

## 1. Relational Entity Overview

The Phase 24 database architecture introduces 13 normalized tables (`utility_*`) engineered to strict 3NF enterprise specifications, maintaining zero foreign key violations, strict index optimization, and integer paise monetary precision.

| Table Name | Primary Purpose | Foreign Key References | Indexes |
|:---|:---|:---|:---|
| `utility_types` | Master registry of utility resources (Electricity, Water, Fuel, Gas) | None | `utility_code`, `category` |
| `utility_tariffs` | Rate structures, fixed charges, slab tiers, and date ranges | `utility_type_id` $\to$ `utility_types` | `tariff_code`, `utility_type_id` |
| `utility_meters` | Physical & virtual meters linked to infrastructure | `utility_type_id`, `hostel_id`, `room_id`, `asset_id` | `meter_code`, `hostel_id`, `utility_type_id` |
| `utility_meter_replacements` | Historical audit of meter replacements and reading handover | `old_meter_id`, `new_meter_id`, `replaced_by_user_id` | `old_meter_id`, `new_meter_id` |
| `utility_meter_readings` | Dial readings, consumption deltas, and verification states | `meter_id`, `recorded_by_user_id`, `verified_by_user_id` | `meter_id`, `reading_date` |
| `utility_anomalies` | Leakage incidents, sudden spikes, and work order dispatch | `meter_id`, `reading_id`, `maintenance_work_order_id` | `meter_id`, `status` |
| `utility_water_deliveries` | Water tanker consignments, volume, and costs | `hostel_id`, `supplier_id`, `received_by_user_id` | `hostel_id`, `delivery_date` |
| `utility_generator_logs` | Diesel generator run hours, fuel litres, and power output | `generator_asset_id`, `hostel_id`, `recorded_by_user_id` | `hostel_id`, `start_time` |
| `utility_solar_generation_logs`| Rooftop solar generation, self-consumption, and grid exports | `solar_asset_id`, `hostel_id`, `recorded_by_user_id` | `hostel_id`, `generation_date`|
| `utility_bills` | Provider utility bills, taxes, totals, and settlement status | `utility_type_id`, `supplier_id`, `meter_id`, `hostel_id`| `bill_number`, `hostel_id` |
| `utility_cost_allocations` | Departmental and wing-level bill apportionment | `bill_id`, `hostel_id`, `allocated_by_user_id` | `bill_id`, `hostel_id` |
| `utility_conservation_targets` | Institutional conservation caps and budget limits | `utility_type_id`, `hostel_id`, `created_by_user_id` | `hostel_id`, `utility_type_id` |
| `utility_audit_logs` | Immutable audit trail for all rate changes and corrections | `user_id` $\to$ `users` | `action_type`, `entity_type` |

---

## 2. Table Schemas & Column Dictionaries

### 2.1 `utility_types`
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `utility_code`: TEXT UNIQUE NOT NULL (e.g., `UTL-ELEC-GRID`)
- `utility_name`: TEXT NOT NULL
- `category`: TEXT NOT NULL CHECK (`category IN ('Electricity', 'Water', 'LPG', 'Diesel', 'Petrol', 'Solar_Energy', 'Generator_Fuel', 'Other')`)
- `default_unit`: TEXT NOT NULL CHECK (`default_unit IN ('kWh', 'Litres', 'Kilolitres', 'Kg', 'Cylinders', 'Units')`)
- `billing_method`: TEXT DEFAULT 'Per_Unit'
- `default_rate_paise`: INTEGER DEFAULT 0 (paise per unit)
- `description`: TEXT
- `is_active`: INTEGER DEFAULT 1
- `created_at`, `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.2 `utility_tariffs`
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `tariff_code`: TEXT UNIQUE NOT NULL
- `utility_type_id`: INTEGER NOT NULL REFERENCES `utility_types(id)`
- `tariff_name`: TEXT NOT NULL
- `rate_type`: TEXT NOT NULL CHECK (`rate_type IN ('Flat_Rate', 'Slab_Based', 'Time_Of_Use')`)
- `fixed_charge_paise`: INTEGER DEFAULT 0
- `unit_rate_paise`: INTEGER DEFAULT 0
- `slab_config`: TEXT (JSON serialized tiered slab array `[{"up_to": 100, "rate_paise": 500}, ...]`)
- `tax_percent`: REAL DEFAULT 0.0
- `effective_from`: DATE NOT NULL
- `effective_to`: DATE
- `is_active`: INTEGER DEFAULT 1

### 2.3 `utility_meters`
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `meter_code`: TEXT UNIQUE NOT NULL
- `meter_serial`: TEXT NOT NULL
- `utility_type_id`: INTEGER NOT NULL REFERENCES `utility_types(id)`
- `meter_category`: TEXT DEFAULT 'Main_Incoming' CHECK (`meter_category IN ('Main_Incoming', 'Submeter', 'Check_Meter', 'Virtual_Meter')`)
- `hostel_id`: INTEGER REFERENCES `hostels(id)`
- `building_id`: INTEGER REFERENCES `buildings(id)`
- `floor_id`: INTEGER REFERENCES `floors(id)`
- `room_id`: INTEGER REFERENCES `rooms(id)`
- `facility_name`: TEXT
- `asset_id`: INTEGER REFERENCES `fixed_assets(id)`
- `parent_meter_id`: INTEGER REFERENCES `utility_meters(id)`
- `meter_multiplier`: REAL DEFAULT 1.0
- `initial_reading`: REAL DEFAULT 0.0
- `current_reading`: REAL DEFAULT 0.0
- `last_reading_date`: TIMESTAMP
- `status`: TEXT DEFAULT 'Active' CHECK (`status IN ('Active', 'Faulty', 'Under_Maintenance', 'Decommissioned', 'Replaced')`)
- `remarks`: TEXT

### 2.4 `utility_meter_readings`
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `reading_code`: TEXT UNIQUE NOT NULL
- `meter_id`: INTEGER NOT NULL REFERENCES `utility_meters(id)`
- `reading_value`: REAL NOT NULL
- `reading_date`: TIMESTAMP NOT NULL
- `previous_reading_id`: INTEGER REFERENCES `utility_meter_readings(id)`
- `previous_reading_value`: REAL DEFAULT 0.0
- `consumption_units`: REAL DEFAULT 0.0
- `reading_unit`: TEXT NOT NULL
- `reading_method`: TEXT DEFAULT 'Manual_Entry' CHECK (`reading_method IN ('Manual_Entry', 'Bulk_Import', 'API_Integration', 'Smart_Meter_IoT')`)
- `is_rollover`: INTEGER DEFAULT 0
- `recorded_by_user_id`: INTEGER REFERENCES `users(id)`
- `verification_status`: TEXT DEFAULT 'Pending' CHECK (`verification_status IN ('Pending', 'Verified', 'Rejected', 'Corrected')`)
- `verified_by_user_id`: INTEGER REFERENCES `users(id)`
- `verified_at`: TIMESTAMP
- `remarks`: TEXT
- `photo_url`: TEXT

### 2.5 `utility_anomalies`
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `anomaly_code`: TEXT UNIQUE NOT NULL
- `meter_id`: INTEGER NOT NULL REFERENCES `utility_meters(id)`
- `reading_id`: INTEGER REFERENCES `utility_meter_readings(id)`
- `anomaly_type`: TEXT NOT NULL CHECK (`anomaly_type IN ('Sudden_Spike', 'Water_Leak_Suspected', 'Overnight_Excess', 'Unexpected_Drop', 'Negative_Consumption', 'Historical_Deviation')`)
- `severity`: TEXT DEFAULT 'Medium' CHECK (`severity IN ('Low', 'Medium', 'High', 'Critical')`)
- `expected_units`: REAL DEFAULT 0.0
- `actual_units`: REAL NOT NULL
- `variance_percentage`: REAL DEFAULT 0.0
- `status`: TEXT DEFAULT 'Detected' CHECK (`status IN ('Detected', 'Investigating', 'Confirmed_Leak', 'Confirmed_Fault', 'False_Alarm', 'Resolved', 'Closed')`)
- `maintenance_work_order_id`: INTEGER REFERENCES `work_orders(id)`
- `investigation_notes`: TEXT
