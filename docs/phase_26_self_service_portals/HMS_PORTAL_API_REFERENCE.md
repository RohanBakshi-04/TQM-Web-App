# HMS Portal REST API Reference Guide
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Hostel Management System (HMS) Enterprise Edition v2.4.0**

All endpoints are mounted under `/api/v1/portal` and require Bearer JWT token authentication.

---

## 1. Student Portal APIs

### `GET /api/v1/portal/student/dashboard`
- **Description**: Returns consolidated real-time student dashboard telemetry.
- **Access**: `student` (own records), `super_admin`, `hostel_admin`, `warden`.
- **Query Parameters**: `student_id` (optional, for staff oversight).
- **Response `200 OK`**:
  ```json
  {
    "student": { "id": 1, "student_id": "2410301057", "full_name": "Aarav Bakshi", "email": "rohan.bakshi@univ.edu" },
    "allocation": { "room_number": "101", "bed_number": "101-A", "hostel_name": "Tagore Hostel", "building_name": "Block A" },
    "roommates": [{ "id": 2, "name": "Vikram Patel", "bed_number": "101-B" }],
    "attendance_summary": { "total_marked": 90, "present_count": 82, "absent_count": 5, "leave_count": 3, "attendance_percentage": 91.1 },
    "fee_summary": { "total_invoices": 4, "total_billed_paise": 6000000, "total_paid_paise": 4500000, "outstanding_dues_paise": 1500000 },
    "mess_menu": [...],
    "laundry_orders": [...],
    "transport": { "route_name": "Campus North Express", "pickup_stop": "Gate 1 Main Entry" },
    "complaints": [...],
    "announcements": [...]
  }
  ```

### `GET /api/v1/portal/student/preferences`
- **Description**: Fetch UI preferences (theme, layout, language).
- **Response `200 OK`**:
  ```json
  { "theme": "dark", "dashboard_layout": "compact", "preferred_language": "en" }
  ```

### `PUT /api/v1/portal/student/preferences`
- **Description**: Update UI preferences.
- **Request Body**: `{ "theme": "system", "dashboard_layout": "standard", "preferred_language": "en" }`

### `POST /api/v1/portal/student/profile-update-requests`
- **Description**: Submit request to update permitted contact field.
- **Request Body**:
  ```json
  {
    "field_name": "phone",
    "new_value": "9812345678",
    "reason": "Lost old SIM, updated to primary mobile number.",
    "supporting_document_url": "https://storage.univ.edu/docs/id_proof.pdf"
  }
  ```
- **Response `201 Created`**: Returns request object with `status: "Pending"`.

### `POST /api/v1/portal/student/attendance-disputes`
- **Description**: Submit formal attendance correction request.
- **Request Body**:
  ```json
  {
    "attendance_date": "2026-11-12",
    "recorded_status": "Absent",
    "claimed_status": "Present",
    "reason": "Biometric terminal failed during morning roll-call; warden signed manual sheet.",
    "supporting_document_url": "https://storage.univ.edu/docs/sheet.pdf"
  }
  ```

### `POST /api/v1/portal/student/service-requests`
- **Description**: Submit service request (Room Change, Mess Feedback, Bonafide Letter, ID Card).
- **Request Body**:
  ```json
  {
    "request_type": "Room_Change",
    "category": "Accommodation",
    "subject": "Room transfer to floor 2",
    "description": "Requesting double room allocation near study hall.",
    "priority": "Normal"
  }
  ```

---

## 2. Parent / Guardian Portal APIs

### `POST /api/v1/portal/guardian/register`
- **Description**: Register guardian details and establish pending link to specified ward roll number.
- **Request Body**:
  ```json
  {
    "full_name": "Rajesh Bakshi",
    "relationship_to_ward": "Father",
    "phone": "9810301000",
    "email": "rajesh.bakshi@demo.com",
    "ward_identifier": "2410301057"
  }
  ```

### `POST /api/v1/portal/guardian/verification`
- **Description**: Submit masked government ID and document proof.
- **Request Body**:
  ```json
  {
    "government_id_type": "Aadhaar",
    "id_document_masked": "XXXX-XXXX-9012",
    "document_proof_url": "https://storage.univ.edu/kyc/proof.pdf"
  }
  ```

### `GET /api/v1/portal/guardian/dashboard`
- **Description**: Retrieve ward dashboard telemetry filtered by granted access scopes.
- **Query Parameters**: `student_id` (optional for multi-student switching).
- **Response `200 OK`**:
  ```json
  {
    "linked_students": [...],
    "selected_student_id": 1,
    "ward_telemetry": {
      "student_id": 1,
      "scopes": { "attendance": true, "fee_finances": true, "medical_summary": false },
      "basic_profile": { "roll_number": "2410301057", "name": "Aarav Bakshi" },
      "attendance": { "total_days": 90, "percentage": 91.1 },
      "finance": { "outstanding_dues_paise": 1500000, "outstanding_dues_inr": 15000.0 },
      "medical": null
    }
  }
  ```

### `POST /api/v1/portal/guardian/requests`
- **Description**: Submit inquiry to department (Warden, Accounts, Admin).
- **Request Body**:
  ```json
  {
    "student_id": 1,
    "category": "Hostel_Inquiry",
    "department": "Warden",
    "subject": "Inquiry on winter vacation vacation hostel availability",
    "description": "Will hostel stay be permitted during January internship?",
    "priority": "Normal"
  }
  ```

---

## 3. Administrative Portal APIs

- `GET /api/v1/portal/admin/profile-update-requests`
- `POST /api/v1/portal/admin/profile-update-requests/{id}/review`
- `GET /api/v1/portal/admin/attendance-disputes`
- `POST /api/v1/portal/admin/attendance-disputes/{id}/review`
- `GET /api/v1/portal/admin/guardian-verifications`
- `POST /api/v1/portal/admin/guardian-verifications/{id}/review`
- `POST /api/v1/portal/admin/links`
- `POST /api/v1/portal/admin/links/{id}/revoke`
- `PUT /api/v1/portal/admin/links/{id}/scopes`
- `POST /api/v1/portal/admin/guardian-requests/{id}/respond`
- `GET /api/v1/portal/admin/audit-logs`
