/* Service worker for the Soil Analytics PWA (Week 8).

   Caching policy, and why:

   App shell (HTML, CSS, JS, icons)  cache-first, so the app opens instantly and
                                     works with no network at all.
   API requests (/api/...)           network-only. Soil records are personal and
                                     change; a stale reading shown as current
                                     would be worse than an honest error.
   Stored images                     never cached by the worker. They are private
                                     to one farmer and are served with
                                     Cache-Control: private.

   On logout the app sends CLEAR_CACHES, which empties everything. A shared
   phone must not leave one farmer's data reachable by the next person.
*/

const VERSION = "v7";
const SHELL_CACHE = `soil-shell-${VERSION}`;
const OFFLINE_URL = "/static/offline.html";

const SHELL_ASSETS = [
  "/",
  "/static/css/styles.css",
  "/static/fonts/archivo-latin-wght-normal.woff2",
  "/static/js/i18n.js",
  "/static/js/help.js",
  "/static/js/voice.js",
  "/static/js/pwa.js",
  "/static/js/app.js",
  "/static/js/advisory.js",
  "/static/offline.html",
  "/manifest.webmanifest",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) =>
      // addAll fails the whole install if any single file 404s, so add them
      // individually and let the worker install even if one is missing.
      Promise.all(SHELL_ASSETS.map((url) =>
        cache.add(new Request(url, { cache: "reload" })).catch(() => undefined)
      ))
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k.startsWith("soil-shell-") && k !== SHELL_CACHE)
            .map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("message", (event) => {
  const data = event.data || {};
  if (data.type === "CLEAR_CACHES") {
    event.waitUntil(
      caches.keys()
        .then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
        .then(() => {
          if (event.source) event.source.postMessage({ type: "CACHES_CLEARED" });
        })
    );
  }
  if (data.type === "SKIP_WAITING") self.skipWaiting();
});

function isApiRequest(url) {
  return url.pathname.startsWith("/api/") || url.pathname === "/docs" || url.pathname === "/openapi.json";
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Never serve a cached answer for personal data.
  if (isApiRequest(url)) {
    event.respondWith(
      fetch(request).catch(() =>
        new Response(
          JSON.stringify({
            detail: "You are offline. Soil records are not available without a connection, " +
                    "because a stale reading shown as current could be acted on.",
            offline: true,
          }),
          { status: 503, headers: { "Content-Type": "application/json" } }
        )
      )
    );
    return;
  }

  // Navigations: network first so a deployed update is picked up, with the
  // cached shell and then the offline page as fallbacks.
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request)
        .then((response) => {
          const copy = response.clone();
          caches.open(SHELL_CACHE).then((cache) => cache.put("/", copy)).catch(() => {});
          return response;
        })
        .catch(() => caches.match("/").then((cached) => cached || caches.match(OFFLINE_URL)))
    );
    return;
  }

  // Everything else (shell assets): cache first, refresh in the background.
  event.respondWith(
    caches.match(request).then((cached) => {
      const network = fetch(request)
        .then((response) => {
          if (response && response.status === 200 && response.type === "basic") {
            const copy = response.clone();
            caches.open(SHELL_CACHE).then((cache) => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => cached);
      return cached || network;
    })
  );
});
