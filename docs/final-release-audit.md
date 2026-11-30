# Final release readiness audit — Swastha Saathi

**Date:** 30 November 2026 (UTC)  
**Branch:** `arena/3e1b752d-swasthasaathi`  
**Base / current HEAD:** `9164364d1d2bb7040a071b7bc2c51f033e7375ef`  
**Final verdict: PARTIALLY READY** — native, keyless prototype workflow is verified; release publication and real-device/container workflow sign-offs remain.

This report records checks executed again for this final audit, not merely results inherited from an earlier report. The checkout contains pre-existing, unpublished implementation changes; those were preserved. No application redesign, paid service, new runtime dependency, commit, push or PR was introduced during this audit.

## 1. Executive summary

The native FastAPI application serves and renders the main screen. The English, Hindi and Hinglish journeys, real controlled-sample English/Hindi OCR, review/correction/confirmation, source-bound explanation, conservative four-field Teach-Back, reminders, local caregiver assistance and session clearing passed automated checks. A fresh keyless startup also succeeded. The core is not dependent on an LLM key.

The latest full test run contains **143 passing pytest tests**: the existing 140 backend/comparison tests plus three release-artifact regression checks. Live API checks passed **38/38**. Browser tests and five axe states passed. This is not proof of real speech recognition accuracy, audible TTS, actual OS notification delivery, handwriting OCR or clinical safety certification.

No new application release-blocking defect was discovered in the exercised scope. The README lacked a dedicated troubleshooting section; that documentation gap was corrected and regression-tested. During an additional real headless-browser attempt, TTS displayed its handled “Could not play audio” message. Audible output did **not** pass; the text interface remained usable. No fabricated audio success or broad OCR capability is claimed.

### Windows evidence supplied by the developer

The developer reports successful `docker compose config`, `docker compose up --build`, image build, container start and HTTP 200 from `/healthz`, English/Hindi Tesseract dependencies in the Docker configuration, and empty-key startup on Windows. These reports narrow the outstanding work, but were not independently observed by this agent. **Windows container frontend rendering and the complete container workflow were not reported as verified and are not inferred from health.**

This sandbox has no Docker or PowerShell executable. Native browser/API execution here does not certify the Windows Docker UI or volume behavior.

## 2. Status definitions

- **PASS** — the specifically scoped check was actually executed successfully. Documentation/file checks certify their artifacts only, not the feature they describe.
- **FAIL** — the specifically scoped check was executed and did not satisfy the requirement.
- **NOT VERIFIED** — the capability could not be exercised or evidence was insufficient.
- **NOT APPLICABLE** — genuinely outside this release's requirements.

## 3. Requirements compliance

| Requirement / check | Status | Evidence and boundary |
| --- | --- | --- |
| Required runtime files present and packaging consistent | PASS | Executed release-artifact test reads actual files, parses Compose YAML and checks Docker COPY entries, keyless default, data path, port, named volume, OCR packages and non-root user. Not a container build. |
| README overview, features, stack, prerequisites | PASS | Read current README; it describes the focused prototype, dependencies, supported OCR layout, voice limits and safety scope. |
| README exact Docker/local/environment/keyless instructions | PASS | Actual command blocks and configuration table inspected; release test checks key setup guidance. Windows commands are documented, not executed here. |
| README troubleshooting | PASS | Added startup, blank-screen, OCR/upload, speech, configuration, Teach-Back, notifications and session/volume guidance; regression test checks required guidance and all local README links. |
| Public base GitHub repository | PASS | `gh repo view ayushpandey3357/SwasthaSaathi --json nameWithOwner,isPrivate,url,defaultBranchRef` returned `isPrivate:false`, default `main`, public URL below. |
| Publication of the tested revision and assets | FAIL | `git status --short` shows modified/untracked runtime, tests and docs; `git ls-remote origin refs/heads/arena/3e1b752d-swasthasaathi refs/heads/main` returned only main at the base commit. The audited working tree is not the published revision. No publication authorized/performed. |
| ≥300 project-owned application code lines | PASS | Counted **1,954 nonblank/noncomment physical lines** across seven application files only; excludes dependencies, caches, generated PDF/images/font, docs, tests, build tools and historical generator. Method/details below. |
| Original authorship / creation during hackathon | NOT VERIFIED | A line count and code inspection cannot establish authorship or event timing. Entrant attestation is required. No third-party code is counted as original. |
| `docker-compose.yml` included | PASS | Parsed successfully as YAML; one app service and named reminders volume; consistency assertions pass. |
| Docker build/start/health in this environment | NOT VERIFIED | Docker executable absent. Developer reports Windows success; independently rerunning it here was impossible. |
| Basic keyless startup | PASS | Restarted native Uvicorn with `LLM_API_KEY=`; startup completed, port 8000 listening, `/healthz` 200 and `/api/status` false. Browser keyless state and usable demo verified. |
| Main screen in a real browser, native server | PASS | Headless Chromium rendered it, loaded referenced assets/font, no page exceptions or HTTP errors in the additional text-flow resource check. Screenshot visually inspected. |
| Main screen and full workflow in Windows Docker | NOT VERIFIED | Must test the actual container-backed browser instance; HTTP health alone is insufficient. |
| Pitch PDF: problem and solution | PASS | Read/extracted actual 14-page PDF; release regression test checks required sections and source content. |
| Pitch: users and potential population | PASS | Users & Reach identifies target users and a transparent bottom-up planning example: 100 invitations / assumed 30 opt-ins; explicitly not measured demand or national market size. No fabricated population statistic. |
| Pitch: dependencies, AI models, voice services | PASS | PDF covers local Tesseract, controlled rules, optional OpenAI-compatible intro selection and browser/vendor voice dependencies. No broad LLM understanding claim. |
| Pitch: free/low-cost alternatives/fallbacks | PASS | Keyless rules, local OCR, manual transcription and text fallback covered; local/open speech alternatives identified as future evaluation, not implemented offline voice. |
| Pitch: launch/acquisition | PASS | Proposed assisted local pilot, recruitment and reliability gates; no invented partnerships or existing users. |
| ≤3-minute YouTube video plan | PASS | Read timed plan, 0:00–3:00, recording preflight and upload checklist; artifact regression test checks the end time and disclosure. Runtime of an actual recording is not certified. |
| Actual uploaded video / working URL | NOT VERIFIED | No URL supplied or discovered; no recording/upload performed. |
| Optional durable live deployment | NOT VERIFIED | Only development preview/native server. Shared unauthenticated reminders make patient-service deployment inappropriate. No production URL verified. |
| Paid API required for startup | NOT APPLICABLE | Core runs keyless; no paid service was added. Optional provider reachability is separately unverified. |

### Code-count method

Counted only `app.py` **333**, `engine.py` **299**, `teachback.py` **146**, `web/app.js` **742**, `web/copy.js` **163**, `web/index.html` **163**, `web/style.css` **108** = **1,954**. Python count uses `ast`/`tokenize`, removing blank/comment/docstring-only lines; frontend count removes block comments and blank/line-comment lines. This is a physical source-line measure, not a semantic statement count or proof of originality. `create-swastha-saathi.sh` is a historical generator and was excluded; bundled font/license and generated samples/PDF were excluded.

## 4. Workflow and safety/privacy checks

| Check | Status | Actual exercise / limitation |
| --- | --- | --- |
| Homepage, CSS/JS/font/sample assets | PASS | HTTP 200 checks, browser rendering and visual homepage inspection; desktop/tablet/320px overflow tests pass. |
| Hindi / English / Hinglish switching | PASS | Existing journey switches languages; new full real-API fictional-demo journeys run separately in all three; language/locale wiring asserted. Existing conversation entries retain their original language rather than being retroactively translated. |
| Upload and OCR | PASS | Native Tesseract 5.5.0 with eng+hin through real UI/API sample uploads, not just mocked OCR. JPEG/PNG/WebP cases pass. Limited to controlled printed labelled samples, not arbitrary prescriptions. |
| OCR correction and source verification | PASS | Upload shows unverified suggestions; edit and source-comparison checkbox required for uploaded/manual information; editing clears comparison acknowledgement. Missing medicine blocks confirmation. |
| Unreadable/missing information not guessed | PASS | Blank/low-confidence/ambiguous parser cases, missing fields, unknown wording, unsupported timing and manual incomplete-source abstention tested. OCR does not automatically become medically verified. |
| Simple-language explanation | PASS | Controlled glossary translations from confirmed fields in all languages; unsupported text quoted literally; missing fields remain not recorded. |
| Conservative Teach-Back | PASS | Tests cover full four-field matches, timing-only partial, wrong dose/frequency/timing/duration, changed source, negation, uncertain/extra wording, missing/unsupported/inconsistent source and retry. No inference of frequency from meals or expansion of “after meals”. |
| Reminder lifecycle | PASS | Real API/browser create/view/edit/complete-today/undo/delete/reload; invalid time and request/failure handling. These are user-selected check-ins, not prescribed schedules or medicine-taken evidence. |
| Native SQLite schema/data minimization | PASS | Executed PRAGMA verifies only id, local_time, demo, completed_on columns in reminders; no prescription columns. Persisting through Docker container recreation remains unverified here. |
| Caregiver assistance locality | PASS | Checking/unchecking changes visible confirmation and summary; no outgoing sharing request. UI explicitly says no one is notified. |
| Clear Session | PASS | Clears visible confirmed prescription, conversation, attempts, field coverage and assistance. Additional synthetic source check verifies it is not in localStorage/sessionStorage. Saved check-ins intentionally remain, clearly disclosed and separately deletable. No secure-erasure guarantee. |
| Missing-key UI and service errors | PASS | Real keyless response plus injected configured/malformed/503 responses and real 8.5s client timeout; retry recovery and core usability verified. “Configured” means key presence, not provider health. |
| Diagnosis / prescribing / treatment changes | PASS | Executed boundary tests reject medical-advice requests; source omissions do not yield new instructions. This is bounded test evidence, not exhaustive clinical validation. |
| Teach-Back not clinical assessment | PASS | Actual rendered UI and responses disclose limited grammar, deterministic comparison and no clinical assessment/proof of safe use. |
| Input privacy / HTML safety | PASS | Rejected medical input not echoed by validation errors; literal text rendering, API no-store/security-header tests pass. Additional text-flow browser check found zero external requests, and synthetic prescription was absent from local/session storage. |
| Comprehensive logging/security/privacy certification | NOT VERIFIED | Reviewed app: no request-body logging and optional model receives only fixed fictional prompt; native server output contains lifecycle logs, not medical bodies. This does not certify proxy, browser-vendor or production logging policies. No auth/user isolation; never deploy for patient use as-is. |
| Speech error/fallback adapters | PASS | Explicit simulations cover en-IN/hi-IN, grant-like success transcript, empty final, permission denial, audio-capture/network/no-speech errors, discard errored final fragment, stop and watchdog, TTS callbacks/stop. |
| Audible output in attempted headless playback | FAIL | A real browser language switch attempted automatic TTS and displayed the handled “Could not play audio” state. Environment has no proven working audible voice. Text flow continued; no app crash. Do not mistake simulated TTS success for audible output. |
| Physical microphone accuracy and audible device TTS | NOT VERIFIED | No real microphone/audio device acceptance; Hindi/Hinglish accuracy, installed voice quality and actual device latency require recording-machine tests. |
| Notification adapter behavior | PASS | Explicit granted/denied/unsupported simulations, active-page due alert and duplicate prevention. |
| Actual OS notification delivery/background reliability | NOT VERIFIED | No real OS notification observed. App does not implement background push or reliable alarms. |
| Accessibility automation | PASS | Axe WCAG tags: zero detected violations on welcome/review/confirmed/understood/assistance; visible button heights ≥44px. |
| Real elderly-user, screen-reader, clinical usability acceptance | NOT VERIFIED | Automated checks and screenshots are not certification or a user study. |
| Heuristic credential scan | PASS | Working tree and locally available Git history scanned for common API-token/private-key patterns; no matches. Not a comprehensive secret-detection guarantee. `.env.example` placeholders only; real credentials not requested or stored. |

## 5. Tests executed and exact results

All commands run from repository root. The initial complete verification returned **140 passed, 2 warnings in 3.36s**. After adding the three release-artifact tests, the final full pytest run returned **143 passed, 2 warnings in 3.43s**. The first run of the new PDF test reported 142 passed / 1 failed because the test expected a different disclaimer phrase than the PDF actually contains; the assertion was corrected to its verbatim wording and PDF whitespace normalized, without changing the deck. The final rerun passed. Warnings are the Starlette test-client deprecation and intentionally exercised Pillow decompression-bomb warning, not failed assertions.

Sandbox-local tooling environment (not a required user installation layout):

```bash
export PATH="$PWD/.cache/native/bin:$PATH"
export LD_LIBRARY_PATH="$PWD/.cache/native/lib:$PWD/.cache/native/lib64:$PWD/.cache/qa/lib/lib"
export TESSDATA_PREFIX="$PWD/.cache/native/share/tessdata"
export CHROMIUM_PATH=/tmp/chromium REQUIRE_OCR=1
```

| Executed command | Status | Exact outcome |
| --- | --- | --- |
| `.venv/bin/python -m pytest tests/test_backend.py tests/test_teachback.py -q` | PASS | 140 passed, 2 warnings. |
| `.venv/bin/python -m pytest tests/test_backend.py tests/test_teachback.py tests/test_release_assets.py -q` | PASS | 143 passed, 2 warnings. |
| `.venv/bin/python tests/smoke.py` | PASS | `OCR ran: outcome=candidates`; `API smoke checks passed.` |
| `.venv/bin/python tests/full_api_test.py` | PASS | `38/38 passed`. |
| `.venv/bin/python tests/browser.py` | PASS | Text-fallback journey passed; real speech/notifications explicitly not tested. |
| `.venv/bin/python tests/journey.py` | PASS | Real API workflow/reminder/error/mobile tests; separately labelled simulated speech/notification cases passed. |
| `.venv/bin/python tests/recheck.py` | PASS | Three language journeys, configuration lifecycle, real EN/HI uploads, invalid/oversized/failure/manual flow, simulated speech and notification denial/unsupported cases passed. |
| `.venv/bin/python tests/accessibility.py` | PASS | 0 detected violations on each of five states. |
| `.venv/bin/python -m pip check` | PASS | `No broken requirements found.` |
| `.venv/bin/python -m pip_audit -r requirements.txt --progress-spinner off --timeout 10` | PASS | `No known vulnerabilities found` at audit time. |
| `node --input-type=module --check < web/app.js` and same for `web/copy.js` | PASS | Both exit 0. |
| `.venv/bin/python -m compileall -q app.py engine.py teachback.py tests tools` | PASS | Exit 0. |
| `git diff --check` | PASS | Exit 0. |
| `tesseract --version`; `tesseract --list-langs` | PASS | 5.5.0; eng and hin listed. Local source-built executable also emits missing optional TIFF/font-rendering diagnostics during version/language checks; supported PNG/JPEG/WebP extraction tests passed. Not evidence of the Docker Tesseract version. |
| `gh repo view ...`; `git ls-remote ...` | PASS | Executed repository-state queries returned public base repo and only main at base commit. Publication compliance itself FAILS as described above. |
| `docker compose config`; `docker compose up --build` | NOT VERIFIED | Each command failed to invoke, shell exit 127: `docker: command not found`; no container ran here. |
| `.venv/bin/python tests/docker_acceptance.py` | NOT VERIFIED | Exit 1: `NOT VERIFIED: Docker executable not found. Install/start Docker Desktop (Compose v2).` |

Additional executed one-off Python checks: source count using AST/tokenize, credential pattern scan over working tree/history, asset HTTP fetches, browser resource/page-error collection, synthetic local/session-storage privacy and reset check, SQLite PRAGMA schema check. Screenshots/test stdout are in ignored `.cache/evidence/` (ephemeral local evidence, not submission assets). The persistent test suite and this report are the reproducible handoff. Only axe injection bypasses CSP; normal journey tests retain CSP.

Fresh native server startup command executed:

```bash
PATH="$PWD/.cache/native/bin:$PATH" \
LD_LIBRARY_PATH="$PWD/.cache/native/lib:$PWD/.cache/native/lib64" \
TESSDATA_PREFIX="$PWD/.cache/native/share/tessdata" \
LLM_API_KEY= .venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port 8000 --no-access-log
```

## 6. Bugs discovered and fixes applied in this audit

| Finding | Status | Change and regression evidence |
| --- | --- | --- |
| Missing dedicated README troubleshooting guidance | PASS | Added focused table for observed/common release failures, without changing runtime. `test_readme_setup_and_troubleshooting_contract` checks coverage and local links. |
| Risk of equating artifact presence or HTTP health with full release success | PASS | This report scopes every claim; release tests explicitly say they certify packaging/docs, not running Docker/browser/device behavior. |
| Current audited changes not published | FAIL | Verified remote/working tree mismatch. Remains open; no unauthorized commit/push. |
| Headless audible TTS failure | FAIL | Handled fallback observed, no runtime change: environmental/device capability is not fixed by pretending audio passed. Real-device sign-off required. |

Only `README.md`, new `tests/test_release_assets.py`, and this report were changed/added by this final-audit pass. Existing dirty implementation files were retained. No additional application-code fix was justified by the executed release checks. Earlier fixes are documented in [qa-report.md](qa-report.md); they are not misrepresented as new fixes here.

### Documentation caveats

Earlier audit reports retain historical results/limitations and should not be used as the latest release verdict. README says Windows execution was unverified in the implementation workspace; that is still true of this agent, while the developer now reports successful Windows build/health. Optional cloud intro selection is not a prescription reasoning model. OCR, voice, screen-local caregiver help and active-page check-ins must not be marketed as arbitrary prescription understanding, family messaging or reliable alarms. The generator script is not an installation/update method. No official live competition portal/rules were checked; compliance here is against the requirements supplied in this request.

## 7. Remaining unverified items / release gates

1. On the developer's Docker-backed instance, run browser rendering and the full workflow, not just `/healthz` (commands below).
2. Run strict Docker OCR/container recreation persistence acceptance against the final revision; this uses the current Compose project, preserves its volume and leaves the app running. It deletes only its own test reminder.
3. Test real mic grant/deny, Hindi/English/Hinglish recognition, Read aloud/Stop and actual audible voice on the recording device. The handled headless TTS failure is not a device pass.
4. Verify actual OS notification permission/delivery with the page active; document unavailable/background limitations honestly.
5. Confirm authorship/hackathon eligibility, publish exact tested changes and assets, then check the submitted revision signed out.
6. Record/upload the actual ≤3-minute video; verify runtime and public/unlisted URL. No such URL is currently verified.
7. Do not publicly deploy for patient use: shared unauthenticated reminders, no user isolation, no clinical validation. Optional demonstration hosting needs HTTPS/host configuration and fictional data only.

### Windows container workflow verification (not executed by this agent)

Run in the **existing checkout containing the final changes**, not an older main clone. Python/Playwright and Docker Desktop must be installed; no paid key is required. The developer has already reported the basic Docker build/health commands passing, so the remaining acceptance is browser/workflow and strict OCR/persistence.

```powershell
$ErrorActionPreference = 'Stop'
$Python = Join-Path $PWD '.venv\Scripts\python.exe'
# Create .venv first if absent: py -3.12 -m venv .venv
& $Python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& $Python -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw 'Browser installation failed' }
$env:LLM_API_KEY = ''
# Ensure an existing .env also leaves LLM_API_KEY empty; do not print real keys.
& $Python tests\docker_acceptance.py
if ($LASTEXITCODE -ne 0) { throw 'Container OCR/persistence acceptance failed' }
$env:BASE_URL = 'http://localhost:8000'
$env:REQUIRE_OCR = '1'
Start-Process $env:BASE_URL
& $Python tests\browser.py
if ($LASTEXITCODE -ne 0) { throw 'Main screen/text journey failed' }
& $Python tests\journey.py
if ($LASTEXITCODE -ne 0) { throw 'Broad workflow failed' }
& $Python tests\recheck.py
if ($LASTEXITCODE -ne 0) { throw 'Multilingual/failure workflow failed' }
& $Python -m pytest tests\test_backend.py tests\test_teachback.py tests\test_release_assets.py -q
if ($LASTEXITCODE -ne 0) { throw 'Backend/artifact checks failed' }
```

Host-only native OCR pytest cases may skip if host Tesseract is absent; strict container acceptance and `REQUIRE_OCR=1` live checks must actually pass against container OCR. Browser adapters still do not replace the real-device tests above. In Compose, an empty shell variable may fall back to `.env` interpolation values; independently check `/api/status` is false and the `.env` key is empty for a keyless acceptance run.

## 8. GitHub publication checklist

Verified public base URL: **https://github.com/ayushpandey3357/SwasthaSaathi**. This does not mean the audited working tree has been uploaded.

- [ ] Entrant confirms authorship and hackathon timing/eligibility.
- [ ] Review cumulative `git status --short` and diff; preserve desired changes and exclude `.env`, `.data`, caches, virtualenv, test screenshots and dependencies.
- [ ] Include runtime module `teachback.py`, constraints, all required frontend assets/font license, tests and submission documents/PDF.
- [ ] Run final tests on the exact revision to be submitted, including Docker-backed browser acceptance.
- [ ] Owner authorizes commit/push; publish only the current tracked Arena branch (`arena/3e1b752d-swasthasaathi`). No branch switch or publication was performed by this audit.
- [ ] Verify the exact published commit and linked PDF/README/tests from the submitted GitHub URL signed out. Coordinate any merge separately after authorization.
- [ ] Check final YouTube and optional deployment links signed out; do not submit development-preview claims as durable hosting.

## 9. Three-minute demo recording checklist

Use [demo-recording-plan.md](demo-recording-plan.md); it is a plan, not a verified uploaded video.

- [ ] Start the exact final Docker revision in Chrome; verify actual screen, local OCR and real audible voice before recording.
- [ ] Use only fictional sample data. Hide keys, unrelated tabs, patient information and OS notifications.
- [ ] **0:00–0:45:** problem, audience, Hindi/English/Hinglish controls and honest keyless/rules status.
- [ ] **0:45–1:45:** upload fictional printed sample, actual OCR, unverified suggestions, correction/source comparison/confirmation and a short audible explanation.
- [ ] **1:45–2:15:** actual microphone answer with a mismatch, then all four supported points; show conservative feedback. Stop long playback if needed, without faking the result.
- [ ] **2:15–2:35:** save a user-chosen check-in; identify it as a check-in, not a prescription schedule. Do not claim notification delivery unless observed.
- [ ] **2:35–3:00:** local caregiver assistance/summary, safety boundary and proposed next step. No family-notification or partnership claim.
- [ ] Export and measure actual duration **≤3:00**; verify readable text, audible reply and no simulated success footage.
- [ ] Upload public/unlisted YouTube video, open signed out and verify final URL and revision consistency.

## 10. Final verdict

**PARTIALLY READY.** The audited native/keyless prototype is sufficiently verified for a supervised fictional-data demonstration with text fallback. It is not yet fully signed off for final submission as a voice-first Docker demonstration: the tested revision is unpublished, full Windows-container browser/persistence acceptance and physical voice/OS notification checks remain, and no actual video URL is verified. It is **not production healthcare-ready**. No application capability has been marked PASS solely because a button or source file exists.
