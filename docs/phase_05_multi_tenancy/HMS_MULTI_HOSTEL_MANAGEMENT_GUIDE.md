# Multi-Hostel Facility Management Guide
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Overview & Architectural Role
A hostel facility in HMS Enterprise Edition represents the direct residential domain where students reside, meals are served, attendance is marked, and maintenance tasks are executed.

---

### 2. Hostel Entity Attributes & Operational Configuration

Each hostel record manages:
- **Parentage**: Explicit linkage to both `institution_id` and `campus_id`.
- **Gender Policy Enforcement**: Categorized as `Boys`, `Girls`, or `Co-Ed`.
  - Poka-Yoke: Female students cannot be allocated to Boys hostels, and male students cannot be allocated to Girls hostels.
- **Living Category**: `General`, `Deluxe`, `International Scholars`, `Executive PG`.
- **Dining / Mess Model**: `Vegetarian Only`, `Veg and Non-Veg`, `Custom Dietary Choice`.
- **Curfew Rules**: Strict daily curfew timestamp, biometric roll-call deadline, automated SMS/email alert threshold for late arrivals.

---

### 3. Hostel Provisioning & Hierarchy Verification

API Endpoint: `POST /api/v1/tenancy/hostels`

```json
{
  "institution_id": 1,
  "campus_id": 1,
  "name": "Dr. Homi Bhabha Science Hostel",
  "code": "HBH-01",
  "hostel_type": "Boys",
  "category": "General",
  "capacity": 250,
  "curfew_time": "22:15",
  "mess_type": "Veg and Non-Veg"
}
```

**Poka-Yoke Hierarchy Mismatch Check**:
The API automatically queries `SELECT institution_id FROM campuses WHERE id = ?`. If the campus does not belong to the requested institution, the request is rejected with `400 Bad Request: Hierarchy Mismatch: Campus {id} does not belong to Institution {id}`.

---

### 4. Baseline Facilities in HMS 2.4.0

1. **Rabindranath Tagore Boys Hostel** (`RTH-01`): 3 residential floors, 80 single and double rooms, active resident capacity 150.
2. **Sarojini Naidu Girls Hostel** (`SNH-02`): 3 residential floors, 70 rooms, active resident capacity 120.
3. **Mother Teresa Girls Hostel** (`MTH-03`): Modern residential wing, 50 rooms, active resident capacity 100.
4. **Dr. A.P.J. Abdul Kalam Hostel** (`AKH-01`): Under Apex Institute of Technology, 40 rooms, capacity 80.
5. **Treasury Hostel** (`TRH-01`): Specialized annex for visiting scholars and university fellows.

---

### 5. Multi-Hostel Operational Scoping
- **Wardens and Assistant Wardens**: Role-based access automatically scopes attendance roll-calls, room inventory, leave approvals, and complaint handling strictly to their assigned hostel.
- **Roll-Call Automation**: Wardens can load their resident roster in one click, record attendance for all active residents, and flag absentees with automated escalation to parents.
