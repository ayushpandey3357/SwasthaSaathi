"""Browser voice-selection and Hindi-script tests. Speech is SIMULATED, not audible.
Run against a restarted app: python tests/voices.py
"""
import os
from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv("BASE_URL", "http://localhost:8000")
ADAPTER = """
localStorage.setItem('ss-language','mix');
window.spoken=[];window.cancels=0;window.voiceError=false;
window.testVoices=[
 {name:'English Default',lang:'en-IN',voiceURI:'en-1'},
 {name:'Hindi One',lang:'hi-IN',voiceURI:'hi-1'},
 {name:'Hindi Two',lang:'hi-IN',voiceURI:'hi-2'}
];
window.testSynth=new EventTarget();
Object.assign(window.testSynth,{
 getVoices(){if(window.voiceError)throw new Error('voice enumeration unavailable');return window.testVoices},
 cancel(){window.cancels++},
 speak(u){window.spoken.push({text:u.text,lang:u.lang,voice:u.voice?.voiceURI});u.onstart?.();queueMicrotask(()=>u.onend?.())}
});
Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}},configurable:true});
      Object.defineProperty(window,'speechSynthesis',{value:window.testSynth,configurable:true});
"""

with sync_playwright() as p:
    browser = launch_browser(p)
    context = browser.new_context(viewport={"width": 390, "height": 900})
    context.add_init_script(ADAPTER)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE)
    page.locator("#auto-speak").uncheck()
    expect(page.locator("#speech-voice option")).to_have_count(2)
    assert "English Default" not in page.locator("#speech-voice").inner_text()
    page.locator("#speech-voice").select_option("hi-2")
    page.locator("#test-voice").click()
    page.wait_for_function("() => window.spoken.length > 0")
    assert page.evaluate("window.spoken.at(-1).voice") == "hi-2"
    assert page.evaluate("window.spoken.some(x=>x.text.includes('नमस्ते'))")
    page.reload()
    expect(page.locator("#speech-voice")).to_have_value("hi-2")
    page.locator("#auto-speak").uncheck()
    page.locator("#demo").click(); page.locator("#confirm").click()
    expect(page.locator("#log")).to_contain_text("Nashte ke baad")
    page.locator("#log .entry.assistant").last.locator("button").click()
    page.wait_for_function("() => window.spoken.some(x=>x.text.includes('नाश्ते के बाद'))")
    assert not page.evaluate("window.spoken.some(x=>x.text.includes('Nashte ke baad'))")
    page.locator("#chat-input").fill("how long");page.locator("#chat-input").press("Enter")
    expect(page.locator("#chat-input")).to_be_enabled()
    expect(page.locator("#log .entry.assistant").last).to_contain_text("5 din")
    page.locator("#log .entry.assistant").last.locator("button").click()
    page.wait_for_function("() => window.spoken.some(x=>x.text.includes('5 दिन'))")
    # Historical Read aloud buttons keep their original speech text and locale.
    page.locator('[data-lang="en"]').click()
    expect(page.locator("#speech-voice")).to_have_value("en-1")
    expect(page.locator("#chat-input")).to_be_enabled()
    page.locator("#log .entry.assistant").nth(1).locator("button").click()
    page.wait_for_function("() => window.spoken.at(-1).lang==='hi-IN'")
    assert page.evaluate("window.spoken.at(-1).voice") == "hi-2"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    context.close()
    print("PASS SIMULATED: Hindi-only choices, selection/persistence, Devanagari welcome/explanation/FAQ, English switching and historical playback. Audible quality NOT VERIFIED.")

    for mode in ("empty", "english-only", "throws"):
        context = browser.new_context()
        context.add_init_script(ADAPTER)
        context.add_init_script({
            "empty": "window.testVoices=[]",
            "english-only": "window.testVoices=window.testVoices.filter(v=>v.lang==='en-IN')",
            "throws": "window.voiceError=true",
        }[mode])
        page = context.new_page();page.goto(BASE)
        expect(page.locator("#speech-voice")).to_be_disabled()
        page.locator("#read-welcome").click()
        expect(page.locator("#state")).to_have_attribute("data-state", "error", timeout=8000)
        assert page.evaluate("window.spoken.length") == 0
        expect(page.locator("#audio-note")).not_to_be_empty()
        expect(page.locator("#chat-input")).to_be_enabled()
        context.close()
        print(f"PASS SIMULATED {mode}: explicit unavailable message, no default English fallback, text usable")

    context = browser.new_context()
    context.add_init_script(ADAPTER)
    context.add_init_script("window.testVoices=[];localStorage.setItem('ss-language','hi')")
    page = context.new_page();page.goto(BASE)
    page.locator("#auto-speak").uncheck()
    page.locator("#read-welcome").click()
    page.evaluate("""window.testVoices=[{name:'Late Hindi',lang:'hi-IN',voiceURI:'late-hi'}];
       window.testSynth.dispatchEvent(new Event('voiceschanged'))""")
    expect(page.locator("#speech-voice")).to_have_value("late-hi")
    page.wait_for_function("() => window.spoken.length>0")
    assert page.evaluate("window.spoken[0].voice") == "late-hi"
    # Stop cancels delayed playback too, not just already-started utterances.
    page.evaluate("window.spoken=[];window.testVoices=[]")
    page.locator("#read-welcome").click();page.locator("#stop-audio").click()
    page.evaluate("window.testVoices=[{name:'Hindi',lang:'hi-IN',voiceURI:'late-hi'}]")
    page.wait_for_timeout(1400)
    assert page.evaluate("window.spoken.length") == 0
    context.close();browser.close()
    print("PASS SIMULATED delayed voiceschanged and cancellation while loading. No microphone/physical audio verified.")
