# HMS Enterprise Edition — Occupancy, Vacancy & Roommate Directory
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Scope:** Real-Time Occupancy Analytics, Vacancy Discovery & Privacy-Safe Roommates

---

## 1. Multi-Hierarchy Occupancy Computation
Occupancy in HMS Enterprise Edition is dynamically evaluated across 6 hierarchical levels:
1. **Institution:** Aggregate metric across all campuses.
2. **Campus:** Regional campus facility utilization.
3. **Hostel:** Physical residential hostel complex.
4. **Building / Block:** Individual wings or towers.
5. **Floor:** Floor-level capacity and density.
6. **Room & Bed:** Granular resident placement.

### Utilization Formula
$$\text{Occupancy Rate (\%)} = \left( \frac{\text{Active Occupied Beds}}{\text{Total Operational Capacity}} \right) \times 100$$
Where:
- $\text{Total Beds} = 321$
- $\text{Active Occupied Beds} = 250$ (baseline active cohort)
- $\text{Baseline Occupancy Rate} \approx 77.88\%$
- $\text{Available Beds} = 71$

---

## 2. Occupied vs Reserved Distinction
To prevent reporting distortions:
- **Occupied:** Beds currently inhabited by an active student under a validated room allocation (`room_allocations.allocation_status = 'Active'`).
- **Reserved:** Beds locked for incoming scholars or approved applicants (`beds.status = 'Reserved'`), but not yet physically checked in or converted.
- **Available:** Unoccupied, unreserved beds ready for instant allocation or reservation.
- **Maintenance / Blocked:** Beds taken offline due to active facility work orders.

---

## 3. Privacy-Safe Roommate Directory (GDPR/FERPA Compliant)
Students and resident advisors can view assigned roommates in shared accommodation without exposing sensitive personally identifiable information (PII).

### Permitted Attributes vs Masked Fields
| Exposed to Roommates | Strictly Masked / Omitted |
| :--- | :--- |
| Student Full Name | Password Hashes & Credentials |
| Academic Enrollment Number | Personal Phone Numbers |
| Academic Branch & Year | Personal Email Addresses |
| Bed Designation (e.g. Bed A) | Home Address & Guardian Contacts |
| Physical Check-in Status | Fee Balances & Financial Records |

```json
{
  "room_id": 1,
  "room_number": "101",
  "room_type": "Single",
  "capacity": 1,
  "occupied_count": 1,
  "roommates": [
    {
      "student_id": 1,
      "student_enrollment": "2410301057",
      "student_name": "Aarav Bakshi",
      "branch": "Computer Science & Engineering",
      "year": 2,
      "bed_id": 1,
      "bed_number": "101-A",
      "allocation_id": 1,
      "start_date": "2026-11-01"
    }
  ]
}
```
