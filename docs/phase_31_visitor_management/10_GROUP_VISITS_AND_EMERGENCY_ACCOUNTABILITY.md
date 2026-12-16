# Group Visits & Emergency Accountability Technical Manual

## 1. Group Visits & Event Delegations
For large campus events (conferences, sports tournaments, academic symposia, school excursions), registering visitors individually creates unmanageable bottlenecks. The Group Visit subsystem (`group_visits`, `group_visit_attendees`) allows bulk roster scheduling (`GRP-YYYYMMDD-XXXX`).

```mermaid
flowchart TD
    A[Event Lead Submits Group Schedule & Attendee Roster] --> B[Warden / Host Approves Headcount]
    B --> C[Delegation Arrives at Campus Gate]
    C --> D[Security Desk Conducts Fast Attendee Check-In]
    D --> E[Increment group_visits.actual_headcount]
    E --> F[Transition Event Status to Active_Inside]
```

## 2. Emergency Visitor Accountability Live Snapshot
In campus emergencies (fire, earthquake, civil unrest, evacuation order), the institution must account for every non-resident currently inside the perimeter.

```mermaid
flowchart TD
    A[Emergency Alarm / Fire Drill Triggered] --> B[Officer Calls POST /api/v1/visitors/emergency/snapshot]
    B --> C[Query Active Passes: pass_status = Checked_In]
    B --> D[Query Active Contractors: exit_time IS NULL]
    B --> E[Query Uncollected Delivery Personnel]
    B --> F[Query Active Group Attendees]
    C --> G[Aggregate Grand Total Inside Campus]
    D --> G
    E --> G
    F --> G
    G --> H[Create Snapshot Record: EMG-VIS-YYYYMMDD-XXXX]
    H --> I[Export Emergency Roll-Call Manifest for Fire Fighters]
```

## 3. Snapshot Data Completeness
- `data_completeness_rating`: Marked `Complete_Verified` when all gate sensor feeds and logs are synced, or `Partial_Records_Pending` if network partitions exist during disaster.
- Full details JSON captures granular counts per hostel quad, gate, and zone for rapid rescue prioritization.
