# Module 4.13: Sports, Recreation & Facility Booking Management Architecture Manual
## Enterprise Edition v2.4.0 — Phase 28/60 (Course: BBAT104 TQM)

---

### 1. Executive Summary & Objective

The **Sports, Recreation & Facility Booking Management Module** (Module 4.13 / Phase 28) establishes an institutional-grade sports administration, recreation governance, and facility reservation ecosystem for the Hostel Management System (HMS). Designed in alignment with **Total Quality Management (TQM)** principles under Course BBAT104, this module delivers zero-defect scheduling, concurrency-safe facility reservations, closed-loop equipment inventory control, and structured athletic event coordination.

#### Core Objectives:
1. **Zero-Defect Facility Scheduling**: Prevent double-booking, over-capacity reservations, and scheduling conflicts across all campus athletic and recreational venues through atomic, concurrency-safe database constraints.
2. **Dynamic Slot Availability**: Support granular operating schedules (Monday–Sunday) and dynamic hourly slot availability calculation accounting for active maintenance and weather closures.
3. **Closed-Loop Equipment Tracking**: Manage the end-to-end lifecycle of sports equipment with strict Separation of Duties (SOD) prohibiting students from self-approving or self-verifying equipment returns.
4. **Athletic Governance & Development**: Support multi-tier student sports clubs, inter-hostel and institutional teams, player rosters, and tournament championship tracking.
5. **Operational Health & Safety**: Conduct periodic facility safety inspections that automatically trigger maintenance closures when hazardous conditions are observed.

---

### 2. Domain Model & Relational Architecture

The module introduces 14 dedicated relational tables and augments 3 pre-existing tables to maintain 100% backward compatibility with legacy operations:

```mermaid
erDiagram
    SPORTS_FACILITIES ||--o{ FACILITY_OPERATING_SCHEDULES : has
    SPORTS_FACILITIES ||--o{ FACILITY_CLOSURE_SCHEDULES : undergoes
    SPORTS_FACILITIES ||--o{ SPORTS_FACILITY_BOOKINGS : hosts
    SPORTS_FACILITIES ||--o{ FACILITY_INSPECTIONS : inspected_by
    SPORTS_FACILITIES ||--o{ SPORTS_EQUIPMENT : stores
    SPORTS_ACTIVITIES ||--o{ SPORTS_FACILITY_BOOKINGS : specifies
    SPORTS_FACILITY_BOOKINGS ||--o{ FACILITY_CHECKINS : verifies
    SPORTS_EQUIPMENT ||--o{ SPORTS_EQUIPMENT_ISSUANCES : loaned_as
    SPORTS_CLUBS ||--o{ SPORTS_MEMBERSHIPS : enrolls
    SPORTS_CLUBS ||--o{ SPORTS_TEAMS : forms
    SPORTS_TEAMS ||--o{ SPORTS_TEAM_MEMBERS : rosters
    SPORTS_TOURNAMENTS ||--o{ TOURNAMENT_TEAM_REGISTRATIONS : registers
    SPORTS_TOURNAMENTS ||--o{ TOURNAMENT_MATCHES : schedules
```

#### Database Tables Overview:
1. `sports_facilities`: Venue registry detailing codes, names, categories (Outdoor, Indoor, Recreational), capacities, operating hours, policies, hourly rates in paise, and supervision flags.
2. `facility_operating_schedules`: Day-of-week operating matrices defining open/close times, slot durations, and concurrent booking thresholds.
3. `facility_closure_schedules`: Temporary or scheduled closures for preventive maintenance, weather alerts, or private university events.
4. `sports_activities`: Authorized sports and fitness activities linked to required facility types, participant bounds, and equipment prerequisites.
5. `sports_facility_bookings`: Enhanced legacy booking table supporting advance reservations, approval workflows, and status tracking.
6. `facility_checkins`: Physical turnout tracking verifying booking attendance via reception desk or QR code scans.
7. `sports_equipment`: Augmented equipment inventory with condition ratings, serial tracking, and fixed asset linkages.
8. `sports_equipment_issuances`: Checkout records tracking borrower, issue condition, due dates, return conditions, and fines.
9. `sports_clubs`: Registered student sports clubs with faculty advisors, student leadership, and annual dues.
10. `sports_memberships`: Student club enrollment records with valid date ranges and fee settlement tracking.
11. `sports_teams`: Athletic squads categorized by competition level (Inter-Hostel, Institutional, Intramural, Club).
12. `sports_team_members`: Squad rosters with jersey numbers, player positions, and captaincy indicators.
13. `sports_tournaments`: Competitive championships with registration deadlines, team limits, and formats (Knockout, League).
14. `tournament_team_registrations`: Verified team entries in active tournaments.
15. `tournament_matches`: Tournament fixtures, dates, venues, participating teams, referee assignments, and set scores.
16. `facility_inspections`: Quality and safety inspection audits grading cleanliness, equipment condition, and surface integrity.
17. `sports_audit_logs`: Immutable audit trails logging every administrative and booking action.

---

### 3. TQM Quality & Concurrency Standards

- **Poka-Yoke (Mistake Proofing)**: Bookings during maintenance closures or overlapping confirmed slots are rejected atomically before any state modification.
- **Separation of Duties (SOD)**: While students have self-service booking privileges, equipment returns must be validated and accepted by authorized sports staff.
- **Financial Precision**: All monetary values (facility hourly rates, club membership dues, equipment fines) are stored in authoritative integer paise ($1\text{ INR} = 100\text{ paise}$).
- **Referential Integrity**: 100% foreign key enforcement with strict ON DELETE constraints guaranteeing zero orphan records across the 452-table enterprise schema.
