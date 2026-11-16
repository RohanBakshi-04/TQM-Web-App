# HMS Enterprise Edition 2.4.0 — Complete Admission REST API Reference
**Module**: M2.1 Admission Engine  
**Base Path**: `/api/v1/admissions`  
**Router Code**: `backend/app/routers/admissions.py`  
**Total Verified Endpoints**: 25 Endpoints  

---

## 1. Admission Cycles API

### 1.1 List Admission Cycles
- **Method / Path**: `GET /api/v1/admissions/cycles`
- **RBAC**: Any authenticated staff or public candidates.
- **Query Params**: `institution_id` (int), `status` (str)
- **Response**: `200 OK` — `List[AdmissionCycleResponse]`

### 1.2 Get Cycle Details
- **Method / Path**: `GET /api/v1/admissions/cycles/{cycle_id}`
- **Response**: `200 OK` — `AdmissionCycleResponse`

### 1.3 Create Admission Cycle
- **Method / Path**: `POST /api/v1/admissions/cycles`
- **RBAC**: `super_admin`, `institutional_admin`, `admission_officer`
- **Payload**: `AdmissionCycleCreate`
- **Validation**: Enforces `application_close_date >= application_start_date` and `admission_close_date >= application_close_date`. Returns `400 Bad Request` if violated.

### 1.4 Update Admission Cycle
- **Method / Path**: `PUT /api/v1/admissions/cycles/{cycle_id}`
- **RBAC**: `super_admin`, `institutional_admin`, `admission_officer`
- **Payload**: `AdmissionCycleUpdate`

---

## 2. Applications & Intake API

### 2.1 Submit or Save Application
- **Method / Path**: `POST /api/v1/admissions`
- **RBAC**: Public / Unauthenticated or Authenticated User
- **Payload**: `AdmissionApplicationCreate` (`is_draft: bool`)
- **Response**: `201 Created` — `AdmissionApplicationResponse`

### 2.2 List Applications
- **Method / Path**: `GET /api/v1/admissions`
- **RBAC**: `super_admin`, `institutional_admin`, `admission_officer`, `hostel_clerk`, `chief_warden`
- **Query Params**: `status`, `cycle_id`, `branch`, `academic_year`, `search`
- **Response**: `200 OK` — `List[AdmissionApplicationResponse]`

### 2.3 Get Application Details
- **Method / Path**: `GET /api/v1/admissions/{application_id}`
- **Security**: IDOR protected. Enrolled student can only view their own record.
- **Response**: `200 OK` — `AdmissionApplicationResponse`

### 2.4 Update Application Draft
- **Method / Path**: `PUT /api/v1/admissions/{application_id}`
- **Payload**: `AdmissionApplicationUpdate`

### 2.5 Submit Application Draft
- **Method / Path**: `POST /api/v1/admissions/{application_id}/submit`
- **Response**: `200 OK` — Application status set to `Submitted`.

### 2.6 Withdraw Application
- **Method / Path**: `POST /api/v1/admissions/{application_id}/withdraw`
- **Payload**: `{"reason": str}`

---

## 3. Duplicate Detection & Document Verification API

### 3.1 Check Duplicate Applications
- **Method / Path**: `GET /api/v1/admissions/duplicates/check`
- **Query Params**: `email`, `phone`, `applicant_name`, `exclude_id`
- **Response**: `200 OK` — `DuplicateCheckResponse`

### 3.2 Review Duplicate Flag
- **Method / Path**: `POST /api/v1/admissions/{application_id}/review-duplicate`
- **Payload**: `{"notes": str}`

### 3.3 Upload / Submit Document
- **Method / Path**: `POST /api/v1/admissions/{application_id}/documents`
- **Payload**: `AdmissionDocumentCreate`

### 3.4 List Documents for Application
- **Method / Path**: `GET /api/v1/admissions/{application_id}/documents`
- **Response**: `200 OK` — `List[AdmissionDocumentResponse]`

### 3.5 Verify Document
- **Method / Path**: `POST /api/v1/admissions/documents/{document_id}/verify`
- **Payload**: `AdmissionDocumentVerify` (`verification_status`, `rejection_reason`)

---

## 4. Selection, Offers & Enrollment API

### 4.1 Evaluate Eligibility
- **Method / Path**: `POST /api/v1/admissions/{application_id}/evaluate-eligibility`
- **Response**: `200 OK` — `EligibilityEvaluationResponse`

### 4.2 Submit Merit Review
- **Method / Path**: `POST /api/v1/admissions/{application_id}/merit-reviews`
- **Payload**: `AdmissionMeritReviewCreate`

### 4.3 Merit Ranking List
- **Method / Path**: `GET /api/v1/admissions/merit-list`
- **Query Params**: `cycle_id`, `limit`

### 4.4 Selection / Decision Authority
- **Method / Path**: `POST /api/v1/admissions/{application_id}/decision`
- **Payload**: `AdmissionDecisionRequest` (`decision_status: Approved | Waitlisted | Rejected`)

### 4.5 Waitlist Queue
- **Method / Path**: `GET /api/v1/admissions/waitlist`

### 4.6 Issue Admission Offer
- **Method / Path**: `POST /api/v1/admissions/{application_id}/offer`
- **Payload**: `AdmissionOfferGenerateRequest` (`valid_days: int`)

### 4.7 Accept Admission Offer
- **Method / Path**: `POST /api/v1/admissions/accept-offer`
- **Payload**: `AdmissionOfferAcceptRequest` (`offer_letter_code`, `applicant_email`)

### 4.8 Decline Admission Offer
- **Method / Path**: `POST /api/v1/admissions/decline-offer`
- **Payload**: `AdmissionOfferDeclineRequest` (`offer_letter_code`, `reason`)

### 4.9 Capacity & Quota Validation
- **Method / Path**: `GET /api/v1/admissions/capacity/check`
- **Query Params**: `institution_id`, `campus_id`, `cycle_id`

### 4.10 Student Enrollment Conversion (ACID)
- **Method / Path**: `POST /api/v1/admissions/{application_id}/enroll`
- **Payload**: `StudentEnrollmentRequest`
- **Response**: `200 OK` — `StudentEnrollmentResponse`

### 4.11 Admissions Dashboard KPIs & Pipeline Analytics
- **Method / Path**: `GET /api/v1/admissions/stats/summary`
- **Response**: `200 OK` — Aggregate real-time metrics across all 15 states, categories, and genders.
