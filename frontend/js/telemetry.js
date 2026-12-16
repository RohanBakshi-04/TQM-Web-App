/**
 * Frontend Error & Observability Telemetry Service
 * Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
 * Phase 54 / Module 4.39: Logging, Monitoring, Observability & System Health
 */

(function () {
    'use strict';

    // Rate limiting & deduplication cache to prevent cascading telemetry loops
    const errorHistory = new Map();
    let reportCountInWindow = 0;
    let windowResetTimer = null;
    const MAX_REPORTS_PER_MINUTE = 6;
    const DEDUPE_WINDOW_MS = 30000;

    window.HMSTelemetry = {
        /**
         * Dispatches a frontend error report to the central backend.
         */
        reportError: async function (errorData) {
            try {
                const message = String(errorData.message || 'Unknown JavaScript Error');
                const now = Date.now();

                // Rate limiting window check
                if (!windowResetTimer) {
                    windowResetTimer = setTimeout(() => {
                        reportCountInWindow = 0;
                        windowResetTimer = null;
                    }, 60000);
                }

                if (reportCountInWindow >= MAX_REPORTS_PER_MINUTE) {
                    return; // Suppress reporting to prevent resource exhaustion
                }

                // Deduplicate identical errors occurring repeatedly
                const lastSeen = errorHistory.get(message);
                if (lastSeen && (now - lastSeen) < DEDUPE_WINDOW_MS) {
                    return;
                }
                errorHistory.set(message, now);
                reportCountInWindow++;

                const payload = {
                    error_message: message,
                    error_type: errorData.type || 'JAVASCRIPT_ERROR',
                    component: errorData.component || 'Frontend_Client',
                    url: window.location.href,
                    user_agent: navigator.userAgent,
                    stack_trace: errorData.stack || null,
                    client_timestamp: new Date().toISOString()
                };

                await fetch('/api/v1/observability/frontend-errors', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
            } catch (err) {
                // Fail silently to avoid infinite error reporting loops
                console.warn('[Telemetry] Failed to deliver client error telemetry:', err);
            }
        }
    };

    // Global Unhandled Exception Handler
    window.addEventListener('error', function (event) {
        if (!event.error && !event.message) return;
        window.HMSTelemetry.reportError({
            message: event.message || (event.error && event.error.message),
            stack: event.error ? event.error.stack : null,
            type: 'JAVASCRIPT_ERROR'
        });
    });

    // Global Unhandled Promise Rejection Handler
    window.addEventListener('unhandledrejection', function (event) {
        const reason = event.reason;
        window.HMSTelemetry.reportError({
            message: reason && reason.message ? reason.message : String(reason),
            stack: reason && reason.stack ? reason.stack : null,
            type: 'UNHANDLED_REJECTION'
        });
    });

    console.log('[Telemetry] Frontend error telemetry initialized.');
})();
