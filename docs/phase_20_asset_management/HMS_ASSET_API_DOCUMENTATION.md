# HMS Enterprise Edition — Fixed Asset Management REST API Reference (Phase 20)

## 1. Overview
The Fixed Asset & Equipment Lifecycle REST API is mounted under prefix `/api/v1/assets`. All endpoints enforce JWT authentication and RBAC permissions.

## 2. Endpoints Catalog

### Category Master
- `GET /api/v1/assets/categories`: List asset categories with filter `is_active`.
- `POST /api/v1/assets/categories`: Create a new asset category.

### Fixed Asset Register
- `GET /api/v1/assets/fixed-assets`: List assets with filters for `category_id`, `hostel_id`, `room_id`, `capitalization_status`, `operational_status`, `search`.
- `POST /api/v1/assets/fixed-assets`: Direct registration of a new fixed asset.
- `GET /api/v1/assets/fixed-assets/{asset_id}`: Retrieve detailed asset dossier with assignment history, warranties, maintenance logs, and depreciation records.
- `POST /api/v1/assets/fixed-assets/procurement-link`: Onboard an asset directly from Prompt 19 PO and GRN with anti-duplication protection.
- `POST /api/v1/assets/fixed-assets/capitalize`: Maker-checker capitalization signoff and GL voucher generation.

### Assignment & Transfers
- `POST /api/v1/assets/assignments/assign`: Assign asset to a room, department, or employee custodian.
- `POST /api/v1/assets/assignments/return`: Return asset from custody to available pool with condition inspection.
- `POST /api/v1/assets/transfers/request`: Request inter-hostel / inter-department movement.
- `POST /api/v1/assets/transfers/review`: Review transfer ticket (`Under_Review` / `Approved` / `Rejected`).
- `POST /api/v1/assets/transfers/dispatch`: Dispatch asset into transit.
- `POST /api/v1/assets/transfers/receive`: Receive asset at destination and finalize location/custodian transfer.

### Maintenance & Protection
- `POST /api/v1/assets/warranties`: Register warranty terms and AMC policies.
- `POST /api/v1/assets/insurances`: Register insurance coverage and policy limits.
- `POST /api/v1/assets/maintenance`: Record preventive/breakdown maintenance, labor/parts costs, and downtime.

### Physical Verification Audits
- `POST /api/v1/assets/verification/sessions`: Create a physical verification audit session.
- `POST /api/v1/assets/verification/items`: Record barcode / QR scan observations and log condition discrepancies.

### Depreciation & Valuation
- `POST /api/v1/assets/depreciation/calculate-run`: Execute periodic depreciation run (SLM / WDV) and auto-post GL journals.

### Disposal & Condemnation
- `POST /api/v1/assets/disposals/request`: Propose asset retirement, scrap, or auction with proceeds estimate.
- `POST /api/v1/assets/disposals/decide`: Maker-checker disposal signoff, Net Book Value vs Proceeds gain/loss posting, and GL derecognition.

### Incidents & Shared Reservations
- `POST /api/v1/assets/incidents`: Report damage, loss, or theft with police complaint logging.
- `PUT /api/v1/assets/incidents/{incident_id}`: Update incident status and recovery resolution.
- `POST /api/v1/assets/reservations`: Book a time window for shared institutional equipment with overlap prevention.
- `POST /api/v1/assets/reservations/{reservation_id}/checkout`: Check out reserved equipment.
- `POST /api/v1/assets/reservations/{reservation_id}/checkin`: Check in reserved equipment.

### Analytics Dashboard
- `GET /api/v1/assets/dashboard`: Real-time KPI summaries (total assets, gross value, accumulated depreciation, net book value, operational status distribution, upcoming maintenance, warranty expiries).
