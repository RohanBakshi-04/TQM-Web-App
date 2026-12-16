# Module 4.13: Tournaments, Match Fixtures & Scoring Guide
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Tournament Creation & Registration Engine

Championships and athletic leagues are configured with registration deadlines, team capacity thresholds, entry fees in paise, and official tournament rules.

#### Tournament Formats:
- `Knockout`: Single-elimination bracket where losers are eliminated and winners advance.
- `League`: Round-robin format where all teams play each other; rankings determined by points.
- `Group_Plus_Knockout`: Group stage round-robin followed by semi-finals and championship final.

#### Team Registration:
- **API Endpoint**: `POST /api/v1/sports/tournaments/{id}/register`
- **Capacity Validation**: Automatically validates that current registrations do not exceed `max_teams`. If registration deadline has passed or tournament is full, the request is rejected with HTTP 400.

---

### 2. Match Fixture Scheduling & Official Scoring

1. **Fixture Creation**:
   - **API Endpoint**: `POST /api/v1/sports/matches`
   - Links: `tournament_id`, `round_name` (e.g. "Quarter Final 1", "Semi Final 2", "Final"), `match_date`, `match_time`, `venue_facility_id`, `team1_id`, `team2_id`, and assigned `referee_name`.

2. **Official Result & Set Score Submission**:
   - **API Endpoint**: `PUT /api/v1/sports/matches/{id}/score`
   - **Payload**:
     ```json
     {
       "score_team1": "21-18, 21-15",
       "score_team2": "18-21, 15-21",
       "winner_team_id": 1,
       "match_status": "Completed",
       "match_notes": "Straight set victory for Team 1"
     }
     ```
   - Records official set scores, sets `match_status = 'Completed'`, assigns the winning team ID, and logs official audit verification.
