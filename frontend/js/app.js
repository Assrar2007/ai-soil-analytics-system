/* Soil Analytics — single-page frontend (plain JavaScript, no build step). */
"use strict";

const MEASURES = [
  { key: "nitrogen", label: "Nitrogen (N)", short: "N", unit: "kg/ha", max: 2000, color: "var(--c-n)", hint: "Available N, 0–2000" },
  { key: "phosphorus", label: "Phosphorus (P)", short: "P", unit: "kg/ha", max: 500, color: "var(--c-p)", hint: "Available P, 0–500" },
  { key: "potassium", label: "Potassium (K)", short: "K", unit: "kg/ha", max: 3000, color: "var(--c-k)", hint: "Available K, 0–3000" },
  { key: "ph", label: "pH", short: "pH", unit: "pH", max: 14, color: "var(--c-ph)", hint: "0–14 scale" },
  { key: "organic_matter", label: "Organic matter", short: "OM", unit: "%", max: 100, color: "var(--c-om)", hint: "Percent by weight, 0–100" },
  { key: "moisture", label: "Moisture", short: "Moist.", unit: "%", max: 100, color: "var(--c-moist)", hint: "Percent, 0–100" },
];

const ICONS = {
  dashboard: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 12h18M3 6h18M3 18h11"/></svg>',
  test: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3"/><path d="M7.5 14h9"/></svg>',
  upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>',
  history: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
  farm: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 20h18"/><path d="M5 20v-8l7-5 7 5v8"/><path d="M10 20v-5h4v5"/></svg>',
  camera: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 8h3l2-2h8l2 2h3v12H3z"/><circle cx="12" cy="13" r="3.5"/></svg>',
  advisory: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 21c0-5 2.5-8 7-9-1 5-3.5 8-7 9z"/><path d="M12 21c0-4-2-6.5-6-7.5 1 4.5 2.8 6.8 6 7.5z"/><path d="M12 21v-7"/></svg>',
  trends: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 19h16"/><path d="M4 15l4.5-5 3.5 3 4-6 4 4.5"/></svg>',
  settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="3"/><path d="M12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M18.4 5.6l-1.8 1.8M7.4 16.6l-1.8 1.8"/></svg>',
  docs: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M8 4h8l4 4v12H8z"/><path d="M4 8v12h4"/><path d="M11 12h6M11 16h6"/></svg>',
};

const state = { farmer: null, health: null, healthTimer: null };

/* Page functions fetch their data asynchronously. If the person navigates while
   a fetch is still in flight, the slower, older page would otherwise write its
   markup into the new page's container — the farm form showed the dashboard's
   content under the farm form's breadcrumbs. Every render takes the next
   sequence number; a page that is no longer the current one drops its write. */
let renderSeq = 0;

function stale(seq) { return seq !== renderSeq; }



/* The live camera stream, held outside the page so it can always be stopped —
   leaving it running would keep the camera light on after navigating away. */
let activeCameraStream = null;

function stopActiveCamera() {
  if (activeCameraStream) {
    activeCameraStream.getTracks().forEach((track) => track.stop());
    activeCameraStream = null;
  }
}
window.addEventListener("hashchange", stopActiveCamera);
window.addEventListener("pagehide", stopActiveCamera);

/* ---------- helpers ---------- */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fmt(value, digits = 2) {
  if (value === null || value === undefined || value === "") return "–";
  const n = Number(value);
  if (!Number.isFinite(n)) return "–";
  return n.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: digits });
}
function fmtDate(iso) {
  if (!iso) return "–";
  const d = new Date(iso.length === 10 ? iso + "T00:00:00" : iso);
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}
function fmtDateTime(iso) {
  return iso ? new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "–";
}
function fmtBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}
function todayISO() {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}
function parseHash() {
  const raw = location.hash.replace(/^#/, "") || "/dashboard";
  const [path, query = ""] = raw.split("?");
  return { path, parts: path.split("/").filter(Boolean), params: new URLSearchParams(query) };
}
function go(hash) {
  if (location.hash === hash) render();
  else location.hash = hash;
}

function toast(message, type = "success") {
  const el = document.createElement("div");
  el.className = `toast ${type === "error" ? "error" : ""}`;
  el.textContent = message;
  $("#toasts").appendChild(el);
  setTimeout(() => el.remove(), type === "error" ? 7000 : 4000);
}

function confirmDialog(title, text, okLabel = "Delete") {
  const dialog = $("#confirm-dialog");
  $("#confirm-title").textContent = title;
  $("#confirm-text").textContent = text;
  $("#confirm-ok").textContent = okLabel;
  return new Promise((resolve) => {
    const finish = (value) => { dialog.close(); cleanup(); resolve(value); };
    const ok = () => finish(true);
    const cancel = () => finish(false);
    const onClose = () => { cleanup(); resolve(false); };
    function cleanup() {
      $("#confirm-ok").removeEventListener("click", ok);
      $("#confirm-cancel").removeEventListener("click", cancel);
      dialog.removeEventListener("close", onClose);
    }
    $("#confirm-ok").addEventListener("click", ok);
    $("#confirm-cancel").addEventListener("click", cancel);
    dialog.addEventListener("close", onClose);
    dialog.showModal();
  });
}

function setBusy(button, busy, label) {
  if (!button) return;
  if (busy) {
    button.dataset.label = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `<span class="spinner" aria-hidden="true"></span>${esc(label || "Working…")}`;
  } else {
    button.disabled = false;
    if (button.dataset.label) button.innerHTML = button.dataset.label;
  }
}

/* ---------- API ---------- */
class ApiError extends Error {
  constructor(status, detail, errors = [], headers = null) {
    super(detail);
    this.status = status;
    this.errors = errors;
    this.headers = headers;
  }
}

async function api(path, { method = "GET", body, form, quiet401 = false } = {}) {
  const opts = { method, credentials: "same-origin", headers: { Accept: "application/json" } };
  if (form) opts.body = form;
  else if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(path, opts);
  } catch (err) {
    setHealth({ api: "down" });
    throw new ApiError(0, "Cannot reach the server. Check that it is still running (python run.py).");
  }
  if (res.status === 204) return null;
  let data = null;
  const text = await res.text();
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }
  if (!res.ok) {
    const detail = (data && data.detail) || `Request failed (${res.status}).`;
    if (res.status === 503) setHealth({ api: "ok", database: "unavailable" });
    if (res.status === 401 && !quiet401 && state.farmer) {
      state.farmer = null;
      toast("Your session has ended. Please log in again.", "error");
      go("#/login");
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail), (data && data.errors) || [], res.headers);
  }
  if (state.health && state.health.database !== "ok" && res.ok) refreshHealth();
  return data;
}

/* ---------- Health ---------- */
function setHealth(h) {
  state.health = h;
  const pill = $("#status-pill");
  const banner = $("#db-banner");
  if (!pill) return;
  const down = h.api === "down" || h.database !== "ok";
  pill.className = `status-pill ${down ? "down" : "ok"}`;
  pill.innerHTML = `<i></i>${h.api === "down" ? "Server unreachable" : h.database === "ok" ? "Database connected" : "Database unavailable"}`;
  if (banner) {
    banner.hidden = !down;
    banner.textContent = h.api === "down"
      ? "The server cannot be reached. Start it again with “python run.py”, then reload this page."
      : "PostgreSQL is not reachable, so records cannot be saved or loaded. Start PostgreSQL and check DATABASE_URL in .env. This page reconnects automatically.";
  }
}
async function refreshHealth() {
  try {
    const res = await fetch("/api/health", { credentials: "same-origin" });
    setHealth(await res.json());
  } catch {
    setHealth({ api: "down" });
  }
}

/* ---------- Shell ---------- */
function shell(active, crumbs, inner) {
  const nav = [
    ["dashboard", "#/dashboard", t("nav.dashboard"), ICONS.dashboard],
    ["farms", "#/farms", t("nav.farms"), ICONS.farm],
    ["test", "#/tests/new", t("nav.test"), ICONS.test],
    ["upload", "#/upload", t("nav.upload"), ICONS.upload],
    ["advisory", "#/advisory", t("nav.advisory"), ICONS.advisory],
    ["trends", "#/trends", t("nav.trends"), ICONS.trends],
    ["history", "#/history", t("nav.history"), ICONS.history],
    ["settings", "#/settings", t("nav.settings"), ICONS.settings],
  ];
  return `
  <div class="shell">
    <aside class="sidebar">
      <a class="brand" href="#/dashboard">
        <span class="brand-mark" aria-hidden="true"><span></span><span></span><span></span><span></span></span>
        <span class="brand-name">Soil Analytics<small>Nutrient records &amp; images</small></span>
      </a>
      <nav class="nav" aria-label="Main">
        ${nav.map(([key, href, label, icon]) => `<a href="${href}" ${key === active ? 'aria-current="page"' : ""}>${icon}${label}</a>`).join("")}
        <a href="/docs" target="_blank" rel="noopener">${ICONS.docs}API documentation</a>
      </nav>
      <div class="sidebar-foot">
        <div><strong>${esc(state.farmer.full_name)}</strong>${esc(state.farmer.email)}</div>
        <button class="link-btn" id="logout-btn" type="button">${t("nav.logout")}</button>
      </div>
    </aside>
    <div class="main">
      <div class="topbar">
        <div class="crumbs">${crumbs}</div>
        <span class="status-pill" id="status-pill"><i></i>Checking database…</span>
      </div>
      <div class="banner" id="db-banner" role="alert" hidden></div>
      <main class="content" id="content">${inner}</main>
    </div>
  </div>`;
}

function mountShell(active, crumbs, inner) {
  $("#app").innerHTML = shell(active, crumbs, inner);
  $("#logout-btn").addEventListener("click", async () => {
    try { await api("/api/auth/logout", { method: "POST" }); } catch { /* ignore */ }
    state.farmer = null;
    // A shared phone must not leave one farmer's cached screens for the next
    // person who opens the app.
    if (typeof clearOfflineCaches === "function") await clearOfflineCaches();
    if (typeof stopSpeaking === "function") stopSpeaking();
    toast("Logged out.");
    go("#/login");
  });
  if (state.health) setHealth(state.health);
  else refreshHealth();
  window.scrollTo(0, 0);
}

function errorBlock(err, retryHash) {
  return `<div class="notice error">${esc(err.message)}${retryHash ? ` <a href="${retryHash}" onclick="setTimeout(render,0)">Try again</a>` : ""}</div>`;
}

/* ---------- Auth pages ---------- */
function authPage(mode) {
  const isLogin = mode === "login";
  $("#app").innerHTML = `
  <div class="auth">
    <section class="auth-intro">
      <span class="profile-strip" aria-hidden="true"><span></span><span></span><span></span><span></span></span>
      <h1>AI-Powered Soil Analytics System</h1>
      <p>For nutrient assessment and crop advisory. Record laboratory soil tests, upload soil photos, and keep both in one history.</p>
      <ul>
        <li>Store N, P, K, pH, organic matter and moisture readings</li>
        <li>Upload soil photos — each is checked on the server and preprocessed with OpenCV</li>
        <li>Everything is saved in PostgreSQL and linked to your account</li>
      </ul>
      <p class="scope">Nutrient values come from your soil test, not from photos. Image processing is classical OpenCV, not a trained AI model. The interpretation shown for each test uses simple demonstration rules.</p>
    </section>
    <section class="auth-form">
      <form id="auth-form" novalidate>
        <h2>${isLogin ? "Log in" : "Create an account"}</h2>
        <p class="muted">${isLogin ? "New here?" : "Already registered?"} <a href="${isLogin ? "#/register" : "#/login"}">${isLogin ? "Create an account" : "Log in"}</a></p>
        <div id="auth-error"></div>
        ${isLogin ? "" : field("full_name", "Full name", "text", { autocomplete: "name", required: true })}
        ${field("email", "Email", "email", { autocomplete: "email", required: true })}
        ${field("password", "Password", "password", { autocomplete: isLogin ? "current-password" : "new-password", required: true, hint: isLogin ? "" : "At least 8 characters, with a letter and a number" })}
        ${isLogin ? "" : field("phone", "Phone (optional)", "tel", { autocomplete: "tel" })}
        ${isLogin ? "" : field("location", "Village or district (optional)", "text")}
        <button class="btn" type="submit" style="width:100%;margin-top:6px">${isLogin ? "Log in" : "Create account"}</button>
      </form>
    </section>
  </div>`;
  const form = $("#auth-form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors(form);
    $("#auth-error").innerHTML = "";
    const data = Object.fromEntries(new FormData(form).entries());
    const missing = ["email", "password", ...(isLogin ? [] : ["full_name"])].filter((k) => !String(data[k] || "").trim());
    if (missing.length) {
      showFieldErrors(form, missing.map((f) => ({ field: f, message: "This field is required" })));
      return;
    }
    const btn = form.querySelector("button[type=submit]");
    setBusy(btn, true, isLogin ? "Logging in…" : "Creating account…");
    try {
      const res = await api(isLogin ? "/api/auth/login" : "/api/auth/register", { method: "POST", body: data, quiet401: true });
      state.farmer = res.farmer;
      toast(isLogin ? `Welcome back, ${res.farmer.full_name}.` : "Account created. You are logged in.");
      go("#/dashboard");
    } catch (err) {
      showFieldErrors(form, err.errors);
      $("#auth-error").innerHTML = `<div class="notice error" style="margin-bottom:14px">${esc(err.message)}</div>`;
    } finally {
      setBusy(btn, false);
    }
  });
}

function field(name, label, type = "text", o = {}) {
  const attrs = Object.entries(o.attrs || {}).map(([k, v]) => `${k}="${esc(v)}"`).join(" ");
  const input = type === "textarea"
    ? `<textarea id="f-${name}" name="${name}" ${attrs}>${esc(o.value ?? "")}</textarea>`
    : `<input id="f-${name}" name="${name}" type="${type}" value="${esc(o.value ?? "")}" ${o.autocomplete ? `autocomplete="${o.autocomplete}"` : ""} ${o.required ? "required" : ""} ${attrs} aria-describedby="e-${name}">`;
  return `
  <div class="field" data-field="${name}">
    <label for="f-${name}">${o.key ? `<span class="measure-key" style="background:${o.key}"></span>` : ""}${esc(label)}${help(name)}</label>
    ${o.unit ? `<div class="input-wrap">${input}<span class="unit">${esc(o.unit)}</span></div>` : input}
    ${o.hint ? `<span class="hint">${esc(o.hint)}</span>` : ""}
    <span class="field-error" id="e-${name}" role="alert"></span>
  </div>`;
}
function clearErrors(form) {
  $$(".field", form).forEach((f) => f.classList.remove("has-error"));
  $$(".field-error", form).forEach((e) => (e.textContent = ""));
}
function showFieldErrors(form, errors = []) {
  let first = null;
  errors.forEach(({ field: name, message }) => {
    const wrap = form.querySelector(`.field[data-field="${name}"]`);
    if (!wrap) return;
    wrap.classList.add("has-error");
    $(".field-error", wrap).textContent = message;
    first = first || wrap.querySelector("input,select,textarea");
  });
  if (first) first.focus();
}

/* ---------- Dashboard ---------- */
async function dashboardPage() {
  const seq = renderSeq;
  mountShell("dashboard", "Dashboard", `<div class="loading">Loading your records…</div>`);
  let summary, images;
  try {
    [summary, images] = await Promise.all([api("/api/dashboard/summary"), api("/api/images?limit=40")]);
  } catch (err) {
    if (stale(seq)) return;
    $("#content").innerHTML = errorBlock(err, "#/dashboard");
    return;
  }
  const band = images.items.length
    ? `<div class="record-band" aria-label="Mean colour of each uploaded photo, newest on the left">${images.items.map((img) =>
        `<a href="#/images/${img.id}" style="background:${esc(img.color_features.mean_hex)}" title="${esc(img.original_filename)} — mean colour ${esc(img.color_features.mean_hex)}"><span>#${img.id}</span></a>`).join("")}</div>`
    : `<div class="record-band empty">Your soil colour record appears here after you upload soil photos.</div>`;

  const avg = summary.averages;
  const rows = MEASURES.map((m) => `<tr><td><span class="measure-key" style="background:${m.color}"></span>${m.label}${help(m.key)}</td>
      <td class="num">${fmt(avg[m.key].average)}</td><td class="num">${fmt(avg[m.key].minimum)}</td><td class="num">${fmt(avg[m.key].maximum)}</td><td class="muted">${m.unit}</td></tr>`).join("");

  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head">
      <div><h1>Hello, ${esc(summary.farmer.full_name.split(" ")[0])}</h1><p>Your soil tests and soil photos at a glance.</p></div>
      <div class="btn-row"><a class="btn" href="#/tests/new">Record a soil test</a><a class="btn secondary" href="#/upload">Upload a soil photo</a></div>
    </div>
    <section class="record">
      ${band}
      <div class="record-body">
        <div><h2>Soil colour record</h2><p>Each band is the average colour OpenCV measured in one uploaded photo (newest first). Colour depends on lighting and is not a nutrient measurement.</p></div>
        <div class="counts">
          <div class="count"><b>${summary.farm_count}</b><small>Farms</small></div>
          <div class="count"><b>${summary.soil_test_count}</b><small>Soil tests</small></div>
          <div class="count"><b>${summary.image_count}</b><small>Soil images</small></div>
          <div class="count"><b>${summary.linked_image_count}</b><small>Images linked to a test</small></div>
        </div>
      </div>
    </section>
    <div class="two-col">
      <div class="stack">
        <section class="panel">
          <div class="panel-head"><h2>Recent soil tests</h2><a href="#/history">View all</a></div>
          ${summary.recent_tests.length ? `<div class="table-scroll"><table>
            <thead><tr><th>Sample</th><th>Date</th><th class="num">N</th><th class="num">P</th><th class="num">K</th><th class="num">pH</th></tr></thead>
            <tbody>${summary.recent_tests.map((st) => `<tr class="clickable" data-href="#/tests/${st.id}" tabindex="0">
              <td>${esc(st.sample_label)}</td><td>${fmtDate(st.sample_date)}</td><td class="num">${fmt(st.nitrogen)}</td><td class="num">${fmt(st.phosphorus)}</td><td class="num">${fmt(st.potassium)}</td><td class="num">${fmt(st.ph)}</td></tr>`).join("")}</tbody></table></div>`
            : `<div class="empty-state">No soil tests yet.<br><a class="btn" href="#/tests/new">Record your first soil test</a></div>`}
        </section>
        <section class="panel">
          <div class="panel-head"><h2>Averages across all tests</h2><span class="muted">${summary.soil_test_count} test${summary.soil_test_count === 1 ? "" : "s"}</span></div>
          <div class="table-scroll"><table><thead><tr><th>Measure</th><th class="num">Average</th><th class="num">Min</th><th class="num">Max</th><th>Unit</th></tr></thead><tbody>${rows}</tbody></table></div>
        </section>
      </div>
      <section class="panel">
        <div class="panel-head"><h2>Latest images</h2><a href="#/history?tab=images">View all</a></div>
        ${summary.recent_images.length ? `<div class="thumbs">${summary.recent_images.map(thumb).join("")}</div>`
          : `<div class="empty-state">No soil images yet.<br><a class="btn" href="#/upload">Upload a soil photo</a></div>`}
      </section>
    </div>`;
  bindRowLinks();
}

function thumb(img) {
  const warn = img.quality && img.quality.warnings && img.quality.warnings.length;
  return `<a class="thumb" href="#/images/${img.id}"><img src="${img.urls.processed}" alt="Processed soil image ${esc(img.original_filename)}" loading="lazy">
    <div><span>${esc(img.original_filename)}</span><span>${warn ? '<span class="badge warn">Check</span>' : ""}</span></div></a>`;
}
function bindRowLinks() {
  $$("tr[data-href]").forEach((tr) => {
    tr.addEventListener("click", (e) => { if (!e.target.closest("button,a")) go(tr.dataset.href); });
    tr.addEventListener("keydown", (e) => { if (e.key === "Enter") go(tr.dataset.href); });
  });
}


/* ---------- Farms ---------- */
const IRRIGATION = ["rainfed", "canal", "borewell", "well", "drip", "sprinkler", "tank", "other"];

function farmSubtitle(f) {
  const where = [f.village, f.district, f.state].filter(Boolean).join(", ");
  const bits = [];
  if (where) bits.push(where);
  if (f.area_acres) bits.push(`${fmt(f.area_acres)} acres`);
  if (f.irrigation_source) bits.push(f.irrigation_source);
  return bits.join(" · ");
}

async function farmsPage(params) {
  const seq = renderSeq;
  mountShell("farms", "My farms", `<div class="loading">Loading your farms…</div>`);
  const search = params.get("q") || "";
  let data;
  try {
    data = await api(`/api/farms?limit=100${search ? `&search=${encodeURIComponent(search)}` : ""}`);
  } catch (err) { if (stale(seq)) return; $("#content").innerHTML = errorBlock(err, "#/farms"); return; }

  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head">
      <div><h1>My farms</h1><p>Each farm is a field or plot. Soil tests and photos are recorded against it.</p></div>
      <div class="btn-row"><a class="btn" href="#/farms/new">Add a farm</a></div>
    </div>
    <div class="toolbar">
      <input type="search" id="farm-q" placeholder="Search name, village or district" value="${esc(search)}" aria-label="Search farms">
      <span class="muted" style="margin-left:auto">${data.total} farm${data.total === 1 ? "" : "s"}</span>
    </div>
    <div id="farm-list"></div>`;

  let timer;
  $("#farm-q").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const q = $("#farm-q").value.trim();
      go(`#/farms${q ? `?q=${encodeURIComponent(q)}` : ""}`);
    }, 400);
  });

  $("#farm-list").innerHTML = data.items.length
    ? `<div class="thumbs" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr))">${data.items.map((f) => `
        <a class="panel" href="#/farms/${f.id}" style="text-decoration:none;color:inherit;display:block">
          <h3>${esc(f.name)}</h3>
          <p class="muted" style="margin:4px 0 12px;font-size:13.5px">${esc(farmSubtitle(f)) || "No location recorded"}</p>
          <div class="counts" style="gap:22px">
            <div class="count"><b>${f.soil_test_count}</b><small>Soil tests</small></div>
            <div class="count"><b>${f.image_count}</b><small>Images</small></div>
          </div>
          ${f.latest_sample_date ? `<p class="muted" style="margin:12px 0 0;font-size:13px">Last sampled ${fmtDate(f.latest_sample_date)}</p>` : ""}
        </a>`).join("")}</div>`
    : `<div class="panel empty-state">${search ? `No farms match “${esc(search)}”.`
        : `No farms yet. Add the fields you work so soil tests can be recorded against them.<br><a class="btn" href="#/farms/new">Add your first farm</a>`}</div>`;
}

async function farmFormPage(id) {
  const seq = renderSeq;
  const editing = Boolean(id);
  mountShell("farms", editing ? `<a href="#/farms">My farms</a> / Edit` : `<a href="#/farms">My farms</a> / Add a farm`,
    `<div class="loading">Loading…</div>`);
  let farm = null;
  if (editing) {
    try { farm = (await api(`/api/farms/${id}`)).farm; } catch (err) { if (stale(seq)) return; $("#content").innerHTML = errorBlock(err); return; }
  }
  const v = (k) => (farm ? farm[k] ?? "" : "");
  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head"><div><h1>${editing ? `Edit ${esc(farm.name)}` : "Add a farm"}</h1>
      <p>Only the name is required. Everything else helps later when crops and fertiliser are recommended.</p></div></div>
    <form class="panel" id="farm-form" novalidate>
      <div id="form-error"></div>
      <fieldset>
        <legend>Farm</legend>
        <div class="grid cols-2">
          ${field("name", "Farm name", "text", { value: v("name"), required: true, hint: "e.g. North field", attrs: { maxlength: 80 } })}
          ${field("area_acres", "Area", "number", { value: v("area_acres"), unit: "acres", attrs: { step: "any", min: 0.01, max: 100000, inputmode: "decimal" } })}
        </div>
      </fieldset>
      <fieldset>
        <legend>Location</legend>
        <div class="grid cols-3">
          ${field("village", "Village", "text", { value: v("village"), attrs: { maxlength: 120 } })}
          ${field("district", "District", "text", { value: v("district"), attrs: { maxlength: 120 } })}
          ${field("state", "State", "text", { value: v("state"), attrs: { maxlength: 120 } })}
        </div>
      </fieldset>
      <fieldset>
        <legend>Conditions</legend>
        <div class="grid cols-2">
          ${field("soil_type", "Soil type as you know it", "text", { value: v("soil_type"), hint: "e.g. black, red, alluvial", attrs: { maxlength: 60 } })}
          <div class="field" data-field="irrigation_source">
            <label for="f-irrigation_source">Irrigation source</label>
            <select id="f-irrigation_source" name="irrigation_source" autocomplete="off">
              <option value="">Not recorded</option>
              ${IRRIGATION.map((o) => `<option value="${o}" ${v("irrigation_source") === o ? "selected" : ""}>${o}</option>`).join("")}
            </select>
            <span class="field-error" id="e-irrigation_source" role="alert"></span>
          </div>
        </div>
      </fieldset>
      <fieldset>${field("notes", "Notes (optional)", "textarea", { value: v("notes"), attrs: { maxlength: 1000 } })}</fieldset>
      <div class="btn-row">
        <button class="btn" type="submit">${editing ? "Save changes" : "Add farm"}</button>
        <a class="btn secondary" href="${editing ? `#/farms/${id}` : "#/farms"}">Cancel</a>
      </div>
    </form>`;

  const form = $("#farm-form");
  const select = $("#f-irrigation_source");
  const chosen = v("irrigation_source") || "";
  select.value = chosen;
  requestAnimationFrame(() => { if (select.value !== chosen) select.value = chosen; });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors(form);
    $("#form-error").innerHTML = "";
    const raw = Object.fromEntries(new FormData(form).entries());
    if (!String(raw.name || "").trim()) {
      showFieldErrors(form, [{ field: "name", message: "Farm name is required" }]);
      return;
    }
    const body = {
      name: raw.name,
      village: raw.village || null, district: raw.district || null, state: raw.state || null,
      soil_type: raw.soil_type || null, irrigation_source: select.value || null,
      notes: raw.notes || null,
      area_acres: String(raw.area_acres || "").trim() === "" ? null : Number(raw.area_acres),
    };
    if (body.area_acres !== null && !(body.area_acres > 0)) {
      showFieldErrors(form, [{ field: "area_acres", message: "Must be greater than 0" }]);
      return;
    }
    const btn = form.querySelector("button[type=submit]");
    setBusy(btn, true, "Saving…");
    try {
      const saved = await api(editing ? `/api/farms/${id}` : "/api/farms", { method: editing ? "PUT" : "POST", body });
      toast(editing ? `${saved.name} updated.` : `${saved.name} added.`);
      go(`#/farms/${saved.id}`);
    } catch (err) {
      showFieldErrors(form, err.errors);
      $("#form-error").innerHTML = `<div class="notice error" style="margin-bottom:18px">${esc(err.message)}</div>`;
      setBusy(btn, false);
    }
  });
}

async function farmDetailPage(id) {
  const seq = renderSeq;
  mountShell("farms", `<a href="#/farms">My farms</a> / Farm #${esc(id)}`, `<div class="loading">Loading…</div>`);
  let detail, history;
  try {
    [detail, history] = await Promise.all([api(`/api/farms/${id}`), api(`/api/farms/${id}/soil-tests`)]);
  } catch (err) {
    if (stale(seq)) return;
    $("#content").innerHTML = errorBlock(err) + `<p style="margin-top:14px"><a href="#/farms">Back to farms</a></p>`;
    return;
  }
  const f = detail.farm, st = detail.statistics;
  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head">
      <div><h1>${esc(f.name)}</h1><p>${esc(farmSubtitle(f)) || "No location recorded"}</p></div>
      <div class="btn-row">
        <a class="btn" href="#/tests/new?farm=${f.id}">Record a soil test</a>
        <a class="btn secondary" href="#/farms/${f.id}/edit">Edit</a>
        <button class="btn danger" id="delete-farm">Delete</button>
      </div>
    </div>
    <section class="record" style="margin-bottom:0">
      <div class="record-body">
        <div><h2>${st.count} soil test${st.count === 1 ? "" : "s"}</h2>
          <p>${f.latest_sample_date ? `Last sampled ${fmtDate(f.latest_sample_date)}` : "No samples recorded yet"}</p></div>
        <div class="counts">
          <div class="count"><b>${f.soil_test_count}</b><small>Soil tests</small></div>
          <div class="count"><b>${f.image_count}</b><small>Images</small></div>
          <div class="count"><b>${f.area_acres ? fmt(f.area_acres) : "–"}</b><small>Acres</small></div>
        </div>
      </div>
    </section>
    ${f.notes ? `<section class="panel" style="margin-top:18px"><h3>Notes</h3><p style="margin-top:6px;white-space:pre-wrap">${esc(f.notes)}</p></section>` : ""}
    <div class="two-col" style="margin-top:18px">
      <section class="panel">
        <div class="panel-head"><h2>Soil test history</h2><span class="muted">${history.length}</span></div>
        ${history.length ? `<div class="table-scroll"><table>
          <thead><tr><th>Sample</th><th>Date</th>${MEASURES.map((m) => `<th class="num">${m.short}</th>`).join("")}</tr></thead>
          <tbody>${history.map((st) => `<tr class="clickable" data-href="#/tests/${st.id}" tabindex="0">
            <td>${esc(st.sample_label)}</td><td>${fmtDate(st.sample_date)}</td>
            ${MEASURES.map((m) => `<td class="num">${fmt(st[m.key])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
          : `<div class="empty-state">No soil tests for this farm yet.<br><a class="btn" href="#/tests/new?farm=${f.id}">Record a soil test</a></div>`}
      </section>
      <section class="panel">
        <div class="panel-head"><h2>Averages for this farm</h2></div>
        ${st.count ? `<div class="table-scroll"><table>
          <thead><tr><th>Measure</th><th class="num">Average</th><th class="num">Min</th><th class="num">Max</th></tr></thead>
          <tbody>${MEASURES.map((m) => `<tr><td><span class="measure-key" style="background:${m.color}"></span>${m.label}</td>
            <td class="num">${fmt(st[m.key].average)}</td><td class="num">${fmt(st[m.key].minimum)}</td><td class="num">${fmt(st[m.key].maximum)}</td></tr>`).join("")}</tbody>
          </table></div>`
          : `<p class="muted">Averages appear once this farm has soil tests.</p>`}
        <dl class="kv" style="margin-top:16px">
          <dt>Soil type</dt><dd>${esc(f.soil_type || "–")}</dd>
          <dt>Irrigation</dt><dd>${esc(f.irrigation_source || "–")}</dd>
          <dt>Added</dt><dd>${fmtDateTime(f.created_at)}</dd>
        </dl>
      </section>
    </div>`;
  bindRowLinks();
  $("#delete-farm").addEventListener("click", async () => {
    const ok = await confirmDialog(`Delete ${f.name}?`, f.soil_test_count
      ? `The farm will be removed. Its ${f.soil_test_count} soil test(s) are kept but unlinked.`
      : "The farm will be permanently removed.");
    if (!ok) return;
    try {
      await api(`/api/farms/${f.id}`, { method: "DELETE" });
      toast(`${f.name} deleted.`);
      go("#/farms");
    } catch (err) { toast(err.message, "error"); }
  });
}

/* ---------- Soil test form ---------- */
async function testFormPage(id, params) {
  const seq = renderSeq;
  const editing = Boolean(id);
  mountShell("test", editing ? `<a href="#/history">History</a> / Edit soil test #${id}` : "New soil test", `<div class="loading">Loading…</div>`);
  let test = null;
  let farms = [];
  try { farms = (await api("/api/farms?limit=100")).items; } catch { farms = []; }
  if (editing) {
    try { test = await api(`/api/soil-tests/${id}`); } catch (err) { if (stale(seq)) return; $("#content").innerHTML = errorBlock(err); return; }
  }
  const preselectFarm = editing ? (test.farm_id ? String(test.farm_id) : "")
                                : (params && params.get("farm")) || "";
  const v = (k) => (test ? test[k] : "");
  const mf = (m) => field(m.key, m.label, "number", { unit: m.unit === "pH" ? "" : m.unit, hint: m.hint, key: m.color, value: v(m.key), attrs: { step: "any", min: 0, max: m.max, inputmode: "decimal" } });
  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head"><div><h1>${editing ? `Edit soil test #${id}` : "Record a soil test"}</h1>
      <p>Enter values from a soil-testing lab report or field kit. Every value is checked again by the server before it is saved.</p></div></div>
    <form class="panel" id="test-form" novalidate>
      <div id="form-error"></div>
      <fieldset>
        <legend>Sample</legend>
        <div class="grid cols-3">
          <div class="field" data-field="farm_id">
            <label for="f-farm_id">Farm</label>
            <select id="f-farm_id" name="farm_id" autocomplete="off">
              <option value="">Not linked to a farm</option>
              ${farms.map((f) => `<option value="${f.id}">${esc(f.name)}${f.village ? ` · ${esc(f.village)}` : ""}</option>`).join("")}
            </select>
            <span class="hint">${farms.length ? "Links this reading to one of your farms." : `<a href="#/farms/new">Add a farm</a> to group readings by field.`}</span>
            <span class="field-error" id="e-farm_id" role="alert"></span>
          </div>
          ${field("sample_label", "Sample label", "text", { value: v("sample_label"), required: true, hint: "e.g. Plot A – north corner", attrs: { maxlength: 80 } })}
          ${field("sample_date", "Sample date", "date", { value: v("sample_date") || todayISO(), attrs: { max: todayISO(), min: "1990-01-01" } })}
          ${field("field_location", "Field location (optional)", "text", { value: v("field_location") || "", attrs: { maxlength: 120 } })}
        </div>
      </fieldset>
      <fieldset>
        <legend>Major nutrients</legend>
        <p class="legend-note">Available nutrient in kilograms per hectare, as reported on most soil test cards.</p>
        <div class="grid cols-3">${MEASURES.slice(0, 3).map(mf).join("")}</div>
      </fieldset>
      <fieldset>
        <legend>Soil condition</legend>
        <div class="grid cols-3">${MEASURES.slice(3).map(mf).join("")}</div>
      </fieldset>
      <fieldset>
        ${field("notes", "Notes (optional)", "textarea", { value: v("notes") || "", attrs: { maxlength: 1000 } })}
      </fieldset>
      <div class="btn-row">
        <button class="btn" type="submit">${editing ? "Save changes" : "Save soil test"}</button>
        <a class="btn secondary" href="${editing ? `#/tests/${id}` : "#/dashboard"}">Cancel</a>
      </div>
    </form>`;

  const form = $("#test-form");
  const farmSelect = $("#f-farm_id");
  const validFarm = farms.some((f) => String(f.id) === preselectFarm) ? preselectFarm : "";
  farmSelect.value = validFarm;
  requestAnimationFrame(() => { if (farmSelect.value !== validFarm) farmSelect.value = validFarm; });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors(form);
    $("#form-error").innerHTML = "";
    const raw = Object.fromEntries(new FormData(form).entries());
    const errors = [];
    if (!raw.sample_label.trim()) errors.push({ field: "sample_label", message: "Sample label is required" });
    if (raw.sample_date && raw.sample_date > todayISO()) errors.push({ field: "sample_date", message: "Sample date cannot be in the future" });
    const body = { sample_label: raw.sample_label, field_location: raw.field_location || null,
                   sample_date: raw.sample_date || null, notes: raw.notes || null,
                   farm_id: farmSelect.value ? Number(farmSelect.value) : null };
    MEASURES.forEach((m) => {
      const text = String(raw[m.key] ?? "").trim();
      const num = Number(text);
      if (text === "") errors.push({ field: m.key, message: "This field is required" });
      else if (!Number.isFinite(num)) errors.push({ field: m.key, message: "Must be a number" });
      else if (num < 0 || num > m.max) errors.push({ field: m.key, message: `Must be between 0 and ${m.max}` });
      body[m.key] = text === "" ? null : num;
    });
    if (errors.length) {
      showFieldErrors(form, errors);
      $("#form-error").innerHTML = `<div class="notice error" style="margin-bottom:18px">Some values need attention before saving.</div>`;
      return;
    }
    const btn = form.querySelector("button[type=submit]");
    setBusy(btn, true, "Saving…");
    try {
      const saved = await api(editing ? `/api/soil-tests/${id}` : "/api/soil-tests", { method: editing ? "PUT" : "POST", body });
      toast(editing ? `Soil test #${saved.id} updated.` : `Soil test #${saved.id} saved.`);
      go(`#/tests/${saved.id}`);
    } catch (err) {
      showFieldErrors(form, err.errors);
      $("#form-error").innerHTML = `<div class="notice error" style="margin-bottom:18px">${esc(err.message)}</div>`;
      setBusy(btn, false);
    }
  });
}

/* ---------- Soil test detail ---------- */
async function testDetailPage(id) {
  const seq = renderSeq;
  mountShell("history", `<a href="#/history">History</a> / Soil test #${esc(id)}`, `<div class="loading">Loading…</div>`);
  let test, interp, images;
  try {
    [test, interp, images] = await Promise.all([
      api(`/api/soil-tests/${id}`), api(`/api/soil-tests/${id}/interpretation`), api(`/api/soil-tests/${id}/images`),
    ]);
  } catch (err) {
    if (stale(seq)) return;
    $("#content").innerHTML = errorBlock(err) + `<p style="margin-top:14px"><a href="#/history">Back to history</a></p>`;
    return;
  }
  const status = (key) => interp.nutrients[key] ? `<span class="badge ${interp.nutrients[key].status}">${interp.nutrients[key].status}</span>` : "";
  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head">
      <div><h1>${esc(test.sample_label)}</h1>
        <p>Sample #${test.id} · collected ${fmtDate(test.sample_date)}${test.farm_name ? ` · <a href="#/farms/${test.farm_id}">${esc(test.farm_name)}</a>` : ""}${test.field_location ? ` · ${esc(test.field_location)}` : ""}</p></div>
      <div class="btn-row">
        <a class="btn" href="#/tests/${test.id}/advisory">${t("nav.advisory")}</a>
        <a class="btn secondary" href="#/tests/${test.id}/analysis">Full analysis</a>
        <a class="btn secondary" href="#/upload?test=${test.id}">Add soil photo</a>
        <a class="btn secondary" href="#/tests/${test.id}/edit">Edit</a>
        <button class="btn danger" id="delete-test">Delete</button>
      </div>
    </div>
    <div class="measures">${MEASURES.map((m) => `<div class="measure" style="border-top-color:${m.color}">
      <div class="label">${m.label}${help(m.key)}${status(m.key)}</div>
      <div class="value">${fmt(test[m.key])}<small>${m.unit === "pH" ? "" : m.unit}</small></div></div>`).join("")}</div>
    ${test.notes ? `<section class="panel" style="margin-top:18px"><h3>Notes</h3><p style="margin-top:6px;white-space:pre-wrap">${esc(test.notes)}</p></section>` : ""}
    <div class="two-col" style="margin-top:18px">
      <section class="panel">
        <div class="panel-head"><h2>Interpretation</h2><span class="badge rule">Rule-based demo · not a trained model</span></div>
        <div class="table-scroll"><table>
          <thead><tr><th>Nutrient</th><th class="num">Value (kg/ha)</th><th>Status</th><th>Demo band</th></tr></thead>
          <tbody>${["nitrogen", "phosphorus", "potassium"].map((k) => {
            const n = interp.nutrients[k];
            return `<tr><td>${MEASURES.find((m) => m.key === k).label}</td><td class="num">${fmt(n.value_kg_ha)}</td><td>${status(k)}</td><td class="muted">low &lt; ${n.bands_kg_ha.low_below}, high &gt; ${n.bands_kg_ha.high_above}</td></tr>`;
          }).join("")}</tbody></table></div>
        <p style="margin-top:14px"><strong>pH ${fmt(interp.ph.value)}:</strong> ${esc(interp.ph.class)}.
          ${interp.ph.example_crops_often_grown.length ? `Crops often grown in this pH range include ${esc(interp.ph.example_crops_often_grown.join(", "))}.` : "Few crops grow well without soil amendment."}</p>
        ${interp.observations.length ? `<ul>${interp.observations.map((o) => `<li>${esc(o)}</li>`).join("")}</ul>` : ""}
        <div class="notice">${esc(interp.disclaimer)}</div>
      </section>
      <section class="panel">
        <div class="panel-head"><h2>Linked soil images</h2><span class="muted">${images.length}</span></div>
        ${images.length ? `<div class="thumbs">${images.map(thumb).join("")}</div>` : `<div class="empty-state">No photos linked to this test.<br><a class="btn secondary" href="#/upload?test=${test.id}">Add soil photo</a></div>`}
        <p class="muted" style="margin-top:12px;font-size:13px">Saved ${fmtDateTime(test.created_at)}${test.updated_at !== test.created_at ? ` · updated ${fmtDateTime(test.updated_at)}` : ""}</p>
      </section>
    </div>`;
  $("#delete-test").addEventListener("click", async () => {
    const ok = await confirmDialog(`Delete soil test #${test.id}?`, images.length
      ? `“${test.sample_label}” will be removed. Its ${images.length} linked image(s) are kept but unlinked.`
      : `“${test.sample_label}” will be permanently removed.`);
    if (!ok) return;
    try {
      await api(`/api/soil-tests/${test.id}`, { method: "DELETE" });
      toast(`Soil test #${test.id} deleted.`);
      go("#/history");
    } catch (err) { toast(err.message, "error"); }
  });
}

/* ---------- Upload ---------- */
async function uploadPage(params) {
  const seq = renderSeq;
  mountShell("upload", "Upload soil image", `<div class="loading">Loading…</div>`);
  let tests = [];
  let loadError = null;
  try { tests = (await api("/api/soil-tests?limit=100&sort=newest")).items; } catch (err) { loadError = err; }
  const preselect = params.get("test");
  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head"><div><h1>Upload a soil image</h1>
      <p>Choose a file or use the camera. The server corrects orientation, checks the file, then OpenCV resizes, denoises, enhances and separates the sample from its background. Every version is stored and recorded in PostgreSQL.</p></div></div>
    ${loadError ? errorBlock(loadError) : ""}
    <div class="two-col">
      <section class="panel">
        <div class="tabs" role="tablist" style="margin-bottom:16px">
          <a href="#" id="tab-file" role="tab" aria-selected="true">Choose a file</a>
          <a href="#" id="tab-camera" role="tab" aria-selected="false">${ICONS.camera}Use the camera</a>
        </div>
        <label class="dropzone" id="dropzone" for="file-input">
          <strong>Choose a soil photo or drop it here</strong>
          <span class="muted">JPG, PNG or WEBP · up to 8 MB · at least 100×100 pixels</span>
          <input type="file" id="file-input" accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp">
        </label>
        <div id="camera-pane" hidden>
          <div class="camera-stage">
            <video id="camera-video" playsinline muted autoplay></video>
            <canvas id="camera-canvas" hidden></canvas>
            <div class="camera-overlay" id="camera-status">Starting the camera…</div>
          </div>
          <div class="btn-row" style="margin-top:12px">
            <button class="btn" id="shutter-btn" type="button" disabled>Take photo</button>
            <button class="btn secondary" id="flip-btn" type="button" disabled>Switch camera</button>
            <button class="btn secondary" id="stop-cam-btn" type="button" hidden>Stop camera</button>
          </div>
          <p class="muted" style="font-size:13px;margin-top:10px" id="camera-hint">
            Hold the phone about 30 cm above bare soil, pointing straight down.</p>
        </div>
        <div class="preview" id="preview" hidden>
          <img id="preview-img" alt="Preview of the selected file">
          <div>
            <dl class="kv" id="file-info"></dl>
            <p class="muted" id="preview-note" style="font-size:13px;margin-top:8px"></p>
          </div>
        </div>
        <div class="field" style="margin-top:18px">
          <label for="link-test">Link to soil test (optional)</label>
          <select id="link-test" autocomplete="off">
            <option value="">Do not link</option>
            ${tests.map((st) => `<option value="${st.id}" ${String(st.id) === preselect ? "selected" : ""}>#${st.id} · ${esc(st.sample_label)} · ${fmtDate(st.sample_date)}</option>`).join("")}
          </select>
          <span class="hint">Linking connects the photo to a soil test record (soil_images.soil_test_id).</span>
        </div>
        <div class="btn-row" style="margin-top:18px">
          <button class="btn" id="upload-btn" type="button">Upload and process</button>
          <button class="btn secondary" id="check-btn" type="button">Check image only</button>
          <button class="btn secondary" id="clear-btn" type="button" hidden>Clear</button>
        </div>
      </section>
      <section class="panel">
        <h2>Photo guidance</h2>
        <ul style="padding-left:18px;margin:10px 0 0;font-size:14px">
          <li>Photograph soil from about 30 cm, straight down, filling the frame.</li>
          <li>Use daylight or even shade; avoid flash and strong shadows.</li>
          <li>Place a grey card or colour chart in the corner if you have one.</li>
        </ul>
        <div class="notice" style="margin-top:14px">The server checks that the file is a genuine, complete image. It cannot confirm that the photo shows soil, and nutrient values are not estimated from photos.</div>
      </section>
    </div>
    <div id="upload-result" style="margin-top:18px"></div>`;

  // Some browsers restore a previously chosen option when the same page is reloaded,
  // which could silently link a photo to the wrong soil test. The chosen test is
  // therefore tracked here and the dropdown is corrected after the browser has
  // finished restoring, so what is uploaded always matches what is on screen.
  const select = $("#link-test");
  let linkedTestId = preselect && tests.some((st) => String(st.id) === preselect) ? preselect : "";
  const syncSelect = () => { if (select.value !== linkedTestId) select.value = linkedTestId; };
  syncSelect();
  requestAnimationFrame(syncSelect);
  select.addEventListener("change", () => { linkedTestId = select.value; });

  let file = null;
  let previewUrl = null;
  const input = $("#file-input");
  const zone = $("#dropzone");
  const resultBox = $("#upload-result");

  /* ----- camera capture (MediaDevices) ----- */
  const video = $("#camera-video");
  const canvas = $("#camera-canvas");
  const camStatus = $("#camera-status");
  stopActiveCamera();           // a stream from a previous visit must not survive
  let facing = "environment";   // rear camera first: the soil is in front of the phone
  let haveMultipleCameras = false;

  const cameraSupported = Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);

  function setCamStatus(text, kind) {
    camStatus.hidden = !text;
    camStatus.textContent = text || "";
    camStatus.className = `camera-overlay${kind ? " " + kind : ""}`;
  }

  function stopCamera() {
    stopActiveCamera();
    if (video) video.srcObject = null;
    // These elements are gone once the page has navigated away, so guard them.
    const shutter = $("#shutter-btn");
    const stopBtn = $("#stop-cam-btn");
    if (shutter) shutter.disabled = true;
    if (stopBtn) stopBtn.hidden = true;
  }

  async function startCamera() {
    if (!cameraSupported) {
      setCamStatus("This browser cannot open a camera. Choose a file instead.", "error");
      return;
    }
    stopCamera();
    setCamStatus("Starting the camera…");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: facing }, width: { ideal: 1920 }, height: { ideal: 1080 } },
        audio: false,
      });
      activeCameraStream = stream;
      video.srcObject = stream;
      await video.play().catch(() => {});
      setCamStatus("");
      $("#shutter-btn").disabled = false;
      $("#stop-cam-btn").hidden = false;
      try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        haveMultipleCameras = devices.filter((d) => d.kind === "videoinput").length > 1;
      } catch { haveMultipleCameras = false; }
      $("#flip-btn").disabled = !haveMultipleCameras;
      $("#camera-hint").textContent = haveMultipleCameras
        ? `Using the ${facing === "environment" ? "rear" : "front"} camera. Hold the phone about 30 cm above bare soil, pointing straight down.`
        : "Hold the camera about 30 cm above bare soil, pointing straight down.";
    } catch (err) {
      const name = err && err.name;
      const message =
        name === "NotAllowedError" ? "Camera access was blocked. Allow it in your browser's site settings, or choose a file instead."
        : name === "NotFoundError" || name === "OverconstrainedError" ? "No camera was found on this device. Choose a file instead."
        : name === "NotReadableError" ? "The camera is in use by another application. Close it and try again."
        : "The camera could not be started. Choose a file instead.";
      setCamStatus(message, "error");
      $("#shutter-btn").disabled = true;
      $("#flip-btn").disabled = true;
    }
  }

  function showPane(which) {
    const camera = which === "camera";
    $("#tab-file").setAttribute("aria-selected", String(!camera));
    $("#tab-camera").setAttribute("aria-selected", String(camera));
    zone.hidden = camera;
    $("#camera-pane").hidden = !camera;
    if (camera) startCamera();
    else stopCamera();
  }

  $("#tab-file").addEventListener("click", (e) => { e.preventDefault(); showPane("file"); });
  $("#tab-camera").addEventListener("click", (e) => { e.preventDefault(); showPane("camera"); });

  $("#flip-btn").addEventListener("click", () => {
    facing = facing === "environment" ? "user" : "environment";
    startCamera();
  });
  $("#stop-cam-btn").addEventListener("click", () => { stopCamera(); setCamStatus("Camera stopped."); });

  $("#shutter-btn").addEventListener("click", () => {
    if (!activeCameraStream) return;
    const w = video.videoWidth, h = video.videoHeight;
    if (!w || !h) { setCamStatus("The camera is still warming up. Try again in a moment."); return; }
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (facing === "user") {            // un-mirror the selfie view so the saved photo matches reality
      ctx.translate(w, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(video, 0, 0, w, h);
    canvas.toBlob((blob) => {
      if (!blob) { setCamStatus("The photo could not be captured. Try again.", "error"); return; }
      const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
      choose(new File([blob], `camera-${stamp}.jpg`, { type: "image/jpeg" }));
      toast("Photo captured. Check it below, then upload.");
      stopCamera();
      showPane("file");
    }, "image/jpeg", 0.92);
  });



  function choose(f) {
    file = f || null;
    resultBox.innerHTML = "";
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    $("#clear-btn").hidden = !file;
    if (!file) { $("#preview").hidden = true; return; }
    previewUrl = URL.createObjectURL(file);
    const img = $("#preview-img");
    $("#preview-note").textContent = "";
    img.onload = () => { $("#preview-note").textContent = `Browser preview: ${img.naturalWidth}×${img.naturalHeight} pixels. The server will run its own checks.`; };
    img.onerror = () => { img.removeAttribute("src"); $("#preview-note").textContent = "Your browser cannot preview this file. Upload it to see what the server says about it."; };
    img.src = previewUrl;
    $("#file-info").innerHTML = `<dt>Name</dt><dd>${esc(file.name)}</dd><dt>Size</dt><dd>${fmtBytes(file.size)}</dd><dt>Type</dt><dd>${esc(file.type || "unknown")} (reported by browser)</dd>`;
    $("#preview").hidden = false;
  }
  input.addEventListener("change", () => choose(input.files[0]));
  ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("drag"); }));
  zone.addEventListener("drop", (e) => { if (e.dataTransfer.files.length) choose(e.dataTransfer.files[0]); });
  $("#clear-btn").addEventListener("click", () => { input.value = ""; choose(null); });

  function needFile() {
    if (file) return true;
    resultBox.innerHTML = `<div class="notice warn">Choose a soil photo first.</div>`;
    return false;
  }
  function failure(err) {
    const check = err.headers && err.headers.get("X-Failed-Check");
    const existing = err.headers && err.headers.get("X-Existing-Image-Id");
    resultBox.innerHTML = `<section class="panel"><h2>Image rejected by the server</h2>
      <ul class="checks" style="margin-top:10px"><li class="fail">${esc(err.message)}</li></ul>
      <p class="muted" style="margin-top:10px;font-size:13px">HTTP ${err.status}${check ? ` · failed check: <code>${esc(check)}</code>` : ""}${existing ? ` · <a href="#/images/${esc(existing)}">Open image #${esc(existing)}</a>` : ""}</p></section>`;
    toast(err.message, "error");
  }

  $("#check-btn").addEventListener("click", async (e) => {
    if (!needFile()) return;
    const btn = e.currentTarget;
    const fd = new FormData();
    fd.append("file", file);
    setBusy(btn, true, "Checking…");
    try {
      const r = await api("/api/images/validate", { method: "POST", form: fd });
      resultBox.innerHTML = `<section class="panel"><div class="panel-head"><h2>Image passed all server checks</h2><span class="badge ok">Valid ${esc(r.detected_format.toUpperCase())}</span></div>
        <ul class="checks">${r.checks.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>
        <p class="muted" style="margin-top:10px;font-size:13px">Nothing was saved. Choose “Upload and process” to store it.</p></section>`;
    } catch (err) { failure(err); } finally { setBusy(btn, false); }
  });

  $("#upload-btn").addEventListener("click", async (e) => {
    if (!needFile()) return;
    const btn = e.currentTarget;
    const fd = new FormData();
    fd.append("file", file);
    syncSelect();
    if (linkedTestId) fd.append("soil_test_id", linkedTestId);
    setBusy(btn, true, "Uploading and processing…");
    try {
      const img = await api("/api/images", { method: "POST", form: fd });
      toast(`Image #${img.id} uploaded and processed.`);
      resultBox.innerHTML = `<div class="notice success" style="margin-bottom:18px">Saved as image #${img.id}${img.soil_test_id ? ` and linked to soil test #${img.soil_test_id}` : ""}. <a href="#/images/${img.id}">Open image record</a></div>` + imageResult(img);
    } catch (err) { failure(err); } finally { setBusy(btn, false); }
  });
}

function imageResult(img) {
  const q = img.quality;
  const c = img.color_features;
  const steps = img.preprocessing.steps || [];
  const seg = img.preprocessing.segmentation || { applied: false };
  return `
  <section class="panel compare">
    <div class="panel-head"><h2>OpenCV preprocessing: before and after</h2><a href="${img.urls.comparison}" target="_blank" rel="noopener">Open full size</a></div>
    <img src="${img.urls.comparison}" alt="Before and after preprocessing comparison">
  </section>
  <div class="two-col" style="margin-top:18px">
    <section class="panel compare">
      <div class="panel-head"><h2>Background removed</h2>${seg.applied
        ? `<span class="badge ok">${fmt(seg.foreground_ratio * 100, 0)}% kept</span>`
        : '<span class="badge warn">Full frame kept</span>'}</div>
      <img src="${img.urls.segmented}" alt="Soil sample with the background removed by GrabCut">
      <p class="muted" style="font-size:13px;margin-top:10px">${esc(seg.applied
        ? "GrabCut separated the sample from its surroundings. Black areas were judged background; the soil itself is untouched."
        : seg.reason || "GrabCut could not segment this image, so the whole frame was kept.")}</p>
    </section>
    <section class="panel compare">
      <div class="panel-head"><h2>Augmentation preview</h2><span class="badge rule">Training pipeline</span></div>
      <img src="${img.urls.augmentations}?count=4" alt="Four feature-preserving augmented variants" loading="lazy">
      <p class="muted" style="font-size:13px;margin-top:10px">Generated on request and not stored. Flips, rotations and mild
        brightness changes only, so the soil's colour — the feature a model would learn from — is preserved.</p>
    </section>
  </div>
  <div class="two-col" style="margin-top:18px">
    <section class="panel">
      <h2>Pipeline steps</h2>
      <ol class="steps" style="margin-top:12px">${steps.filter((s) => s.step !== "not_applied").map((s) => `<li><strong><code>${esc(s.step)}</code></strong>${s.params ? ` <span class="muted">${esc(Object.entries(s.params).filter(([k]) => !["resized_to", "crop_box_xywh"].includes(k)).map(([k, v]) => `${k}=${Array.isArray(v) ? v.join("×") : v}`).join(", "))}</span>` : ""}<br>${esc(s.why)}</li>`).join("")}</ol>
      ${steps.filter((s) => s.step === "not_applied").map((s) => `<div class="notice" style="margin-top:6px">${esc(s.detail)} ${esc(s.why)}</div>`).join("")}
      <h3 style="margin-top:18px">Server validation checks passed</h3>
      <ul class="checks" style="margin-top:6px">${(img.preprocessing.validation_checks || []).map((ch) => `<li>${esc(ch)}</li>`).join("")}</ul>
    </section>
    <div class="stack">
      <section class="panel">
        <div class="panel-head"><h2>Photo quality</h2>${q.acceptable ? '<span class="badge ok">No issues found</span>' : `<span class="badge warn">${q.warnings.length} warning${q.warnings.length > 1 ? "s" : ""}</span>`}</div>
        ${q.warnings.map((w) => `<div class="notice warn" style="margin-bottom:8px">${esc(w)}</div>`).join("")}
        <dl class="kv">
          <dt>Brightness</dt><dd>${fmt(q.brightness_mean_0_255, 1)} / 255</dd>
          <dt>Contrast (std. dev.)</dt><dd>${fmt(q.contrast_std_0_255, 1)}</dd>
          <dt>Sharpness</dt><dd>${fmt(q.sharpness_laplacian_var, 1)} <span class="muted">(Laplacian variance)</span></dd>
          <dt>Clipped pixels</dt><dd>${fmt(q.clipped_pixel_ratio * 100, 1)}%</dd>
        </dl>
        <p class="muted" style="font-size:13px;margin-top:10px">${esc(q.note)}</p>
      </section>
      <section class="panel">
        <h2>Colour statistics</h2>
        <div class="swatches" style="margin-top:12px">${c.dominant_colors.map((d) => `<div style="flex:${d.share};background:${esc(d.hex)}" title="${esc(d.hex)} · ${fmt(d.share * 100, 1)}%"></div>`).join("")}</div>
        <div class="swatch-legend">${c.dominant_colors.map((d) => `<span>${esc(d.hex)} ${fmt(d.share * 100, 0)}%</span>`).join("")}</div>
        <dl class="kv" style="margin-top:12px">
          <dt>Mean colour</dt><dd><span class="measure-key" style="background:${esc(c.mean_hex)}"></span>${esc(c.mean_hex)}</dd>
          <dt>Mean CIE L*a*b*</dt><dd>${c.mean_lab.map((x) => fmt(x, 1)).join(", ")}</dd>
          <dt>Mean HSV</dt><dd>${fmt(c.mean_hsv[0], 0)}°, ${fmt(c.mean_hsv[1], 0)}%, ${fmt(c.mean_hsv[2], 0)}%</dd>
        </dl>
        <p class="muted" style="font-size:13px;margin-top:10px">${esc(c.note)}</p>
      </section>
    </div>
  </div>`;
}

/* ---------- Image detail ---------- */
async function imageDetailPage(id) {
  const seq = renderSeq;
  mountShell("history", `<a href="#/history?tab=images">Images</a> / Image #${esc(id)}`, `<div class="loading">Loading…</div>`);
  let img, tests;
  try {
    [img, tests] = await Promise.all([api(`/api/images/${id}`), api("/api/soil-tests?limit=100")]);
  } catch (err) {
    if (stale(seq)) return;
    $("#content").innerHTML = errorBlock(err) + `<p style="margin-top:14px"><a href="#/history?tab=images">Back to images</a></p>`;
    return;
  }
  if (stale(seq)) return;
  $("#content").innerHTML = `
    <div class="page-head">
      <div><h1>${esc(img.original_filename)}</h1><p>Image #${img.id} · uploaded ${fmtDateTime(img.created_at)}</p></div>
      <div class="btn-row"><a class="btn secondary" href="${img.urls.original}" target="_blank" rel="noopener">Open original</a>
        <a class="btn secondary" href="${img.urls.processed}" target="_blank" rel="noopener">Open processed</a>
        <a class="btn secondary" href="${img.urls.segmented}" target="_blank" rel="noopener">Open segmented</a>
        <button class="btn danger" id="delete-image">Delete</button></div>
    </div>
    <section class="panel" style="margin-bottom:18px">
      <div class="grid cols-2">
        <dl class="kv">
          <dt>Format</dt><dd>${esc(img.image_format.toUpperCase())}</dd>
          <dt>File size</dt><dd>${fmtBytes(img.file_size_bytes)}</dd>
          <dt>Original size</dt><dd>${img.width} × ${img.height} px</dd>
          <dt>EXIF orientation</dt><dd>${img.preprocessing.exif_orientation
            ? `${img.preprocessing.exif_orientation} — ${esc(img.preprocessing.orientation_applied)}`
            : "none recorded"}</dd>
          <dt>Processed size</dt><dd>${img.processed_width} × ${img.processed_height} px</dd>
          <dt>SHA-256</dt><dd style="font-size:12.5px">${esc(img.sha256)}</dd>
        </dl>
        <div class="field">
          <label for="relink">Linked soil test</label>
          <div class="btn-row" style="flex-wrap:nowrap">
            <select id="relink" autocomplete="off"><option value="">Not linked</option>${tests.items.map((st) => `<option value="${st.id}" ${st.id === img.soil_test_id ? "selected" : ""}>#${st.id} · ${esc(st.sample_label)}</option>`).join("")}</select>
            <button class="btn secondary" id="relink-btn" type="button">Save link</button>
          </div>
          ${img.soil_test_id ? `<a href="#/tests/${img.soil_test_id}" style="font-size:14px">Open soil test #${img.soil_test_id}</a>` : ""}
        </div>
      </div>
    </section>
    ${imageResult(img)}
    <div id="classify-slot" style="margin-top:18px"></div>`;
  renderClassification(img.id);
  $("#relink").value = img.soil_test_id && tests.items.some((st) => st.id === img.soil_test_id) ? String(img.soil_test_id) : "";
  $("#relink-btn").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const value = $("#relink").value;
    setBusy(btn, true, "Saving…");
    try {
      const updated = await api(`/api/images/${img.id}`, { method: "PATCH", body: { soil_test_id: value ? Number(value) : null } });
      toast(updated.soil_test_id ? `Image linked to soil test #${updated.soil_test_id}.` : "Image unlinked.");
      render();
    } catch (err) { toast(err.message, "error"); setBusy(btn, false); }
  });
  $("#delete-image").addEventListener("click", async () => {
    if (!(await confirmDialog(`Delete image #${img.id}?`, "The original, processed and comparison files and the database record will be removed."))) return;
    try {
      await api(`/api/images/${img.id}`, { method: "DELETE" });
      toast(`Image #${img.id} deleted.`);
      go("#/history?tab=images");
    } catch (err) { toast(err.message, "error"); }
  });
}

/* ---------- History ---------- */
async function historyPage(params) {
  const seq = renderSeq;
  const tab = params.get("tab") === "images" ? "images" : "tests";
  mountShell("history", "History", `
    <div class="page-head"><div><h1>History</h1><p>Everything saved in the database for your account.</p></div></div>
    <div class="tabs" role="tablist">
      <a href="#/history" role="tab" aria-selected="${tab === "tests"}">Soil tests</a>
      <a href="#/history?tab=images" role="tab" aria-selected="${tab === "images"}">Soil images</a>
    </div>
    <div id="history-body"><div class="loading">Loading…</div></div>`);
  if (tab === "images") return imagesHistory(params);
  return testsHistory(params);
}

async function testsHistory(params) {
  const seq = renderSeq;
  const page = Math.max(1, Number(params.get("page")) || 1);
  const search = params.get("q") || "";
  const sort = params.get("sort") || "newest";
  const size = 15;
  const box = $("#history-body");
  box.innerHTML = `
    <div class="toolbar">
      <input type="search" id="q" placeholder="Search label or location" value="${esc(search)}" aria-label="Search soil tests">
      <select id="sort" aria-label="Sort">
        ${[["newest", "Newest saved"], ["oldest", "Oldest saved"], ["sample_date_desc", "Sample date, newest"], ["sample_date_asc", "Sample date, oldest"]]
          .map(([v, l]) => `<option value="${v}" ${v === sort ? "selected" : ""}>${l}</option>`).join("")}
      </select>
      <a class="btn small" href="#/tests/new" style="margin-left:auto">Record a soil test</a>
    </div>
    <div id="tests-table"><div class="loading">Loading…</div></div>`;
  const apply = (p = 1) => {
    const qs = new URLSearchParams();
    const q = $("#q").value.trim();
    if (q) qs.set("q", q);
    if ($("#sort").value !== "newest") qs.set("sort", $("#sort").value);
    if (p > 1) qs.set("page", p);
    go(`#/history${qs.toString() ? "?" + qs : ""}`);
  };
  let timer;
  $("#q").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => apply(1), 400); });
  $("#sort").addEventListener("change", () => apply(1));

  let data;
  try {
    data = await api(`/api/soil-tests?limit=${size}&offset=${(page - 1) * size}&sort=${encodeURIComponent(sort)}${search ? `&search=${encodeURIComponent(search)}` : ""}`);
  } catch (err) { $("#tests-table").innerHTML = errorBlock(err); return; }
  if (!data.items.length) {
    $("#tests-table").innerHTML = `<div class="panel empty-state">${search ? `No soil tests match “${esc(search)}”.` : `No soil tests saved yet.<br><a class="btn" href="#/tests/new">Record your first soil test</a>`}</div>`;
    return;
  }
  const pages = Math.ceil(data.total / size);
  $("#tests-table").innerHTML = `
    <div class="panel" style="padding:8px 12px"><div class="table-scroll"><table>
      <thead><tr><th>#</th><th>Sample</th><th>Farm</th><th>Sample date</th>${MEASURES.map((m) => `<th class="num">${m.short}</th>`).join("")}<th class="num">Images</th><th></th></tr></thead>
      <tbody>${data.items.map((st) => `<tr class="clickable" data-href="#/tests/${st.id}" tabindex="0">
        <td class="num">${st.id}</td><td>${esc(st.sample_label)}${st.field_location ? `<br><small>${esc(st.field_location)}</small>` : ""}</td>
        <td>${st.farm_name ? esc(st.farm_name) : '<span class="muted">–</span>'}</td><td>${fmtDate(st.sample_date)}</td>
        ${MEASURES.map((m) => `<td class="num">${fmt(st[m.key])}</td>`).join("")}<td class="num">${st.image_count}</td>
        <td><button class="btn danger small" data-del="${st.id}" data-label="${esc(st.sample_label)}" data-images="${st.image_count}">Delete</button></td></tr>`).join("")}</tbody>
    </table></div></div>
    <div class="pager"><span>${data.total} soil test${data.total === 1 ? "" : "s"} · page ${page} of ${pages}</span>
      <span class="btn-row"><button class="btn secondary small" id="prev" ${page <= 1 ? "disabled" : ""}>Previous</button><button class="btn secondary small" id="next" ${page >= pages ? "disabled" : ""}>Next</button></span></div>`;
  bindRowLinks();
  $("#prev").addEventListener("click", () => apply(page - 1));
  $("#next").addEventListener("click", () => apply(page + 1));
  $$("button[data-del]").forEach((b) => b.addEventListener("click", async (e) => {
    e.stopPropagation();
    const n = Number(b.dataset.images);
    if (!(await confirmDialog(`Delete soil test #${b.dataset.del}?`, `“${b.dataset.label}” will be removed.${n ? ` Its ${n} linked image(s) are kept but unlinked.` : ""}`))) return;
    try {
      await api(`/api/soil-tests/${b.dataset.del}`, { method: "DELETE" });
      toast(`Soil test #${b.dataset.del} deleted.`);
      render();
    } catch (err) { toast(err.message, "error"); }
  }));
}

async function imagesHistory(params) {
  const seq = renderSeq;
  const page = Math.max(1, Number(params.get("page")) || 1);
  const size = 24;
  const box = $("#history-body");
  let data;
  try { data = await api(`/api/images?limit=${size}&offset=${(page - 1) * size}`); } catch (err) { box.innerHTML = errorBlock(err); return; }
  if (!data.items.length) {
    box.innerHTML = `<div class="panel empty-state">No soil images uploaded yet.<br><a class="btn" href="#/upload">Upload a soil photo</a></div>`;
    return;
  }
  const pages = Math.ceil(data.total / size);
  box.innerHTML = `<div class="thumbs">${data.items.map((img) => thumb(img).replace("</div></a>", `</div><div class="muted" style="padding-top:0">${img.soil_test_id ? `Test #${img.soil_test_id}` : "Not linked"} · ${fmtDate(img.created_at)}</div></a>`)).join("")}</div>
    <div class="pager"><span>${data.total} image${data.total === 1 ? "" : "s"} · page ${page} of ${pages}</span>
      <span class="btn-row"><button class="btn secondary small" id="prev" ${page <= 1 ? "disabled" : ""}>Previous</button><button class="btn secondary small" id="next" ${page >= pages ? "disabled" : ""}>Next</button></span></div>`;
  $("#prev").addEventListener("click", () => go(`#/history?tab=images&page=${page - 1}`));
  $("#next").addEventListener("click", () => go(`#/history?tab=images&page=${page + 1}`));
}

/* ---------- Router ---------- */
async function ensureSession() {
  if (state.farmer) return true;
  try {
    state.farmer = await api("/api/auth/me", { quiet401: true });
    return true;
  } catch (err) {
    if (err.status === 401) return false;
    throw err;
  }
}

async function render() {
  renderSeq += 1;
  const { parts, params } = parseHash();
  const [section, id, action] = parts;
  if (section === "login" || section === "register") {
    if (state.farmer) return go("#/dashboard");
    return authPage(section);
  }
  let loggedIn;
  try {
    loggedIn = await ensureSession();
  } catch (err) {
    $("#app").innerHTML = `<div class="content"><h1>Soil Analytics</h1><div style="margin-top:16px">${errorBlock(err)}</div><p style="margin-top:14px"><button class="btn" onclick="render()">Try again</button></p></div>`;
    return;
  }
  if (!loggedIn) return go("#/login");

  if (section === "dashboard") return dashboardPage();
  if (section === "farms" && id === "new") return farmFormPage(null);
  if (section === "farms" && /^\d+$/.test(id || "") && action === "edit") return farmFormPage(id);
  if (section === "farms" && /^\d+$/.test(id || "")) return farmDetailPage(id);
  if (section === "farms") return farmsPage(params);
  if (section === "tests" && id === "new") return testFormPage(null, params);
  if (section === "tests" && /^\d+$/.test(id || "") && action === "edit") return testFormPage(id, params);
  if (section === "tests" && /^\d+$/.test(id || "") && action === "analysis") return analysisPage(id);
  if (section === "tests" && /^\d+$/.test(id || "") && action === "advisory") return advisoryPage(id);
  if (section === "tests" && /^\d+$/.test(id || "")) return testDetailPage(id);
  if (section === "advisory") return advisoryLandingPage();
  if (section === "trends") return trendsPage(params);
  if (section === "compare") return comparePage(params);
  if (section === "settings") return settingsPage();
  if (section === "upload") return uploadPage(params);
  if (section === "history") return historyPage(params);
  if (section === "images" && /^\d+$/.test(id || "")) return imageDetailPage(id);
  mountShell("", "Not found", `<h1>Page not found</h1><p style="margin-top:10px">There is nothing at this address. <a href="#/dashboard">Go to the dashboard</a>.</p>`);
}

window.addEventListener("hashchange", render);

// Clicking a link to the page you are already on fires no hashchange event, so the
// page would keep its previous state (an old upload result, a half-filled form).
// Re-render instead, so every navigation gives a clean page.
document.addEventListener("click", (e) => {
  const link = e.target.closest('a[href^="#/"]');
  if (link && link.getAttribute("href") === location.hash) {
    e.preventDefault();
    render();
  }
});

window.addEventListener("DOMContentLoaded", () => {
  render();
  state.healthTimer = setInterval(() => { if ($("#status-pill")) refreshHealth(); }, 20000);
});
