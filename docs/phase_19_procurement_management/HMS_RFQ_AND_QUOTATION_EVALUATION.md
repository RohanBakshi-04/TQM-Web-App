# HMS Enterprise Edition — RFQ & Quotation Evaluation Guide

## 1. Overview
The Request for Quotation (RFQ) and Quotation Evaluation subsystem provides competitive bidding controls to secure optimal pricing, quality, and delivery timelines for institutional purchases.

---

## 2. RFQ Lifecycle & Multi-Vendor Ingestion

1. **RFQ Creation & Bidding Modes**:
   - `Competitive`: Multiple approved suppliers invited to submit sealed or formal quotes.
   - `Sole_Source`: Justified single-vendor procurement for proprietary equipment or OEM maintenance.
   - `Urgent`: Fast-track bidding with shortened response deadlines.
2. **Vendor Invitations**:
   - Pre-qualified active suppliers mapped to the procurement category are invited (`rfq_vendor_invitations`).
   - Automated delivery of specifications, quantities, and submission deadlines.
3. **Quotation Ingestion**:
   - Submissions recorded in `vendor_quotations` and `vendor_quotation_items`.
   - Captures itemized unit prices, applicable GST percentages, freight/delivery charges, discounts, delivery timelines (days), payment terms, and warranty duration.

---

## 3. Side-by-Side Quotation Comparison Workspace
The comparative evaluation matrix analyzes competing bids across standardized parameters:

| Evaluation Dimension | Parameter Evaluated | Scoring Weight |
|----------------------|----------------------|----------------|
| **Commercial** | Net Landed Price (Base + GST + Freight - Discount) | 60% |
| **Delivery Timeline** | Days to delivery from PO date | 15% |
| **Warranty & SLA** | Duration of manufacturer/vendor warranty | 15% |
| **Payment Terms** | Credit period (Net 30/60 days vs Advance) | 10% |

The evaluation committee logs technical and commercial scores, formal recommendation rationale, and selects the winning bid (`Awarded` status), transitioning the RFQ to `Evaluated`.
