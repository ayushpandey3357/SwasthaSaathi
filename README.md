# Swastha Saathi

**Hear the instruction. Verify the source. Say it back.**

**[Try the live demo](https://swastha-saathi.vercel.app/)**

Use fictional data only. The deployed homepage is reachable; live OCR, physical
voice/audio and reminder persistence have not been independently verified.

A voice-first Hindi / English / Hinglish prescription-understanding prototype
for **Build for Bharat (Scaler), Round 2**. Intended for older adults, people
with limited health literacy, and their family caregivers.

> A companion for reading existing instructions, not a doctor. No diagnosis,
> prescriptions, dose changes, missed-dose advice, or clinical-compliance claim.
> Use fictional information during evaluation.

## One focused journey

**Upload → local OCR → user review/correction → source confirmation → simple
explanation → spoken or typed instruction teach-back → optional daily check-in.**

Patients and caregivers may find written instructions difficult to understand.
Rather than accept a simple yes, Swastha Saathi asks the user to describe the confirmed amount,
frequency, timing and duration. A mismatch leads to a gentler explanation of the **same confirmed source**.
User confirmation does not make a transcription clinically validated.

- Fictional demo works without a key, OCR installation, or database preparation.
- JPEG, PNG and WebP preview and OCR; 8 MiB / 12-megapixel limits.
- English/Hindi OCR suggestions remain unverified until compared and confirmed.
- Unknown fields stay blank. Unsupported wording is quoted, not interpreted.
- English, Hindi and Hinglish UI, explanations and narrow read-back questions.
- Browser microphone input, spoken responses, permission guidance and text fallback.
- Understanding check states: **understood / partially understood / needs clarification**.
- Daily check-in create, edit, complete today, undo and delete; SQLite locally or
  explicitly labelled tab-session storage in Vercel mode; duplicate-time protection.
- Caregiver summary includes assistance state and attempt count, **on this screen only**. No family notification is sent.
- Large touch controls, keyboard focus, responsive layout and bundled Hindi font.
  Noto Sans Devanagari is redistributed with its license in `web/fonts/OFL.txt`.

**Be honest about the AI:** OCR uses Tesseract. The core explanation and
teach-back engine uses source-based rules, not a generative LLM. An optional
cloud model can select an introduction style for the unchanged fictional demo
only. The UI identifies provenance. It does not send patient text to this model.

## Architecture and stack

```text
Browser: HTML / CSS / ES modules
  ├─ Web Speech recognition → transcript → same-origin API
  ├─ speechSynthesis ← on-screen explanation
  └─ upload / review / check-in controls
                 │
FastAPI + Pydantic (one Python service)
  ├─ Pillow → native Tesseract eng+hin → conservative field parser
  ├─ engine.py + teachback.py: glossary + four-field source comparison
  ├─ SQLite: time, demo marker, completion date only
  └─ optional OpenAI-compatible introduction selector (fixed prompt only)
```

No frontend compilation, external database, login or paid API is required.
Speech recognition may use the browser vendor's remote service. Keyless is **not**
a claim of fully offline voice. TTS depends on installed browser/OS voices.

## Folder structure

```text
app.py                     API, OCR, persistence, request safeguards
engine.py                  controlled multilingual read-back
teachback.py               conservative four-field instruction comparison
web/                       UI, translations, styles, font and fictional sample
Dockerfile                 Python app + native English/Hindi Tesseract
 docker-compose.yml        service, local port 8000, named data volume
requirements.txt           flat pinned runtime dependencies for pip/build tools
constraints.txt            matching tested runtime pins (checked by tests)
requirements-dev.txt       test / audit / pitch-building tools
 tests/test_backend.py     isolated API, safety, OCR-parser and migration tests
 tests/test_teachback.py   multi-field comparison and adversarial source tests
 tests/recheck.py          multilingual journeys, configuration and speech error matrix
 tests/smoke.py             live keyless API + optional/required OCR checks
 tests/full_api_test.py     extended live API checks
 tests/browser.py           browser text-fallback journey
 tests/journey.py           expanded browser journey and labeled adapter simulations
 tests/accessibility.py     optional axe-core audit (requires local npm QA tool)
 tests/docker_acceptance.py cross-platform Docker + persistence acceptance
scratch/*.ps1              portable Windows test entry points
 tools/build_pitch.py       reproducible text-readable PDF generation
 docs/                     audit, final report, recording plan, pitch content/PDF
```

`create-swastha-saathi.sh` is a **historical reference-project generator**. It is
not the current app or installation method and is excluded from app line counts.
Do not run it to update this checkout.

## Prerequisites

- Python **3.11+** for local execution (tested here on 3.11; Docker targets 3.12).
- Internet for initial dependency installation.
- For local image extraction: native Tesseract with **eng** and **hin** data packs.
  Check `tesseract --list-langs`. Docker installs both. If absent, the app opens
  and offers manual transcription; it does not pretend OCR succeeded.
- For voice: a compatible browser such as Chrome, microphone permission and
  HTTPS or localhost. Hindi voice/recognition availability varies by device.
- Docker Desktop / Engine with Compose v2 for the one-command container path.

## Run locally — Windows PowerShell

These are the Windows equivalents of the tested Python commands. This Linux
workspace has no PowerShell or Windows runtime, so Windows execution itself is
**NOT VERIFIED**. No activation-policy change is needed with these commands.

```powershell
git clone https://github.com/ayushpandey3357/SwasthaSaathi.git
cd SwasthaSaathi
# Use the revision containing the submitted changes, not an older main checkout.
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_API_KEY = ""
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open **http://localhost:8000**. Leave the terminal running. Stop with Ctrl+C.
No `.env` file is needed or read automatically by Uvicorn. Install local
Tesseract separately or use Docker to exercise actual OCR.

## Run locally — Linux/macOS

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
LLM_API_KEY= .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

For an Arena development preview, use `--host 0.0.0.0` instead. API calls are
relative and stay on the same origin; browser code never calls a backend localhost.

## Docker — judge setup

```sh
docker compose up --build
```

Open **http://localhost:8000**. No `.env` or secret is required. First build needs
network access for the base image, OS packages and Python packages. The app runs
as a non-root user. The Compose port is loopback-only for local judging.

The `reminders` named volume survives `docker compose down`. **Do not use `-v`**
if you want to preserve check-ins. The health check queries the reminder table.

Docker was unavailable in the implementation workspace. The commands were
attempted but could not execute. Before submission, run the acceptance test
on a machine with Docker running:

```sh
python tests/docker_acceptance.py
```

It builds, waits for health, checks the actual main screen, requires working OCR,
and verifies a test reminder across container recreation. It deletes only its
own test reminder and leaves the app running. It does not delete the data volume.
Run in a clean keyless environment for the keyless acceptance check.

Windows equivalent (with Python installed):

```powershell
$env:LLM_API_KEY = ""
python tests\docker_acceptance.py
```

## Hosting compatibility

**Recommended full-feature architecture:** a long-running Python service using the
Dockerfile, native Tesseract (`eng` + `hin`) and a writable persistent `/data`
volume. Native OCR is tested locally; a Docker build/run is **NOT VERIFIED** in
this workspace because Docker is unavailable. A serverless import does not run
this Dockerfile or install its OS packages.

### Vercel: intentionally limited demonstration mode

- Existing root `app.py` exports the ASGI `app`; use Vercel's **FastAPI** framework
  detection with the repository root as Root Directory, not a static-site build
  or a Node command. No legacy `builds`/catch-all rewrite configuration is needed.
  `/` renders the application, `/assets/*` serves the bundled JS/CSS/font/samples,
  and `/api/*` remains on the same origin. Do not serve `web/index.html` directly.
- `requirements.txt` already has flat exact pins (the earlier constraints-parser
  fix). `constraints.txt` records matching versions. No package upgrades or
  removal of pins are part of this improvement. `.vercelignore` excludes local
  databases, environments, secrets, development tools and evidence.
- Vercel sets `VERCEL=1`. In that mode startup and health **never open SQLite**;
  `/api/reminders*` returns 503 for valid requests. The frontend instead validates
  check-ins in this tab's **sessionStorage**, never sending them to those APIs.
  Refresh retains them; this is not durable or cross-device storage. Browser
  session restore/duplicated tabs may copy or restore sessionStorage: do not
  treat tab closure as secure erasure. Delete check-ins explicitly on shared devices.
  If storage is blocked/full, a visible warning explains the page-memory fallback.
- Vercel's exact `VERCEL_URL` and `VERCEL_PROJECT_PRODUCTION_URL` hostnames are
  accepted when provided. Add the actual public alias/custom domain to
  `ALLOWED_HOSTS` (hostnames only). A rejected Host gives HTTP 400, not evidence of
  an import crash. Keep secrets only in server environment variables.
- **Native Tesseract/language packs are not supplied by Python requirements.**
  Unless separately provisioned, expect OCR to return its unavailable state;
  manual source transcription and the explicitly fictional demo remain usable.
  Do not describe this as full real-prescription OCR on Vercel. The platform may
  enforce a request-body limit below the app's 8 MiB limit; use small images.
- `LLM_API_KEY` may be empty. Optional provider outages fall back to deterministic
  source-based text. Health does not certify OCR, speech, provider or storage durability.

Local reproduction, **not** a Vercel cloud build/deploy:

```sh
VERCEL=1 DB_PATH=/proc/must-not-write/checkins.sqlite3 .venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8001
# With normal server on 8000 and this one on 8001:
.venv/bin/python tests/improvements.py
```

Actual Vercel build, bundle and deployed URL for this revision are
**NOT VERIFIED**. After approval to publish/deploy, inspect build and runtime logs;
verify `/`, `/healthz`, `/assets/app.js`, `/assets/reminders.js`, font and samples
return successfully, manually transcribe a fictional source through Teach-Back,
and check tab storage/reload/blocked-storage behavior. A Ready status or successful
dependency parse alone is not acceptance. See
[the improvement report](docs/project-improvement-report.md) for the exact evidence.

For public use beyond a fictional demo, use an authenticated, isolated backend
with persistent database and native OCR worker; do not use shared SQLite or
an ephemeral `/tmp` database as patient storage. HTTPS, abuse protection and
clinical/privacy review are still required.

## Troubleshooting

| Symptom | Check / recovery |
| --- | --- |
| Docker command missing or daemon unavailable | Install/start Docker Desktop with Linux containers and check `docker compose version`. Then run `docker compose config` and `docker compose up --build`. |
| Port 8000 already in use | Stop the previous local Uvicorn/Compose instance before starting another. Use `docker compose ps` and `docker compose logs --tail=100 app` to inspect startup; health alone does not verify the UI. |
| Health works but the screen is blank | Open `http://localhost:8000` in a full browser tab, hard refresh, and inspect browser Console/Network for failed `/assets/` requests. Run `tests/browser.py` against that same instance. |
| OCR unavailable, empty or unclear | Use the linked printed fictional samples first. For local execution, check `tesseract --list-langs` contains `eng` and `hin`. In Docker, run `docker compose exec app tesseract --list-langs`. Use manual transcription and compare every field with the source; never guess. |
| Upload rejected | Use a valid JPEG, PNG or WebP, at most 8 MiB and 12 megapixels. Unknown/unreadable fields must remain blank. |
| Microphone or audio does not work | Use a compatible browser on localhost/HTTPS, check site microphone permissions and installed Hindi/English voices. Use typed answers and on-screen text if speech fails. Automated speech adapters do not prove real audio works. |
| Keyless notice or failed service check | An empty key is supported; source-based explanations still work. Use **Retry service check** after a temporary status failure. “Configured” reports key presence, not provider reachability. Do not add a paid key just to start the app. |
| A correct paraphrase is not accepted | The automatic checker has a limited grammar. Review the four confirmed source points or use **Try the understanding check again**. Ask a doctor/pharmacist about unclear instructions; do not change treatment to obtain a match. |
| No notification arrives | Alerts are best-effort with the page open and active and browser/OS permission granted. Saved check-ins remain visible if alerts are denied/unsupported. Use a separate reliable alarm when needed. |
| Check-ins remain after Clear Session | Expected: session clearing removes the prescription/conversation/assistance state, not saved check-ins. Delete check-ins separately. `docker compose down` preserves the named volume; do not use `-v` unless intentionally deleting its data. |

Never paste patient information, credentials or unredacted logs into public issues.
See [the final release audit](docs/final-release-audit.md) for current evidence and remaining sign-offs.

## Environment variables and keyless mode

All settings are optional. `.env.example` has placeholders only. Compose reads
an optional `.env`; for local Uvicorn, set shell environment variables explicitly.

| Variable | Default / purpose |
| --- | --- |
| `DB_PATH` | Local `.data/reminders.sqlite3`; container `/data/reminders.sqlite3`; unused with `VERCEL=1`. |
| `VERCEL` | Platform-provided `1` enables no-DB/tab-session mode. Leave unset locally/Docker for SQLite. |
| `LLM_API_KEY` | Empty. Optional server-side credential; never sent to the frontend. |
| `LLM_BASE_URL` | `https://api.openai.com/v1`; server-configured HTTPS endpoint. |
| `LLM_MODEL` | `gpt-4o-mini`; optional introduction selector. |
| `ALLOWED_HOSTS` | Additional comma-separated hostnames, without scheme or port. Localhost, 127.0.0.1 and `*.e2b.app` are always accepted. |

The configuration check has explicit loading/configured/keyless/error states, an 8.5-second timeout and a retry control. “Configured” means a key is present, not provider health. Without a key, the UI says **keyless mode active**. The whole core flow remains
available when OCR and browser speech dependencies are installed/available.
The optional model receives only a fixed fictional-demo prompt and language
code. It can return only WARM or BRIEF; timeouts, malformed output and failures
fall back to rules. It is not an open-ended medical model.

## Emergency contact — India

The dashboard has a prominent **Call 112 — Emergency services (India)** link.
[India's official ERSS FAQ](https://112.gov.in/faq) lists 112 for emergency
police, fire and ambulance assistance. On a supported phone, `tel:112` opens the
phone's calling interface; the user must complete the call, explain the emergency
and provide their location to request an ambulance. The app does not book or
dispatch one, detect the caller's location, or confirm that a call connected.

The number remains visible for manual dialing if a desktop/browser has no phone
handler. It is accessible without a prescription, API key, microphone or working
JavaScript. Outside India, use the local emergency number. **Do not make test
calls to emergency services.** Automated tests intercept link activations and
never contact 112; actual phone calls and dispatch are not verified.

## Hindi/Hinglish speech and voice selection

Playback uses the browser/device **Web Speech API**, not a server audio-file API.
A browser exposing `speechSynthesis` may still have **zero installed voices**.
Hindi output requires an enumerated Hindi voice; English names/technical phrases
require an English voice too. Missing voices produce an explicit error and text
fallback, never a fake successful or silent English substitution for Hindi.

Select the **Playback voice** and (in Hindi/Hinglish) the **English voice for
names and technical terms**. Choices are remembered separately by language.
**Test voice** in Hinglish exercises both. Hindi uses Devanagari; Hinglish keeps
its original mixed wording, respelling the app's authored Roman Hindi for Hindi
pronunciation and routing English phrases to an English voice. Medicine names,
quoted unknown source text, numbers and units are not guessed or transliterated.
Historical Read aloud buttons retain their original language/text.

Voice loading is event-driven with a bounded six-second wait and a new attempt
on every manual retry; lists arriving later update without refresh. Playback
cancels on language/voice change, Stop, microphone start and page exit. It resumes
a paused synthesizer and reports engine errors/start/end timeouts. If autoplay
is blocked, tap **Read aloud** or **Test voice** and check site sound permissions.
Install/enable Hindi and English speech voices in OS settings or use a supported
browser if the lists remain empty. Browser speech may depend on vendor services.

**Audio quality and audible Hindi are NOT VERIFIED in this workspace:** unmocked
Chromium reports zero voices, so no sound was produced. Automated adapters only
verify routing/lifecycle, not audio. Phrase-level code switching can still sound
like two speakers; Web Speech cannot guarantee seamless bilingual neural prosody
or correct brand-name pronunciation. No paid API, recorded narrator, fake sample
or additional runtime dependency was introduced. See the root causes, exact tests
and device-listening checklist in
[the voice-language quality report](docs/voice-language-quality-report.md).

### Development-only Voice Diagnostics

Set server environment `VOICE_DIAGNOSTICS=1` and restart to enable the opt-in
panel near the bottom of the page. It is off by default; URL query parameters
cannot enable it. It shows browser/OS, available voices and codes, resolved
Hindi/English/Hinglish selections, requested/current speech language, playback
status and the last error. Three separate test buttons use the **existing real
browser synthesis**, not recorded/mocked audio; they do not change app/STT mode.

The panel can export metadata and an explicitly self-reported listening record;
it does not automatically record/upload audio or export prescription/conversation
text. Native start/end events are **not** proof of audibility. Real Windows Chrome
listening remains **NOT VERIFIED** here. See
[Windows Chrome validation and diagnostics setup](docs/voice-diagnostics-windows-validation.md)
for the PowerShell commands, fixed mixed-language sample, recovery and evidence
checklist. Turn the setting off after development; never use patient data.

## Try the complete demo

1. Select a language. Enable spoken replies if your browser has a working voice.
2. Download an English or Hindi **fictional OCR sample** from the app and upload it, or select
   **Try demo prescription** to bypass OCR honestly.
3. A photo can be rotated left/right and read again; this clears its prior
   confirmation. Reading/finished/failure states show actual request state, not
   simulated accuracy percentages. Compare every field with the sample. Correct any error via **Edit**. For an
   upload/manual entry, tick the source-comparison checkbox before confirming.
   Editing any field clears that checkbox. Missing details must not be guessed.
4. Hear the explanation. Say or type **“after breakfast”** to see a partial match,
   or **“नाश्ते से पहले”** to see a correction.
5. Say **“1 गोली दिन में 2 बार नाश्ते के बाद और रात के खाने के बाद 5 दिन तक”**. Show all four field matches. Timing alone is only a partial answer. Use **Try the understanding check again** to retry.
6. Optionally create a daily check-in. Edit its time, complete today's check-in,
   undo or delete it. Completion is **not a medicine-taken record**.
7. Show the caregiver summary and help checkbox. No family message is sent.

A maximum-three-minute [recording plan](docs/demo-recording-plan.md) and a
[text-readable pitch PDF](docs/pitch-deck.pdf) are included. Video still needs
real recording and upload. Physical microphone and audible playback must be
tested on the recording device; simulated browser events do not count.

## API reference

OpenAPI schema: `/openapi.json`. Interactive `/docs` may need network access for
its documentation assets. Frontend and API share one origin; CORS is not enabled.

| Method / path | Purpose |
| --- | --- |
| `GET /` | Actual application screen. |
| `GET /healthz` | Database-backed locally; app health only in no-DB Vercel mode. |
| `GET /api/status` | Whether the optional key is configured, never its value. |
| `GET /api/demo` | Fictional single-medicine fields. |
| `POST /api/ocr` | Raw JPEG/PNG/WebP bytes, matching Content-Type. Returns `raw`, `fields`, `flags`, `outcome`; never medically verified. |
| `POST /api/explain` | `{rx, lang, confirmed: true, demo?: false}`. Returns `text`, `teach`, `source`. |
| `POST /api/reply` | `{rx, lang, confirmed: true, phase: "teach" or "chat", text, misses?: 0}`. Returns `text`, `verdict`, `source`; graded answers also include `understanding`, per-field `coverage`, `scope`, and `method`. |
| `GET /api/reminders` | List check-ins. |
| `POST /api/reminders` | `{time: "19:00", confirmed: true, demo?: false}`; returns 201. |
| `PATCH /api/reminders/{id}` | `{time: "20:00", confirmed: true}` or `{completed_on: "YYYY-MM-DD" or null, confirmed: true}`. |
| `DELETE /api/reminders/{id}` | Delete one check-in; returns 204 or 404. |

`rx` has `medicine` (required), `dose`, `frequency`, `timing`, `duration` (each up
to 180 characters). Language: `en`, `hi`, `mix`. Unknown fields and invalid input
are rejected. Missing optional prescription details stay empty. Completion dates
are browser-local calendar dates; editing a time resets completion unless a new
completion date is explicitly supplied. Check-ins repeat daily until deleted. Duplicate same-time/same-demo creates or edits
return 409 without changing existing data. In Vercel mode these reminder APIs are
disabled (503); the browser uses the tab-session adapter described above.

## Tests

Install `requirements-dev.txt` into the existing venv. With the app running in
a separate terminal:

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/python tests/smoke.py
.venv/bin/python tests/full_api_test.py
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser.py
.venv/bin/python tests/journey.py
.venv/bin/python tests/recheck.py
.venv/bin/python tests/voices.py
.venv/bin/python tests/voice_pipeline.py
# Optional Node 22+ dependency-free speech planner/controller unit tests:
node --experimental-default-type=module --test tests/speech.test.mjs tests/voice_diagnostics.test.mjs
# Default server on 8000 + VOICE_DIAGNOSTICS=1 server on 8002:
.venv/bin/python tests/voice_diagnostics.py
# Real native voice inventory/event probe (does NOT certify audible sound):
.venv/bin/python tests/voice_device_probe.py
.venv/bin/python tests/emergency.py
# Also start local VERCEL=1 mode on 8001 for new acceptance checks:
.venv/bin/python tests/improvements.py
.venv/bin/python -m pip_audit -r requirements.txt --progress-spinner off
```

PowerShell equivalents (not executed in this Linux workspace):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest tests/test_backend.py tests/test_teachback.py -q
.\.venv\Scripts\python.exe tests\smoke.py
.\.venv\Scripts\python.exe tests\full_api_test.py
.\.venv\Scripts\python.exe tests\browser.py
.\.venv\Scripts\python.exe tests\journey.py
.\.venv\Scripts\python.exe tests\recheck.py
```

`BASE_URL` overrides the live-test URL. `CHROMIUM_PATH` can select an already
installed Chromium binary in restricted environments. `REQUIRE_OCR=1` makes
smoke tests fail if native OCR is unavailable. The Docker acceptance test sets it.
Backend tests use temporary databases. Live tests delete only their own reminders.
`pytest.ini` collects `test_*.py` only: live scripts are executed explicitly, so
`full_api_test.py` cannot make network requests or exit during pytest collection.
The browser stores only language/voice preferences and alert deduplication markers,
not prescription contents, in localStorage. In Vercel mode sessionStorage additionally
holds check-in ID/time/demo/completion date only, never prescription content.

Browser tests explicitly distinguish actual API interactions from simulated
speech/OCR adapter cases. Neither proves real audio, OS notifications or accent
accuracy. Full verification evidence and remaining gaps are in
[the current QA report](docs/qa-report.md).

Optional accessibility checks (with the app running):

```sh
npm install --prefix .cache/qa --no-audit --no-fund axe-core
.venv/bin/python tests/accessibility.py
```

Regenerate the pitch after editing `docs/pitch-content.json`:

```sh
.venv/bin/python tools/build_pitch.py
```

## Safety, privacy, security and known limitations

- This is not a medical device or production healthcare system. Ask a doctor or
  pharmacist about unclear details, diagnosis, treatment or any change to medicines.
- OCR prefill intentionally requires one printed, explicitly labeled block:
  `Medicine:`, `Dose:`, `Frequency:`, `Timing:`, `Duration:` (or the supported
  Hindi labels), one per line. Handwriting, abbreviations, multi-medicine and
  complex layouts usually need manual transcription. Do not present the sample
  as representative of all real prescriptions.
- Automatic instruction comparison covers recorded amount, frequency, timing and duration with a limited grammar. It abstains on
  unsupported/inconsistent instructions. It is not a measure of full health
  literacy or safe medicine use. “After meals” never becomes named meals.
- Browser speech depends on permissions, network, browser, OS and language
  support. Hinglish uses `hi-IN`; Roman Hindi can be typed. Browser vendors may
  process audio. A denial or unavailable API leaves the text flow usable.
- Notifications are best-effort **while the page is open and active**, not
  background push or a reliable alarm. Use a separate dependable alarm if needed.
  Demo alerts say not to take any medicine for the alert.
- Only check-in time, demo flag and completion date (plus record ID) are written
  to SQLite locally, or to this tab's sessionStorage in Vercel mode. Uploaded
  images, OCR text and conversation are processed transiently, not saved by the
  app. Session reset reloads the page; it is not a secure-erasure guarantee.
- No accounts, user isolation, real family messaging or access-control system.
  In server-SQLite mode, all visitors to a shared instance can see/change its
  check-ins. Vercel mode disables that API and uses browser tab storage; that is
  not an authenticated user account or a secure patient-data system. Use fictional
  data and do not publicly deploy this as a patient service.
- Requests use same-origin checks for browser mutations, strict field validation,
  bounded JSON/image sizes, bounded concurrent OCR work, fixed OCR timeout,
  Host validation, no-store API responses, CSP and no-sniff headers. Validation
  responses do not echo rejected medical input. No clinical/regulatory compliance
  is claimed. These controls do not replace authentication or production review.
- The server does not intentionally log medical request bodies. Infrastructure
  and browser vendors have their own logging policies. Do not put patient data
  in URLs or external feedback reports.
- A production launch needs HTTPS, authentication/isolation, abuse protection,
  monitoring, consent/retention policy, accessibility and clinical-safety review.
  Arena preview is development-only, not a durable public deployment.

## Submission assets and status

- [Current product improvement report and test results](docs/project-improvement-report.md)
- [Initial audit](docs/initial-audit.md)
- [Current QA verification / compliance / judge evaluation](docs/qa-report.md)
- [Three-minute recording plan](docs/demo-recording-plan.md)
- [Pitch deck PDF](docs/pitch-deck.pdf) and [editable slide content](docs/pitch-content.json)

The public repository is not proof that the latest local changes were published.
Confirm the submitted Git revision includes these files. Originality and work
during the hackathon must be attested by the entrant; line count cannot prove it.
