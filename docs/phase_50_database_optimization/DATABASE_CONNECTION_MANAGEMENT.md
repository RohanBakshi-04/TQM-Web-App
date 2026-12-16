# Database Connection Lifecycle & Pool Management Guide

## Enterprise Edition — Module 4.35 (Phase 50 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality SLA:** Q05 - Response Time Reduction (< 10ms SLA)

---

### 1. Connection Lifecycle in FastAPI

FastAPI services manage SQLite connections using context managers and request dependency injection:

```python
from backend.app.database.connection import get_db_connection

def get_db():
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()
```

#### 1.1 Key Connection Rules
1. **Thread Isolation**: In multi-threaded Uvicorn worker environments, each thread initializes its own isolated connection (`check_same_thread=False` with individual connection instances).
2. **Contextual Cleanup**: Every connection is guaranteed to close in a `finally` block or context exit, returning resources to the OS and releasing memory-mapped pages.
3. **Explicit Transaction Boundaries**: Write operations explicitly open transactions with `BEGIN IMMEDIATE` to prevent intermediate read-locks from escalating into write deadlocks.

---

### 2. PRAGMA Initialization on Connect

Whenever `get_db_connection()` executes, it immediately applies performance-tuned PRAGMAs:
```python
conn.execute("PRAGMA journal_mode = WAL;")
conn.execute("PRAGMA synchronous = NORMAL;")
conn.execute("PRAGMA busy_timeout = 30000;")
conn.execute("PRAGMA cache_size = -64000;")
conn.execute("PRAGMA temp_store = MEMORY;")
conn.execute("PRAGMA mmap_size = 268435456;")
conn.execute("PRAGMA foreign_keys = ON;")
```

---

### 3. Monitoring Connection Health & Diagnostics

Authorized administrators can review connection diagnostics via `GET /api/v1/database/diagnostics`:
- Total active SQLite connection handles
- Cache hit ratio
- Current WAL frames waiting for checkpoint
- Database file size and freelist page counts
- Query execution timings
