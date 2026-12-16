# Role-Based Access Control (RBAC) Matrix (Module 4.8 - Phase 23)
## Enterprise Hostel Management System (HMS)

---

## 1. Laundry Permissions Catalog

Module 4.8 introduces 15 granular permissions under the `laundry` module namespace:

| Permission Name | Module | Description |
|---|---|---|
| `laundry.view` | `laundry` | View laundry orders, tracking status, and dashboards |
| `laundry.order_create` | `laundry` | Create new laundry orders for self or students |
| `laundry.item_register` | `laundry` | Register individual garments and tag intake defects |
| `laundry.qr_generate` | `laundry` | Generate and print QR identification labels |
| `laundry.scan_update` | `laundry` | Scan QR codes and advance processing workstation stages |
| `laundry.batch_manage` | `laundry` | Form, assign, and process laundry batches |
| `laundry.inspect` | `laundry` | Perform quality control audits and sign off / request rework |
| `laundry.deliver` | `laundry` | Process full or partial laundry delivery to students |
| `laundry.exception_manage`| `laundry` | Log, investigate, and resolve lost or damaged garment cases |
| `laundry.pricing_manage` | `laundry` | Configure laundry services, categories, and paise pricing |
| `laundry.invoice_manage` | `laundry` | Generate and manage laundry service invoices and payments |
| `laundry.materials_issue`| `laundry` | Issue and return laundry detergents and chemicals from store |
| `laundry.equipment_manage`| `laundry` | Assign machinery and report equipment faults to maintenance |
| `laundry.reports_export` | `laundry` | Export laundry turnaround, loss, and revenue reports |
| `laundry.workflow_configure`| `laundry` | Configure workstation stages and SLA policies |

---

## 2. Role-to-Permission Mapping Matrix

| Permission Name | Super Admin | Hostel Admin | Warden | Laundry Staff | Student |
|---|:---:|:---:|:---:|:---:|:---:|
| `laundry.view` |  |  |  |  |  (Own only) |
| `laundry.order_create` |  |  |  |  |  (Self only) |
| `laundry.item_register` |  |  |  |  |  |
| `laundry.qr_generate` |  |  |  |  |  |
| `laundry.scan_update` |  |  |  |  |  |
| `laundry.batch_manage` |  |  |  |  |  |
| `laundry.inspect` |  |  |  |  |  |
| `laundry.deliver` |  |  |  |  |  |
| `laundry.exception_manage` |  |  |  |  (Log only) |  (Log own) |
| `laundry.pricing_manage` |  |  |  |  |  |
| `laundry.invoice_manage` |  |  |  |  |  |
| `laundry.materials_issue` |  |  |  |  (Request only) |  |
| `laundry.equipment_manage` |  |  |  |  |  |
| `laundry.reports_export` |  |  |  |  |  |
| `laundry.workflow_configure` |  |  |  |  |  |
