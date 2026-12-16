# Laundry Management & QR Tracking API Reference (Module 4.8 - Phase 23)
## Enterprise Hostel Management System (HMS)

All endpoints are served under the base prefix `/api/v1/laundry` and require standard JWT Bearer token authentication.

---

## 1. Laundry Services & Pricing

### `GET /api/v1/laundry/services`
Retrieves available laundry services.
- **Query Parameters**:
  - `category` (optional, string): Filter by category (`Regular_Wash`, `Wash_And_Iron`, `Iron_Only`, `Dry_Clean`, `Delicate`, `Heavy_Linen`, `Special_Treatment`).
  - `active_only` (optional, boolean, default: `true`): Return only active services.
- **Permissions**: Authenticated user (`student`, `laundry_staff`, `warden`, `hostel_admin`, `super_admin`).
- **Response**: `200 OK` with JSON array of services.

### `POST /api/v1/laundry/services`
Creates a new laundry service with integer paise pricing.
- **Permissions**: `super_admin`, `hostel_admin`.
- **Request Body**:
```json
{
  "service_code": "SRV-SILK-PRESS",
  "service_name": "Delicate Silk Press & Softening",
  "service_category": "Delicate",
  "pricing_method": "Per_Item",
  "unit_price_paise": 6500,
  "estimated_hours": 36.0,
  "description": "Gentle low-temperature pressing for delicate silk sarees and shirts"
}
```
- **Response**: `201 Created`.

### `PUT /api/v1/laundry/services/{id}`
Updates an existing laundry service.
- **Permissions**: `super_admin`, `hostel_admin`.
- **Response**: `200 OK`.

---

## 2. Laundry Orders & Processing

### `GET /api/v1/laundry/orders`
Lists laundry orders with pagination and filtering.
- **Query Parameters**: `student_id`, `status`, `hostel_id`, `priority`, `limit` (default: 50), `offset` (default: 0).
- **Permissions**: Authenticated user (students are scoped to their own orders).
- **Response**: `200 OK` with `total`, `limit`, `offset`, and `orders` list.

### `POST /api/v1/laundry/orders`
Submits a new laundry order with garment items.
- **Permissions**: `student`, `laundry_staff`, `warden`, `hostel_admin`, `super_admin`.
- **Request Body**:
```json
{
  "student_id": 5,
  "priority": "Express",
  "special_instructions": "Fold and pack with protective garment bag",
  "items": [
    {
      "item_category": "Shirt",
      "description": "Blue Oxford Shirt",
      "quantity": 2,
      "color": "Sky Blue",
      "brand": "Arrow",
      "condition_at_intake": "Good",
      "service_id": 2
    }
  ]
}
```
- **Response**: `201 Created` with populated order, items, auto-generated order QR and item QRs.

### `GET /api/v1/laundry/orders/{id}`
Fetches full order details including garments, scan timeline, quality inspections, and invoice.
- **Response**: `200 OK`.

### `POST /api/v1/laundry/orders/{id}/intake`
Performs intake weigh-in and condition verification.
- **Permissions**: `laundry_staff`, `warden`, `hostel_admin`, `super_admin`.
- **Request Body**:
```json
{
  "received_weight_kg": 2.45,
  "intake_notes": "All items verified; buttons and zippers intact"
}
```
- **Response**: `200 OK`.

### `PUT /api/v1/laundry/orders/{id}/status`
Transitions order status across workstation stages.
- **Permissions**: `laundry_staff`, `warden`, `hostel_admin`, `super_admin`.
- **Response**: `200 OK`.

---

## 3. Cryptographic QR Identifiers & Scanning

### `POST /api/v1/laundry/qr/generate`
Generates a cryptographic opaque QR token for an Order, Item, or Batch.
- **Permissions**: `laundry_staff`, `hostel_admin`, `super_admin`.
- **Response**: `201 Created` with `qr_token` (e.g. `QR-ORD-D49A0837E1C2`).

### `GET /api/v1/laundry/qr/{qr_token}`
Resolves a QR token to its linked entity details and recent scan events.
- **Response**: `200 OK`.

### `POST /api/v1/laundry/qr/scan`
Records a physical scan event at a workstation, automatically advancing state.
- **Permissions**: `laundry_staff`, `warden`, `hostel_admin`, `super_admin`.
- **Request Body**:
```json
{
  "qr_token": "QR-ORD-D49A0837E1C2",
  "station": "Sorting",
  "action_taken": "Garments segregated by color and fabric density",
  "device_info": "Zebra TC52 Handheld"
}
```
- **Response**: `200 OK`.

---

## 4. Processing Batches

### `GET /api/v1/laundry/batches`
Lists processing batches with optional station or status filters.
- **Response**: `200 OK`.

### `POST /api/v1/laundry/batches`
Forms a processing batch grouping compatible garment items.
- **Permissions**: `laundry_staff`, `hostel_admin`, `super_admin`.
- **Response**: `201 Created`.

---

## 5. Quality Assurance & Inspection (Poka-Yoke)

### `POST /api/v1/laundry/inspections`
Conducts 5-checkpoint quality control audit.
- **Permissions**: `laundry_staff`, `warden`, `hostel_admin`, `super_admin`.
- **Request Body**:
```json
{
  "order_id": 1,
  "cleanliness_check": "Pass",
  "dryness_check": "Pass",
  "ironing_check": "Pass",
  "folding_check": "Pass",
  "packaging_check": "Pass",
  "overall_result": "Pass",
  "remarks": "Flawless quality signoff"
}
```
- **Poka-Yoke Invariant**: If `overall_result` is `Fail` or `Rework_Required`, the order is automatically routed back to `rework_stage` and handover is hard-blocked.
- **Response**: `201 Created`.

---

## 6. Deliveries & Handover

### `POST /api/v1/laundry/deliveries`
Records garment handover to student with acknowledgement and PIN verification.
- **Permissions**: `laundry_staff`, `warden`, `hostel_admin`, `super_admin`.
- **Response**: `201 Created`.

---

## 7. Exception Cases & Claims

### `POST /api/v1/laundry/exceptions`
Reports a damaged, stained, or missing garment.
- **Permissions**: `student`, `warden`, `hostel_admin`, `super_admin`.
- **Response**: `201 Created`.

### `PUT /api/v1/laundry/exceptions/{id}`
Investigates exception and approves compensation in paise.
- **Permissions**: `warden`, `hostel_admin`, `super_admin`.
- **Response**: `200 OK`.

---

## 8. Invoices & Billing

### `POST /api/v1/laundry/invoices`
Generates a laundry service invoice in integer paise.
- **Response**: `201 Created`.

### `PUT /api/v1/laundry/invoices/{id}/payment`
Records settlement of laundry invoice.
- **Response**: `200 OK`.

---

## 9. Machinery & Store Inventory Integrations

- `POST /api/v1/laundry/equipment/assignments`: Checkout machinery from Prompt 20 fixed assets.
- `POST /api/v1/laundry/equipment/assignments/{id}/checkin`: Return machinery; reports faults auto-dispatching Prompt 21 corrective work orders.
- `POST /api/v1/laundry/materials/request`: Request detergents from store inventory.
- `POST /api/v1/laundry/materials/{id}/issue`: Issue chemicals triggering `Stock_Out`.
- `POST /api/v1/laundry/materials/{id}/return`: Return unused chemicals triggering `Stock_In`.

---

## 10. Dashboard & Analytics

### `GET /api/v1/laundry/dashboard`
Returns executive laundry KPIs:
- `total_orders`, `active_orders`, `ready_for_delivery`, `delivered_orders`
- `total_garments_processed`, `total_weight_kg`
- `quality_pass_rate_percent`, `sla_breaches_count`, `active_exceptions_count`
- `revenue_collected_paise`, `pending_revenue_paise`
- `workstation_distribution`
