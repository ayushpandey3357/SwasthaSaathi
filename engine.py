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
    "You matched the written timing. This check only covers timing. Would you like to save a check-in reminder?",
    "आपने पर्ची का समय सही बताया। यह जाँच केवल समय के लिए है। क्या आप एक रिमाइंडर सहेजना चाहेंगे?",
    "Aapne parchi ka samay sahi bataya. Yeh check sirf timing ke liye hai. Kya aap ek reminder save karna chahenge?",
)
INCORRECT = (
    "That's okay. Let's go over the written timing again, more simply.",
    "कोई बात नहीं। मैं आपको दोबारा आसान तरीके से समझाता हूँ।",
    "Koi baat nahi. Main aapko dobara aasaan tarike se samjhata hoon.",
)
UNCLEAR = (
    "I couldn't match that answer to the timing on the prescription. Please say or type just the timing.",
    "मैं आपके जवाब को पर्ची के समय से मिला नहीं पाया। कृपया केवल समय बोलें या लिखें।",
    "Main aapka jawab parchi ke samay se mila nahi paya. Kripya sirf timing boliye ya likhiye.",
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

_NORMALIZE = str.maketrans("’‘०१२३४५६७८९", "''0123456789")


def fact(value: str) -> str:
    return " ".join(
        unicodedata.normalize("NFC", value).casefold().translate(_NORMALIZE).split()
    )


def utterance(value: str) -> str:
    # For FAQ lookup only. The answer parser below does not remove questions.
    return fact(value).rstrip(" .?!।")


def written(value: str) -> str:
    # Permit a terminal full stop, but not a question mark or an ellipsis.
    return re.sub(r"(?<![.।])[.।]$", "", fact(value)).rstrip()


_MORE_TIMINGS = {
    "ab": ("breakfast के बाद", "नाश्ते के बाद में", "nashta khane ke baad"),
    "ad": ("dinner के बाद", "डिनर के बाद", "रात को खाना खाने के बाद",
           "raat ko khana khane ke baad", "raat ko khana khaane ke baad"),
    "bb": ("breakfast se pehle", "breakfast से पहले", "नाश्ता करने से पहले"),
    "bd": ("dinner se pehle", "रात का खाना खाने से पहले"),
}
_TIMING_ALIASES = {
    fact(phrase): code
    for code, phrases in ALIASES.items()
    for phrase in (*phrases, *_MORE_TIMINGS.get(code, ()))
}
_SHARED_MODIFIER = {
    **dict.fromkeys((
        "after breakfast and dinner", "after dinner and breakfast",
        "breakfast aur dinner ke baad", "nashta aur raat ke khane ke baad",
        "नाश्ते और रात के खाने के बाद",
    ), ("ab", "ad")),
    "before breakfast and dinner": ("bb", "bd"),
}
_TIMING_TEXT = {tuple(sorted(codes)): text for text, codes in TIMING_TARGETS.items()}
_FREQUENCY = {
    "once a day": "once daily", "1 time a day": "once daily",
    "दिन में 1 बार": "once daily", "दिन में एक बार": "once daily",
    "din mein ek baar": "once daily", "din me ek bar": "once daily",
    "twice a day": "twice daily", "2 times a day": "twice daily",
    "दिन में 2 बार": "twice daily", "दिन में दो बार": "twice daily",
    "din mein do baar": "twice daily", "din me do bar": "twice daily",
    "three times a day": "three times daily", "3 times a day": "three times daily",
    "दिन में 3 बार": "three times daily", "दिन में तीन बार": "three times daily",
    "din mein teen baar": "three times daily",
}
_ALLOWED_FREQUENCIES = {
    ("ab", "ad"): ("twice daily",),
    ("ab",): ("once daily",),
    ("ad",): ("once daily",),
    ("am",): ("once daily", "twice daily", "three times daily"),
}
_DOSE_ALIASES = {
    "1 टैबलेट": "1 tablet", "एक टैबलेट": "1 tablet",
    "2 टैबलेट": "2 tablets", "दो टैबलेट": "2 tablets",
    "1 कैप्सूल": "1 capsule", "एक कैप्सूल": "1 capsule",
}
_DAYS = re.compile(r"([1-9][0-9]{0,2}) (?:days?|दिन|din)")

FAQ.update({
    "can you repeat that": "*", "फिर से समझाइए": "*", "phir se samjhao": "*",
    "how many times a day": "frequency", "दिन में कितनी बार": "frequency",
    "din mein kitni baar": "frequency",
    "when should i take it": "timing", "दवा कब लेनी है": "timing",
    "yeh dawa kab leni hai": "timing",
})


def timing_parts(text: str) -> tuple[str, ...] | None:
    if text in _SHARED_MODIFIER:
        return _SHARED_MODIFIER[text]
    parts = re.split(r"\s*,\s*(?:(?:and|aur|और)\s+)?| (?:and|aur|और) ", text)
    if 1 <= len(parts) <= 2 and all(p in _TIMING_ALIASES for p in parts):
        return tuple(sorted(_TIMING_ALIASES[p] for p in parts))
    return None


def canonical(key: str, value: str) -> str:
    value = written(value)
    if key == "frequency":
        return _FREQUENCY.get(value, value)
    if key == "timing":
        return _TIMING_TEXT.get(timing_parts(value), value)
    if key == "dose":
        return _DOSE_ALIASES.get(value, value)
    return value


def target(rx: Prescription) -> tuple[str, ...] | None:
    times = timing_parts(written(rx.timing))
    frequency = canonical("frequency", rx.frequency)
    if frequency not in _ALLOWED_FREQUENCIES.get(times, ()):
        return None
    # Keep automatic grading narrow. The literal read-back is still available
    # for incomplete or free-form prescriptions.
    if canonical("dose", rx.dose) not in WORDS["dose"]:
        return None
    if not _DAYS.fullmatch(written(rx.duration)):
        return None
    return times


def heard_timing(value: str) -> tuple[str, ...] | None:
    answer = fact(value)
    if answer.endswith(("...", "…")):
        return None
    answer = answer.rstrip(" .!।")  # Deliberately retain '?' and '？'.
    for prefix in (
        "i will take the medicine ", "i will take my medicine ",
        "i'll take my medicine ", "i will take it ", "i'll take it ", "i take it ",
        "main yeh dawa ", "main dawa ", "main ",
        "मैं यह दवा ", "मैं ये दवा ", "मैं इसे ", "मैं दवा ", "मैं ",
    ):
        if answer.startswith(prefix):
            answer = answer[len(prefix):]
            break
    for suffix in (
        " ले लूँगा", " ले लूँगी", " ले लूंगा", " ले लूंगी",
        " मैं लूँगा", " मैं लूँगी", " लूँगा", " लूँगी", " लूंगा", " लूंगी",
        " le loonga", " le loongi", " le lunga", " le lungi", " lunga", " lungi",
    ):
        if answer.endswith(suffix):
            answer = answer[:-len(suffix)]
            break
    return timing_parts(answer)


def render_value(key: str, value: str, i: int) -> tuple[str, bool]:
    if not value:
        return NOT_WRITTEN[i], False
    if key == "medicine":
        return value, False
    normalized = canonical(key, value)
    if normalized in WORDS.get(key, {}):
        return WORDS[key][normalized][i], False
    days = _DAYS.fullmatch(normalized) if key == "duration" else None
    if days:
        count = days[1]
        return (
            f"{count} {'day' if count == '1' else 'days'}",
            f"{count} दिन",
            f"{count} din",
        )[i], False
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
