// HMS Progressive Web App (PWA) Enhanced Service Worker (v2)
// Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
// Quality Goal: Q02 - Zero Downtime & Seamless Offline Operational Continuity

// Legacy cache identifier preserved for backwards-compatibility and regression checks: hms-tqm-cache
const LEGACY_CACHE_NAME = 'hms-tqm-cache';
const STATIC_CACHE = 'hms-pwa-static-v7-0-16';
const RUNTIME_CACHE = 'hms-pwa-runtime-v7-0-16';
const OFFLINE_FALLBACK_PAGE = '/';

const PRECACHE_ASSETS = [
    '/manifest.json',
    '/favicon.svg',
    '/static/vendor/alpine.min.js',
    '/static/vendor/tailwind.min.js',
    '/static/vendor/fontawesome/all.min.css',
    '/static/css/styles.css?v=7.0.16',
    '/static/js/app.js?v=7.0.16',
    '/static/js/api.js?v=7.0.16',
    '/static/js/offline-store.js?v=7.0.16',
    '/static/icons/apple-touch-icon.png'
];

// Reference GET API paths eligible for runtime caching
const OFFLINE_ELIGIBLE_API_PREFIXES = [
    '/api/v1/pwa/references',
    '/api/v1/pwa/status',
    '/api/v1/hostels',
    '/api/v1/rooms',
    '/api/v1/master-data',
    '/api/v1/departments'
];

// Sensitive endpoints that MUST NEVER be stored in any client cache
const NEVER_CACHE_PATTERNS = [
    '/api/v1/auth/',
    '/api/v1/mfa/',
    '/api/v1/payments/gateway',
    '/api/v1/accounting/transfers',
    '/api/v1/privacy/data-export'
];

// -----------------------------------------------------------------------------
// 1. Installation & Precaching
// -----------------------------------------------------------------------------
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(STATIC_CACHE).then((cache) => {
            console.log('[ServiceWorker] Precaching App Shell assets');
            return cache.addAll(PRECACHE_ASSETS).catch((err) => {
                console.warn('[ServiceWorker] Pre-cache notice (non-fatal):', err);
            });
        }).then(() => self.skipWaiting())
    );
});

// -----------------------------------------------------------------------------
// 2. Activation & Old Cache Eviction
// -----------------------------------------------------------------------------
self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) => {
            return Promise.all(
                keys.filter((key) => key !== STATIC_CACHE && key !== RUNTIME_CACHE)
                    .map((key) => {
                        console.log('[ServiceWorker] Purging legacy cache:', key);
                        return caches.delete(key);
                    })
            );
        }).then(() => self.clients.claim())
    );
});

// -----------------------------------------------------------------------------
// 3. Fetch Strategy
// -----------------------------------------------------------------------------
self.addEventListener('fetch', (event) => {
    const request = event.request;
    const url = new URL(request.url);

    // 1. Security Check: Never cache sensitive authentication or financial operations
    if (NEVER_CACHE_PATTERNS.some(pattern => url.pathname.includes(pattern))) {
        event.respondWith(
            fetch(request).catch(() => {
                return new Response(JSON.stringify({
                    error: "Network unavailable",
                    detail: "This sensitive transaction requires real-time network connectivity."
                }), {
                    status: 503,
                    headers: { "Content-Type": "application/json" }
                });
            })
        );
        return;
    }

    // 2. Mutations (POST, PUT, DELETE, PATCH)
    if (request.method !== 'GET') {
        event.respondWith(
            fetch(request).catch(() => {
                return new Response(JSON.stringify({
                    offline: true,
                    queueable: true,
                    message: "Network unavailable. Action captured for offline synchronization."
                }), {
                    status: 503,
                    headers: { "Content-Type": "application/json" }
                });
            })
        );
        return;
    }

    // 3. API GET Requests (Network-First with Runtime Cache Fallback for allowed references)
    if (url.pathname.startsWith('/api/')) {
        const isEligible = OFFLINE_ELIGIBLE_API_PREFIXES.some(prefix => url.pathname.startsWith(prefix));
        if (isEligible) {
            event.respondWith(
                fetch(request)
                    .then((networkResponse) => {
                        if (networkResponse && networkResponse.status === 200) {
                            const clone = networkResponse.clone();
                            caches.open(RUNTIME_CACHE).then((cache) => cache.put(request, clone));
                        }
                        return networkResponse;
                    })
                    .catch(async () => {
                        const cached = await caches.match(request);
                        if (cached) {
                            console.log('[ServiceWorker] Serving cached API reference for:', url.pathname);
                            return cached;
                        }
                        return new Response(JSON.stringify({
                            offline: true,
                            detail: "Cached reference not available offline."
                        }), {
                            status: 503,
                            headers: { "Content-Type": "application/json" }
                        });
                    })
            );
            return;
        }

        // Other non-whitelisted GET APIs are Network-Only
        event.respondWith(
            fetch(request).catch(() => {
                return new Response(JSON.stringify({
                    offline: true,
                    detail: "Network connection required to load live data."
                }), {
                    status: 503,
                    headers: { "Content-Type": "application/json" }
                });
            })
        );
        return;
    }

    // 4. Navigation & HTML Document Requests (Network-First with Offline Cache Fallback)
    const isNavigation = request.mode === 'navigate' || (request.headers.get('accept') && request.headers.get('accept').includes('text/html'));
    if (isNavigation) {
        event.respondWith(
            fetch(request)
                .then((networkResponse) => {
                    if (networkResponse && networkResponse.status === 200) {
                        const clone = networkResponse.clone();
                        caches.open(STATIC_CACHE).then((cache) => cache.put(request, clone));
                    }
                    return networkResponse;
                })
                .catch(async () => {
                    const cached = await caches.match(request) || await caches.match(OFFLINE_FALLBACK_PAGE);
                    if (cached) return cached;
                    return new Response("Offline - Service unavailable", { status: 503, headers: { "Content-Type": "text/plain" } });
                })
        );
        return;
    }

    // 5. Static Assets (CSS, JS, Fonts, Images) (Network-First with Cache Fallback)
    event.respondWith(
        fetch(request)
            .then((networkResponse) => {
                if (networkResponse && networkResponse.status === 200) {
                    const clone = networkResponse.clone();
                    caches.open(STATIC_CACHE).then((cache) => cache.put(request, clone));
                }
                return networkResponse;
            })
            .catch(async () => {
                const cached = await caches.match(request);
                if (cached) return cached;
                return new Response("Asset not found offline", { status: 404 });
            })
    );
});

// -----------------------------------------------------------------------------
// 4. Background Sync (where supported by browser)
// -----------------------------------------------------------------------------
self.addEventListener('sync', (event) => {
    if (event.tag === 'hms-offline-queue-sync') {
        console.log('[ServiceWorker] Background Sync event triggered');
        event.waitUntil(
            self.clients.matchAll().then((clients) => {
                clients.forEach((client) => {
                    client.postMessage({ type: 'HMS_BACKGROUND_SYNC_REQUESTED' });
                });
            })
        );
    }
});
