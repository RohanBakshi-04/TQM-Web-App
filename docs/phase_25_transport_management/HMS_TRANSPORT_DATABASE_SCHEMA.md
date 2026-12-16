# Database Schema Reference: Transport, Vehicle, Driver, Route & GPS Management (Module 4.10)
## Migration 055 Data Dictionary & Entity-Relationship Specifications

---

### 1. Overview & ER Structure

Migration `055_m410_transport_fleet_gps_management` introduces 20 normalized database tables, 12 specialized indexes, and 26 granular RBAC permissions under the `transport` module namespace.

```mermaid
erDiagram
    transport_services ||--o{ transport_fleet_routes : "defines"
    transport_services ||--o{ transport_student_allocations : "subscribed"
    transport_vehicles ||--o{ transport_trips : "assigned"
    transport_vehicles ||--o{ transport_vehicle_documents : "complies"
    transport_vehicles ||--o{ transport_fuel_logs : "consumes"
    transport_vehicles ||--o{ transport_expenses : "incurs"
    transport_vehicles ||--o{ transport_vehicle_inspections : "checked"
    transport_vehicles ||--o{ transport_gps_devices : "tracked_by"
    transport_drivers ||--o{ transport_trips : "drives"
    transport_fleet_routes ||--|{ transport_route_stops : "contains"
    transport_fleet_routes ||--o{ transport_student_allocations : "routes"
    transport_fleet_routes ||--o{ transport_trips : "schedules"
    transport_trips ||--o{ transport_trip_passengers : "boards"
    transport_trips ||--o{ transport_incidents : "encounters"
    transport_gps_devices ||--o{ transport_gps_locations : "reports"
    transport_geofences ||--o{ transport_geofence_events : "triggers"
```

---

### 2. Table Specifications

#### 2.1 `transport_services`
Master catalog of institutional transit services.
- `id` (INTEGER, PK, AUTOINCREMENT)
- `service_code` (TEXT, UNIQUE, NOT NULL): Human-readable service code (e.g., `SRV-STU-DAY`).
- `service_name` (TEXT, NOT NULL): Display name.
- `category` (TEXT, NOT NULL): CHECK constraint: `('Student_Transport', 'Staff_Transport', 'Hostel_Shuttle', 'Campus_Shuttle', 'Emergency_Transport', 'Administrative_Transport', 'Institutional_Logistics', 'Other')`.
- `institution_id` (INTEGER, FK -> `institutions.id`)
- `campus_id` (INTEGER, FK -> `campuses.id`)
- `hostel_id` (INTEGER, FK -> `hostels.id`)
- `operating_days` (TEXT): Operating schedule (e.g., `'Mon,Tue,Wed,Thu,Fri'`).
- `operating_hours` (TEXT): Service time window (e.g., `'06:00-22:00'`).
- `capacity_policy` (TEXT): Default `'Fixed_Seating'`.
- `approval_required` (INTEGER): `1` if requisitions need workflow approval, `0` otherwise.
- `is_active` (INTEGER): Default `1`.
- `description` (TEXT)
- `created_at`, `updated_at` (TIMESTAMP)

#### 2.2 `transport_vehicles`
Central vehicle fleet register.
- `id` (INTEGER, PK, AUTOINCREMENT)
- `vehicle_code` (TEXT, UNIQUE, NOT NULL): Fleet tag (e.g., `VEH-001`).
- `registration_number` (TEXT, UNIQUE, NOT NULL): Official license plate.
- `vehicle_category` (TEXT, NOT NULL): CHECK: `('Bus', 'Mini_Bus', 'Van', 'Car', 'SUV', 'Ambulance', 'Electric_Cart', 'Truck', 'Other')`.
- `make` (TEXT, NOT NULL), `model` (TEXT, NOT NULL)
- `manufacturing_year` (INTEGER)
- `seating_capacity` (INTEGER, NOT NULL, CHECK > 0)
- `fuel_type` (TEXT, NOT NULL): CHECK: `('Diesel', 'Petrol', 'CNG', 'Electric', 'Hybrid', 'LPG')`.
- `ownership_type` (TEXT): CHECK: `('Owned', 'Leased', 'Contracted', 'Hired')`.
- `asset_id` (INTEGER, FK -> `fixed_assets.id`): Auto-linked Prompt 20 fixed asset.
- `current_odometer_km` (REAL): Odometer reading in kilometers.
- `operational_status` (TEXT): CHECK: `('Available', 'Assigned', 'On_Trip', 'Under_Maintenance', 'Out_Of_Service', 'Restricted', 'Retired')`.
- `assigned_driver_id` (INTEGER, FK -> `transport_drivers.id`)
- `assigned_route_id` (INTEGER, FK -> `transport_fleet_routes.id`)
- `gps_enabled` (INTEGER): `1` if hardware tracking active.
- `gps_device_id` (INTEGER, FK -> `transport_gps_devices.id`)
- `last_known_latitude`, `last_known_longitude` (REAL)
- `last_known_location_time` (TIMESTAMP)
- `remarks` (TEXT)
- `created_at`, `updated_at` (TIMESTAMP)

#### 2.3 `transport_drivers`
Driver personnel registry.
- `id` (INTEGER, PK, AUTOINCREMENT)
- `driver_code` (TEXT, UNIQUE, NOT NULL)
- `user_id` (INTEGER, UNIQUE, NOT NULL, FK -> `users.id`)
- `employee_id` (INTEGER, FK -> `employee_profiles.id`)
- `licence_number` (TEXT, UNIQUE, NOT NULL)
- `licence_category` (TEXT, NOT NULL): CHECK: `('LMV', 'HMV', 'HGMV', 'Commercial_Passenger', 'Special_Hazardous', 'Other')`.
- `licence_issue_date` (TEXT), `licence_expiry_date` (TEXT, NOT NULL)
- `licence_verification_status` (TEXT): CHECK: `('Pending', 'Verified', 'Rejected', 'Expired')`.
- `duty_status` (TEXT): CHECK: `('Available', 'On_Duty', 'On_Trip', 'Off_Duty', 'On_Leave', 'Suspended')`.
- `assigned_vehicle_id` (INTEGER, FK -> `transport_vehicles.id`)
- `badge_number` (TEXT), `emergency_contact_name` (TEXT), `emergency_contact_phone` (TEXT)
- `medical_fitness_expiry` (TEXT), `remarks` (TEXT)
- `created_at`, `updated_at` (TIMESTAMP)

#### 2.4 `transport_fleet_routes` & `transport_route_stops`
Route definition and ordered stops.
- `transport_fleet_routes`: `id`, `route_code`, `route_name`, `route_category` (`'Regular', 'Shuttle', 'Emergency', 'Special_Event', 'Logistics'`), `service_id`, `origin`, `destination`, `planned_distance_km`, `estimated_duration_minutes`, `assigned_vehicle_id`, `operating_days`, `scheduled_departure_time`, `scheduled_return_time`, `total_stops`, `max_capacity`, `is_active`.
- `transport_route_stops`: `id`, `route_id`, `stop_order`, `stop_name`, `landmark`, `latitude`, `longitude`, `scheduled_arrival_offset_mins`, `is_pickup_point`, `is_dropoff_point`.

#### 2.5 `transport_student_allocations`
Student route and pass assignments.
- `id`, `allocation_code`, `student_id` (FK -> `students.id`), `service_id`, `route_id`, `pickup_stop_id`, `dropoff_stop_id`, `pass_number` (UNIQUE), `qr_pass_payload`, `effective_start_date`, `effective_end_date`, `allocation_status` (`'Applied', 'Under_Review', 'Approved', 'Waitlisted', 'Active', 'Cancelled', 'Expired'`), `fee_period`, `fee_amount_paise` (INTEGER), `invoice_id`, `special_instructions`.

#### 2.6 `transport_booking_requests`
On-demand requisitions with legacy sync.
- `id`, `request_code`, `requested_by_user_id`, `request_category` (`'Regular_Student', 'Staff_Transport', 'Special_Trip', 'Campus_Event', 'Emergency_Medical', 'Administrative', 'Logistics'`), `origin`, `destination`, `travel_date`, `departure_time`, `estimated_return_time`, `passenger_count`, `required_vehicle_category`, `purpose`, `approval_status` (`'Submitted', 'Under_Review', 'Approved', 'Rejected', 'Scheduled', 'Assigned', 'Completed', 'Cancelled'`), `approved_by_user_id`, `assigned_vehicle_id`, `assigned_driver_id`, `trip_id`, `remarks`, `legacy_requisition_id` (FK -> `transport_requisitions.id`).

#### 2.7 `transport_trips` & `transport_trip_passengers`
Live trip execution and attendance manifest.
- `transport_trips`: `id`, `trip_code`, `trip_category` (`'Scheduled_Route', 'Special_Requisition', 'Shuttle', 'Emergency', 'Maintenance_Run'`), `route_id`, `vehicle_id`, `driver_id`, `attendant_id`, `booking_request_id`, `scheduled_departure`, `scheduled_arrival`, `actual_departure`, `actual_arrival`, `start_odometer_km`, `end_odometer_km`, `total_distance_km`, `passenger_count`, `trip_status` (`'Scheduled', 'Vehicle_Assigned', 'Driver_Assigned', 'Ready_For_Departure', 'In_Progress', 'Delayed', 'Completed', 'Cancelled', 'Interrupted'`), `delay_minutes`, `delay_reason`, `remarks`.
- `transport_trip_passengers`: `id`, `trip_id`, `student_id`, `user_id`, `allocation_id`, `pickup_stop_id`, `dropoff_stop_id`, `boarding_status` (`'Scheduled', 'Boarded', 'Completed', 'Absent', 'Cancelled'`), `boarded_at`, `dropped_at`, `qr_verified`, `remarks`.

#### 2.8 `transport_vehicle_inspections`
Pre-trip safety checklist.
- `id`, `inspection_code`, `vehicle_id`, `trip_id`, `inspected_by_user_id`, `odometer_reading_km`, `fuel_level_percent`, `tyres_condition` (`'Good', 'Fair', 'Worn', 'Critical'`), `brakes_condition` (`'Good', 'Fair', 'Defective', 'Critical'`), `lights_indicators` (`'Good', 'Partial_Fault', 'Failed'`), `mirrors_seatbelts` (`'Good', 'Faulty'`), `emergency_equipment` (`'Present', 'Missing_FirstAid', 'Missing_Extinguisher', 'Missing_All'`), `visible_damage_notes`, `overall_result` (`'Passed', 'Passed_With_Defects', 'Failed'`), `is_safe_to_operate`, `override_authorized_by`, `override_reason`, `remarks`.

#### 2.9 `transport_gps_devices` & `transport_gps_locations`
Telemetry streams and coordinate logs.
- `transport_gps_devices`: `id`, `device_imei` (UNIQUE), `device_model`, `tracking_provider` (`'Generic_HTTP', 'Traccar', 'Teltonika', 'Queclink', 'AIS140', 'Simulated_Test'`), `vehicle_id`, `sim_card_number`, `is_active`, `last_heartbeat`.
- `transport_gps_locations`: `id`, `device_id`, `vehicle_id`, `trip_id`, `latitude`, `longitude`, `speed_kmh`, `heading_degrees`, `altitude_m`, `gps_timestamp`, `data_freshness_status` (`'Live', 'Delayed', 'Stale'`), `is_valid_fix`.

#### 2.10 `transport_geofences` & `transport_geofence_events`
Geofencing boundary engine.
- `transport_geofences`: `id`, `geofence_code`, `geofence_name`, `geofence_type` (`'Campus', 'Hostel', 'Stop', 'Depot', 'Restricted_Zone', 'Custom'`), `center_latitude`, `center_longitude`, `radius_meters`, `polygon_coordinates_json`, `is_active`.
- `transport_geofence_events`: `id`, `geofence_id`, `vehicle_id`, `trip_id`, `event_type` (`'Entry', 'Exit', 'Dwell_Excess', 'Route_Deviation', 'Unauthorized_Stop'`), `event_timestamp`, `latitude`, `longitude`, `speed_kmh`.

#### 2.11 `transport_vehicle_documents`
Regulatory legal compliance.
- `id`, `vehicle_id`, `document_type` (`'Registration_Certificate', 'Insurance', 'Fitness_Certificate', 'Pollution_PUC', 'National_Permit', 'State_Permit', 'Road_Tax', 'Speed_Governor_Cert', 'Other'`), `document_number`, `issuing_authority`, `issue_date`, `expiry_date`, `document_attachment_url`, `verification_status` (`'Pending', 'Verified', 'Rejected', 'Expired'`), `renewal_reminder_days`.

#### 2.12 `transport_fuel_logs`, `transport_expenses` & `transport_incidents`
Financial and safety records.
- `transport_fuel_logs`: `id`, `fuel_log_code`, `vehicle_id`, `trip_id`, `driver_id`, `fuel_type`, `fuel_quantity_litres`, `rate_per_litre_paise`, `total_cost_paise`, `odometer_at_fueling_km`, `fuel_station_name`, `fuel_receipt_no`, `fuel_date`, `recorded_by_user_id`.
- `transport_expenses`: `id`, `expense_code`, `vehicle_id`, `trip_id`, `expense_category` (`'Toll_Charges', 'Parking_Fee', 'Routine_Maintenance', 'Emergency_Repairs', 'Driver_Allowance', 'Cleaning_Washing', 'Permit_Fees', 'Other'`), `amount_paise`, `expense_date`, `invoice_reference`, `vendor_name`, `approval_status`, `remarks`.
- `transport_incidents`: `id`, `incident_code`, `trip_id`, `vehicle_id`, `driver_id`, `incident_category` (`'Vehicle_Breakdown', 'Road_Accident', 'Passenger_Injury', 'Route_Deviation', 'Unauthorized_Stop', 'Vehicle_Damage', 'Passenger_Mismatch', 'Transport_Delay', 'Other'`), `severity` (`'Minor', 'Moderate', 'Severe', 'Critical'`), `incident_timestamp`, `incident_location`, `description`, `affected_passenger_count`, `immediate_action_taken`, `corrective_work_order_id`, `investigation_status`.
