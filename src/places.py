# Place names stay English in Spanish (owner decision 2026-12-30, game commit 1d8633ad; the game's docs/LOCALIZATION.md
# "Place names"). The list is the synced data/i18n/place_names.json: each place's English name, the Spanish article it
# takes and the Spanish renderings that must not come back. "Dash" stays "Dash" (its `terms`).
#   - prose(html): in running Spanish, "a The Scarp" -> "al Scarp", "de The Shallows" -> "de los Shallows",
#     "en The Threshold" -> "en el Threshold". Headings and labels keep the English name whole ("The Scarp").
#   - check(): build warning for every known Spanish rendering (Pozo 3, Pie del Pozo, ...) left in the Spanish output;
#     those are hand-written site strings to fix by hand (lore included: the warning names the file).
import glob
import html as H
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "i18n", "place_names.json")


def _load():
    try:
        with open(PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"places": [], "terms": []}


DATA = _load()
ARTICLE = {p["en"]: p.get("es_article", "") for p in DATA.get("places", [])}
# Spanish words after which "The X" is running prose (prepositions, conjunctions, a few verbs). English left on a
# Spanish page ("to The Scarp") is not touched.
_LEAD = ("a|de|en|por|desde|hasta|hacia|bajo|sobre|con|y|o|entre|para|sin|que|tras|es|son|está|están|cruzá|recorré|"
         "llegá|volvé|subí|bajá|seguí|ves|ver|queda|quedan")
_NAMES = sorted((n for n, a in ARTICLE.items() if a), key=len, reverse=True)
_RX = re.compile(r"\b(" + _LEAD + r")\s+(<a\b[^>]*>)?The (" + "|".join(re.escape(n) for n in _NAMES) + r")\b") if _NAMES else None


_RX = re.compile(_RX.pattern, re.I) if _RX else None
# A sentence that starts with the place and goes on in Spanish: ". The Deep Survey, bajo …" -> ". El Deep Survey, bajo …"
_START = re.compile(r"([.!?]\s+|^)(<a\b[^>]*>)?The (" + "|".join(re.escape(n) for n in _NAMES)
                    + r")\b((?:</a>)?(?:,| es | está | son | están | no | queda | tiene | baja | sube ))") if _NAMES else None


def _sub(m):
    lead, tag, name = m.group(1), m.group(2) or "", m.group(3)
    if lead.startswith("The") or name not in ARTICLE:
        return m.group(0)
    art = ARTICLE[name]
    low = lead.lower()
    if art == "el" and low in ("a", "de"):
        out = ("al " if low == "a" else "del ") + tag + name
        return (out[0].upper() + out[1:]) if lead[0].isupper() else out
    return f"{lead} {art} {tag}{name}"


def _start(m):
    art = ARTICLE.get(m.group(3), "")
    return m.group(1) + (m.group(2) or "") + (art.capitalize() + " " if art else "") + m.group(3) + m.group(4)


def prose(text):
    """Spanish running text: a leading 'The' before a listed place becomes its Spanish article (with al / del)."""
    if not _RX:
        return text
    return _START.sub(_start, _RX.sub(_sub, text))


def renderings():
    return [(p["en"], r) for p in DATA.get("places", []) + DATA.get("terms", []) for r in p.get("renderings", [])]


def check(top=20):
    """Prints Spanish renderings of place names (and Dash) still in the Spanish site. Returns the count."""
    rx = [(en, r, re.compile(r"\b" + re.escape(r) + r"\b", re.I)) for en, r in renderings()]
    hits = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "es", "**", "*.html"), recursive=True)):
        text = H.unescape(re.sub(r"<[^>]+>", " ", open(f, encoding="utf-8").read()))
        for en, r, x in rx:
            n = len(x.findall(text))
            if n:
                hits.setdefault((en, r), []).append((os.path.relpath(f, ROOT), n))
    if not hits:
        return 0
    total = sum(n for v in hits.values() for _f, n in v)
    print(f"place names: {total} Spanish rendering(s) left in es/ (place names stay English: data/i18n/place_names.json):")
    for (en, r), v in sorted(hits.items(), key=lambda kv: -sum(n for _f, n in kv[1]))[:top]:
        files = ", ".join(f for f, _n in v[:3]) + (f" +{len(v) - 3}" if len(v) > 3 else "")
        print(f"  - «{r}» → {en}: {sum(n for _f, n in v)}× in {files}")
    return total
