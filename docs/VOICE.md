# Voice readout — Sarvam AI

## Why a cloud voice at all

The browser's own `SpeechSynthesis` can only use voices installed on the
device. On a typical Windows or Android install there is an English voice,
often a Hindi one, and frequently **no Kannada or Tamil voice at all**. For an
app whose point is reaching farmers in their own language, "the advice can be
read aloud, unless you speak Kannada" is a real failure.

Sarvam AI's `bulbul` models speak all four of this project's languages
natively. That is the gap this closes.

## How far this has been verified

| | |
|---|---|
| Request shape | Built from Sarvam's published API reference, read 11 Dec 2026 |
| Automated tests | 25, all passing — **they mock the HTTP layer** |
| Run against the live Sarvam API | **Yes, 11 Dec 2026** — returned playable Hindi audio |

The tests mock HTTP because they must run without a key and without network
access. So the tests prove the request shape and every failure path; the live
run proves Sarvam accepts it. Both are needed and neither replaces the other.

`/api/voice/status` keeps the two facts separate:

```json
{
  "provider": "sarvam_ai",
  "configured": true,
  "languages": ["en", "hi", "kn", "ta"],
  "verified_against_live_api": true,
  "first_live_call": "2026-12-11"
}
```

`configured` answers "is a key set on this machine right now".
`verified_against_live_api` answers "has this code ever been proven against the
real service". Collapsing them into one flag would let a pasted key masquerade
as evidence, so a test asserts they are independent.

### The first live attempt failed silently — and that is the lesson

The very first run with a real key produced speech, and it was the wrong
engine. `voice.js` called the app's `api()` helper at load time, but scripts
load in the order `i18n → voice → pwa → app`, so `api` did not exist yet. The
`ReferenceError` was swallowed by a catch that cached `{configured: false}`,
and because the cache test was "is it non-null", every later call returned that
cached failure. Sarvam was never contacted for the whole session.

Audio came out. It sounded like success. The server log showed no
`POST /api/voice/speak` at all. **The only thing that revealed it was the
engine label under the button reading "Spoken by your browser".**

Two fixes, both covered by `tests/render/check_voice_cloud_path.js`, which was
confirmed to catch the original bug by reintroducing it:

1. `loadCloudStatus` uses `fetch` directly, depending on nothing from `app.js`.
2. Failures are never cached — only successes are. A transient outage no longer
   disables cloud speech for the rest of the session.

## Turning it on

1. Get a key from the Sarvam dashboard.
2. Open `.env` and set it:

   ```
   SARVAM_API_KEY=your_key_here
   ```

3. Restart the server. `/api/voice/status` should now report
   `"configured": true`.
4. Open any advisory screen and press **Listen**.

The key lives in `.env`, which is `.gitignore`d and must be deleted before
submission. `.env.example` carries the variable name with an empty value.

### Optional settings

| Variable | Default | Notes |
|---|---|---|
| `SARVAM_MODEL` | `bulbul:v3` | or `bulbul:v4-flash` (200+ persona voices) |
| `SARVAM_SPEAKER` | `shubh` | must match the model, or Sarvam returns 400 |
| `SARVAM_PACE` | `0.9` | 0.5–2.0. Slower suits dosage numbers read in a field |
| `SARVAM_SAMPLE_RATE` | `22050` | |
| `SARVAM_TIMEOUT_SECONDS` | `30` | |

Speakers are **not** shared between models. Setting a v3 speaker with
`bulbul:v4-flash` returns a 400 listing the valid names.

## The design rule: enhancement, never dependency

Every one of these falls back to the browser voice, and the advice is on screen
as text regardless:

| Situation | Result |
|---|---|
| No key configured | 503, `fallback: browser` |
| Key rejected (403) | 503, "Check SARVAM_API_KEY in .env", not retryable |
| Rate limited (429) | 503, retryable |
| Sarvam down (5xx) | 503, retryable |
| Network unreachable | 503, retryable |
| Timeout | 503, retryable |
| Audio undecodable | 503 |

Note that a cloud failure returns **503, never 500**. From the caller's point of
view "cloud speech is unavailable, use the browser" is the same outcome whether
the key is wrong or the service is down — but the reason is passed through so
the user can tell a fixable problem from a transient one.

### The interface says which engine spoke

After playback, a line next to the button reads either "Spoken by Sarvam AI" or
"Spoken by your browser". Claiming Sarvam spoke when the browser fell back
would be exactly the unverified claim this project avoids — and with the live
path unproven, it is the claim most likely to be wrong.

## Implementation notes

**Text splitting.** Sarvam's limit is 2,500 characters. Longer advice is split
on sentence boundaries — including the Devanagari danda `।` — then on word
boundaries, and only as a last resort cut hard. A blind slice at 2,500 can cut
a word or a Devanagari grapheme cluster in half, which the synthesiser then
mispronounces.

**WAV joining.** Each chunk returns a complete WAV with its own 44-byte header.
Concatenating them raw produces a file most players stop at the end of the
first chunk, so the data sections are joined and one corrected header written.
A test asserts the joined header's length field matches the joined data.

**Caching.** Audio is cached under `storage/voice_cache/` by a hash of text,
language, speaker, model and pace. Advice text repeats constantly — the same
crop, the same deficiency, the same farmer reopening a screen — and a paid API
should not be charged twice for identical bytes. A test asserts the second
identical request makes no HTTP call.

**`enable_preprocessing: true`.** Soil advice is full of numbers and units
("120 kg/ha"). Without normalisation they are read digit by digit.

**Key handling.** The key is read once in `config.py` and sent only in the
`api-subscription-key` header. It never appears in a log line, an error message
or a response body; two tests assert this directly.

## What is still not done

- Not run against the live Sarvam API from this project.
- Speech-to-text is not integrated — this is readout only, not voice input.
- No per-farmer voice preference; the speaker is a server-wide setting.
- Cached audio is never evicted. For a demonstration corpus this is a few
  megabytes; a deployment would need a size cap.
