# Voice language quality investigation

> Implementation/test snapshot written before subsequent publication approval. Statements about uncommitted or unpublished work describe that audit phase; consult GitHub history for the current published revision. Device/audio limitations remain open unless separately verified.

30 November 2026 · branch `arena/3e1b752d-swasthasaathi`.

## Status: implementation tested; audible Hindi and naturalness NOT VERIFIED

**Do not treat the automated passes below as proof of Hindi sound.** Real unmocked Chromium in this workspace exposes Web Speech but enumerates **zero voices**. Neither the original app nor this revision can synthesize audible speech with an absent provider voice. No speaker/listening session or physical audio capture was available. The user's particular device failure is not independently diagnosed without its voice inventory/OS/browser/error evidence. This task's audible-playback acceptance gate therefore remains **blocked**, not complete.

The repository already had uncommitted product improvements when this investigation began. They were preserved. No commit, push, deployment, paid service, package upgrade, runtime dependency or fake audio was introduced. The backend medical engine and safety checks were not changed for this voice task.

## 1. Existing pipeline inspected and baseline

| Stage | Implementation / finding |
| --- | --- |
| Language state | Frontend `en`/`hi`/`mix`, validated language preference in localStorage; separate saved English/Hindi voice choices. |
| Microphone / STT | Browser SpeechRecognition, `en-IN` for English, `hi-IN` for Hindi and Hinglish; errors/denial/watchdog and typed fallback. Language switching is intentionally disabled during active recognition or a locked network operation. |
| Response | FastAPI/Pydantic + deterministic `engine.py`/`teachback.py`; confirmed source required. Hindi responses contain readable Devanagari. Optional provider chooses only a vetted fictional-demo intro. |
| Speech input | API returns display `text` and legacy `speech_text`. Previously Hinglish `speech_text` was a separately rendered **pure Hindi** response. Static Hinglish speech also substituted the Hindi copy. |
| Synthesis | Entirely client-side `SpeechSynthesisUtterance` + browser/OS voices. No server MP3/WAV generation, audio response download or `<audio>` element. |
| Playback | Native browser/OS output. There is no audio MIME/blob/codec handling to fix in the current architecture. API text is JSON; page declares UTF-8. Devanagari survives API → DOM → utterance tests. |

Before edits: **158 pytest tests passed, 2 known warnings in 4.43s**. Real-browser baseline inventory and Hindi Test voice were inspected without a TTS mock: secure localhost, native API present, `voices: []`, Hindi error state and explicit missing-voice message. Evidence: `.cache/evidence/voice-quality/baseline-real-browser.json` (ignored local evidence).

## 2. Root cause of Hinglish pronunciation problems

**Confirmed in source:**

1. Hinglish display and speech did not have the same code mixing. `app.py`'s legacy `speech_text` rendered `mix` as Hindi, and the frontend static helper also substituted the Hindi copy. This removed English words rather than fixing their pronunciation.
2. The frontend used one selected Hindi voice for the complete utterance, including literal Latin-script medicine names/technical phrases. No per-language phrase routing existed.
3. Roman Hindi had no closed pronunciation normalization path of its own. Passing Roman Hindi directly to a voice is unreliable; translating the whole sentence to Hindi fails the user's mixed-language requirement.
4. Every line was a separate utterance at fixed rate **0.87**. This can add conspicuous restarts/slower delivery, especially with field lists. Actual perceptual naturalness cannot be inferred from that setting alone.

**Implemented:** preserve original Hinglish display wording for playback instead of substituting legacy pure-Hindi speech; normalize its authored Roman Hindi scaffolding to Devanagari using a closed lexicon, retain English terminology, then route contiguous language phrases to corresponding native voices. No general-purpose medical transliteration or translation is performed.

Example speech preparation (not a listening result):

> `Namaste! Main aapki prescription ki instructions ko confirm kar sakta hoon. Doctor ya pharmacist se poochhein.`
>
> `नमस्ते! मैं आपकी prescription की instructions को confirm कर सकता हूँ. Doctor या pharmacist से पूछें.`

English phrases such as `prescription`, `instructions`, `confirm`, `Doctor`, `pharmacist` retain an English voice. Medicine names and exact quoted unknown source values are protected, including fields containing quote marks. Numbers, units, acronyms and decimals are not invented or expanded. Hindi display remains Devanagari; Hinglish display remains Roman-script Hinglish.

## 3. Root cause of Hindi voice failure

### Reproduced actual failure here

`window.speechSynthesis` and `SpeechSynthesisUtterance` exist, but native `getVoices()` returns an empty list. The previous code waited 1.2 seconds, could not select Hindi, and deliberately returned before invoking native synthesis. There was **no Hindi waveform/playback**. This is a missing/enumerated-provider-voice problem, not a Hindi JSON encoding or audio MIME error.

This observation applies to this Linux headless Chromium environment. It is **not proof** that the user's real device has the identical cause. The app cannot install an OS voice or guarantee a browser/vendor speech service from JavaScript.

### Confirmed robustness defects / reproduced adapter failure paths

- Fixed 1.2-second snapshot could abandon playback before delayed `voiceschanged`. Tests now reproduce voices arriving at 1.8 seconds.
- A globally paused synthesizer was never resumed; queuing another utterance can remain silent until resumed.
- Long lines and unconditional slow rate were vulnerable to poor pacing/stalls; errors were generic.
- Old audio had a generation guard, but lacked per-utterance completion/identity guards: duplicate/stale callbacks within a queue could advance it incorrectly.
- `cancel()` was not exception-safe. Native `not-allowed`, synthesis, unavailable-language/voice, network and device failures were not distinguished usefully for recovery.

These failure paths are fixed/tested as described below. They do not create a Hindi voice where none is installed or prove that the original user's failure is resolved.

## 4. Files modified for this voice task

| File | Change |
| --- | --- |
| `web/speech.js` (new) | Closed Hinglish pronunciation lexicon, Unicode normalization, protected source handling, language-aware phrase planner, voice matching and small cancelable Web Speech controller. |
| `web/app.js` | Integrates controller; mixed playback uses original mixed response; separate technical-term voice; error reporting; language-request version guard; cancellation on pagehide and per-language history retained. |
| `web/copy.js` | Translated playback-blocked/missing-voice guidance, bilingual test phrase and technical voice label. |
| `web/index.html` | English technical-term voice selector; audio failure status announcement. |
| `tests/speech.test.mjs` (new) | 26 dependency-free synthetic controller/planner/normalization unit tests. |
| `tests/voice_pipeline.py` (new) | Actual-browser/real-API language journeys with explicitly synthetic native speech events. |
| `tests/voice_device_probe.py` (new) | Unmocked native voice inventory and real-event observation; no synthetic audio or forged events. |
| `tests/voices.py` | Existing test retained/updated for mixed phrase output, longer bounded voice wait and Hindi-only late-load fixture. |
| `README.md` | Current architecture, prerequisites, limits, test commands and report link. |
| `docs/voice-language-quality-report.md` | This report and device acceptance checklist. |

Other dirty files belong to the earlier product-improvement task, not a new voice rewrite. The legacy API `speech_text` remains compatible for existing clients/tests; the current frontend deliberately uses original `text` plus pronunciation preparation in Hinglish. English/Hindi retain the backend's source-bound speech text.

## 5. Fixes implemented

- NFC normalization, bounded whitespace/control cleanup; preserve Devanagari marks/ZWJ/ZWNJ, source content and medical meaning. Empty/whitespace speech is an error, never a success.
- Hindi words from the app's authored Roman scaffolding are respelled for speech only; English/hyphenated technical phrases remain English. Unknown Roman words are not guessed.
- Contiguous same-language words coalesce into phrases. Dose numbers stay with their following unit, e.g. `1 capsule`. Native utterances are bounded to about 220 characters at whitespace; no word-by-word queue or artificial silence timer. Rate/pitch/volume explicitly set to 1.
- Resolve the corresponding English/Hindi voice for **every phrase**, with separate persisted choices. Matching tolerates `hi`, `hi-IN` and `hi_IN` tags and favors the requested locale. Never silently substitute an English voice for Hindi. Both voices must be available for mixed-language output; missing required voices fail visibly before a partial instruction is spoken.
- Event-driven `voiceschanged` wait, bounded to six seconds. Subsequent explicit Test voice/Read aloud attempts can recover after later OS/provider loading without refresh.
- Resume a paused synthesizer; retain native utterance references. Exception-safe cancellation, generation token, per-utterance identity and one-completion guard prevent stale start/end/error callbacks draining a new queue. Stop cancels pending voice discovery as well as active speech.
- Language/voice changes, microphone start, new requests, Stop and page exit cancel prior playback. Version checks discard superseded language-change explanations. Historical messages intentionally retain their original text/language, rather than reinterpreting old speech in the current mode.
- Start/end watchdogs, native error handling and explicit autoplay-blocked guidance. An engine `end` without `start` is treated as empty-output failure. This is only a detectable lifecycle anomaly: Web Speech exposes no waveform bytes to certify volume or detect every form of silent output.
- `#audio-note[data-tts-error]` exposes the last failure code for diagnosis without including medical text. Successful new attempts clear it. Typed flow remains usable.
- Existing STT locales, consent/permission behavior, OCR, source verification, deterministic medical boundaries, emergency link and both reminder storage modes preserved.

## 6. Automated test results

Full regression commands/evidence are in `.cache/evidence/voice-quality/regression.txt`; `.cache/evidence/voice-quality/final-checks.txt` records the final 158-test run, 26 speech unit tests, Python/JS build checks and rerun voice/accessibility checks after the last refinements (ignored local evidence).

| Status | Check | Outcome |
| --- | --- | --- |
| **PASS** | `python -m pytest -q` | **158 passed, 2 warnings in 4.35s**. Warnings are the existing Starlette/httpx deprecation and intentionally exercised Pillow decompression warning. |
| **PASS** | `node --experimental-default-type=module --test tests/speech.test.mjs` | **26/26**. Hindi input → correct native utterance configuration/lifecycle; mixed phrase routing/normalization; preserved source terms/decimals; paused engine; event-delayed discovery; missing voices; blank input; no-start/end-without-start/stalled-end; native errors/throws/retry; repeated switches; stale and duplicate callbacks. **Synthetic adapters, not audio generation.** |
| **PASS** | `tests/voice_pipeline.py` | Actual API Hindi text/transcripts across multiple turns; synthetic TTS events; EN→HI, MIX→HI, HI→EN and repeated switches; correct corresponding/selected voices, medication names, playback failure/retry, 1.8s late loading and switch during pending load. |
| **PASS** | Existing `tests/voices.py` | Selection/persistence/history, Devanagari, missing/throwing voice providers, delayed voice discovery and Stop. Synthetic TTS only. |
| **PASS** | `tests/smoke.py`, `REQUIRE_OCR=1` | Real native sample OCR and API smoke. |
| **PASS** | `tests/full_api_test.py` | **38/38** real API checks. |
| **PASS** | `tests/browser.py`, `tests/journey.py`, `tests/recheck.py` | Existing text/native OCR, source safety, multilingual comparison, microphone denial/network/watchdog adapter paths, reminders and caregiver journeys. Actual physical speech remains unverified. |
| **PASS** | `tests/emergency.py` | Native tel:112 link, interception of activations, no-JS/busy/error access and responsive targets. No actual calls. |
| **PASS** | `tests/improvements.py` | Actual rotation/re-OCR and source reset, tab-session CRUD/isolation/reload/storage-failure fallback; no reminder API requests in local Vercel mode. |
| **PASS** | `tests/accessibility.py` | Zero detected axe violations on five native and five local serverless states; includes new selectors. Not a human screen-reader sign-off. |
| **PASS** | JavaScript module syntax, Python compilation, whitespace/release asset checks | No frontend build pipeline exists; native ES modules are served directly. Runtime dependencies and medical engine unchanged. |
| **NOT VERIFIED** | Real generated Hindi audio / audible Hindi playback / Hinglish pronunciation quality | No real voice is available here. No waveform or physical listening evidence. Tests must not be renamed to imply this passed. |
| **NOT VERIFIED** | Docker/Vercel/Windows build/run for this voice patch | Docker/PowerShell absent; no new deployment/publish was authorized/performed. |

During development a new unit test found missing pronunciation spelling for `naam`; lexicon was corrected and all 26 passed. Existing voice assertions were updated to account for multiple language phrases (rather than assuming the last single utterance contains the whole sample); delayed Hindi-only test now selects Hindi mode because a real Hinglish sentence also needs English. No test was changed to fabricate native speech support.

## 7. Actual browser/audio testing results

Ran `python tests/voice_device_probe.py` **without a synthetic TTS engine**. It instruments the native speak method only to observe real `start`/`end`/`error` events; it does not emit them or supply an audio sample.

- Browser: HeadlessChrome **158.0.8127.0**, Linux x86_64, secure localhost.
- API exposure: `speechSynthesis=true`, `SpeechSynthesisUtterance=true`.
- Native voices after loading: **[]** (before and after changes).
- Test voice in English, Hindi and Hinglish: visible error after bounded discovery; **no native start/end events**, no generated/audible audio verified.
- Status: **BLOCKED by missing installed/enumerated voices**. Readable Hindi and text flow remain usable. No real microphone/audio device was verified in this environment; it has no `/dev/snd` device.
- Evidence: `.cache/evidence/voice-quality/final-real-browser.json`, `device-probe.txt`.

This is a real browser **failure/capability observation**, not successful audio testing. Headless Chromium has not established how Chrome/Edge/Safari and the user's installed OS voices behave on their machine. The original user-reported Hindi silence remains pending real-device investigation/sign-off.

## 8. Required real-device listening/acceptance procedure

Use fictional data, a normal full browser tab on HTTPS or localhost, functioning speakers/headphones and site sound permission. Do not call emergency services to test anything.

1. Record OS/version, browser/version, page URL/revision, selected voice names/languages and whether sound is muted. Do not include prescriptions or private content in diagnostics.
2. In console inspect `speechSynthesis.getVoices().map(v => ({name:v.name,lang:v.lang,local:v.localService}))` after opening voice settings and after delayed loading. Verify an actual Hindi voice and English voice are available. Install/enable the OS speech voices if necessary; merely displaying हिन्दी in the app does not install a voice. If neither voice appears, try a browser/OS that exposes both. Do not sign off audio on an empty list.
3. Select English, pick an English voice and Test voice. **Listen**, not just observe Speaking. Check system/site volume/output device if native events occur without sound.
4. Switch to Hindi without refreshing. Select Hindi voice; Test voice and Read welcome. Listen to the full Devanagari Hindi sample; confirm it is Hindi and intelligible, not an English voice reading script. If blocked, use explicit Read aloud, inspect the error note and `document.querySelector('#audio-note').dataset.ttsError`, permissions and voice/network availability.
5. Upload/confirm the fictional demo. Listen to the Hindi explanation, including its literal English medicine name. Ask/type `कितने दिन`, `कितनी बार`, then an intentionally conflicting sample answer such as `नाश्ते से पहले`. Listen on at least three turns, inspect readable Hindi transcripts, and confirm no invented or changed instructions.
6. Switch to Hinglish. Pick both voices. Test: `Namaste! Aapki prescription ki instructions ko confirm karein. Doctor ya pharmacist se unclear details poochhein.` Confirm that Hindi words sound Hindi, English terms sound English, and the result is mixed rather than fully translated. Check field amounts/frequency/timing/duration against the source.
7. Listen for voice-boundary gaps, speed changes and brand-name errors. Compare available Hindi/English voice pairs. **Fail naturalness acceptance** if phrase transitions are distracting; the browser API does not guarantee seamless bilingual prosody. Do not change medical wording to make a voice sound better.
8. Repeat **English → Hindi → Hinglish → Hindi → English → Hinglish → Hindi** without refresh. Switch during speech and delayed loading, then Stop and Read aloud. No old queue may resume. Replay an older message: it should intentionally retain its own language, not the latest mode.
9. Test actual microphone allow/deny and a real answer in each mode (`en-IN`, `hi-IN`, `hi-IN`). Hindi/English code-mixed STT accuracy depends on the browser recognizer. Stop playback before speaking; text fallback must remain usable.
10. Test offline/vendor unavailable where safe, unavailable voices, site audio blocking and headphone disconnection; errors must be visible, not a fake successful playback. Restore permissions and retry. Record actual **heard / not heard**, voice names, language, latency, pronunciation observations and failure codes for each case.

**Sign-off table: all currently NOT VERIFIED**

| Real-device check | Result here |
| --- | --- |
| English audible | NOT VERIFIED |
| Hindi welcome and ≥3 turns audible | NOT VERIFIED |
| Natural mixed Hindi/English with correct technical pronunciation | NOT VERIFIED |
| Repeated switches audible, no overlap/stale speech | NOT VERIFIED |
| Actual microphone and transcript in all modes | NOT VERIFIED |
| Chrome/Edge/Safari or target Android/Windows/iOS compatibility | NOT VERIFIED |

## 9. Remaining limitations / next step

- This revision hardens the current free browser provider; it does **not** supply missing Hindi/English voices or claim the Hindi failure is completely fixed on the user's device. Need the actual device/browser voice inventory and listening results above to close the issue.
- Two native voices may sound like different speakers. Web Speech has no guaranteed single-speaker bilingual phoneme control, SSML support or sample-level crossfade; uninterrupted natural neural Hinglish cannot be certified or promised by this implementation.
- The closed lexicon covers authored app scaffolding, not arbitrary Roman-Hindi medicine text. Unknown terms remain literal instead of speculative transliteration. English voices may still mispronounce brand names; no medically risky pronunciation substitutions were invented.
- Mixed output and Hindi responses containing Latin names require both appropriate voices. Missing required voices fail before reading only part of an instruction. Users can always read/type, but that fallback is not equivalent to Hindi audio success.
- Native `start`/`end` events do not expose audio bytes and cannot prove audible output, correct pronunciation, unmuted speakers or vendor service availability. Empty MP3/MIME tests are not applicable unless a real audio-file provider is deliberately introduced later.
- If the target device cannot expose adequate voices, a future evaluated free/self-hosted multilingual speech engine may be needed. None was silently added: low-quality robotic fallback or an unofficial cloud endpoint is not an evidence-based fix for this task.

**No commit, push or deployment performed. Audible Hindi / natural Hinglish acceptance remains open.**


## 10. Follow-up: opt-in diagnostics (30 November 2026)

Added a server-gated development panel (`VOICE_DIAGNOSTICS=1`, off by default)
with browser/OS/voice inventory, English/Hindi/Hinglish selections, language/status
and last error, individual fixed real-synthesis tests, inventory refresh and an
explicitly self-reported downloadable listening record. No pipeline rewrite or
new provider was introduced; metadata-only observer hooks are optional and
exception-isolated. Production/default-off pages do not load the panel module.

See [Windows Chrome validation and diagnostics setup](voice-diagnostics-windows-validation.md).
The real Linux probe still enumerates zero voices. **Windows Chrome listening,
audible Hindi and natural Hinglish remain NOT VERIFIED.** Do not replace that
status with synthetic test passes. Earlier test counts in this report describe
the prior voice implementation; the diagnostics guide/log records the follow-up.
