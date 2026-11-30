"""Conservative multi-field source comparison, not an LLM or clinical assessment.

Recognizes a closed multilingual grammar. Unknown words, alternatives, questions,
negation and unsupported source instructions never produce an understood result.
No dose/frequency is inferred from meal timing or vice versa.
"""
import re

from engine import (
    ASK, GET_HELP, LABELS, LANG_INDEX, PAIR_RETRY, Prescription,
    _FREQUENCY, _SHARED_MODIFIER, _TIMING_ALIASES, canonical, fact, render_value, target,
)

CHECK_FIELDS = ("dose", "frequency", "timing", "duration")
NUMBER_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "एक": "1", "दो": "2", "तीन": "3", "चार": "4", "पाँच": "5", "पांच": "5",
    "छह": "6", "सात": "7", "आठ": "8", "नौ": "9", "दस": "10",
    "ek": "1", "do": "2", "teen": "3", "chaar": "4", "paanch": "5", "panch": "5",
}


def phrase(pattern):
    # Whitespace boundaries preserve Devanagari combining marks (unlike \b).
    return re.compile(r"(?<!\S)(?:" + pattern + r")(?!\S)")


def clean(value):
    return " ".join(re.sub(r"[.,;:!।\n]+", " ", fact(value)).split())


def normalize(value):
    value = clean(value)
    for word, digit in NUMBER_WORDS.items():
        value = phrase(re.escape(word)).sub(digit, value)
    return value


def consume_aliases(text, aliases):
    found = []
    for alias, value in sorted(aliases.items(), key=lambda item: -len(item[0])):
        pattern = phrase(re.escape(alias))
        found.extend([value] * len(pattern.findall(text)))
        text = pattern.sub(" ", text)
        text = " ".join(text.split())
    return text, found


FREQUENCIES = {normalize(k): v for k, v in _FREQUENCY.items()}
for value in ("once daily", "twice daily", "three times daily"):
    FREQUENCIES[value] = value
for count in range(1, 13):
    value = {1: "once daily", 2: "twice daily", 3: "three times daily"}.get(count, f"{count} times daily")
    for alias in (f"{count} times a day", f"{count} time a day", f"{count} times daily",
                  f"दिन में {count} बार", f"din mein {count} baar", f"din me {count} bar"):
        FREQUENCIES[alias] = value

TIMINGS = {normalize(k): tuple(v) for k, v in _SHARED_MODIFIER.items()}
TIMINGS.update({normalize(k): (v,) for k, v in _TIMING_ALIASES.items()})
DOSE_PATTERN = phrase(r"([0-9]+)\s+(tablets?|capsules?|goli|goliyan|गोली|गोलियाँ|टैबलेट|कैप्सूल)")
DURATION_PATTERN = phrase(r"([0-9]+)\s+(?:days?|दिन|din)")
# Only grammatical scaffolding is ignored; instructions such as 'stop', 'skip',
# 'increase', 'instead', 'or', or unknown medicines are NOT discarded.
FILLER = """i i'll will take it my this medicine dawa main yeh
    mein tak aur le lunga lungi loonga loongi liya for and of the in a
    मैं यह ये इसे दवा लूँगा लूँगी लूंगा लूंगी ले तक और
    dose dosage frequency timing duration khurak samay
    खुराक समय अवधि"""
FILLER_WORDS = set(FILLER.split())
UNCERTAINTY = phrase(r"not|no|never|don't|cannot|maybe|perhaps|or|nahi|nahin|ya|kya|नहीं|मत|या|क्या|शायद")


def compare(rx: Prescription, text: str):
    answer = normalize(text)
    uncertain = bool(UNCERTAINTY.search(answer) or any(c in text for c in ("?", "？", "…")) or "..." in text)
    # Medicine is the visible context; its name need not be repeated. If repeated,
    # only this exact confirmed name is accepted, not an inferred medicine alias.
    answer = phrase(re.escape(normalize(rx.medicine))).sub(" ", answer)
    answer = " ".join(answer.split())
    heard = {key: [] for key in CHECK_FIELDS}
    def dose(match):
        unit = match[2]
        capsule = unit.startswith("capsule") or unit == "कैप्सूल"
        count = match[1]
        heard["dose"].append(f"{count} {'capsule' if capsule else 'tablet'}" + ("s" if count != "1" else ""))
        return " "
    answer = DOSE_PATTERN.sub(dose, answer)
    answer = " ".join(answer.split())
    answer, heard["frequency"] = consume_aliases(answer, FREQUENCIES)
    def duration(match):
        heard["duration"].append(f"{match[1]} days")
        return " "
    answer = DURATION_PATTERN.sub(duration, answer)
    answer = " ".join(answer.split())
    answer, parts = consume_aliases(answer, TIMINGS)
    heard["timing"] = [code for codes in parts for code in codes]
    residue = [word for word in answer.split() if word not in FILLER_WORDS]
    uncertain |= bool(residue)
    coverage = {}
    for key in CHECK_FIELDS:
        raw = getattr(rx, key)
        if not raw:
            coverage[key] = "not_recorded"
            continue
        expected = canonical(key, raw)
        if key == "duration":
            match = re.fullmatch(r"([1-9][0-9]{0,2}) (?:days?|दिन|din)", expected)
            expected = f"{match[1]} days" if match else None
        elif key == "timing":
            from engine import timing_parts, written
            expected = timing_parts(written(raw))
        elif key == "dose":
            expected = expected if expected in {"1 tablet", "2 tablets", "1 capsule"} else None
        elif key == "frequency":
            expected = expected if expected in {"once daily", "twice daily", "three times daily"} else None
        if expected is None:
            coverage[key] = "uncheckable"
        elif not heard[key]:
            coverage[key] = "missing"
        elif key == "timing":
            values = heard[key]
            coverage[key] = ("matched" if sorted(values) == sorted(expected)
                             else "partial" if len(values) == len(set(values)) and set(values) < set(expected)
                             else "conflict")
        else:
            coverage[key] = "matched" if heard[key] == [expected] else "conflict"
    # Unsupported/inconsistent source must never yield a full understanding claim.
    supported = target(rx) is not None
    if uncertain or "conflict" in coverage.values() or not supported:
        outcome = "clarify"
    elif all(status == "matched" for status in coverage.values()):
        outcome = "understood"
    elif any(status in {"matched", "partial"} for status in coverage.values()):
        outcome = "partial"
    else:
        outcome = "clarify"
    return outcome, coverage, uncertain


LEAD = {
    "understood": (
        "Your answer matched the confirmed amount, frequency, timing and duration. Would you like an optional check-in reminder?",
        "आपका जवाब पुष्टि की हुई मात्रा, कितनी बार, समय और अवधि से मिला। क्या आप चाहें तो एक रिमाइंडर बनाएँगे?",
        "Aapka jawab confirm ki hui matra, kitni baar, samay aur kitne din se mila. Kya aap optional check-in reminder chahenge?",
    ),
    "partial": (
        "You recalled part of the instruction. Let's review the remaining points together.",
        "आपको निर्देश का कुछ हिस्सा याद है। बाकी बातें साथ में फिर समझते हैं।",
        "Aapko instruction ka kuch hissa yaad hai. Baaki baatein saath mein phir samajhte hain.",
    ),
    "clarify": (
        "That's okay. I couldn't safely match the whole answer. Let's use the confirmed source again, one point at a time.",
        "कोई बात नहीं। मैं पूरे जवाब को भरोसे से मिला नहीं पाया। पुष्टि की हुई जानकारी एक-एक करके फिर समझते हैं।",
        "Koi baat nahi. Main poore jawab ko bharose se mila nahi paya. Confirm ki hui jaankari ek-ek karke phir samajhte hain.",
    ),
}
LIMIT = (
    "This is a deterministic source comparison, not a clinical assessment or proof of safe medicine use.",
    "यह पर्ची से नियम-आधारित तुलना है, चिकित्सा जाँच या सुरक्षित दवा उपयोग का प्रमाण नहीं।",
    "Yeh parchi se rules-based tulna hai, medical jaanch ya safe dawa use ka proof nahi.",
)


def evaluate(rx, lang, text, misses):
    i = LANG_INDEX[lang]
    outcome, coverage, uncertain = compare(rx, text)
    lines = [LEAD[outcome][i]]
    if outcome != "understood":
        for key in CHECK_FIELDS:
            value, _ = render_value(key, getattr(rx, key), i)
            lines.append(f"{LABELS[key][i]}: {value}")
        if coverage["timing"] == "conflict" and target(rx) == ("ab", "ad"):
            lines.append(PAIR_RETRY[i])
        if misses >= 1 or target(rx) is None:
            lines.append(GET_HELP[i])
        lines.append(ASK[i])
    lines.append(LIMIT[i])
    verdict = "correct" if outcome == "understood" else "unclear" if uncertain or target(rx) is None else "incorrect"
    return {"text": "\n".join(lines), "verdict": verdict, "understanding": outcome,
            "coverage": coverage, "scope": list(CHECK_FIELDS), "method": "deterministic_source_comparison"}
