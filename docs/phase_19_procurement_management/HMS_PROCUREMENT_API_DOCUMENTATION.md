# HMS Enterprise Edition — Procurement REST API Reference

## Base Path: `/api/v1/procurement`

### Authentication & Authorization
All endpoints require a valid JWT Bearer Token. Permissions follow the RBAC hierarchy defined in `permissions` (`procurement:view`, `procurement:create`, `procurement:approve`, `procurement:admin`).

---

## Endpoint Catalog

### 1. Vendor Master & Documents
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/vendors` | List suppliers with filtering by onboarding status or search query | `procurement:view` |
| `POST` | `/vendors` | Register new supplier / vendor with PAN and GSTIN validation | `procurement:create` |
| `GET` | `/vendors/{id}` | Retrieve vendor details with documents and review history | `procurement:view` |
| `PUT` | `/vendors/{id}` | Update vendor profile, contact, or banking details | `procurement:create` |
| `POST` | `/vendors/{id}/documents` | Upload compliance document (PAN, GST, Cheque) | `procurement:create` |
| `POST` | `/vendors/{id}/verify` | Approve or reject vendor onboarding status (maker-checker) | `procurement:approve` |

### 2. Procurement Categories
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/categories` | List active procurement categories | `procurement:view` |
| `POST` | `/categories` | Create procurement category mapped to inventory category and GL account | `procurement:create` |

### 3. Purchase Requisitions
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/requisitions` | List purchase requisitions by status or department | `procurement:view` |
| `POST` | `/requisitions` | Create itemized purchase requisition | `procurement:create` |
| `GET` | `/requisitions/{id}` | Retrieve purchase requisition details, line items, and reviews | `procurement:view` |
| `POST` | `/requisitions/{id}/review` | Review purchase requisition (`Dept_Review`, `Procurement_Review`, `Finance_Review`) | `procurement:approve` |

### 4. Requests for Quotations (RFQs) & Quotations
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/rfqs` | List RFQs by publication status | `procurement:view` |
| `POST` | `/rfqs` | Create RFQ with bidding specifications and invited vendors | `procurement:create` |
| `GET` | `/rfqs/{id}` | Retrieve RFQ details, invited vendors, and received bids | `procurement:view` |
| `POST` | `/rfqs/{id}/invite` | Invite additional vendors to participate in RFQ | `procurement:create` |
| `GET` | `/rfqs/{id}/comparison` | Retrieve comparative side-by-side bid matrix | `procurement:view` |
| `POST` | `/quotations` | Record quotation received from supplier | `procurement:create` |
| `POST` | `/quotations/evaluate` | Record formal evaluation scores and award winning quotation | `procurement:approve` |

### 5. Purchase Orders & Amendments
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/purchase-orders` | List purchase orders with status and supplier filters | `procurement:view` |
| `POST` | `/purchase-orders/from-requisition` | Generate PO from approved requisition | `procurement:create` |
| `GET` | `/purchase-orders/{id}` | Retrieve PO with line items, amendments, and GRNs | `procurement:view` |
| `POST` | `/purchase-orders/{id}/decide` | Approve or reject PO with budget commitment update | `procurement:approve` |
| `POST` | `/purchase-orders/{id}/amendments` | Submit formal PO amendment with revision tracking | `procurement:create` |

### 6. Goods Receipt Notes & Quality Inspection
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/goods-receipts` | List goods receipt notes | `procurement:view` |
| `POST` | `/goods-receipts` | Create Goods Receipt Note against delivery challan | `procurement:create` |
| `GET` | `/goods-receipts/{id}` | Retrieve GRN details with delivered items and inspection status | `procurement:view` |
| `POST` | `/quality-inspections` | Execute quality inspection; increments stock ONLY for accepted items | `procurement:create` |

### 7. Purchase Returns & Claims
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/purchase-returns` | List purchase returns | `procurement:view` |
| `POST` | `/purchase-returns` | Initiate purchase return for defective or rejected goods | `procurement:create` |
| `POST` | `/purchase-returns/{id}/settle-credit-note` | Settle return against vendor credit note | `procurement:approve` |

### 8. Vendor Contracts & Performance Reviews
| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| `GET` | `/contracts` | List vendor rate contracts | `procurement:view` |
| `POST` | `/contracts` | Create annual rate agreement or service contract | `procurement:create` |
| `GET` | `/performance-reviews` | List vendor performance evaluations | `procurement:view` |
| `POST` | `/performance-reviews` | Submit weighted performance review and update star rating | `procurement:create` |
| `GET` | `/dashboard` | Executive KPI summary (vendors, PRs, RFQs, POs, GRNs, spend) | `procurement:view` |
