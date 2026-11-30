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
- Daily check-in create, edit, complete today, undo and delete; persistent SQLite.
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

The verified deployment path is a long-running Python service using the Dockerfile,
native Tesseract (`eng` + `hin`) and a writable persistent `/data` volume. Importing
this repository into a serverless platform does not automatically run that Dockerfile
or provide its OS packages and persistent storage.

The runtime `requirements.txt` uses flat exact package pins rather than a
`-c constraints.txt` include: Vercel's requirements parser rejected that include
with `PYTHON_REQUIREMENTS_PARSE_ERROR` in the reported build. The same tested
versions remain recorded in `constraints.txt`, and a regression test checks they
stay synchronized. Redeploy the commit containing this fix to retry the build;
a successful dependency parse is not proof of runtime compatibility.

For a Vercel `FUNCTION_INVOCATION_FAILED` screen, inspect the deployment's **runtime
function logs** before assigning a cause. A Ready deployment is not proof that the
application starts or renders. In this app, startup creates a SQLite database under
`DB_PATH` (by default inside the project), so a read-only application directory is a
possible startup failure. A temporary database path is not durable reminder storage.
Native Tesseract and its language data must also be available for real OCR; otherwise
the app offers manual transcription. The deployment hostname must be explicitly
included in `ALLOWED_HOSTS`; a rejected host normally produces HTTP 400, not proof
of the function-crash cause.

For the existing architecture, prefer a container-capable host with persistent disk.
Configure HTTPS and the exact allowed hostname, then test the homepage, `/healthz`,
real OCR and reminder persistence on that deployed instance. Vercel operation is
**not verified** by this project. Do not expose this shared, unauthenticated prototype
as a patient service; use fictional data for any public demonstration.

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
| `DB_PATH` | Local `.data/reminders.sqlite3`; container `/data/reminders.sqlite3`. |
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

## Hindi playback and voice selection

The **Playback voice** selector lists only browser/device voices matching the
playback language. Select a voice and use **Test voice** to listen before using
Read aloud. Hindi and Hinglish playback uses Hindi-script text; Hinglish display
text stays in Roman script. Confirmed medicine names and unsupported source text
are preserved literally, not automatically transliterated or guessed.

The app listens for the browser's delayed voice list and remembers your choice
separately for Hindi and English. If no matching voice is available, it shows a
warning rather than silently using an English default voice for Hindi. Enable or
install a Hindi speech voice in the device's speech settings, or try another
browser, then reload. The dropdown cannot install voices or make an existing
synthetic voice sound natural. Pronunciation depends on the chosen voice and must
be checked on the actual device. Text input and on-screen replies remain usable.
No paid speech service, recorded narrator or new API key is required.

## Try the complete demo

1. Select a language. Enable spoken replies if your browser has a working voice.
2. Download an English or Hindi **fictional OCR sample** from the app and upload it, or select
   **Try demo prescription** to bypass OCR honestly.
3. Compare every field with the sample. Correct any error via **Edit**. For an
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
| `GET /healthz` | Database-backed health. |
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
completion date is explicitly supplied. Check-ins repeat daily until deleted.

## Tests

Install `requirements-dev.txt` into the existing venv. With the app running in
a separate terminal:

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests/test_backend.py tests/test_teachback.py -q
.venv/bin/python tests/smoke.py
.venv/bin/python tests/full_api_test.py
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser.py
.venv/bin/python tests/journey.py
.venv/bin/python tests/recheck.py
.venv/bin/python tests/voices.py
.venv/bin/python tests/emergency.py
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
The browser stores only language/voice preferences and alert deduplication markers,
not prescription contents, in localStorage.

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
- Only check-in time, demo flag and completion date are written to SQLite. Uploaded
  images, OCR text and conversation are processed transiently, not saved by the
  app. Session reset reloads the page; it is not a secure-erasure guarantee.
- No accounts, user isolation, real family messaging or access-control system.
  All visitors to a shared instance can see/change its check-ins. Use fictional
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

- [Initial audit](docs/initial-audit.md)
- [Current QA verification / compliance / judge evaluation](docs/qa-report.md)
- [Three-minute recording plan](docs/demo-recording-plan.md)
- [Pitch deck PDF](docs/pitch-deck.pdf) and [editable slide content](docs/pitch-content.json)

The public repository is not proof that the latest local changes were published.
Confirm the submitted Git revision includes these files. Originality and work
during the hackathon must be attested by the entrant; line count cannot prove it.
