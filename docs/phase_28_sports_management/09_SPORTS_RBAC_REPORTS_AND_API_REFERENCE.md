# Module 4.13: Sports RBAC, Operational Reports & API Reference
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Role-Based Access Control (RBAC) Permissions

The module registers **31 granular permissions** under the `sports.*` namespace, assigned across key institutional roles:

| Permission Name | Super Admin (1) | Hostel Admin (2) | Sports Coordinator (59) | Warden (3) | Student (5) |
|---|:---:|:---:|:---:|:---:|:---:|
| `sports.facilities.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.facilities.create` | Yes | Yes | Yes | Yes | No |
| `sports.facilities.update` | Yes | Yes | Yes | Yes | No |
| `sports.facilities.delete` | Yes | No | No | No | No |
| `sports.activities.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.activities.create` | Yes | Yes | Yes | No | No |
| `sports.schedules.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.schedules.manage` | Yes | Yes | Yes | Yes | No |
| `sports.closures.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.closures.manage` | Yes | Yes | Yes | Yes | No |
| `sports.bookings.view` | Yes | Yes | Yes | Yes | Yes (Self) |
| `sports.bookings.submit` | Yes | Yes | Yes | Yes | Yes |
| `sports.bookings.approve` | Yes | Yes | Yes | Yes | No |
| `sports.bookings.cancel` | Yes | Yes | Yes | Yes | Yes (Self) |
| `sports.checkin.verify` | Yes | Yes | Yes | Yes | No |
| `sports.equipment.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.equipment.manage` | Yes | Yes | Yes | Yes | No |
| `sports.equipment.issue` | Yes | Yes | Yes | Yes | No |
| `sports.equipment.return_verify` | Yes | Yes | Yes | Yes | **BLOCKED (SOD)** |
| `sports.clubs.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.clubs.manage` | Yes | Yes | Yes | Yes | No |
| `sports.memberships.view` | Yes | Yes | Yes | Yes | Yes (Self) |
| `sports.memberships.enroll` | Yes | Yes | Yes | Yes | Yes |
| `sports.teams.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.teams.manage` | Yes | Yes | Yes | Yes | No |
| `sports.tournaments.view` | Yes | Yes | Yes | Yes | Yes |
| `sports.tournaments.manage` | Yes | Yes | Yes | Yes | No |
| `sports.tournaments.register` | Yes | Yes | Yes | Yes | Yes |
| `sports.matches.score_update` | Yes | Yes | Yes | No | No |
| `sports.inspections.conduct` | Yes | Yes | Yes | Yes | No |
| `sports.dashboard.view` | Yes | Yes | Yes | Yes | Yes |

---

### 2. The 20 Operational Reports

The module provides 20 specialized reports callable via `GET /api/v1/sports/reports/{report_name}`:

1. `sports_facility_register`: Complete list of sports & recreational venues with capacities, hourly rates, and status.
2. `facility_availability_report`: Real-time booking slots and operating hours across days of the week.
3. `facility_booking_register`: Detailed chronological booking ledger with user and student details.
4. `daily_booking_schedule`: Date-indexed daily timetable of confirmed court and ground reservations.
5. `weekly_facility_utilization`: Aggregate bookings count and utilization percentages per facility.
6. `monthly_facility_utilization`: Longitudinal 30-day facility demand and peak slot analysis.
7. `pending_booking_approvals`: Queue of reservations requiring supervisor approval.
8. `cancelled_booking_report`: Audit log of user cancellations with recorded cancellation reasons.
9. `no_show_report`: Bookings where turn-out was not logged during the booked slot.
10. `equipment_register`: Complete equipment inventory register with total and available stock.
11. `equipment_issue_return_report`: Chronological issuance logs with condition transitions.
12. `damaged_equipment_report`: Equipment returned with damaged condition, repair notes, and fines.
13. `sports_membership_register`: Directory of active student club members with dues status.
14. `sports_participation_report`: Participation frequency across clubs and activities.
15. `sports_team_register`: List of athletic teams, competing categories, and team captains.
16. `tournament_registration_report`: Team registrations across all scheduled tournaments.
17. `tournament_results`: Match fixtures with set scores, outcomes, and declared winners.
18. `facility_inspection_report`: Safety inspection logs with cleanliness, equipment, and surface scores.
19. `facility_maintenance_register`: Facility closure logs specifically tagged for maintenance.
20. `facility_revenue_report`: Revenue summaries by facility with integer paise breakdown.

---

### 3. REST API Endpoint Index (`/api/v1/sports`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/facilities` | List sports & recreation facilities |
| `GET` | `/facilities/{id}` | Get facility by ID |
| `POST` | `/facilities` | Register new facility |
| `PUT` | `/facilities/{id}` | Update facility details |
| `GET` | `/activities` | List sports activities |
| `GET` | `/activities/{id}` | Get activity details |
| `POST` | `/activities` | Create sports activity |
| `GET` | `/facilities/{id}/schedules` | Get 7-day operating schedules |
| `GET` | `/facilities/{id}/availability` | Get dynamic hourly availability |
| `POST` | `/closures` | Schedule maintenance/weather closure |
| `POST` | `/bookings` | Reserve a facility slot |
| `GET` | `/bookings` | List facility reservations |
| `GET` | `/bookings/{id}` | Get reservation details |
| `PUT` | `/bookings/{id}/action` | Approve, reject, or cancel booking |
| `POST` | `/checkin` | Check in to booked venue |
| `POST` | `/checkout/{checkin_id}` | Check out of booked venue |
| `GET` | `/equipment` | List equipment items in inventory |
| `POST` | `/equipment` | Register new equipment item |
| `POST` | `/issuances` | Issue equipment to student/user |
| `POST` | `/issuances/{id}/return` | Return equipment (SOD enforced) |
| `GET` | `/issuances` | List equipment issuance logs |
| `GET` | `/clubs` | List student sports clubs |
| `GET` | `/clubs/{id}` | Get club details |
| `POST` | `/clubs` | Register new sports club |
| `POST` | `/memberships` | Enroll membership in sports club |
| `GET` | `/memberships` | List club memberships |
| `GET` | `/teams` | List sports teams |
| `GET` | `/teams/{id}` | Get team details and squad roster |
| `POST` | `/teams` | Create sports team |
| `POST` | `/teams/{id}/members` | Add player to team roster |
| `GET` | `/tournaments` | List sports tournaments |
| `GET` | `/tournaments/{id}` | Get tournament with teams & fixtures |
| `POST` | `/tournaments` | Create sports tournament |
| `POST` | `/tournaments/{id}/register` | Register team for tournament |
| `POST` | `/matches` | Schedule match fixture |
| `PUT` | `/matches/{id}/score` | Record official match score |
| `POST` | `/inspections` | Submit safety inspection report |
| `GET` | `/inspections` | List facility safety inspection logs |
| `GET` | `/dashboard/metrics` | Real-time executive dashboard metrics |
| `GET` | `/reports/{report_name}` | Run one of the 20 operational reports |
