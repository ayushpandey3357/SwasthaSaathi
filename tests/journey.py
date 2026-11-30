"""Browser E2E against real backend. Any simulated speech/OCR is explicitly labeled."""
import json
from datetime import datetime, timezone
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv("BASE_URL", "http://localhost:8000").rstrip("/")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".cache/evidence"
OUT.mkdir(parents=True, exist_ok=True)
RX = {"medicine": "Demo Tablet A", "dose": "1 tablet", "frequency": "twice daily",
      "timing": "after breakfast and after dinner", "duration": "5 days"}


def send(page, text):
    page.locator("#chat-input").fill(text)
    page.locator("#chat-input").press("Enter")


with sync_playwright() as p:
    browser = launch_browser(p)
    context = browser.new_context(viewport={"width": 390, "height": 844})
    context.add_init_script("""
      for (const name of ['SpeechRecognition','webkitSpeechRecognition','speechSynthesis'])
        Object.defineProperty(window,name,{value:undefined,configurable:true});
    """)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(BASE)
    page.locator('[data-lang="en"]').click()
    expect(page.locator("#mic")).to_be_disabled()
    expect(page.locator("#auto-speak")).to_be_disabled()
    expect(page.locator("#voice-note")).to_contain_text("Please type")
    # Real upload request: either actual OCR works or the documented manual fallback.
    page.locator("#image").set_input_files(ROOT / "web/sample-prescription.png")
    expect(page.locator("#preview")).to_be_visible()
    expect(page.locator("#edit")).to_be_enabled()
    if os.getenv("REQUIRE_OCR") == "1":
        expect(page.locator("#rx-medicine")).to_have_value("Demo Tablet A")
        expect(page.locator("#flag-medicine")).to_contain_text("OCR suggestion")
        print("PASS: native OCR through real upload API produced the expected sample medicine")
    page.locator("#edit").click()
    for key, value in RX.items():
        page.locator(f"#rx-{key}").fill(value)
    # Required comparison checkbox blocks submission.
    page.locator("#confirm").click()
    expect(page.locator("#review")).to_be_visible()
    expect(page.locator("#confirmed")).to_be_hidden()
    page.locator("#source-check").check()
    # Editing invalidates the user's earlier comparison.
    page.locator("#rx-dose").fill("2 tablets")
    expect(page.locator("#source-check")).not_to_be_checked()
    page.locator("#rx-dose").fill("1 tablet")  # Correct back to the source sample.
    page.locator("#source-check").check()
    page.locator("#confirm").click()
    expect(page.locator("#confirmed-values")).to_contain_text("1 tablet")
    expect(page.locator("#log")).to_contain_text("after breakfast and after dinner")
    send(page, "after breakfast")
    expect(page.locator("#understanding")).to_contain_text("Partially understood")
    send(page, "yes")
    expect(page.locator("#understanding")).to_contain_text("Needs clarification")
    send(page, "1 tablet twice daily after breakfast and dinner for 5 days")
    expect(page.locator("#understanding")).to_contain_text("Understood")
    expect(page.locator("#attempt-count")).to_have_text("3")
    expect(page.locator('[data-step="3"]')).to_have_attribute("aria-current", "step")
    page.locator("#assistance").check()
    expect(page.locator("#help-requested")).to_contain_text("no message has been sent")
    page.locator('[data-lang="hi"]').click()
    expect(page.locator("#log")).to_contain_text("1 गोली")
    expect(page.locator("#understanding")).to_contain_text("समझ लिया")
    page.locator('[data-lang="en"]').click()
    # Invalid new image does not destroy the verified session.
    page.locator("#image").set_input_files({"name": "bad.txt", "mimeType": "text/plain", "buffer": b"bad"})
    expect(page.locator("#rx-note")).to_contain_text("Image not loaded")
    expect(page.locator("#confirmed")).to_be_visible()
    page.locator("#make-reminder").click()
    page.locator("#time").fill("18:41")
    page.locator('#reminder-form button[type="submit"]').click()
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/api/reminders")) as saved:
        page.locator("#save-reminder").click()
    item = saved.value.json()
    row = page.locator(f'[data-reminder-id="{item["id"]}"]')
    try:
        expect(row).to_contain_text("18:41")
        row.locator('[data-action="complete"]').click()
        expect(row).to_contain_text("Checked in today")
        row.locator('[data-action="complete"]').click()
        expect(row).not_to_contain_text("Checked in today")
        row.locator('[data-action="edit"]').click()
        page.locator("#time").fill("20:15")
        page.locator('#reminder-form button[type="submit"]').click()
        page.locator("#save-reminder").click()
        expect(row).to_contain_text("20:15")
        page.screenshot(path=str(OUT / "mobile-journey.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # Failed update must not show a successful change.
        page.route("**/api/reminders/*", lambda route: route.abort() if route.request.method == "PATCH" else route.continue_())
        row.locator('[data-action="complete"]').click()
        expect(page.locator("#reminder-status")).to_contain_text("Could not complete")
        expect(row).not_to_contain_text("Checked in today")
        page.unroute("**/api/reminders/*")
        page.reload()
        expect(row).to_contain_text("20:15")
        row.locator('[data-action="delete"]').click()
        expect(row).to_have_count(0)
    finally:
        page.request.delete(f"{BASE}/api/reminders/{item['id']}")
    assert not errors, errors
    context.close()
    print("PASS: real API upload/manual fallback, correction, confirmation, three-level teach-back, language switch, caregiver, reminder CRUD/completion/reload, failure handling, mobile layout")

    # Successful extraction presentation test. This is a MOCKED OCR response,
    # not evidence that a Tesseract binary extracted this image.
    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    page = context.new_page()
    page.goto(BASE)
    page.locator('[data-lang="en"]').click()
    page.locator("#auto-speak").uncheck()
    page.route("**/api/ocr", lambda route: route.fulfill(json={
        "outcome": "candidates", "raw": "Medicine: Demo Tablet A", "fields": RX,
        "flags": {key: "candidate" for key in RX},
    }))
    page.locator("#image").set_input_files(ROOT / "web/sample-prescription.png")
    expect(page.locator("#rx-medicine")).to_have_value("Demo Tablet A")
    expect(page.locator("#flag-medicine")).to_contain_text("OCR suggestion")
    expect(page.locator("#confirmed")).to_be_hidden()
    page.locator("#source-check").check()
    page.locator("#confirm").click()
    expect(page.locator("#log")).to_contain_text("after breakfast")
    page.screenshot(path=str(OUT / "desktop-journey.png"), full_page=True)
    for width in (320, 768, 1440):
        page.set_viewport_size({"width": width, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    page.locator("#edit-confirmed").click()
    page.locator("#rx-medicine").fill("<img src=x onerror=window.injected=true>")
    page.locator("#rx-timing").fill("as needed")
    page.locator("#source-check").check()
    page.locator("#confirm").click()
    expect(page.locator("#understanding")).to_contain_text("Automatic checking is unavailable")
    expect(page.locator("#make-reminder")).to_be_visible()
    assert page.locator("#confirmed-values img").count() == 0
    assert page.evaluate("window.injected === undefined")
    context.close()
    print("PASS: simulated successful OCR presentation; unsupported timing abstention; literal text rendering; desktop/tablet/320px no horizontal overflow")

    # Simulated browser speech adapter: checks event wiring and locale only.
    # No microphone audio, external recognizer, audible TTS, or OS notification is verified.
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    context.add_init_script("""
      window.spoken = []; window.nextSpeech = ''; window.failSpeech = '';
      class Recognition {
        start() {
          window.recognitionLocale = this.lang;
          setTimeout(() => {
            this.onstart?.();
            if (window.failSpeech) return this.onerror?.({error: window.failSpeech});
            this.onresult?.({results: [Object.assign([{transcript: window.nextSpeech}], {isFinal:true})]});
            this.onend?.();
          },30);
        }
        stop() { this.onend?.(); }
        abort() { this.onend?.(); }
      }
      Object.defineProperty(window,'SpeechRecognition',{value:Recognition,configurable:true});
      Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}},configurable:true});
      Object.defineProperty(window,'speechSynthesis',{value:{
        getVoices:()=>[{name:"Test Hindi",lang:"hi-IN",voiceURI:"test-hi"},{name:"Test English",lang:"en-IN",voiceURI:"test-en"}], cancel:()=>{},
        speak:u=>{ window.spoken.push({text:u.text,lang:u.lang}); setTimeout(()=>{u.onstart?.();u.onend?.();},10); }
      },configurable:true});
    """)
    page = context.new_page()
    page.goto(BASE)
    page.locator('[data-lang="hi"]').click()
    page.locator("#demo").click()
    page.locator("#confirm").click()
    expect(page.locator("#log")).to_contain_text("नाश्ते के बाद")
    page.evaluate("window.nextSpeech='1 गोली दिन में 2 बार नाश्ते के बाद और रात के खाने के बाद 5 दिन तक'")
    page.locator("#mic").click()
    expect(page.locator("#understanding")).to_contain_text("समझ लिया")
    assert page.evaluate("window.recognitionLocale") == "hi-IN"
    assert page.evaluate("window.spoken.some(x=>x.lang==='hi-IN')")
    page.evaluate("window.failSpeech='not-allowed'")
    page.locator("#mic").click()
    expect(page.locator("#log")).to_contain_text("माइक की अनुमति बंद")
    expect(page.locator("#chat-input")).to_be_enabled()
    page.evaluate("window.failSpeech='network'")
    page.locator("#mic").click()
    expect(page.locator("#log")).to_contain_text("इंटरनेट जाँचें")
    context.close()
    print("PASS: SIMULATED speech events, hi-IN STT/TTS wiring, microphone denial and network error recovery. Physical voice NOT VERIFIED.")
    # Simulated Notification adapter: tests active-page scheduling/deduplication,
    # not actual OS notification delivery or background behavior.
    context = browser.new_context()
    context.add_init_script("""
      window.alerts = [];
      class Notice {
        static permission = 'default';
        static async requestPermission(){ this.permission='granted'; return 'granted'; }
        constructor(title,options){ window.alerts.push({title,body:options.body}); }
      }
      Object.defineProperty(window,'Notification',{value:Notice,configurable:true});
    """)
    page = context.new_page()
    page.clock.set_fixed_time(datetime(2026, 11, 30, 19, 0, tzinfo=timezone.utc))
    page.goto(BASE)
    page.locator('[data-lang="en"]').click()
    time = page.evaluate("new Date().toTimeString().slice(0,5)")
    item = page.request.post(f"{BASE}/api/reminders", data={"time":time,"demo":True,"confirmed":True}).json()
    try:
        page.reload()
        expect(page.locator(f'[data-reminder-id="{item["id"]}"]')).to_be_visible()
        page.bring_to_front()
        page.locator("#enable-notifications").click()
        expect(page.locator("#notification-status")).to_contain_text("not guaranteed")
        page.wait_for_function("window.alerts.length === 1")
        assert page.evaluate("window.alerts.length") == 1
        assert "Do not take" in page.evaluate("window.alerts[0].body")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert page.evaluate("window.alerts.length") == 1
    finally:
        page.request.delete(f"{BASE}/api/reminders/{item['id']}")
    context.close()
    print("PASS: SIMULATED active-page demo notification and duplicate prevention. OS delivery NOT VERIFIED.")
    browser.close()
