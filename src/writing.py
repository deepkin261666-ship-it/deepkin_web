# Writing-guide check (companion plan, 2026-12-30). Warnings, never failures: the build lists the site's hand-written
# strings ({"en", "es"} pairs from L()) that break the guide, worst first, so each editing pass has a target.
#   - a sentence over 25 words (the guide asks for 20 at most; 25 is the warning line)
#   - a paragraph of more than 3 sentences
#   - English words inside Spanish prose (names the game keeps in English are capitalised and do not count)
# Game text (names, descriptions, dialogue, quests) comes from the game's overlays and is not checked here.
import gc
import re

MAX_WORDS = 25
MAX_SENTENCES = 3
EN_WORDS = {"the", "and", "with", "your", "you", "from", "when", "this", "that", "are", "is", "of", "for", "its", "it's", "into",
            "only", "every", "which", "there", "their", "they", "have", "has", "will", "can't", "don't", "out", "up", "down"}
_SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“])")
_TAGS = re.compile(r"<[^>]+>|\{[^}]*\}")


def sentences(text):
    text = _TAGS.sub("", text)
    return [x for x in _SENT.split(text.strip()) if x]


def words(text):
    return re.findall(r"[\wÁÉÍÓÚÑáéíóúñü'’-]+", _TAGS.sub("", text))


def problems(text, lang):
    out = []
    ss = sentences(text)
    long_ = [len(words(x)) for x in ss if len(words(x)) > MAX_WORDS]
    if long_:
        out.append(f"{max(long_)}-word sentence")
    if len(ss) > MAX_SENTENCES and len(words(text)) > 60:
        out.append(f"{len(ss)} sentences in one paragraph")
    if lang == "es":
        en = sorted({w for w in words(text) if w in EN_WORDS})
        if en:
            out.append("English words: " + ", ".join(en))
    return out


def pairs():
    """Every {"en": str, "es": str} pair alive in the build (the site's L() strings), deduplicated."""
    seen, out = set(), []
    for obj in gc.get_objects():
        if type(obj) is dict and len(obj) == 2 and "en" in obj and "es" in obj:
            en, es = obj["en"], obj["es"]
            items = [(en, es)] if isinstance(en, str) and isinstance(es, str) else (
                list(zip(en, es)) if isinstance(en, list) and isinstance(es, list) else [])
            for a, b in items:
                if isinstance(a, str) and isinstance(b, str) and (a, b) not in seen:
                    seen.add((a, b))
                    out.append((a, b))
    return out


def report(top=20):
    """Prints the worst offenders; returns the number of flagged strings."""
    flagged = []
    for en, es in pairs():
        p_es, p_en = problems(es, "es"), problems(en, "en")
        if p_es or p_en:
            weight = sum(len(words(x)) for x in sentences(es)) + 30 * any(x.startswith("English") for x in p_es)
            flagged.append((weight, es, p_es, p_en))
    if not flagged:
        return 0
    flagged.sort(key=lambda x: -x[0])
    print(f"writing guide: {len(flagged)} hand-written strings to shorten or fix (worst {min(top, len(flagged))}; docs: README 'Writing guide'):")
    for _w, es, p_es, p_en in flagged[:top]:
        why = "; ".join(["ES " + x for x in p_es] + ["EN " + x for x in p_en])
        print(f"  - {why}: «{es[:90]}{'…' if len(es) > 90 else ''}»")
    return len(flagged)
