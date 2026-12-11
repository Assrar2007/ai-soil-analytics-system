/* Progressive Web App wiring: service worker, install prompt, connection state.

   Loaded before app.js. Everything here degrades to nothing: a browser with no
   service worker support, or a page served over plain HTTP from somewhere other
   than localhost, simply runs the app as an ordinary website. */
"use strict";

let deferredInstallPrompt = null;
let swRegistration = null;

/* ---------- Service worker ---------- */

async function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) return null;
  // A worker needs a secure context. localhost counts as secure, which is why
  // the app is installable in development without a certificate.
  if (!window.isSecureContext) {
    console.info("[pwa] Not a secure context, so offline support is off. Serve over HTTPS.");
    return null;
  }
  try {
    swRegistration = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
    return swRegistration;
  } catch (err) {
    // Registration failing must never stop the app loading.
    console.warn("[pwa] Service worker registration failed:", err);
    return null;
  }
}

/* Empty every cache the worker holds. Called on logout: the cached shell is
   not personal, but a shared device should not keep one account's offline
   state available to the next person who opens the app. */
async function clearOfflineCaches() {
  if (!("serviceWorker" in navigator)) return;
  const worker = navigator.serviceWorker.controller;
  if (worker) worker.postMessage({ type: "CLEAR_CACHES" });
  // Also clear directly, in case no worker is controlling this page yet.
  if (window.caches && caches.keys) {
    try {
      const names = await caches.keys();
      await Promise.all(names.map((n) => caches.delete(n)));
    } catch (err) {
      console.warn("[pwa] Could not clear caches:", err);
    }
  }
}

/* ---------- Install prompt ---------- */

window.addEventListener("beforeinstallprompt", (e) => {
  // Chrome fires this when the app meets the install criteria. Holding the
  // event lets the app offer installation from its own button instead of
  // relying on the browser's menu, which many people never open.
  e.preventDefault();
  deferredInstallPrompt = e;
  reflectInstallAvailability();
});

window.addEventListener("appinstalled", () => {
  deferredInstallPrompt = null;
  reflectInstallAvailability();
  if (typeof toast === "function") toast("Soil Analytics installed.");
});

function canInstall() {
  return deferredInstallPrompt !== null;
}

function isInstalled() {
  return window.matchMedia("(display-mode: standalone)").matches ||
         window.navigator.standalone === true;
}

/* Show or hide every install button on the page. Buttons are rendered by the
   pages themselves; this only toggles them, so a page that has none is fine. */
function reflectInstallAvailability() {
  document.querySelectorAll("[data-install-app]").forEach((el) => {
    el.hidden = !canInstall();
  });
}

async function promptInstall() {
  if (!deferredInstallPrompt) return false;
  deferredInstallPrompt.prompt();
  const { outcome } = await deferredInstallPrompt.userChoice;
  // The event can only be used once, whatever the person chose.
  deferredInstallPrompt = null;
  reflectInstallAvailability();
  return outcome === "accepted";
}

/* ---------- Connection state ---------- */

/* navigator.onLine only reports whether the device has a network interface up,
   not whether this server is reachable; the status pill's /api/health poll in
   app.js covers that. This bar covers the clear-cut case: no network at all. */
function reflectConnectionState() {
  const bar = document.getElementById("offline-bar");
  if (!bar) return;
  bar.hidden = navigator.onLine;
}

window.addEventListener("online", () => {
  reflectConnectionState();
  if (typeof toast === "function") toast("Back online.");
  if (typeof refreshHealth === "function") refreshHealth();
});

window.addEventListener("offline", () => {
  reflectConnectionState();
  if (typeof toast === "function") toast("You are offline. Saved records cannot be loaded.", "error");
});

/* ---------- Markup helper used by the pages ---------- */

function installCardHTML() {
  if (isInstalled()) {
    return `<p class="muted">This app is installed on this device and opens from your home screen.</p>`;
  }
  return `
    <p class="muted">Install Soil Analytics to open it from your home screen. The screens stay
      available without a connection; saved soil records still need the server.</p>
    <button class="btn secondary" type="button" data-install-app hidden>Install app</button>
    <p class="muted" style="margin-top:8px;font-size:13px">If no button appears, use your
      browser's menu — “Install app” in Chrome, or Share → “Add to Home Screen” on iOS.</p>`;
}

document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-install-app]");
  if (btn) promptInstall();
});

window.addEventListener("DOMContentLoaded", () => {
  reflectConnectionState();
  reflectInstallAvailability();
  registerServiceWorker();
});
