#!/usr/bin/env bash
set -eu

# Deliberately fail if the target already exists.
mkdir swastha-saathi-reference
cd swastha-saathi-reference
mkdir web tests

cat > requirements.txt <<'EOF'
fastapi>=0.115.12,<1
pydantic>=2.9,<3
uvicorn>=0.34.2,<1
Pillow>=11.3,<13
EOF

cat > engine.py <<'PY'
"""Conservative read-back and teach-back. No dosing decisions are made here."""
import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["en", "hi", "mix"]
LANG_INDEX = {"en": 0, "hi": 1, "mix": 2}
FIELDS = ("medicine", "dose", "frequency", "timing", "duration")


class Prescription(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    medicine: str = Field(min_length=1, max_length=180)
    dose: str = Field(default="", max_length=180)
    frequency: str = Field(default="", max_length=180)
    timing: str = Field(default="", max_length=180)
    duration: str = Field(default="", max_length=180)


DEMO = Prescription(
    medicine="Demo Tablet A",
    dose="1 tablet",
    frequency="twice daily",
    timing="after breakfast and after dinner",
    duration="5 days",
)

LABELS = {
    "medicine": ("Medicine", "दवा का नाम", "Dawa ka naam"),
    "dose": ("Amount each time", "हर बार की मात्रा", "Har baar ki matra"),
    "frequency": ("How often", "दिन में कितनी बार", "Kitni baar"),
    "timing": ("When", "कब", "Kab"),
    "duration": ("For how long", "कितने दिन", "Kitne din"),
}

WORDS = {
    "dose": {
        "1 tablet": ("1 tablet", "1 गोली", "1 goli"),
        "2 tablets": ("2 tablets", "2 गोलियाँ", "2 goliyan"),
        "1 capsule": ("1 capsule", "1 कैप्सूल", "1 capsule"),
    },
    "frequency": {
        "once daily": ("1 time a day", "दिन में 1 बार", "Din mein 1 baar"),
        "twice daily": ("2 times a day", "दिन में 2 बार", "Din mein 2 baar"),
        "three times daily": ("3 times a day", "दिन में 3 बार", "Din mein 3 baar"),
    },
    "timing": {
        "after breakfast and after dinner": (
            "after breakfast and after dinner",
            "नाश्ते के बाद और रात के खाने के बाद",
            "Nashte ke baad aur raat ke khane ke baad",
        ),
        "after breakfast": ("after breakfast", "नाश्ते के बाद", "Nashte ke baad"),
        "after dinner": ("after dinner", "रात के खाने के बाद", "Raat ke khane ke baad"),
        "after meals": ("after meals", "खाने के बाद", "Khane ke baad"),
    },
}

INTRO = (
    "Here is what you confirmed from the prescription:",
    "आपने पर्ची में यह जानकारी सही बताई है:",
    "Aapne parchi ki yeh jaankari sahi batayi hai:",
)
WARM_INTRO = (
    "Let's read the instructions you confirmed, one line at a time.",
    "आइए, पर्ची की पुष्टि की हुई बातें एक-एक करके पढ़ते हैं।",
    "Aaiye, aapki confirm ki hui baatein ek-ek karke padhte hain.",
)
NOT_WRITTEN = ("Not recorded", "दर्ज नहीं है", "Darj nahi hai")
VERIFY = (
    "Check any missing or unclear details with your doctor or pharmacist. Do not guess.",
    "जो बात दर्ज नहीं है या साफ़ नहीं है, उसे डॉक्टर या फार्मासिस्ट से पूछें। अंदाज़ा न लगाएँ।",
    "Jo baat darj nahi hai ya saaf nahi hai, doctor ya pharmacist se poochhein. Andaaza na lagayen.",
)
QUOTED = (
    "Quoted wording is copied as written, not interpreted.",
    "उद्धरण में लिखे शब्द पर्ची से वैसे ही लिए गए हैं। उनका अर्थ नहीं लगाया गया है।",
    "Quotes mein parchi ke asli shabd hain. Unka matlab assume nahi kiya gaya hai.",
)
ASK = (
    "Now tell me: when will you take this medicine?",
    "अब मुझे बताइए, आप यह दवा कब लेंगे?",
    "Ab mujhe bataiye, aap yeh medicine kab lenge?",
)
NO_AUTO_CHECK = (
    "I can't reliably check this timing with automatic teach-back. Review it with a caregiver, doctor, or pharmacist.",
    "मैं इस समय की जानकारी अपने आप भरोसे से जाँच नहीं सकता। इसे देखभाल करने वाले, डॉक्टर या फार्मासिस्ट के साथ जाँचें।",
    "Main is timing ko apne aap bharose se check nahi kar sakta. Caregiver, doctor ya pharmacist ke saath check karein.",
)
CORRECT = (
    "You matched the written timing. Would you like to save a check-in reminder?",
    "आपने पर्ची का समय सही बताया। क्या आप एक रिमाइंडर सहेजना चाहेंगे?",
    "Aapne parchi ka samay sahi bataya. Kya aap ek reminder save karna chahenge?",
)
INCORRECT = (
    "That's okay. Let's go over the written timing again, more simply.",
    "कोई बात नहीं। मैं आपको दोबारा आसान तरीके से समझाता हूँ।",
    "Koi baat nahi. Main aapko dobara aasaan tarike se samjhata hoon.",
)
UNCLEAR = (
    "I couldn't match that answer to the timing on the prescription. Could you say or type it again?",
    "मैं आपके जवाब को पर्ची के समय से मिला नहीं पाया। कृपया फिर से बोलें या लिखें।",
    "Main aapka jawab parchi ke samay se mila nahi paya. Kripya dobara boliye ya likhiye.",
)
GET_HELP = (
    "If it's still unclear, pause and check with a caregiver, doctor, or pharmacist.",
    "अगर अब भी साफ़ न हो, तो रुकें और देखभाल करने वाले, डॉक्टर या फार्मासिस्ट से पूछें।",
    "Agar ab bhi saaf nahi hai, ruk kar caregiver, doctor ya pharmacist se poochhein.",
)
BOUNDARY = (
    "I can read back what you confirmed, not advise on changing a dose, missed doses, or which medicine to take. For that, ask your doctor or pharmacist.",
    "मैं पुष्टि की हुई पर्ची पढ़ सकता हूँ, लेकिन छूटी हुई खुराक, खुराक बदलने या कौन-सी दवा लें, इसकी सलाह नहीं दे सकता। डॉक्टर या फार्मासिस्ट से पूछें।",
    "Main confirm ki hui parchi padh sakta hoon, par chhooti dose, dose badalne, ya kaunsi dawa leni hai, iski salah nahi de sakta. Doctor ya pharmacist se poochhein.",
)
PAIR_RETRY = (
    "Wait until breakfast is over. The other time is after dinner is over.",
    "पहले नाश्ता खत्म होने दें। दूसरी बार रात का खाना खत्म होने के बाद।",
    "Pehle nashta khatam hone dein. Doosri baar raat ka khana khatam hone ke baad.",
)

TIMING_TARGETS = {
    "after breakfast and after dinner": ("ab", "ad"),
    "after breakfast": ("ab",),
    "after dinner": ("ad",),
    "after meals": ("am",),
}
ALIASES = {
    "ab": (
        "after breakfast", "breakfast ke baad", "nashte ke baad", "nashta ke baad",
        "nashta karne ke baad", "subah nashte ke baad", "subah nashta karne ke baad",
        "subah ke nashte ke baad", "नाश्ते के बाद", "सुबह नाश्ते के बाद",
        "सुबह के नाश्ते के बाद", "नाश्ता करने के बाद", "सुबह नाश्ता करने के बाद",
    ),
    "ad": (
        "after dinner", "dinner ke baad", "raat ke khane ke baad",
        "raat ke khaane ke baad", "raat ka khana khane ke baad", "रात के खाने के बाद",
        "रात का खाना खाने के बाद",
    ),
    "am": ("after meals", "after food", "khane ke baad", "khaane ke baad", "खाने के बाद"),
    "bb": ("before breakfast", "nashte se pehle", "nashta se pehle", "नाश्ते से पहले"),
    "bd": ("before dinner", "raat ke khane se pehle", "रात के खाने से पहले"),
    "bm": ("before meals", "khane se pehle", "खाने से पहले"),
    "al": ("after lunch", "lunch ke baad", "dopahar ke khane ke baad", "दोपहर के खाने के बाद"),
}
PHRASES = {phrase: code for code, phrases in ALIASES.items() for phrase in phrases}

FAQ = {
    "repeat": "*", "read it again": "*", "explain again": "*",
    "dobara batao": "*", "फिर से बताइए": "*", "दोबारा बताइए": "*",
    "what is the medicine name": "medicine", "दवा का नाम क्या है": "medicine",
    "what dose is written": "dose", "kitni goli": "dose", "कितनी गोली": "dose",
    "how often": "frequency", "kitni baar": "frequency", "कितनी बार": "frequency",
    "when": "timing", "kab lena hai": "timing", "कब लेना है": "timing",
    "how long": "duration", "how many days": "duration",
    "kitne din": "duration", "कितने दिन": "duration",
}


def fact(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def utterance(value: str) -> str:
    # Only terminal punctuation is ignored. Do not strip negation, numbers,
    # qualifiers or extra instructions and then approve what remains.
    return fact(value).rstrip(" .?!।")


def target(rx: Prescription) -> tuple[str, ...] | None:
    expected = TIMING_TARGETS.get(fact(rx.timing))
    if expected == ("ab", "ad") and fact(rx.frequency) != "twice daily":
        return None
    return expected


def heard_timing(value: str) -> tuple[str, ...] | None:
    answer = utterance(value)
    for prefix in (
        "i will take the medicine ", "i will take my medicine ",
        "i will take it ", "i'll take it ", "main yeh dawa ", "main ",
        "मैं यह दवा ", "मैं ये दवा ", "मैं ",
    ):
        if answer.startswith(prefix):
            answer = answer[len(prefix):]
            break
    for suffix in (
        " मैं लूँगा", " मैं लूँगी", " लूँगा", " लूँगी", " लूंगा", " लूंगी",
        " lunga", " lungi", " le loonga", " le loongi",
    ):
        if answer.endswith(suffix):
            answer = answer[:-len(suffix)]
            break
    parts = re.split(r" (?:and|aur|और) ", answer)
    if 1 <= len(parts) <= 2 and all(part in PHRASES for part in parts):
        return tuple(PHRASES[part] for part in parts)
    return None


def render_value(key: str, value: str, i: int) -> tuple[str, bool]:
    if not value:
        return NOT_WRITTEN[i], False
    if key == "medicine":
        return value, False
    normalized = fact(value)
    if normalized in WORDS.get(key, {}):
        return WORDS[key][normalized][i], False
    days = re.fullmatch(r"([1-9][0-9]{0,2}) (?:day|days)", normalized)
    if key == "duration" and days:
        count = days[1]
        return (f"{count} {'day' if count == '1' else 'days'}", f"{count} दिन", f"{count} din")[i], False
    return f"“{value}”", True


def explain(rx: Prescription, lang: Language, *, warm=False) -> str:
    i = LANG_INDEX[lang]
    lines = [(WARM_INTRO if warm else INTRO)[i]]
    quoted = False
    for key in FIELDS:
        value, literal = render_value(key, getattr(rx, key), i)
        lines.append(f"{LABELS[key][i]}: {value}")
        quoted |= literal
    if quoted:
        lines.append(QUOTED[i])
    if any(not getattr(rx, key) for key in FIELDS):
        lines.append(VERIFY[i])
    lines.append(ASK[i] if target(rx) else NO_AUTO_CHECK[i])
    return "\n".join(lines)


def reply(rx: Prescription, lang: Language, text: str, phase: str, misses: int) -> dict:
    i = LANG_INDEX[lang]
    question = utterance(text)
    expected = target(rx)
    teaching = phase == "teach" and expected is not None
    requested = FAQ.get(question)

    if requested:
        if requested == "*":
            answer = explain(rx, lang)
            if not teaching and expected:
                answer = answer.rsplit("\n", 1)[0]
        else:
            raw = getattr(rx, requested)
            value, literal = render_value(requested, raw, i)
            answer = f"{LABELS[requested][i]}: {value}"
            if literal:
                answer += "\n" + QUOTED[i]
            if not raw:
                answer += "\n" + VERIFY[i]
            if teaching:
                answer += "\n" + ASK[i]
        return {"text": answer, "verdict": "information"}

    if not teaching:
        return {"text": BOUNDARY[i], "verdict": "information"}

    heard = heard_timing(text)
    if heard and sorted(heard) == sorted(expected):
        return {"text": CORRECT[i], "verdict": "correct"}

    if heard:
        timing, _ = render_value("timing", rx.timing, i)
        simple = PAIR_RETRY[i] if expected == ("ab", "ad") else f"{LABELS['timing'][i]}: {timing}"
        result = [INCORRECT[i], simple]
        verdict = "incorrect"
    else:
        result = [UNCLEAR[i]]
        verdict = "unclear"
    if misses >= 1:
        result.append(GET_HELP[i])
    result.append(ASK[i])
    return {"text": "\n".join(result), "verdict": verdict}
PY

cat > app.py <<'PY'
import csv
import io
import json
import os
import re
import sqlite3
import subprocess
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Literal
from urllib.request import Request as UpstreamRequest, urlopen

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from engine import DEMO, FIELDS, Language, Prescription, explain, reply, target

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DB_PATH") or ROOT / ".data" / "reminders.sqlite3")
LLM_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE = os.getenv("LLM_BASE_URL", "").strip() or "https://api.openai.com/v1"
LLM_MODEL = os.getenv("LLM_MODEL", "").strip() or "gpt-4o-mini"

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 12_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

FIELD_NAMES = {
    "medicine": ("medicine", "medicine name", "दवा", "दवा का नाम"),
    "dose": ("dose", "dosage", "खुराक"),
    "frequency": ("frequency", "कितनी बार"),
    "timing": ("timing", "समय"),
    "duration": ("duration", "अवधि"),
}
OCR_LABELS = {label: field for field, labels in FIELD_NAMES.items() for label in labels}


@contextmanager
def database():
    conn = sqlite3.connect(DB_PATH, timeout=4)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with database() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_time TEXT NOT NULL,
                demo INTEGER NOT NULL CHECK (demo IN (0, 1))
            )
        """)
    yield


app = FastAPI(title="Swastha Saathi", lifespan=lifespan)
app.mount("/assets", StaticFiles(directory=ROOT / "web"), name="assets")


class ExplanationRequest(BaseModel):
    rx: Prescription
    lang: Language = "mix"
    demo: bool = False


class ReplyRequest(BaseModel):
    rx: Prescription
    lang: Language = "mix"
    phase: Literal["teach", "chat"]
    text: str = Field(min_length=1, max_length=500)
    misses: int = Field(default=0, ge=0, le=20)


class ReminderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    time: str = Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
    confirmed: Literal[True]
    demo: bool = False


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/healthz")
def health():
    with database() as db:
        db.execute("SELECT 1 FROM reminders LIMIT 1").fetchone()
    return {"status": "ok"}


@app.get("/api/status")
def api_status():
    return {"ai_configured": bool(LLM_KEY)}


@app.get("/api/demo")
def demo_prescription():
    return DEMO


def choose_demo_intro(lang: Language) -> str | None:
    # No prescription, OCR, conversation, or user data goes to the model.
    # Its only allowed output is a selector for one of two vetted introductions.
    payload = {
        "model": LLM_MODEL,
        "messages": [{
            "role": "user",
            "content": (
                f"For a fictional prescription demo in locale {lang}, choose a WRITTEN "
                "introduction style. Reply with exactly WARM or BRIEF. No other text."
            ),
        }],
    }
    try:
        req = UpstreamRequest(
            f"{LLM_BASE.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"},
        )
        with urlopen(req, timeout=3) as res:
            answer = json.loads(res.read(65536))["choices"][0]["message"]["content"]
        if isinstance(answer, str) and answer.strip().upper() in ("WARM", "BRIEF"):
            return answer.strip().lower()
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        pass
    return None


@app.post("/api/explain")
def explain_prescription(body: ExplanationRequest):
    use_model = bool(LLM_KEY and body.demo and body.rx == DEMO)
    style = choose_demo_intro(body.lang) if use_model else None
    return {
        "text": explain(body.rx, body.lang, warm=style == "warm"),
        "teach": target(body.rx) is not None,
        "source": "live_intro" if style else "provider_fallback" if use_model else "rules",
    }


@app.post("/api/reply")
def conversation_turn(body: ReplyRequest):
    return reply(body.rx, body.lang, body.text, body.phase, body.misses)


def ocr_fields(tsv: str) -> dict:
    groups: dict[tuple, list[tuple[str, float]]] = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        word = (row.get("text") or "").strip()
        if row.get("level") != "5" or not word:
            continue
        try:
            score = float(row["conf"])
        except (ValueError, TypeError, KeyError):
            score = -1
        line_id = tuple(row.get(k) for k in ("page_num", "block_num", "par_num", "line_num"))
        groups.setdefault(line_id, []).append((word, score))

    lines = [(" ".join(w for w, _ in words), min(c for _, c in words)) for words in groups.values()]
    raw = "\n".join(line for line, _ in lines)[:8000]
    fields = dict.fromkeys(FIELDS, "")
    flags = dict.fromkeys(FIELDS, "missing")
    hits: dict[str, tuple[str, float]] = {}

    # Only prefill a single explicit labeled block. Never try to join rows
    # from different medicines or infer fields from free-form handwriting.
    for line, confidence in lines:
        label, sep, value = line.partition(":")
        key = OCR_LABELS.get(label.strip().casefold())
        value = value.strip()
        if not sep or not key or key in hits or ":" in value or ";" in value:
            return {"raw": raw, "fields": fields, "flags": dict.fromkeys(FIELDS, "unclear")}
        hits[key] = (value, confidence)

    name, name_score = hits.get("medicine", ("", -1))
    if not name or name_score < 85 or re.search(r"[/+,&]|\band\b", name, re.I):
        return {"raw": raw, "fields": fields, "flags": dict.fromkeys(FIELDS, "unclear" if raw else "missing")}

    for key, (value, confidence) in hits.items():
        if value and len(value) <= 180 and confidence >= 85:
            fields[key] = value
            flags[key] = "candidate"
        else:
            flags[key] = "unclear"
    return {"raw": raw, "fields": fields, "flags": flags}


def run_ocr(data: bytes) -> dict:
    try:
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as original:
            if original.width * original.height > MAX_PIXELS:
                raise HTTPException(413, "Image exceeds 12 megapixels")
            normalized = ImageOps.exif_transpose(original).convert("RGB")
            normalized.thumbnail((2400, 2400))
            buffer = io.BytesIO()
            normalized.save(buffer, "PNG")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise HTTPException(422, "Could not read that image") from exc

    try:
        result = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng+hin", "--psm", "6", "tsv"],
            input=buffer.getvalue(), capture_output=True, timeout=12, check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(503, "OCR unavailable; use manual transcription") from exc
    return ocr_fields(result.stdout.decode("utf-8", errors="replace"))


@app.post("/api/ocr")
async def read_image(request: Request):
    media_type = request.headers.get("content-type", "").split(";", 1)[0]
    if media_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(415, "Use a JPEG, PNG, or WebP image")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Images must be at most 8 MiB")
        data.extend(chunk)
    return await run_in_threadpool(run_ocr, bytes(data))


def reminder_row(row):
    return {"id": row["id"], "time": row["local_time"], "demo": bool(row["demo"])}


@app.get("/api/reminders")
def list_reminders():
    with database() as db:
        rows = db.execute("SELECT id, local_time, demo FROM reminders ORDER BY local_time, id").fetchall()
    return [reminder_row(row) for row in rows]


@app.post("/api/reminders", status_code=201)
def save_reminder(body: ReminderRequest):
    with database() as db:
        row = db.execute(
            "INSERT INTO reminders (local_time, demo) VALUES (?, ?)",
            (body.time, int(body.demo)),
        )
        return {"id": row.lastrowid, "time": body.time, "demo": body.demo}


@app.delete("/api/reminders/{reminder_id}", status_code=204)
def delete_reminder(reminder_id: int):
    with database() as db:
        result = db.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        if not result.rowcount:
            raise HTTPException(404, "Reminder not found")
    return Response(status_code=204)
PY

cat > web/index.html <<'HTML'
<!doctype html>
<html lang="hi-Latn">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#07574f">
  <title>Swastha Saathi · Prescription companion</title>
  <link rel="stylesheet" href="/assets/style.css">
  <script type="module" src="/assets/app.js"></script>
</head>
<body>
  <a class="skip" href="#main">Skip to main content</a>
  <header class="mast wrap">
    <span class="mark" aria-hidden="true">+</span>
    <div><h1>Swastha Saathi</h1><p data-copy="tagline">Prescription companion</p></div>
    <span class="prototype">HACKATHON PROTOTYPE</span>
  </header>
  <main class="wrap" id="main">
    <noscript>This prototype needs JavaScript. Enable it to use the prescription companion.</noscript>
    <section class="hero card" aria-labelledby="welcome-title">
      <div>
        <h2 id="welcome-title" data-copy="hello">Namaste!</h2>
        <p id="welcome" data-copy="welcome">Namaste! Main Swastha Saathi hoon. Main aapke doctor ki instructions ko aasaan bhasha mein samajhne mein madad kar sakta hoon.</p>
        <div class="buttons" role="group" aria-label="Language / भाषा">
          <button type="button" data-lock data-lang="hi" lang="hi">हिन्दी</button>
          <button type="button" data-lock data-lang="en" lang="en">English</button>
          <button type="button" data-lock data-lang="mix" lang="hi-Latn" aria-pressed="true">Hinglish</button>
        </div>
      </div>
      <div class="voice">
        <div class="voice-head">
          <h3 data-copy="voice">Voice</h3>
          <span id="state" class="state" data-state="ready" role="status">Ready</span>
        </div>
        <div class="buttons">
          <button class="primary mic" type="button" id="mic" disabled>
            <svg aria-hidden="true" viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v1a7 7 0 0 0 14 0v-1M12 18v4m-4 0h8"/></svg>
            <span id="mic-label">Speak</span>
          </button>
          <button type="button" id="read-welcome" data-audio data-copy="readWelcome">Read welcome</button>
          <button type="button" id="stop-audio" data-copy="stopAudio">Stop audio</button>
        </div>
        <label class="check"><input id="auto-speak" type="checkbox" checked> <span data-copy="autoSpeak">Speak replies</span></label>
        <p class="muted" id="voice-note"></p>
        <p class="muted" id="audio-note"></p>
        <p class="partial" id="partial"></p>
      </div>
    </section>

    <p id="ai-status" class="band" role="status">Checking AI configuration…</p>
    <div class="grid">
      <section class="card" aria-labelledby="rx-head">
        <p class="step" data-copy="step1">Step 1</p>
        <h2 id="rx-head" data-copy="rx">Your prescription</h2>
        <p data-copy="demoHint">Start with the fictional demo. No personal information is needed.</p>
        <div class="buttons">
          <button class="primary" id="demo" type="button" data-lock>Try Demo Prescription</button>
          <button id="upload" type="button" data-lock data-copy="upload">Upload image</button>
          <button id="manual" type="button" data-lock data-copy="manual">Enter manually</button>
          <input id="image" type="file" accept="image/png,image/jpeg,image/webp" hidden>
        </div>
        <p class="muted" data-copy="imageHint">One medicine at a time. JPEG, PNG, or WebP, up to 8 MiB.</p>
        <p class="demo-banner" id="demo-banner" hidden>DEMO — NOT FOR MEDICAL TREATMENT</p>
        <img id="preview" class="preview" alt="Uploaded prescription preview" hidden>
        <pre class="paper" id="demo-paper" hidden></pre>
        <p id="rx-note" class="band" role="status" hidden></p>
        <details id="raw-box" hidden>
          <summary data-copy="raw">Unverified OCR text</summary><pre id="raw"></pre>
        </details>

        <form id="review" aria-labelledby="review-head" hidden>
          <h3 id="review-head" data-copy="review">Have I read this correctly?</h3>
          <p id="review-help" data-copy="reviewHelp">Check every line. Edit only from the written prescription. Leave unknown details blank.</p>
          <fieldset id="fields" data-lock aria-describedby="review-help"></fieldset>
          <div class="buttons">
            <button id="confirm" class="primary" type="submit" data-lock data-copy="confirm">Confirm</button>
            <button id="edit" type="button" data-lock data-copy="edit">Edit</button>
            <button id="upload-again" type="button" data-lock data-copy="uploadAgain">Upload again</button>
          </div>
        </form>
        <div id="confirmed" hidden>
          <h3 data-copy="confirmed">Confirmed details</h3>
          <dl id="confirmed-values"></dl>
          <button id="edit-confirmed" type="button" data-lock data-copy="edit">Edit</button>
        </div>
      </section>

      <section class="card" aria-labelledby="chat-head">
        <p class="step" data-copy="step2">Step 2</p>
        <h2 id="chat-head" data-copy="chat">Talk it through</h2>
        <p data-copy="chatHint">Speak or type. You can also ask “repeat”, “how often”, or “how long”.</p>
        <div id="log" class="log" role="log" aria-live="polite" aria-labelledby="chat-head" tabindex="0"></div>
        <form id="chat-form" class="chat-form">
          <label for="chat-input" class="sr-only" data-copy="type">Type your answer or question</label>
          <input type="text" id="chat-input" maxlength="500" autocomplete="off" data-lock required>
          <button class="primary" type="submit" data-lock data-copy="send">Send</button>
        </form>
      </section>
    </div>

    <section class="card reminders" aria-labelledby="reminder-head">
      <p class="step" data-copy="step3">Step 3</p>
      <h2 id="reminder-head" data-copy="reminders">Reminders</h2>
      <p data-copy="reminderHint">These are daily check-ins at times you choose, not a dose schedule. Delete them when no longer needed.</p>
      <button class="primary" id="make-reminder" type="button" data-lock data-copy="make" hidden>Set a reminder</button>
      <form id="reminder-form" hidden>
        <label for="time" data-copy="time">Choose a local time</label>
        <div class="buttons">
          <input id="time" type="time" required data-lock>
          <button type="submit" data-lock data-copy="reviewTime">Review time</button>
        </div>
      </form>
      <div id="reminder-review" class="band" hidden>
        <p id="pending-reminder"></p>
        <div class="buttons">
          <button id="save-reminder" class="primary" type="button" data-lock data-copy="save">Confirm and save</button>
          <button id="change-time" type="button" data-lock data-copy="edit">Edit</button>
          <button id="cancel-reminder" type="button" data-lock data-copy="cancel">Cancel</button>
        </div>
      </div>
      <p id="reminder-status" role="status"></p>
      <h3 data-copy="saved">Saved reminders</h3>
      <ul id="reminder-list"></ul>
      <div class="band">
        <p id="notification-status" role="status"></p>
        <button id="enable-notifications" type="button" data-copy="enableAlerts">Enable browser alerts</button>
      </div>
    </section>
    <footer class="band" data-copy="disclaimer">This prototype reads back existing instructions. It does not diagnose, prescribe, or replace a clinician.</footer>
  </main>
</body>
</html>
HTML

cat > web/style.css <<'CSS'
:root {
  color-scheme: light;
  --ink: #142d2b; --muted: #3c5753; --green: #07574f;
  --line: #c4d7d3; --wash: #edf6f3; --paper: #fff; --error: #872b16;
  font: 112.5%/1.5 system-ui, -apple-system, "Noto Sans Devanagari", sans-serif;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; color: var(--ink); background: #f5f9f8; }
.wrap { width: min(100% - 2rem, 70rem); margin-inline: auto; }
h1, h2, h3, p, pre { margin: 0 0 .65rem; }
h1, h2, h3 { line-height: 1.25; }
h1 { font-size: clamp(1.45rem, 4vw, 2rem); }
h2 { font-size: 1.45rem; }
h3 { font-size: 1.12rem; }
.mast { display: flex; align-items: center; gap: .8rem; flex-wrap: wrap; padding-block: 1.1rem; }
.mast p { margin: 0; color: var(--muted); }
.mark { background: var(--green); color: white; border-radius: .8rem; width: 2.7rem; height: 2.7rem; display: grid; place-items: center; font-size: 2rem; font-weight: 750; }
.prototype { margin-inline-start: auto; font-size: .8rem; font-weight: 750; color: var(--muted); }
.card { background: var(--paper); border: 1px solid var(--line); border-radius: 1rem; padding: clamp(.9rem, 2.7vw, 1.55rem); box-shadow: 0 5px 20px #123b2810; min-width: 0; }
.hero, .grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem; align-items: start; }
.hero { background: #f0faf6; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); }
#welcome { font-size: 1.15rem; }
.voice { background: white; border: 1px solid var(--line); border-radius: .8rem; padding: .9rem; }
.voice-head { display: flex; align-items: baseline; justify-content: space-between; gap: .5rem; flex-wrap: wrap; }
.state, .step { color: var(--green); font-weight: 750; }
.state { background: var(--wash); border-radius: 1rem; padding: .125rem .7rem; }
.state[data-state="error"], .demo-banner { color: var(--error); background: #fff1e8; }
.buttons { display: flex; flex-wrap: wrap; align-items: center; gap: .55rem; margin-block: .6rem; }
button, input { font: inherit; min-height: 2.75rem; }
button { padding: .4rem .8rem; border: 1px solid #52736d; color: var(--ink); background: white; border-radius: .6rem; font-weight: 650; cursor: pointer; }
button:not(:disabled):hover { box-shadow: inset 0 0 0 2px #8db9b0; }
button.primary, button[aria-pressed="true"] { background: var(--green); border-color: var(--green); color: white; }
button:disabled { color: #435854; border-color: #b7cac6; background: #e8f0ee; cursor: not-allowed; }
button.mic { display: inline-flex; align-items: center; gap: .5rem; min-height: 3rem; }
:focus-visible { outline: 3px solid #975212; outline-offset: 3px; }
input:not([type="checkbox"]) { border: 1px solid #52736d; background: white; color: var(--ink); border-radius: .55rem; padding: .45rem .65rem; max-width: 100%; }
input[readonly] { background: #f2f7f6; }
.check { display: inline-flex; align-items: center; gap: .35rem; min-height: 2.75rem; }
.check input { width: 1.2rem; min-height: auto; height: 1.2rem; accent-color: var(--green); }
.muted, .meta, small { color: var(--muted); font-size: .92rem; }
.partial, .band, .log, pre, dd { overflow-wrap: anywhere; }
.band, .paper, .demo-banner { border-radius: .65rem; padding: .65rem .8rem; background: var(--wash); }
#ai-status { margin-block: .9rem; }
.demo-banner { background: #fff1e8; font-weight: 750; }
.preview { width: 100%; max-height: 18rem; object-fit: contain; border: 1px solid var(--line); border-radius: .6rem; margin-block: .45rem; }
pre { white-space: pre-wrap; font: inherit; }
summary { cursor: pointer; padding-block: .45rem; }
fieldset { border: 0; padding: 0; margin: 0; min-width: 0; }
.field { display: grid; gap: .2rem; margin-bottom: .55rem; }
.field label, dt { font-weight: 650; }
dd { margin: 0 0 .45rem; }
.log { background: #f3f8f6; border: 1px solid var(--line); height: clamp(16rem, 38vh, 26rem); overflow: auto; padding: .7rem; border-radius: .75rem; }
.entry { white-space: pre-line; background: white; border: 1px solid var(--line); border-radius: .75rem; padding: .65rem .8rem; margin-bottom: .6rem; }
.entry.user { background: #dff2eb; margin-left: 9%; }
.entry .meta, .entry button { display: block; margin-top: .4rem; }
.chat-form { display: flex; gap: .5rem; margin-top: .7rem; }
.chat-form input { min-width: 0; flex: 1; }
.reminders { margin-block: 1rem; }
#reminder-list { list-style: none; padding: 0; }
.reminder-item { display: flex; gap: .6rem; align-items: center; justify-content: space-between; flex-wrap: wrap; border-top: 1px solid var(--line); padding: .55rem 0; }
footer { margin-bottom: 1rem; }
.skip, .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.skip:focus { clip-path: none; z-index: 2; top: .5rem; left: .5rem; background: white; padding: .7rem; width: auto; height: auto; }
@media (max-width: 48rem) {
  .grid, .hero { grid-template-columns: minmax(0, 1fr); }
  .prototype { margin-inline-start: 0; }
}
CSS

cat > web/copy.js <<'JS'
export const languages = {en: 0, hi: 1, mix: 2};
export const labels = {
  medicine: ["Medicine name", "दवा का नाम", "Dawa ka naam"],
  dose: ["Dosage", "खुराक", "Dose"],
  frequency: ["Frequency", "कितनी बार", "Kitni baar"],
  timing: ["Timing", "कब", "Kab"],
  duration: ["Duration", "अवधि", "Kitne din"],
};
export const copy = {
  tagline: ["Prescription companion", "पर्ची समझने में मदद", "Parchi samajhne ka saathi"],
  hello: ["Welcome", "नमस्ते!", "Namaste!"],
  welcome: [
    "Namaste! I'm Swastha Saathi. I can help you understand your doctor's instructions in simple language.",
    "नमस्ते! मैं स्वस्थ साथी हूँ। मैं आपके डॉक्टर की हिदायतें आसान भाषा में समझने में मदद कर सकता हूँ।",
    "Namaste! Main Swastha Saathi hoon. Main aapke doctor ki instructions ko aasaan bhasha mein samajhne mein madad kar sakta hoon.",
  ],
  voice: ["Voice", "आवाज़", "Awaaz"],
  speak: ["Speak", "बोलें", "Boliye"], stopMic: ["Stop listening", "सुनना बंद करें", "Sunna band karein"],
  readWelcome: ["Read welcome", "स्वागत संदेश सुनें", "Welcome sunein"],
  stopAudio: ["Stop audio", "आवाज़ रोकें", "Awaaz rokein"],
  autoSpeak: ["Speak replies", "जवाब बोलकर सुनाएँ", "Jawab bolkar sunayein"],
  read: ["Read aloud", "सुनें", "Sunein"],
  ready: ["Ready", "तैयार", "Ready"],
  listening: ["Listening", "सुन रहा है", "Sun raha hai"],
  transcribing: ["Transcribing", "बोली लिख रहा है", "Boli likh raha hai"],
  processing: ["Processing", "जवाब तैयार हो रहा है", "Jawab taiyar ho raha hai"],
  speaking: ["Speaking", "बोल रहा है", "Bol raha hai"],
  error: ["Error", "समस्या", "Dikkat"],
  starting: ["Starting microphone", "माइक शुरू हो रहा है", "Mic shuru ho raha hai"],
  voicePrivacy: [
    "Your browser may send speech audio to its provider. You can type instead.",
    "ब्राउज़र आवाज़ अपनी सेवा को भेज सकता है। आप लिखकर भी जवाब दे सकते हैं।",
    "Browser awaaz apni service ko bhej sakta hai. Aap type bhi kar sakte hain.",
  ],
  noMic: ["Speech recognition isn't supported here. Please type.", "यहाँ आवाज़ पहचान उपलब्ध नहीं है। कृपया लिखें।", "Yahaan speech recognition available nahi hai. Type karein."],
  noAudio: ["Audio playback isn't supported here. Replies are shown as text.", "यहाँ जवाब की आवाज़ उपलब्ध नहीं है। जवाब लिखे हुए दिखेंगे।", "Yahaan playback available nahi hai. Jawab likhe hue dikhenge."],
  audioError: ["Could not play audio. Read the reply here, or try Read aloud.", "आवाज़ नहीं चली। जवाब पढ़ें या फिर से सुनने की कोशिश करें।", "Audio nahi chala. Jawab padhein ya phir se sunne ki koshish karein."],
  micError: ["No final transcript. Check microphone permission, retry, or type.", "बोली लिखी नहीं जा सकी। माइक की अनुमति जाँचें, दोबारा बोलें या लिखें।", "Transcript nahi mila. Mic permission check karein, dobara bolein, ya type karein."],
  step1: ["Step 1", "पहला कदम", "Kadam 1"], step2: ["Step 2", "दूसरा कदम", "Kadam 2"], step3: ["Step 3", "तीसरा कदम", "Kadam 3"],
  rx: ["Your prescription", "आपकी पर्ची", "Aapki parchi"],
  demoHint: ["Start with the fictional demo. No personal information is needed.", "काल्पनिक डेमो से शुरू करें। निजी जानकारी की ज़रूरत नहीं है।", "Kaalpanik demo se shuru karein. Personal jaankari ki zaroorat nahi hai."],
  upload: ["Upload image", "फोटो अपलोड करें", "Photo upload karein"],
  manual: ["Enter manually", "खुद लिखें", "Khud likhein"],
  imageHint: ["One medicine at a time. JPEG, PNG, or WebP, up to 8 MiB.", "एक बार में एक दवा। JPEG, PNG या WebP, अधिकतम 8 MiB।", "Ek baar mein ek dawa. JPEG, PNG ya WebP, 8 MiB tak."],
  badImage: ["Image not loaded. Choose a JPEG, PNG, or WebP up to 8 MiB.", "फोटो नहीं खुली। JPEG, PNG या WebP चुनें, अधिकतम 8 MiB।", "Photo load nahi hui. JPEG, PNG ya WebP chunein, 8 MiB tak."],
  raw: ["Unverified OCR text", "फोटो से पढ़ा गया अपुष्ट टेक्स्ट", "Photo se padha gaya unverified text"],
  review: ["Have I read this correctly?", "क्या मैंने सही पढ़ा?", "Kya maine sahi padha?"],
  reviewHelp: [
    "Check every line. Edit only from the written prescription. Leave unknown details blank and verify them with a doctor or pharmacist.",
    "हर लाइन जाँचें। पर्ची में जो लिखा है, वही लिखें। जो साफ़ नहीं है उसे खाली छोड़ें और डॉक्टर या फार्मासिस्ट से पूछें।",
    "Har line janchein. Parchi mein jo likha hai, wahi likhein. Jo saaf nahi hai use khaali chhodein aur doctor ya pharmacist se poochhein.",
  ],
  confirm: ["Confirm", "पुष्टि करें", "Confirm karein"],
  edit: ["Edit", "बदलें", "Edit karein"],
  uploadAgain: ["Upload again", "फिर से अपलोड करें", "Dobara upload karein"],
  confirmed: ["Confirmed details", "पुष्टि की गई जानकारी", "Confirm ki hui jaankari"],
  missing: ["Not recorded", "दर्ज नहीं है", "Darj nahi hai"],
  unclear: ["Unclear — verify before entering", "साफ़ नहीं है — लिखने से पहले जाँचें", "Saaf nahi hai — likhne se pehle janchein"],
  candidate: ["OCR suggestion — verify", "फोटो से सुझाव — जाँचें", "OCR suggestion — janchein"],
  edited: ["Entered manually — verify", "खुद लिखा गया — जाँचें", "Khud likha gaya — janchein"],
  fictional: ["Fictional demo value", "काल्पनिक डेमो जानकारी", "Kaalpanik demo ki jaankari"],
  ocrDown: ["No verified extraction. Use Edit to transcribe, or check with a pharmacist.", "फोटो से जानकारी नहीं मिली। पर्ची देखकर लिखें या फार्मासिस्ट से पूछें।", "Photo se jaankari nahi mili. Parchi dekh kar likhein ya pharmacist se poochhein."],
  needName: ["Enter a verified medicine name before confirming.", "पुष्टि से पहले पर्ची देखकर दवा का नाम लिखें।", "Confirm karne se pehle parchi dekh kar dawa ka naam likhein."],
  chat: ["Talk it through", "बात करके समझें", "Baat karke samjhein"],
  chatHint: ["Speak or type. For follow-ups, try “repeat”, “how often”, or “how long”.", "बोलें या लिखें। आप “फिर से बताइए”, “कितनी बार” या “कितने दिन” पूछ सकते हैं।", "Bolein ya type karein. “Dobara batao”, “kitni baar”, ya “kitne din” poochhein."],
  type: ["Type your answer or question", "अपना जवाब या सवाल लिखें", "Apna jawab ya sawaal type karein"],
  send: ["Send", "भेजें", "Bhejein"],
  startReply: ["Try the demo prescription or upload an image to get started.", "डेमो पर्ची आज़माएँ या एक फोटो अपलोड करें।", "Demo parchi try karein ya photo upload karein."],
  reviewReply: ["Check the displayed prescription. Use Edit if needed, then press Confirm.", "दिखाई गई पर्ची जाँचें। ज़रूरत हो तो बदलें, फिर पुष्टि करें।", "Dikhayi gayi parchi janchein. Zaroorat ho to edit karein, phir confirm karein."],
  unavailable: ["The app couldn't reach its service. Nothing was evaluated. Please try again.", "सेवा से संपर्क नहीं हुआ। जवाब की जाँच नहीं हुई। फिर कोशिश करें।", "Service se contact nahi hua. Jawab check nahi hua. Dobara koshish karein."],
  tooLong: ["Please use a shorter answer or question.", "कृपया छोटा जवाब या सवाल दें।", "Kripya chhota jawab ya sawaal dein."],
  you: ["You", "आप", "Aap"],
  reminders: ["Reminders", "रिमाइंडर", "Reminders"],
  reminderHint: [
    "These are daily check-ins at times you choose, not a dose schedule. Delete them when no longer needed.",
    "यह आपके चुने समय का रोज़ का रिमाइंडर है, दवा लेने का निर्देश नहीं। ज़रूरत खत्म हो तो मिटाएँ।",
    "Yeh aapke chune hue samay ka daily reminder hai, dawa lene ki instruction nahi. Zaroorat khatam ho to hatayein.",
  ],
  make: ["Set a reminder", "रिमाइंडर बनाएँ", "Reminder banayein"],
  time: ["Choose a local time", "स्थानीय समय चुनें", "Local time chunein"],
  reviewTime: ["Review time", "समय जाँचें", "Time janchein"],
  save: ["Confirm and save", "पुष्टि करके सहेजें", "Confirm karke save karein"],
  cancel: ["Cancel", "रद्द करें", "Cancel karein"],
  saved: ["Saved reminders", "सहेजे गए रिमाइंडर", "Saved reminders"],
  empty: ["No saved reminders", "कोई रिमाइंडर नहीं", "Koi saved reminder nahi"],
  delete: ["Delete", "मिटाएँ", "Hatayein"],
  daily: ["Daily check-in", "रोज़ का रिमाइंडर", "Daily check-in"],
  savedOk: ["Reminder saved. See browser alert status below.", "रिमाइंडर सहेजा गया। ब्राउज़र अलर्ट की स्थिति नीचे देखें।", "Reminder save hua. Browser alert status neeche dekhein."],
  deleted: ["Reminder deleted.", "रिमाइंडर मिटाया गया।", "Reminder hata diya gaya."],
  reminderError: ["Could not complete the reminder request. Reload to check saved reminders before retrying.", "रिमाइंडर का अनुरोध पूरा नहीं हुआ। फिर कोशिश से पहले पेज रीफ़्रेश करके जाँचें।", "Reminder request poori nahi hui. Retry se pehle reload karke saved reminders dekh lein."],
  enableAlerts: ["Enable browser alerts", "ब्राउज़र अलर्ट चालू करें", "Browser alerts chalu karein"],
  alertsOff: ["Browser alerts are off. Saving a reminder does not schedule a notification.", "ब्राउज़र अलर्ट बंद हैं। रिमाइंडर सहेजने से नोटिफ़िकेशन तय नहीं होता।", "Browser alerts off hain. Reminder save karne se notification schedule nahi hota."],
  alertsOn: ["Browser alerts are permitted only while this page is open and active. They are not guaranteed.", "अलर्ट केवल इस पेज के खुले और सक्रिय रहने पर आ सकते हैं। उनकी गारंटी नहीं है।", "Alerts tabhi aa sakte hain jab page khula aur active ho. Guarantee nahi hai."],
  alertsUnavailable: ["Browser alerts are unavailable or blocked. Saved reminders are still visible here.", "ब्राउज़र अलर्ट उपलब्ध नहीं हैं या बंद हैं। सहेजे रिमाइंडर यहाँ दिखेंगे।", "Browser alerts unavailable ya blocked hain. Saved reminders yahaan dikhte hain."],
  alertBody: ["Check your written prescription. This is not a dosing instruction.", "अपनी पर्ची देखें। यह खुराक का निर्देश नहीं है।", "Apni parchi dekhein. Yeh dose ki instruction nahi hai."],
  demoAlert: ["Fictional demo alert. Do not take any medicine for this alert.", "काल्पनिक डेमो अलर्ट। इसके लिए कोई दवा न लें।", "Kaalpanik demo alert. Iske liye koi dawa na lein."],
  disclaimer: [
    "This prototype reads back existing instructions. It does not diagnose, prescribe, or replace a doctor or pharmacist.",
    "यह प्रोटोटाइप मौजूदा निर्देश पढ़कर समझाता है। यह निदान या इलाज नहीं करता और डॉक्टर या फार्मासिस्ट की जगह नहीं लेता।",
    "Yeh prototype maujooda instructions samjhata hai. Yeh diagnosis ya ilaaj nahi karta aur doctor ya pharmacist ki jagah nahi leta.",
  ],
};
JS

cat > web/app.js <<'JS'
import {copy, labels, languages} from "./copy.js";

const $ = (id) => document.getElementById(id);
const visible = (id, yes) => { $(id).hidden = !yes; };
const keys = Object.keys(labels);
const Recognition = window.isSecureContext && (window.SpeechRecognition || window.webkitSpeechRecognition);
const synth = ("speechSynthesis" in window && "SpeechSynthesisUtterance" in window)
  ? window.speechSynthesis : null;
const canNotify = window.isSecureContext && "Notification" in window;
const demoBanner = "DEMO — NOT FOR MEDICAL TREATMENT";

let lang = "mix", stage = "start", state = "ready", busy = false;
let recognition = null, isDemo = false, confirmed = null, misses = 0, previewUrl;
let canRemind = false, pendingTime = "", reminders = null, alertFailed = false;
let rxNote = "", reminderNote = "", audioFailed = false;
let audioVersion = 0, audioTimer, activeUtterance;
const noticesSent = new Set();
const reviewFields = {};
const t = (key) => copy[key][languages[lang]];
const label = (key) => labels[key][languages[lang]];
const speechLang = () => lang === "en" ? "en-IN" : "hi-IN";

for (const key of keys) {
  const box = document.createElement("div");
  box.className = "field";
  const name = document.createElement("label");
  name.htmlFor = `rx-${key}`;
  const input = document.createElement("input");
  input.id = `rx-${key}`;
  input.maxLength = 180;
  input.autocomplete = "off";
  input.readOnly = true;
  input.setAttribute("aria-describedby", `flag-${key}`);
  const note = document.createElement("small");
  note.id = `flag-${key}`;
  input.oninput = () => {
    reviewFields[key].flag = input.value.trim() ? "edited" : "missing";
    note.textContent = t(reviewFields[key].flag);
  };
  box.append(name, input, note);
  $("fields").append(box);
  reviewFields[key] = {name, input, note, flag: "missing"};
}

function syncControls() {
  const blocked = busy || !!recognition;
  document.querySelectorAll("[data-lock]").forEach((el) => { el.disabled = blocked; });
  document.querySelectorAll("[data-audio]").forEach((el) => { el.disabled = blocked || !synth; });
  $("mic").disabled = !Recognition || busy;
  $("mic-label").textContent = t(recognition ? "stopMic" : "speak");
  $("auto-speak").disabled = !synth;
  $("stop-audio").disabled = !synth;
}

function setState(next) {
  state = next;
  $("state").dataset.state = next;
  if ($("state").textContent !== t(next)) $("state").textContent = t(next);
}

function paintLanguage() {
  document.documentElement.lang = {en: "en", hi: "hi", mix: "hi-Latn"}[lang];
  document.querySelectorAll("[data-copy]").forEach((el) => { el.textContent = t(el.dataset.copy); });
  document.querySelectorAll("[data-lang]").forEach((el) => {
    el.setAttribute("aria-pressed", String(el.dataset.lang === lang));
  });
  for (const key of keys) {
    reviewFields[key].name.textContent = label(key);
    reviewFields[key].note.textContent = t(reviewFields[key].flag);
  }
  $("chat-input").placeholder = t("type");
  $("voice-note").textContent = t(Recognition ? "voicePrivacy" : "noMic");
  $("audio-note").textContent = !synth ? t("noAudio") : audioFailed ? t("audioError") : "";
  $("rx-note").textContent = rxNote ? t(rxNote) : "";
  $("reminder-status").textContent = reminderNote ? t(reminderNote) : "";
  if (pendingTime) paintPendingTime();
  paintConfirmed();
  paintReminders();
  setState(state);
  syncControls();
}

function stopAudio() {
  audioVersion++;
  clearTimeout(audioTimer);
  if (synth) synth.cancel();
  activeUtterance = null;
  if (state === "speaking") setState("ready");
}

function speak(text, manual = false, locale = speechLang()) {
  if (!synth || busy || recognition || (!manual && !$("auto-speak").checked)) return;
  stopAudio();
  audioFailed = false;
  $("audio-note").textContent = "";
  const version = audioVersion;
  const chunks = text.split(/\n+/).filter(Boolean);
  const failed = () => {
    if (version !== audioVersion) return;
    stopAudio();
    audioFailed = true;
    $("audio-note").textContent = t("audioError");
    setState("error");
  };
  const next = () => {
    if (version !== audioVersion) return;
    clearTimeout(audioTimer);
    if (!chunks.length) {
      activeUtterance = null;
      setState("ready");
      return;
    }
    const utterance = new SpeechSynthesisUtterance(chunks.shift());
    activeUtterance = utterance;
    utterance.lang = locale;
    utterance.rate = 0.87;
    const voices = synth.getVoices();
    const voice = voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase())
      || voices.find((v) => v.lang.toLowerCase().startsWith(locale.slice(0, 2)));
    if (voice) utterance.voice = voice;
    utterance.onstart = () => {
      if (version !== audioVersion) return;
      setState("speaking");
      clearTimeout(audioTimer);
      audioTimer = setTimeout(failed, 30000);
    };
    utterance.onend = next;
    utterance.onerror = failed;
    audioTimer = setTimeout(failed, 6500);
    try { synth.speak(utterance); } catch { failed(); }
  };
  next();
}

function entry(who, text, source = "rules") {
  const row = document.createElement("article");
  row.className = `entry ${who}`;
  row.lang = document.documentElement.lang;
  const name = document.createElement("strong");
  name.textContent = who === "user" ? t("you") : "Swastha Saathi";
  const message = document.createElement("div");
  message.textContent = text;
  row.append(name, message);
  if (who !== "user") {
    const meta = document.createElement("small");
    meta.className = "meta";
    const origin = {
      rules: "Rule-based • not live AI",
      live_intro: "Live model chose the introduction style • details are rule-based",
      provider_fallback: "Optional model unavailable • rule-based fallback",
      notice: "App notice",
    };
    meta.textContent = `${isDemo ? "Demo · " : ""}${origin[source] || origin.rules}`;
    const read = document.createElement("button");
    read.type = "button";
    read.textContent = t("read");
    read.dataset.audio = "";
    const locale = speechLang();
    read.onclick = () => speak(text, true, locale);
    row.append(meta, read);
  }
  $("log").append(row);
  $("log").scrollTop = $("log").scrollHeight;
  syncControls();
}

function answer(text, source = "rules", aloud = true) {
  entry("assistant", text, source);
  if (aloud) speak(text);
}

function begin() {
  stopAudio();
  busy = true;
  setState("processing");
  syncControls();
}
function finish(next = "ready") {
  busy = false;
  setState(next);
  syncControls();
}

async function api(path, options = {}, timeout = 8500) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const res = await fetch(path, {...options, signal: controller.signal, cache: "no-store"});
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.status === 204 ? null : await res.json();
  } finally {
    clearTimeout(timer);
  }
}
const post = (path, value) => api(path, {
  method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(value),
});

function serviceError() {
  finish("error");
  answer(t("unavailable"), "notice", false);
}

function clearReminderDraft() {
  pendingTime = "";
  visible("reminder-form", false);
  visible("reminder-review", false);
  visible("make-reminder", canRemind);
}

function setRxNote(key) {
  rxNote = key;
  $("rx-note").textContent = key ? t(key) : "";
  visible("rx-note", Boolean(key));
}

function openReview(values = {}, flags = {}, raw = "", editing = false) {
  confirmed = null;
  stage = "review";
  misses = 0;
  canRemind = false;
  clearReminderDraft();
  for (const key of keys) {
    const field = reviewFields[key];
    field.input.value = values[key] || "";
    field.input.readOnly = !editing;
    field.flag = flags[key] || (field.input.value ? "edited" : "missing");
    field.note.textContent = t(field.flag);
  }
  $("raw").textContent = raw;
  $("raw-box").open = false;
  visible("raw-box", Boolean(raw));
  visible("review", true);
  visible("confirmed", false);
  $("log").replaceChildren();
  entry("assistant", t("reviewReply"));
}

function preview({demo = false, file = null, fields = {}} = {}) {
  isDemo = demo;
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = file ? URL.createObjectURL(file) : undefined;
  if (previewUrl) $("preview").src = previewUrl;
  else $("preview").removeAttribute("src");
  visible("preview", !!file);
  visible("demo-banner", demo);
  visible("demo-paper", demo);
  $("demo-paper").textContent = demo ? keys.map((key) => `${label(key)}: ${fields[key]}`).join("\n") : "";
  setRxNote("");
}

$("demo").onclick = async () => {
  begin();
  try {
    const values = await api("/api/demo");
    preview({demo: true, fields: values});
    openReview(values, Object.fromEntries(keys.map((key) => [key, "fictional"])));
    finish();
    $("confirm").focus();
  } catch { serviceError(); }
};
$("manual").onclick = () => {
  stopAudio();
  preview();
  openReview({}, {}, "", true);
  $("rx-medicine").focus();
};

const chooseImage = () => { $("image").value = ""; $("image").click(); };
$("upload").onclick = chooseImage;
$("upload-again").onclick = chooseImage;
$("image").onchange = async () => {
  const file = $("image").files[0];
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 8 * 1024 * 1024) {
    setRxNote("badImage");
    return;
  }
  preview({file});
  begin();
  openReview();
  try {
    const result = await api("/api/ocr", {
      method: "POST", headers: {"Content-Type": file.type}, body: file,
    }, 18000);
    openReview(result.fields, result.flags, result.raw);
    finish();
    $("edit").focus();
  } catch {
    setRxNote("ocrDown");
    finish("error");
    $("edit").focus();
  }
};

function editFields() {
  Object.values(reviewFields).forEach(({input}) => { input.readOnly = false; });
  $("rx-medicine").focus();
}
$("edit").onclick = editFields;
$("edit-confirmed").onclick = () => {
  stopAudio();
  const values = {...confirmed};
  openReview(values, {}, $("raw").textContent, true);
  $("rx-medicine").focus();
};

function paintConfirmed() {
  if (!confirmed) return;
  $("confirmed-values").replaceChildren();
  for (const key of keys) {
    const title = document.createElement("dt");
    const value = document.createElement("dd");
    title.textContent = label(key);
    value.textContent = confirmed[key] || t("missing");
    $("confirmed-values").append(title, value);
  }
}

$("review").onsubmit = async (event) => {
  event.preventDefault();
  const rx = Object.fromEntries(keys.map((key) => [key, reviewFields[key].input.value.trim()]));
  if (!rx.medicine) {
    setRxNote("needName");
    editFields();
    return;
  }
  begin();
  try {
    const result = await post("/api/explain", {rx, lang, demo: isDemo});
    confirmed = rx;
    stage = result.teach ? "teach" : "chat";
    misses = 0;
    paintConfirmed();
    setRxNote("");
    visible("review", false);
    visible("confirmed", true);
    finish();
    answer(result.text, result.source);
    $("chat-input").focus();
  } catch { serviceError(); }
};

async function submitTurn(value) {
  const text = value.trim();
  if (!text || busy || recognition) return;
  stopAudio();
  setState("ready");
  entry("user", text);
  if (text.length > 500) return answer(t("tooLong"), "notice");
  if (stage === "start") return answer(t("startReply"));
  if (stage === "review") return answer(t("reviewReply"));

  begin();
  try {
    const result = await post("/api/reply", {rx: confirmed, lang, phase: stage, text, misses});
    if (result.verdict === "correct") {
      stage = "chat";
      canRemind = true;
      visible("make-reminder", true);
    } else if (["incorrect", "unclear"].includes(result.verdict)) {
      misses = Math.min(20, misses + 1);
    }
    finish();
    answer(result.text);
  } catch { serviceError(); }
}

$("chat-form").onsubmit = (event) => {
  event.preventDefault();
  const text = $("chat-input").value;
  $("chat-input").value = "";
  void submitTurn(text);
};

$("mic").onclick = () => {
  if (!Recognition || busy) return;
  if (recognition) {
    try { recognition.stop(); setState("transcribing"); } catch { /* onend/watchdog handles it */ }
    return;
  }
  stopAudio();
  let current;
  try { current = new Recognition(); }
  catch {
    setState("error");
    answer(t("micError"), "notice", false);
    return;
  }
  recognition = current;
  current.lang = speechLang();
  current.continuous = false;
  current.interimResults = true;
  let final = "";
  const done = () => {
    if (recognition !== current) return;
    clearTimeout(watchdog);
    recognition = null;
    $("partial").textContent = "";
    syncControls();
    if (final.trim()) {
      void submitTurn(final);
    } else {
      setState("error");
      answer(t("micError"), "notice", false);
    }
  };
  const watchdog = setTimeout(() => {
    try { current.abort(); } catch { /* still restore the text controls */ }
    done();
  }, 25000);
  current.onstart = () => { if (recognition === current) setState("listening"); };
  current.onspeechend = () => { if (recognition === current) setState("transcribing"); };
  current.onresult = (event) => {
    if (recognition !== current) return;
    const finals = [], interim = [];
    for (const result of Array.from(event.results)) {
      (result.isFinal ? finals : interim).push(result[0].transcript);
    }
    final = finals.join(" ");
    $("partial").textContent = [...finals, ...interim].join(" ");
    setState("transcribing");
  };
  current.onend = done;
  current.onerror = done;
  setState("starting");
  syncControls();
  try { current.start(); } catch { done(); }
};

document.querySelectorAll("[data-lang]").forEach((button) => {
  button.onclick = () => {
    lang = button.dataset.lang;
    paintLanguage();
    speak(t("welcome"));
  };
});
$("read-welcome").onclick = () => speak(t("welcome"), true);
$("stop-audio").onclick = stopAudio;
$("auto-speak").onchange = () => { if (!$("auto-speak").checked) stopAudio(); };

function paintPendingTime() {
  $("pending-reminder").textContent =
    `${t("daily")} · ${pendingTime}${isDemo ? ` · ${demoBanner}` : ""}`;
}
function reminderStatus(key) {
  reminderNote = key;
  $("reminder-status").textContent = key ? t(key) : "";
}
function paintReminders() {
  const list = $("reminder-list");
  list.replaceChildren();
  if (reminders?.length === 0) {
    const item = document.createElement("li");
    item.textContent = t("empty");
    list.append(item);
  }
  for (const reminder of reminders || []) {
    const row = document.createElement("li");
    row.className = "reminder-item";
    row.dataset.reminderId = reminder.id;
    const line = document.createElement("span");
    line.textContent = `${reminder.time} · ${t("daily")}${reminder.demo ? " · DEMO" : ""}`;
    const del = document.createElement("button");
    del.type = "button";
    del.dataset.lock = "";
    del.textContent = t("delete");
    del.setAttribute("aria-label", `${t("delete")} ${reminder.time}`);
    del.onclick = async () => {
      begin();
      try {
        await api(`/api/reminders/${reminder.id}`, {method: "DELETE"});
        reminders = reminders.filter((item) => item.id !== reminder.id);
        reminderStatus("deleted");
        paintReminders();
        finish();
      } catch {
        reminderStatus("reminderError");
        finish("error");
      }
    };
    row.append(line, del);
    list.append(row);
  }
  const permission = canNotify ? Notification.permission : "unavailable";
  $("notification-status").textContent = t(
    !canNotify || alertFailed || permission === "denied" ? "alertsUnavailable"
      : permission === "granted" ? "alertsOn" : "alertsOff",
  );
  $("enable-notifications").disabled = !canNotify || permission !== "default";
  syncControls();
}

$("make-reminder").onclick = () => {
  visible("make-reminder", false);
  visible("reminder-form", true);
  $("time").focus();
};
$("reminder-form").onsubmit = (event) => {
  event.preventDefault();
  if (!canRemind) return;
  pendingTime = $("time").value;
  paintPendingTime();
  visible("reminder-form", false);
  visible("reminder-review", true);
  $("save-reminder").focus();
};
$("change-time").onclick = () => {
  pendingTime = "";
  visible("reminder-review", false);
  visible("reminder-form", true);
  $("time").focus();
};
$("cancel-reminder").onclick = clearReminderDraft;
$("save-reminder").onclick = async () => {
  if (!canRemind || !pendingTime) return;
  begin();
  try {
    const result = await post("/api/reminders", {time: pendingTime, demo: isDemo, confirmed: true});
    reminders = [...(reminders || []), result].sort((a, b) => a.time.localeCompare(b.time));
    clearReminderDraft();
    reminderStatus("savedOk");
    paintReminders();
    finish();
  } catch {
    reminderStatus("reminderError");
    finish("error");
  }
};

function checkAlerts() {
  if (!canNotify || Notification.permission !== "granted") return;
  const now = new Date();
  const two = (n) => String(n).padStart(2, "0");
  const time = `${two(now.getHours())}:${two(now.getMinutes())}`;
  const day = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
  for (const item of reminders || []) {
    if (item.time !== time) continue;
    const key = `ss-alert-${item.id}`;
    const marker = `${key}-${day}`;
    let persisted = false;
    try { persisted = localStorage.getItem(key) === day; } catch { /* use in-page deduplication */ }
    if (persisted || noticesSent.has(marker)) continue;
    try {
      new Notification(item.demo ? "Swastha Saathi — DEMO" : "Swastha Saathi", {
        body: t(item.demo ? "demoAlert" : "alertBody"), tag: marker,
      });
      noticesSent.add(marker);
      try { localStorage.setItem(key, day); } catch { /* optional */ }
    } catch {
      alertFailed = true;
      paintReminders();
      return;
    }
  }
}
$("enable-notifications").onclick = async () => {
  if (!canNotify) return;
  try {
    await Notification.requestPermission();
    alertFailed = false;
  } catch { alertFailed = true; }
  paintReminders();
  checkAlerts();
};

paintLanguage();
entry("assistant", t("startReply"));
api("/api/status").then(({ai_configured}) => {
  $("ai-status").textContent = ai_configured
    ? "Optional demo model configured · Prescription details and teach-back remain rule-based"
    : "AI API key not configured · Keyless rule-based demo is available";
}).catch(() => {
  $("ai-status").textContent = "Could not check AI configuration. Try again if the service is unavailable.";
});
api("/api/reminders").then((items) => {
  // Don't overwrite a reminder saved while this initial request was pending.
  if (reminders === null) reminders = items;
  paintReminders();
  checkAlerts();
}).catch(() => reminderStatus("reminderError"));
setInterval(checkAlerts, 12000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) checkAlerts(); });
JS

cat > Dockerfile <<'EOF'
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_THREAD_LIMIT=1
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --user-group --no-create-home app \
    && install -d -o app -g app /data \
    && touch /data/.keep

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py engine.py ./
COPY web ./web

ENV DB_PATH=/data/reminders.sqlite3
USER app
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

cat > docker-compose.yml <<'EOF'
services:
  app:
    build: .
    ports:
      - "127.0.0.1:8000:8000"
    environment:
      DB_PATH: /data/reminders.sqlite3
      LLM_API_KEY: "${LLM_API_KEY:-}"
      LLM_BASE_URL: "${LLM_BASE_URL:-https://api.openai.com/v1}"
      LLM_MODEL: "${LLM_MODEL:-gpt-4o-mini}"
    volumes:
      - reminders:/data
    healthcheck:
      test: ["CMD", "python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/healthz', timeout=2).close()"]
      interval: 5s
      timeout: 4s
      start_period: 10s
      retries: 6

volumes:
  reminders:
EOF

cat > .env.example <<'EOF'
# All optional. Do not commit real credentials.
LLM_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
# For local Uvicorn only. Compose sets its own persistent path.
# DB_PATH=.data/reminders.sqlite3
EOF

cat > .gitignore <<'EOF'
.env
.env.*
!.env.example
.venv/
.data/
__pycache__/
*.py[cod]
*.sqlite3*
.pytest_cache/
playwright-report/
test-results/
.DS_Store
EOF

cat > .dockerignore <<'EOF'
.git
.env*
.venv
.data
**/__pycache__
**/*.pyc
**/*.sqlite3*
tests
playwright-report
test-results
EOF

cat > tests/smoke.py <<'PY'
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
        assert response.status == code, (path, response.status, response.read())
        data = response.read()
        if not data:
            return None
        return json.loads(data) if "application/json" in response.headers.get("Content-Type", "") else data


assert b"Swastha Saathi" in call("/")
assert call("/healthz") == {"status": "ok"}
assert call("/api/status") == {"ai_configured": False}, "Run this suite without an AI key"
rx = call("/api/demo")
for lang, phrase in (
    ("en", "after breakfast and after dinner"),
    ("hi", "नाश्ते के बाद और रात के खाने के बाद"),
    ("mix", "Nashte ke baad aur raat ke khane ke baad"),
):
    result = call("/api/explain", {"rx": rx, "lang": lang, "demo": True})
    assert result["teach"] and result["source"] == "rules" and phrase in result["text"]

changed = {**rx, "dose": "2 tablets", "timing": "after meals"}
text = call("/api/explain", {"rx": changed, "lang": "en"})["text"]
assert "2 tablets" in text and "after meals" in text
assert "breakfast" not in text and "dinner" not in text
result = call("/api/explain", {"rx": {**rx, "timing": "", "duration": ""}})
assert not result["teach"] and "Darj nahi hai" in result["text"]
call("/api/explain", {"rx": {**rx, "medicine": ""}}, code=422)


def turn(text, lang="hi", misses=0, phase="teach"):
    return call("/api/reply", {"rx": rx, "text": text, "lang": lang, "phase": phase, "misses": misses})


wrong = turn("नाश्ते से पहले")
assert wrong["verdict"] == "incorrect"
assert "नाश्ता खत्म" in wrong["text"] and "अब मुझे बताइए" in wrong["text"]
for answer, lang in (
    ("नाश्ते के बाद और रात के खाने के बाद", "hi"),
    ("after breakfast and after dinner", "en"),
    ("nashte ke baad aur raat ke khane ke baad", "mix"),
):
    assert turn(answer, lang)["verdict"] == "correct"
assert turn("after breakfast", "en")["verdict"] == "incorrect"
for ambiguous in (
    "not after breakfast and after dinner",
    "after breakfast and after dinner and after lunch",
    "after breakfast and after dinner with three tablets",
):
    assert turn(ambiguous, "en")["verdict"] == "unclear"
assert "फार्मासिस्ट" in turn("पता नहीं", misses=1)["text"]
assert "5 दिन" in turn("कितने दिन", phase="chat")["text"]

call("/api/ocr", b"not an image", media="image/png", code=422)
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
scan = call("/api/ocr", output.getvalue(), media="image/png")
assert "medicine" in scan["raw"].lower() and "timing" in scan["raw"].lower(), scan
assert "fields" in scan and "flags" in scan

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
PY

cat > tests/browser.py <<'PY'
"""Playwright UI check. Disables recognition to exercise the real text fallback."""
import os

from playwright.sync_api import expect, sync_playwright

BASE = os.getenv("BASE_URL", "http://localhost:8000")
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={"width": 390, "height": 844})
    context.add_init_script("""
        for (const name of ['SpeechRecognition', 'webkitSpeechRecognition']) {
            Object.defineProperty(window, name, {value: undefined, configurable: true});
        }
    """)
    page = context.new_page()
    page.goto(BASE)
    expect(page.locator("h1")).to_have_text("Swastha Saathi")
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
    send("नाश्ते के बाद और रात के खाने के बाद")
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
        row.locator("button").click()
        expect(row).to_have_count(0)
    finally:
        # Isolated to the reminder this test created. A second DELETE may return 404.
        page.request.delete(f"{BASE}/api/reminders/{reminder_id}")
    browser.close()
print("Browser text-fallback journey passed. Real speech and notifications were not tested.")
PY

printf '\nCreated swastha-saathi-reference. Next:\n  cd swastha-saathi-reference\n  docker compose up --build\n'
