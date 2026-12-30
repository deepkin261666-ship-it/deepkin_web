# Improved weapons (game 0.13.1): the wiki page improved-weapons.html and the short section on the Skills & powers page.
# Every number comes from the synced data: data/loot/weapon_mods.json (the ten improvements, their words and ranges),
# data/loot/improved_weapons.json (who drops them), the shops (sell-back) and the creatures (rank, hunting tier). The
# rules mirror the game's shared/gameplay/weapon_mods.gd (WeaponMods) and server/improved_drops.gd. Hunting tiers show
# as T badges only, never a level range (the owner keeps that a mystery).
import json
import os

import combat_math as CM
import overlay as OV
import wiki as K
import wiki_mech as MX
from i18n import FAMILIES, L
from wiki import ITEMS, MOBS, PRIVATE_MOBS, ROOT, ZONE_MOBS, e, lk, n, sec, table, ul


def _load(name):
    path = os.path.join(ROOT, "data", "loot", name)
    return json.load(open(path)) if os.path.exists(path) else {}


MODS = _load("weapon_mods.json")
DROPS = _load("improved_weapons.json")
NEXT_TIER = 0.30  # a weapon tier is x1.3 the one below (docs/design/WEAPON_BALANCE.md); the cap is "halfway" to it

T = {
    "m_improved": L("Improved weapons", "Armas mejoradas"),
    "m_improved_d": L("Rare drops with one or two improvements", "Drops raros con una o dos mejoras"),
    "lead": L("Some weapons that drop from tough creatures come with one or two improvements: more damage, speed, reach, bleed and more. Shop and quest weapons are always plain.",
              "Algunas armas que sueltan las criaturas duras vienen con una o dos mejoras: más daño, velocidad, alcance, sangrado y más. Las armas de tienda y de misión son siempre comunes."),
    "who_t": L("Who drops them", "Quién las suelta"),
    "who_lead": L("Only creatures of hunting tier {t} and up. Tier 1 and 2 creatures never drop an improved weapon. There are two ways to get one: a weapon the creature already drops can come out improved, and every kill has its own small salvage roll for a weapon that is always improved.",
                  "Sólo las criaturas de rango de caza {t} para arriba. Las de rango 1 y 2 nunca sueltan un arma mejorada. Hay dos caminos: un arma que la criatura ya suelta puede salir mejorada, y cada muerte tiene su propia tirada de rescate chica por un arma que siempre sale mejorada."),
    "c_source": L("Source", "Fuente"), "c_improved": L("A weapon it drops is improved", "Un arma que suelta sale mejorada"),
    "c_one": L("…with 1 improvement", "…con 1 mejora"), "c_two": L("…with 2", "…con 2"),
    "c_salvage": L("Salvage roll per kill (always improved)", "Tirada de rescate por muerte (siempre mejorada)"),
    "src_normal": L("Normal creature", "Criatura común"), "src_elite": L("Elite", "Élite"), "src_boss": L("Boss", "Jefe"),
    "src_rare": L("Rare spawn (any rank)", "Aparición rara (cualquier rango)"), "src_cache": L("Deep VDI cache", "Cofre profundo de VDI"),
    "count": L("An improved weapon has one improvement {a} of the time and two {b} of the time.",
               "Un arma mejorada tiene una mejora el {a} de las veces y dos el {b}."),
    "salvage": L("A salvage weapon is one of the creature's tier (one tier lower {low} of the time). Weapons of the families its faction favours come up twice as often: {fav}.",
                 "El arma de rescate es del rango de la criatura (un rango más abajo el {low} de las veces). Las armas de las familias que prefiere su facción salen el doble: {fav}."),
    "elig": L("Your kill must count: someone in the fight dealt at least {c} of the creature's health and the creature is not grey for them (far below their level). One roll per kill, not one per party member.",
              "Tu muerte tiene que contar: alguien en la pelea hizo al menos el {c} de la vida de la criatura y la criatura no es gris para esa persona (muy por debajo de su nivel). Una tirada por muerte, no una por integrante del grupo."),
    "cache": L("The deep VDI cache on excavation floors rolls its weapon each time it is filled for you.",
               "El cofre profundo de VDI de los pisos de excavación tira su arma cada vez que se llena para vos."),
    "where_t": L("Where to look", "Dónde buscar"),
    "where_lead": L("The elites, bosses and rare spawns of hunting tier {t} and up today. Normal tier {t}+ creatures count too, at the lower odds.",
                    "Los élites, jefes y apariciones raras de rango de caza {t} para arriba que hay hoy. Las criaturas comunes de rango {t}+ también cuentan, con chances más bajas."),
    "c_creature": L("Creature", "Criatura"), "c_rank": L("Rank", "Rango"), "c_tier": L("Hunting tier", "Rango de caza"),
    "c_weapon_loot": L("Weapon in its loot", "Arma en su botín"),
    "rank_normal": L("normal", "común"), "rank_elite": L("elite", "élite"), "rank_boss": L("boss", "jefe"), "rank_rare": L("rare spawn", "aparición rara"),
    "none": L("none (salvage only)", "ninguna (sólo rescate)"),
    "mods_t": L("The ten improvements", "Las diez mejoras"),
    "mods_lead": L("Each improvement rolls a number from 0 to 100: its place inside its range (0 the weakest, 100 the best). Never the same improvement twice, and Damage and Speed never come together.",
                   "Cada mejora tira un número de 0 a 100: su lugar dentro del rango (0 la más floja, 100 la mejor). Nunca la misma mejora dos veces, y Daño y Velocidad nunca vienen juntas."),
    "c_mod": L("Improvement", "Mejora"), "c_words": L("Name words", "Palabras del nombre"), "c_effect": L("Effect (roll 0 → 100)", "Efecto (tirada 0 → 100)"),
    "c_on": L("Weapons", "Armas"), "c_count": L("Can roll on", "Sale en"),
    "all": L("all weapons", "todas las armas"),
    "need_energy": L("energy weapons", "armas de energía"), "need_poison": L("weapons whose ammunition poisons", "armas con munición venenosa"),
    "need_fuel_or_rounds": L("chainsaws and guns that fire rounds", "motosierras y armas que disparan balas"),
    "n_weapons": L("{n} weapons", "{n} armas"), "n_weapon": L("1 weapon", "1 arma"),
    "c_weapons": L("Weapons", "Armas"),
    "fx_damage": L("damage per hit +{a} → +{b}", "daño por golpe +{a} → +{b}"),
    "fx_speed": L("time between attacks −{a} → −{b}", "tiempo entre ataques −{a} → −{b}"),
    "fx_reach": L("reach: ranged +{a} → +{b} m (never past {max} m), melee +{c} → +{d} m", "alcance: a distancia +{a} → +{b} m (nunca más de {max} m), cuerpo a cuerpo +{c} → +{d} m"),
    "fx_bleed": L("a hit bleeds for {s} s: each second {a} → {b} of the weapon's damage per second (at least 1)", "un golpe sangra {s} s: cada segundo, del {a} al {b} del daño por segundo del arma (al menos 1)"),
    "fx_breaching": L("+{a} → +{b} damage against elites and bosses", "+{a} → +{b} de daño contra élites y jefes"),
    "fx_efficient": L("energy per shot −{a} → −{b}", "energía por disparo −{a} → −{b}"),
    "fx_virulent": L("poison per second +{a} → +{b}", "veneno por segundo +{a} → +{b}"),
    "fx_staggering": L("stagger +{a} → +{b} s", "desestabilizar +{a} → +{b} s"),
    "fx_frugal": L("chainsaws: gas per cut −{c} → −{d}; guns: {a} → {b} chance a shot spends no round", "motosierras: nafta por corte −{c} → −{d}; armas de fuego: {a} → {b} de chance de que un disparo no gaste bala"),
    "fx_light": L("weight −{a} → −{b}", "peso −{a} → −{b}"),
    "cap_t": L("How strong they get", "Qué tan fuertes son"),
    "cap": L("One improvement adds at most {one} to a weapon's power and two at most about {two}. The next weapon tier is about +{next}, so an improved weapon goes at most halfway to the next tier. A lucky drop still beats the plain weapon in the shop.",
             "Una mejora le suma como mucho {one} al poder de un arma y dos, como mucho, cerca de {two}. El siguiente rango de armas es cerca de +{next}, así que un arma mejorada llega como mucho a mitad de camino del rango siguiente. Igual, un drop con suerte le gana al arma común de la tienda."),
    "cap_econ": L("Efficient, Frugal and Light save energy, rounds, gas or weight, not time: they do not count towards that limit.",
                  "Eficiente, Frugal y Liviano ahorran energía, balas, nafta o peso, no tiempo: no cuentan para ese límite."),
    "look_t": L("How to spot one", "Cómo reconocerla"),
    "look": L([
        "Its name: the first improvement puts a word before it, the second a word after it ({ex}).",
        "One or two pale-gold marks on its icon, in your cargo, your slots and the depot.",
        "On the floor it has a pale-gold ring and its prompt reads IMPROVED. Others can see that it is improved, not how.",
        "Its card shows the real numbers: a stat an improvement changes is pale gold with the gain after it (HIT 26 (+1)), and rows like INTERVAL, BLEED/S or FREE ROUND appear when they apply. Comparing with what you wear counts that weapon's own improvements.",
    ], [
        "Su nombre: la primera mejora le pone una palabra adelante y la segunda una atrás ({ex}).",
        "Una o dos marcas doradas pálidas en el ícono, en tu carga, tus ranuras y el depósito.",
        "En el piso tiene un anillo dorado pálido y su aviso dice IMPROVED. Los demás ven que está mejorada, no cómo.",
        "Su tarjeta muestra los números reales: un dato que cambia una mejora se ve dorado con la ganancia al lado (HIT 26 (+1)), y aparecen filas como INTERVAL, BLEED/S o FREE ROUND cuando corresponden. La comparación con lo que tenés puesto cuenta las mejoras de esa arma.",
    ]),
    "bleed_t": L("Bleed, and machines", "Sangrado y máquinas"),
    "bleed": L("Bleed hurts once a second for {s} s. A new hit refreshes it; it never stacks. It runs next to poison, so a target can bleed and be poisoned at once. Rustbound creatures are machines and never bleed, so a Serrated weapon is a choice of hunting ground.",
               "El sangrado lastima una vez por segundo durante {s} s. Un golpe nuevo lo renueva; nunca se acumula. Corre junto al veneno, así que un blanco puede sangrar y estar envenenado a la vez. Las criaturas Rustbound son máquinas y nunca sangran: un arma Dentada es una elección de terreno de caza."),
    "sell_t": L("Selling", "Venderla"),
    "sell": L("A trader pays ×{one} its normal price for a weapon with one improvement and ×{two} for two, if that trader buys the weapon at all. SELL and SELL ALL never take an improved weapon: each one is its own row in the trade window, and its SELL asks first (“It has 2 improvements. This can't be undone.”) with KEEP or SELL. There is no buy-back.",
              "Un comerciante paga ×{one} su precio normal por un arma con una mejora y ×{two} por una con dos, si es que compra esa arma. SELL y SELL ALL nunca se llevan un arma mejorada: cada una es su propia fila en la ventana de comercio y su SELL pregunta antes («It has 2 improvements. This can't be undone.») con KEEP o SELL. No se puede recomprar."),
    "c_plain": L("Plain", "Común"), "c_sell1": L("1 improvement", "1 mejora"), "c_sell2": L("2 improvements", "2 mejoras"),
    "sell_note": L("The best price a trader pays today. Weapons no trader buys are left out.", "El mejor precio que paga hoy un comerciante. Las armas que nadie compra quedan afuera."),
    "keep_t": L("What keeps the improvements", "Qué conserva las mejoras"),
    "keep": L([
        "Moving it in your cargo and bags, wearing it and taking it off, the depot, a bike's hold, your house and the floor: the improvements go with it.",
        "Death: it can drop into your remains like any other gear, and you can take it back from them with its improvements.",
        "A quest or a recipe that takes a weapon by name takes a plain copy first.",
    ], [
        "Moverla en tu carga y tus bolsos, ponértela y sacártela, el depósito, la bodega de una moto, tu casa y el piso: las mejoras van con ella.",
        "Morir: puede caer en tus restos como cualquier otro equipo, y la podés recuperar de ahí con sus mejoras.",
        "Una misión o una receta que pide un arma por nombre se lleva primero una copia común.",
    ]),
    "weapons_t": L("Weapon by weapon", "Arma por arma"),
    "weapons_lead": L("What each weapon can roll (the words are the improvement's first-place word).", "Qué puede salir en cada arma (la palabra es la que pone la mejora adelante)."),
    "c_weapon": L("Weapon", "Arma"), "c_skill": L("Skill", "Habilidad"), "c_wtier": L("Tier", "Rango"), "c_pool": L("Can roll", "Puede salir"),
    "sk_t": L("Improved weapons", "Armas mejoradas"),
    "sk": L("Weapons that drop from hunting tier {t}+ creatures can come with one or two improvements ({ex}). At most {two} more power with two, halfway to the next tier: a better copy of a weapon you already use, not a new tier.",
            "Las armas que sueltan las criaturas de rango de caza {t}+ pueden venir con una o dos mejoras ({ex}). Como mucho {two} más de poder con dos, a mitad de camino del rango siguiente: una copia mejor de un arma que ya usás, no un rango nuevo."),
    "one_in": L("1 in {n}", "1 de cada {n}"),
    "c_per_kill": L("Improved weapon per kill", "Arma mejorada por baja"),
    "per_kill_note": L("Chance per kill that counts of at least one improved weapon: its own weapon loot can come out improved, plus the salvage roll.",
                       "Chance, por baja que cuenta, de al menos un arma mejorada: su propio botín de armas puede salir mejorado, más la tirada de rescate."),
    "mob_line": L('Improved weapon: about <b>{p}</b> per kill that counts (<a href="{url}">how</a>).',
                  'Arma mejorada: cerca de <b>{p}</b> por baja que cuenta (<a href="{url}">cómo</a>).'),
    "w_line": L('Improved copy, chance per kill: {best} (<a href="{url}">how</a>).', 'Copia mejorada, chance por baja: {best} (<a href="{url}">cómo</a>).'),
    "w_more": L("+{n} more creatures at lower odds.", "+{n} criaturas más, con menos chance."),
    "w_none": L('No creature drops it improved today; look in the deep VDI caches (<a href="{url}">how</a>).',
                'Ninguna criatura la suelta mejorada hoy; buscala en los cofres profundos de VDI (<a href="{url}">cómo</a>).'),
    "c_normals": L("Every other creature of tier {t}+", "Cualquier otra criatura de rango {t}+"),
    "sk_more": L("Odds, the ten improvements and prices", "Chances, las diez mejoras y precios"),
}
# Prefixed in the shared string table so no key collides with another page's.
K.W.update({"iw_" + k: v for k, v in T.items()})
K.W["m_improved"], K.W["m_improved_d"] = T["m_improved"], T["m_improved_d"]
K.MECH["improved-weapons"] = "m_improved"


def tt(key, lang, **kw):
    v = T[key][lang]
    return v.format(**kw) if kw else v


def pc(v, lang):
    """A share as a percent with at most one decimal (0.069 -> 6.9%)."""
    x = round(v * 100, 2)
    return n(int(x) if float(x).is_integer() else x, lang) + "%"


def pc1(v, lang):
    x = round(v * 100, 1)
    return n(int(x) if float(x).is_integer() else x, lang) + "%"


def htier(tier):
    return f'<span class="htier">T{tier}</span>'


def label(m, lang):
    """The improvement's label in lang: the game's own Spanish (data/i18n overlay of weapon_mods.json, 2026-12-30)."""
    return OV.tr(m.get("label", m["id"]), lang)


def word(m, key, lang):
    """Its name word ("prefix" / "suffix") in lang, from the game's overlay."""
    return OV.tr(m.get(key, ""), lang)


def mods():
    return MODS.get("mods", [])


def mod(mid):
    return next((m for m in mods() if m["id"] == mid), {})


# --- WeaponMods.allowed / pool -------------------------------------------------------------------------------------
def weapons():
    return sorted((w for w in ITEMS.values() if w.get("weapon_type") and w.get("weapon_family") in FAMILIES and not w.get("planned")),
                  key=lambda w: (w.get("gear_tier", 1) or 1, FAMILIES[w["weapon_family"]]["en"], w["display_name"]))


def uses_energy(w):
    return w.get("weapon_type") == "ranged" and w.get("properties", {}).get("energy_per_shot", 0) > 0


def ammo_family(w):
    if CM.uses_fuel(w):
        return "fuel"
    if w.get("weapon_type") != "ranged" or uses_energy(w):
        return ""
    a = CM.ammo_of(w, ITEMS)
    return (a or {}).get("ammo_family", "")


def allowed(w, m):
    fams = m.get("families", [])
    if fams and w.get("weapon_family") not in fams:
        return False
    need = m.get("needs", "")
    if need == "energy":
        return uses_energy(w)
    if need == "poison":
        return CM.poison_dps(w, ITEMS) > 0
    if need == "fuel_or_rounds":
        return CM.uses_fuel(w) or ammo_family(w) == "rounds"
    return True


def pool(w):
    return [m for m in mods() if allowed(w, m)]


# --- Odds ------------------------------------------------------------------------------------------------------------
def two_share():
    return MODS.get("two_mod_share", 0.25)


def min_tier():
    return DROPS.get("min_hunt_tier", 3)


def rare_mobs():
    return {x["mob"] for zs in ZONE_MOBS.values() for x in zs if x.get("rare")}


def source_of(m):
    """ImprovedDrops.source_for: '' below the minimum tier, 'rare' for a rare spawn, else its rank."""
    if (m.get("hunt_tier") or 0) < min_tier():
        return ""
    if m["id"] in rare_mobs():
        return "rare"
    return m.get("tier") if m.get("tier") in ("elite", "boss") else "normal"


def weapon_loot(m):
    return [x for x in m.get("loot", []) if ITEMS.get(x.get("item", ""), {}).get("weapon_type")]


# --- Chance per kill (2026-12-30, the drops report): the same rolls as ImprovedDrops -----------------------------------
def weapons_of_tier(tier):
    """ImprovedDrops.weapons_of_tier: every droppable weapon of a gear tier (not planned, can roll an improvement)."""
    return sorted(w["id"] for w in ITEMS.values() if w["id"].startswith("item.weapon.") and not w.get("planned")
                  and (w.get("gear_tier") or 1) == tier and pool(w))


def tier_at_most(tier):
    for c in range(max(1, min(tier, 10)), 0, -1):
        if weapons_of_tier(c):
            return c
    return 1


def salvage_odds(m):
    """{weapon id: chance that a salvage roll gives it}, given that the roll hits (tier, one lower, faction lean)."""
    tier = tier_at_most(m.get("hunt_tier") or 1)
    low = DROPS.get("salvage_lower_tier_chance", 0.3) if tier > 1 else 0.0
    out = {}
    for t_, share in ((tier, 1 - low), (tier_at_most(tier - 1) if tier > 1 else None, low)):
        if not t_ or share <= 0:
            continue
        ws = weapons_of_tier(t_)
        fav = DROPS.get("faction_families", {}).get(m.get("faction"), [])
        lean = DROPS.get("faction_weight", 2.0)
        wt = {w: (lean if ITEMS[w].get("weapon_family") in fav else 1.0) for w in ws}
        tot = sum(wt.values()) or 1
        for w, x in wt.items():
            out[w] = out.get(w, 0) + share * x / tot
    return out


def odds_weapon(m, wid, src=None):
    """Chance per eligible kill that m gives an improved copy of wid (its own loot roll, then the salvage roll)."""
    src = source_of(m) if src is None else src
    if not src:
        return 0.0
    imp = DROPS.get("improved_chance", {}).get(src, 0)
    keep = 1.0
    for x in weapon_loot(m):
        if x["item"] == wid and pool(ITEMS[wid]):
            keep *= 1 - float(x.get("chance", 1.0)) * imp
    sal = DROPS.get("salvage_chance", {}).get(src, 0)
    keep *= 1 - sal * salvage_odds(m).get(wid, 0)
    return 1 - keep


def odds_any(m, src=None):
    """Chance per eligible kill of at least one improved weapon: 1 - (1 - salvage) x prod(1 - drop x improved)."""
    src = source_of(m) if src is None else src
    if not src:
        return 0.0
    imp = DROPS.get("improved_chance", {}).get(src, 0)
    keep = 1 - DROPS.get("salvage_chance", {}).get(src, 0)
    for x in weapon_loot(m):
        if pool(ITEMS[x["item"]]):
            keep *= 1 - float(x.get("chance", 1.0)) * imp
    return 1 - keep


def per_kill(v, lang):
    """'4.3 %' plus '1 in 23' for small odds."""
    s = pc1(v, lang) if v >= 0.01 else pc(v, lang)
    if 0 < v < 0.2:
        s += " · " + tt("one_in", lang, n=n(round(1 / v), lang))
    return s


def mob_line(m, lang):
    """One line for a creature page: its chance per kill of an improved weapon (or why it has none)."""
    if m["id"] in PRIVATE_MOBS:
        return ""
    src = source_of(m)
    if not src:
        return ""
    return tt("mob_line", lang, p=per_kill(odds_any(m), lang), url="improved-weapons.html")


def weapon_sources(wid):
    """[(chance per kill, mob)] of every public creature that can give an improved wid, best first."""
    out = []
    for m in MOBS.values():
        if m["id"] in PRIVATE_MOBS:
            continue
        v = odds_weapon(m, wid)
        if v > 0:
            out.append((v, m))
    out.sort(key=lambda x: (-x[0], x[1]["display_name"]))
    return out


def weapon_line(w, lang, top=4):
    """For a weapon page: the best creatures for an improved copy, with the chance per kill."""
    if not w.get("weapon_type") or not pool(w):
        return ""
    src = weapon_sources(w["id"])
    if not src:
        return tt("w_none", lang, url="improved-weapons.html")
    best = ", ".join(f'{lk(m["id"])} {e(per_kill(v, lang))}' for v, m in src[:top])
    more = len(src) - top
    return tt("w_line", lang, best=best, url="improved-weapons.html") + (" " + e(tt("w_more", lang, n=n(more, lang))) if more > 0 else "")


def sec_who(lang):
    imp, sal = DROPS.get("improved_chance", {}), DROPS.get("salvage_chance", {})
    two = two_share()
    rows = []
    for key in ("normal", "elite", "boss", "rare", "cache"):
        if key not in imp:
            continue
        if key == "cache":
            label = f'{lk("item.container.vdi_cache", label=tt("src_cache", lang)) if "item.container.vdi_cache" in K.REG else e(tt("src_cache", lang))}'
        else:
            label = f'{e(tt("src_" + key, lang))} {htier(min_tier())}+'
        p = imp[key]
        rows.append([label, pc(p, lang), pc(p * (1 - two), lang), pc(p * two, lang), pc(sal[key], lang) if key in sal else "—"])
    head = [(tt("c_source", lang), "text"), (tt("c_improved", lang), "num"), (tt("c_one", lang), "num"), (tt("c_two", lang), "num"), (tt("c_salvage", lang), "num")]
    fav = []
    for fac, fams in DROPS.get("faction_families", {}).items():
        if fams:
            fav.append(f'{lk(fac)} → {", ".join(e(FAMILIES[f][lang]) for f in fams if f in FAMILIES)}')
    inner = (f'<p>{tt("who_lead", lang, t=htier(min_tier()))}</p>'
             + table(head, rows, sortable=False, keys=(1, 2, 4))
             + ul([e(tt("count", lang, a=pc(1 - two, lang), b=pc(two, lang))),
                   tt("salvage", lang, low=pc(DROPS.get("salvage_lower_tier_chance", 0.3), lang), fav="; ".join(fav)),
                   e(tt("elig", lang, c=pc(DROPS.get("credit_share", 0.1), lang))),
                   e(tt("cache", lang))]))
    return sec("drops", tt("who_t", lang), inner)


def sec_where(lang):
    rows = []
    for m in MOBS.values():
        src = source_of(m)
        if src not in ("elite", "boss", "rare") or m["id"] in PRIVATE_MOBS:
            continue
        wl = weapon_loot(m)
        loot = ", ".join(f'{lk(x["item"])} {e(pc(float(x.get("chance", 1.0)), lang))}' for x in wl) or e(tt("none", lang))
        rows.append((odds_any(m), m.get("display_name", m["id"]),
                     [lk(m["id"]), e(tt("rank_" + src, lang)), htier(m["hunt_tier"]), loot, f'<b>{e(per_kill(odds_any(m), lang))}</b>']))
    rows.sort(key=lambda r: (-r[0], r[1]))
    normal = DROPS.get("salvage_chance", {}).get("normal", 0)
    if normal:
        rows.append((0, "", [e(tt("c_normals", lang, t=min_tier())), e(tt("rank_normal", lang)), htier(min_tier()) + "+", e(tt("none", lang)),
                             e(per_kill(normal, lang))]))
    head = [(tt("c_creature", lang), "text"), (tt("c_rank", lang), "text"), (tt("c_tier", lang), "text"), (tt("c_weapon_loot", lang), "text"),
            (tt("c_per_kill", lang), "text")]
    return sec("where", tt("where_t", lang), f'<p>{tt("where_lead", lang, t=htier(min_tier()))}</p>'
               + table(head, [r[2] for r in rows], sortable=False, cls="wrap-cells", keys=(1, 3, 4))
               + f'<p class="note">{e(tt("per_kill_note", lang))}</p>')


# --- The improvements ------------------------------------------------------------------------------------------------
def effect(m, lang):
    a, b = m.get("min", 0), m.get("max", 0)
    k = m["id"].split(".")[-1]
    if k == "reach":
        return tt("fx_reach", lang, a=n(a, lang), b=n(b, lang), max=n(MODS.get("max_ranged_reach", 17.0), lang),
                  c=n(m.get("melee_min", a), lang), d=n(m.get("melee_max", b), lang))
    if k == "bleed":
        return tt("fx_bleed", lang, s=n(MODS.get("bleed_seconds", 4.0), lang), a=pc(a, lang), b=pc(b, lang))
    if k == "staggering":
        return tt("fx_staggering", lang, a=n(round(a * CM.STAGGER_PER_POINT, 2), lang), b=n(round(b * CM.STAGGER_PER_POINT, 2), lang))
    if k == "frugal":
        return tt("fx_frugal", lang, a=pc(a, lang), b=pc(b, lang), c=pc(m.get("fuel_min", a), lang), d=pc(m.get("fuel_max", b), lang))
    return tt("fx_" + k, lang, a=pc(a, lang), b=pc(b, lang))


def who_can(m, lang):
    fams = m.get("families", [])
    need = m.get("needs", "")
    if fams:
        return ", ".join(e(FAMILIES[f][lang]) for f in fams if f in FAMILIES)
    if need:
        return e(tt("need_" + need, lang))
    return e(tt("all", lang))


def sec_mods(lang):
    ws = weapons()
    rows = []
    for m in mods():
        cnt = sum(1 for w in ws if allowed(w, m))
        rows.append([f'<b>{e(label(m, lang))}</b>', f'{e(word(m, "prefix", lang))} … / … {e(word(m, "suffix", lang))}', e(effect(m, lang)), who_can(m, lang),
                     e(tt("n_weapon", lang) if cnt == 1 else tt("n_weapons", lang, n=n(cnt, lang)))])
    head = [(tt("c_mod", lang), "text"), (tt("c_words", lang), "text"), (tt("c_effect", lang), "text"), (tt("c_on", lang), "text"), (tt("c_count", lang), "text")]
    return sec("improvements", tt("mods_t", lang), f'<p>{e(tt("mods_lead", lang))}</p>' + table(head, rows, sortable=False, cls="wrap-cells", keys=(1, 2, 3)))


def caps():
    one = DROPS and MODS.get("power_cap_one", 0.075)
    return one, (1 + one) ** 2 - 1


def example_name(lang="en"):
    """'Serrated Strata Katana of Reach': the best tier weapon that can roll Bleed, first word Bleed, second Reach
    (WeaponMods.display_name: prefix, name, suffix; in Spanish with the overlay's words)."""
    ws = [w for w in weapons() if allowed(w, mod("mod.bleed"))]
    w = max(ws, key=lambda w: (w.get("gear_tier", 1) or 1, w["display_name"])) if ws else None
    if not w:
        return ""
    return f'{word(mod("mod.bleed"), "prefix", lang)} {w["display_name"]} {word(mod("mod.reach"), "suffix", lang)}'


def sec_cap(lang):
    one, two = caps()
    return sec("cap", tt("cap_t", lang), f'<p>{e(tt("cap", lang, one="+" + pc(one, lang), two="+" + pc1(two, lang), next=pc(NEXT_TIER, lang)))}</p>'
               f'<p>{e(tt("cap_econ", lang))}</p>')


def sec_look(lang):
    return sec("look", tt("look_t", lang), ul([e(x.format(ex=example_name(lang))) for x in T["look"][lang]]))


def sec_bleed(lang):
    return sec("bleed", tt("bleed_t", lang), f'<p>{e(tt("bleed", lang, s=n(MODS.get("bleed_seconds", 4.0), lang)))}</p>')


def sell_back(w):
    ps = [g.get("sell") for sh in MX.SHOPS.values() for g in sh.get("goods", []) if g["item"] == w["id"] and g.get("sell")]
    return max(ps) if ps else None


def sec_sell(lang):
    m1, m2 = 1.5, 2.0  # WeaponMods.SELL_MULTIPLIERS (decision 7)
    rows = []
    for w in weapons():
        p = sell_back(w)
        if p:
            rows.append([lk(w["id"]), MX.price(p, lang), MX.price(round(p * m1), lang), MX.price(round(p * m2), lang)])
    head = [(tt("c_weapon", lang), "text"), (tt("c_plain", lang), "num"), (tt("c_sell1", lang), "num"), (tt("c_sell2", lang), "num")]
    return sec("selling", tt("sell_t", lang), f'<p>{e(tt("sell", lang, one=n(m1, lang), two=n(m2, lang)))}</p>'
               + table(head, rows, keys=(1, 2, 3)) + f'<p class="note">{e(tt("sell_note", lang))}</p>')


def sec_keep(lang):
    items = [e(x) for x in T["keep"][lang]]
    items[1] = items[1] + f' <a href="death.html">{e(K.t("m_death", lang))}</a>'
    return sec("keeps", tt("keep_t", lang), ul(items))


def sec_weapons(lang):
    rows = []
    for w in weapons():
        rows.append([lk(w["id"]), e(FAMILIES[w["weapon_family"]][lang]), n(w.get("gear_tier", 1) or 1, lang),
                     ", ".join(e(word(m, "prefix", lang)) for m in pool(w)) or "—"])
    head = [(tt("c_weapon", lang), "text"), (tt("c_skill", lang), "text"), (tt("c_wtier", lang), "num"), (tt("c_pool", lang), "text")]
    return sec("weapons", tt("weapons_t", lang), f'<p>{e(tt("weapons_lead", lang))}</p>' + table(head, rows, cls="wrap-cells", keys=(1, 2, 3)))


def page(lang):
    one, two = caps()
    body = (sec_who(lang) + sec_where(lang) + sec_mods(lang) + sec_cap(lang) + sec_look(lang) + sec_bleed(lang)
            + sec_sell(lang) + sec_keep(lang) + sec_weapons(lang))
    imp = DROPS.get("improved_chance", {})
    rows = [(tt("c_tier", lang), f'{htier(min_tier())}+'), (tt("mods_t", lang), n(len(mods()), lang)),
            (tt("src_boss", lang), pc(imp.get("boss", 0), lang)), (tt("cap_t", lang), "+" + pc1(two, lang))]
    box = K.infobox(tt("m_improved", lang), '<span class="wk-icon wk-ph">◆</span>', rows)
    body += K.seealso(lang, [f'<a href="skills.html#improved">{e(K.t("m_skills", lang))}</a>', f'<a href="trading.html">{e(K.t("m_trading", lang))}</a>',
                             f'<a href="experience.html#hunting-tiers">{e(K.t("hunting_tiers_t", lang))}</a>', f'<a href="../items.html#weapons">{e(tt("c_weapons", lang))}</a>'])
    return MX.mech(lang, "improved-weapons", "iw_lead", body, box)


def skills_section(lang):
    """The short section on the Skills & powers page."""
    one, two = caps()
    ex = ", ".join(f'{word(m, "prefix", lang)} = {label(m, lang).lower()}' for m in mods()[:4])
    return sec("improved", tt("sk_t", lang), f'<p>{tt("sk", lang, t=htier(min_tier()), ex=e(ex), two="+" + pc1(two, lang))}</p>'
               f'<p class="wk-sub"><a href="improved-weapons.html">{e(tt("sk_more", lang))}</a></p>')


MX.BUILDERS["improved-weapons"] = page
