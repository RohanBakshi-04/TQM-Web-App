# Controlled Pass Issuance & QR Verification System

## 1. Overview
The Visitor Pass architecture (`visitor_passes`) governs the generation, cryptographic validation, and physical gate ingress/egress of campus visitors. Passes feature unique alphanumeric references (`PASS-VIS-YYYYMMDD-XXXX`) and server-side verifiable QR tokens (`QR-<UUID16>`).

```mermaid
stateDiagram-v2
    [*] --> Active: Pass Issued (QR Generated)
    Active --> Checked_In: Gate Scan Entry (QR Verified)
    Checked_In --> Completed: Gate Scan Exit
    Active --> Expired: Valid Until Reached
    Checked_In --> Overdue: Curfew Exceeded Inside Campus
    Overdue --> Completed: Late Check-Out (Violation Flagged)
    Active --> Revoked: Security Administrative Revocation
    Completed --> [*]
    Revoked --> [*]
    Expired --> [*]
```

## 2. Single-Entry Anti-Replay Guard
When a pass has `is_single_entry = 1`:
- Initial Entry scan validates `pass_status == 'Active'` and updates `has_entered = 1` and `pass_status = 'Checked_In'`.
- Subsequent attempts to scan for Entry are immediately rejected by the server:
  `HTTP 400 Bad Request: "Invalid Entry: Single-entry pass has already been used."`
- Exit scan transitions state to `Completed`.

## 3. Server-Side QR Verification Flow
1. Client device (handheld terminal, turnstile scanner, security tablet) captures QR payload string.
2. Transmits payload to `POST /api/v1/visitors/passes/verify`.
3. Server verifies token existence, validity timestamps (`valid_from`, `valid_until`), active restrictions, and direction context.
4. Server atomically updates pass status and logs movement into `gate_movements`.
5. Returns access decision (`Allowed` or `Denied`) in $< 10	ext{ms}$.
