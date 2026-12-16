# Visitor Registry & Categorization Technical Manual

## 1. Overview & Architecture
The Centralized Visitor Registry (`visitor_categories`, `visitors`, `visitor_logs`) is the foundational identity and policy engine for Module 4.16 in Hostel Management System Enterprise Edition v2.4.0. It standardizes campus visitor types, enforces category-specific maximum stay durations, operating visiting windows, identity proof verification mandates, and host approval prerequisites.

```mermaid
flowchart TD
    A[Visitor Arrival / Pre-Reg] --> B{Resolve Category}
    B -->|Parents/Guardians| C[Host Approval Required: YES
Max Duration: 8h
Hours: 08:00 - 20:00]
    B -->|Personal Guests| D[Host Approval Required: YES
Max Duration: 4h
Hours: 10:00 - 18:00]
    B -->|Vendors/Suppliers| E[Host Approval Required: YES
Max Duration: 6h
Hours: 08:00 - 18:00]
    B -->|Delivery / Courier| F[Host Approval Required: NO
Max Duration: 1h
Hours: 07:00 - 22:00]
    B -->|Emergency / Govt| G[Immediate Bypass Authorized
24/7 Campus Ingress]
```

## 2. Standard Visitor Categories
1. **PARENTS_GUARDIANS**: Biological or legal guardians visiting residents. Requires host identification and warden sign-off.
2. **STUDENT_RELATIVES**: Siblings and close relatives. Requires host approval.
3. **PERSONAL_GUESTS**: Friends and day guests of students and staff. Restricted to designated visitor lounges.
4. **INSTITUTIONAL_GUESTS**: Visiting VIPs, university dignitaries, council delegates.
5. **ACADEMIC_VISITORS**: Visiting scholars, guest lecturers, thesis examiners.
6. **GOVERNMENT_OFFICIALS**: Municipal inspectors, police, fire safety officials.
7. **VENDORS_SUPPLIERS**: Commercial suppliers delivering to mess, canteen, or campus stores.
8. **DELIVERY_COURIER**: Parcel couriers (Amazon, Flipkart, Swiggy, Zomato, postal).
9. **MAINTENANCE_CONTRACTORS**: External specialized technicians and repair squads.
10. **ALUMNI_VISITORS**: Verified hostel alumni visiting campus facilities.
11. **INTERVIEW_CANDIDATES**: Job or academic admission interviewees.
12. **EMERGENCY_RESPONDERS**: Medical ambulances, fire brigades, law enforcement (zero-delay protocols).

## 3. Database Schema
- Table: `visitor_categories`
  - `id`: INTEGER PRIMARY KEY AUTOINCREMENT
  - `category_code`: TEXT UNIQUE NOT NULL
  - `name`: TEXT NOT NULL
  - `description`: TEXT
  - `requires_host_approval`: INTEGER (0/1)
  - `requires_id_verification`: INTEGER (0/1)
  - `max_stay_hours`: INTEGER NOT NULL DEFAULT 8
  - `allowed_start_time`: TEXT (HH:MM) DEFAULT '08:00'
  - `allowed_end_time`: TEXT (HH:MM) DEFAULT '20:00'
  - `is_active`: INTEGER NOT NULL DEFAULT 1

## 4. API Endpoints
- `GET /api/v1/visitors/categories?active_only=true`: Retrieve active visitor categories.
- `POST /api/v1/visitors/categories`: Create a new custom visitor category (Super Admin / Hostel Admin only).
