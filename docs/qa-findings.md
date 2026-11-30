# Current implementation QA — findings before changes

30 November 2026. Existing code and browser journey inspected; baseline 87 backend
checks and existing browser text-fallback journey passed. Passing tests do not
establish the broader requested product behavior.

1. **Teach-back is genuinely timing-only.** engine.reply ignores dose, frequency,
   and duration; saying only the expected timing is enough for “understood”. No
   field-level coverage or explicit retry control exists. This is now a functional
   gap against the revised requirements, not merely wording to hide.
2. **Configuration state conflates loading with failure.** aiConfigured=null is
   rendered as statusError immediately, even while GET /api/status is pending.
   Fetch has an 8.5s timeout, but there is no retry button or explicit loading
   state, and malformed response shapes are not checked. Static pre-JS markup
   says Checking configuration and may remain if the module cannot load.
3. **Caregiver help toggles a real local note**, not a dead control, but its state
   is not included in the session-summary text. New review resets it silently.
4. **Speech tests have gaps.** Current simulations cover Hindi success/denial/
   network error, not all languages, empty finals, stop-audio or watchdog recovery.
   Actual audio/provider/device tests are still not available in this environment.
5. **Notification tests have gaps.** Granted state/deduplication simulated, but
   denied and unsupported states need explicit tests.
6. **Session clear reloads and stops audio**, but the behavior and saved-reminder
   retention are not currently asserted in the full multilingual journey.
7. **Demo bypasses OCR intentionally**, using prefilled fictional fields. It must
   not be described as extraction. Real upload must be tested separately.
8. **OCR and reminder APIs are implemented**, including limits, source confirmation,
   migrations, edit/completion/undo/delete. Existing tests exercise these; no
   dead buttons found in these core controls. Broader OCR/device accuracy is not
   established by the two controlled printed samples.
9. **LLM integration is limited but honestly labeled.** Only a fictional-demo intro
   selector calls an optional provider. Rule-based explanations are explicitly
   labeled, not disguised as generative AI. No live provider check claimed.
10. **Docker still cannot be executed**: both requested commands attempted again;
    shell reports docker: command not found. No container pass can be claimed.
11. **Prior docs/pitch describe timing-only grading.** Must update these alongside
    implementation; stale tests expecting timing-only success need explicit
    migration to the new multi-field contract, not superficial assertion removal.

Plan: retain the architecture and all working flows; add conservative multi-field
source comparison with coverage/abstention, clear retry, caregiver summary state,
configuration lifecycle/retry, and expanded real-API/browser failure testing.


## Post-change disposition — 30 November 2026

Implementation and retesting are complete for the native prototype scope. See [current A–J QA report](qa-report.md) for disposition of every finding, 140 passing backend tests, 38/38 live API checks, multilingual browser and configuration/speech adapter tests, five axe states, remaining device/Docker gaps and exact PowerShell commands. Docker is NOT VERIFIED; physical voice and OS notification delivery are NOT VERIFIED. No commit, push, video upload or deployment was performed.
