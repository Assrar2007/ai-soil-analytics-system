// Exercises the REAL loadCloudStatus from frontend/js/voice.js.
// Run: node tests/render/check_voice_cloud_path.js
//
// This exists because of a bug that shipped: voice.js called the app's api()
// helper at load time, but app.js loads AFTER voice.js, so api was undefined.
// The ReferenceError was swallowed by a catch that cached {configured:false},
// and because the cache test was "is it non-null", every later call returned
// that cached failure. Sarvam was never contacted for the whole session.
//
// The only visible symptom was the browser voice speaking - which sounds
// exactly like success. These checks assert the two properties that make that
// impossible: no dependency on api(), and failures are never cached.

const fs = require("fs");
const path = require("path");

const SRC = fs.readFileSync(path.join(__dirname, "../../frontend/js/voice.js"), "utf8");

let failures = 0;
function check(name, condition, detail) {
  if (condition) {
    console.log(`  ok   ${name}`);
  } else {
    console.log(`  FAIL ${name}${detail ? "\n         " + detail : ""}`);
    failures++;
  }
}

/* ---- 1. Static: loadCloudStatus must not depend on app.js ---- */

const fnStart = SRC.indexOf("async function loadCloudStatus");
const fnEnd = SRC.indexOf("function cloudConfigured");
const loadFn = SRC.slice(fnStart, fnEnd);

check("loadCloudStatus is present", fnStart > -1 && fnEnd > fnStart);
check("loadCloudStatus does not call api() (app.js loads later)",
  !/\bapi\s*\(/.test(loadFn),
  "voice.js is loaded before app.js, so api() is not defined yet");
check("loadCloudStatus uses fetch", /\bfetch\s*\(/.test(loadFn));

/* ---- 2. Behavioural: run the real function against mocked fetch ---- */

function loadModule() {
  // Evaluate voice.js in a scope with the browser globals it expects, and
  // hand back the pieces under test.
  const listeners = {};
  const sandbox = {
    window: {
      addEventListener: () => {},
      speechSynthesis: undefined,
    },
    document: {
      addEventListener: (type, fn) => { listeners[type] = fn; },
      querySelectorAll: () => [],
    },
    t: (k) => k,
    URL: { createObjectURL: () => "blob:x", revokeObjectURL: () => {} },
    Audio: function () { return { addEventListener() {}, play: async () => {}, pause() {} }; },
    fetchImpl: null,
  };
  const fn = new Function(
    "window", "document", "t", "URL", "Audio", "fetch", "getLanguage", "getToken",
    SRC + "\n;return { loadCloudStatus, cloudConfigured, get cloudStatus(){return cloudStatus;} };"
  );
  return { fn, sandbox, listeners };
}

async function withFetch(fetchImpl) {
  const { fn, sandbox } = loadModule();
  return fn(sandbox.window, sandbox.document, sandbox.t, sandbox.URL,
            sandbox.Audio, fetchImpl, () => "en", () => null);
}

(async () => {
  // 2a. A failing status call must NOT be cached: a later call retries.
  let calls = 0;
  let mod = await withFetch(async () => {
    calls++;
    if (calls === 1) throw new Error("network down");
    return { ok: true, json: async () => ({ configured: true, languages: ["en", "hi", "kn", "ta"] }) };
  });

  const first = await mod.loadCloudStatus();
  check("a failed status call reports configured:false", first.configured === false);
  check("a failed status call is NOT cached", mod.cloudStatus === null,
    "caching the failure is what killed the cloud path for the whole session");

  const second = await mod.loadCloudStatus();
  check("the next call retries and succeeds", second.configured === true,
    `fetch was called ${calls} time(s); expected 2`);
  check("a successful status call IS cached", mod.cloudStatus !== null);

  // 2b. A non-OK HTTP response is a failure, not a bogus "configured".
  mod = await withFetch(async () => ({ ok: false, status: 500, json: async () => ({}) }));
  const bad = await mod.loadCloudStatus();
  check("HTTP 500 is treated as not configured", bad.configured === false);
  check("HTTP 500 is not cached", mod.cloudStatus === null);

  // 2c. A malformed body must not be trusted.
  mod = await withFetch(async () => ({ ok: true, json: async () => ({ nonsense: 1 }) }));
  const junk = await mod.loadCloudStatus();
  check("a body without `configured` is rejected", junk.configured === false);

  // 2d. Success caches and does not re-fetch.
  let n = 0;
  mod = await withFetch(async () => {
    n++;
    return { ok: true, json: async () => ({ configured: true, languages: ["en"] }) };
  });
  await mod.loadCloudStatus();
  await mod.loadCloudStatus();
  check("a cached success is not re-fetched", n === 1, `fetch called ${n} times`);

  console.log(failures ? `\n${failures} FAILED` : "\nvoice cloud path OK");
  process.exit(failures ? 1 : 0);
})();
