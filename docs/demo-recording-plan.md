# Real demo recording plan — maximum 3 minutes

**Do not record simulated browser tests as a working voice/OCR demonstration.**
Use the real application, a fictional sample and your actual microphone. Hide
unrelated tabs/notifications and any personal or patient information. Public or
unlisted YouTube video; verify the final runtime is at most 3:00.

## Preflight

1. On a machine with Docker, run `python tests/docker_acceptance.py` from the
   final checkout. Confirm the app opens at `http://localhost:8000`.
2. Download `web/sample-prescription.png` (also linked in the app). It is a
   deliberately simple printed, labeled fictional example, not a real patient
   prescription and not proof of handwriting support.
3. In Chrome, select Hindi, allow microphone access and verify actual recognition
   of both phrases below. Test audible Hindi playback. Open a new tab rather
   than an embedded preview if permissions are blocked. Use HTTPS or localhost.
4. Keep display zoom readable. Turn off auto-speak while navigating if it would
   overlap narration; use Read aloud on a short explanation during the demo.
5. Make sure no old test check-ins remain. Avoid spending the recording deleting
   reminders. Do not show a cloud key. Keyless provenance is a strength, not a
   reason to mislabel rules as live LLM output.
6. If OCR or voice does not work, fix the recording environment first. You may
   honestly demonstrate a fallback, but it is not equivalent proof of live voice
   or successful OCR. Do not edit in a fake successful response.

### Hosting disclosure

Record the native-OCR journey on the local/container setup after its preflight
passes. The Vercel demo mode does not provision Tesseract: demonstrate manual
transcription or the labelled fictional demo if OCR is unavailable, and disclose
that limitation. Its check-ins use tab-session storage, not persistent server
SQLite or a patient account. Use Rotate and read again only when the actual
image needs it; always recheck the source afterward. No cloud deployment or
physical-device result is established by this script.

## Timed script and actions

| Time | Screen action | Suggested words |
| --- | --- | --- |
| 0:00–0:20 | App welcome; title and language controls visible. | “Swastha Saathi helps patients and caregivers understand an existing prescription. The key question is not ‘did you hear it?’ but ‘can you describe the confirmed amount, frequency, timing and duration?’ It does not prescribe.” |
| 0:20–0:45 | Select Hindi; show large controls and keyless status. | “The app works in Hindi, English and Hinglish. Voice is the main interaction; typing is available when a microphone or browser service fails. This is a keyless, source-based prototype.” |
| 0:45–1:15 | Upload the fictional sample. Show real extraction, preview and unverified field flags. | “This is a fictional printed sample. Tesseract reads it locally. OCR suggestions are not medical facts; unclear fields stay blank. Handwriting and complex layouts require manual review.” |
| 1:15–1:45 | Click Edit, compare a field with the original, check the comparison box, confirm. Play part of the Hindi explanation. | “The user or caregiver checks every field against the source before confirming. Only that confirmed text is explained. Missing instructions are never invented.” |
| 1:45–2:15 | Microphone: say “नाश्ते से पहले”. Show correction. Microphone again: “1 गोली दिन में 2 बार नाश्ते के बाद और रात के खाने के बाद 5 दिन तक”. Show the acknowledgement. | “The first answer conflicts with the written timing, so the app explains again without blame. The second matches all four recorded instruction points. This is source comparison, not a clinical assessment. Stop long playback if needed so the interaction fits the time limit.” |
| 2:15–2:35 | Create a check-in for 19:00; confirm/save; briefly show Edit and Complete today. | “Check-ins are optional, user-chosen reminders, not automatic dosing schedules. They can be edited, completed or deleted. Browser alerts only work best-effort while this page is open and active.” |
| 2:35–3:00 | Show caregiver summary/help and final overview. | “The caregiver summary stays on this screen; no message is secretly sent. Our next step is a small supervised usability pilot with a willing pharmacy or clinic. Unclear medical instructions always go back to a doctor or pharmacist.” |

## If time runs short

Keep both **real spoken answers** and the safety boundary. Shorten introductory
narration, not the working interaction. Do not claim completion before the server
response arrives. A clean recording of the fictional quick demo is preferable to
pretending a failed upload worked, but label it as demo data and disclose OCR was
not demonstrated in that recording.

## Upload checklist

- [ ] At most 3 minutes after export; text and transcripts are readable.
- [ ] Actual microphone interaction and audible reply included.
- [ ] No real patient data, API keys or unsupported feature claims.
- [ ] Public/unlisted YouTube visibility; test the link signed out.
- [ ] GitHub revision matches the app recorded.
- [ ] The pitch PDF uses the same honest feature/dependency claims.

The video itself has **not** been recorded or uploaded by this coding session.
