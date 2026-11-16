# HMS Enterprise Edition — Reservation Lifecycle & Conversion Workflow
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Scope:** Multi-Stage Approval Workflow & Authoritative Allocation Conversion

---

## 1. Multi-Stage Review Workflow
The reservation approval pipeline provides role-gated checkpoints ensuring academic, financial, and disciplinary clearances prior to room reservation:

```mermaid
sequenceDiagram
    autonumber
    actor Applicant as Student / Applicant
    actor Warden as Hostel Warden
    actor Admin as Chief Warden / Superadmin
    participant Engine as AccommodationService
    participant DB as SQLite WAL Database

    Applicant->>Engine: POST /reservations (Draft)
    Engine->>DB: INSERT INTO room_reservations ('Draft')
    Applicant->>Engine: POST /reservations/{id}/submit
    Engine->>DB: UPDATE status = 'Pending Approval'
    Note over Warden,Admin: Verification of Quota, Eligibility & Gender Match
    alt Approved by Warden
        Warden->>Engine: POST /reservations/{id}/review (Approve)
        Engine->>DB: UPDATE status = 'Approved', beds.status = 'Reserved'
        Applicant->>Engine: POST /reservations/{id}/confirm
        Engine->>DB: UPDATE status = 'Confirmed'
        Admin->>Engine: POST /reservations/{id}/convert
        Engine->>DB: AllocationService.create_allocation()
        DB-->>Engine: Allocation #ID + HMS-ALC-XXXXXX + SHA256 Hash
        Engine->>DB: UPDATE status = 'Converted to Allocation'
    else Rejected
        Warden->>Engine: POST /reservations/{id}/review (Reject)
        Engine->>DB: UPDATE status = 'Rejected', beds.status = 'Available'
    end
```

---

## 2. Bed Status Synchronization Matrix
The table below specifies how bed status changes across the reservation lifecycle:

| Action / State | Bed Status Before | Bed Status After | Trigger Condition |
| :--- | :--- | :--- | :--- |
| **Create Draft** | Available | Available | No lock on draft |
| **Submit** | Available | Available | Pending administrative review |
| **Approve** | Available | **Reserved** | Administrative sign-off |
| **Confirm** | Reserved | **Reserved** | Applicant payment / confirmation |
| **Reject** | Available / Reserved | **Available** | Review rejection |
| **Cancel** | Reserved | **Available** | Cancellation by applicant or admin |
| **Expire** | Reserved | **Available** | Auto-expiry background sweep |
| **Convert** | Reserved -> Available | **Occupied** | Authoritative allocation created |

---

## 3. Atomic Allocation Conversion Guarantee
When an approved or confirmed reservation is converted into an active tenancy:
1. The bed operational status is momentarily set to `Available` so that `AllocationService.create_allocation` can atomically secure it.
2. The authoritative `AllocationService.create_allocation` executes with standard institutional logic:
   - Validates student active eligibility.
   - Generates authoritative confirmation code `HMS-ALC-YYYYMM-XXXXXX`.
   - Computes SHA-256 cryptographic verification certificate hash:
     $$\text{Verification Hash} = \text{SHA256}(\text{alloc\_id} \,\|\, \text{student\_id} \,\|\, \text{bed\_id} \,\|\, \text{start\_date} \,\|\, \text{timestamp})$$
   - Sets bed status to `Occupied`.
   - Records audit log entry.
3. The reservation is linked to the newly generated `allocation_id` and transitioned to `Converted to Allocation`.
4. If any error occurs at any point during conversion, SQLite transaction rollback guarantees the database remains pristine with zero orphaned allocations.
