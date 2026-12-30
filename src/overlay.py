# The game's Spanish (2026-12-30, companion plan phase 1): names, descriptions, roles, dialogue and quest text come from
# the game's own overlays, synced to data/i18n/es_AR/content (build.py --sync). The game keys its catalogue by the
# English text (client/i18n/locale_catalog.gd), so the site does the same: an English string with an entry gets its
# Spanish; an English string that changed since it was translated has no entry and stays English (the game's fallback).
import contextlib
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "data", "i18n", "es_AR", "content")


def _load():
    out = {}
    for f in sorted(glob.glob(os.path.join(CONTENT, "**", "*.json"), recursive=True)):
        try:
            data = json.load(open(f))
        except ValueError:
            continue
        for entry in (data.get("strings") or {}).values():
            en, es = entry.get("en"), entry.get("es")
            if isinstance(en, str) and isinstance(es, str) and en and es:
                out.setdefault(en, es)
    return out


TR = _load()
_UPPER = {k.upper(): v.upper() for k, v in TR.items()}


def es(text):
    """The game's Spanish for an English string, or None (no entry, or the English changed since)."""
    if not isinstance(text, str) or not text:
        return None
    return TR.get(text) or _UPPER.get(text)


def tr(text, lang):
    """text in lang: Spanish from the overlay when there is one, else the English (as the game falls back)."""
    if lang != "es":
        return text
    return es(text) or text


def has(text):
    return es(text) is not None


# Fields of game data that hold display text. Everything else (ids, numbers, flags) is never touched.
TEXT_KEYS = {"display_name", "description", "lore", "habitat", "species", "rules", "name", "title", "text", "accept",
             "decline", "objective", "lines", "reply", "label", "identity", "territory", "communication", "hierarchy",
             "traits", "summary", "role"}


_MISSING = object()


def sentence(text):
    """'SAL EN LA HERIDA' -> 'Sal en la herida' (Spanish titles are not title-cased)."""
    return text[:1].upper() + text[1:].lower() if text.isupper() else text


class Swap:
    """Swaps display text in shared data dicts to Spanish and back. The site's page builders read the same dicts in
    both languages, so the Spanish pass sees Spanish names everywhere without touching each call site."""

    def __init__(self):
        self.undo = []

    def put(self, obj, key, value):
        """obj[key] = value (a dict, or an object's attribute), undone by restore()."""
        if isinstance(obj, dict):
            self.undo.append((obj, key, obj.get(key, _MISSING)))
            obj[key] = value
        else:
            self.undo.append((obj, key, getattr(obj, key, _MISSING)))
            setattr(obj, key, value)

    def field(self, obj, key):
        """Translate obj[key] (a string or a list of strings) if the overlay has it. Returns True if it changed."""
        v = obj.get(key) if isinstance(obj, dict) else None
        if isinstance(v, str):
            s = es(v)
            if s and s != v:
                self.put(obj, key, s)
                self.put(obj, "_tr_" + key, True)
                return True
        elif isinstance(v, list) and v and all(isinstance(x, str) for x in v):
            new = [es(x) or x for x in v]
            if new != v:
                self.put(obj, key, new)
                self.put(obj, "_tr_" + key, True)
                return True
        return False

    def tree(self, obj, depth=0):
        """Translate the TEXT_KEYS of a data tree (quests, dialogue, abilities, logs)."""
        if depth > 6:
            return
        if isinstance(obj, dict):
            for k in list(obj.keys()):
                v = obj[k]
                if k in TEXT_KEYS and (isinstance(v, str) or (isinstance(v, list) and v and all(isinstance(x, str) for x in v))):
                    self.field(obj, k)
                elif isinstance(v, (dict, list)):
                    self.tree(v, depth + 1)
        elif isinstance(obj, list):
            for x in obj:
                if isinstance(x, (dict, list)):
                    self.tree(x, depth + 1)

    def restore(self):
        for obj, key, old in reversed(self.undo):
            if isinstance(obj, dict):
                if old is _MISSING:
                    obj.pop(key, None)
                else:
                    obj[key] = old
            elif old is _MISSING:
                delattr(obj, key)
            else:
                setattr(obj, key, old)
        self.undo = []


@contextlib.contextmanager
def spanish(prepare):
    """with spanish(fn): fn(swap) translates what it needs; everything is restored on exit."""
    sw = Swap()
    try:
        prepare(sw)
        yield sw
    finally:
        sw.restore()
