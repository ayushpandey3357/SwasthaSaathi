"""Release artifact checks; these do NOT prove container/browser/device behavior."""
from pathlib import Path
import re

import yaml
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def test_required_runtime_files_and_docker_consistency():
    for name in ("app.py", "engine.py", "teachback.py", "web/index.html", "web/app.js",
                 "web/copy.js", "web/style.css", "Dockerfile", "docker-compose.yml",
                 "requirements.txt", "constraints.txt", ".env.example"):
        assert (ROOT / name).is_file(), name
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
    service = compose["services"]["app"]
    assert service["build"] == "."
    assert service["environment"]["DB_PATH"] == "/data/reminders.sqlite3"
    assert service["environment"]["LLM_API_KEY"] == "${LLM_API_KEY:-}"
    assert "127.0.0.1:8000:8000" in service["ports"]
    assert "reminders:/data" in service["volumes"]
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert "COPY app.py engine.py teachback.py ./" in dockerfile
    assert "COPY requirements.txt constraints.txt ./" in dockerfile
    assert "COPY web ./web" in dockerfile
    assert "tesseract-ocr-eng tesseract-ocr-hin" in dockerfile
    assert "USER app" in dockerfile


def test_readme_setup_and_troubleshooting_contract():
    readme = (ROOT / "README.md").read_text()
    for phrase in ("## Prerequisites", "## Architecture and stack", "## Run locally",
                   "## Docker", "## Environment variables and keyless mode",
                   "## Troubleshooting", "docker compose up --build", "docker compose config",
                   "tesseract --list-langs", "Retry service check", "Clear Session",
                   "Microphone or audio", "Port 8000", "screen is blank"):
        assert phrase in readme, phrase
    # Every local Markdown link in the README must resolve in this checkout.
    for link in re.findall(r"\]\(([^)]+)\)", readme):
        if "://" not in link and not link.startswith("#"):
            assert (ROOT / link.split("#")[0]).is_file(), link


def test_pitch_pdf_and_three_minute_plan():
    pdf = PdfReader(ROOT / "docs/pitch-deck.pdf")
    assert len(pdf.pages) == 14
    text = " ".join(" ".join(page.extract_text() for page in pdf.pages).split())
    for phrase in ("THE PROBLEM", "USERS & REACH", "AI & VOICE DEPENDENCIES",
                   "COST & AVAILABILITY", "FIRST USERS", "LAUNCH & GROWTH",
                   "planning assumption", "tesseract", "browser", "not an LLM or clinical assessment"):
        assert phrase.casefold() in text.casefold(), phrase
    plan = (ROOT / "docs/demo-recording-plan.md").read_text()
    assert "2:35–3:00" in plan and "At most 3 minutes" in plan
    assert "not** been recorded or uploaded" in plan
