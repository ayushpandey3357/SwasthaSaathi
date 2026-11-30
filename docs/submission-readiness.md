# Submission readiness — current handoff

The authoritative audit, evidence matrix, command results, compliance checklist
and judging simulation are in **[the final report](qa-report.md)**.
The earlier initial-audit limitations were revisited: headless browser testing
and actual native English/Hindi OCR now pass. Physical voice and Docker do not
have a verification claim.

## Ready locally

- Real upload → OCR → user comparison/correction → confirmation → multilingual
  explanation → four-field instruction teach-back → optional check-in workflow.
- Reminder edit/delete/complete/undo; screen-local caregiver summary.
- Keyless startup and automated API/browser/native OCR checks.
- Text-readable [pitch PDF](pitch-deck.pdf), editable [slide content](pitch-content.json).
- [Real three-minute recording plan](demo-recording-plan.md).

## Required before submission

- [ ] Run `python tests/docker_acceptance.py` on a clean checkout with Docker running.
- [ ] Test real microphone input and audible Hindi replies on the recording device.
- [ ] Publish the tested working-tree revision and PDF to the public repository.
- [ ] Record/upload the actual public/unlisted YouTube demo (≤3 minutes).
- [ ] Check all submitted links signed out and confirm portal acceptance/deadline.

A development preview is running, but a durable optional live deployment has
not been verified. There is no production patient-service readiness claim.

**Current recommendation: PARTIALLY READY.**
