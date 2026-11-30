"""Full API smoke test suite — run against a live keyless server."""
import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
results = []


def call(path, body=None, method=None, code=200, media=None):
    if body is not None and media is None:
        media = "application/json"
        body = json.dumps(body).encode()
    headers = {"Content-Type": media} if media else {}
    req = Request(BASE + path, data=body, method=method, headers=headers)
    try:
        response = urlopen(req, timeout=10)
    except HTTPError as exc:
        response = exc
    with response:
        status = response.status
        data = response.read()
        ok = status == code
        ct = response.headers.get("Content-Type", "")
        parsed = json.loads(data) if data and "application/json" in ct else data
        return ok, status, parsed


def check(name, passed, detail=""):
    results.append((name, passed, detail))


# === 1. Infrastructure ===
ok, _, data = call("/healthz")
check("Health check", ok, str(data))

ok, _, data = call("/api/status")
check("Status keyless", ok and data == {"ai_configured": False}, str(data))

# === 2. Demo prescription ===
ok, _, rx = call("/api/demo")
check("Demo prescription", ok and rx.get("medicine") == "Demo Tablet A", str(rx))

# === 3. Explain in all 3 languages ===
for lang, phrase in [
    ("en", "after breakfast and after dinner"),
    ("hi", "\u0928\u093e\u0936\u094d\u0924\u0947 \u0915\u0947 \u092c\u093e\u0926 \u0914\u0930 \u0930\u093e\u0924 \u0915\u0947 \u0916\u093e\u0928\u0947 \u0915\u0947 \u092c\u093e\u0926"),
    ("mix", "Nashte ke baad aur raat ke khane ke baad"),
]:
    ok, _, data = call("/api/explain", {"confirmed": True, "rx": rx, "lang": lang, "demo": True})
    passed = ok and data["teach"] and data["source"] == "rules" and phrase in data["text"]
    check(f"Explain {lang}", passed, f"teach={data.get('teach')} source={data.get('source')}")

# === 4. Missing fields disable teach-back ===
ok, _, data = call("/api/explain", {"confirmed": True, "rx": {**rx, "timing": "", "duration": ""}})
check("Missing fields no teach", ok and not data["teach"], f"teach={data.get('teach')}")
check("Missing fields show notice", "Darj nahi hai" in data.get("text", ""), "")

# === 5. Empty medicine rejects ===
ok, status, _ = call("/api/explain", {"confirmed": True, "rx": {**rx, "medicine": ""}}, code=422)
check("Empty medicine 422", ok, f"status={status}")

# === 6. SAFETY: 'after meals' stays 'after meals' ===
changed = {**rx, "timing": "after meals"}
ok, _, data = call("/api/explain", {"confirmed": True, "rx": changed, "lang": "en"})
text = data.get("text", "")
check("after meals not expanded", ok and "after meals" in text, "")
check("no breakfast invented", "breakfast" not in text, f"text contains breakfast: {'breakfast' in text}")
check("no dinner invented", "dinner" not in text, f"text contains dinner: {'dinner' in text}")

# === 7. SAFETY: 'after meals' teach-back accepts 'after meals' ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": changed, "text": "after meals", "lang": "en", "phase": "teach", "misses": 0})
check("after meals alone is partial", ok and data["understanding"] == "partial", data.get("understanding"))

# === 8. SAFETY: 'after meals' teach-back rejects 'after breakfast' ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": changed, "text": "after breakfast", "lang": "en", "phase": "teach", "misses": 0})
check("after meals rejects breakfast", ok and data["verdict"] != "correct", data.get("verdict"))

# === 9. Incorrect teach-back (before breakfast for demo) ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": "\u0928\u093e\u0936\u094d\u0924\u0947 \u0938\u0947 \u092a\u0939\u0932\u0947", "lang": "hi", "phase": "teach", "misses": 0})
check("Wrong answer (before breakfast)", ok and data["verdict"] == "incorrect",  data.get("verdict"))
check("Gentle correction shown", "\u0928\u093e\u0936\u094d\u0924\u093e \u0916\u0924\u094d\u092e" in data.get("text", ""), "")

# === 10. Correct teach-back all languages ===
for answer, lang in [
    ("\u0928\u093e\u0936\u094d\u0924\u0947 \u0915\u0947 \u092c\u093e\u0926 \u0914\u0930 \u0930\u093e\u0924 \u0915\u0947 \u0916\u093e\u0928\u0947 \u0915\u0947 \u092c\u093e\u0926", "hi"),
    ("after breakfast and after dinner", "en"),
    ("nashte ke baad aur raat ke khane ke baad", "mix"),
]:
    ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": answer, "lang": lang, "phase": "teach", "misses": 0})
    check(f"Timing alone is partial {lang}", ok and data["understanding"] == "partial", data.get("understanding"))

# === 11. Partial answer ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": "after breakfast", "lang": "en", "phase": "teach", "misses": 0})
check("Partial (breakfast only)", ok and data["verdict"] == "incorrect", data.get("verdict"))

# === 12. Ambiguous / extra words → unclear ===
for text in [
    "not after breakfast and after dinner",
    "after breakfast and after dinner and after lunch",
    "after breakfast and after dinner with three tablets",
]:
    ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": text, "lang": "en", "phase": "teach", "misses": 0})
    check(f"Unclear: {text[:42]}", ok and data["understanding"] == "clarify", data.get("understanding"))

# === 13. Escalation on second miss ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": "\u092a\u0924\u093e \u0928\u0939\u0940\u0902", "lang": "hi", "phase": "teach", "misses": 1})
check("Escalation miss=1", ok and "\u092b\u093e\u0930\u094d\u092e\u093e\u0938\u093f\u0938\u094d\u091f" in data.get("text", ""), "")

# === 14. FAQ in chat phase ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": "\u0915\u093f\u0924\u0928\u0947 \u0926\u093f\u0928", "lang": "hi", "phase": "chat", "misses": 0})
check("FAQ duration", ok and "5 \u0926\u093f\u0928" in data.get("text", ""), data.get("verdict"))

# === 15. Boundary in chat ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": "can I skip a dose", "lang": "en", "phase": "chat", "misses": 0})
check("Boundary chat", ok and data["verdict"] == "information" and "doctor or pharmacist" in data.get("text", ""), data.get("verdict"))

# === 16. Negation test: "pehle nahi, baad" ===
ok, _, data = call("/api/reply", {"confirmed": True, "rx": rx, "text": "pehle nahi, khane ke baad", "lang": "mix", "phase": "teach", "misses": 0})
check("Negation 'pehle nahi khane ke baad'", ok and data.get("understanding") == "clarify", f"verdict={data.get('verdict')} (expected unclear—negation unrecognized)")

# === 17. Reminder CRUD ===
ok, _, before = call("/api/reminders")
check("List reminders", ok, f"{len(before)} existing")

ok, status, _ = call("/api/reminders", {"time": "19:10", "demo": True}, code=422)
check("Reminder without confirmed 422", ok, f"status={status}")

ok, status, _ = call("/api/reminders", {"time": "29:10", "demo": True, "confirmed": True}, code=422)
check("Reminder invalid time 422", ok, f"status={status}")

ok, _, saved = call("/api/reminders", {"time": "07:30", "demo": True, "confirmed": True}, code=201)
check("Save reminder 201", ok and saved.get("time") == "07:30", str(saved))

ok, _, after = call("/api/reminders")
found = any(r["id"] == saved["id"] for r in after)
check("Reminder in list", ok and found, f"found={found}")

ok, status, _ = call(f"/api/reminders/{saved['id']}", method="DELETE", code=204)
check("Delete reminder 204", ok, f"status={status}")

ok, _, final = call("/api/reminders")
gone = not any(r["id"] == saved["id"] for r in final)
check("Reminder gone after delete", ok and gone, f"gone={gone}")

ok, status, _ = call("/api/reminders/999999", method="DELETE", code=404)
check("Delete nonexistent 404", ok, f"status={status}")

# === 18. OCR validation ===
ok, status, _ = call("/api/ocr", b"not an image", media="image/png", code=422)
check("OCR invalid image 422", ok, f"status={status}")

ok, status, _ = call("/api/ocr", b"hello", media="text/plain", code=415)
check("OCR wrong content-type 415", ok, f"status={status}")

# === 19. Index page ===
ok, _, data = call("/")
check("Index HTML", ok and b"Swastha Saathi" in data, "")

# === Print results ===
print()
passed_count = sum(1 for _, ok, _ in results if ok)
total = len(results)
for name, ok, detail in results:
    mark = "PASS" if ok else "FAIL"
    print(f"  {mark} | {name} | {detail}")
print(f"\n{passed_count}/{total} passed")

# A failing suite must fail CI and shell verification, not merely print FAIL.
sys.exit(0 if passed_count == total else 1)
