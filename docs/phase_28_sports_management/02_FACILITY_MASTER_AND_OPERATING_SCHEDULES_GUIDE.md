# Module 4.13: Facility Master & Operating Schedules Guide
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Sports Facility Categories & Venues

The facility registry covers institutional athletic infrastructure across campuses and hostels, grouped into three primary classifications:

| Category | Typical Facilities | Capacity Bounds | Supervision Policy | Default Rates (Paise) |
|---|---|---|---|---|
| **Outdoor** | Cricket Ground, Football Field, Athletic Track, Outdoor Basketball, Volleyball Courts | 12 – 100+ | Recommended during floodlit night play | 0 (Free Institutional) |
| **Indoor** | Badminton Arena, Squash Courts, Gymnasium, Table Tennis Hall | 4 – 50 | Mandatory equipment check on entry | 0 (Free Institutional) |
| **Recreational** | Billiards / Snooker Lounge, Carrom / Chess Clubroom, Aerobics Studio | 4 – 30 | Optional | 0 (Free Institutional) |

#### Seeded Baseline Venues:
1. `FAC-CRK-01`: Central Campus Cricket Ground (Outdoor, Capacity: 50)
2. `FAC-FTB-01`: Main Football Field & Athletic Turf (Outdoor, Capacity: 40)
3. `FAC-BSK-01`: Hostel 1 Floodlit Basketball Court (Outdoor, Capacity: 20)
4. `FAC-VOL-01`: Sand Volleyball Court South Wing (Outdoor, Capacity: 16)
5. `FAC-BAD-01`: Indoor Badminton Arena - Court A (Indoor, Capacity: 8)
6. `FAC-BAD-02`: Indoor Badminton Arena - Court B (Indoor, Capacity: 8)
7. `FAC-TT-01`: Olympic Table Tennis Hall - Table 1 (Indoor, Capacity: 6)
8. `FAC-TT-02`: Olympic Table Tennis Hall - Table 2 (Indoor, Capacity: 6)
9. `FAC-GYM-01`: Main Student Gymnasium & Fitness Center (Indoor, Capacity: 45)
10. `FAC-SQU-01`: Squash Court Alpha (Indoor, Capacity: 4)
11. `FAC-BIL-01`: Billiards & Snooker Recreation Lounge (Recreational, Capacity: 10)
12. `FAC-REC-01`: Student Union Indoor Games Hall (Recreational, Capacity: 25)

---

### 2. Operating Schedules & Dynamic Availability

Each facility maintains a day-of-week operating matrix (`facility_operating_schedules`) defining:
- `day_of_week`: 0 (Monday) through 6 (Sunday)
- `opening_time`: Default `06:00`
- `closing_time`: Default `22:00`
- `slot_duration_minutes`: Typically 60 minutes
- `max_concurrent_bookings`: Default 1 for courts, up to 10 for gyms and rec rooms
- `is_operational`: Boolean flag for scheduled dark days

#### Availability Calculation Engine:
The service endpoint `GET /api/v1/sports/facilities/{id}/availability?target_date=YYYY-MM-DD`:
1. Looks up the day of week for `target_date`.
2. Retrieves the operational schedule for that day.
3. Checks for active full-day or partial-day facility closures in `facility_closure_schedules`.
4. Synthesizes standard 1-hour slots from `opening_time` to `closing_time`.
5. For each slot, queries confirmed/approved bookings in `sports_facility_bookings`.
6. Returns an availability array marking each hourly slot as `Available`, `Booked`, or `Closed_Maintenance`.
