# Answer-first lines (companion plan phase 1, 2026-12-30): one short block under the title of an item, creature or quest
# page that answers "where do I get it / what is it for / is it worth it" before any table. Generated from the data only,
# so it never goes stale like hand-written copy did ("Today it only weighs" above a $55 buyer). Writing guide: action
# first, short sentences, voseo, no English in Spanish prose except names.
import wiki as K
from i18n import L
from wiki import CONST, DROPPED, FOUND, ITEMS, MOBS, PEOPLE, QUESTS, ZONE_MOBS, e, lk, n, pct

T = {
    "map": L("Show on the map", "Ver en el mapa"),
    "get": L("Get it", "Conseguilo"), "use": L("Use it", "Usalo"), "sell": L("Sell it", "Vendelo"),
    "where": L("Where", "Dónde"), "drops": L("Drops", "Suelta"), "reward": L("Reward", "Premio"), "from": L("Given by", "La da"),
    "buy": L("{who} sells it: {price}", "Vende {who}: {price}"),
    "forge": L("{who} forges it: {price} + materials", "Forja {who}: {price} + materiales"),
    "drop": L("Dropped by {mob}", "Sueltan: {mob}"),
    "ground": L("On the ground in {zone}", "En el suelo de {zone}"),
    "drill": L("Drill it in {zone}", "Se perfora en {zone}"),
    "cache": L("VDI excavation caches ({p})", "Cofres de excavación VDI ({p})"),
    "quest": L("Quest reward: {quest}", "Premio de misión: {quest}"),
    "crate": L("Inside {crate}", "Dentro de {crate}"),
    "more": L("+{n} more", "+{n} más"),
    "u_weapon": L("{fam} weapon, tier {t}: needs level {lv}", "Arma de {fam}, rango {t}: pide nivel {lv}"),
    "u_ammo": L("Ammunition for {n} weapons", "Munición para {n} armas"),
    "u_forge": L("{who} forges {n} weapons with it", "{who} forja {n} armas con esto"),
    "u_wear": L("Wear it: {slot}", "Se usa en: {slot}"),
    "u_eat": L("Heals {hp}", "Cura {hp}"),
    "s_best": L("{who} pays {price}", "{who} paga {price}"),
    "s_none": L("No trader buys it", "Ningún comerciante lo compra"),
    "hunt": L("Hunting tier", "Rango de caza"),
    "rank_normal": L("normal", "común"), "rank_elite": L("elite", "élite"), "rank_boss": L("boss", "jefe"),
    "q_xp": L("{xp} XP", "{xp} XP"), "q_repeat": L("repeats every {h} h", "se repite cada {h} h"), "q_once": L("once", "una vez"),
    "q_steps": L("{n} steps", "{n} pasos"),
}


_PINS = {}


def pin_link(cid, lang, label_key="map"):
    """'📍 Show on the map' to world.html?pin=<id> when the map knows where it is."""
    if "p" not in _PINS:
        import routes as RT
        import wiki_mech as MX
        _PINS["p"] = RT.pins(K, MX)
    zs = _PINS["p"].get(cid)
    if not zs:
        return ""
    return f'<a class="wk-pin" href="../world.html?pin={e(cid)}#map">📍 {e(tt(label_key, lang))}</a>'


def tt(key, lang, **kw):
    v = T[key][lang]
    return v.format(**kw) if kw else v


def _row(label, inner):
    return f'<li><b>{e(label)}</b> <span>{inner}</span></li>' if inner else ""


def _block(rows):
    rows = [r for r in rows if r]
    return f'<ul class="wk-ans">{"".join(rows)}</ul>' if rows else ""


def _join(parts, lang, top=2):
    parts = [p for p in parts if p]
    if not parts:
        return ""
    out = " · ".join(parts[:top])
    if len(parts) > top:
        out += " · " + e(tt("more", lang, n=n(len(parts) - top, lang)))
    return out


def item_get(it, lang):
    import wiki_mech as MX
    iid = it["id"]
    out = []
    shops = [(b, npc) for npc, b, _s, _st in MX.shop_rows_for(iid) if b is not None]
    for b, npc in sorted(shops, key=lambda x: x[0]):
        if MX.cost_items_of(npc, iid):
            out.append(tt("forge", lang, who=lk(npc), price=MX.price(b, lang)))
        else:
            out.append(tt("buy", lang, who=lk(npc), price=MX.price(b, lang)))
    scrap = CONST.get("SCRAP_COMPONENT_ID", "item.scrap_component")
    if iid != scrap:
        ds = [(mid, ch) for mid, ch, _a, _b in sorted(DROPPED.get(iid, []), key=lambda x: -x[1]) if mid not in K.PRIVATE_MOBS]
        if ds:
            out.append(tt("drop", lang, mob=", ".join(f'{lk(mid)} {e(pct(ch, lang))}' for mid, ch in ds[:2])
                          + (" " + e(tt("more", lang, n=n(len(ds) - 2, lang))) if len(ds) > 2 else "")))
    seen = set()
    for kind, a, q, extra in FOUND.get(iid, []):
        key = (kind, a)
        if key in seen:
            continue
        seen.add(key)
        if kind == "reward":
            out.append(tt("quest", lang, quest=lk(a)))
        elif kind == "cache" and ("cache",) not in seen:
            seen.add(("cache",))
            out.append(tt("cache", lang, p=pct(q, lang)))
        elif kind == "drill":
            out.append(tt("drill", lang, zone=lk(a)))
        elif kind == "ground":
            out.append(tt("ground", lang, zone=lk(a)))
        elif kind == "crate" and len(out) < 2:
            out.append(tt("crate", lang, crate=lk(a)))
    return out


def item_use(it, lang):
    import wiki_mech as MX
    out = []
    fam = it.get("weapon_family")
    if fam and it.get("equipment_slot") == "primary_weapon":
        from i18n import FAMILIES
        lv, _sk = K.required(it)
        out.append(e(tt("u_weapon", lang, fam=FAMILIES[fam][lang], t=n(it.get("gear_tier") or 1, lang), lv=n(lv, lang))))
    elif K.item_cat(it["id"]) == "ammunition":
        fam_ = it.get("ammo_family", "rounds")
        ws = [w for w in ITEMS.values() if w.get("weapon_type") == "ranged" and ITEMS.get(w.get("ammo_item_id", ""), {}).get("ammo_family", "rounds") == fam_]
        out.append(e(tt("u_ammo", lang, n=n(len(ws), lang))))
    forged = MX.forged_with(it["id"])
    if forged:
        out.append(tt("u_forge", lang, who=lk(forged[0][0]), n=n(len(forged), lang)))
    heal = it.get("properties", {}).get("heal_amount")
    if heal:
        out.append(e(tt("u_eat", lang, hp="+" + n(heal, lang))))
    return out


def item_sell(it, lang):
    import wiki_mech as MX
    best = max(((s, npc) for npc, _b, s, _st in MX.shop_rows_for(it["id"]) if s), default=None)
    if best:
        return tt("s_best", lang, who=lk(best[1]), price=MX.price(best[0], lang))
    return ""


def item_answer(it, lang):
    if it.get("planned"):
        return ""
    return _block([_row(tt("get", lang), _join(item_get(it, lang), lang)),
                   _row(tt("use", lang), _join(item_use(it, lang), lang)),
                   _row(tt("sell", lang), item_sell(it, lang))]) + pin_link(it["id"], lang)


def mob_answer(m, lang):
    if m["id"] in K.PRIVATE_MOBS:
        return ""
    zones = []
    for zid, lst in ZONE_MOBS.items():
        if any(x["mob"] == m["id"] for x in lst) and zid not in zones:
            zones.append(zid)
    scrap = CONST.get("SCRAP_COMPONENT_ID", "item.scrap_component")
    loot = sorted((x for x in m.get("loot", []) if x["item"] != scrap and x["item"] in ITEMS), key=lambda x: -float(x.get("chance", 1)))
    rows = []
    if m.get("hunt_tier"):
        rank = m.get("tier") if m.get("tier") in ("elite", "boss") else "normal"
        rows.append(_row(tt("hunt", lang), f'<a class="htier" href="experience.html#hunting-tiers">T{m["hunt_tier"]}</a> · {e(tt("rank_" + rank, lang))}'))
    rows.append(_row(tt("where", lang), _join([lk(z) for z in zones], lang, 3)))
    rows.append(_row(tt("drops", lang), _join([f'{lk(x["item"])} {e(pct(float(x.get("chance", 1)), lang))}' for x in loot], lang, 3)))
    return _block(rows) + pin_link(m["id"], lang)


def quest_answer(q, lang):
    xp = q.get("reward", {}).get("xp", 0)
    reward = [e(tt("q_xp", lang, xp=n(xp, lang)))] + [lk(ri["item"]) for ri in q.get("reward_items", [])]
    rep = q.get("repeatable")
    when = tt("q_repeat", lang, h=n(round(rep.get("cooldown_seconds", 0) / 3600, 1), lang)) if rep else tt("q_once", lang)
    giver = q.get("giver")
    g = lk(giver) if giver in PEOPLE else ""
    if giver in PEOPLE and PEOPLE[giver].get("zone"):
        g += " · " + lk(PEOPLE[giver]["zone"])
    return _block([_row(tt("reward", lang), " + ".join(reward) + " · " + e(when)),
                   _row(tt("from", lang), g)])


# --- Search snippets (phase 2): the answer in the result row, plain text ---------------------------------------------
def _plain(html_):
    import re
    import html as H
    return H.unescape(re.sub(r"<[^>]+>", "", html_))


def snippet(en, lang):
    """One short plain line for a search result: the best source, price or place."""
    import wiki_mech as MX
    cid = en.id
    if en.kind == "item":
        it = ITEMS[cid]
        parts = []
        get = item_get(it, lang)
        if get:
            parts.append(_plain(get[0]))
        sell = item_sell(it, lang)
        if sell and len(parts) < 2:
            parts.append(_plain(sell))
        if not parts:
            parts = [_plain(x) for x in item_use(it, lang)[:1]]
        return " · ".join(parts)
    if en.kind == "mob":
        m = MOBS[cid]
        zones = [K.ZONES[z]["name"] for z, lst in ZONE_MOBS.items() if any(x["mob"] == cid for x in lst) and z in K.ZONES]
        bits = [f'T{m["hunt_tier"]}'] if m.get("hunt_tier") else []
        if m.get("tier") in ("elite", "boss"):
            bits.append(tt("rank_" + m["tier"], lang))
        if zones:
            bits.append(zones[0] + (f" +{len(zones) - 1}" if len(zones) > 1 else ""))
        return " · ".join(bits)
    if en.kind == "quest":
        q = next(x for x in QUESTS if x["id"] == cid)
        giver = K.REG[q["giver"]].name if q.get("giver") in K.REG else ""
        return " · ".join(x for x in (giver, f'{n(q.get("reward", {}).get("xp", 0), lang)} XP') if x)
    if en.kind == "material":
        drops = sorted(DROPPED.get(cid, []), key=lambda x: -x[1])
        return ""
    return ""
