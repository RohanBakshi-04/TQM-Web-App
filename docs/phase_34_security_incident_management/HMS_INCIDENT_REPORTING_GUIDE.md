# HMS Incident Reporting Guide & Intake Protocols

## 1. Stakeholder Reporting Access
Any authenticated institutional stakeholder can submit an incident report:
- **Residents / Students**: Via the Resident Self-Service Portal.
- **Security Guards / Gate Officers**: Via Gate Command Terminals.
- **Wardens / Assistant Wardens**: Via the Warden Operations Portal.
- **Facilities & Maintenance Crew**: Via the Maintenance Dashboard.
- **Administrative Personnel**: Via Enterprise Central Management.

---

## 2. Intake Classifications & Configurable Categories
Incidents are grouped into four primary categories:
1. **Security Incidents**:
   - `SEC-THEFT`: Theft or suspected missing belongings.
   - `SEC-UNAUTH-ENTRY`: Gate trespassing, perimeter breach, unauthorized room entry.
   - `SEC-ALTERCATION`: Physical fight, violent dispute, assault.
   - `SEC-THREAT`: Intimidation, verbal threats, extortion.
   - `SEC-SUSPICIOUS`: Loitering, unidentified reconnaissance, suspicious bags/items.
2. **Hostel Operational Incidents**:
   - `OPS-FIRE-SMOKE`: Smoke sighting, minor fire hazard, scorched wiring.
   - `OPS-ELECTRICAL`: Sparking switches, exposed high-voltage wiring, breaker trips.
   - `OPS-WATER-LEAK`: Pipe burst, major flooding, sewage backup.
   - `OPS-INFRA-FAIL`: Ceiling plaster fall, railing breakage, structural fissure.
3. **Student Welfare & Conduct**:
   - `WEL-HARASSMENT`: Sexual harassment, stalking, hostile intimidation (Confidential).
   - `WEL-BULLYING`: Intimidation, emotional abuse, cyberbullying.
   - `WEL-RAGGING`: Statutory anti-ragging complaints (Mandatory Statutory Escalation).
4. **Emergency Incidents**:
   - `EMG-MEDICAL`: Acute trauma, unconsciousness, severe illness.
   - `EMG-EVACUATION`: Fire alarm triggered, building evacuation.

---

## 3. Confidential & Anonymous Reporting Protocols
- **Anonymous Reporting**: Reporters may toggle `anonymous_reporting = true`. The system logs minimal user auditing without displaying the reporter's identity on operational incident views.
- **Confidential Flag (`is_confidential = true`)**:
  - Automatically enabled for Harassment and Ragging.
  - Case visibility is restricted strictly to Super Admin (1), Chief Warden (2), Security Director (3), the reporter, and the formally assigned investigator.
  - Normal staff, peer wardens, and other students receive `403 Forbidden`.

---

## 4. Minimum Necessary Data Standard
Reporters are never forced to supply unverified personal identifiers or accusatory declarations:
- Mandatory: Title, Category, Description, Specific Location, Observed Incident Time.
- Optional: Involved Persons, Suspects, Photographs, Witnesses.
- The system generates an immutable UUID (`UUID-INC-...`) and sequential reference (`INC-YYYYMM-XXXX`).
