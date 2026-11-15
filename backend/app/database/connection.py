"""SQLite connection manager with WAL mode and foreign key enforcement.

Course: BBAT104 - Fundamentals of TQM
Quality Goal: Q05 - Reduce Response Time
"""

import os
import sqlite3
from typing import Optional
from backend.app.config import settings
from backend.app.utils.logger import logger


def get_db_path(custom_path: Optional[str] = None) -> str:
    """Return absolute path to database, ensuring parent directory exists."""
    path = custom_path or settings.database_path
    if path == ":memory:":
        return ":memory:"
    if not os.path.isabs(path):
        # Resolve relative to root of Hostel Management System Web App
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        path = os.path.join(base_dir, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


import os
import sqlite3
import atexit
import threading
from queue import Queue, Empty
from typing import Dict, Optional
from backend.app.config import settings
from backend.app.utils.logger import logger


def get_db_path(custom_path: Optional[str] = None) -> str:
    """Return absolute path to database, ensuring parent directory exists."""
    path = custom_path or settings.database_path
    if path == ":memory:":
        return ":memory:"
    if not os.path.isabs(path):
        # Resolve relative to root of Hostel Management System Web App
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        path = os.path.join(base_dir, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


class _PooledConnectionProxy:
    """Thread-safe connection proxy that returns SQLite connections to the pool on close()."""

    def __init__(self, raw_conn: sqlite3.Connection, pool: "_SQLitePool", path: str):
        self._raw_conn = raw_conn
        self._pool = pool
        self._path = path
        self._closed = False

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            try:
                if self._raw_conn.in_transaction:
                    self._raw_conn.rollback()
            except Exception:
                pass
            self._pool.release(self._path, self._raw_conn)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            try:
                self._raw_conn.rollback()
            except Exception:
                pass
        else:
            try:
                if self._raw_conn.in_transaction:
                    self._raw_conn.commit()
            except Exception:
                pass
        self.close()

    def __getattr__(self, name):
        if self._closed:
            raise sqlite3.ProgrammingError("Cannot operate on a closed connection.")
        return getattr(self._raw_conn, name)


class _SQLitePool:
    """High-performance SQLite connection pool ensuring sub-millisecond query initiation."""

    def __init__(self, max_per_path: int = 512):
        self._max = max_per_path
        self._pools: Dict[str, Queue] = {}
        self._wal_initialized: set = set()
        self._lock = threading.Lock()

    def _get_queue(self, path: str) -> Queue:
        q = self._pools.get(path)
        if q is not None:
            return q
        with self._lock:
            if path not in self._pools:
                self._pools[path] = Queue(maxsize=self._max)
            return self._pools[path]

    def acquire(self, path: str) -> _PooledConnectionProxy:
        if path == ":memory:":
            conn = sqlite3.connect(":memory:", check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return _PooledConnectionProxy(conn, self, path)

        q = self._get_queue(path)
        try:
            raw = q.get_nowait()
        except Empty:
            raw = sqlite3.connect(path, timeout=30.0, check_same_thread=False)
            raw.row_factory = sqlite3.Row
            raw.execute("PRAGMA foreign_keys = ON;")
            raw.execute("PRAGMA synchronous = NORMAL;")
            raw.execute("PRAGMA busy_timeout = 30000;")
            raw.execute("PRAGMA mmap_size = 268435456;")
            raw.execute("PRAGMA cache_size = -64000;")
            raw.execute("PRAGMA temp_store = MEMORY;")
            if path not in self._wal_initialized:
                with self._lock:
                    if path not in self._wal_initialized:
                        try:
                            cur = raw.execute("PRAGMA journal_mode;")
                            if cur.fetchone()[0].lower() != "wal":
                                raw.execute("PRAGMA journal_mode = WAL;")
                        except Exception:
                            pass
                        self._wal_initialized.add(path)

        return _PooledConnectionProxy(raw, self, path)

    def release(self, path: str, raw_conn: sqlite3.Connection) -> None:
        if path == ":memory:":
            try:
                raw_conn.close()
            except Exception:
                pass
            return

        q = self._get_queue(path)
        try:
            q.put_nowait(raw_conn)
        except Exception:
            try:
                raw_conn.close()
            except Exception:
                pass


_GLOBAL_POOL = _SQLitePool(max_per_path=512)


def _close_pools() -> None:
    """Close all idle pooled connections upon application shutdown."""
    with _GLOBAL_POOL._lock:
        for q in _GLOBAL_POOL._pools.values():
            while not q.empty():
                try:
                    conn = q.get_nowait()
                    conn.close()
                except Exception:
                    pass


atexit.register(_close_pools)


def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Create or acquire a high-performance SQLite connection from the pool.

    Q05 Optimization & Reliability PRAGMAs:
    - WAL Mode: Non-blocking concurrent reads and writes.
    - Foreign Keys: Enforced relational consistency.
    - Synchronous=NORMAL: Low transaction latency with ACID guarantees.
    - Busy Timeout: 5000ms prevents lock contention errors.
    - Connection Pooling: Reuses open OS file descriptors to eliminate Windows CreateFile latency.
    """
    path = get_db_path(db_path)
    return _GLOBAL_POOL.acquire(path)

