# Initial audit — 30 November 2026

Scope: existing FastAPI/Pydantic backend, vanilla HTML/CSS/ES modules, SQLite,
Pillow/Tesseract OCR, browser speech APIs, optional introduction-selector LLM,
Docker and Compose, tests, README, generator shell script, Windows scratch scripts.
The architecture will be preserved. Prior-turn audit fixes are already in the
working tree; this audit describes the starting point for the larger upgrade.

## Working correctly (previously executed API checks, to be rerun)

- Keyless startup, actual main HTML, same-origin API, health check.
- English/Hindi/Hinglish read-back of confirmed single-medicine fields.
- Narrow timing teach-back: correct, incorrect, unclear, retry and help boundary.
- Missing information is not invented; unsupported wording is quoted.
- Image type/byte/pixel validation; conservative labeled-field OCR parser.
- Manual transcription, source confirmation checkbox, fictional demo labels.
- Reminder create/list/delete and SQLite persistence mechanism.
- Optional LLM credential server-side only; small validated selector output,
  short timeout and deterministic fallback; no patient content sent to it.

## Partially implemented

- OCR: real Tesseract invoked but host lacks the binary; actual extraction not
  yet verified. Only explicit labels supported; handwriting is not reliably parsed.
- Voice: browser STT/TTS paths implemented but actual audio/recognition unverified.
  Permission failures currently produce a generic message.
- Teach-back: only narrow timing checks, no visible three-level progress summary.
- Reminders: daily check-ins, no edit or completion action yet.
- Accessibility: large controls, semantic labels, responsive CSS exist; not yet
  inspected in a running browser in this phase.

## Not implemented

- Caregiver assistance/understanding summary.
- Pitch PDF and full timed upload-to-reminder recording plan.
- Backend isolated unit tests and comprehensive OCR/reminder browser tests.
- Authentication, isolation, background push, real family synchronization (not
  suitable additions to this single-user hackathon scope).

## Broken / defects identified by inspection

- Historical Windows test scripts hard-code one developer's path; one forcibly
  stops another process on port 8000. Docker cleanup can delete an unrelated
  reminder; commands can print success without checking every failure.
- Prior API suite used unconfirmed prescription payloads and did not fail its
  exit code; fixed in the preceding audit, pending expanded regression coverage.
- Prior host allowlist rejected preview; fixed in preceding audit.
- Switching language during a journey changes UI but does not re-explain verified
  instructions in the newly selected language.
- Invalid upload can leave prior confirmed state/conversation inconsistent.
- Default validation errors may echo submitted medical content in error responses.
- OCR subprocess concurrency and request error handling need hardening.

## Needs improvement

- Clear progression through review → explanation → teach-back → optional reminder.
- Localized status and provenance messages rather than hard-coded English.
- Reminder editing/completion and transparent daily reset semantics.
- Explicit unknown OCR warning; reproducible fictional sample image.
- Security headers, rejection of cross-origin state-changing browser requests,
  bounded OCR concurrency, dependency reproducibility, and patient-data minimization.
- README structure/API reference and portable Windows instructions.

## Hackathon requirement not yet satisfied / not verified

- Public repository verified via `gh repo view`; final working tree not published.
- >300 application lines present; originality/time of authorship cannot be proven
  by line count and must be confirmed by entrant.
- Docker/Compose files exist; `docker compose config` and `docker compose up --build`
  attempted here and both fail: `docker: command not found`.
- YouTube video not recorded/uploaded; pitch PDF absent initially.
- No durable public deployment verified. Development preview is not hosting.
- Chromium and Tesseract absent initially. Browser/actual OCR verification will be
  attempted with available tooling; physical voice and notifications remain manual.
