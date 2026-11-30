"""Cross-platform Docker acceptance, including OCR and container-recreation persistence.
Run from repo root: python tests/docker_acceptance.py
Requires Docker Compose v2. Leaves the app running; never removes the data volume.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://localhost:8000"


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, **kwargs)


def call(path, body=None, method=None):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(BASE + path, data=data, method=method,
                      headers={"Content-Type": "application/json"} if data else {})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read()) if response.status != 204 else None


def main():
    if not shutil.which("docker"):
        raise SystemExit("NOT VERIFIED: Docker executable not found. Install/start Docker Desktop (Compose v2).")
    compose("config", "--quiet")
    compose("up", "--build", "-d", "--wait")
    with urlopen(BASE, timeout=10) as response:
        assert b"Swastha Saathi" in response.read()
    compose("exec", "-T", "-e", "REQUIRE_OCR=1", "app", "python", "-",
            input=(ROOT / "tests/smoke.py").read_bytes())
    item = call("/api/reminders", {"time": "18:37", "demo": True, "confirmed": True})
    try:
        compose("down")  # No -v: keep reminders, then recreate container.
        compose("up", "-d", "--wait")
        assert item in call("/api/reminders"), "Check-in lost across container recreation"
    finally:
        # Delete only the exact reminder created by this script, never someone else's.
        try:
            call(f"/api/reminders/{item['id']}", method="DELETE")
        except Exception as exc:
            print(f"Cleanup incomplete for test reminder {item['id']}: {type(exc).__name__}", file=sys.stderr)
    print("PASS: Compose startup, main screen, strict OCR smoke, named-volume persistence")


if __name__ == "__main__":
    main()
