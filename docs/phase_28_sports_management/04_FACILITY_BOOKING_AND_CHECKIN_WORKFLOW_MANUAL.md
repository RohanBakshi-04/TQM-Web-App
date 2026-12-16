# Module 4.13: Facility Booking & Check-In Workflow Manual
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Concurrency-Safe Reservation Engine

The HMS Facility Booking Engine guarantees that no two individuals or teams can successfully reserve the same court or facility for the same date and time slot.

```mermaid
sequenceDiagram
    autonumber
    actor User as Student / Sports Coordinator
    participant API as /api/v1/sports/bookings
    participant Service as SportsService
    participant DB as SQLite DB

    User->>API: POST /bookings (facility_id, date, start_slot, end_slot)
    API->>Service: book_facility(payload, current_user)
    Service->>DB: Check active closures on date/time
    alt Facility Closed
        DB-->>Service: Closure Record Found
        Service-->>API: HTTP 400 Bad Request ("Facility Closed")
        API-->>User: Error: Facility closed for maintenance
    else Facility Open
        Service->>DB: Check overlapping Confirmed/Approved bookings
        alt Slot Already Booked
            DB-->>Service: Existing Booking Confirmed
            Service-->>API: HTTP 409 Conflict ("Already Booked")
            API-->>User: Conflict Error (Booking Reference #SFB-...)
        else Slot Free
            Service->>DB: INSERT into sports_facility_bookings
            DB-->>Service: New ID & Booking Reference Generated
            Service->>DB: INSERT sports_audit_logs
            Service-->>API: HTTP 201 Created (Booking Details)
            API-->>User: Success (Booking Code #SFB-XXXX)
        end
    end
```

---

### 2. Check-In & Check-Out Operational Lifecycle

1. **Arrival & Identity Check**:
   - The user presents their digital booking QR code or booking reference at the facility desk.
   - Staff/Supervisor executes `POST /api/v1/sports/checkin`:
     ```json
     {
       "booking_id": 11,
       "participant_count": 4,
       "verification_method": "Manual",
       "remarks": "Checked in at reception desk"
     }
     ```
   - An active check-in record is logged in `facility_checkins`.

2. **Session Completion & Turnover Check**:
   - At the conclusion of play, the duty staff inspects the court surface and nets.
   - Staff executes `POST /api/v1/sports/checkout/{checkin_id}`:
     ```json
     {
       "remarks": "Court left in clean and tidy condition"
     }
     ```
   - `actual_checkout_time` is stamped, check-in status moves to `Completed`, and booking status transitions to `Completed`.
