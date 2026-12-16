# Module 4.13: Sports Clubs, Teams & Roster Management Manual
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Student Sports Clubs & Governance

Sports clubs facilitate voluntary student athletic engagement, weekly practices, and fitness coaching.

#### Seeded Baseline Clubs:
1. `Hostel Premier Cricket Club` (`CLUB-CRK-01`): Practice net sessions and intra-campus weekend matches.
2. `University Badminton Aces` (`CLUB-BAD-01`): Competitive singles and doubles training.
3. `Hostel United Football Club` (`CLUB-FTB-01`): 11-a-side training and fitness bootcamps.
4. `Campus Table Tennis Guild` (`CLUB-TT-01`): Speed, reflex drills, and ping-pong leagues.
5. `Hostel Powerlifting & Fitness Club` (`CLUB-GYM-01`): Strength training, form workshops, and nutrition guidance.

#### Club Enrollment Workflow:
- Endpoint: `POST /api/v1/sports/memberships`
- Students submit application with start/end validity dates.
- Membership fee in integer paise is recorded.

---

### 2. Athletic Teams & Squad Rosters

Competitive teams represent hostels or the university across official tournaments:

#### Team Categories:
- `Inter_Hostel`: Teams competing for the annual Hostel Inter-Hostel Trophy.
- `Institutional`: University varsity squad competing in state and national inter-collegiate championships.
- `Intramural`: Floor or departmental squads competing in weekend recreational leagues.
- `Club`: Official tournament representation of registered student clubs.

#### Squad Roster Management:
- **API Endpoint**: `POST /api/v1/sports/teams/{team_id}/members`
- Captures: `student_id`, `jersey_number`, `position_name` (e.g., "Opening Batsman", "Center Forward", "Singles Specialist"), and team `role` (`Captain`, `Vice_Captain`, `Player`, `Reserve`).
