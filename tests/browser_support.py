"""Use installed Playwright Chromium by default; allow a sandbox-provided binary."""
import os


def launch_browser(playwright):
    path = os.getenv("CHROMIUM_PATH")
    options = {"executable_path": path, "args": [
        "--no-sandbox", "--disable-dev-shm-usage", "--no-zygote",
    ]} if path else {}
    return playwright.chromium.launch(**options)
