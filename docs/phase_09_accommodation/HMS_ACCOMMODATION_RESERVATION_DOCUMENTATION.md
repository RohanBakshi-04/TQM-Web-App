# HMS Enterprise Edition — Room & Bed Reservation Documentation
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Scope:** Room & Bed Reservation Lifecycle, Concurrency Guards & Verification

---

## 1. Executive Summary
The Room & Bed Reservation subsystem provides an enterprise-grade reservation workflow for prospective applicants, incoming cohorts, returning students, and special priority residents. It enforces strict structural and temporal validity rules to guarantee that no bed is double-booked, active allocations are never overwritten, and administrative reviews follow rigid state machine transitions.

---

## 2. Reservation Identification & Formatting
Every reservation generated in the system is assigned an immutable, collision-resistant identifier formatted according to enterprise specification:
$$\text{Reference Format: } \mathbf{HMS-RES-YYYYMM-XXXXXX}$$
Where:
- `HMS-RES-`: System domain namespace identifier.
- `YYYYMM`: Gregorian calendar year and month of creation (e.g. `202611`).
- `XXXXXX`: 6-character uppercase hexadecimal cryptographic nonce.

---

## 3. Reservation Categories
The system supports six distinct reservation categories:
1. **New Admission:** Prospective students admitted through centralized admissions.
2. **Returning Student:** Senior residents re-enrolling for subsequent academic sessions.
3. **Temporary Accommodation:** Short-stay researchers, workshop participants, or guests.
4. **Priority:** Reserved under special talent, merit, sports, or defense quotas.
5. **Special Accommodation:** Residents requiring dedicated accessibility, single rooms, or ground floor proximity.
6. **General:** Standard pool applications.

---

## 4. Nine-State Reservation Lifecycle
The reservation engine implements a deterministic 9-state finite state machine:

```mermaid
stateDiagram-v2
    [*] --> Draft : Create Reservation
    Draft --> Pending_Approval : Submit
    Draft --> Cancelled : Cancel
    Pending_Approval --> Approved : Admin Approve
    Pending_Approval --> Rejected : Admin Reject
    Pending_Approval --> Waitlisted : Overcapacity / Deferred
    Pending_Approval --> Cancelled : Applicant Cancel
    Approved --> Confirmed : Pay / Accept Guarantee
    Approved --> Cancelled : Expire / Decline
    Confirmed --> Converted_to_Allocation : Room Allotment Execution
    Confirmed --> Cancelled : Cancelled with Penalty
    Waitlisted --> Approved : Bed Available Offer
    Waitlisted --> Expired : Queue Expiration
    Draft --> Expired : Past Expiration Date
    Pending_Approval --> Expired : Past Expiration Date
    Approved --> Expired : Past Expiration Date
    Converted_to_Allocation --> [*]
    Rejected --> [*]
    Cancelled --> [*]
    Expired --> [*]
```

---

## 5. Audit Logging & State History
All lifecycle mutations are recorded transactionally into `reservation_status_history`:
- `id`: Primary Key.
- `reservation_id`: Foreign key referencing `room_reservations(id)`.
- `previous_status`: Status prior to state transition.
- `new_status`: Resulting status.
- `reason`: Administrative rationale or system event trigger.
- `changed_by_user_id`: Audit identity of staff or system daemon.
- `created_at`: Timestamp with UTC resolution.

---

## 6. Concurrency Overlap Protection (Poka-Yoke)
To prevent race conditions, the engine executes dual-layer validation before persisting any reservation:
1. **Active Allocation Collision:** Queries `room_allocations` for active tenures overlapping the requested dates.
2. **Reservation Collision:** Queries `room_reservations` for existing `Draft`, `Pending Approval`, `Approved`, or `Confirmed` reservations on the target bed where:
   $$\text{Existing.StartDate} \le \text{Requested.EndDate} \quad \text{AND} \quad (\text{Existing.EndDate} \text{ IS NULL} \;\lor\; \text{Existing.EndDate} \ge \text{Requested.StartDate})$$
Any collision raises an immediate HTTP `409 CONFLICT` with explicit conflict diagnostics.
