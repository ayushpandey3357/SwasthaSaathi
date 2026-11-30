# Development Voice Diagnostics and Windows Chrome validation

> Implementation/test snapshot written before subsequent publication approval. Statements about uncommitted or unpublished work describe that audit phase; consult GitHub history for the current published revision. Device/audio limitations remain open unless separately verified.

30 November 2026 · current uncommitted working tree on `arena/3e1b752d-swasthasaathi`.

## Status — Windows listening validation is NOT VERIFIED

The diagnostics implementation is available; **no real Windows Chrome session or human listening result has been obtained in this Linux workspace**. User-agent parsing tests and synthetic speech-event tests are not Windows tests. Nothing has been committed, pushed or deployed.

| Required Windows evidence | Result |
| --- | --- |
| Actual Windows/browser version | NOT VERIFIED / not available here |
| Available Windows Hindi/English voices and codes | NOT VERIFIED / not collected |
| Selected Windows Hindi voice | NOT VERIFIED |
| Selected Windows Hinglish voice pair | NOT VERIFIED |
| Actual English / Hindi / Hinglish playback | NOT VERIFIED |
| Remaining Windows pronunciation problems | NOT ASSESSED — must listen before describing quality |

Do not fill this table with the adapter's fictional voice names or with voices copied from someone else's machine.

## Enable or open the panel

The panel is **off by default**. Enable only for a development instance with server environment `VOICE_DIAGNOSTICS=1`, then restart that server. Other values and URL query parameters do not enable it. Turning it off and restarting removes the panel and its dynamic module loading. This is a development feature gate, not authentication; do not enable it on a patient service.

### Option A: existing development preview, Windows browser

Open the **Voice Diagnostics (development only)** live preview in a full, normal Chrome browser tab **on the Windows device**. The app server may remain on Linux: Web Speech runs in the user's Windows browser. Open the **Voice Diagnostics — development only** disclosure near the bottom of the page. No paid service, account, deployment or installation on the server is needed.

The live preview is temporary. It is not a production deployment or evidence that audio works. Avoid relying on an embedded preview for device permission testing.

### Option B: local Windows execution

Use the revision containing this panel (an older revision will not have it). With the existing Python environment/dependencies installed:

```powershell
$env:VOICE_DIAGNOSTICS = "1"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 0.0.0.0 --port 8002
```

Open `http://localhost:8002` in real Chrome. Stop/restart the server after changing the setting. To disable in the next run:

```powershell
Remove-Item Env:VOICE_DIAGNOSTICS -ErrorAction SilentlyContinue
```

For local Linux reproduction (not Windows validation):

```sh
VOICE_DIAGNOSTICS=1 .venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8002
```

`.env` is not automatically loaded by Uvicorn here; set the shell environment explicitly. Compose's environment allowlist does not automatically forward this developer setting.

## What the panel shows

- Browser, user-agent-reported OS/platform and raw UA (exact Windows version may be reduced/spoofed).
- `speechSynthesis` and `SpeechSynthesisUtterance` availability.
- Total voice count, Hindi voices and English voices with original language codes.
- Resolved Hindi/English selections and the Hinglish pair. These reflect the existing saved preferences and compatible-voice fallback, not a new voice provider.
- Current app language and configured speech/STT language, requested playback language, and last queued/started phrase language/voice. A diagnostic test does not switch app/STT mode.
- Application status, native player status, and timestamp/code for the last speech error. The last error stays visible after a later retry to assist diagnosis.
- Three fixed speech tests, Stop, Refresh inventory, and visible test wording.
- Optional human listening results and fixed-sample pronunciation notes. All start as **not verified**; no engine event auto-selects “heard”. Download JSON to keep/share the evidence after reviewing it.

The panel does not export prescription text, conversation, microphone audio, credentials or page URL. It exports browser/voice metadata, fixed samples, test-attempt time/selections and your optional self-reported listening results/notes. Notes are page-memory only and included only when you download; never put patient information there. No automatic recording, upload, analytics or remote diagnostics API was added.

## Actual synthesis tests

Buttons call the **existing** speech player and native `SpeechSynthesisUtterance`/`speechSynthesis.speak`. There is no mocked audio in the app and no replacement synthesis pipeline.

1. **Test English Voice**: English-only non-medical-advice test, including prescription/dosage and fictional Demo Tablet A.
2. **Test Hindi Voice**: a pure-Devanagari listening prompt. Requires Hindi only, so missing English cannot prevent this isolated Hindi check.
3. **Test Hinglish Voice** uses exactly:

> नमस्ते! इस fictional prescription में Demo Tablet A और Sample Capsule B के नाम हैं; dosage units की pronunciation जाँचने के लिए 1 tablet, 5 mg और 0.5 mL सुनिए। यह केवल voice test है, दवा लेने की सलाह नहीं है।

This is deliberately mixed script to preserve the spoken Hindi/English wording and literal fictional names, units and numbers without speculative transliteration. It passes through the same existing phrase planner and corresponding Hindi/English voices. It does **not** instruct anyone to take medicine or derive doses from a prescription.

`queued` means submitted to the browser, `speaking` means a native start event, and `engine-ended` means the native queue finished. **None means sound was heard or pronunciation was correct.** No successful-audio indicator is generated automatically.

## Missing Hindi recovery

- Before playback, the panel warns clearly if no compatible Hindi voice is enumerated, rather than silently returning or calling English “Hindi”. If voice enumeration throws, that has a distinct inventory warning.
- Existing selection matches Hindi tags such as `hi`, `hi-IN`, `hi_IN`, preferring the requested locale. If the saved preferred voice is absent, another available matching Hindi voice is tried. No English substitution occurs.
- The existing six-second event-driven discovery wait remains intact. If a compatible Hindi voice arrives during it, the pending request uses it. Later `voiceschanged` events update lists/selections without refresh; use Refresh inventory/Test Hindi Voice to retry manually.
- If there are truly no Hindi voices, enable/install the Hindi **speech** component/voice in Windows language/speech settings (wording varies by Windows version), then Refresh and inspect the actual list. Installing a display language alone does not prove a speech voice is available. Browser/vendor voices may depend on network/service support.
- Hindi-only test can run without English. The mixed test needs both voices; partial instructions are not passed off as a complete readout. With no synthesis API, test buttons are disabled and text remains usable.
- Permission, network, audio device, enumeration and native synthesis failures remain visible; text/manual retry are available. The panel cannot install an OS voice, unmute speakers or repair a browser vendor's service.

## Windows Chrome listening checklist

Use fictional data only. Do not test-call 112.

1. Record Windows edition/version and real Chrome version, normal/full tab, volume/output device and site sound settings. Confirm both voice lists in the panel. Choose Hindi and English using the existing voice controls above it (switch the app to Hindi/Hinglish to reveal the English technical-term selector).
2. Click **Test English Voice** and **listen**. Record heard/not heard only after listening. Then click **Test Hindi Voice** and listen to the full prompt. A Speaking status is not sufficient.
3. If Hindi fails, record the last error and actual available voices; follow recovery above. Verify English has not silently been substituted. If start/end occur without sound, check Chrome/site/system volume and the chosen output device.
4. Click **Test Hinglish Voice**. Listen specifically to `fictional prescription`, both fictional names, `dosage units`, `pronunciation`, `1 tablet`, `5 mg`, `0.5 mL`, and surrounding Hindi. Note inaccurate sounds, dropped words, number/unit errors, speed changes and voice-boundary gaps. Do not change medicine wording to make a voice sound better.
5. Repeat the three tests, interrupt with Stop, change chosen voices, and repeat app mode changes English → Hindi → Hinglish → Hindi → English without refresh. No previous queued audio should resume. Test buttons intentionally keep the current app language unchanged; their requested/actual phrase language is shown separately.
6. With the fictional demo, listen to a Hindi explanation over at least three conversation turns. Test real microphone allow/deny in each app mode. Existing mic behavior remains tied to app/STT mode, not the last diagnostic button.
7. Enter the optional self-report for each test and fixed-sample pronunciation notes; **Download diagnostics JSON**. It records the voice selections at the start of each attempted test as well as the current inventory. Review before sharing. Never interpret an unset/“not verified” field as heard.
8. Append actual results to the Windows evidence table above, including voice names/codes and reproduction details for failures. Keep Hindi and Hinglish quality gates open until an actual listener signs off. Browser speech cannot guarantee seamless single-speaker bilingual prosody.

## Verification performed in this workspace

Baseline before this diagnostics task: **158 pytest checks and 26 speech unit tests passed**.

- Backend checks verify the explicit server flag and no-store root response; a query parameter cannot enable it.
- Dependency-free Node tests verify metadata-only/exception-isolated observation, UA identification logic (synthetic UA strings, not Windows execution) and exact mixed-sample preservation/routing.
- `tests/voice_diagnostics.py` verifies default-off module/DOM absence, fixed test buttons using the existing player, Hindi-only isolation, compatible Hindi fallback/late discovery, last-error retention, inventory/unsupported failures, no patient-text export, responsive layout and an optional axe audit. Adapter events in these assertions are **simulated**, not audio evidence; normal functional tests retain CSP, bypass used only for axe injection.
- Separately, that script opens **unmocked** Linux Headless Chromium 158.0.8127.0, tries all three test buttons, and records actual inventories/statuses. It observes **zero voices**, selected Hindi/English/Hinglish voices **none**, `voice-unavailable` errors and **no verified sound**. It does not spoof Windows or synthesize successful events.
- Actual Windows Chrome validation is **NOT VERIFIED**; no Windows browser/OS/audio device is provided in this workspace. Pronunciation cannot be evaluated from the zero-voice Linux result.

Ignored local evidence: `.cache/evidence/voice-diagnostics/real-linux-browser.json`, `real-linux-panel.png`, synthetic export (explicitly named), axe JSON and regression logs. Generated evidence is not committed.

Run developer-panel acceptance with default app on 8000 and diagnostics-enabled app on 8002:

```sh
.venv/bin/python -m pytest -q
node --experimental-default-type=module --test tests/speech.test.mjs tests/voice_diagnostics.test.mjs
.venv/bin/python tests/voice_diagnostics.py
```

`DIAGNOSTICS_URL` overrides the diagnostics URL; `BASE_URL` overrides the default-off app URL. Native JS modules are served directly; syntax/compile checks apply, not an invented npm build.

### Final executed results for this diagnostics patch

| Status | Check | Result |
| --- | --- | --- |
| **PASS** | `python -m pytest -q` | **160 passed, 2 known warnings in 5.21s** (two new flag-gate cases). |
| **PASS** | Node speech + diagnostics unit tests | **30/30**, including all previous 26; no packages installed. |
| **PASS** | Live native smoke / API | Native OCR ran (`candidates`); **38/38 API checks**. |
| **PASS** | Existing browser/journey/recheck/voices/voice_pipeline/emergency/improvements scripts | All pass; simulated microphone/voice event cases remain labelled simulated. |
| **PASS** | Diagnostics-specific acceptance | Off by default and not URL-enabled; buttons/native-player routing, compatible Hindi fallback/delayed recovery, error handling, metadata-only export, responsive layout. These adapter assertions are not sound tests. |
| **PASS** | axe accessibility | Zero detected violations in five normal states, five local serverless states and the open development panel. Not a manual screen-reader certification. |
| **PASS** | Build/static checks | Python compileall, all web JS module syntax checks, `git diff --check`; release-asset tests included in pytest. No frontend compilation pipeline or runtime dependency change. |
| **OBSERVED / BLOCKED** | Unmocked Linux Chromium diagnostics | No available voices; selected Hindi/English/Hinglish voices none; missing-voice errors visible. No audible success claimed. |
| **NOT VERIFIED** | Real Windows Chrome, physical audio and pronunciation | Unavailable in this environment. Requires the actual Windows listening/evidence procedure above. |

Logs: `.cache/evidence/voice-diagnostics/regression.txt` and `diagnostics-tests.txt`.

Implementation files in this phase: `app.py`, `.env.example`, `web/index.html`,
`web/app.js`, optional metadata hooks in `web/speech.js`, new
`web/voice-diagnostics.js`, scoped developer CSS in `web/style.css`,
`tests/test_backend.py`, `tests/speech.test.mjs`, new
`tests/voice_diagnostics.test.mjs` and `tests/voice_diagnostics.py`, README and
voice documentation. Earlier uncommitted product/voice changes remain intact.
