# Hunting places (2026-12-28, the owner: "a hunting places page with a table of hunting spots, what there is, the level
# recommended, and if it's good for EXP, gold making or both, this will help see the balance too"). The wiki page
# hunting-places.html, generated from the synced data by the model in src/hunt_econ.py (profit = loot - supplies), so a
# re-sync picks up new zones and creatures by itself (a zone shows up once it has respawning hostile spawn groups).
# Unlike the rest of the site this page names a recommended level: the owner asked for it here. Creatures keep their
# T badge, as everywhere else.
import hunt_econ as H
import slugs as S
import wiki as K
import wiki_mech as MX
import worldmap as WM
from i18n import L
from wiki import MOBS, REG, ROOT, e, lk, n, sec, table, ul

D = H.load(ROOT, "web")

T = {
    "m_hunting": L("Hunting places", "Lugares de caza"),
    "m_hunting_d": L("Where to hunt at each level: XP, money or both", "Dónde cazar en cada nivel: XP, plata o las dos"),
    "lead": L("Every place with creatures that come back, what lives there, the level we recommend and whether it pays in experience, money or both. The numbers come from the game's data and a simple model, so treat them as a guide, not a promise.",
              "Cada lugar con criaturas que vuelven a aparecer, qué hay, el nivel que recomendamos y si rinde en experiencia, en plata o en las dos. Los números salen de los datos del juego y de un modelo simple: tomalos como guía, no como promesa."),
    "spots_t": L("Hunting places", "Lugares de caza"),
    "spots_lead": L("Sorted by recommended level. XP/h and $/h (profit) are for one hunter in an hour at that level with good gear for it: profit is what the loot sells for minus what you spend on rounds, gas, energy and food. Ranged $/h is the best of a fast firearm, a precision rifle and an energy weapon. Good for compares each place with the places of a similar level.",
                    "Ordenados por nivel recomendado. XP/h y $/h (ganancia) son de un cazador solo durante una hora en ese nivel, con buen equipo para ese nivel: la ganancia es lo que vale el botín menos lo que gastás en balas, nafta, energía y comida. Distancia $/h es la mejor entre un arma de fuego rápida, un rifle de precisión y un arma de energía. «Rinde en» compara cada lugar con los lugares de nivel parecido."),
    "c_place": L("Place", "Lugar"), "c_depth": L("Depth", "Profundidad"), "c_there": L("What's there", "Qué hay"),
    "c_level": L("Recommended level", "Nivel recomendado"), "c_xp": L("XP/h", "XP/h"),
    "c_melee": L("Melee $/h", "Cuerpo a cuerpo $/h"), "c_ranged": L("Ranged $/h", "Distancia $/h"),
    "c_melee_short": L("Melee", "Cuerpo a cuerpo"),
    "c_good": L("Good for", "Rinde en"), "c_notes": L("Notes", "Notas"),
    "surface": L("Surface", "Superficie"),
    "v_both": L("XP + money", "XP + plata"), "v_exp": L("XP", "XP"), "v_money": L("Money", "Plata"), "v_neither": L("Average", "Promedio"),
    "boss": L("Boss: {m}, back every {a}–{b} min", "Jefe: {m}, vuelve cada {a}–{b} min"),
    "rare": L("Rare: {m} ({p} of respawns)", "Rara: {m} (en el {p} de las reapariciones)"),
    "door": L("Level door: level {l}+", "Puerta de nivel: nivel {l}+"),
    "elite": L("Elites: {m}", "Élites: {m}"),
    "thin": L("Few creatures: they come back slower than you kill them", "Pocas criaturas: vuelven más lento de lo que las matás"),
    "rounds": L("Ranged: about {r} rounds an hour", "A distancia: unas {r} balas por hora"),
    "harder": L("Tougher than the level: {m}", "Más duras que el nivel: {m}"),
    "kinds_t": L("Profit by weapon", "Ganancia por arma"),
    "kinds_lead": L("The same hour with each kind of weapon. Melee spends nothing but food. Rounds cost the same for every gun, but fast firearms (faster than 0.8 s a shot) spend a round on only some of their shots, so they stay close to precision rifles. Red means you lose money.",
                    "La misma hora con cada tipo de arma. El cuerpo a cuerpo sólo gasta comida. Las balas cuestan lo mismo para cualquier arma, pero las armas de fuego rápidas (menos de 0,8 s por tiro) gastan bala sólo en parte de sus tiros, así que quedan cerca de los rifles de precisión. En rojo, perdés plata."),
    "c_rounds": L("Fast firearm", "Arma de fuego rápida"), "c_precision": L("Precision rifle", "Rifle de precisión"),
    "c_energy": L("Energy weapon", "Arma de energía"), "c_gas": L("Chainsaw", "Motosierra"),
    "weapons_used": L("Weapons used", "Armas usadas"), "level_n": L("level {l}", "nivel {l}"),
    "bosses_t": L("Bosses", "Jefes"),
    "bosses_lead": L("One kill, alone, at the place's recommended level. Bosses are meant for a group, which shares the loot and the rounds.",
                     "Una muerte, solo, en el nivel recomendado del lugar. Los jefes son para ir en grupo, que reparte el botín y las balas."),
    "c_boss": L("Boss", "Jefe"), "c_where": L("Where", "Dónde"), "c_loot": L("Loot", "Botín"),
    "c_b_melee": L("Melee: time · profit", "Cuerpo a cuerpo: tiempo · ganancia"), "c_b_rounds": L("Fast firearm: rounds · profit", "Arma rápida: balas · ganancia"),
    "how_t": L("How we computed this", "Cómo lo calculamos"),
    "how": L([
        "Places: every zone or floor with creatures that respawn. Creatures placed once that never come back are left out.",
        "Recommended level: the level band of the hunting tier most of the place's kills belong to (bosses aside). The numbers use the middle of that band.",
        "Kills per hour: the fight (hits × the weapon's speed) plus {o} seconds per kill to find, walk to and loot the next one, never faster than the creatures come back.",
        "Gear: the strongest weapon of each kind that level can use, a weapon skill a little past the tier's minimum, the best armour of the tier. Ranged shots hit {a} of the time and a miss still spends its round; fast firearms spend no round on their built-in share of shots (the game's own rule), Frugal improvements left out.",
        "Supplies: rounds at the cheapest trader price, gas at the pump, energy at the price of a cell recharge (Metal and Lumenita), and food for the blows you take ({m} of the fight up close, {r} at range; big telegraphed attacks dodged).",
        "Loot: average coins, the scrap every kill drops and each loot entry's chance × amount × the best price a trader pays. Improved weapons, leather pieces and one-time crates are left out.",
        "Good for: the place's XP per hour and profit per hour (with the best kind of weapon) against the middle of the places within one hunting tier. Above in both: XP + money. Average does not mean bad, only not the best.",
    ], [
        "Lugares: cada zona o piso con criaturas que reaparecen. Las criaturas que están una sola vez y no vuelven no cuentan.",
        "Nivel recomendado: la franja de nivel del rango de caza al que pertenecen la mayoría de las muertes del lugar (sin contar jefes). Los números usan el medio de esa franja.",
        "Muertes por hora: la pelea (golpes × la velocidad del arma) más {o} segundos por muerte para encontrar, ir y levantar el botín de la siguiente, nunca más rápido de lo que vuelven las criaturas.",
        "Equipo: el arma más fuerte de cada tipo que puede usar ese nivel, una habilidad de arma un poco por encima del mínimo del rango y la mejor armadura del rango. Los disparos a distancia pegan el {a} de las veces y un tiro errado igual gasta su bala; las armas de fuego rápidas no gastan bala en su parte de tiros gratis (la regla del juego), sin contar las mejoras Frugal.",
        "Gastos: balas al precio más barato de los comerciantes, nafta al precio del surtidor, energía al precio de recargar una celda (Metal y Lumenita) y comida por los golpes que recibís ({m} de la pelea de cerca, {r} a distancia; los ataques grandes anunciados, esquivados).",
        "Botín: monedas promedio, la chatarra que deja cada muerte y la chance × cantidad × el mejor precio que paga un comerciante de cada cosa del botín. Las armas mejoradas, las piezas de cuero y los cofres de una sola vez no cuentan.",
        "Rinde en: la XP por hora y la ganancia por hora (con el mejor tipo de arma) del lugar contra el medio de los lugares de rango de caza parecido (uno arriba o abajo). Por encima en las dos: XP + plata. Promedio no quiere decir malo, sólo que no es lo mejor.",
    ]),
    "new_places": L("New places show up here by themselves once they are in the game.", "Los lugares nuevos aparecen acá solos cuando llegan al juego."),
}
K.W.update({"hp_" + k: v for k, v in T.items() if k not in ("how",)})
K.W["m_hunting"], K.W["m_hunting_d"] = T["m_hunting"], T["m_hunting_d"]
K.MECH["hunting-places"] = "m_hunting"
SLUG = "hunting-places"


def tt(key, lang, **kw):
    v = T[key][lang]
    return v.format(**kw) if kw else v


_RES = {}


def results():
    if not _RES:
        res = H.analyse(D)
        _RES["res"], _RES["ver"] = res, H.verdicts(res)
    return _RES["res"], _RES["ver"]


def htier(tier):
    return f'<span class="htier">T{tier}</span>'


def money(v, lang):
    s = MX.price(round(abs(v)), lang)
    return f'<span class="hp-neg">−{s}</span>' if v < -0.5 else s


def place(zid, lang):
    """The zone's link; a sub-floor (C-3's benches, the Salt Pit's terraces) links its map with its own name."""
    name = H.zone_name(D, zid, lang)
    if zid in REG:
        return lk(zid, label=name)
    z = H.map_zone(D, zid)
    return lk(z["id"], label=name) if z and z["id"] in REG else e(name)


def depth(zid, lang):
    lv = H.zone_depth(D, zid)
    return tt("surface", lang) if lv >= 0 else "−" + str(-lv)


def creatures(r, lang):
    rows = sorted(r["counts"].items(), key=lambda x: (MOBS.get(x[0], {}).get("tier") == "boss", D["mobs"][x[0]]["hunt_tier"], -x[1], x[0]))
    return "<br>".join(f'{htier(D["mobs"][m]["hunt_tier"])} {lk(m)}' + (f' <small>×{c}</small>' if c > 1 else "") for m, c in rows)


def notes(zid, r, lang):
    out = []
    for g in r["spot"]["groups"]:
        for m, _c in g["members"]:
            if D["mobs"][m].get("tier") == "boss" and g.get("respawn_range"):
                a, b = g["respawn_range"]
                out.append(tt("boss", lang, m=lk(m), a=n(round(a / 60), lang), b=n(round(b / 60), lang)))
    for rare in r["spot"]["rare"]:
        out.append(tt("rare", lang, m=lk(rare["content_id"]), p=K.pct(float(rare.get("chance", 0)), lang)))
    door = WM.level_doors().get(zid) or WM.level_doors().get((H.map_zone(D, zid) or {}).get("id", ""))
    if door:
        out.append(tt("door", lang, l=n(door, lang)))
    elites = sorted({m for m in r["counts"] if D["mobs"][m].get("tier") == "elite"})
    if elites:
        out.append(tt("elite", lang, m=", ".join(lk(m) for m in elites)))
    tough = sorted({m for m in r["counts"] if D["mobs"][m]["hunt_tier"] > r["main_tier"] and D["mobs"][m].get("tier") != "boss"})
    if tough:
        out.append(tt("harder", lang, m=", ".join(lk(m) for m in tough)))
    h = r["hours"]["melee"]
    if h and h["spawn_limited"]:
        out.append(tt("thin", lang))
    hr = r["hours"]["rounds"]
    if hr:
        shots = sum(hr["mobs"][m]["rounds"] * share for m, share in _shares(r).items()) * hr["kills_h"]
        out.append(tt("rounds", lang, r=n(int(round(shots, -1)), lang)))
    return "<br>".join(out)


def _shares(r):
    rates = {m: v for m, v in H.spawn_rates(D, r["spot"]).items() if D["mobs"][m].get("tier") != "boss" and v > 0}
    tot = sum(rates.values()) or 1.0
    return {m: v / tot for m, v in rates.items()}


def verdict(v, lang):
    return f'<span class="hp-v hp-{v}">{e(tt("v_" + v, lang))}</span>'


def ordered():
    res, _ver = results()
    return sorted(res.items(), key=lambda x: (x[1]["levels"][0], -H.best_profit(x[1])[1], x[0]))


def best_ranged(r):
    cands = [(lo, r["hours"][lo]["profit_h"]) for lo in ("rounds", "precision", "energy") if r["hours"].get(lo)]
    return max(cands, key=lambda x: x[1]) if cands else (None, 0.0)


def sec_spots(lang):
    _res, ver = results()
    rows = []
    for zid, r in ordered():
        lo, hi = r["levels"]
        hm = r["hours"]["melee"]
        _k, ranged = best_ranged(r)
        rows.append([place(zid, lang) + f'<br><small>{e(depth(zid, lang))}</small>', creatures(r, lang), f"{n(lo, lang)}–{n(hi, lang)}",
                     n(int(round(hm["xp_h"], -2)), lang) if hm else "—", money(hm["profit_h"], lang) if hm else "—",
                     money(ranged, lang), verdict(ver[zid], lang), notes(zid, r, lang)])
    head = [(tt("c_place", lang), "text"), (tt("c_there", lang), "text"), (tt("c_level", lang), "text"),
            (tt("c_xp", lang), "num"), (tt("c_melee", lang), "num"), (tt("c_ranged", lang), "num"), (tt("c_good", lang), "text"), (tt("c_notes", lang), "text")]
    return sec("places", tt("spots_t", lang), f'<p>{e(tt("spots_lead", lang))}</p>' + table(head, rows, sortable=False, cls="wrap-cells hp-table", keys=(2, 6, 3))
               + f'<p class="wk-note">{e(tt("new_places", lang))}</p>')


def sec_kinds(lang):
    rows = []
    for zid, r in ordered():
        rows.append([place(zid, lang)] + [money(r["hours"][lo]["profit_h"], lang) if r["hours"].get(lo) else "—" for lo in H.LOADOUTS])
    head = [(tt("c_place", lang), "text"), (tt("c_melee_short", lang), "num"), (tt("c_rounds", lang), "num"),
            (tt("c_precision", lang), "num"), (tt("c_energy", lang), "num"), (tt("c_gas", lang), "num")]
    used = []
    for lv in sorted({r["level"] for r in results()[0].values()}):
        ws = []
        for lo in H.LOADOUTS:
            w, _s = H.pick_weapon(D, lo, lv)
            if w:
                ws.append(lk(w["id"]))
        used.append(f'{e(tt("level_n", lang, l=n(lv, lang)))}: ' + ", ".join(ws))
    return sec("by-weapon", tt("kinds_t", lang), f'<p>{e(tt("kinds_lead", lang))}</p>' + table(head, rows, sortable=False, keys=(1, 3, 4))
               + f'<p class="wk-sub">{e(tt("weapons_used", lang))}: ' + " · ".join(used) + "</p>")


def sec_bosses(lang):
    rows = []
    for zid, r in ordered():
        for b in r["bosses"]:
            fm, fr = b["fights"]["melee"], b["fights"]["rounds"]
            if not fm:
                continue
            rows.append([lk(b["mob"]), place(zid, lang), n(fm["xp"], lang), money(fm["loot"], lang),
                         f'{n(int(round(fm["seconds"])), lang)}\u00a0s · {money(fm["profit"], lang)}',
                         f'{n(int(round(fr["rounds"])), lang)} · {money(fr["profit"], lang)}' if fr else "—"])
    head = [(tt("c_boss", lang), "text"), (tt("c_where", lang), "text"), ("XP", "num"), (tt("c_loot", lang), "num"),
            (tt("c_b_melee", lang), "text"), (tt("c_b_rounds", lang), "text")]
    return sec("bosses", tt("bosses_t", lang), f'<p>{e(tt("bosses_lead", lang))}</p>' + table(head, rows, sortable=False, keys=(2, 3, 4))) if rows else ""


def sec_how(lang):
    pc = lambda x: K.pct(x, lang)
    items = [x.format(o=n(H.OVERHEAD_SECONDS, lang), a=pc(H.RANGED_ACCURACY), m=pc(H.EXPOSURE["melee"]), r=pc(H.EXPOSURE["ranged"])) for x in T["how"][lang]]
    return sec("how", tt("how_t", lang), ul([e(x) for x in items]))


def page(lang):
    body = sec_spots(lang) + sec_kinds(lang) + sec_bosses(lang) + sec_how(lang)
    body += K.seealso(lang, [f'<a href="experience.html#hunting-tiers">{e(K.t("hunting_tiers_t", lang))}</a>',
                             f'<a href="ammunition.html">{e(K.t("m_ammo", lang))}</a>', f'<a href="batteries.html">{e(K.t("m_batteries", lang))}</a>',
                             f'<a href="food.html">{e(K.t("m_food", lang))}</a>', f'<a href="../bestiary.html">{e(K.t("bestiary", lang))}</a>'])
    return MX.mech(lang, SLUG, "hp_lead", body)


MX.BUILDERS[SLUG] = page
