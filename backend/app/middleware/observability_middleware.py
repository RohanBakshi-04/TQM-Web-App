"""
Observability Request Correlation & Performance Middleware.
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time
Phase 54 / Module 4.39: Logging, Monitoring, Observability & System Health
"""

import time
import uuid
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.app.config import settings
from backend.app.utils.structured_logger import (
    obs_logger,
    current_correlation_id,
    current_request_id,
    current_user_id
)
from backend.app.services.observability_service import ObservabilityService


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """
    Enterprise Observability Middleware:
    - Automatically mints or propagates correlation and request IDs.
    - Records request duration, status codes, and endpoint performance metrics.
    - Provides defensive error sanitization and structured crash logging.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        t0 = time.perf_counter()

        # 1. Extract or generate IDs
        correlation_id = request.headers.get("X-Correlation-ID") or f"CORR-{uuid.uuid4().hex[:12].upper()}"
        request_id = request.headers.get("X-Request-ID") or f"REQ-{uuid.uuid4().hex[:8].upper()}"

        token_corr = current_correlation_id.set(correlation_id)
        token_req = current_request_id.set(request_id)

        error_category = None
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as exc:
            error_category = exc.__class__.__name__
            obs_logger.error(
                f"Unhandled exception during {request.method} {request.url.path}: {exc}",
                exc_info=True,
                extra={
                    "component": "http_middleware",
                    "request_id": request_id,
                    "correlation_id": correlation_id
                }
            )

            # Defensive error sanitization
            raw_exc = str(exc)
            if any(k in raw_exc.lower() for k in ("password", "token", "secret", "hostel_web.db", "syntax error", "traceback")):
                safe_msg = "An internal database or security exception occurred."
            else:
                safe_msg = raw_exc

            detail_msg = f"Internal server error: {safe_msg}" if settings.debug else "An internal server error occurred. Please contact the administrator."
            response = JSONResponse(
                status_code=500,
                content={
                    "detail": detail_msg,
                    "request_id": request_id,
                    "correlation_id": correlation_id
                }
            )
            status_code = 500
        finally:
            duration_ms = (time.perf_counter() - t0) * 1000.0

            # Exclude high-frequency polling/static endpoints from heavy DB metric inserts
            path = request.url.path
            is_internal_telemetry = path.startswith("/static") or path in ("/favicon.ico", "/favicon.svg")

            if not is_internal_telemetry:
                # Record in background/direct DB metrics
                try:
                    ObservabilityService.record_request_metric(
                        request_id=request_id,
                        correlation_id=correlation_id,
                        method=request.method,
                        endpoint=path,
                        status_code=status_code,
                        duration_ms=duration_ms,
                        error_category=error_category,
                        client_ip=request.client.host if request.client else None
                    )
                except Exception:
                    pass

            response.headers["X-Response-Time-Ms"] = f"{duration_ms:.3f}"
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Request-ID"] = request_id

            current_correlation_id.reset(token_corr)
            current_request_id.reset(token_req)

        return response
