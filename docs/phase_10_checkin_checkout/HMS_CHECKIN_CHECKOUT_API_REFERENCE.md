# HMS Check-In, Check-Out, Clearance & No-Dues API Reference

## Base Path: `/api/v1/clearance`

All requests must include an authenticated Bearer token header (`Authorization: Bearer <jwt>`) except public certificate verification.

---

### 1. Check-In Endpoints

#### `GET /checkins`
- **Summary**: List student check-in records with filters.
- **Query Params**: `hostel_id` (int), `status_filter` (str), `student_id` (str), `date_filter` (str), `limit` (int=50), `offset` (int=0).
- **Permissions**: `checkin:read`, `clearance:read`, `allocation:read`.
- **Response**: Array of check-in records.

#### `POST /checkins`
- **Summary**: Schedule or initiate a student check-in.
- **Status Code**: `201 Created`.
- **Permissions**: `checkin:manage`, `clearance:manage`, `allocation:create`.
- **Body**: `CheckinCreate` (`student_id`, `allocation_id`, `scheduled_date`, `checkin_type`, `remarks`).
- **Response**: Created check-in record with seeded 11-point verification items.

#### `GET /checkins/{checkin_id}`
- **Summary**: Retrieve detailed check-in record and verification checklist.
- **Permissions**: `checkin:read`, `clearance:read`, `allocation:read`.
- **Response**: Full check-in details with nested `verification_items`.

#### `PUT /checkins/{checkin_id}/verification-items`
- **Summary**: Update an individual checklist verification item.
- **Permissions**: `checkin:manage`, `allocation:update`.
- **Body**: `CheckinVerificationItemUpdate` (`item_key`, `status`, `remarks`).
- **Response**: Updated check-in object.

#### `POST /checkins/{checkin_id}/confirm`
- **Summary**: Confirm physical check-in and handover keys.
- **Permissions**: `checkin:manage`, `allocation:update`.
- **Body**: `CheckinConfirmRequest` (`remarks`).
- **Response**: Completed check-in record with timestamp.

---

### 2. Check-Out & Clearance Endpoints

#### `GET /checkouts`
- **Summary**: List student check-out requests.
- **Permissions**: `checkout:read`, `clearance:read`, `allocation:read`.
- **Response**: Array of check-out records.

#### `POST /checkouts`
- **Summary**: Initiate a student check-out request.
- **Status Code**: `201 Created`.
- **Permissions**: `checkout:manage`, `clearance:manage`, `allocation:create`, `student:access`.
- **Body**: `CheckoutCreate` (`student_id`, `checkout_category`, `requested_departure_date`, `expected_departure_date`, `reason`, `remarks`).
- **Response**: Created check-out record with seeded 6 departmental clearances.

#### `GET /checkouts/{checkout_id}`
- **Summary**: Get detailed check-out record, clearances, exit inspection, and certificate.
- **Permissions**: `checkout:read`, `clearance:read`, `allocation:read`, `student:access`.
- **Response**: Check-out object with `departmental_clearances`, `exit_inspection`, `no_dues_certificate`.

#### `POST /checkouts/{checkout_id}/review`
- **Summary**: Review check-out request (e.g., `Send_For_Clearance`, `Reject`, `Cancel`).
- **Permissions**: `checkout:manage`, `allocation:update`.
- **Body**: `CheckoutReviewAction` (`action`, `remarks`).
- **Response**: Updated check-out record.

#### `PUT /checkouts/{checkout_id}/clearances`
- **Summary**: Update departmental clearance status (`Cleared`, `Blocked`, `Waived`).
- **Permissions**: `clearance:manage`, `clearance:approve`, `allocation:update`.
- **Body**: `ClearanceItemUpdate` (`department`, `status`, `pending_obligations`, `outstanding_dues`, `remarks`, `waiver_justification`).
- **Response**: Updated check-out record.

#### `POST /checkouts/{checkout_id}/exit-inspection`
- **Summary**: Record room and bed exit inspection.
- **Status Code**: `201 Created`.
- **Permissions**: `inspection:manage`, `clearance:manage`, `allocation:update`.
- **Body**: `ExitInspectionCreate` (`checkout_id`, `condition_assessment`, `furniture_condition`, `electrical_condition`, `civil_sanitary_condition`, `cleanliness_status`, `keys_returned`, `damage_description`, `estimated_charge`, `approved_charge`, `remarks`).
- **Response**: Updated check-out record with `exit_inspection`.

#### `POST /checkouts/{checkout_id}/execute`
- **Summary**: Final check-out execution: bed release, allocation vacating, and No-Dues certificate generation.
- **Permissions**: `checkout:manage`, `allocation:update`.
- **Body**: `FinalCheckoutExecution` (`remarks`).
- **Response**: Final checkout record with `status: "Checked Out"` and `no_dues_certificate`.

---

### 3. No-Dues Certificate Endpoints

#### `GET /certificates/{code_or_hash}/verify`
- **Summary**: Public authenticity verification for No-Dues Certificates.
- **Authentication**: None required (Public).
- **Path Param**: `code_or_hash` (e.g. `HMS-NDC-202611-968CA5` or 64-char hex hash).
- **Response**: Authenticity verification result.

#### `GET /certificates/{certificate_id_or_number}`
- **Summary**: Get complete certificate record.
- **Permissions**: `nodues:read`, `clearance:read`, `allocation:read`.
- **Response**: Full certificate details.

---

### 4. Temporary Departures Endpoints

#### `POST /temporary-departures`
- **Summary**: Record a temporary departure (preserves bed and active allocation).
- **Status Code**: `201 Created`.
- **Permissions**: `departure:manage`, `checkout:manage`, `leave:approve`, `allocation:update`.
- **Body**: `TemporaryDepartureCreate` (`student_id`, `departure_type`, `departure_date`, `expected_return_date`, `leave_request_id`, `outpass_id`, `remarks`).
- **Response**: Created departure record with `HMS-TMP-` reference.

#### `POST /temporary-departures/{departure_id}/return`
- **Summary**: Confirm student return from temporary departure.
- **Permissions**: `departure:manage`, `checkout:manage`, `allocation:update`.
- **Body**: `TemporaryReturnConfirm` (`actual_return_date`, `remarks`).
- **Response**: Updated departure record with `status: "Returned"`.

---

### 5. Dashboards & Reports Endpoints

#### `GET /dashboards/checkin`
- **Summary**: Live check-in operational dashboard metrics.
- **Permissions**: `checkin:read`, `clearance:read`, `allocation:read`.

#### `GET /dashboards/checkout`
- **Summary**: Live check-out operational dashboard metrics.
- **Permissions**: `checkout:read`, `clearance:read`, `allocation:read`.

#### `GET /reports/{report_type}`
- **Summary**: Export standard accommodation reports.
- **Query Params**: `format` (`json` or `csv`), `hostel_id` (int), `date_from` (str), `date_to` (str).
- **Permissions**: `clearance:read`, `allocation:read`.
- **Supported Report Types**:
  `checkin_register`, `expected_arrivals`, `delayed_arrivals`, `completed_checkins`, `checkout_register`, `pending_checkouts`, `departmental_clearance`, `outstanding_dues`, `room_inspections`, `damage_recovery`, `bed_releases`, `no_dues_certificates`, `temporary_departures`, `clearance_processing_time`, `exit_history`.
