"""Optional axe-core browser audit. No claim of screen-reader/user certification.
First install: npm install --prefix .cache/qa --no-audit --no-fund axe-core
App must be running. AXE_PATH and CHROMIUM_PATH can override local tooling paths.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from browser_support import launch_browser

ROOT = Path(__file__).resolve().parents[1]
AXE = Path(os.getenv("AXE_PATH", str(ROOT / ".cache/qa/node_modules/axe-core/axe.min.js")))
if not AXE.exists():
    raise SystemExit("axe-core not installed: npm install --prefix .cache/qa --no-audit --no-fund axe-core")
OUT = ROOT / ".cache/evidence"
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = launch_browser(p)
    # Bypass CSP for audit-script injection only; normal journey tests retain CSP.
    context = browser.new_context(bypass_csp=True)
    page = context.new_page()
    page.goto(os.getenv("BASE_URL", "http://localhost:8000"))
    page.locator('[data-lang="en"]').click()
    page.locator("#auto-speak").uncheck()
    for state in ("welcome", "review", "confirmed", "understood", "assistance"):
        if state == "review":
            page.locator("#demo").click()
        if state == "confirmed":
            page.locator("#confirm").click()
        if state == "understood":
            page.locator("#chat-input").fill("1 tablet twice daily after breakfast and dinner for 5 days")
            page.locator("#chat-input").press("Enter")
            expect(page.locator("#understanding-panel")).to_have_attribute("data-result", "understood")
        if state == "assistance":
            page.locator("#assistance").check()
            expect(page.locator("#help-requested")).to_be_visible()
        # Measure actual visible button targets, not just their CSS declarations.
        assert page.locator("button:visible").evaluate_all("els=>els.every(el=>el.getBoundingClientRect().height>=44)")
        page.add_script_tag(path=str(AXE))
        result = page.evaluate("""async()=>await axe.run(document,{
          runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}
        })""")
        (OUT / f"axe-{state}.json").write_text(json.dumps(result, indent=2))
        assert not result["violations"], [(v["id"], v["impact"]) for v in result["violations"]]
        print(f"PASS: {state}: 0 detected axe violations")
    browser.close()
