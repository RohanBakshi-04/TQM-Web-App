"""
Centralized Structured JSON Logging & Sensitive Data Redaction Engine.
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & High Operational Reliability
Phase 54 / Module 4.39: Logging, Monitoring, Observability & System Health
"""

import re
import sys
import json
import uuid
import logging
import sqlite3
import threading
from collections import deque
from datetime import datetime, timezone
from contextvars import ContextVar
from typing import Optional, Dict, Any, List

# Context variables for distributed request tracing
current_correlation_id: ContextVar[str] = ContextVar("current_correlation_id", default="")
current_request_id: ContextVar[str] = ContextVar("current_request_id", default="")
current_user_id: ContextVar[Optional[int]] = ContextVar("current_user_id", default=None)

# Sensitive patterns requiring automatic masking/redaction
SENSITIVE_KEY_PATTERNS = re.compile(
    r"(password|passwd|secret|token|jwt|api_?key|auth|bearer|private_?key|access_?token|"
    r"refresh_?token|credit_?card|card_?number|cvv|ssn|aadhaar|pin)",
    re.IGNORECASE
)

JWT_REGEX = re.compile(r"eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}")
BEARER_REGEX = re.compile(r"Bearer\s+[a-zA-Z0-9\._\-]+", re.IGNORECASE)
CREDIT_CARD_REGEX = re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")
EMAIL_PASSWORD_URL_REGEX = re.compile(r"(://[^:]+:)([^@]+)(@)")


def redact_sensitive_value(value: Any) -> Any:
    """Recursively redacts sensitive dictionary keys, strings, and sensitive regex patterns."""
    if isinstance(value, dict):
        redacted = {}
        for k, v in value.items():
            if SENSITIVE_KEY_PATTERNS.search(str(k)):
                redacted[k] = "[REDACTED]"
            else:
                redacted[k] = redact_sensitive_value(v)
        return redacted
    elif isinstance(value, list):
        return [redact_sensitive_value(item) for item in value]
    elif isinstance(value, str):
        s = value
        s = JWT_REGEX.sub("[REDACTED_JWT]", s)
        s = BEARER_REGEX.sub("Bearer [REDACTED_TOKEN]", s)
        s = CREDIT_CARD_REGEX.sub("[REDACTED_CARD]", s)
        s = EMAIL_PASSWORD_URL_REGEX.sub(r"\1[REDACTED]\3", s)
        return s
    return value


class CircularLogBuffer:
    """Thread-safe circular in-memory buffer storing the latest N structured log entries."""
    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self.buffer: deque = deque(maxlen=capacity)
        self.lock = threading.Lock()

    def append(self, log_entry: Dict[str, Any]):
        with self.lock:
            self.buffer.append(log_entry)

    def get_recent(self, limit: int = 100, level: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.lock:
            entries = list(self.buffer)
        if level:
            level_upper = level.upper()
            entries = [e for e in entries if e.get("level") == level_upper]
        return entries[-limit:]


_global_buffer = CircularLogBuffer(capacity=1000)


def get_log_buffer() -> CircularLogBuffer:
    return _global_buffer


class StructuredJSONFormatter(logging.Formatter):
    """Formats log records as structured, machine-parsable JSON lines."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.now(timezone.utc).isoformat()
        correlation_id = current_correlation_id.get() or getattr(record, "correlation_id", "")
        request_id = current_request_id.get() or getattr(record, "request_id", "")
        user_id = current_user_id.get() or getattr(record, "user_id", None)

        msg = record.getMessage()
        redacted_msg = redact_sensitive_value(msg)

        log_data: Dict[str, Any] = {
            "timestamp": timestamp,
            "level": record.levelname,
            "component": getattr(record, "component", record.name or "hms"),
            "module": record.module,
            "message": redacted_msg,
            "request_id": request_id,
            "correlation_id": correlation_id,
            "user_id": user_id,
        }

        if record.exc_info and record.exc_info[0]:
            log_data["error_category"] = record.exc_info[0].__name__
            log_data["stack_trace"] = self.formatException(record.exc_info)

        # Extra attributes
        if hasattr(record, "metadata"):
            log_data["metadata"] = redact_sensitive_value(record.metadata)
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = round(record.duration_ms, 3)
        if hasattr(record, "event_type"):
            log_data["event_type"] = record.event_type

        # Push to circular in-memory buffer
        _global_buffer.append(log_data)

        return json.dumps(log_data)


def get_structured_logger(name: str = "hms.observability") -> logging.Logger:
    """Configures or retrieves a structured logger with JSON formatting."""
    log = logging.getLogger(name)
    if not log.handlers:
        log.setLevel(logging.INFO)
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredJSONFormatter())
        log.addHandler(handler)
        log.propagate = False
    return log


obs_logger = get_structured_logger()
