"""Focused QA recheck. Real APIs except explicitly simulated status/speech/notification adapters.
Physical microphone, actual recognizer accuracy, audible TTS and OS delivery are NOT verified.
"""
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv("BASE_URL", "http://localhost:8000")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".cache/evidence"
OUT.mkdir(parents=True, exist_ok=True)
FULL = {
    "en": "I will take 1 tablet twice daily after breakfast and dinner for 5 days",
    "hi": "मैं 1 गोली दिन में 2 बार नाश्ते के बाद और रात के खाने के बाद 5 दिन तक लूँगा",
    "mix": "Main 1 goli din mein 2 baar nashte ke baad aur raat ke khane ke baad 5 din tak lunga",
}
LABELS = {"en": "Understood", "hi": "समझ लिया", "mix": "Samajh liya"}
NO_VOICE = """
for(const name of ['SpeechRecognition','webkitSpeechRecognition','speechSynthesis'])
 Object.defineProperty(window,name,{value:undefined,configurable:true});
"""


def send(page, text):
    page.locator("#chat-input").fill(text)
    page.locator("#chat-input").press("Enter")


with sync_playwright() as p:
    browser = launch_browser(p)
    # Complete real-API demo journey in every language, including local summary/reset.
    for lang in FULL:
        context = browser.new_context(viewport={"width": 390 if lang == "hi" else 1280, "height": 950})
        context.add_init_script(NO_VOICE)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BASE)
        page.locator(f'[data-lang="{lang}"]').click()
        page.locator("#demo").click()  # Prefilled fiction, explicitly NOT OCR.
        page.locator("#edit").click()
        page.locator("#rx-dose").fill("2 tablets")
        page.locator("#rx-dose").fill("1 tablet")  # Compare/correct to fictional source.
        page.locator("#confirm").click()
        expect(page.locator("#retry-teach")).to_be_visible()
        send(page, {"en": "how long", "hi": "कितने दिन", "mix": "kitne din"}[lang])
        expect(page.locator("#chat-input")).to_be_enabled()
        expect(page.locator("#log")).to_contain_text("5")
        expect(page.locator("#attempt-count")).to_have_text("0")
        send(page, "after breakfast and dinner")
        expect(page.locator('#coverage-list [data-coverage="dose"]')).to_have_attribute("data-result", "missing")
        expect(page.locator("#understanding-panel")).to_have_attribute("data-result", "partial")
        send(page, FULL[lang].replace("1", "2", 1))
        expect(page.locator("#understanding-panel")).to_have_attribute("data-result", "clarify")
        page.locator("#retry-teach").click()
        expect(page.locator("#coverage-list dt")).to_have_count(0)
        send(page, FULL[lang])
        expect(page.locator("#understanding")).to_contain_text(LABELS[lang])
        expect(page.locator('#coverage-list [data-result="matched"]')).to_have_count(4)
        page.locator("#make-reminder").click()
        page.locator("#time").fill("17:23")
        page.locator('#reminder-form button[type="submit"]').click()
        with page.expect_response(lambda r: r.url.endswith("/api/reminders") and r.request.method == "POST") as created:
            page.locator("#save-reminder").click()
        item = created.value.json()
        row = page.locator(f'[data-reminder-id="{item["id"]}"]')
        try:
            page.locator("#assistance").check()
            expect(page.locator("#help-requested")).to_be_visible()
            summary = page.locator("#caregiver-summary").inner_text()
            page.locator("#assistance").uncheck()
            assert page.locator("#caregiver-summary").inner_text() != summary
            page.locator("#assistance").check()
            expect(page.locator("#attempt-count")).to_have_text("3")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(OUT / f"recheck-{lang}.png"), full_page=True)
            page.locator(".caregiver details summary").click()
            page.once("dialog", lambda dialog: dialog.accept())
            page.locator("#reset").click()
            expect(page.locator("#confirmed")).to_be_hidden()
            expect(page.locator("#coverage-list dt")).to_have_count(0)
            expect(page.locator("#attempt-count")).to_have_text("0")
            expect(page.locator("#assistance")).not_to_be_checked()
            expect(page.locator("#help-requested")).to_be_hidden()
            expect(row).to_be_visible()  # Reset deliberately retains saved check-ins.
            row.locator('[data-action="delete"]').click()
            expect(row).to_have_count(0)
        finally:
            page.request.delete(f"{BASE}/api/reminders/{item['id']}")
        assert not errors, errors
        context.close()
        print(f"PASS real API demo journey {lang}: correction, FAQ, partial/conflict/retry/full teach-back, reminder, assistance/summary, reset with reminder retention")

    # Explicit configuration lifecycle branches. Configured response is SIMULATED,
    # not a successful call to an actual cloud model/provider.
    context = browser.new_context()
    context.add_init_script(NO_VOICE)
    page = context.new_page()
    held = []
    page.route("**/api/status", lambda route: held.append(route))
    page.goto(BASE)
    page.locator('[data-lang="en"]').click()
    expect(page.locator("#ai-status")).to_have_attribute("data-state", "loading")
    expect(page.locator("#retry-status")).to_be_disabled()
    page.wait_for_timeout(50)
    held[0].fulfill(json={"ai_configured": False})
    expect(page.locator("#ai-status")).to_have_attribute("data-state", "keyless")
    page.unroute("**/api/status")
    for body, expected in [({"ai_configured": True}, "configured"), ({"unexpected": True}, "error")]:
        page.route("**/api/status", lambda route, _request, body=body: route.fulfill(json=body))
        page.locator("#retry-status").click()
        expect(page.locator("#ai-status")).to_have_attribute("data-state", expected)
        page.unroute("**/api/status")
    page.route("**/api/status", lambda route: route.fulfill(status=503, json={"detail":"unavailable"}))
    page.locator("#retry-status").click()
    expect(page.locator("#ai-status")).to_have_attribute("data-state", "error")
    expect(page.locator("#retry-status")).to_be_enabled()
    page.unroute("**/api/status")
    page.route("**/api/status", lambda route: None)  # Hold until app's real AbortController timeout.
    page.locator("#retry-status").click()
    expect(page.locator("#ai-status")).to_contain_text("timed out", timeout=12000)
    expect(page.locator("#ai-status")).to_have_attribute("aria-busy", "false")
    page.unroute("**/api/status")
    page.locator("#retry-status").click()
    expect(page.locator("#ai-status")).to_have_attribute("data-state", "keyless")
    page.locator("#demo").click()
    expect(page.locator("#rx-medicine")).to_have_value("Demo Tablet A")
    context.close()
    print("PASS status lifecycle: loading, simulated configured, keyless, malformed, 503, actual 8.5s timeout, retry recovery and usable demo")

    # Real OCR uploads separately from the prefilled fictional demo.
    context = browser.new_context()
    context.add_init_script(NO_VOICE)
    page = context.new_page()
    page.goto(BASE)
    page.locator('[data-lang="en"]').click()
    for sample in ("sample-prescription.png", "sample-prescription-hi.png"):
        with page.expect_file_chooser() as chooser:
            page.locator("#upload" if sample == "sample-prescription.png" else "#upload-again").click()
        chooser.value.set_files(ROOT / "web" / sample)
        expect(page.locator("#edit")).to_be_enabled()
        if os.getenv("REQUIRE_OCR") == "1":
            expect(page.locator("#flag-medicine")).to_contain_text("OCR suggestion")
            assert page.locator("#rx-medicine").input_value()
        expect(page.locator("#confirmed")).to_be_hidden()
        page.locator("#image").set_input_files([])  # Empty selection must preserve review.
        expect(page.locator("#review")).to_be_visible()
    page.locator("#image").set_input_files({"name":"large.png","mimeType":"image/png","buffer":b'x'*(8*1024*1024+1)})
    expect(page.locator("#rx-note")).to_contain_text("Image not loaded")
    page.locator("#image").set_input_files({"name":"invalid.png","mimeType":"image/png","buffer":b'not a picture'})
    expect(page.locator("#rx-note")).to_contain_text("Could not read")
    page.route("**/api/ocr", lambda route: route.fulfill(status=503,json={"detail":"OCR unavailable"}))
    page.locator("#image").set_input_files(ROOT / "web/sample-prescription.png")
    expect(page.locator("#rx-note")).to_contain_text("OCR unavailable")
    expect(page.locator("#rx-medicine")).to_be_editable()
    expect(page.locator("#rx-medicine")).to_have_value("")
    page.locator("#manual").click()
    expect(page.locator("#rx-medicine")).to_have_value("")
    page.locator("#rx-medicine").fill("Demo Tablet A")
    page.locator("#source-check").check()
    page.locator("#confirm").click()
    expect(page.locator("#understanding-panel")).to_have_attribute("data-result", "unsupported")
    expect(page.locator("#confirmed-values")).to_contain_text("Not recorded")
    context.close()
    print("PASS actual English/Hindi upload buttons, empty selection, invalid/oversized upload, simulated OCR failure and manual incomplete-source abstention")

    # Speech adapter tests, not physical audio/accuracy tests.
    for lang in FULL:
        context = browser.new_context()
        context.add_init_script("""
          window.speechMode='success';window.nextAnswer='';window.spoken=[];window.cancelled=0;
          class Recognition {
            start(){window.sttLocale=this.lang;setTimeout(()=>{
              this.onstart?.();
              if(window.speechMode==='hang')return;
              if(window.speechMode==='empty'){this.onend?.();return;}
              if(window.speechMode==='success'||window.speechMode==='error-after-final')
                this.onresult?.({results:[Object.assign([{transcript:window.nextAnswer}],{isFinal:true})]});
              if(window.speechMode!=='success')this.onerror?.({error:window.speechMode==='error-after-final'?'network':window.speechMode});
              this.onend?.();
            },10)}
            abort(){this.onend?.()} stop(){this.onend?.()}
          }
          Object.defineProperty(window,'SpeechRecognition',{value:Recognition,configurable:true});
          Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}},configurable:true});
      Object.defineProperty(window,'speechSynthesis',{value:{
            getVoices:()=>[{name:"Test Hindi",lang:"hi-IN",voiceURI:"test-hi"},{name:"Test English",lang:"en-IN",voiceURI:"test-en"}],cancel:()=>{window.cancelled++},
            speak:u=>{window.spoken.push({text:u.text,lang:u.lang});u.onstart?.()}
          },configurable:true});
        """)
        page = context.new_page()
        page.goto(BASE)
        page.locator(f'[data-lang="{lang}"]').click()
        page.locator("#auto-speak").uncheck()
        page.locator("#read-welcome").click()
        expect(page.locator("#state")).to_have_attribute("data-state", "speaking")
        assert page.evaluate("window.spoken.at(-1).lang") == ("en-IN" if lang == "en" else "hi-IN")
        before = page.evaluate("window.cancelled")
        page.locator("#stop-audio").click()
        expect(page.locator("#state")).to_have_attribute("data-state", "ready")
        assert page.evaluate("window.cancelled") > before
        page.locator("#demo").click(); page.locator("#confirm").click()
        page.evaluate("value=>window.nextAnswer=value", FULL[lang])
        # A transcript followed by a recognition error must not be evaluated.
        for mode in ("empty", "not-allowed", "audio-capture", "network", "no-speech", "error-after-final"):
            page.evaluate("mode=>window.speechMode=mode",mode)
            page.locator("#chat-mic").click()
            expect(page.locator("#state")).to_have_attribute("data-state", "error")
            expect(page.locator("#chat-input")).to_be_enabled()
            expect(page.locator("#attempt-count")).to_have_text("0")
        page.evaluate("window.speechMode='success'")
        page.locator("#chat-mic").click()
        expect(page.locator("#understanding-panel")).to_have_attribute("data-result", "understood")
        assert page.evaluate("window.sttLocale") == ("en-IN" if lang == "en" else "hi-IN")
        # Stop listening must not overwrite synchronous onend recovery.
        page.evaluate("window.speechMode='hang'")
        page.locator("#mic").click()
        page.locator("#mic").click()
        expect(page.locator("#state")).to_have_attribute("data-state", "error")
        # Watchdog returns control when recognition never finishes.
        page.clock.install()
        page.evaluate("window.speechMode='hang'")
        page.locator("#mic").click()
        page.clock.fast_forward(26000)
        expect(page.locator("#chat-input")).to_be_enabled()
        context.close()
        print(f"PASS SIMULATED speech {lang}: locale, TTS/stop, success, denial, empty final, errors, errored-fragment rejection and watchdog. Physical voice NOT VERIFIED")

    for mode in ("denied", "unsupported"):
        context = browser.new_context()
        context.add_init_script(NO_VOICE)
        context.add_init_script("Object.defineProperty(window,'Notification',{value:undefined,configurable:true})" if mode == "unsupported" else """
          class N {static permission='denied';static async requestPermission(){return 'denied'}}
          Object.defineProperty(window,'Notification',{value:N,configurable:true});
        """)
        page = context.new_page(); errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.goto(BASE);page.locator('[data-lang="en"]').click()
        expect(page.locator("#notification-status")).to_contain_text("unavailable or blocked")
        expect(page.locator("#enable-notifications")).to_be_disabled()
        expect(page.locator("#mic")).to_be_disabled()
        expect(page.locator("#chat-input")).to_be_enabled()
        assert not errors,errors
        context.close()
        print(f"PASS SIMULATED notifications {mode}: clear status, safe disabled control, text flow usable")
    browser.close()
