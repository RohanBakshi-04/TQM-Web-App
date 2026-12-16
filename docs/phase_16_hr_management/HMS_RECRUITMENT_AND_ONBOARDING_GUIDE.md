# HMS Enterprise Edition v2.4.0 — Recruitment & Onboarding Administration Guide

## Sourcing, Candidate Tracking, Interview Assessment & Institutional Onboarding

---

### 1. Job Requisition Lifecycle

Job requisitions govern the creation and authorization of all institutional vacancies.

```
+------------+       Submit       +---------------+       Approve       +--------------+
|   Draft    |  ----------------> |   Submitted   |  -----------------> |   Approved   |
+------------+                    +---------------+                     +--------------+
                                          |                                     |
                                          | Reject                              | Publish
                                          v                                     v
                                  +---------------+                     +--------------+
                                  |   Cancelled   |                     |  Published   |
                                  +---------------+                     +--------------+
                                                                                |
                                                                                | Close
                                                                                v
                                                                        +--------------+
                                                                        |    Closed    |
                                                                        +--------------+
```

#### Requisition Data Model Attributes:
- `requisition_code`: Standard reference string (`HMS-REQ-YYYYMM-XXXXXX`).
- `title`: Job position title (e.g., *Assistant Hostel Warden*, *Mess Supervisor*).
- `department_id` & `designation_id`: Structural alignment.
- `vacancies_count`: Number of sanctioned openings.
- `employment_category`: `Permanent`, `Contractual`, `Temporary`, etc.
- `experience_years_min` & `required_qualifications`: Filtering criteria.
- `min_salary_paise` & `max_salary_paise`: Budgeted salary range in integer paise.

---

### 2. Candidate Application Pipeline

Applications progress through 10 distinct stages:
1. `Draft`: Candidate started application but not finalized.
2. `Submitted`: Application received and queued for screening.
3. `Under_Review`: HR / Department head reviewing qualifications.
4. `Shortlisted`: Candidate approved for interview scheduling.
5. `Interview_Scheduled`: Interview panel assigned and calendar locked.
6. `Selected`: Positive consensus reached by hiring committee.
7. `Rejected`: Candidate did not meet role criteria or threshold score.
8. `Offer_Issued`: Formal offer generated with compensation terms.
9. `Accepted`: Candidate confirmed joining terms.
10. `Declined`: Candidate withdrew or declined formal offer.

---

### 3. Multi-Round Interview Assessment

Interviews are logged in `recruitment_interviews` with:
- `round_number`: Sequence index (1 = Screening, 2 = Technical, 3 = HR, 4 = Final).
- `interviewer_user_id`: System user evaluating the candidate.
- `scheduled_at`: ISO 8601 timestamp.
- `location_or_link`: Physical room or virtual video conferencing link.
- `rating`: Numeric score between 1 (Poor) and 5 (Exceptional).
- `feedback`: Detailed qualitative assessment notes.
- `recommendation`: Formal verdict (`Advance`, `Select`, `Reject`, `On_Hold`).

---

### 4. Digital Onboarding Checklist Management

Upon offer acceptance, an onboarding record (`HMS-ONB-YYYYMM-XXXXXX`) is initialized with standard verification gates:

| Checklist Gate | Responsible Department | Verification Criteria |
|---|---|---|
| **Identity Verification** | HR Operations | Verified government photo ID (Aadhaar/Passport/PAN). |
| **Address Verification** | Security / Police Liaison | Permanent & current address proofs; background verification. |
| **Academic Credentials** | HR Recruitment | Degree certificates and experience release letters. |
| **Salary Bank Account** | Accounts & Finance | Bank passbook / cancelled cheque with IFSC code. |
| **ID Badge Issuance** | Security Office | RFID badge printed and access permissions coded. |
| **IT & Communication** | IT Infrastructure | Email account, ERP credentials, and workstation setup. |
| **Residential Quarters** | Hostel Administration | Staff quarter allocation or room keys handover. |

#### Conversion to Active Employee Master
Executing `POST /api/v1/hr/onboardings/{id}/complete`:
1. Validates all mandatory checklist gates.
2. Creates an `employee_profiles` master record with generated `employee_code`.
3. Links the new profile to any existing user or creates active credentials.
4. Sets initial status to `Active` and probation to `Under_Probation`.
