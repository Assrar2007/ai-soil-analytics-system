/* Contextual help (Week 7-8 UX refinement).

   A farmer reading "Organic matter 1.2%" needs to know whether that is good,
   and a mentor reading "p = 0.003" needs to know what the app means by it.
   Neither should have to leave the page to find out.

   Design decisions worth knowing:

   - Hover is not enough. On a phone there is no hover, and that is the device
     this app is built for. These open on click or Enter, and stay open until
     dismissed, so the text can be read at field-side pace.
   - The content is in i18n.js, so help is translated into all four languages
     like everything else rather than being an English-only afterthought.
   - One popover at a time, closed by Escape, by clicking elsewhere, or by
     navigating. Focus returns to the button that opened it.
   - Everything here degrades to nothing: if a topic has no text, no button is
     rendered at all, rather than an empty bubble appearing on click.

   This is deliberately not a tooltip library. It is about sixty lines, it has
   no dependencies, and it works offline, which a CDN-loaded library would not.
*/
"use strict";

/* Topics are i18n keys. "help.ph" holds the body; the title comes from the
   measure's own label where one exists. */
const HELP_TOPICS = [
  "nitrogen", "phosphorus", "potassium", "ph", "organic_matter", "moisture",
  "soil_health_score", "deficiency_model", "soil_type_cnn", "grad_cam",
  "fusion", "p_value", "r_squared", "confidence_interval", "projection",
  "rules_badge", "synthetic_badge", "suitability",
];

let openPopover = null;
let openTrigger = null;

/* Local HTML escaping rather than app.js's escapeHTML().

   help.js is loaded before app.js, so esc is not defined when this file is
   evaluated. Today every call happens after app.js has loaded, so borrowing it
   would work - but that is a timing accident, and the same accident already
   cost this project a silently disabled cloud-voice path. Four lines is a
   cheaper fix than a load-order dependency. */
function escapeHTML(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function helpText(topic) {
  const key = "help." + topic;
  const text = typeof t === "function" ? t(key) : "";
  // t() returns the key itself when a string is missing. Treat that as absent
  // so a missing translation shows no button rather than a bubble reading
  // "help.ph".
  return text && text !== key ? text : "";
}

function helpTitle(topic) {
  const measureKey = "m." + topic;
  const label = typeof t === "function" ? t(measureKey) : "";
  if (label && label !== measureKey) return label;
  const own = typeof t === "function" ? t("help." + topic + ".title") : "";
  return own && own !== "help." + topic + ".title" ? own : "";
}

/* The inline button. Returns "" when there is nothing to say. */
function helpButton(topic) {
  if (!helpText(topic)) return "";
  const label = typeof t === "function" ? t("help.open") : "What does this mean?";
  return `<button type="button" class="help-btn" data-help-topic="${topic}"
            aria-label="${escapeHTML(label)}" aria-expanded="false">i</button>`;
}

/* The short name the pages call.

   It lives here, beside helpButton, rather than in app.js: advisory.js calls
   it too, and a helper defined in one file and consumed by another is how this
   project already lost a feature to script order once.

   It never throws. If help.js somehow fails, every page that renders a measure
   would otherwise die with a ReferenceError - and a missing help button is a
   far smaller problem than a blank screen. */
function help(topic) {
  try {
    return helpButton(topic);
  } catch { return ""; }
}

function closeHelp() {
  if (!openPopover) return;
  openPopover.remove();
  openPopover = null;
  if (openTrigger) {
    openTrigger.setAttribute("aria-expanded", "false");
    openTrigger.focus();
    openTrigger = null;
  }
}

function openHelp(trigger) {
  const topic = trigger.getAttribute("data-help-topic");
  const body = helpText(topic);
  if (!body) return;

  closeHelp();

  const title = helpTitle(topic);
  const pop = document.createElement("div");
  pop.className = "help-pop";
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-modal", "false");
  pop.innerHTML = `
    ${title ? `<strong>${escapeHTML(title)}</strong>` : ""}
    <p>${escapeHTML(body)}</p>
    <button type="button" class="help-close">${escapeHTML(
      typeof t === "function" ? t("act.close") : "Close")}</button>`;

  document.body.appendChild(pop);

  // Position under the trigger, nudged left if it would run off the screen.
  const r = trigger.getBoundingClientRect();
  const width = Math.min(320, window.innerWidth - 24);
  pop.style.width = width + "px";
  let left = r.left + window.scrollX;
  if (left + width > window.scrollX + window.innerWidth - 12) {
    left = window.scrollX + window.innerWidth - width - 12;
  }
  pop.style.left = Math.max(window.scrollX + 12, left) + "px";
  pop.style.top = (r.bottom + window.scrollY + 6) + "px";

  trigger.setAttribute("aria-expanded", "true");
  openPopover = pop;
  openTrigger = trigger;
  const closeBtn = pop.querySelector(".help-close");
  if (closeBtn) closeBtn.focus();
}

document.addEventListener("click", (e) => {
  const trigger = e.target.closest("[data-help-topic]");
  if (trigger) {
    e.preventDefault();
    if (openTrigger === trigger) { closeHelp(); return; }
    openHelp(trigger);
    return;
  }
  if (openPopover && !e.target.closest(".help-pop")) closeHelp();
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && openPopover) closeHelp();
});

// A popover left floating over the next screen would be worse than none.
window.addEventListener("hashchange", closeHelp);
window.addEventListener("resize", closeHelp);
