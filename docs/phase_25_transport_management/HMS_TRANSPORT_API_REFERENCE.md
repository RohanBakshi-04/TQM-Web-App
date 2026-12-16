# API Reference Specification: Transport, Vehicle, Driver, Route & GPS Management (Module 4.10)
## RESTful Endpoints & Swagger Contract Documentation

---

### 1. Base URL & Common Headers

- **Base URL**: `/api/v1/transport`
- **Security Scheme**: HTTP Bearer JWT (`Authorization: Bearer <token>`)
- **Default Content-Type**: `application/json`

---

### 2. Endpoints Catalog

#### 2.1 Transport Services Master Catalog
- `GET /api/v1/transport/services`
  - **Query Params**: `category` (optional), `is_active` (optional, default `True`)
  - **Permissions**: `transport.services.manage` or `transport.dashboard.view`
  - **Response (200)**: Array of transport service records.
- `POST /api/v1/transport/services`
  - **Body**: `TransportServiceCreateDTO` (`service_code`, `service_name`, `category`, `operating_days`, `operating_hours`, `approval_required`, `is_active`, `description`)
  - **Response (201)**: Created service object.
- `GET /api/v1/transport/services/{id}`
  - **Response (200)**: Single transport service object.
- `PUT /api/v1/transport/services/{id}`
  - **Body**: `TransportServiceUpdateDTO`
  - **Response (200)**: Updated service object.

#### 2.2 Vehicle Fleet Registry
- `GET /api/v1/transport/vehicles`
  - **Query Params**: `category`, `operational_status`, `fuel_type`, `gps_enabled`
  - **Response (200)**: Array of vehicle records with assigned driver and route metadata.
- `POST /api/v1/transport/vehicles`
  - **Body**: `TransportVehicleCreateDTO` (`vehicle_code`, `registration_number`, `vehicle_category`, `make`, `model`, `manufacturing_year`, `seating_capacity`, `fuel_type`, `ownership_type`, `asset_id`, `current_odometer_km`, `operational_status`, `gps_enabled`, `remarks`)
  - **Response (201)**: Created vehicle object with auto-linked `asset_id`.
- `GET /api/v1/transport/vehicles/{id}`
  - **Response (200)**: Detailed vehicle profile with active driver, route, compliance documents, and last known GPS coordinates.
- `PUT /api/v1/transport/vehicles/{id}`
  - **Body**: `TransportVehicleUpdateDTO`
  - **Response (200)**: Updated vehicle object.
- `GET /api/v1/transport/vehicles/{id}/utilization`
  - **Response (200)**: Utilization metrics (completed trips, total km, total fuel litres, km/L efficiency, fuel cost, operating expenses).

#### 2.3 Driver and Attendant Management
- `GET /api/v1/transport/drivers`
  - **Query Params**: `licence_category`, `verification_status`, `duty_status`
  - **Response (200)**: Array of driver profiles.
- `POST /api/v1/transport/drivers`
  - **Body**: `TransportDriverCreateDTO` (`driver_code`, `user_id`, `employee_id`, `licence_number`, `licence_category`, `licence_issue_date`, `licence_expiry_date`, `badge_number`, `emergency_contact_name`, `emergency_contact_phone`, `remarks`)
  - **Response (201)**: Created driver profile (`licence_verification_status: Pending`).
- `PUT /api/v1/transport/drivers/{id}/verify`
  - **Body**: `TransportDriverVerifyDTO` (`licence_verification_status`: `Verified` | `Rejected`, `remarks`)
  - **Response (200)**: Updated driver profile.
- `GET /api/v1/transport/attendants` & `POST /api/v1/transport/attendants`
  - **Response (200 / 201)**: Attendant/conductor management.

#### 2.4 Route Planning & Stop Sequencing
- `GET /api/v1/transport/routes`
  - **Query Params**: `route_category`, `is_active`
  - **Response (200)**: Array of fleet routes.
- `POST /api/v1/transport/routes`
  - **Body**: `TransportFleetRouteCreateDTO` (`route_code`, `route_name`, `route_category`, `origin`, `destination`, `planned_distance_km`, `estimated_duration_minutes`, `operating_days`, `scheduled_departure_time`, `scheduled_return_time`, `max_capacity`, `stops`: `[{ stop_order, stop_name, landmark, latitude, longitude, scheduled_arrival_offset_mins, is_pickup_point, is_dropoff_point }]`)
  - **Response (201)**: Created route with ordered stop records.
- `GET /api/v1/transport/routes/{id}`
  - **Response (200)**: Route profile with ordered sequence of stops and assigned vehicle.

#### 2.5 Student Transport Allocations
- `GET /api/v1/transport/allocations`
  - **Query Params**: `student_id`, `route_id`, `allocation_status`
  - **Response (200)**: Array of student allocations.
- `POST /api/v1/transport/allocations`
  - **Body**: `TransportStudentAllocationCreateDTO` (`student_id`, `route_id`, `pickup_stop_id`, `dropoff_stop_id`, `effective_start_date`, `effective_end_date`, `fee_period`, `fee_amount_paise`, `special_instructions`)
  - **Capacity Check**: If active allocations on route >= `max_capacity`, assigns `Waitlisted`; otherwise `Approved`/`Active` and issues `pass_number`.
  - **Response (201)**: Allocation record.

#### 2.6 On-Demand Booking Requisitions
- `GET /api/v1/transport/requests`
  - **Query Params**: `approval_status`, `request_category`, `travel_date`
  - **Response (200)**: List of booking requests.
- `POST /api/v1/transport/requests`
  - **Body**: `TransportBookingRequestCreateDTO` (`request_category`, `origin`, `destination`, `travel_date`, `departure_time`, `estimated_return_time`, `passenger_count`, `purpose`, `remarks`)
  - **Legacy Sync**: Automatically mirrors to `transport_requisitions` with code `TREQ-...`.
  - **Response (201)**: Booking request object.
- `PUT /api/v1/transport/requests/{id}/action`
  - **Body**: `TransportBookingRequestActionDTO` (`approval_status`, `assigned_vehicle_id`, `assigned_driver_id`, `remarks`)
  - **Response (200)**: Actioned booking request and synced legacy requisition.

#### 2.7 Trip Execution & Passenger Attendance
- `GET /api/v1/transport/trips`
  - **Query Params**: `trip_status`, `trip_category`, `vehicle_id`, `date`
  - **Response (200)**: Array of scheduled and executed trips.
- `POST /api/v1/transport/trips`
  - **Body**: `TransportTripCreateDTO` (`trip_category`, `route_id`, `vehicle_id`, `driver_id`, `scheduled_departure`, `scheduled_arrival`, `passenger_count`, `remarks`)
  - **Response (201)**: Created trip.
- `PUT /api/v1/transport/trips/{id}/start`
  - **Body**: `TransportTripStartDTO` (`actual_departure`, `start_odometer_km`, `remarks`)
  - **Response (200)**: Trip status set to `In_Progress`; vehicle status set to `On_Trip`.
- `PUT /api/v1/transport/trips/{id}/complete`
  - **Body**: `TransportTripCompleteDTO` (`actual_arrival`, `end_odometer_km`, `passenger_count`, `remarks`)
  - **Response (200)**: Trip completed; total distance computed; vehicle returns to `Available`.
- `POST /api/v1/transport/trips/{id}/passengers`
  - **Body**: `TransportTripPassengerBoardDTO` (`student_id`, `boarding_status`, `qr_verified`, `remarks`)
  - **Response (201)**: Boarded passenger record.
- `GET /api/v1/transport/trips/{id}/passengers`
  - **Response (200)**: Passenger manifest and attendance status.

#### 2.8 Pre-Trip Vehicle Inspections
- `GET /api/v1/transport/inspections`
  - **Query Params**: `vehicle_id`, `overall_result`
  - **Response (200)**: List of inspection logs.
- `POST /api/v1/transport/inspections`
  - **Body**: `TransportVehicleInspectionCreateDTO` (`vehicle_id`, `odometer_reading_km`, `fuel_level_percent`, `tyres_condition`, `brakes_condition`, `lights_indicators`, `mirrors_seatbelts`, `emergency_equipment`, `overall_result`, `is_safe_to_operate`, `remarks`)
  - **Critical Failure Behavior**: If `overall_result == 'Failed'`, vehicle is automatically updated to `operational_status = 'Under_Maintenance'`.
  - **Response (201)**: Logged inspection record.

#### 2.9 Telemetry, GPS Feeds & Geofences
- `POST /api/v1/transport/gps/devices`
  - **Body**: `TransportGPSDeviceCreateDTO` (`device_imei`, `device_model`, `tracking_provider`, `vehicle_id`, `sim_card_number`)
  - **Response (201)**: Registered hardware device.
- `POST /api/v1/transport/gps/locations`
  - **Body**: `TransportGPSLocationIngestDTO` (`device_imei`, `latitude`, `longitude`, `speed_kmh`, `heading_degrees`, `altitude_m`, `gps_timestamp`, `trip_id`)
  - **Response (201)**: Ingested telemetry point with real-time geofence evaluation.
- `GET /api/v1/transport/vehicles/{id}/location`
  - **Response (200)**: Live coordinate fix (`tracking_status`: `Connected` with `data_freshness`: `Live` | `Stale`, or `tracking_status`: `Unavailable`).
- `GET /api/v1/transport/trips/{id}/trail`
  - **Response (200)**: Full coordinate breadcrumb trail for trip path visualization.
- `POST /api/v1/transport/geofences` & `GET /api/v1/transport/geofences/events`
  - **Response (200 / 201)**: Geofence boundary setup and triggered breach events.

#### 2.10 Compliance, Fuel, Expenses & Safety Incidents
- `GET /api/v1/transport/documents` & `POST /api/v1/transport/documents`
  - **Query Params**: `expiring_within_days`
  - **Response (200 / 201)**: Document storage and advance renewal alerts.
- `POST /api/v1/transport/fuel`
  - **Body**: `TransportFuelLogCreateDTO` (`vehicle_id`, `fuel_type`, `fuel_quantity_litres`, `rate_per_litre_paise`, `total_cost_paise`, `odometer_at_fueling_km`)
  - **Response (201)**: Fuel consumption log.
- `POST /api/v1/transport/expenses`
  - **Body**: `TransportExpenseCreateDTO` (`vehicle_id`, `expense_category`, `amount_paise`, `expense_date`, `vendor_name`)
  - **Response (201)**: Operating expense entry.
- `POST /api/v1/transport/incidents`
  - **Body**: `TransportIncidentCreateDTO` (`vehicle_id`, `incident_category`, `severity`, `incident_timestamp`, `incident_location`, `description`, `dispatch_maintenance_work_order`)
  - **Response (201)**: Incident report with auto-generated Prompt 21 corrective work order.
- `GET /api/v1/transport/dashboard`
  - **Response (200)**: Executive telemetry and KPIs.
