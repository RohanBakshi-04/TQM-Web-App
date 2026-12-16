# Multi-Campus Operations & Management Guide
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Overview & Operational Scope
In modern educational ecosystems, a single institution frequently spans multiple independent campuses (e.g., North Campus, South Campus, City Annex, International Center). The HMS Enterprise Edition treats campuses as independent operational centers while preserving institutional policy coherence.

---

### 2. Campus Model & Capabilities

Each campus entity encapsulates:
- **Parent Institution Link**: Strict foreign key relationship to an active institution.
- **Geographic Attributes**: Physical location, regional zone, city, state, postal code.
- **Operational Metrics**: Total capacity ceiling, active enrolled residents, building count.
- **Campus-Level Policies**: Specific curfew hours, gate pass authorization chains, local emergency contacts.

---

### 3. Campus Provisioning & Validation Workflow

1. **Authorization**: Only `Super Admin` or `Institutional Admin` (for their own institution) can provision campuses.
2. **API Endpoint**: `POST /api/v1/tenancy/campuses`
3. **Poka-Yoke Validation**:
   - The specified `institution_id` must exist and be in `Active` status.
   - Campus code must be unique within the institution.
   - Capacity ceiling must be a positive integer matching zoning clearances.

---

### 4. Cross-Campus Operations & Scoping

- **Campus Director Dashboard**: Automatically filters statistics, alerts, rosters, and finances to the assigned campus.
- **Hostel Assignment Rules**: Hostels provisioned under a campus inherit the geographic and security parameters of that campus.
- **Campus Readiness Audit**: Similar to institutional audits, `GET /api/v1/tenancy/campuses/{id}/readiness` validates that no students remain housed before a campus is suspended.

---

### 5. Multi-Campus Baseline in HMS 2.4.0

Currently, the primary institution (`University College of Engineering`) manages 4 active campuses:
1. **North Campus** (`NC-01`): Primary residential hub housing Tagore and Sarojini hostels.
2. **South Campus** (`SC-02`): Engineering and sciences living quarters housing Teresa hostel.
3. **East Extension Campus** (`EC-03`): Research scholars and postgraduate residences.
4. **West Extension Campus** (`WEC-04`): Sports and athlete accommodation annex.

Secondary institution (`Apex Institute of Technology & Sciences`) operates:
1. **Apex Technology Campus** (`ATC-01`): High-tech residential cluster housing Kalam Hostel.
