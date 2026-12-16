# Route Planning, Trip Scheduling & Passenger Manifest Guide
## Algorithmic Capacity Management & Real-Time Dispatch Protocols (Module 4.10)

---

### 1. Route Sequencing & Stop Networks

Routes form the arterial backbone of campus transit:
- **Ordered Stop Sequence**: Routes contain an ordered list of stops (`stop_order = 1, 2, ... N`), each defined with:
  - Latitude and Longitude coordinates.
  - Pickup/dropoff capability flags.
  - Scheduled arrival time offset in minutes relative to the origin departure time.
- **Planned Metrics**: Total route distance in kilometers and estimated journey duration in minutes are calculated from stop waypoints.
- **Route Capacity**: Hard ceiling on the maximum number of student allocations allowed (`max_capacity`).

---

### 2. Capacity-Constrained Student Allocation

To prevent dangerous overcrowding and ensure seating compliance:
1. When a student applies for route transit via `/api/v1/transport/allocations`, the engine queries existing active allocations:
$$\text{Active Allocations} = \text{COUNT}(\text{allocations where status} \in \{\text{'Approved'}, \text{'Active'}\})$$
2. **Deterministic Capacity Gate**:
   - If $\text{Active Allocations} < \text{Route Max Capacity}$, the allocation is approved, set to `Active`, and a bus pass (`pass_number`) is issued.
   - If $\text{Active Allocations} \ge \text{Route Max Capacity}$, the allocation is automatically routed to `Waitlisted`. No pass is generated until seats open up.

---

### 3. Pre-Trip Inspection & Safety Departure Gate

Safety is enforced as an unbypassable programmatic gate prior to every trip:
```mermaid
stateDiagram-v2
    [*] --> Scheduled
    Scheduled --> Inspection_Pending : Driver Assigned
    Inspection_Pending --> Under_Maintenance : Checklist Failed (Brakes/Tyres)
    Inspection_Pending --> Ready_For_Departure : Checklist Passed
    Ready_For_Departure --> In_Progress : Start Trip (Departure Odometer Logged)
    In_Progress --> Completed : Complete Trip (Arrival Odometer Logged)
    In_Progress --> Interrupted : Breakdown / Accident
```

- **Critical Check Items**:
  - Tyres condition (`Good`, `Fair`, `Worn`, `Critical`)
  - Brakes pressure & pads (`Good`, `Fair`, `Defective`, `Critical`)
  - Headlamps, brake lights, and turn indicators (`Good`, `Partial_Fault`, `Failed`)
  - Seatbelts & rearview mirrors (`Good`, `Faulty`)
  - Emergency kit (First Aid Box, Fire Extinguisher) (`Present`, `Missing_*`)
- **Inspection Failure**: If overall result is `Failed`, trip cannot start. Vehicle transitions to `Under_Maintenance` and dispatches a Prompt 21 corrective work order.

---

### 4. Passenger Manifest & QR Attendance Logging

- **Digital Bus Pass**: Every allocated student receives a unique QR-encoded bus pass payload.
- **Boarding Verification**: As students board, conductors or automated bus terminals scan the pass payload, verifying:
  1. Student active status.
  2. Route alignment and authorized stop.
  3. Valid subscription date window.
- **Attendance Records**: Boarding timestamp is recorded in `transport_trip_passengers`, ensuring parents, wardens, and safety supervisors have visibility into who is on board each vehicle in real time.
