# Multi-Tenant REST API Documentation
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Overview & Authentication
All Multi-Tenancy endpoints are exposed under `/api/v1/tenancy/`.  
Access requires an HTTP Bearer JWT token in the `Authorization` header.  
Super Admins may supply the optional header `X-Institution-ID: {id}` to explicitly switch tenant context.

---

### 2. Complete Endpoint Catalog (15 Endpoints)

#### 1. `GET /api/v1/tenancy/context`
- **Summary**: Resolves and returns current active tenant context.
- **Roles**: All authenticated roles.
- **Response**: `200 OK` -> `TenantContextResponse` (`user_id`, `institution_id`, `campus_id`, `roles`, `is_super_admin`).

#### 2. `GET /api/v1/tenancy/institutions`
- **Summary**: List institutions with aggregated operational telemetry (campuses, hostels, capacity, occupied beds, students).
- **Roles**: `Super Admin`, `Institutional Admin`.
- **Response**: `200 OK` -> `List[InstitutionResponse]`.

#### 3. `POST /api/v1/tenancy/institutions`
- **Summary**: Onboard a new educational institution.
- **Roles**: `Super Admin`.
- **Request Body**: `InstitutionCreateRequest`.
- **Response**: `201 Created` -> `InstitutionResponse`.
- **Errors**: `409 Conflict` (duplicate code or name).

#### 4. `GET /api/v1/tenancy/institutions/{id}`
- **Summary**: Retrieve detailed metadata and telemetry for a specific institution.
- **Roles**: `Super Admin`, `Institutional Admin` (own institution).
- **Response**: `200 OK` -> `InstitutionResponse`.
- **Errors**: `404 Not Found`.

#### 5. `PUT /api/v1/tenancy/institutions/{id}`
- **Summary**: Update institutional profile and legal details.
- **Roles**: `Super Admin`, `Institutional Admin` (own institution).
- **Request Body**: `InstitutionUpdateRequest`.
- **Response**: `200 OK` -> `InstitutionResponse`.

#### 6. `PATCH /api/v1/tenancy/institutions/{id}/status`
- **Summary**: Transition institution lifecycle state (Draft -> Active -> Suspended -> Archived).
- **Roles**: `Super Admin`.
- **Request Body**: `{"status": "Suspended", "reason": "Audit review"}`.
- **Errors**: `400 Bad Request` if pre-flight readiness audit fails.

#### 7. `GET /api/v1/tenancy/institutions/{id}/readiness`
- **Summary**: Pre-flight audit checking for active residents, unpaid fees, open complaints, or staff before deactivation.
- **Roles**: `Super Admin`, `Institutional Admin`.
- **Response**: `200 OK` -> `LifecycleReadinessCheck` (`can_suspend`, `blockers`, `active_students_count`).

#### 8. `GET /api/v1/tenancy/campuses`
- **Summary**: List campuses optionally filtered by `institution_id`.
- **Roles**: All administrative roles.
- **Response**: `200 OK` -> `List[CampusResponse]`.

#### 9. `POST /api/v1/tenancy/campuses`
- **Summary**: Provision a new campus under an institution.
- **Roles**: `Super Admin`, `Institutional Admin`.
- **Request Body**: `CampusCreateRequest`.
- **Response**: `201 Created` -> `CampusResponse`.

#### 10. `GET /api/v1/tenancy/hostels`
- **Summary**: List hostels with campus and institution linkages.
- **Roles**: All administrative roles.
- **Response**: `200 OK` -> `List[HostelResponse]`.

#### 11. `POST /api/v1/tenancy/hostels`
- **Summary**: Provision a new hostel facility with hierarchy validation.
- **Roles**: `Super Admin`, `Institutional Admin`.
- **Request Body**: `HostelCreateRequest`.
- **Errors**: `400 Bad Request` (Hierarchy Mismatch if campus doesn't belong to institution).

#### 12. `GET /api/v1/tenancy/hierarchy`
- **Summary**: Retrieve full 7-tier infrastructure tree (Institution -> Campus -> Hostel -> Building -> Floor -> Room -> Bed).
- **Roles**: All administrative roles.
- **Response**: `200 OK` -> `List[HierarchyNode]`.

#### 13. `POST /api/v1/tenancy/transfers`
- **Summary**: Initiate a controlled student or staff transfer.
- **Roles**: `Super Admin`, `Institutional Admin`, `Chief Warden`, `Hostel Warden`.
- **Request Body**: `TransferInitiationRequest`.
- **Response**: `201 Created` -> `TransferResponse`.

#### 14. `POST /api/v1/tenancy/transfers/{id}/review`
- **Summary**: Review and approve/reject transfer request with atomic bed state transition.
- **Roles**: `Super Admin`, `Institutional Admin`, `Chief Warden`.
- **Request Body**: `{"status": "Approved", "remarks": "Approved"}`.
- **Response**: `200 OK` -> `TransferResponse`.

#### 15. `GET /api/v1/tenancy/analytics/comparative`
- **Summary**: Cross-entity comparative analytics (occupancy, fees, complaints, maintenance).
- **Query Params**: `entity_type=institution|campus|hostel`.
- **Roles**: `Super Admin`, `Institutional Admin`.
- **Response**: `200 OK` -> `ComparativeAnalyticsResponse`.
