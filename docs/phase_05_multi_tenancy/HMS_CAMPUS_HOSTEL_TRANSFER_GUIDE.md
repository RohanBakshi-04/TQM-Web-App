# Campus & Hostel Transfer Operations Guide
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Overview & Business Requirements
Students or staff members may require transfers across rooms, hostels, campuses, or institutions due to medical accommodations, disciplinary reallocations, academic department shifts, or campus relocations. The HMS Transfer Protocol enforces a strict 10-step atomic workflow.

---

### 2. Supported Transfer Types
1. **`student_hostel`**: Moving between hostels within the same campus or institution.
2. **`student_campus`**: Moving between different campuses under the same institution.
3. **`student_institution`**: Inter-institutional migration (updates student's `institution_id`).
4. **`bed_swap`**: Direct mutual exchange of beds between two students.
5. **`staff_transfer`**: Reassignment of warden or maintenance worker across facilities.

---

### 3. The 10-Step Institutional Transfer Workflow

```
[1. Request Submitted] ──> [2. Identity Check] ──> [3. Source Active Allocation Verified]
                                                               │
[6. Approval Chain]   <── [5. Gender Policy Check] <── [4. Destination Bed Availability]
         │
         ├── Reject ──> [Status: Rejected] (Source bed preserved, reason logged)
         │
         └── Approve ──> [7. Vacate Old Bed] (Old allocation marked 'Transferred')
                                │
                         [8. Allot New Bed] (New allocation created with Active status)
                                │
                         [9. Update Bed Status] (Target bed marked 'Occupied')
                                │
                         [10. Complete Ledger Entry] (Cryptographic verification recorded)
```

---

### 4. Poka-Yoke Validation Rules

1. **Gender Policy Enforcement**:
   - Transfer of a female student to a `Boys` hostel is rejected immediately with `400 Bad Request`.
   - Transfer of a male student to a `Girls` hostel is rejected immediately with `400 Bad Request`.
2. **Bed Collision Prevention**:
   - The destination bed must have `beds.status = 'Available'`.
   - The destination bed must not have any active row in `room_allocations` (`WHERE allocation_status = 'Active'`). If occupied, rejected with `409 Conflict`.
3. **Outstanding Financial Gate**:
   - Inter-institution transfers require verification that pending fees in the source institution are settled.
4. **Two-Phase Approval**:
   - Wardens or students initiate the transfer (`status: 'Pending'`).
   - Chief Warden or Institutional Admin reviews and executes approval or rejection.

API Endpoints:
- `POST /api/v1/tenancy/transfers`: Initiate transfer request.
- `GET /api/v1/tenancy/transfers`: Query active and historical transfer requests.
- `POST /api/v1/tenancy/transfers/{id}/review`: Approve or reject transfer.
