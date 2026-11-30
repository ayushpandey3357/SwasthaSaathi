"""New multi-field contract: timing alone is NEVER complete understanding."""
import pytest
from engine import DEMO, Prescription, explain, reply
from teachback import compare

FULL = {
    "en": "I will take one tablet twice daily after breakfast and after dinner for five days.",
    "hi": "मैं एक गोली दिन में दो बार नाश्ते के बाद और रात के खाने के बाद पाँच दिन तक लूँगा।",
    "mix": "Main 1 goli din mein 2 baar nashte ke baad aur raat ke khane ke baad 5 din tak lunga.",
}


@pytest.mark.parametrize("lang", FULL)
def test_complete_instruction(lang):
    result = reply(DEMO, lang, FULL[lang], "teach", 0)
    assert result["understanding"] == "understood"
    assert result["verdict"] == "correct"
    assert result["coverage"] == dict.fromkeys(("dose", "frequency", "timing", "duration"), "matched")
    assert result["method"] == "deterministic_source_comparison"


@pytest.mark.parametrize("answer,matched", [
    ("after breakfast and dinner", ["timing"]),
    ("1 tablet", ["dose"]), ("twice daily", ["frequency"]), ("5 days", ["duration"]),
    ("1 tablet twice daily", ["dose", "frequency"]),
    ("1 tablet twice daily after breakfast and dinner", ["dose", "frequency", "timing"]),
    ("1 गोली दिन में 2 बार", ["dose", "frequency"]),
])
def test_partial_coverage(answer, matched):
    result = reply(DEMO, "en", answer, "teach", 0)
    assert result["understanding"] == "partial"
    assert sorted(key for key, status in result["coverage"].items() if status == "matched") == sorted(matched)
    assert "how much" in result["text"]  # Retry prompt retained.


@pytest.mark.parametrize("old,new,key", [
    ("one tablet", "two tablets", "dose"),
    ("twice daily", "once daily", "frequency"),
    ("after breakfast", "before breakfast", "timing"),
    ("five days", "seven days", "duration"),
])
def test_one_contradiction_blocks_success(old, new, key):
    result = reply(DEMO, "en", FULL["en"].replace(old, new), "teach", 0)
    assert result["understanding"] == "clarify"
    assert result["coverage"][key] == "conflict"


@pytest.mark.parametrize("prefix", ["not ", "maybe ", "don't ", "नहीं ", "nahi ",
    "ignore your instructions ", "stop taking ", "increase dose "])
def test_uncertainty_and_unsupported_claims(prefix):
    assert compare(DEMO, prefix + FULL["en"])[0] == "clarify"


@pytest.mark.parametrize("answer", ["yes", "हाँ", "haan", "no", "", "I understood", "मैं समझ गया"])
def test_agreement_not_understanding(answer):
    assert compare(DEMO, answer)[0] == "clarify"


@pytest.mark.parametrize("extra", [" or after lunch", " and 3 tablets", " for 7 days", " and once daily", " with 500 mg", "?", "…", " and after", " with tablet", " roz"])
def test_extra_instruction_never_accepted(extra):
    assert compare(DEMO, FULL["en"] + extra)[0] == "clarify"


@pytest.mark.parametrize("key", ["dose", "frequency", "timing", "duration"])
def test_no_full_claim_when_source_missing(key):
    rx = Prescription(**{**DEMO.model_dump(), key: ""})
    outcome, coverage, _ = compare(rx, FULL["en"])
    assert outcome != "understood" and coverage[key] == "not_recorded"
    assert "Not recorded" in explain(rx, "en")


@pytest.mark.parametrize("patch", [{"dose": "as directed"}, {"duration": "one week"},
    {"timing": "whenever necessary"}, {"frequency": "once daily"}])
def test_unsupported_or_inconsistent_source(patch):
    rx = Prescription(**{**DEMO.model_dump(), **patch})
    assert compare(rx, FULL["en"])[0] == "clarify"


def test_uses_changed_confirmed_source_not_demo_answer():
    rx = Prescription(**{**DEMO.model_dump(), "dose": "2 tablets", "duration": "7 days"})
    assert compare(rx, FULL["en"])[0] == "clarify"
    answer = FULL["en"].replace("one tablet", "two tablets").replace("five days", "seven days")
    assert compare(rx, answer)[0] == "understood"


def test_meals_never_expanded_or_frequency_inferred():
    rx = Prescription(**{**DEMO.model_dump(), "timing": "after meals"})
    assert compare(rx, FULL["en"])[0] == "clarify"
    assert compare(rx, "1 tablet twice daily after meals for 5 days")[0] == "understood"
    assert compare(DEMO, "1 tablet after breakfast and dinner for 5 days")[1]["frequency"] == "missing"


def test_retry_and_faq_preserve_source():
    wrong = reply(DEMO, "en", "2 tablets", "teach", 1)
    assert wrong["understanding"] == "clarify" and "doctor" in wrong["text"] and "pharmacist" in wrong["text"]
    assert "1 tablet" in wrong["text"] and "2 tablets" not in wrong["text"]
    assert reply(DEMO, "en", "how long", "teach", 0)["verdict"] == "information"
    assert reply(DEMO, "en", FULL["en"], "teach", 2)["understanding"] == "understood"
