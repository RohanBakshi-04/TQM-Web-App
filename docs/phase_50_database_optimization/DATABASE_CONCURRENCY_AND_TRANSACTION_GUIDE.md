# Database Concurrency, Advisory Locking & Idempotency Guide

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Zero Transactional Conflicts & Duplicate Prevention

---

### 1. The Concurrency Challenge in Institutional Operations

In high-concurrency campus environments, simultaneous write operations occur frequently:
- Multiple admissions officers attempting to allocate the same remaining bed.
- Students rapidly submitting fee payments or retrying on payment gateway timeouts.
- Storekeepers issuing inventory items concurrently from different warehouse terminals.
- Security guards recording gate outpass departures at peak checkout hours.

Without dedicated application-level concurrency control, standard database transactions can suffer from contention, race conditions, or lock timeout errors.

---

### 2. Dual-Layer Concurrency Architecture

HMS implements a robust two-tiered concurrency architecture:

```mermaid
flowchart TD
    REQ[Client Request] --> IDEM_CHK{Idempotency Key Provided?}
    
    subgraph Tier 1: Idempotency Protection
        IDEM_CHK -- Yes --> LOOKUP[Check idempotency_keys Table]
        LOOKUP -- Status: COMPLETED --> RETURN_CACHED[Return Cached Response HTTP 200/201]
        LOOKUP -- Status: IN_PROGRESS --> RETURN_409[Reject Concurrent Duplicate HTTP 409 Conflict]
        LOOKUP -- Not Found --> INSERT_IN_PROGRESS[Register Status: IN_PROGRESS]
    end
    
    subgraph Tier 2: Advisory Resource Locking
        INSERT_IN_PROGRESS --> ACQ_LOCK[Acquire Lock in db_concurrency_locks]
        IDEM_CHK -- No --> ACQ_LOCK
        ACQ_LOCK -- Lock Busy --> ERR_BUSY[Return 423 Locked / Retry with Backoff]
        ACQ_LOCK -- Lock Granted --> TX_EXEC[Execute BEGIN IMMEDIATE SQLite Transaction]
    end

    subgraph Tier 3: Transaction Execution & Release
        TX_EXEC --> COMMIT[Commit Changes]
        COMMIT --> REL_LOCK[Release Advisory Lock]
        REL_LOCK --> IDEM_DONE[Update idempotency_keys to COMPLETED with Response]
        IDEM_DONE --> CLIENT_RESP[Return HTTP 200/201 to Client]
    end
```

---

### 3. Application Advisory Locks (`db_concurrency_locks`)

#### 3.1 Schema & Mechanics
The table `db_concurrency_locks` tracks active resource-level mutexes:
```sql
CREATE TABLE db_concurrency_locks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lock_resource TEXT NOT NULL UNIQUE,
    lock_type TEXT NOT NULL DEFAULT 'EXCLUSIVE',
    acquired_by_thread TEXT NOT NULL,
    acquired_by_user_id INTEGER NULL,
    acquired_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL
);
```

#### 3.2 Automatic Expiry & Deadlock Prevention
To guarantee that a crashed process or hung network connection never blocks a resource permanently:
1. Every lock defines an `expires_at` timestamp (default: 30 seconds).
2. Prior to evaluating a lock request, `acquire_concurrency_lock()` executes:
   ```sql
   DELETE FROM db_concurrency_locks WHERE expires_at < CURRENT_TIMESTAMP;
   ```
3. If an expired lock existed, it is cleanly evicted and the new requester immediately acquires the lock without administrative intervention.

---

### 4. Idempotency Token Lifecycle (`idempotency_keys`)

To prevent accidental duplicate payments, double bed assignments, or duplicate gate passes:
1. The client sends an `Idempotency-Key: <UUID>` HTTP header on mutative `POST` / `PUT` endpoints.
2. The server records the request with `status = 'IN_PROGRESS'`.
3. If a duplicate request arrives while the first is executing, the server returns an HTTP 409 Conflict.
4. Once the operation successfully commits, the server stores the HTTP status code and response payload in `idempotency_keys` with `status = 'COMPLETED'`.
5. Any subsequent network retries or identical submissions within the TTL window (default: 24 hours) return the original cached response with zero database re-execution.
