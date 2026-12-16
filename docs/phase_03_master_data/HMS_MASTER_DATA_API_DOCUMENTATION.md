# HMS Enterprise Edition — Master Data Management (MDM) REST API Specification
**Document Reference:** `docs/phase_03_master_data/HMS_MASTER_DATA_API_DOCUMENTATION.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Enterprise API Specification & Integration Reference  
**System Version:** HMS Enterprise Edition 2.4.0  
**Base URL:** `http://localhost:8000/api/v1/mdm`  

---

## 1. Overview & Authentication

All Master Data Management (MDM) endpoints require authentication via standard JWT Bearer tokens:
```http
Authorization: Bearer <access_token>
Content-Type: application/json
```

---

## 2. Endpoints Inventory

| Method | Endpoint | Description | Min Role / Permission |
| :--- | :--- | :--- | :--- |
| `GET` | `/overview` | Aggregated institutional master data metrics | Any authenticated role |
| `GET` | `/hierarchy/tree` | Complete 6-tier facility hierarchy tree | Any authenticated role |
| `GET` | `/academic-years` | List registered academic years | Any authenticated role |
| `POST` | `/academic-years` | Register a new academic year | `super_admin`, `institutional_admin` |
| `POST` | `/academic-years/{id}/activate` | Atomically activate an academic year | `super_admin`, `institutional_admin` |
| `GET` | `/academic-semesters` | List academic semesters (filter by year) | Any authenticated role |
| `POST` | `/academic-semesters` | Register a new academic semester | `super_admin`, `institutional_admin` |
| `GET` | `/academic-programmes` | List degree programmes (filter by dept) | Any authenticated role |
| `POST` | `/academic-programmes` | Register a new academic programme | `super_admin`, `institutional_admin` |
| `GET` | `/designations` | List staff designations & pay bands | Any authenticated role |
| `POST` | `/designations` | Register a new staff designation | `super_admin`, `hostel_admin` |
| `GET` | `/service-catalog` | List facility service catalog entries | Any authenticated role |
| `POST` | `/service-catalog` | Register a service catalog entry | `super_admin`, `maintenance_manager` |
| `POST` | `/duplicates/detect` | Run deterministic & fuzzy duplicate scan | `super_admin`, `institutional_admin` |
| `GET` | `/search` | Cross-cutting search across all master domains | Any authenticated role |

---

## 3. Detailed Endpoint Specifications

### 3.1 GET `/api/v1/mdm/overview`
Retrieves institutional capacity metrics and active master references.
- **Response `200 OK`:**
```json
{
  "institution_name": "Central University Residential System",
  "active_academic_year": {
    "id": 1,
    "code": "AY-2026-27",
    "name": "Academic Year 2026-2027",
    "start_date": "2026-07-01",
    "end_date": "2027-06-30",
    "is_active": true
  },
  "facilities": {
    "total_campuses": 3,
    "total_hostels": 4,
    "total_buildings": 3,
    "total_floors": 4,
    "total_rooms": 166,
    "total_beds": 321,
    "occupied_beds": 250,
    "available_beds": 71
  },
  "operational": {
    "total_departments": 17,
    "total_programmes": 5,
    "total_designations": 10,
    "total_services": 6
  }
}
```

### 3.2 GET `/api/v1/mdm/hierarchy/tree`
Returns the 6-tier facility tree (`Institution -> Campus -> Hostel -> Building -> Floor -> Room -> Bed`).
- **Response `200 OK`:**
```json
{
  "institution": "Central University Residential System",
  "total_campuses": 3,
  "tree": [
    {
      "id": 1,
      "code": "NC",
      "name": "North Campus",
      "hostels": [
        {
          "id": 1,
          "code": "RTH",
          "name": "Rabindranath Tagore Hostel",
          "gender_allowed": "Male",
          "buildings": [
            {
              "id": 1,
              "code": "AB",
              "name": "Aryabhata Block",
              "floors": [
                {
                  "id": 1,
                  "floor_number": 1,
                  "name": "First Floor",
                  "rooms_count": 45,
                  "beds_count": 90
                }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

### 3.3 POST `/api/v1/mdm/academic-years/{academic_year_id}/activate`
Atomically marks the specified academic year as `is_active = 1` and all others as `is_active = 0`.
- **Response `200 OK`:**
```json
{
  "status": "success",
  "activated_academic_year_id": 1,
  "code": "AY-2026-27",
  "name": "Academic Year 2026-2027",
  "message": "Academic year activated successfully. All operational modules transitioned."
}
```

### 3.4 POST `/api/v1/mdm/duplicates/detect`
Executes duplicate collision detection for an entity type.
- **Request Body:**
```json
{
  "entity_type": "students",
  "similarity_threshold": 0.85
}
```
- **Response `200 OK`:**
```json
{
  "entity_type": "students",
  "similarity_threshold": 0.85,
  "total_records_scanned": 250,
  "suspected_duplicates": []
}
```

### 3.5 GET `/api/v1/mdm/search?query=plumb`
Executes indexed full-domain query across students, facilities, staff, designations, and services.
- **Response `200 OK`:**
```json
{
  "query": "plumb",
  "count": 2,
  "results": [
    {
      "entity_type": "designation",
      "id": 2,
      "identifier": "PLUMB",
      "title": "Maintenance Plumber",
      "subtitle": "Trade: Plumbing • Pay Band: B2"
    },
    {
      "entity_type": "service",
      "id": 1,
      "identifier": "PLUMB-01",
      "title": "Pipe Leakage & Tap Repair",
      "subtitle": "Trade: Plumbing • Default SLA: 4 Hours"
    }
  ]
}
```
