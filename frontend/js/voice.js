/* Reading advice aloud, for farmers who would rather listen than read.

   Two engines, in order of preference:

     1. Sarvam AI (cloud), when the server reports an API key is configured.
        Its bulbul models speak Indian languages natively, which matters
        because a plain Windows or Android install frequently has no Kannada
        or Tamil voice at all.
     2. The browser's own SpeechSynthesis, always, as the fallback.

   Sarvam is an enhancement and never a dependency. No key, a bad key, a rate
   limit, a timeout or an outage all fall through to the browser voice, and if
   that is also unavailable the app says so rather than silently reading Tamil
   in an English accent.

   The interface states which engine actually spoke. That matters here: the
   Sarvam path has been written against the published API reference and covered
   by tests that mock the HTTP layer, but it has not been run against the live
   service from this project. Claiming "Sarvam is speaking" when the browser
   fell back would be exactly the kind of unverified claim this project avoids.

   What is guaranteed either way: the full advice is always on screen as text.
   Audio is an addition, never the only copy. */
"use strict";

let currentUtterance = null;
let voicesCache = [];

/* ---------- Sarvam AI cloud voice ---------- */

let cloudStatus = null;          // null until /api/voice/status has answered
let cloudAudio = null;           // the <audio> element currently playing
let lastEngineUsed = null;       // "sarvam-ai" | "browser" | null

/* Fetch the cloud status, caching ONLY success.

   Two rules here, both learned from a real failure:

   1. Use `fetch` directly, not the app's `api()` helper. Scripts load in the
      order i18n → voice → pwa → app, so `api` does not exist yet when this
      file is evaluated. Calling it threw a ReferenceError, which the catch
      below turned into "no cloud voice".

   2. Never cache a failure. The original version stored {configured:false}
      on error, and because the cache was "any non-null value", every later
      call returned that failure without retrying. The cloud path was dead for
      the rest of the session and the only visible symptom was the browser
      voice speaking — which sounds exactly like success. */
async function loadCloudStatus() {
  if (cloudStatus !== null) return cloudStatus;
  try {
    const response = await fetch("/api/voice/status", {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) throw new Error("status " + response.status);
    const body = await response.json();
    if (!body || typeof body.configured !== "boolean") throw new Error("bad body");
    cloudStatus = body;                     // cache the success
    return cloudStatus;
  } catch {
    return { configured: false };           // transient: do not cache
  }
}

function cloudConfigured() {
  return !!(cloudStatus && cloudStatus.configured);
}

function stopCloudAudio() {
  if (cloudAudio) {
    cloudAudio.pause();
    if (cloudAudio.src) URL.revokeObjectURL(cloudAudio.src);
    cloudAudio = null;
  }
}

/* Ask the server for Sarvam audio and play it.

   Resolves "speaking" on success, or a reason string on failure so the caller
   can fall back. It never throws: a failure here must always be recoverable. */
async function speakViaCloud(text, langCode, onEnd) {
  const token = typeof getToken === "function" ? getToken() : null;
  let response;
  try {
    response = await fetch("/api/voice/speak", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: "Bearer " + token } : {}),
      },
      body: JSON.stringify({ text: text.slice(0, 20000), language: langCode }),
    });
  } catch {
    return "cloud-unreachable";
  }

  if (!response.ok) {
    // 503 carries a readable reason; show it once rather than swallowing it.
    try {
      const body = await response.json();
      if (body && body.detail) lastCloudReason = body.detail;
    } catch { /* a non-JSON error body is not worth reporting */ }
    return "cloud-failed";
  }

  let blob;
  try {
    blob = await response.blob();
  } catch {
    return "cloud-failed";
  }
  if (!blob || blob.size === 0) return "cloud-failed";

  stopSpeaking();
  const audio = new Audio(URL.createObjectURL(blob));
  cloudAudio = audio;
  const finish = () => {
    if (cloudAudio === audio) stopCloudAudio();
    if (onEnd) onEnd();
  };
  audio.addEventListener("ended", finish);
  audio.addEventListener("error", finish);
  try {
    await audio.play();
  } catch {
    // Autoplay policies block playback that is not from a user gesture. Our
    // calls are, but a slow network can push play() past the gesture window.
    stopCloudAudio();
    return "cloud-blocked";
  }
  lastEngineUsed = "sarvam-ai";
  return "speaking";
}

let lastCloudReason = "";

function speechSupported() {
  return typeof window.speechSynthesis !== "undefined" &&
         typeof window.SpeechSynthesisUtterance !== "undefined";
}

/* Chrome populates the voice list asynchronously, so a call made immediately on
   page load returns an empty array. Refresh the cache on the change event. */
function refreshVoices() {
  if (!speechSupported()) return;
  voicesCache = window.speechSynthesis.getVoices() || [];
}

if (speechSupported()) {
  refreshVoices();
  window.speechSynthesis.addEventListener("voiceschanged", () => {
    refreshVoices();
    document.querySelectorAll("[data-speak]").forEach(reflectSpeakButton);
  });
}

/* Find a voice for a language. Matches the full locale first (hi-IN), then the
   bare language (hi), because a device may have "hi" without a region. */
function findVoice(langCode) {
  const locale = (typeof SPEECH_LOCALE !== "undefined" && SPEECH_LOCALE[langCode]) || langCode;
  const base = locale.split("-")[0].toLowerCase();
  if (!voicesCache.length) refreshVoices();
  return voicesCache.find((v) => v.lang && v.lang.toLowerCase() === locale.toLowerCase()) ||
         voicesCache.find((v) => v.lang && v.lang.toLowerCase().startsWith(base)) ||
         null;
}

function voiceAvailable(langCode) {
  return speechSupported() && findVoice(langCode) !== null;
}

function stopSpeaking() {
  stopCloudAudio();
  if (!speechSupported()) return;
  window.speechSynthesis.cancel();
  currentUtterance = null;
  document.querySelectorAll("[data-speak]").forEach((b) => {
    b.textContent = typeof t === "function" ? t("act.listen") : "Listen";
  });
}

/* Speak `text`. Returns a short reason string when it cannot, so the caller can
   show it rather than failing silently. */
function speak(text, langCode, onEnd) {
  if (!speechSupported()) return "unsupported";
  const lang = langCode || (typeof getLanguage === "function" ? getLanguage() : "en");
  const voice = findVoice(lang);
  if (!voice) return "no-voice";

  stopSpeaking();
  const u = new SpeechSynthesisUtterance(text);
  u.voice = voice;
  u.lang = voice.lang;
  // Advice read aloud in a field needs to be slower than conversational speed.
  u.rate = 0.9;
  u.pitch = 1;
  u.onend = () => { currentUtterance = null; if (onEnd) onEnd(); };
  u.onerror = () => { currentUtterance = null; if (onEnd) onEnd(); };
  currentUtterance = u;
  window.speechSynthesis.speak(u);
  return "speaking";
}

function isSpeaking() {
  return speechSupported() && window.speechSynthesis.speaking;
}

/* ---------- Button wiring ---------- */

/* Build the spoken script from an element's visible text. Reading what is on
   screen, rather than a separately written script, means the audio can never
   drift away from the text the farmer can check. */
function spokenTextFrom(el) {
  if (!el) return "";
  return el.innerText
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .join(". ")
    .replace(/\.{2,}/g, ".")
    .slice(0, 4000);   // browsers truncate or stall on very long utterances
}

/* Can anything speak this language — cloud or browser?

   The cloud path is the reason this is not simply voiceAvailable(): a device
   with no Kannada voice installed can still speak Kannada through Sarvam, so
   disabling the button on the browser's inventory alone would hide a working
   feature. */
function anyVoiceAvailable(langCode) {
  if (cloudConfigured() && cloudStatus.languages &&
      cloudStatus.languages.includes(langCode)) {
    return true;
  }
  return voiceAvailable(langCode);
}

function voiceUnavailableReason(langCode) {
  if (anyVoiceAvailable(langCode)) return "";
  if (!speechSupported()) {
    return typeof t === "function" ? t("voice.unsupported") : "Speech is not supported here.";
  }
  return typeof t === "function" ? t("voice.no_voice") : "No voice installed for this language.";
}

function reflectSpeakButton(btn) {
  const lang = typeof getLanguage === "function" ? getLanguage() : "en";
  const reason = voiceUnavailableReason(lang);
  btn.disabled = !!reason;
  btn.title = reason;
}

function speakControlHTML(targetId) {
  const lang = typeof getLanguage === "function" ? getLanguage() : "en";
  const reason = voiceUnavailableReason(lang);
  return `
    <div class="speak-row">
      <button class="btn secondary" type="button" data-speak="${targetId}" ${reason ? "disabled" : ""}>
        ${t("act.listen")}
      </button>
      ${reason ? `<span class="muted" style="font-size:13px">${reason}</span>` : ""}
    </div>`;
}

/* The status call decides whether buttons that the browser alone cannot serve
   should be enabled, so refresh them once it has answered. Deferred to
   DOMContentLoaded: at script-evaluation time there is nothing in the DOM to
   refresh, and the other scripts this page needs have not loaded yet. */
document.addEventListener("DOMContentLoaded", () => {
  loadCloudStatus().then(() => {
    document.querySelectorAll("[data-speak]").forEach(reflectSpeakButton);
  });
});

document.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-speak]");
  if (!btn) return;
  if (isSpeaking() || cloudAudio) { stopSpeaking(); btn.textContent = t("act.listen"); return; }

  const target = document.getElementById(btn.getAttribute("data-speak"));
  const text = spokenTextFrom(target);
  const lang = typeof getLanguage === "function" ? getLanguage() : "en";
  const done = () => { btn.textContent = t("act.listen"); };

  lastCloudReason = "";
  lastEngineUsed = null;

  // Cloud first when it is configured, browser otherwise or on any failure.
  // Read the returned value rather than the module global: on a transient
  // failure the global is deliberately left unset so the next press retries.
  const status = await loadCloudStatus();
  if (status && status.configured) {
    btn.disabled = true;
    btn.textContent = t("voice.loading");
    let result;
    try {
      result = await speakViaCloud(text, lang, done);
    } finally {
      btn.disabled = false;
    }
    if (result === "speaking") {
      btn.textContent = t("act.stop");
      setEngineNote(btn, "sarvam-ai");
      return;
    }
    // Fall through to the browser voice, and say why.
    if (typeof toast === "function") {
      toast(lastCloudReason
        ? `${lastCloudReason} ${t("voice.falling_back")}`
        : t("voice.falling_back"), "info");
    }
  }

  const result = speak(text, lang, done);
  if (result === "speaking") {
    lastEngineUsed = "browser";
    btn.textContent = t("act.stop");
    setEngineNote(btn, "browser");
  } else {
    btn.textContent = t("act.listen");
    if (typeof toast === "function") {
      toast(result === "unsupported" ? t("voice.unsupported") : t("voice.no_voice"), "error");
    }
  }
});

/* Show which engine produced the audio, next to the button that triggered it.
   Never claim Sarvam spoke when the browser did. */
function setEngineNote(btn, engine) {
  const row = btn.closest(".speak-row");
  if (!row) return;
  let note = row.querySelector(".engine-note");
  if (!note) {
    note = document.createElement("span");
    note.className = "engine-note muted";
    note.style.fontSize = "12px";
    row.appendChild(note);
  }
  note.textContent = engine === "sarvam-ai" ? t("voice.engine_sarvam") : t("voice.engine_browser");
}

// Navigating away mid-sentence should stop the voice, the same as the camera.
window.addEventListener("hashchange", stopSpeaking);
window.addEventListener("pagehide", stopSpeaking);
