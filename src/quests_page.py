# The Quests page (quests.html, 0.17.0): every quest in the game in one table, with filters (type, level, where, daily,
# unlocks a place, gives gear), search, sort, and the reader's own progress (the quest checklists' localStorage).
# No spoilers: the title, who gives it, where, the level it fits, the reward. The steps stay on each quest's page,
# behind its DATOS CLASIFICADOS panels. Built from the synced quests, people, creatures and quest gates.
import json
import os

import wiki as WK
from i18n import L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TYPES = {"story": L("Story", "Historia"), "errand": L("Errand", "Encargo"), "hunt": L("Hunt", "Cacería"),
         "bounty": L("Bounty", "Recompensa")}
BANDS = [(1, 7), (8, 14), (15, 21), (22, 28), (29, 99)]
T = {
    "title": L("Quests", "Misiones"),
    "kicker": L("Every quest", "Todas las misiones"),
    "head": L("Who needs a hand below", "Quién necesita una mano abajo"),
    "lead": L("Every quest in the game: who gives it, where, the level it fits and what it pays. No spoilers here.",
              "Todas las misiones del juego: quién la da, dónde, para qué nivel y qué paga. Acá no hay spoilers."),
    "q": L("Search a quest, person or place…", "Buscá una misión, persona o lugar…"),
    "type": L("Type", "Tipo"), "level": L("Level", "Nivel"), "where": L("Where", "Dónde"), "all": L("All", "Todas"),
    "any": L("Anywhere", "Cualquier lugar"), "daily": L("Daily", "Diarias"), "unlocks": L("Unlocks a place", "Abre un lugar"),
    "gear": L("Gives gear", "Da equipo"), "todo": L("Not done yet", "Sin terminar"),
    "quest": L("Quest", "Misión"), "giver": L("Giver", "La da"), "fits": L("Fits level", "Nivel"), "reward": L("Reward", "Premio"),
    "repeat": L("Repeats", "Se repite"), "opens": L("Opens", "Abre"), "progress": L("You", "Vos"),
    "every": L("Every {h} h", "Cada {h} h"), "after": L("After", "Después de"), "needs": L("Needs level {n}", "Pide nivel {n}"),
    "none": L("No quest matches. Clear a filter.", "Ninguna misión coincide. Sacá un filtro."),
    "clear": L("Clear filters", "Sacar filtros"),
    "how": L("Tap a quest for its steps as a checklist. Your ticks stay in this browser.",
             "Tocá una misión para ver sus pasos como lista. Tus tildes quedan en este navegador."),
    "guide": L("Not sure where to start? Follow the <a href=\"guide.html\">growth guide</a>.",
               "¿No sabés por dónde empezar? Seguí la <a href=\"guide.html\">guía para crecer</a>."),
    "n": L("{n} quests", "{n} misiones"),
}


def tt(k, lang, **kw):
    s = T[k][lang]
    return s.format(**kw) if kw else s


def kind(q):
    """Story (a long chain), bounty (repeats), hunt (kill and report) or errand (the rest)."""
    if q.get("repeatable"):
        return "bounty"
    goals = [s.get("goal", {}).get("type") for s in q["steps"]]
    if len(goals) >= 5 or q.get("min_level"):
        return "story"
    if set(goals) <= {"kill", "talk_to"} and "kill" in goals:
        return "hunt"
    return "errand"


def _goal_level(goal):
    """The level a goal asks for: a level step's minimum, or the band of the easiest creature that counts (kill this OR
    that); one of several options (any_of) asks for the easiest option."""
    gt = goal.get("type")
    if gt == "level":
        return goal.get("min", 1)
    if gt == "kill":
        tiers = [(WK.MOBS.get(m) or {}).get("hunt_tier") for m in goal.get("targets") or ([goal["target"]] if goal.get("target") else [])]
        tiers = [t for t in tiers if t]
        return 1 + 7 * (min(tiers) - 1) if tiers else 1
    if gt == "any_of":
        return min([_goal_level(o.get("goal", {})) for o in goal.get("options", [])] or [1])
    return 1


def fit_level(q):
    """The level the quest fits: its own minimum, or the hardest step (a level step, or the hunting-tier band of the
    creatures a kill step asks for)."""
    return max([q.get("min_level") or 1] + [_goal_level(st.get("goal", {})) for st in q["steps"]])


def gates():
    """{quest id: [zone ids it opens]} from the synced quest gates (a passage's far end)."""
    try:
        data = json.load(open(os.path.join(ROOT, "data", "world", "quest_gates.json")))
    except (OSError, ValueError):
        return {}
    far = {}
    for c in WK.WORLD.get("connections", []):
        ends = c.get("ends", [])
        for i, end in enumerate(ends):
            if end.get("transition") is not None and len(ends) == 2:
                far[end["transition"]] = ends[1 - i]["zone"]
    out = {}
    for g in data.get("passages", []):
        z = far.get(g["passage"])
        if z:
            out.setdefault(g["quest"], []).append(z)
    return out


def band_of(lv):
    return next(i for i, (a, b) in enumerate(BANDS) if a <= lv <= b)


def band_label(i):
    a, b = BANDS[i]
    return f"{a}+" if b >= 99 else f"{a}–{b}"


def page(lang, page_fn, header):
    WK.CUR_LANG[0] = lang
    WK.use_aliases(lang)
    lk = lambda cid: WK.lk(cid, lang, here="")  # noqa: E731
    opens = gates()
    titles = {q["id"]: WK.quest_title(q) for q in WK.QUESTS}
    rows, zones = [], {}
    for q in sorted(WK.QUESTS, key=lambda q: (fit_level(q), kind(q) != "story", titles[q["id"]])):
        k = kind(q)
        lv = fit_level(q)
        giver = WK.PEOPLE.get(q.get("giver")) or {}
        zid = giver.get("zone")
        zid = WK.SUB_FLOORS.get(zid, zid) if hasattr(WK, "SUB_FLOORS") else zid
        if zid:
            zones[zid] = WK.REG[zid].name if zid in WK.REG else zid
        xp = q.get("reward", {}).get("xp", 0)
        items = q.get("reward_items", [])
        gear = any(WK.ALL_ITEMS.get(r["item"], {}).get("equipment_slot") for r in items)
        reward = f'<b>{WK.n(xp, lang)} XP</b>' + "".join(
            f'<span class="qr-it">{WK.img(r["item"], "ticon", 40).replace("../../", "../")}{lk(r["item"])}'
            + (f' ×{WK.n(r["quantity"], lang)}' if r.get("quantity", 1) > 1 else "") + "</span>" for r in items)
        rep = q.get("repeatable")
        rep_txt = tt("every", lang, h=WK.n(round(rep.get("cooldown_seconds", 0) / 3600), lang)) if rep else "—"
        op = opens.get(q["id"], [])
        req = [r for r in q.get("requires", []) if r in titles]
        sub = ""
        if req:
            sub += f'<small class="qx-sub">{WK.e(tt("after", lang))}: ' + ", ".join(lk(r) for r in req) + "</small>"
        if q.get("min_level"):
            sub += f'<small class="qx-sub">{WK.e(tt("needs", lang, n=q["min_level"]))}</small>'
        search = " ".join([titles[q["id"]], q["title"], giver.get("name", ""), zones.get(zid, ""), TYPES[k]["en"], TYPES[k]["es"]]).lower()
        rows.append(
            f'<tr data-q="{WK.e(search)}" data-type="{k}" data-band="{band_of(lv)}" data-zone="{WK.e(zid or "")}"'
            f' data-rep="{1 if rep else 0}" data-unl="{1 if op else 0}" data-gear="{1 if gear else 0}" data-id="{WK.e(q["id"])}" data-steps="{len(q["steps"])}">'
            f'<td class="tn" data-v="{WK.e(titles[q["id"]].lower())}"><span class="tn-in"><span class="tn-t">'
            f'<a href="wiki/{WK.S.quest(q["id"])[5:]}">{WK.e(titles[q["id"]])}</a>'
            f' <span class="qx-type qx-{k}">{WK.e(TYPES[k][lang])}</span>{sub}</span></span></td>'
            f'<td data-v="{WK.e(giver.get("name", ""))}">{lk(q["giver"]) if giver else "—"}</td>'
            f'<td data-v="{WK.e(zones.get(zid, ""))}">{lk(zid) if zid else "—"}</td>'
            f'<td class="n" data-v="{lv}">{lv}+</td>'
            f'<td data-v="{xp}">{reward}</td>'
            f'<td data-v="{1 if rep else 0}">{WK.e(rep_txt)}</td>'
            f'<td data-v="{len(op)}">{", ".join(lk(z) for z in op) or "—"}</td>'
            f'<td class="qx-me" data-v="0"><span class="qx-prog" aria-live="off">—</span></td></tr>')
    chip = lambda grp, val, label, on=False: (  # noqa: E731
        f'<button type="button" class="chip" data-{grp}="{val}" aria-pressed="{"true" if on else "false"}">{WK.e(label)}</button>')
    types = chip("type", "", tt("all", lang), True) + "".join(chip("type", k, TYPES[k][lang]) for k in TYPES)
    bands = chip("band", "", tt("all", lang), True) + "".join(chip("band", str(i), band_label(i)) for i in range(len(BANDS))
                                                            if any(band_of(fit_level(q)) == i for q in WK.QUESTS))
    opts = f'<option value="">{WK.e(tt("any", lang))}</option>' + "".join(
        f'<option value="{WK.e(z)}">{WK.e(nm)}</option>' for z, nm in sorted(zones.items(), key=lambda x: x[1]))
    toggles = "".join(chip("flag", f, tt(lbl, lang)) for f, lbl in (("rep", "daily"), ("unl", "unlocks"), ("gear", "gear"), ("todo", "todo")))
    heads = [("quest", "text", True), ("giver", "text", False), ("where", "text", False), ("fits", "num", True), ("reward", "num", True),
             ("repeat", "num", False), ("opens", "num", False), ("progress", "num", True)]
    th = "".join(f'<th scope="col" data-sort="{s}"{" data-key" if key else ""}>{WK.e(tt(h, lang))}</th>' for h, s, key in heads)
    tools = f"""<div class="qx-tools" id="qx-tools">
<div class="ifilter" role="search"><label><span class="sr">{WK.e(tt("q", lang))}</span>
<input type="search" id="qx-q" placeholder="{WK.e(tt("q", lang))}" autocomplete="off" spellcheck="false"></label>
<output id="qx-n" aria-live="polite"></output></div>
<div class="qx-row"><span class="qx-lab">{WK.e(tt("type", lang))}</span><div class="chips" role="group" aria-label="{WK.e(tt("type", lang))}">{types}</div></div>
<div class="qx-row"><span class="qx-lab">{WK.e(tt("level", lang))}</span><div class="chips" role="group" aria-label="{WK.e(tt("level", lang))}">{bands}</div></div>
<div class="qx-row"><label class="qx-lab" for="qx-zone">{WK.e(tt("where", lang))}</label><select id="qx-zone">{opts}</select></div>
<div class="qx-row"><span class="qx-lab">+</span><div class="chips" role="group">{toggles}</div></div>
</div>"""
    body = header(lang, tt("kicker", lang), tt("head", lang), tt("lead", lang), "shots/world_c3_site_camp.webp")
    body += (f'<div class="wrap qx">{tools}<p class="note">{WK.e(tt("how", lang))} {tt("guide", lang)}</p>'
             f'<div class="tablewrap itable"><table class="data sortable" id="t-quests"><thead><tr>{th}</tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></div>'
             f'<p class="qx-none" id="qx-none" hidden>{WK.e(tt("none", lang))} <button type="button" class="chip" id="qx-clear">{WK.e(tt("clear", lang))}</button></p>'
             f'<p class="note">{WK.e(tt("n", lang, n=len(rows)))}</p></div>')
    WK.use_aliases("en")
    return page_fn(lang, "quests", tt("title", lang), body, desc=tt("lead", lang),
                   extra_head='<script defer src="../assets/js/quests.js"></script>')
