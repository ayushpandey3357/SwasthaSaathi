"""Run against a started keyless app. Exits nonzero on an assertion or HTTP failure."""
import io
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def call(path, body=None, *, method=None, code=200, media=None):
    if body is not None and media is None:
        media = "application/json"
        body = json.dumps(body).encode()
    req = Request(BASE + path, data=body, method=method, headers={"Content-Type": media} if media else {})
    try:
        response = urlopen(req, timeout=22)
    except HTTPError as exc:
        response = exc
    with response:
        actual_code = response.status
        data = response.read()
        if code is not None:
            assert actual_code == code, (path, actual_code, data)
        if not data:
            return None
        if "application/json" in response.headers.get("Content-Type", ""):
            if code is not None or actual_code == 200:
                return json.loads(data)
        # For non-JSON or when code=None, return (status, bytes) so caller can inspect.
        if code is None:
            return (actual_code, data)
        return data


assert b"Swastha Saathi" in call("/")
assert call("/healthz") == {"status": "ok"}
# Preview hosts must work, but unrelated Host headers must still be rejected.
for host, expected in (("8000-example.e2b.app", 200), ("untrusted.example", 400)):
    request = Request(BASE + "/healthz", headers={"Host": host})
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as exc:
        response = exc
    with response:
        assert response.status == expected, (host, response.status)
assert call("/api/status") == {"ai_configured": False}, "Run this suite without an AI key"
rx = call("/api/demo")
for lang, phrase in (
    ("en", "after breakfast and after dinner"),
    ("hi", "नाश्ते के बाद और रात के खाने के बाद"),
    ("mix", "Nashte ke baad aur raat ke khane ke baad"),
):
    result = call("/api/explain", {"rx": rx, "lang": lang, "demo": True, "confirmed": True})
    assert result["teach"] and result["source"] == "rules" and phrase in result["text"]

changed = {**rx, "dose": "2 tablets", "timing": "after meals"}
text = call("/api/explain", {"rx": changed, "lang": "en", "confirmed": True})["text"]
assert "2 tablets" in text and "after meals" in text
assert "breakfast" not in text and "dinner" not in text
result = call("/api/explain", {"rx": {**rx, "timing": "", "duration": ""}, "confirmed": True})
assert not result["teach"] and "Darj nahi hai" in result["text"]
call("/api/explain", {"rx": {**rx, "medicine": ""}, "confirmed": True}, code=422)
call("/api/explain", {"rx": rx}, code=422)
call("/api/explain", {"rx": rx, "confirmed": False}, code=422)


def turn(text, lang="hi", misses=0, phase="teach"):
    return call("/api/reply", {"rx": rx, "text": text, "lang": lang, "phase": phase, "misses": misses, "confirmed": True})


wrong = turn("नाश्ते से पहले")
assert wrong["verdict"] == "incorrect"
assert "नाश्ता खत्म" in wrong["text"] and "आपने क्या समझा" in wrong["text"]
for answer, lang in (
    ("1 गोली दिन में 2 बार नाश्ते के बाद और रात के खाने के बाद 5 दिन तक", "hi"),
    ("1 tablet twice daily after breakfast and after dinner for 5 days", "en"),
    ("1 goli din mein 2 baar nashte ke baad aur raat ke khane ke baad 5 din tak", "mix"),
):
    assert turn(answer, lang)["verdict"] == "correct"
assert turn("after breakfast", "en")["verdict"] == "incorrect"
for ambiguous in (
    "not after breakfast and after dinner",
    "after breakfast and after dinner and after lunch",
    "after breakfast and after dinner with three tablets",
):
    assert turn(ambiguous, "en")["understanding"] == "clarify"
assert "फार्मासिस्ट" in turn("पता नहीं", misses=1)["text"]
assert "5 दिन" in turn("कितने दिन", phase="chat")["text"]

for lang, text, verdict in [
    ("en", "I'll take it after breakfast and dinner.", "incorrect"),
    ("hi", "मैं यह दवा नाश्ता करने के बाद और रात को खाना खाने के बाद ले लूँगी।", "incorrect"),
    ("mix", "Main subah nashte ke baad aur dinner ke baad le lunga.", "incorrect"),
    ("mix", "breakfast se pehle", "incorrect"),
    ("en", "After breakfast and dinner?", "unclear"),
    ("en", "Not after breakfast and dinner.", "unclear"),
    ("en", "After breakfast and dinner with three tablets.", "unclear"),
]:
    assert turn(text, lang)["verdict"] == verdict, (lang, text)

for patch in [
    {"timing": "after breakfast"},
    {"frequency": "once daily"},
    {"duration": ""},
    {"timing": "after breakfast and after dinner?"},
]:
    result = call("/api/explain", {"rx": {**rx, **patch}, "confirmed": True})
    assert not result["teach"], patch

generic = call("/api/explain", {
    "rx": {**rx, "timing": "after meals"}, "lang": "en", "confirmed": True,
})
assert "after meals" in generic["text"]
assert "breakfast" not in generic["text"] and "dinner" not in generic["text"]

# --- OCR tests ---
# Bad image always returns 422 (image parsing happens before Tesseract is called).
call("/api/ocr", b"not an image", media="image/png", code=422)

# Build a synthetic prescription image.
image = Image.new("RGB", (1300, 480), "white")
draw = ImageDraw.Draw(image)
font = ImageFont.load_default(size=44)
for i, line in enumerate((
    "Medicine: Demo Tablet A", "Dose: 1 tablet", "Frequency: twice daily",
    "Timing: after breakfast and after dinner", "Duration: 5 days",
)):
    draw.text((36, 28 + 73 * i), line, fill="black", font=font)
output = io.BytesIO()
image.save(output, "PNG")

# Allow 503 on hosts where Tesseract is not installed (Windows dev).
# In Docker (always has Tesseract) this must return 200 with valid JSON.
ocr_result = call("/api/ocr", output.getvalue(), media="image/png", code=None)
if isinstance(ocr_result, dict):
    assert "fields" in ocr_result and "flags" in ocr_result and "outcome" in ocr_result, ocr_result
    if os.getenv("REQUIRE_OCR") == "1":
        assert ocr_result["outcome"] == "candidates", ocr_result
        assert ocr_result["fields"] == rx, "Required OCR must recover the complete labeled fictional sample"
    # If OCR found something, verify raw text has expected labels.
    if ocr_result["outcome"] == "candidates":
        assert "medicine" in ocr_result.get("raw", "").lower(), ocr_result
    print(f"OCR ran: outcome={ocr_result['outcome']}")
else:
    code_returned, body_returned = ocr_result
    assert code_returned == 503, f"Unexpected OCR status {code_returned}: {body_returned}"
    assert os.getenv("REQUIRE_OCR") != "1", "Docker must have working Tesseract OCR"
    print("OCR skipped: Tesseract unavailable locally; Docker verification must set REQUIRE_OCR=1")

# --- Reminders ---
before = call("/api/reminders")
call("/api/reminders", {"time": "19:10", "demo": True}, code=422)
call("/api/reminders", {"time": "29:10", "demo": True, "confirmed": True}, code=422)
assert call("/api/reminders") == before
saved = call("/api/reminders", {"time": "19:10", "demo": True, "confirmed": True}, code=201)
try:
    assert saved in call("/api/reminders")
finally:
    call(f"/api/reminders/{saved['id']}", method="DELETE", code=204)
assert saved not in call("/api/reminders")
print("API smoke checks passed.")
