# HMS Enterprise Edition v2.4.0 — Human Resource & Employee Lifecycle REST API Reference

## Complete Endpoint Reference for Module 4.1 / Phase 16

---

### Overview & Security Specifications
- **Base Route**: `/api/v1/hr`
- **Authentication**: JWT Bearer Token in `Authorization: Bearer <token>` header.
- **RBAC Roles Enforced**: `superadmin`, `admin`, `accountant`, `warden`, `manager`, `hr`, and employee self-service.
- **Monetary Unit**: Strictly integer paise (1 INR = 100 paise).

---

### Endpoint Catalog

#### 1. Employee Profiles & Self-Service
| Method | Endpoint | Description | Permitted Roles |
|---|---|---|---|
| `GET` | `/metrics/dashboard` | Aggregated HR metrics (headcount, probation, department distribution). | `superadmin`, `admin`, `accountant`, `warden`, `manager`, `hr` |
| `GET` | `/employees` | List employee master profiles with pagination, search, and filters. | `superadmin`, `admin`, `accountant`, `warden`, `manager`, `hr` |
| `POST` | `/employees` | Create a new employee master profile. | `superadmin`, `admin`, `hr` |
| `GET` | `/employees/{id}` | Retrieve comprehensive single employee details. | `superadmin`, `admin`, `accountant`, `warden`, `manager`, `hr` |
| `PUT` | `/employees/{id}` | Update employee profile details. | `superadmin`, `admin`, `hr` |
| `GET` | `/employees/{id}/service-record` | Comprehensive service history dossier across all events. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `GET` | `/employees/me` | Fetch logged-in user's linked employee profile. | Authenticated User |
| `PUT` | `/employees/me` | Update self-service personal profile information. | Authenticated User |
| `GET` | `/employees/export/master-register` | Download full employee master register as CSV. | `superadmin`, `admin`, `accountant`, `hr` |

#### 2. Recruitment & Applications
| Method | Endpoint | Description | Permitted Roles |
|---|---|---|---|
| `GET` | `/recruitment/requisitions` | List job requisitions with department and status filters. | `superadmin`, `admin`, `warden`, `manager`, `hr` |
| `POST` | `/recruitment/requisitions` | Create a new job requisition. | `superadmin`, `admin`, `warden`, `manager`, `hr` |
| `GET` | `/recruitment/requisitions/{id}` | Get requisition details. | `superadmin`, `admin`, `warden`, `manager`, `hr` |
| `POST` | `/recruitment/requisitions/{id}/decision`| Approve, Publish, Close, or Cancel requisition. | `superadmin`, `admin`, `hr` |
| `GET` | `/recruitment/applications` | List candidate job applications. | `superadmin`, `admin`, `warden`, `manager`, `hr` |
| `POST` | `/recruitment/applications` | Submit candidate job application. | Public / Authenticated |
| `GET` | `/recruitment/applications/{id}` | Get application details. | `superadmin`, `admin`, `warden`, `manager`, `hr` |
| `PUT` | `/recruitment/applications/{id}/stage` | Advance or update application pipeline stage. | `superadmin`, `admin`, `hr` |
| `POST` | `/recruitment/applications/{id}/offer` | Issue formal employment offer with compensation. | `superadmin`, `admin`, `hr` |
| `POST` | `/recruitment/interviews` | Schedule an interview round. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `GET` | `/recruitment/interviews` | List scheduled or completed interviews. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `PUT` | `/recruitment/interviews/{id}/feedback` | Record interview score, feedback, and recommendation. | `superadmin`, `admin`, `hr`, `warden`, `manager` |

#### 3. Onboarding & Employment Contracts
| Method | Endpoint | Description | Permitted Roles |
|---|---|---|---|
| `GET` | `/onboardings` | List digital onboarding records. | `superadmin`, `admin`, `hr` |
| `POST` | `/onboardings` | Initialize onboarding record with checklist. | `superadmin`, `admin`, `hr` |
| `GET` | `/onboardings/{id}` | Get onboarding record and checklist states. | `superadmin`, `admin`, `hr` |
| `PUT` | `/onboardings/{id}/checklist` | Update checklist gate items and notes. | `superadmin`, `admin`, `hr` |
| `POST` | `/onboardings/{id}/complete` | Complete onboarding and generate employee profile. | `superadmin`, `admin`, `hr` |
| `GET` | `/contracts` | List employment contracts. | `superadmin`, `admin`, `hr` |
| `POST` | `/contracts` | Create employment contract. | `superadmin`, `admin`, `hr` |
| `GET` | `/contracts/expiring` | Query contracts expiring within $N$ days (default 60). | `superadmin`, `admin`, `hr` |
| `GET` | `/contracts/{id}` | Get contract details. | `superadmin`, `admin`, `hr` |
| `POST` | `/contracts/{id}/renew` | Renew contract with revised terms and salary. | `superadmin`, `admin`, `hr` |

#### 4. Transfers & Promotions
| Method | Endpoint | Description | Permitted Roles |
|---|---|---|---|
| `GET` | `/transfers` | List employee transfer requests. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/transfers` | Initiate employee transfer request. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `GET` | `/transfers/{id}` | Get transfer details. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/transfers/{id}/decision` | Approve, Reject, or Execute transfer. | `superadmin`, `admin`, `hr` |
| `GET` | `/promotions` | List employee promotion recommendations. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/promotions` | Create employee promotion recommendation. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `GET` | `/promotions/{id}` | Get promotion details. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/promotions/{id}/decision` | Approve, Reject, or Execute promotion. | `superadmin`, `admin`, `hr` |

#### 5. Documents, Training & Performance
| Method | Endpoint | Description | Permitted Roles |
|---|---|---|---|
| `GET` | `/documents` | List uploaded documents for an employee. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/documents` | Upload and record statutory document. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `PUT` | `/documents/{id}/verify` | Verify or reject uploaded document. | `superadmin`, `admin`, `hr` |
| `GET` | `/training/programmes` | List training workshops and courses. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/training/programmes` | Schedule new training programme. | `superadmin`, `admin`, `hr` |
| `POST` | `/training/participants` | Enroll employee in training programme. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `GET` | `/training/programmes/{id}/participants`| List participants in a programme. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `PUT` | `/training/participants/{id}/score` | Record participant attendance and score. | `superadmin`, `admin`, `hr` |
| `GET` | `/performance/cycles` | List performance evaluation cycles. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/performance/cycles` | Create performance evaluation cycle. | `superadmin`, `admin`, `hr` |
| `GET` | `/performance/reviews` | List individual employee appraisal reviews. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/performance/reviews` | Initiate employee performance review. | `superadmin`, `admin`, `hr` |
| `GET` | `/performance/reviews/{id}` | Get appraisal review details. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `PUT` | `/performance/reviews/{id}/self-review` | Submit employee self-review notes and rating. | Authenticated Employee |
| `PUT` | `/performance/reviews/{id}/manager-review`| Submit manager assessment, rating, and recommendation. | Reporting Manager / Warden |
| `PUT` | `/performance/reviews/{id}/finalize` | Finalize appraisal review with final grade. | `superadmin`, `admin`, `hr` |

#### 6. Grievances, Discipline & Separation
| Method | Endpoint | Description | Permitted Roles |
|---|---|---|---|
| `GET` | `/grievances` | List logged workplace grievances. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/grievances` | Submit confidential grievance. | Authenticated User |
| `GET` | `/grievances/{id}` | Get grievance details. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `PUT` | `/grievances/{id}/investigate` | Assign investigator and record findings. | `superadmin`, `admin`, `hr` |
| `PUT` | `/grievances/{id}/resolve` | Record formal grievance resolution. | `superadmin`, `admin`, `hr` |
| `GET` | `/disciplinary` | List disciplinary inquiry cases. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/disciplinary` | Log disciplinary violation case. | `superadmin`, `admin`, `hr`, `warden` |
| `GET` | `/disciplinary/{id}` | Get disciplinary record details. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `PUT` | `/disciplinary/{id}/action` | Take formal administrative action (Warning, Suspension, etc.). | `superadmin`, `admin`, `hr` |
| `GET` | `/exits` | List employee separation requests. | `superadmin`, `admin`, `hr` |
| `POST` | `/exits` | Initiate employee resignation / separation. | `superadmin`, `admin`, `hr` |
| `GET` | `/exits/{id}` | Get exit details with 7 clearance gates. | `superadmin`, `admin`, `hr` |
| `PUT` | `/exits/clearances/{id}` | Sign off on departmental clearance. | `superadmin`, `admin`, `hr`, `warden`, `manager` |
| `POST` | `/exits/{id}/finalize` | Enforce zero pending clearances and deactivate user account. | `superadmin`, `admin`, `hr` |
