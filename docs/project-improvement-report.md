# Product engineering improvement report

> Implementation/test snapshot written before subsequent publication approval. Statements about uncommitted or unpublished work describe that audit phase; consult GitHub history for the current published revision. Device/audio limitations remain open unless separately verified.

30 November 2026. Working branch: `arena/3e1b752d-swasthasaathi`.

## 1. Initial assessment and prioritized plan (before implementation)

Repository inspection found a clean working tree at `8762409`. Preserve the existing FastAPI, Pydantic, vanilla ES modules, SQLite, Tesseract, controlled explanation/comparison engine, voice selection, emergency contact and tests.

The supplied context partly describes an older revision: requirements.txt is already flat and pinned; `60daef0` fixed the reported `-c constraints.txt` parser problem. Do not undo that fix or claim to fix it again. There are already 154 pytest checks, not 143. The optional LLM only selects an allowlisted introduction for fictional data; actual explanations and Teach-Back are deterministic. No broad medical-reasoning claim is warranted.

Strengths: confirmed-source-only explanations, visible uncertainty, conservative four-field comparison, text fallback, comprehensive error-path tests, multilingual UI, native controlled English/Hindi sample OCR, bundled font, accessible controls and honest disclosure of voice/notification/emergency limitations.

Gaps: serverless startup assumes a writable project directory and persistent shared SQLite; public reminder APIs have no user isolation. Reminder duplicates are accepted. Image rotation has no recovery control. Upload state is generic; review versus confirmed-source status can be clearer. Native OCR is intentionally narrow and cannot be certified for handwriting or arbitrary photos. Historical release documents are snapshots, not evidence for future revisions.

### Priorities and scope decisions

1. **P0 — Deployment correctness and data scope.** Preserve Docker's persistent SQLite mode. On explicit Vercel/serverless mode, avoid project-directory database writes and shared temporary SQLite reminders; use clearly labelled, validated per-tab session reminders. Block server reminder APIs in that mode. Do not claim persistent storage or patient-service readiness. Keep API keys optional and dependencies unchanged.
2. **P1 — Reliable reminder interactions.** Reject duplicate same-time/same-demo reminders on create/edit, with recoverable translated feedback. Cover backend and per-tab modes. No prescribed schedule, adherence or delivery claims.
3. **P1 — Source review and upload recovery.** Add actual reading/ready/failure states (not invented percentage progress), explicit unverified/confirmed-transcription badges, and manual rotate-and-retry on the image actually sent to OCR. Require source re-verification after retries. Preserve literal unknown text and do not infer from blurry images.
4. **P1 — Accessible visual refinement.** Refine source/review panels, spacing and reminder scope messages without replacing the UI. Retain large targets, reduced motion, all languages, voice controls, emergency access and text completion.
5. **P2 — Verification and presentation.** Expand only missing coverage, rerun baseline journeys/accessibility/native OCR and inspect screenshots. Update README, architecture guidance and demo notes; check existing PDF remains readable and honest. Document exact PASS/FAIL/NOT VERIFIED outcomes. No deployment, commit or push without approval.

Deferred deliberately: new paid TTS/LLM providers, open-ended medical chat, arbitrary/handwritten or multi-medicine parsing, authentication platform, real caregiver messaging, background alarms, automated ambulance dispatch, broad redesign and speculative AI features. A production deployment still needs authenticated isolation, qualified clinical review and real-user/device validation.

## Baseline executed before changes

- PASS — pytest: **154 passed, 2 known non-failing warnings in 3.64s**.
- PASS — live API: **38/38**.
- PASS — browser.py, journey.py, recheck.py, voices.py, emergency.py.
- PASS — accessibility.py: zero detected axe violations on five states.
- Speech/notification tests are explicitly simulated; no physical voice, audio, OS notification or actual emergency call was verified.

Implementation, final results and remaining limits will be recorded below after retesting.

## 2. Implemented changes

### Upload, source review and accessible UI

- Added live reading / finished / failure messages, `aria-busy` and polite status announcements. No fabricated OCR accuracy score or simulated progress percentage.
- Added actual left/right canvas image rotation followed by a fresh OCR request on the transformed bytes. Bounded image pixels and output bytes; unsupported/too-large transformations fail visibly. A successful retry clears the old confirmed transcription, Teach-Back state and source-comparison checkbox.
- Separated **unverified transcription** from **user-confirmed transcription, not medical validation**. Badge follows review/confirmed state and changes language with the UI.
- Added visually grouped review fields, clearer confirmed definition lists and storage-scope notes. Retained large controls, keyboard focus, reduced-motion support, high contrast, bundled Devanagari font, text alternatives and the emergency link.
- Invalid new file selections preserve the previous verified source; failed valid OCR uploads allow manual editing. The app never treats a failed read as a verified prescription.

### Reminders and caregiver support

- Local/container SQLite: serialized duplicate detection (`BEGIN IMMEDIATE`) rejects same-time/same-demo create/edit with HTTP 409; existing rows remain unchanged. A demo and non-demo check-in remain distinct. No medicine schedule is inferred.
- Explicit `VERCEL=1` mode: startup, root and health do not open/create SQLite. Valid reminder API operations return 503 rather than using shared/ephemeral server state.
- Added a small validated `web/reminders.js` adapter for per-tab sessionStorage. Supports create/list/edit/complete/undo/delete; validates time, date, confirmation and allowed fields, bounds saved items to 100, rejects duplicates and filters malformed persisted rows. Only ID/time/demo/completion metadata is stored.
- Read/write storage failures keep the current page usable with an explicit memory-fallback warning. Refresh normally retains sessionStorage; browser tab duplication/session restore may copy/restore it. This is not durable storage, authentication, cross-device sync or secure erasure.
- The scope of local shared server reminders is now disclosed on-screen. Source/session reset intentionally retains check-ins; deletion is separate. Active-page alerts remain best effort, not background alarms or medication-adherence proof.
- Preserved the on-screen caregiver summary and help-request checkbox. Neither sends a family message, contacts a clinician, or shares data with another device.

### AI, OCR and voice boundaries

- Preserved the conservative engine instead of adding unvalidated medical generation. Missing/unknown source fields remain blank or literal; unsupported instructions abstain rather than infer a dose, meal, duration or treatment.
- The optional cloud model remains an allowlisted introduction-style selector for the unchanged fictional demo only. Keyless, timeout, malformed-provider and error fallbacks remain deterministic. Its presence is not evidence of broad medical reasoning or verified provider connectivity.
- Native printed English/Hindi sample OCR and common image formats are tested. Arbitrary handwriting, multi-medicine layouts and clinical OCR accuracy are not validated. Patient/caregiver source comparison remains mandatory outside the clearly fictional quick demo.
- Preserved voice choice, language filtering, stop/cancellation, delayed-voice loading, recognition denial/error/timeout recovery and typed alternatives. No paid service or new dependency was added. Browser-event simulations do not establish audible Hindi playback on the user's device.

### Test tooling and presentation

- Added four backend tests: transactional duplicate behavior, no-DB serverless startup/API behavior, native storage HTML/cache, and fresh-process Vercel environment/host allowlisting.
- Added `tests/improvements.py` for genuine rotation/re-OCR, in-flight/failed upload state, source invalidation, tab-session CRUD/persistence/isolation, storage-block fallback, adapter validation and responsive language states.
- Added `pytest.ini`: a bare pytest run previously imported standalone `full_api_test.py`, made live requests and stopped collection via `SystemExit`. Pytest now collects only `test_*.py`; all live acceptance scripts remain separately executable and were rerun.
- Updated README, environment notes, recording-plan hosting disclosure and editable pitch. Regenerated the existing text-readable 14-slide PDF; the generator's layout-overflow assertions and release-asset tests pass. No recording or upload was fabricated.

## 3. Focused security/privacy audit

| Area | Finding / action | Residual risk |
| --- | --- | --- |
| Public reminder data | Vercel mode disables server reminder APIs and stores only tab-local metadata. Native shared-mode scope is disclosed. | No accounts/authorization in native mode; not safe as a public patient service. Browser tab storage is not an identity boundary. |
| Secrets | Optional key remains server-only; no new frontend key or dependency. Added `.vercelignore` for local secrets/state/evidence/tooling. | Environment/infrastructure logging and operator configuration still need independent review. This is not a forensic history-wide secret certification. |
| Source and conversation | Uploaded image, OCR and conversation are not intentionally persisted by the app. DOM uses literal text rather than HTML for medical input. | Browser vendors may process speech; optional model gets fixed fictional prompt only. No clinical/privacy/regulatory compliance claim. |
| Requests and database | Existing bounded JSON/image size, MIME/decode checks, OCR concurrency/timeout, Pydantic extra-field rejection, parameterized SQL, same-origin mutations and sanitized validation errors retained. | No authenticated abuse/rate-control platform; platform body limits can be lower; infrastructure controls still required. |
| Host/static/cache | Exact Vercel environment hosts added, not wildcard `*.vercel.app`. Root is no-store to prevent caching the wrong storage mode; existing API no-store/CSP/no-sniff/referrer controls retained. | Configure actual aliases in ALLOWED_HOSTS. Static HTML file is not the supported app entry point; open `/`. |
| Dependencies | Flat runtime pins unchanged and synchronized with constraints. `pip check` passes. PyPI-service pip-audit: no known vulnerabilities reported. | Point-in-time package advisory check, not proof of absence of vulnerabilities or OS/container audit. |

## 4. Vercel investigation and architecture recommendation

The earlier `PYTHON_REQUIREMENTS_PARSE_ERROR` (`-c constraints.txt`) was already fixed before this task. Runtime requirements remain the same flat 16 exact pins. A dependency parser fix never proved runtime compatibility.

Repository has a root ASGI `app.py:app`, same-origin FastAPI static mount, and no legacy Vercel routing configuration. Inspected Vercel's public framework registry, FastAPI example and Python builder source (upstream main SHA `155eacfa16840e68ae54bc50ee72fc8e16733857`):

- <https://github.com/vercel/vercel/blob/155eacfa16840e68ae54bc50ee72fc8e16733857/packages/frameworks/src/frameworks.ts> — FastAPI detection from requirements; no build command; Python runtime and fallback routing.
- <https://github.com/vercel/vercel/tree/155eacfa16840e68ae54bc50ee72fc8e16733857/examples/fastapi> — zero-configuration framework example.
- <https://github.com/vercel/vercel/blob/155eacfa16840e68ae54bc50ee72fc8e16733857/packages/python/src/index.ts> — Python packaging, include/exclude file handling and FastAPI static discovery/bundling.

Kept the standard FastAPI structure instead of adding speculative legacy `builds`/rewrites. Added `.vercelignore` to avoid uploading local environments/databases/keys/cache/docs/test tooling. **This source/configuration inspection is not a Vercel build or bundle verification.** Actual provider configuration and asset inclusion must still be checked after an authorized deployment.

Original startup attempted to create a project-directory SQLite file: unsafe on read-only serverless deployments and unsuitable as persistent/shared patient storage even under `/tmp`. New explicit serverless mode removes that dependency entirely. A fresh interpreter and a real local HTTP process with `VERCEL=1` and an unwritable `/proc/...` database path start and render successfully. `/healthz` in that mode means app liveness only, not OCR/provider/storage readiness.

Native `tesseract`, language packs and a persistent disk are not supplied by pip/Vercel's Python dependency installation. No native binary is vendored or silently promised. Expect manual transcription / fictional demo when OCR is unavailable. A full-feature deployment should use the existing Docker architecture on a container-capable service with writable persistent disk and native OCR. Before a public patient pilot, add authenticated user isolation and a real persistent data service, qualified clinical review, abuse protection, retention/consent policy and dependable reminder delivery if promised.

No Vercel CLI build, production build log, deployment or working deployed URL for this patch was obtained. No deployment was requested/performed; nothing was committed/pushed.

## 5. Verification results

Environment: Linux, Python 3.11.2, Playwright Chromium; locally built Tesseract 5.5.0 with `eng`/`hin`. Both local servers used an empty optional LLM key. Native OCR libraries and browser libraries were supplied through PATH/LD_LIBRARY_PATH/TESSDATA_PREFIX; this does not prove those OS dependencies exist on Vercel or Windows.

| Status | Executed check | Result |
| --- | --- | --- |
| **PASS** | Baseline before edits | 154 pytest tests, live API 38/38, all existing browser scripts; five axe states with no violations. |
| **PASS** | Final `python -m pytest -q` | **158 passed, 2 warnings in 4.20s** on final backend implementation. Four new backend tests; all old tests retained. |
| **PASS** | `tests/smoke.py`, REQUIRE_OCR=1 | Real native sample OCR outcome `candidates`; smoke API checks pass. |
| **PASS** | `tests/full_api_test.py` | **38/38** live API checks. |
| **PASS** | `tests/browser.py`, `tests/journey.py` | Real native sample upload, review/edit/verification, invalid/oversized inputs, manual and failed-upload paths; full flow, conservative Teach-Back, reminder CRUD/completion/reload, caregiver and layout. |
| **PASS** | `tests/recheck.py` | Real multilingual API flows EN/HI/Hinglish, correction/partial/retry/full comparison, status failure/8.5s timeout/retry, source and reminder reset boundaries. Speech/notification-specific branches are simulated. |
| **PASS** | `tests/voices.py` | Simulated Hindi-script playback wiring, filtered voices, choice persistence, delayed voiceschanged, missing/throwing voice providers and cancellation. Not physical audio. |
| **PASS** | `tests/emergency.py` | Visible translated tel:112 control, mouse/keyboard activation intercepted, busy/error/no-JS access and responsive target. No real call. |
| **PASS** | `tests/accessibility.py` | Zero detected axe WCAG A/AA violations in welcome/review/confirmed/understood/assistance; independently repeated on local serverless mode: **10 audited state-runs total**. Not manual screen-reader certification. |
| **PASS** | `tests/improvements.py` | Actual rotated upload dimensions/re-OCR and restored sample text; clears confirmation; real held-request loading and failed-request editable fallback; serverless adapter CRUD, duplicates, reload, reset, separate-context isolation, zero reminder API requests, blocked storage, invalid time/date/fields/corrupt JSON, 320/768/1280px layout. |
| **PASS** | JS module parse + `git diff --check` | app.js/reminders.js/copy.js parse; no whitespace errors. |
| **PASS** | `pip check`; `pip-audit -r requirements.txt --vulnerability-service pypi --progress-spinner off` | No broken requirements; no known vulnerabilities reported. |
| **PASS** | `tools/build_pitch.py`; release asset tests | 14 text-readable slides, layout bounds asserted; all four release-asset tests pass. README links and exact pin parity verified. |
| **FAIL → fixed/retested** | Bare pytest discovery | Existing standalone live script caused a collection `SystemExit`; new explicit pytest discovery fixes it; final bare invocation passes. |
| **FAIL → fixed/retested** | Initial new loading assertion | Test selected the identical file without clearing the hidden input, so no browser change event fired. Test now clears it, matching the actual upload button behavior; real held-request state passes. |
| **NOT VERIFIED** | Docker/container build and persistent-volume restart | `docker compose version` fails: Docker is not installed. Existing Dockerfile/Compose/pins preserved and static contracts pass; do not call this a working container run. |
| **NOT VERIFIED** | Windows/PowerShell execution | `pwsh --version` fails: PowerShell absent; user-run equivalents documented, not independently executed. |
| **NOT VERIFIED** | Vercel production build/deploy/assets/runtime | No authorized deploy/build or deployed revision URL for this patch. Local VERCEL=1 acceptance is not cloud evidence. |
| **NOT VERIFIED** | Real microphone, audible Hindi on user's device, physical OS alerts | Browser events mocked; requires actual device/permissions/installed voices. The earlier user-reported silent Hindi remains a real-device sign-off item. |
| **NOT VERIFIED** | Real emergency dialer/call/dispatch | Intentionally never called; native tel link only, no dispatch integration. |
| **NOT VERIFIED** | Clinical usability, broad prescription accuracy, pilot/partnership/competition submission | No patients, clinical evaluation, recruitment, video upload or submission were performed. |

Local ignored evidence: `.cache/evidence/improvements/baseline-pytest.txt`, `final-tests.txt`, `final-pytest.txt`, `dependency-audit.txt`, `serverless-mobile.png`; standard browser/axe screenshots and JSON in `.cache/evidence/`. `final-tests.txt` records the final complete regression run, including 158 pytest checks and both accessibility modes; `final-pytest.txt` retains the earlier standalone 158-test run after adding the fresh-process environment/host test. Screenshots were inspected; they are not evidence of physical device/audio behavior.

## 6. Remaining limits and next steps

1. **Before judging:** run `python tests/docker_acceptance.py` on a Docker-capable machine; inspect startup/health/native eng+hin OCR, reminder CRUD and volume restart. Use fictional data only.
2. **Real-device gate:** in a normal HTTPS/localhost browser tab, select actual Hindi voice, use Test voice/Read aloud/Stop, test microphone allow/deny and typed fallback. Check active-page alerts at a chosen time; do not promise background delivery. Never call 112 to test.
3. **Publication/deployment gate:** obtain explicit approval before commit/push/deploy. On Vercel, choose FastAPI/root directory, configure actual allowed domains, inspect logs and test `/`, health and every critical static asset plus a full manual-source journey. Do not claim OCR there unless native extraction succeeds on that actual deployed URL.
4. **Production gate:** authentication/isolation, persistent managed storage/OCR service boundary, rate controls, consent/retention design, professional translation review, screen-reader/older-adult usability and qualified clinical-safety validation. Do not remove conservative abstention to improve demo acceptance.
5. Keep the scope small: current value is confirmed-source explanation and transparent comparison, not diagnosis, free-form medical chat, inferred dosing, guaranteed alarms or real caregiver communications.

**Work remains uncommitted and unpublished on the required branch. No history, branch or remote publication was changed during this task.**
