# REST API Reference: Lost & Found Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / Module 4.15*

---

## 1. Categories (`/api/v1/lost-found/categories`)
- `GET /api/v1/lost-found/categories`: List categories (supports `category_type`, `is_active`).
- `POST /api/v1/lost-found/categories`: Create new category (Admin).
- `PUT /api/v1/lost-found/categories/{cat_id}`: Update category (Admin).

---

## 2. Lost Item Reports (`/api/v1/lost-found/lost-reports`)
- `POST /api/v1/lost-found/lost-reports`: Submit lost belongings report.
  - Body: `LostItemReportCreate`. Status: 201 Created.
  - Automatically triggers background advisory matching.
- `GET /api/v1/lost-found/lost-reports`: List lost reports with RBAC (students view own).
- `GET /api/v1/lost-found/lost-reports/{report_id}`: Retrieve report details.
- `PUT /api/v1/lost-found/lost-reports/{report_id}`: Update report details.

---

## 3. Found Items & Custody (`/api/v1/lost-found/found-items`)
- `POST /api/v1/lost-found/found-items`: Register found item in custody (Staff/Admin).
  - Body: `FoundItemCreate`. Status: 201 Created. Generates QR code token.
- `GET /api/v1/lost-found/found-items`: List found items (identifying marks masked for students).
- `GET /api/v1/lost-found/found-items/{item_id}`: Retrieve single found item details.
- `PUT /api/v1/lost-found/found-items/{item_id}`: Update found item metadata.
- `GET /api/v1/lost-found/found-items/qr/{qr_token}`: QR scan item lookup with server-side authorization.

---

## 4. Matching & Transfers
- `GET /api/v1/lost-found/matches`: List advisory matches.
- `PUT /api/v1/lost-found/matches/{match_id}/review`: Review match (`Confirmed`, `Rejected`, `Investigating`).
- `POST /api/v1/lost-found/custody/transfers`: Record custody transfer.
- `GET /api/v1/lost-found/found-items/{item_id}/custody-history`: Get chain-of-custody transfer history.

---

## 5. Claims, Disputes & Handovers
- `POST /api/v1/lost-found/claims`: Submit ownership claim with private distinguishing details.
- `GET /api/v1/lost-found/claims`: List claims (filtered by user for students).
- `GET /api/v1/lost-found/claims/{claim_id}`: Get claim details.
- `PUT /api/v1/lost-found/claims/{claim_id}/verify`: Verify/approve claim (Maker-Checker enforced).
- `POST /api/v1/lost-found/disputes`: Log competing claim dispute.
- `GET /api/v1/lost-found/disputes`: List disputes.
- `PUT /api/v1/lost-found/disputes/{dispute_id}/resolve`: Record dispute award decision.
- `POST /api/v1/lost-found/handovers`: Execute item release and generate receipt (`RCP-LF-XXXX`).
- `GET /api/v1/lost-found/handovers`: List completed handovers.

---

## 6. Unclaimed Property & Belongings
- `POST /api/v1/lost-found/unclaimed/reviews`: Initiate unclaimed property review.
- `GET /api/v1/lost-found/unclaimed/reviews`: List reviews.
- `PUT /api/v1/lost-found/unclaimed/reviews/{review_id}/action`: Action disposal/auction (Maker-Checker enforced).
- `POST /api/v1/lost-found/belongings`: Student voluntary personal property pre-registration.
- `GET /api/v1/lost-found/belongings`: List registered belongings (student-scoped).
- `PUT /api/v1/lost-found/belongings/{bel_id}`: Update registered property record.
- `POST /api/v1/lost-found/escalate-security/{item_type}/{item_id}`: Escalate to Security Module (`security_incidents`).

---

## 7. Telemetry & Analytics
- `GET /api/v1/lost-found/dashboard/metrics`: Executive operational metrics.
- `GET /api/v1/lost-found/reports/{report_name}`: Retrieve data for any of the 18 operational reports.
