# HMS Emergency Accountability & Multi-Stakeholder Roll-Call Guide

## 1. Executive Overview & Purpose
Accurate occupant accountability is the foremost life safety imperative during building evacuations. Emergency responders cannot conclude search and rescue operations or declare an "all-clear" without an exhaustive, verified headcount reconciling every individual known to be in the building.

The **Emergency Accountability System** cross-references three distinct data sources dynamically:
1. **Resident Student Cohort**: The active 250 allocated students from `students`, `room_allocations`, and `rooms`.
2. **On-Duty Workforce**: Active hostel wardens, security personnel, maintenance crews, and mess workers rostered on duty.
3. **Registered Visitors & Contractors**: Current non-resident visitors checked into the hostel with active gate passes (`visitor_logs` where `status = 'Checked_In'`).

---

## 2. Dynamic Roll-Call Roster Reconciliation
When an evacuation is triggered or roll-call is initiated:
```
POST /api/v1/emergency-management/emergencies/{emergency_id}/reconcile-accountability
```
The system performs automated ingestion:
- Populates `emergency_accountability_records` with expected occupants.
- Sets initial `accountability_status = 'Expected'` and `expected_status = 'Expected_Inside'`.
- Preserves referential integrity without duplicating user or student profiles.

---

## 3. Assembly Point Roll-Call Verification Workflow
At designated assembly zones, Evacuation Marshals verify individuals using multiple intake modalities:
1. **Digital QR Code Scan**: Scanning the resident's Digital Student Pass or Visitor Pass from their mobile screen or physical card.
2. **Manual Roster Search**: Rapid search by name, student roll number, or assigned room number.
3. **Assistance Team Verification**: Dedicated evacuation marshals confirm clearance of persons on the Assistance Registry.
4. **Self-Report Verification**: Occupants mark themselves safe via the HMS resident mobile portal.

### Status Classifications:
- `Present_Verified`: Individual physically verified safe at designated assembly point.
- `Absent_Confirmed_Safe`: Student confirmed on approved leave, official outpass, or verified outside premises prior to incident.
- `Missing_Unaccounted`: Individual expected inside building whose safety is unverified. These names are immediately escalated to the Incident Commander and Municipal Search & Rescue teams.
- `Requires_Assistance`: Individual located who requires immediate medical triage or stretcher transfer.

---

## 4. Persons Requiring Assistance Registry
Students or staff with temporary injuries (e.g. fractured leg on crutches) or permanent mobility/sensory limitations are registered in the **Persons Requiring Assistance Registry** (`emergency_assistance_registry`).

### Operating Safeguards:
- **Designated Evacuation Buddy / Marshal**: Every registered individual is paired with an on-duty warden or security officer.
- **Priority Evacuation Tiering**: Assigned `Priority_1` (immediate escort / evacuation chair required) or `Priority_2` (monitored slow egress).
- **Medical Privacy Guard**: Disability notes and medical details are restricted from general dashboards and accessible only during active emergency deployments.
