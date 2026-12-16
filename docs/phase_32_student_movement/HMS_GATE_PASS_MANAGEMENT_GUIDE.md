# Student Gate Pass Management Guide
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Quality Goal:** Q05 — Real-Time Gate Security & Anti-Replay Validation  

---

## 1. Overview of Digital Gate Passes

Every approved movement request automatically provisions an authenticated digital pass stored in `student_gate_passes`. Passes contain:
- **Pass Number**: Formatted as `PASS-STU-YYYYMMDD-XXXX`
- **QR Token**: 128-bit cryptographic hex identifier (`QR-STU-<UUID16>`)
- **Authorized Departure Window**: Earliest permissible gate exit
- **Authorized Return Window**: Latest permissible gate return before curfew penalties apply
- **Replay State**: `is_single_entry = 1` and `has_exited = 0/1`

---

## 2. Gate Verification Procedures (Security Guard Station)

### Exit Verification (`POST /api/v1/movement/gate/verify-exit`)
1. Guard scans student's digital pass QR code at ingress/egress terminal or mobile scanner.
2. System validates:
   - Pass exists and status is `Active`.
   - Pass has not expired (`authorized_return_until >= current_timestamp`).
   - Anti-replay check: Pass has not already departed (`has_exited == 0`).
3. Upon validation:
   - Pass status transitions to `Used_Exited`.
   - `exit_timestamp` and `exit_gate_id` are recorded.
   - Associated movement request switches `movement_status = 'Checked_Out'` and `is_physically_outside = 1`.
   - Legacy `outpasses` table is updated (`actual_exit_time = now`, `status = 'Departed'`).

### Return Verification (`POST /api/v1/movement/gate/verify-return`)
1. Guard scans student's QR code upon arrival at campus gate.
2. System validates:
   - Pass exists and has a recorded exit (`has_exited == 1`).
   - Pass is not already returned (`status != 'Used_Returned'`).
3. Upon validation:
   - Pass status transitions to `Used_Returned`.
   - `return_timestamp` and `return_gate_id` are recorded.
   - Movement request switches `movement_status = 'Returned'` and `is_physically_outside = 0`.
   - System evaluates delay relative to `authorized_return_until`:
     - If `now <= authorized_return_until + grace_period` (15 mins): Return logged as on-time.
     - If `now > authorized_return_until + grace_period`: Automatic curfew violation generated (`VIOL-CURFEW-YYYYMMDD-XXXX`).

---

## 3. Anti-Replay & Poka-Yoke Controls

| Scenario | System Defense | HTTP Code | Error Response |
|---|---|---|---|
| Scan expired gate pass | Expiration verification against `authorized_return_until` | `400 Bad Request` | `"Gate pass has expired. Authorized return was <TS>."` |
| Attempt second exit on same pass | `has_exited == 1` check | `400 Bad Request` | `"Single-entry pass has already been used for gate departure."` |
| Attempt return scan without recorded departure | `has_exited == 0` check | `400 Bad Request` | `"Invalid Return: Student has no recorded gate exit."` |
| Student attempts self-approval of outpass | Actor role validation | `403 Forbidden` | `"Unauthorized: Students cannot approve their own movement requests."` |
