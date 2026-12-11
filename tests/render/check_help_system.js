// Exercises the REAL contextual help from frontend/js/help.js and the strings
// from frontend/js/i18n.js.
// Run: node tests/render/check_help_system.js
//
// Two properties matter and neither is obvious from reading the code:
//
//   1. A topic with no help text must render NO button. An "i" that opens an
//      empty bubble is worse than no "i" at all, and that is exactly what
//      happens if a translation is missing, because t() returns the key.
//
//   2. help.js must not depend on anything app.js defines. It is loaded first.
//      This project has already lost a feature to that exact mistake once.

const fs = require("fs");
const path = require("path");

const HELP_SRC = fs.readFileSync(path.join(__dirname, "../../frontend/js/help.js"), "utf8");
const I18N_SRC = fs.readFileSync(path.join(__dirname, "../../frontend/js/i18n.js"), "utf8");

let failures = 0;
function check(name, ok, detail) {
  if (ok) { console.log(`  ok   ${name}`); return; }
  console.log(`  FAIL ${name}${detail ? "\n         " + detail : ""}`);
  failures++;
}

/* ---- 1. No dependency on app.js ---- */

check("help.js does not call app.js's esc()",
  !/\besc\s*\(/.test(HELP_SRC),
  "help.js loads before app.js, so esc is not defined yet");
check("help.js defines its own escaping", /function escapeHTML/.test(HELP_SRC));

/* ---- 2. Load the real modules ---- */

const listeners = {};
const sandbox = {
  window: { addEventListener: () => {}, innerWidth: 1280, scrollX: 0, scrollY: 0,
            localStorage: { getItem: () => null, setItem: () => {} } },
  document: {
    addEventListener: (type, fn) => { listeners[type] = fn; },
    querySelectorAll: () => [],
    documentElement: {},
    body: { appendChild: () => {} },
    createElement: () => ({ style: {}, setAttribute() {}, querySelector: () => null,
                            appendChild() {}, remove() {}, set innerHTML(_v) {} }),
  },
};

const i18n = new Function("window", "document", "localStorage",
  I18N_SRC + "; return { STRINGS, setLanguage: typeof setLanguage === 'function' ? setLanguage : null };"
)(sandbox.window, sandbox.document, sandbox.window.localStorage);

const LANGS = Object.keys(i18n.STRINGS);

function loadHelp(lang) {
  const strings = i18n.STRINGS[lang];
  const t = (k) => (strings && strings[k] !== undefined ? strings[k] : k);
  return new Function("window", "document", "t",
    HELP_SRC + "; return { helpButton, HELP_TOPICS, helpText: typeof helpText === 'function' ? helpText : null };"
  )(sandbox.window, sandbox.document, t);
}

/* ---- 3. Every declared topic has text, in every language ---- */

const en = loadHelp("en");
check("HELP_TOPICS is non-empty", en.HELP_TOPICS.length > 0);

for (const lang of LANGS) {
  const mod = loadHelp(lang);
  const missing = mod.HELP_TOPICS.filter((topic) => !mod.helpButton(topic));
  check(`every topic renders a button in "${lang}"`, missing.length === 0,
    missing.length ? `no text for: ${missing.join(", ")}` : "");
}

/* ---- 4. A missing topic renders nothing at all ---- */

const unknown = loadHelp("en").helpButton("a_topic_that_does_not_exist");
check("an unknown topic renders no button", unknown === "",
  `got ${JSON.stringify(unknown)} - an empty bubble is worse than no button`);

/* ---- 5. The markup is well formed and accessible ---- */

const btn = loadHelp("en").helpButton("ph");
check("the button carries its topic", /data-help-topic="ph"/.test(btn));
check("the button has an aria-label", /aria-label="[^"]+"/.test(btn));
check("the button reports its state", /aria-expanded="false"/.test(btn));
check("the button is type=button, so it cannot submit a form",
  /type="button"/.test(btn),
  "help buttons sit inside the soil-test form; a default type=submit would save the form");

/* ---- 6. Help text is escaped, not injected ---- */

const injected = new Function("window", "document", "t",
  HELP_SRC + "; return helpButton('x');"
)(sandbox.window, sandbox.document,
  (k) => (k === "help.x" ? 'text' : k === "help.open" ? '"><script>bad()</script>' : k));
check("a hostile aria-label is escaped",
  !/<script>/.test(injected),
  `got: ${injected}`);

console.log(failures ? `\n${failures} FAILED` : "\nhelp system OK");
process.exit(failures ? 1 : 0);
