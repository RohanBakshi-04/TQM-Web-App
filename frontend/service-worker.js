// HMS Progressive Web App (PWA) Service Worker
const CACHE_NAME = 'hms-tqm-cache-v1';
const STATIC_ASSETS = [
    '/',
    '/static/index.html',
    '/static/css/tailwind.css',
    '/static/js/app.js',
    '/static/js/api.js',
    '/manifest.json'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return cache.addAll(STATIC_ASSETS).catch((err) => {
                console.warn('Pre-cache asset warning:', err);
            });
        }).then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) => {
            return Promise.all(
                keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
            );
        }).then(() => self.clients.claim())
    );
});

self.addEventListener('fetch', (event) => {
    const request = event.request;
    const url = new URL(request.url);

    // Bypass caching for dynamic backend API requests and auth mutations
    if (url.pathname.startsWith('/api/') || request.method !== 'GET') {
        event.respondWith(
            fetch(request).catch(() => {
                return new Response(JSON.stringify({ error: "Offline: Network unavailable." }), {
                    status: 503,
                    headers: { "Content-Type": "application/json" }
                });
            })
        );
        return;
    }

    // Network-First with Stale-While-Revalidate fallback for static assets
    event.respondWith(
        fetch(request)
            .then((networkResponse) => {
                if (networkResponse && networkResponse.status === 200) {
                    const responseClone = networkResponse.clone();
                    caches.open(CACHE_NAME).then((cache) => cache.put(request, responseClone));
                }
                return networkResponse;
            })
            .catch(async () => {
                const cachedResponse = await caches.match(request);
                if (cachedResponse) return cachedResponse;
                if (request.headers.get('accept') && request.headers.get('accept').includes('text/html')) {
                    return caches.match('/');
                }
                return new Response("Offline resource unavailable", { status: 503 });
            })
    );
});
