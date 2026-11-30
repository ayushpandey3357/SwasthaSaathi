# Current QA recheck — 30 November 2026

**Verdict: PARTIALLY READY for a prototype demonstration, not production healthcare use.**
Existing repository and architecture retained. Findings were delivered before implementation in [qa-findings.md](qa-findings.md). This report supersedes the previous timing-only [final report](final-report.md). Changes are saved on `arena/3e1b752d-swasthasaathi`, not committed or pushed. The public base repository is not proof that this tested revision is published.

## A. Findings and disposition

| Finding | Disposition and actual scope |
|---|---|
| Timing alone could earn “understood” | FIXED: amount, frequency, timing and duration are compared separately; every recorded point must match for understood. Timing alone is partial. |
| Broad instruction-comprehension impression | FIXED disclosure: limited deterministic grammar, not an LLM or clinical assessment. Unsupported, incomplete, inconsistent or uncertain input abstains. Unknown text is not silently ignored. |
| No explicit retry lifecycle | FIXED: retry restores the confirmed explanation, clears current coverage/miss streak and preserves total session answer count. |
| Help selection absent from caregiver summary | FIXED: local confirmation and summary assistance state; unchecking updates both; nothing is sent to anyone. |
| Configuration looked permanently keyless while fetching | FIXED: loading/configured/keyless/error, validated response shape, 8.5-second timeout, retry and recovery. Configured means key presence, NOT cloud reachability. |
| An errored recognition session could contain final fragments | FIXED: discard final fragments after recognition errors, do not grade them. |
| Stop-listening could overwrite synchronous end recovery | FIXED: enter transcribing before stopping recognition. Tested synchronous end callback and watchdog. |
| Speech/notification platform assumptions | HARDENED: guard unavailable/throwing voice enumeration and missing Notification constructor/requestPermission. Device behavior still requires a real device. |
| “Demo” mistaken for OCR | CLARIFIED/tested: prefilled fictional demo bypasses OCR; separate English/Hindi sample uploads actually invoke native OCR. |
| Session reset scope ambiguous | VERIFIED: resets confirmed details, transcript, attempts, assistance and coverage; deliberately retains saved check-ins. UI says so. |
| Docker and current evidence gaps | OPEN: Docker is absent. Old documents/pitch updated; no fake container, device, cloud, video or deployment claims. |

## B. Files changed

Principal current recheck changes:
- `teachback.py` (new): normalized, closed multilingual grammar and source comparison; per-field coverage and uncertainty/conflict abstention.
- `engine.py`: all-four-point prompt, deterministic feedback and retry; exact allowlisted FAQ handling retained.
- `app.py`: comparison scope/method metadata in explain; server-side configuration and model safeguards retained.
- `Dockerfile`: includes new runtime module; dependency constraints retained.
- `web/app.js`, `web/index.html`, `web/copy.js`, `web/style.css`: configuration lifecycle/retry, coverage/retry UI, local caregiver summary, multilingual copy and speech guards.
- `tests/test_teachback.py` (new), `tests/recheck.py` (new), `tests/test_backend.py`, `tests/browser.py`, `tests/journey.py`, `tests/accessibility.py`, `tests/smoke.py`, `tests/full_api_test.py`: new contract, adversarial comparisons and browser state/error coverage.
- `README.md`, `docs/qa-findings.md`, this report, `docs/submission-readiness.md`, `docs/final-report.md` historical notice, `docs/demo-recording-plan.md`, `docs/pitch-content.json`, regenerated `docs/pitch-deck.pdf`, `scratch/run_tests.ps1`.

The working tree also contains retained changes from earlier QA work (OCR validation, source confirmation, privacy, reminder migration and accessibility). See `git status --short` / `git diff --stat` for the full cumulative set; it was not overwritten with a new project.

## C. Implementation and safety boundaries

Explanation uses only user-confirmed fields, with missing values visibly marked not recorded. Confirmation acknowledges comparison with a source; it does not medically verify that source. No diagnosis, prescribing, dose change, stopping advice or new schedule is generated.

The automatic comparison covers supported explicit units/amounts, numeric duration in days, a small frequency vocabulary and exact supported meal timing. All four fields matched → **Understood**. Some matched with missing points and no detected conflict → **Partially understood**. Conflict, unrecognized wording, negation, questions, uncertainty or unsupported source → **Needs clarification** or automatic checking unavailable. Each field is shown. Retry uses the same confirmed source, not an invented simplified regimen. “After meals” is never expanded to named meals. Describing two meal times does not silently infer an omitted frequency.

This is NOT general semantic understanding: correct paraphrases outside the grammar can be rejected. A matched answer is not evidence of safe medicine use, adherence or health literacy. Optional cloud output can only choose an allowlisted introduction style for the unchanged fictional demo, with fixed server-side prompt and no patient data; malformed responses fall back to rules. No live cloud call was made in this audit. Keyless rules are clearly labelled.

## D. Test matrix — actual post-change results

| Area | Result | What was actually exercised |
|---|---|---|
| Backend / comparison | PASS, **140 tests** | API validation, OCR parser/limits, DB migration/CRUD, FAQ/safety, source omissions/changes/inconsistency, full EN/HI/Hinglish, partial fields, wrong fields, negation, unknown additions, retry. Two non-failing warnings: Starlette test-client deprecation and deliberate oversized image warning. |
| Live API | PASS, **38/38** | Native running FastAPI, keyless status, languages, invalid requests, reminders, OCR validation and source boundaries. |
| OCR native | PASS for controlled samples | Tesseract 5.5 English+Hindi through real upload UI/API; JPEG/PNG/WebP, blank, invalid bytes/type, oversized/decompression limit, correction/confirmation; injected service failure/manual fallback. Not handwriting or arbitrary prescriptions. |
| Browser text fallback | PASS | No speech APIs required to complete journey. |
| Existing broad journey | PASS | Real API workflow, reminder create/edit/complete/undo/delete/reload, language switch, failure routes, literal rendering, mobile layout; simulated granted notifications/duplicate prevention. |
| New real-API EN/HI/Hinglish journeys | PASS | Demo→edit/correct→confirm→FAQ→partial→conflict→retry→all four matched→check-in→assistance summary toggle→clear; saved check-ins persist then test cleanup deletes them. |
| Configuration lifecycle | PASS (configured/error responses simulated) | Loading, actual keyless, configured flag, malformed JSON shape, 503, real 8.5-second AbortController timeout, retry recovery and continued demo access. No provider-health claim. |
| Speech adapter matrix | PASS, SIMULATED | All three UI languages; en-IN / hi-IN wiring, final transcript, empty, permission denial, audio capture/network/no-speech errors, failed final fragment not graded, stop, watchdog, TTS/stop callbacks. |
| Physical voice/audio | NOT VERIFIED | No physical microphone/audio device or real browser recognition service in automated sandbox. Hindi pronunciation, accent recognition and real latency remain device tests. |
| Notifications | PASS, SIMULATED / OS NOT VERIFIED | Granted, denied, unsupported, due alert and deduplication adapters. Actual OS display/background reliability not proven. No service worker or background push. |
| Accessibility | PASS automated / PARTIAL overall | Axe: **0 detected violations on five states** (welcome/review/confirmed/understood/assistance). Measured visible buttons ≥44px tall. Visual desktop/Hindi mobile screenshots inspected; 320px/tablet/desktop overflow checks pass. Not equivalent to screen-reader or elderly-user testing. |
| Dependencies/static checks | PASS | Runtime pip-audit no known vulnerabilities at audit time; pip check, Python compile, JS module syntax, git diff whitespace. |
| Pitch | PASS artifact check | Regenerated 14-slide PDF, extractable text on every slide, updated four-field scope; no clinical statistics fabricated. |
| Secrets | PASS heuristic, not a guarantee | Tracked/untracked text and all locally available Git-history revisions scanned for common key/private-key formats; no matches; `.env` absent; `.env.example` present. |
| Docker / Windows | NOT VERIFIED | No `docker` or PowerShell runtime in sandbox. Native app success is not Docker acceptance. |

## E. Commands actually executed

Native OCR and Chromium require sandbox-local paths; these are not requirements on the user's machine:

```bash
export PATH="$PWD/.cache/native/bin:$PATH"
export LD_LIBRARY_PATH="$PWD/.cache/native/lib:$PWD/.cache/native/lib64:$PWD/.cache/qa/lib/lib"
export TESSDATA_PREFIX="$PWD/.cache/native/share/tessdata"
export CHROMIUM_PATH=/tmp/chromium REQUIRE_OCR=1
.venv/bin/python -m pytest tests/test_backend.py tests/test_teachback.py -q
.venv/bin/python tests/smoke.py
.venv/bin/python tests/full_api_test.py
.venv/bin/python tests/browser.py
.venv/bin/python tests/journey.py
.venv/bin/python tests/recheck.py
.venv/bin/python tests/accessibility.py
.venv/bin/python tools/build_pitch.py
.venv/bin/python -m pip_audit -r requirements.txt --progress-spinner off --timeout 10
.venv/bin/python -m pip check
.venv/bin/python -m compileall -q app.py engine.py teachback.py tests tools
node --input-type=module --check < web/app.js
node --input-type=module --check < web/copy.js
git diff --check
gh repo view --json isPrivate,url
.venv/bin/python tests/docker_acceptance.py
```

Local native server was restarted with empty `LLM_API_KEY`, native OCR environment and `uvicorn app:app --host 0.0.0.0 --port 8000 --no-access-log`. Repository API response: public, `https://github.com/ayushpandey3357/SwasthaSaathi`. PDF and heuristic credential checks were Python one-off checks; application files contain 2,165 lines (not independent proof of authorship).

## F. Docker result

`docker compose config` and `docker compose up --build` both failed before any container could start: `/bin/bash: docker: command not found` (exit 127). The purpose-built `tests/docker_acceptance.py` then exited 1 with **“NOT VERIFIED: Docker executable not found. Install/start Docker Desktop (Compose v2).”**

Dockerfile/Compose were inspected and new module included, but image build, container OCR/health, persistence and container UI are **NOT VERIFIED**. Run the strict acceptance script below on Docker Desktop; do not substitute a YAML parse or native test result.

## G. Remaining issues and risks

1. Physical microphone, Hindi/English/Hinglish recognition, installed TTS voices and audible output need testing on the demo device. Simulations prove control flow only.
2. Automatic comparison is deliberately narrow; multilingual paraphrase coverage is limited. No live model reasoning/clinical understanding claim is warranted.
3. OCR is suitable for the controlled labelled printed examples, not arbitrary prescriptions, handwriting or multiple medicines.
4. Reminders are user-chosen check-ins, not prescribed schedules or medicine-taken records. Alerts require the active page and OS/browser support; use a reliable separate alarm when needed.
5. Shared unauthenticated SQLite reminder store: single-user prototype, no patient isolation. Do not host publicly for patient use or claim compliance.
6. No real elderly-user, screen-reader, color-vision/device matrix or clinical usability validation was performed.
7. Docker/Windows unverified; no video recorded/uploaded; no deployment made. Tested changes remain unpublished. No credentials were requested or stored.

## H. Round 2 / Scalar-style checklist

- [x] Existing focused repository retained, one practical journey, no template replacement.
- [x] Public base repository confirmed; substantive code exceeds 300 lines (independent originality determination still belongs to judges).
- [x] Functional keyless mode, honest provenance, server-side optional secrets, `.env.example`, README and demo samples.
- [x] Source review/confirmation, four-field typed/adapter speech comparison, simpler retry and meaningful local assistance.
- [x] Reminder lifecycle, error handling and accessibility automation.
- [x] Current text-readable pitch PDF and maximum-three-minute recording plan.
- [ ] Publish this tested revision after owner authorization (no commit/push made).
- [ ] Run actual Docker acceptance and Windows commands; resolve any failure.
- [ ] Test real voice/TTS/OS alerts on recording device.
- [ ] Record/upload a real ≤3-minute public/unlisted video and verify submitted URL.
- [ ] Confirm actual current competition rules/form and submission fields with organizer. No official live rule page was fetched in this pass.

## I. Strict judging assessment (subjective, not an official score)

| Criterion | Score / 10 | Rationale |
|---|---:|---|
| Problem clarity | 8 | Focused source-comprehension problem; no invented adoption claims. |
| Working prototype | 7 | Native core and failure flows pass; container/device acceptance still missing. |
| Safety and honesty | 8 | Conservative abstention, source confirmation and provenance; not clinically validated. |
| Accessibility | 7 | Large controls, languages, text fallback and axe results; no user study. |
| AI depth | 4 | Real OCR, narrow deterministic comparison; optional LLM is merely intro selection, not understanding. |
| Differentiation | 6 | Four-point teach-back adds value, but limited grammar and controlled OCR constrain generality. |
| Submission readiness | 5 | PDF/plan present; tested revision publication, Docker evidence and video outstanding. |

Do not pitch this as a production AI clinician or broadly reasoning medication assistant. Stronger pitch: a transparent multilingual, source-bound prescription-read-back prototype that reveals missing or conflicting instruction points and gracefully hands off uncertainty.

## J. Exact Windows PowerShell commands (provided, NOT executed here)

Run in the **existing checkout containing these changes**, with Python 3.11+, Docker Desktop running Linux containers, Git and current Chrome installed. No branch switch or publication is required.

```powershell
Set-Location C:\path\to\SwasthaSaathi
$ErrorActionPreference = 'Stop'
git status --short
py -3.11 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
$Python = Join-Path $PWD '.venv\Scripts\python.exe'
& $Python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'dependencies failed' }
& $Python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw 'browser install failed' }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Leave LLM_API_KEY empty for keyless mode; never put a real key in source/chat.
docker compose version
if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop / install Compose v2' }
docker compose config
if ($LASTEXITCODE -ne 0) { throw 'Compose config failed' }
& $Python tests\docker_acceptance.py
if ($LASTEXITCODE -ne 0) { throw 'Docker acceptance failed; inspect its output' }
# Acceptance uses this Compose project, recreates the container without -v,
# preserves existing reminders, deletes its test reminder, and leaves the app running.
docker compose up --build -d
if ($LASTEXITCODE -ne 0) { throw 'Compose startup failed' }
docker compose ps
Invoke-RestMethod http://localhost:8000/healthz
Start-Process http://localhost:8000
$env:BASE_URL = 'http://localhost:8000'
$env:REQUIRE_OCR = '1'  # Browser/API tests require OCR in the Docker service.
& $Python -m pytest tests\test_backend.py tests\test_teachback.py -q
if ($LASTEXITCODE -ne 0) { throw 'Backend failed' }
& $Python tests\smoke.py
if ($LASTEXITCODE -ne 0) { throw 'Smoke failed' }
& $Python tests\full_api_test.py
if ($LASTEXITCODE -ne 0) { throw 'API failed' }
& $Python tests\browser.py
if ($LASTEXITCODE -ne 0) { throw 'Text journey failed' }
& $Python tests\journey.py
if ($LASTEXITCODE -ne 0) { throw 'Broad journey failed' }
& $Python tests\recheck.py
if ($LASTEXITCODE -ne 0) { throw 'QA recheck failed' }
& $Python -m pip_audit -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency audit failed' }
& $Python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency consistency failed' }
# Optional axe check requires Node/npm:
npm install --prefix .cache/qa --no-save --package-lock=false axe-core@4.10.3
if ($LASTEXITCODE -ne 0) { throw 'axe install failed' }
& $Python tests\accessibility.py
if ($LASTEXITCODE -ne 0) { throw 'Accessibility failed' }
Start-Process docs\pitch-deck.pdf
# After real-device testing/recording:
docker compose down  # Preserves the reminder volume. Do not add -v for real data.
```

Host-only pytest native OCR cases may skip without host Tesseract; strict Docker acceptance and REQUIRE_OCR live-browser/smoke checks must pass against container OCR. In real Chrome, test mic permission grant/deny, English/Hindi/Hinglish, audible Read aloud/Stop, empty transcript, text fallback, actual notification permission and active-page delivery. Do not count automated adapters as this device sign-off.
