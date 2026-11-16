# HMS Enterprise Edition — Accommodation API Reference
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Base URL:** `/api/v1/accommodation`

---

## 1. Endpoints Overview
The Accommodation Router registers 19 comprehensive REST endpoints mounted under `/api/v1/accommodation`:

| Method | Endpoint | Description | Required Permissions |
| :--- | :--- | :--- | :--- |
| `GET` | `/reservations` | List reservations with filtering & pagination | `accommodation:read` |
| `POST` | `/reservations` | Create room/bed reservation (Draft) | `accommodation:manage` |
| `POST` | `/reservations/sweep-expired` | Trigger batch expiration of past-due reservations | `accommodation:manage` |
| `POST` | `/reservations/expire-batch` | Batch expiration alias | `accommodation:manage` |
| `GET` | `/reservations/{id}` | Get complete reservation details & history | `accommodation:read` |
| `POST` | `/reservations/{id}/submit` | Submit Draft reservation for review | `accommodation:manage` |
| `POST` | `/reservations/{id}/review` | Review reservation (Approve/Reject) | `accommodation:manage` |
| `POST` | `/reservations/{id}/confirm` | Confirm Approved reservation | `accommodation:manage` |
| `POST` | `/reservations/{id}/cancel` | Cancel active/pending reservation | `accommodation:manage` |
| `POST` | `/reservations/{id}/convert` | Convert reservation to authoritative allocation | `accommodation:manage` |
| `GET` | `/availability/validate` | Real-time bed availability checker | `accommodation:read` |
| `GET` | `/vacancies` | Vacancy discovery across hostels | `accommodation:read` |
| `GET` | `/transfers` | List room transfer requests | `accommodation:read` |
| `POST` | `/transfers` | Submit room transfer request | `accommodation:manage` |
| `POST` | `/transfers/{id}/review` | Review transfer request (Approve/Reject) | `accommodation:manage` |
| `POST` | `/transfers/{id}/execute` | Execute atomic room transfer | `accommodation:manage` |
| `GET` | `/occupancy/overview` | Live hierarchical occupancy metrics | `accommodation:read` |
| `GET` | `/occupancy/roommates/{room_id}`| Privacy-safe roommate directory | `accommodation:read` |
| `GET` | `/waitlist` | List active waitlist entries | `accommodation:read` |
| `POST` | `/waitlist` | Add student to accommodation waitlist | `accommodation:manage` |
| `POST` | `/waitlist/{id}/offer` | Offer available bed to waitlisted student | `accommodation:manage` |
| `POST` | `/checkin` | Confirm physical check-in & key handover | `accommodation:manage` |
| `GET` | `/reports/{report_type}` | Export standard accommodation reports (JSON/CSV)| `accommodation:read` |

---

## 2. Key Payload Schemas

### 2.1. Create Reservation (`POST /reservations`)
```json
{
  "student_id": "2410301057",
  "hostel_id": 1,
  "room_id": 1,
  "bed_id": 1,
  "reservation_category": "New Admission",
  "start_date": "2026-11-20",
  "end_date": "2027-05-31",
  "expiration_date": "2026-11-27",
  "priority": 1,
  "notes": "Merit quota admission"
}
```

### 2.2. Convert Reservation (`POST /reservations/{id}/convert`)
**Response:**
```json
{
  "status": "success",
  "message": "Reservation successfully converted to authoritative allocation.",
  "confirmation_number": "HMS-ALC-202611-B2C194",
  "verification_hash": "c8a6e87f3...",
  "reservation": {
    "id": 10,
    "reservation_code": "HMS-RES-202611-9BF858",
    "status": "Converted to Allocation",
    "allocation_id": 1575
  },
  "allocation": {
    "id": 1575,
    "student_id": 1,
    "bed_id": 1,
    "allocation_status": "Active"
  }
}
```

### 2.3. Execute Transfer (`POST /transfers/{id}/execute`)
**Response:**
```json
{
  "status": "success",
  "message": "Accommodation transfer executed atomically with zero dual-allocation window.",
  "transfer_id": 10,
  "old_allocation_id": 1,
  "new_allocation_id": 1576,
  "new_bed_id": 2
}
```
