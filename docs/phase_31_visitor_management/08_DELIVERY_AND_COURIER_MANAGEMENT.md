# Delivery & Courier Management Technical Manual

## 1. Overview
With daily e-commerce and food delivery parcel volume across resident hostels, the delivery intake subsystem (`delivery_records`) eliminates lost parcels, theft, and perimeter security vulnerabilities by managing delivery intake at gate lockers.

```mermaid
flowchart TD
    A[Courier Driver Arrives at Security Desk] --> B[Security Officer Logs Delivery]
    B --> C[Generate Reference: DEL-YYYYMMDD-XXXX]
    C --> D[Store in Designated Security Locker]
    D --> E[Notify Student Recipient via Push/SMS]
    E --> F[Resident Arrives to Claim Parcel]
    F --> G[Physical ID Verification by Security]
    G --> H[Update Status: Collected with Timestamp]
```

## 2. Parcel Categories
- `Electronics`: Laptops, smartphones, accessories (high-value protocol).
- `Medicines`: Urgent prescription medications, emergency medical supplies.
- `Documents_Books`: Academic textbooks, letters, legal documents.
- `Apparel`: Clothing, footwear.
- `Perishable_Food`: Food deliveries (Swiggy, Zomato, Domino's) with 30-minute pickup window.
- `Personal_Parcel`: Miscellaneous general parcels.

## 3. Pickup Verification & Anti-Fraud
Residents collecting parcels must display valid Hostel Resident IDs. The collecting officer records `collected_by_name`, checks `collection_id_verified = 1`, and logs the handoff timestamp.
