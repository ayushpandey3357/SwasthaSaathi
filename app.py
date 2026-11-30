import csv
import io
import json
import math
import os
import re
import sqlite3
import subprocess
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request as UpstreamRequest, build_opener

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.trustedhost import TrustedHostMiddleware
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
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def no_store_api(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.mount("/assets", StaticFiles(directory=ROOT / "web"), name="assets")


class ConfirmedPrescription(BaseModel):
    rx: Prescription
    lang: Language = "mix"
    confirmed: Literal[True]


class ExplanationRequest(ConfirmedPrescription):
    demo: bool = False


class ReplyRequest(ConfirmedPrescription):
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


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _valid_llm_url(base: str) -> str | None:
    parsed = urlparse(base.rstrip("/"))
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        return None
    return base.rstrip("/")


def choose_demo_intro(lang: Language) -> str | None:
    # No prescription, OCR, conversation, or user data goes to the model.
    # Its only allowed output is a selector for one of two vetted introductions.
    base = _valid_llm_url(LLM_BASE)
    if not base:
        return None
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
            f"{base}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {LLM_KEY}", "Content-Type": "application/json"},
        )
        opener = build_opener(_NoRedirect)
        with opener.open(req, timeout=3) as res:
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
    result = reply(body.rx, body.lang, body.text, body.phase, body.misses)
    return {**result, "source": "rules"}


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
        if not math.isfinite(score) or not 0 <= score <= 100:
            score = -1
        line_id = tuple(row.get(k) for k in ("page_num", "block_num", "par_num", "line_num"))
        groups.setdefault(line_id, []).append((word, score))

    lines = [(" ".join(w for w, _ in words), min(c for _, c in words)) for words in groups.values()]
    raw = "\n".join(line for line, _ in lines)[:8000]
    fields = dict.fromkeys(FIELDS, "")
    flags = dict.fromkeys(FIELDS, "missing")
    hits: dict[str, tuple[str, float]] = {}

    if not lines:
        return {"outcome": "empty", "raw": raw, "fields": fields, "flags": flags}

    # Only prefill a single explicit labeled block. Never try to join rows
    # from different medicines or infer fields from free-form handwriting.
    for line, confidence in lines:
        label, sep, value = line.partition(":")
        key = OCR_LABELS.get(label.strip().casefold())
        value = value.strip()
        if not sep or not key or key in hits or ":" in value or ";" in value:
            return {"outcome": "review", "raw": raw, "fields": fields, "flags": dict.fromkeys(FIELDS, "unclear")}
        hits[key] = (value, confidence)

    name, name_score = hits.get("medicine", ("", -1))
    if (
        not name
        or len(name) > 180
        or name_score < 85
        or re.search(r"[/+,&]|\b(?:and|aur)\b|(?:\s|^)और(?:\s|$)", name, re.I)
    ):
        return {"outcome": "review", "raw": raw, "fields": fields, "flags": dict.fromkeys(FIELDS, "unclear")}

    for key, (value, confidence) in hits.items():
        if value and len(value) <= 180 and confidence >= 85:
            fields[key] = value
            flags[key] = "candidate"
        else:
            flags[key] = "unclear"
    return {"outcome": "candidates", "raw": raw, "fields": fields, "flags": flags}


def run_ocr(data: bytes) -> dict:
    try:
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as original:
            if original.width * original.height > MAX_PIXELS:
                raise HTTPException(413, "Image exceeds 12 megapixels")
            normalized = ImageOps.exif_transpose(original).convert("RGB")
            normalized.thumbnail((2400, 2400))
            buffer = io.BytesIO()
            normalized.save(buffer, "PNG")
    except Image.DecompressionBombError as exc:
        raise HTTPException(413, "Image exceeds 12 megapixels") from exc
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError) as exc:
        raise HTTPException(422, "Could not read that image") from exc

    try:
        result = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng+hin", "--psm", "6", "tsv"],
            input=buffer.getvalue(), capture_output=True, timeout=12, check=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(504, "OCR timed out; use manual transcription") from exc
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
