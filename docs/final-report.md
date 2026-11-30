> Historical report from the previous pass. For current behavior and test results, see [QA recheck report](qa-report.md). Timing-only grading described below has been superseded.

# Swastha Saathi — implementation and verification report

**Date:** 30 November 2026  
**Working branch:** `arena/3e1b752d-swasthasaathi`  
**Recommendation:** **PARTIALLY READY** — the implemented core is tested, but
Docker acceptance, real-device voice, final publication and the YouTube video
remain submission gates. No winning outcome or clinical benefit is guaranteed.

## A. Project audit

The existing FastAPI + vanilla JavaScript + SQLite architecture was retained.
See [initial audit](initial-audit.md) for the pre-upgrade inventory.

### Already working

- Keyless main screen, fictional demo, same-origin API and SQLite check-ins.
- Multilingual source-bound read-back, narrow timing teach-back and medical boundaries.
- Image preview, editable OCR suggestions, explicit source comparison and missing-field handling.
- Browser speech input/output paths, text fallback and best-effort active-tab alerts.
- Docker/Compose definition, non-root app user and a named data volume.

### Broken or incomplete at the start

- No reminder editing or daily completion/undo; no caregiver summary.
- No visible three-level understanding result or clear journey progression.
- Language switching did not re-explain a confirmed prescription; preference reset on reload.
- Invalid replacement uploads could leave the old conversation/state inconsistent.
- Permission failures were generic; the microphone was far from the conversation.
- Validation errors could echo rejected medical input; no bounded OCR concurrency.
- Older API tests omitted required confirmation and could print failures with exit code zero.
- Windows scratch scripts used a personal absolute path, could stop an unrelated
  process, and could clean up the wrong reminder.
- Runtime image dependency scan reported vulnerabilities in the previous Pillow range.
- No pitch PDF, comprehensive isolated tests or full upload-to-reminder browser test.

### Still deliberately limited

Single-medicine printed labeled OCR, controlled instruction vocabulary, timing-only
grading, no background push, no login/isolation, no real family sync, no clinical
validation or production-ready public healthcare deployment.

## B. Implementation summary

| Important files | Changes |
| --- | --- |
| `app.py` | Backward-compatible completion-date migration; validated PATCH reminder API; source confirmation retained; redacted validation errors including unknown field names; actionable database failure; JSON/image limits; bounded OCR concurrency; same-origin mutation checks; no-store, CSP/no-sniff/referrer headers; preview-host support; malformed optional-provider URL handling. |
| `engine.py` | Three understanding outcomes while retaining legacy verdicts; partial timing match distinction; closed-glossary Hindi/Roman dose aliases, including the Hindi sample; existing abstention and medical boundaries preserved. |
| `web/app.js` | Reminder edit/complete/undo/delete UI; date-local completion semantics; notification deduplication; language preference and re-explanation; journey/understanding state; screen-local caregiver help; session reset; invalid-upload state preservation; microphone error reasons; contextual microphone; localized provenance/status. |
| `web/index.html` | Journey indicator, accessible understanding panel, caregiver section, second contextual mic, fictional English/Hindi sample downloads. |
| `web/copy.js` | English/Hindi/Hinglish text for all new controls, understanding states, error guidance, help/privacy/provenance. |
| `web/style.css` | Responsive progression, understandable result styling, touch controls, caregiver/reminder layouts and local Devanagari font. Existing accessible layout retained. |
| `web/fonts/*` | Noto Sans Devanagari with its OFL redistribution license, avoiding runtime font CDN dependency. |
| `web/sample-prescription*.png` | Small fictional printed English/Hindi samples, actually exercised with native OCR. Not representative of handwriting or all prescriptions. |
| `requirements.txt`, `constraints.txt`, `Dockerfile` | Tested direct and transitive runtime versions pinned; Docker copies the constraint file; Pillow upgraded to 13.0.0 after vulnerability scan. |
| `requirements-dev.txt` | Reproducible test/audit/pitch tool versions, separate from runtime. |
| `docker-compose.yml`, `.env.example` | Optional deployment-host configuration; no required secrets. Existing local-only port and volume retained. |
| `.dockerignore`, `.gitignore` | Keep downloaded browsers, native-build sources, caches, QA artifacts and dev tooling out of Git/container build context. |
| `tests/test_backend.py` | Isolated API/engine/parser/provider-boundary/validation/migration tests; real native English/Hindi OCR cases when available. |
| `tests/smoke.py`, `tests/full_api_test.py` | Fixed confirmation/exit behavior; strict OCR mode now requires complete sample extraction; host regression checks. |
| `tests/browser.py`, `tests/browser_support.py`, `tests/journey.py` | Real API journeys, manual/voice-unavailable fallback, correction and confirmation, language, reminder management, failure handling, layout checks; explicitly labeled speech/OCR/notification adapter simulations. |
| `tests/accessibility.py` | Optional reproducible axe-core checks for welcome, review and confirmed states. |
| `tests/docker_acceptance.py` | Cross-platform clean-start/strict-OCR/persistence acceptance; cleans up only its exact reminder, never a user's other reminder. |
| `scratch/*.ps1` | Portable wrappers; no hard-coded personal path or forced process termination. Windows execution not verified here. |
| `README.md` | Rewritten setup, architecture, API, tests, Windows equivalents, honest keyless/voice/OCR/privacy limits. Removed malformed appended UTF-16 text. |
| `tools/build_pitch.py`, `docs/pitch-content.json`, `docs/pitch-deck.pdf` | Reproducible, text-readable 14-slide pitch with assumptions explicitly labeled and no fabricated traction. |
| `docs/demo-recording-plan.md` | Real 0:00–3:00 recording plan and preflight; no fake screens/voice claims. |

## C. Feature verification matrix

**PASS** means the stated scope was executed, not that the feature is clinically
validated. **PARTIAL** means limitations remain. **NOT VERIFIED** means no claim
of successful execution is made. Simulations are never physical voice proof.

| Feature / expected behavior | Status | Test performed / evidence | Remaining issue |
| --- | --- | --- | --- |
| Startup: main screen loads | PASS | Running Uvicorn, TestClient, live smoke and browser load. | Docker startup separate below. |
| Image upload/preview | PASS | Real browser upload of the English PNG; real API extraction. | Common image normalization tested; broad camera/device matrix not tested. |
| Native OCR: printed English | PASS | Native Tesseract 5.5.0 sample test + strict smoke + browser `REQUIRE_OCR=1`. | Limited to printed labeled sample, not handwriting. |
| Native OCR: printed Hindi | PASS | Native sample test and real HTTP upload → explanation → teach-back. | One controlled sample; not a Hindi accuracy benchmark. |
| Complex/unreadable/multiple-medicine OCR | PARTIAL | Parser tests, blank/unclear/duplicate/missing labels; no invented fields. | Falls back to manual entry; general extraction not implemented. |
| OCR correction | PASS | Browser Edit and correction back to the sample source. | Human comparison remains necessary. |
| Source confirmation | PASS | Required comparison checkbox; editing invalidates prior comparison; API rejects unconfirmed payloads. | Client/user attestation, not clinical verification. |
| Simple explanation | PASS | Confirmed input, missing fields, unknown literal wording, no invented named meals. | Not arbitrary medical-language translation. |
| English / Hindi / Hinglish | PASS | Live APIs, browser language selection/re-explanation, Hindi OCR round trip. | No native-speaker usability/translation review. |
| Physical voice input | NOT VERIFIED | Speech adapter events and hi-IN locale wiring passed simulations; denial/network errors tested. | Must recognize actual speech in target browser/device. |
| Audible voice output | NOT VERIFIED | Simulated TTS call/locale wiring passed; unavailable audio fallback tested. | Must listen to actual Hindi/English voices on target OS. |
| Teach-back | PASS | Correct, partial, incorrect, unclear, yes/no, negation, extra-dose wording, abstention and retry tests. | Timing only, controlled vocabulary; not full clinical understanding. |
| Reminder create/view | PASS | Real API and browser create/list/reload. | Shared instance; not per-user. |
| Reminder edit/delete | PASS | Real PATCH/delete browser/API checks; invalid input and failed PATCH. | No multi-user ownership or concurrent-edit conflict resolution. |
| Complete today/undo | PASS | API date validation, browser completion/undo, time edit clears completion. | Check-in marker, not adherence or medicine-taking evidence. |
| Notifications | PARTIAL | Simulated active-page notification and deduplication passed; limitation text visible. | Actual OS delivery and background delivery not verified; background push not implemented. |
| Caregiver help/summary | PASS | Understanding/attempt count/help request displayed in real journey. | Screen-local only; nothing sent to family. |
| Invalid/empty/API-failure handling | PASS | Invalid JSON, fields, upload type/size/pixels, OCR missing/timeout/busy, provider timeout/malformed output, DB failure, failed conversation/update. | Production load/chaos testing not done. |
| Mobile/tablet/desktop | PASS | Browser no-horizontal-overflow at 320, 390, 768 and 1440px; screenshots inspected. | Physical older phones and OS text scaling not tested. |
| Automated accessibility | PASS | Axe WCAG 2 A/AA and 2.1 AA tags: zero detected violations on welcome, review and confirmed states. | Not WCAG certification; real screen readers and elderly users not tested. |
| SQLite migration/persistence | PASS | Old schema survives migration and repeated app lifecycles; browser reload persistence. | Container-volume persistence still unverified. |
| Docker Compose runtime | NOT VERIFIED | Both requested Docker commands attempted; executable absent. YAML structure reviewed only. | Run acceptance on Docker Desktop/Engine. |
| Clean keyless startup | PASS | No `.env`; LLM variables unset; actual main screen/status and all keyless live API checks. | First install/build still needs internet. |
| Optional live cloud model | NOT VERIFIED | Mocked output validation, scope and timeout/fallback tests pass. | No live credential/provider call was made; core is explicitly rule-based. |
| Pitch PDF | PASS | 14 pages generated; text extracted from every page; layout bounds asserted; sample pages rendered/inspected. | Entrant should review final wording before submission. |

## D. Hackathon compliance

| Requirement | Status | Actual readiness |
| --- | --- | --- |
| Public GitHub repository | PARTIAL | `gh repo view --json isPrivate,url` returned public for `ayushpandey3357/SwasthaSaathi`. New working-tree changes have **not** been committed/pushed by this session. |
| Approximately 300+ original hackathon lines | PARTIAL | Over 1,900 application-source lines, excluding historical generator/tests/docs. Originality and timing must be attested by entrant; line count does not prove them. |
| No committed secrets / public-sharing hygiene | PASS within scan scope | Heuristic credential-pattern scan of tracked/new text files and Git history found no matches. `.env` ignored and absent; example has no credential. This is not a guarantee against every secret format. |
| Compose file + visible app port | PASS, configuration only | Service, Dockerfile, port 8000, volume and health check present. Runtime remains unverified. |
| `docker compose up --build` works | NOT VERIFIED | `docker: command not found`; must run independently before submission. |
| Starts without keys / `.env.example` | PASS locally | Clean keyless startup and live tests passed; optional provider safely labeled. |
| Source + accurate README | PASS for documented scope | Current code and docs present; Windows/Docker commands explicitly identified as not executed here. |
| YouTube demo ≤3 minutes | PARTIAL | Timed recording plan ready; actual real-voice video not recorded or uploaded. |
| Pitch PDF covers problem/users/dependencies/launch | PASS | `docs/pitch-deck.pdf`; also covers safety, architecture, costs/fallbacks, differentiation, future scope and impact. Potential reach is labeled planning assumptions, not traction. |
| Optional live link | NOT VERIFIED | Development preview running, not a tested durable public deployment; no hosting bonus claimed. |
| Final portal submission | NOT VERIFIED | No entry submitted by this coding session. Confirm the portal status/deadline directly; earlier supplied text had conflicting open/closed notices. |

## E. Actual test results and environment

Environment: Linux, Python 3.11.2, FastAPI 0.165.0, Pydantic 2.14.4,
Uvicorn 0.55.0, Pillow 13.0.0. A headless Chromium binary and its libraries
were provisioned in ignored `.cache` tooling. Native Tesseract 5.5.0 and
Leptonica 1.85.0 were built from upstream source to execute actual OCR; English
and Hindi trained data were loaded. This was **not** the Docker image.

Final tests used these environment overrides for locally provisioned tooling:

```sh
export PATH="$PWD/.cache/native/bin:$PATH"
export TESSDATA_PREFIX="$PWD/.cache/native/share/tessdata"
export LD_LIBRARY_PATH="$PWD/.cache/native/lib:$PWD/.cache/native/lib64:$PWD/.cache/qa/lib/lib"
export CHROMIUM_PATH=/tmp/chromium
export REQUIRE_OCR=1
```

These paths describe this session's verification environment, not a normal
installation requirement. Caches/binaries are intentionally not committed.
On your machine install native Tesseract normally or use Docker; install the
Playwright browser with `python -m playwright install chromium`.

| Executed command / check | Actual result |
| --- | --- |
| `.venv/bin/python -m pytest tests/test_backend.py -q` | **87 passed**, including native English/Hindi OCR in final rerun. |
| `REQUIRE_OCR=1 .venv/bin/python tests/smoke.py` | PASS; complete labeled sample recovered; no OCR skip allowed. |
| `.venv/bin/python tests/full_api_test.py` | **38/38 passed**. |
| `.venv/bin/python tests/browser.py` | PASS: language/demo/edit/error/text fallback/teach-back/reminder reload/delete. |
| `REQUIRE_OCR=1 .venv/bin/python tests/journey.py` | PASS: actual OCR/API core flow; three-level teaching, caregiver, CRUD/completion/failure/layout. Separately labeled adapter simulations also pass. |
| `.venv/bin/python tests/accessibility.py` | PASS: zero detected axe violations in the three audited states. Axe installed with `npm install --prefix .cache/qa --no-audit --no-fund axe-core`. |
| `.venv/bin/python -m pip_audit -r requirements.txt --progress-spinner off` | No known vulnerabilities reported after upgrade. Earlier scan flagged the prior Pillow dependency. This is point-in-time dependency metadata, not proof of complete security. |
| `.venv/bin/python -m pip check` | No broken requirements found. |
| `.venv/bin/python -m compileall -q app.py engine.py tests tools` | PASS. |
| `node --input-type=module --check < web/app.js` and same for `web/copy.js` | PASS. |
| `.venv/bin/python tools/build_pitch.py` | PASS; 14-slide PDF generated. |
| `pypdf.PdfReader` text extraction and PDF rendering spot checks | PASS; all 14 pages have readable text. |
| Clean TestClient startup with `.env` absent and LLM env vars removed | PASS; `/` 200 and `ai_configured: false`. |
| Real Hindi sample HTTP round trip | PASS; candidates → confirmed Hindi explanation → understood timing answer. |
| Compose YAML parsing / port review | PASS structurally; not Compose runtime proof. |
| `docker compose config` | Could not run: Docker executable missing. |
| `docker compose up --build` | Could not run: Docker executable missing. |
| `.venv/bin/python tests/docker_acceptance.py` | Stops with explicit NOT VERIFIED: Docker executable missing. |
| `git diff --check` | PASS. |

The test run reports a Starlette/httpx test-client deprecation warning and an
intentional oversized-image warning from the rejection test. Neither is hidden
or claimed to be a functional failure. Live provider calls, real audio, actual
OS notifications, Windows, Docker, production hosting and load testing were
not performed.

### Failures found and retested

- Old browser delete selector became ambiguous after adding three reminder
  controls; updated it to the explicit delete action, then passed the journey.
- Sandbox Chromium initially lacked shared libraries; provisioned test-only
  libraries. Single-process mode failed across browser contexts; removed that
  test-launcher flag and reran successfully.
- Language reset after reload surfaced during notification testing; implemented
  optional language-only persistence and reran successfully.
- Native OCR was initially unavailable; built native tooling and replaced the
  skipped extraction checks with real passing English/Hindi checks.
- Strict OCR smoke was strengthened to require all sample fields, not merely
  a successful HTTP response or availability of the binary.
- A notification-adapter simulation initially raced the asynchronous reminder
  load and depended on the current minute. Fixed the test clock and awaited the
  loaded row/notification; reran the expanded journey twice successfully.

## F. Final run instructions

### Windows PowerShell (provided equivalents; Windows execution NOT VERIFIED)

From a checkout that includes these changes:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_API_KEY = ""
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open `http://localhost:8000`. For local OCR, install native Tesseract with `eng`
and `hin` and ensure its executable is on PATH. Without it, use the honestly
labeled manual/demo fallback or Docker.

### Docker Compose (runtime NOT VERIFIED in this workspace)

```powershell
$env:LLM_API_KEY = ""
docker compose config
docker compose up --build
```

Open `http://localhost:8000`. In a second terminal with Python installed:

```powershell
python tests\docker_acceptance.py
```

That test recreates the app container without deleting the volume. The normal
Compose path needs no `.env` or keys. See README for development tests and API.

## G. Submission readiness

- **Public repository:** public verified; final code publication still pending.
- **300+ lines:** comfortably present; authorship/date must be confirmed by entrant.
- **Docker Compose:** configured, not runtime verified; mandatory outstanding gate.
- **Keyless demo:** actual locally tested core flow including native OCR passes.
- **YouTube demo:** recording plan ready; actual ≤3-minute real-voice upload pending.
- **Pitch deck:** actual text-readable PDF ready at `docs/pitch-deck.pdf`.
- **Optional deployment:** not done; development preview is not durable hosting.

## H. Strict judging simulation

These are internal engineering estimates, not organizer scores or predictions.

| Category | /10 | Reason |
| --- | --- | --- |
| Problem relevance | 9 | Clear communication problem and well-defined Indian-language audience. |
| Originality | 7 | Focused teach-back differentiates from a generic chatbot, but teach-back itself is established. |
| Practical usefulness | 7 | A real core flow works on printed samples; no field-user evidence yet. |
| Technical implementation | 7 | Small understandable architecture, actual OCR, validation, tests and persistence; no container proof. |
| AI integration | 4 | Real OCR/voice technology, but understanding/explanation remain narrow rules; optional LLM is intentionally superficial. |
| User experience | 8 | Clear steps, language-aware flow, corrections, failure recovery and contextual mic; real older-user testing absent. |
| Accessibility | 7 | Large controls, Hindi font, semantics and zero automated findings; physical assistive-tech testing absent. |
| Reliability | 7 | Automated API/browser/OCR coverage is materially improved; actual voice and Docker gates remain. |
| Demonstration quality | 7 | Reproducible samples, real app and recording plan; final video not recorded. |
| Scalability | 4 | Single-instance SQLite/shared reminders and browser speech dependencies; not a multi-user service. |
| Safety / responsible AI | 8 | Source constraints, abstention, privacy minimization and explicit boundaries; not professionally validated. |
| Submission compliance | 6 | PDF/keyless/source work ready locally; Docker proof, publication and video still pending. |

### Five biggest weaknesses and realistic mitigation

1. **Unverified real-device voice and Docker.** Added real browser/API/native OCR
   tests, permission recovery and a Docker acceptance script. Still require an
   independent machine/device run before submitting.
2. **Narrow OCR and timing coverage.** Added actual English/Hindi samples, closed
   Hindi aliases and strict missing/unclear handling. Handwriting/free-form
   prescriptions remain manual; expanding inference now would increase risk.
3. **Limited semantic AI capability.** Kept an honest controlled engine rather
   than pretend it is an LLM. Explain this trade-off in the deck. Broader language
   understanding needs an evaluated, clinically reviewed approach later.
4. **No target-user evidence.** Added an explicit small-pilot plan and measurement
   approach, not invented validation. A short consent-based usability session
   with an older adult/caregiver is the next practical improvement.
5. **Delivery is not complete.** Prepared the PDF and timed demo; entrant still
   needs to publish the tested revision, record/upload the actual voice video,
   verify signed-out links and submit once through the portal.

## I. Final recommendation and handoff

**PARTIALLY READY.** The core source-to-explanation-to-teach-back journey is now
meaningfully implemented and tested, rather than just displayed in screenshots.
Do not call the entry submission-ready until these gates pass:

1. Independent clean-checkout `python tests/docker_acceptance.py` succeeds.
2. Actual microphone recognition and audible Hindi playback work on the recording device.
3. The tested revision and PDF are published where judges will access them.
4. The real ≤3-minute public/unlisted YouTube demo is uploaded and checked signed out.
5. The final portal submission is accepted within its actual deadline.

Optional public hosting is not a prerequisite and should not displace those
mandatory steps. Do not publicly launch this as a real patient service without
identity/isolation, privacy, clinical-safety and operational work.
