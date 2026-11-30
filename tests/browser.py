"""Playwright UI check. Disables recognition to exercise the real text fallback."""
import os

from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

BASE = os.getenv("BASE_URL", "http://localhost:8000")
with sync_playwright() as playwright:
    browser = launch_browser(playwright)
    context = browser.new_context(viewport={"width": 390, "height": 844})
    context.add_init_script("""
        for (const name of ['SpeechRecognition', 'webkitSpeechRecognition']) {
            Object.defineProperty(window, name, {value: undefined, configurable: true});
        }
    """)
    page = context.new_page()
    page.goto(BASE)
    expect(page.locator("h1")).to_have_text("Swastha Saathi")
    page.locator('[data-lang="en"]').click()
    expect(page.locator("#ai-status")).to_contain_text("AI API key not configured")
    expect(page.locator("#mic")).to_be_disabled()
    if page.locator("#auto-speak").is_enabled():
        page.locator("#auto-speak").uncheck()

    for lang, rendered in (
        ("en", "after breakfast and after dinner"),
        ("mix", "Nashte ke baad aur raat ke khane ke baad"),
        ("hi", "नाश्ते के बाद और रात के खाने के बाद"),
    ):
        page.locator(f'[data-lang="{lang}"]').click()
        expect(page.locator(f'[data-lang="{lang}"]')).to_have_attribute("aria-pressed", "true")
        page.locator("#demo").click()
        expect(page.locator("#demo-banner")).to_contain_text("NOT FOR MEDICAL TREATMENT")
        expect(page.locator("#rx-dose")).to_have_value("1 tablet")
        if lang == "hi":
            page.locator("#edit").click()
            page.locator("#rx-dose").fill("2 tablets")
        page.locator("#confirm").click()
        expect(page.locator("#log")).to_contain_text(rendered)
    expect(page.locator("#log")).to_contain_text("2 गोलियाँ")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    def send(text):
        field = page.locator("#chat-input")
        field.fill(text)
        field.press("Enter")

    pattern = "**/api/reply"
    page.route(pattern, lambda route: route.abort())
    send("नाश्ते से पहले")
    expect(page.locator("#log")).to_contain_text("जवाब की जाँच नहीं हुई")
    expect(page.locator("#make-reminder")).to_be_hidden()
    page.unroute(pattern)

    send("नाश्ते से पहले")
    expect(page.locator("#log")).to_contain_text("कोई बात नहीं")
    expect(page.locator("#log")).to_contain_text("नाश्ता खत्म")
    expect(page.locator("#make-reminder")).to_be_hidden()
    send("2 गोलियाँ दिन में 2 बार नाश्ते के बाद और रात के खाने के बाद 5 दिन तक")
    expect(page.locator("#make-reminder")).to_be_visible()

    page.locator("#make-reminder").click()
    page.locator("#time").fill("19:42")
    page.locator('#reminder-form button[type="submit"]').click()
    expect(page.locator("#pending-reminder")).to_contain_text("19:42")
    with page.expect_response(lambda res: res.url.endswith("/api/reminders") and res.request.method == "POST") as created:
        page.locator("#save-reminder").click()
    response = created.value
    assert response.status == 201
    reminder_id = response.json()["id"]
    row = page.locator(f'[data-reminder-id="{reminder_id}"]')
    try:
        expect(row).to_contain_text("19:42")
        page.reload()
        expect(row).to_be_visible()
        row.locator('[data-action="delete"]').click()
        expect(row).to_have_count(0)
    finally:
        # Isolated to the reminder this test created. A second DELETE may return 404.
        page.request.delete(f"{BASE}/api/reminders/{reminder_id}")
    browser.close()
print("Browser text-fallback journey passed. Real speech and notifications were not tested.")
