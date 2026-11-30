"""Emergency UI tests. NEVER dial a real number or contact emergency services.
All activations are intercepted in-page before the tel: default action.
Actual phone dialer/call connection/ambulance dispatch are NOT verified.
"""
import os
from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv("BASE_URL", "http://localhost:8000")
COPY = {
    "en": ("Need an ambulance?", "Call 112", "does not book or dispatch", "do not make test calls"),
    "hi": ("एम्बुलेंस चाहिए?", "112 पर कॉल", "बुक या रवाना नहीं", "जाँचने के लिए कॉल न करें"),
    "mix": ("Ambulance chahiye?", "112 par call", "book ya dispatch nahi", "test call na karein"),
}
with sync_playwright() as p:
    browser = launch_browser(p)
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    # Abort status/OCR independently to verify emergency access during failed services.
    page.route("**/api/status", lambda route: route.fulfill(status=503, json={"detail": "unavailable"}))
    page.goto(BASE)
    page.locator("#auto-speak").uncheck()
    page.evaluate("""() => {
      window.emergencyActivations=0;
      document.querySelector('#emergency-call').addEventListener('click',event=>{
        event.preventDefault();window.emergencyActivations++;
      });
    }""")
    link = page.locator("#emergency-call")
    for lang, (heading, action, warning, no_test) in COPY.items():
        page.locator(f'[data-lang="{lang}"]').click()
        expect(page.locator("#emergency-head")).to_contain_text(heading)
        expect(link).to_contain_text(action)
        expect(link).to_have_attribute("href", "tel:112")
        expect(page.locator("#emergency-note")).to_contain_text(warning)
        expect(page.locator("#emergency-fallback")).to_contain_text(no_test)
        expect(link).to_be_visible()
    page.locator('[data-lang="en"]').click()
    expect(page.locator("#ai-status")).to_have_attribute("data-state", "error")
    link.focus();link.press("Enter")
    link.click()
    assert page.evaluate("window.emergencyActivations") == 2
    # Leave demo loading: emergency anchor must not be disabled by data-lock.
    page.route("**/api/demo", lambda route: None)
    page.locator("#demo").click()
    expect(page.locator("#state")).to_have_attribute("data-state", "processing")
    expect(link).to_have_attribute("href", "tel:112")
    assert link.get_attribute("aria-disabled") != "true"
    link.click()
    assert page.evaluate("window.emergencyActivations") == 3
    page.unroute("**/api/demo")
    for width in (320, 768, 1280):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert link.bounding_box()["height"] >= 44
    page.screenshot(path=".cache/evidence/emergency-dashboard.png", full_page=True)
    context.close()
    # Direct native link also works as markup without JavaScript, speech or API setup.
    context = browser.new_context(java_script_enabled=False)
    page = context.new_page();page.goto(BASE)
    expect(page.locator("#emergency-call")).to_have_attribute("href", "tel:112")
    expect(page.locator("#emergency-fallback")).to_contain_text("dial 112 manually")
    expect(page.locator("#emergency-call")).to_be_visible()
    context.close();browser.close()
    print("PASS emergency link: EN/HI/Hinglish, tel:112 target, honest non-dispatch wording, intercepted mouse/keyboard activation, busy/error/no-JS access, 320/tablet/desktop layout and touch target.")
    print("NOT VERIFIED: actual phone dialer/call connection/ambulance dispatch. No real emergency call made.")
