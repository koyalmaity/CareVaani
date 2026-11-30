"""Turns brain output into natural, clear spoken text for elderly listeners in Hindi, Marathi, and English."""
import re

_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]+", flags=re.UNICODE)
_URL = re.compile(r"https?://\S+")
_MD = re.compile(r"[*_`#>~]+")
_BULLET = re.compile(r"^\s*[-•\d]+[.)]?\s+", flags=re.MULTILINE)
_TIME_RE = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")

_UNITS_EN = {
    r"\bmg\b": " milligram",
    r"\bml\b": " millilitre",
    r"\bmcg\b": " microgram",
    r"\bBP\b": "blood pressure",
    r"\bOD\b": "once a day",
    r"\bBD\b": "twice a day",
    r"\bDr\.\s*": "Doctor ",
    r"\b112\b": "one one two",
    r"\b108\b": "one zero eight",
    r"\b14567\b": "one four five six seven",
    r"\b1930\b": "one nine three zero",
}

_UNITS_HI = {
    r"\bCareVaani\b": "केयरवाणी",
    r"\bDr\.\s*": "डॉक्टर ",
    r"\bAsha Sharma\b": "आशा शर्मा",
    r"\bAsha\b": "आशा",
    r"\bRohan Sharma\b": "रोहन शर्मा",
    r"\bRohan\b": "रोहन",
    r"\bDeshmukh\b": "देशमुख",
    r"\bWhatsApp\b": "व्हाट्सएप",
    r"\bOTP\b": "ओटीपी",
    r"\bUPI\b": "यूपीआई",
    r"\bSOS\b": "एस ओ एस",
    r"\bmg\b": " मिलीग्राम",
    r"\bml\b": " मिलीलीटर",
    r"\bmcg\b": " माइक्रोग्राम",
    r"\bBP\b": "ब्लड प्रेशर",
    r"\b112\b": "एक एक दो",
    r"\b108\b": "एक शून्य आठ",
    r"\b14567\b": "एक चार पांच छह सात",
    r"\b1930\b": "एक नौ तीन शून्य",
}

_UNITS_MR = {
    r"\bCareVaani\b": "केअरवाणी",
    r"\bDr\.\s*": "डॉक्टर ",
    r"\bAsha Sharma\b": "आशा शर्मा",
    r"\bAsha\b": "आशा",
    r"\bRohan Sharma\b": "रोहन शर्मा",
    r"\bRohan\b": "रोहन",
    r"\bDeshmukh\b": "देशमुख",
    r"\bWhatsApp\b": "व्हॉट्सॲप",
    r"\bOTP\b": "ओटीपी",
    r"\bUPI\b": "यूपीआय",
    r"\bSOS\b": "एस ओ एस",
    r"\bmg\b": " मिलीग्रॅम",
    r"\bml\b": " मिलीलिटर",
    r"\bmcg\b": " मायक्रोग्रॅम",
    r"\bBP\b": "रक्तदाब",
    r"\b112\b": "एक एक दोन",
    r"\b108\b": "एक शून्य आठ",
    r"\b14567\b": "एक चार पाच सहा सात",
    r"\b1930\b": "एक नऊ तीन शून्य",
}


def _format_spoken_time(match: re.Match, language: str) -> str:
    hour = int(match.group(1))
    minute = int(match.group(2))
    if language == "hi":
        period = "सुबह" if hour < 12 else "दोपहर" if hour < 17 else "शाम" if hour < 20 else "रात"
        h12 = hour % 12 or 12
        return f"{period} {h12} बजकर {minute} मिनट" if minute else f"{period} {h12} बजे"
    if language == "mr":
        period = "सकाळी" if hour < 12 else "दुपारी" if hour < 17 else "संध्याकाळी" if hour < 20 else "रात्री"
        h12 = hour % 12 or 12
        return f"{period} {h12} वाजून {minute} मिनिटांनी" if minute else f"{period} {h12} वाजता"
    suffix = "AM" if hour < 12 else "PM"
    h12 = hour % 12 or 12
    return f"{h12}:{minute:02d} {suffix}" if minute else f"{h12} {suffix}"


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?।])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def clean_for_speech(text: str, language: str = "en", max_sentences: int = 4) -> str:
    lang = (language or "en").split("-")[0].lower().strip()
    text = _URL.sub("", text)
    text = _EMOJI.sub("", text)
    text = _BULLET.sub("", text)
    text = _MD.sub("", text)
    text = _TIME_RE.sub(lambda m: _format_spoken_time(m, lang), text)

    table = _UNITS_HI if lang == "hi" else _UNITS_MR if lang == "mr" else _UNITS_EN
    for pattern, repl in table.items():
        flags = 0 if pattern == r"\bBP\b" else re.IGNORECASE
        text = re.sub(pattern, repl, text, flags=flags)

    # Ensure clean spacing after Devanagari danda or commas for natural pauses
    text = re.sub(r"।([^\s])", r"। \1", text)
    text = re.sub(r"\s*\n+\s*", ". ", text)
    text = re.sub(r"\s{2,}", " ", text).strip()

    sentences = split_sentences(text)
    if len(sentences) > max_sentences:
        sentences = sentences[: max_sentences - 1] + [sentences[-1]]
    return " ".join(sentences)
