# Skills & powers: benchmarks, perks in numbers, "which skill suits me", milestones, where to train and the skill
# calculator (2026-12-27, the owner: "the page looks great but lacks content: no benchmarks in the perks").
# Every number comes from the synced data (data/items, data/npcs, data/rules/*.gd through combat_math and gdconst):
# nothing here is hand-typed. The calculator (assets/js/skills.js) runs the same formulas on the JSON this module
# embeds; check_js() runs it in node at build time and asserts it agrees with the Python below.
# Improved weapons (0.13.1): a short section from src/improved.py (page_skills adds it); the tables here use plain weapons.
import json
import math
import os
import shutil
import subprocess

import combat_math as CM
import gdconst as G
import slugs as S
import wiki as K
import worldmap as WM
from i18n import FAMILIES, L
from wiki import ITEMS, MOBS, ROOT, WORLD, ZONE_MOBS, PRIVATE_MOBS, e, lk, n, pct, sec, table, ul

SK = G.SKILLS
TIER_SKILL, TIER_LEVEL = CM.TIER_SKILL, CM.TIER_LEVEL
HEAT_WINDOW = SK.get("HEAT_WINDOW", 3.0)
SUPPRESS_WINDOW = SK.get("SUPPRESSION_WINDOW", 2.0)
EXECUTE = G.parse("execution_rules.gd").get("EXECUTE_HEALTH_RATIO") or K.CONST.get("EXECUTE_HEALTH_RATIO", 0.25)
SHIELD_BASE, SHIELD_STEP = SK.get("SHIELD_REDUCTION_BASE", 0.08), SK.get("SHIELD_REDUCTION_PER_LEVEL", 0.002)
SHIELD_CAP = 0.4  # WeaponSkills.shield_reduction clamps to 0.4 (a literal in the game, not a constant)
BENCH_SKILLS = (1, 20, 45)
RANK = {"elite": L("elite", "élite"), "boss": L("boss", "jefe")}
FIGHT_HITS = 10  # "average over a fight of N hits" for the ramping perks

T = {
    "suits_t": L("Which skill suits me", "¿Qué habilidad va con vos?"),
    "suits_lead": L("Every operator can use every weapon and every skill trains at the same rate, so pick by how you like to fight. You can switch at any time; skills you stop using keep their level.",
                    "Cualquier operador puede usar cualquier arma y todas las habilidades suben al mismo ritmo, así que elegí según cómo te gusta pelear. Podés cambiar cuando quieras; las habilidades que dejás de usar conservan su nivel."),
    "c_skill": L("Skill", "Habilidad"), "c_reach": L("Reach", "Alcance"), "c_style": L("Playstyle", "Estilo"), "c_best": L("Best vs", "Mejor contra"),
    "c_weak": L("Weak at", "Floja en"), "c_perk": L("Perk", "Ventaja"),
    "nums_t": L("In numbers", "En números"),
    "planned": L("Planned", "Planeado"),
    "bench_t": L("Benchmarks", "Comparativas"),
    "bench_lead": L("Damage per second of the best weapon each skill can use, with its perk at its usual uptime, and how long the three example targets last against it.",
                    "Daño por segundo de la mejor arma que puede usar cada habilidad, con su ventaja en su uso habitual, y cuánto aguantan contra ella los tres objetivos de ejemplo."),
    "assume_t": L("How these numbers are worked out", "Cómo se calculan estos números"),
    "dps_t": L("Damage per second", "Daño por segundo"),
    "c_weapon": L("Weapon used", "Arma usada"), "c_at": L("Skill {s}", "Habilidad {s}"),
    "c_vs_elite": L("Skill {s} vs elites and bosses", "Habilidad {s} contra élites y jefes"),
    "chart_t": L("DPS by skill level", "DPS por nivel de habilidad"),
    "ttk_t": L("Time to kill the example targets", "Tiempo para matar a los objetivos de ejemplo"),
    "c_target": L("{m} (skill {s})", "{m} (habilidad {s})"),
    "hits_s": L("{h} hits · {s}", "{h} golpes · {s}"), "hit_s1": L("1 hit", "1 golpe"),
    "kill_t": L("Hits and time to kill", "Golpes y tiempo para matar"),
    "kill_lead": L("The most common creatures of each hunting tier against the best melee and the best ranged weapon of the matching tier, at the skill that tier of weapons asks for. Time counts from your first hit.",
                   "Las criaturas más comunes de cada rango de caza contra la mejor arma cuerpo a cuerpo y la mejor a distancia del rango que corresponde, con la habilidad que pide ese rango de armas. El tiempo cuenta desde tu primer golpe."),
    "kill_sum": L("Skill {s} · Tier {w} weapons", "Habilidad {s} · armas de Tier {w}"),
    "c_creature": L("Creature", "Criatura"), "c_hp": L("Health", "Vida"),
    "miles_t": L("Milestones", "Hitos"),
    "miles_lead": L("A skill level opens the next tier of weapons of that skill (your character level opens the tier too). These are the weapons each milestone opens today.",
                    "Un nivel de habilidad abre el siguiente rango de armas de esa habilidad (tu nivel de personaje también tiene que abrir el rango). Estas son las armas que abre cada hito hoy."),
    "c_unlocks": L("Skill {s} · Tier {w}", "Habilidad {s} · Tier {w}"), "c_start": L("Start · Tier 1", "Inicio · Tier 1"),
    "miles_none": L("No Tier {a}–{b} weapons are in the game yet: those milestones only add damage for now.",
                    "Todavía no hay armas de Tier {a} a {b} en el juego: por ahora esos hitos sólo suman daño."),
    "train_t": L("Where to train", "Dónde entrenar"),
    "train_lead": L("Skill XP comes from time spent attacking ({x} per second with any weapon), not from the creature, so the best place to train is the one you can fight in without stopping. Hunt the tier that matches your weapons; the tier badge turns orange or red in the game when a creature is ahead of you.",
                    "La XP de habilidad sale del tiempo que pasás atacando ({x} por segundo con cualquier arma), no de la criatura, así que el mejor lugar para entrenar es donde podés pelear sin parar. Cazá el rango que va con tus armas; en el juego la insignia del rango se pone naranja o roja cuando una criatura te queda grande."),
    "c_band": L("Skill", "Habilidad"), "c_weapons": L("Your weapons", "Tus armas"), "c_hunt": L("Hunt", "Cazá"), "c_where": L("Where", "Dónde"),
    "c_time": L("Time to reach the next band", "Tiempo hasta la próxima franja"),
    "tier_n": L("Tier {w}", "Tier {w}"), "no_weapons": L("no Tier {w} yet", "todavía no hay Tier {w}"),
    "calc_t": L("Skill calculator", "Calculadora de habilidad"),
    "calc_lead": L("Pick a weapon, your skill and level and a target. It uses the same formulas as the tables above (and the game's server).",
                   "Elegí un arma, tu habilidad y tu nivel y un objetivo. Usa las mismas fórmulas que las tablas de arriba (y que el servidor del juego)."),
    "k_weapon": L("Weapon", "Arma"), "k_skill": L("Skill level", "Nivel de habilidad"), "k_level": L("Character level", "Nivel de personaje"),
    "k_target": L("Target", "Objetivo"),
    "o_hit": L("Damage per hit", "Daño por golpe"), "o_dps": L("DPS", "DPS"), "o_hits": L("Hits to kill", "Golpes para matar"),
    "o_ttk": L("Time to kill", "Tiempo para matar"), "o_next": L("Fighting to next skill level", "Pelea hasta el próximo nivel"),
    "noscript": L("The calculator needs JavaScript; the tables above have the same numbers.", "La calculadora necesita JavaScript; las tablas de arriba tienen los mismos números."),
    "radio_plan": L("The Radio level is set to unlock", "El nivel de Radio va a desbloquear"),
    "lv_x": L("level {l}: {u}", "nivel {l}: {u}"),
}

# Hand-written per skill: what it covers and how it plays (words only; every number is generated below).
COVERS = {
    "skill.edge": L("Swords, axes and chainsaws.", "Espadas, hachas y motosierras."),
    "skill.blunt": L("Hammers and maces.", "Martillos y mazas."),
    "skill.blades": L("Knives and twin blades.", "Cuchillos y hojas dobles."),
    "skill.firearms": L("Shotguns, carbines, rifles and revolvers.", "Escopetas, carabinas, rifles y revólveres."),
    "skill.precision": L("Precision rifles.", "Rifles de precisión."),
    "skill.spores": L("Spore projectors.", "Proyectores de esporas."),
    "skill.vitalism": L("Living weapons that fire synapse darts: they wound enemies and heal the operators they strike.",
                        "Armas vivas que disparan dardos sinápticos: hieren enemigos y curan a los operadores que tocan."),
    "skill.tech": L("Energy weapons: each shot draws from your worn battery, no ammunition.", "Armas de energía: cada disparo sale de la batería que llevás puesta, sin munición."),
    "skill.shielding": L("Shields. Always up while worn; trains on every hit it takes.", "Escudos. Siempre activos mientras los llevás; se entrena con cada golpe que recibe."),
}
STYLE = {
    "skill.edge": (L("Stay on one target and keep swinging", "Quedate sobre un objetivo y no pares de golpear"),
                   L("Long fights against one tough enemy", "Peleas largas contra un enemigo duro"),
                   L("A pause resets Heat; you must stand close", "Una pausa reinicia el Calor; tenés que estar cerca")),
    "skill.blunt": (L("Slow, heavy blows that delay the enemy's attacks", "Golpes lentos y pesados que atrasan los ataques del enemigo"),
                    L("Elites and bosses", "Élites y jefes"),
                    L("No bonus against common creatures; slow swings", "Sin bonificación contra criaturas comunes; golpes lentos")),
    "skill.blades": (L("Hit and run: step away, step in, strike", "Golpear y moverse: salir, entrar, pegar"),
                     L("Castoffs and other humanoids (finishing blows)", "Castoffs y otros humanoides (remates)"),
                     L("Shortest reach; beasts, dragons and machines are never finished", "El menor alcance; bestias, dragones y máquinas nunca se rematan")),
    "skill.firearms": (L("Mid range, steady fire on one target", "Media distancia, fuego constante sobre un objetivo"),
                       L("Single targets you can keep shooting", "Objetivos únicos a los que podés seguir disparando"),
                       L("Switching targets resets Suppression; uses rounds", "Cambiar de objetivo reinicia la Supresión; gasta balas")),
    "skill.precision": (L("Keep your distance and pick targets off", "Mantené la distancia y bajá objetivos de a uno"),
                        L("Enemies you can see coming", "Enemigos que ves venir"),
                        L("Up close the bonus is gone; slow shots", "De cerca la bonificación desaparece; disparos lentos")),
    "skill.spores": (L("Tag and keep moving: the poison keeps working", "Marcá y seguí moviéndote: el veneno sigue trabajando"),
                     L("Enemies you have to dodge", "Enemigos que tenés que esquivar"),
                     L("Lowest direct damage, short reach; poison does not grow with skill", "El menor daño directo, poco alcance; el veneno no crece con la habilidad")),
    "skill.vitalism": (L("Support: shoot enemies, dart your friends to heal them", "Apoyo: dispará a los enemigos, curá a tus compañeros con dardos"),
                       L("Party fights", "Peleas en grupo"),
                       L("Solo damage is modest; heals do not grow with skill", "Daño en solitario modesto; las curas no crecen con la habilidad")),
    "skill.tech": (L("No ammunition: your battery is your magazine", "Sin munición: tu batería es tu cargador"),
                   L("Long outings with a big battery", "Salidas largas con una batería grande"),
                   L("Below half charge the bonus is gone; an empty cell cannot fire", "Debajo de media carga la bonificación desaparece; con la celda vacía no dispara")),
    "skill.shielding": (L("Wear a shield and take the hits", "Llevá un escudo y aguantá los golpes"),
                        L("Holding the line for a party", "Sostener la línea para el grupo"),
                        L("Heavier shields slow you down", "Los escudos más pesados te hacen más lento")),
}
# The game's "Later: ..." lines (weapon_skills.gd LATER), in Spanish. If the game's English changes, the build reports it.
LATER_ES = {
    "skill.blunt": ("Later: breaking rock.", "romper roca."),
    "skill.blades": ("Later: silent takedowns.", "eliminaciones silenciosas."),
    "skill.precision": ("Later: weak points.", "puntos débiles."),
    "skill.spores": ("Later: fungal growth and area denial.", "crecimiento fúngico y negación de área."),
    "skill.vitalism": ("Later: stronger healing and tending the living.", "curas más fuertes y cuidar a los seres vivos."),
    "skill.tech": ("Later: hacking terminals, doors, turrets and drones.", "hackear terminales, puertas, torretas y drones."),
    "skill.shielding": ("Later: active block and parry.", "bloqueo activo y parada."),
}


def tt(key, lang, **kw):
    v = T[key][lang]
    return v.format(**kw) if kw else v


# --- The model (mirrored by assets/js/skills.js) -------------------------------------------------------------
def weapons():
    return [w for w in ITEMS.values() if w.get("weapon_family") in FAMILIES and w.get("weapon_type") and not w.get("planned")]


def is_elite(m):
    return m.get("tier") in ("elite", "boss")


def is_humanoid(m):
    return bool(m.get("humanoid", m.get("faction") == "faction.castoffs"))  # NpcDefinition: absent = Castoff faction


def can_execute(w, m):
    return w.get("weapon_family") == "skill.blades" and w.get("weapon_type") == "melee" and is_humanoid(m)


def perk_bonus(w, i, m):
    """The skill perk's bonus on the i-th hit (0-based) of a fight against m, at its usual uptime (see ASSUMPTIONS)."""
    fam, itv = w.get("weapon_family"), CM.interval(w)
    if fam == "skill.edge":
        stacks = CM.HEAT_MAX if CM.uses_fuel(w) else (min(i + 1, CM.HEAT_MAX) if itv <= HEAT_WINDOW else 1)
        return CM.HEAT_STEP * stacks
    if fam == "skill.firearms":
        return CM.SUPPRESS_STEP * (min(i + 1, CM.SUPPRESS_MAX) if itv <= SUPPRESS_WINDOW else 1)
    if fam == "skill.precision":
        return CM.PRECISION
    if fam == "skill.tech":
        return CM.OVERCHARGE
    if fam == "skill.blades":
        return CM.AMBUSH if i % 2 == 0 else 0.0  # Ambush on every other hit: AMBUSH_EXPECTED_UPTIME
    if fam == "skill.blunt":
        return CM.crush(w) if m is not None and is_elite(m) else 0.0
    return 0.0


def hit(w, skill, level, bonus):
    return CM.hit(CM.OPERATOR, w, ITEMS, bonus, skill, level)


def poison(w):
    a = CM.ammo_of(w, ITEMS)
    p = (a or {}).get("properties", {})
    return p.get("poison_per_second", 0), p.get("poison_seconds", 0.0)


def dps(w, skill, level, m=None):
    """Sustained damage per second: the perk at its steady state (Ambush on half the hits), poison included."""
    itv = CM.interval(w)
    if w.get("weapon_family") == "skill.blades":
        avg = CM.AMBUSH_UPTIME * hit(w, skill, level, CM.AMBUSH) + (1 - CM.AMBUSH_UPTIME) * hit(w, skill, level, 0.0)
    else:
        avg = hit(w, skill, level, perk_bonus(w, 99, m))
    return avg / itv + poison(w)[0]


def kill(w, skill, level, m):
    """Hits and seconds to kill m from full health: hits at 0, interval, 2 x interval...; poison ticks every second from
    the first hit while it lasts (a hit refreshes it); a Short Blades melee hit on a humanoid at or below the execute
    ratio kills. Times in whole milliseconds so Python and JavaScript order the events the same way (a hit first)."""
    hp_max = m["max_health"]
    hp = hp_max
    itv = round(CM.interval(w) * 1000)
    ps, psec = poison(w)
    psec_ms = round(psec * 1000)
    hits, t_hit, tick, until = 0, 0, None, -1
    for _ in range(100000):
        if tick is not None and tick < t_hit and tick <= until:
            hp -= ps
            if hp <= 0:
                return hits, tick / 1000
            tick += 1000
            continue
        if can_execute(w, m) and hp <= hp_max * EXECUTE:
            hp = 0
        else:
            hp -= hit(w, skill, level, perk_bonus(w, hits, m))
        hits += 1
        if ps > 0 and psec_ms >= 1000:
            if tick is None or tick > until:
                tick = t_hit + 1000
            until = t_hit + psec_ms
        if hp <= 0:
            return hits, t_hit / 1000
        t_hit += itv
    return hits, t_hit / 1000


def xp_seconds(skill):
    return G.skill_xp_to_next(skill) / CM.XP_PER_ATTACK_SECOND


def best(fam, skill, ranged=None, max_tier=None):
    """The weapon of a family (or any family: fam None, then melee/ranged by `ranged`) with the highest DPS that `skill`
    may use, at the character level that opens its tier."""
    pool = [w for w in weapons() if (fam is None or w["weapon_family"] == fam) and CM.tier_requirement(w)[1] <= skill
            and (ranged is None or (w["weapon_type"] == "ranged") == ranged) and (max_tier is None or w.get("gear_tier", 1) <= max_tier)
            and w["weapon_family"] != "skill.vitalism"]  # Vitalism is support: shown in its own row, not as a "best" damage pick
    return max(pool, key=lambda w: (dps(w, skill, lv_for(w)), w["id"])) if pool else None


def best_of_family(fam, skill):
    pool = [w for w in weapons() if w["weapon_family"] == fam and CM.tier_requirement(w)[1] <= skill]
    return max(pool, key=lambda w: (dps(w, skill, lv_for(w)), w["id"])) if pool else None


def lv_for(w):
    return CM.tier_requirement(w)[0]


def placed():
    c = {}
    for _z, lst in ZONE_MOBS.items():
        for x in lst:
            c[x["mob"]] = c.get(x["mob"], 0) + x["count"]
    return c


def targets():
    """The three example targets, picked by rule from the data: the toughest placed hunting-tier-1 common creature,
    the most placed tier-3 elite and the toughest placed boss."""
    c = placed()
    ms = [MOBS[i] for i in c if i in MOBS and i not in PRIVATE_MOBS]
    t1 = max([m for m in ms if m.get("hunt_tier") == 1 and m.get("tier") == "normal"], key=lambda m: (m["max_health"], m["id"]), default=None)
    el = max([m for m in ms if m.get("hunt_tier") == 3 and m.get("tier") == "elite"], key=lambda m: (c[m["id"]], m["max_health"], m["id"]), default=None)
    bo = max([m for m in ms if m.get("tier") == "boss"], key=lambda m: (m["max_health"], m["id"]), default=None)
    return [x for x in (t1, el, bo) if x]


# --- Formatting ------------------------------------------------------------------------------------------------
def dur(s, lang):
    if s < 60:
        return n(round(s, 1), lang) + "\u00a0s"
    if s < 5400:
        return n(round(s / 60, 1), lang) + "\u00a0min"
    return n(round(s / 3600, 1), lang) + "\u00a0h"


def hits_cell(w, skill, m, lang):
    h, s = kill(w, skill, lv_for(w), m)
    return tt("hit_s1", lang) if h == 1 and s == 0 else tt("hits_s", lang, h=n(h, lang), s=dur(s, lang))


def fam_link(f, lang):
    return f'<a href="#{S.skill_anchor(f)}">{e(FAMILIES[f][lang])}</a>'


def htier(tier):
    return f'<span class="htier">T{tier}</span>'


def reach(f, lang):
    rs = [w.get("properties", {}).get("attack_range", 0) for w in weapons() if w["weapon_family"] == f]
    rs = [r for r in rs if r]
    if not rs:
        return "—"
    lo, hi = min(rs), max(rs)
    return (n(lo, lang) if lo == hi else f"{n(lo, lang)}–{n(hi, lang)}") + " m"


# --- Perks in numbers (point 1) ------------------------------------------------------------------------------
def avg_ramp(step, cap):
    """Average bonus over a FIGHT_HITS-hit fight of a perk that adds `step` per chained hit up to `cap` stacks."""
    return sum(step * min(i + 1, cap) for i in range(FIGHT_HITS)) / FIGHT_HITS


def shield_red(level):
    return max(0.0, min(SHIELD_CAP, SHIELD_BASE + SHIELD_STEP * (max(level, 1) - 1)))


def stagger_rows(lang):
    """Blunt weapons grouped by (crush, stagger, interval): the delay per staggered blow, how often a blow can stagger
    (STAGGER_IMMUNITY), and the share of a lone enemy's attack time that costs it."""
    groups = {}
    for w in sorted([w for w in weapons() if w["weapon_family"] == "skill.blunt"], key=lambda w: (w.get("gear_tier", 1), w["display_name"])):
        key = (CM.crush(w), CM.stagger_seconds(w), CM.interval(w))
        groups.setdefault(key, []).append(w)
    out = []
    for (cr, st, itv), ws in groups.items():
        every = max(1, math.ceil(round(CM.STAGGER_IMMUNITY / itv, 6)))
        loss = st / (itv * every) if st else 0
        out.append((ws, cr, st, every, loss))
    return out


def batteries():
    bs = [b for b in ITEMS.values() if b["id"].startswith("item.battery.") and b.get("properties", {}).get("battery_capacity") and not b.get("planned")]
    return sorted(bs, key=lambda b: b["properties"]["battery_capacity"])


def perk_numbers(f, lang):
    es = lang == "es"
    ws = [w for w in weapons() if w["weapon_family"] == f]
    out = []
    if f == "skill.edge":
        out.append(("Calor: +{a} / +{b} / +{c} en el 1.º, 2.º y 3.er golpe encadenado (dentro de {w} s); en una pelea de {h} golpes, +{v} en promedio." if es else
                    "Heat: +{a} / +{b} / +{c} on the 1st, 2nd and 3rd chained hit (within {w} s); over a {h}-hit fight, +{v} on average.").format(
            a=pct(CM.HEAT_STEP, lang), b=pct(CM.HEAT_STEP * 2, lang), c=pct(CM.HEAT_STEP * CM.HEAT_MAX, lang), w=n(HEAT_WINDOW, lang),
            h=FIGHT_HITS, v=pct(avg_ramp(CM.HEAT_STEP, CM.HEAT_MAX), lang, 1)))
        saws = [w for w in ws if CM.uses_fuel(w)]
        if saws:
            out.append(("Motosierras ({s}): +{c} desde el primer corte; cada golpe quema {f} L de nafta." if es else
                        "Chainsaws ({s}): +{c} from the first cut; each hit burns {f} L of gas.").format(
                s=", ".join(lk(w["id"]) for w in saws), c=pct(CM.HEAT_STEP * CM.HEAT_MAX, lang),
                f=" / ".join(n(w["properties"]["fuel_per_attack"], lang) for w in saws)))
    elif f == "skill.blunt":
        for wl, cr, st, every, loss in stagger_rows(lang):
            names = ", ".join(lk(w["id"]) for w in wl)
            out.append(("{w}: Aplastar +{c} contra élites y jefes; cada golpe que desestabiliza atrasa el próximo ataque del enemigo {s} s. El mismo enemigo no se puede volver a desestabilizar por {i} s, así que desestabiliza {e}: cerca de un {l} menos de ataques de un enemigo solo." if es else
                        "{w}: Crush +{c} vs elites and bosses; a staggering blow pushes the enemy's next attack back {s} s. The same enemy cannot be staggered again for {i} s, so it staggers {e}: about {l} fewer attacks from a lone enemy.").format(
                w=names, c=pct(cr, lang), s=n(round(st, 2), lang), i=n(CM.STAGGER_IMMUNITY, lang), l=pct(loss, lang),
                e=("cada golpe" if every == 1 else f"uno de cada {every} golpes") if es else ("every blow" if every == 1 else f"every {every} blows")))
    elif f == "skill.blades":
        out.append(("Emboscada: +{p} si te moviste {d} m desde tu último golpe. Pegando y moviéndote, la mitad de tus golpes: +{v} en promedio." if es else
                    "Ambush: +{p} when you moved {d} m since your last hit. Hitting and moving, on half your hits: +{v} on average.").format(
            p=pct(CM.AMBUSH, lang), d=n(SK.get("AMBUSH_DISTANCE", 2.0), lang), v=pct(CM.AMBUSH * CM.AMBUSH_UPTIME, lang)))
        out.append(("Remate: un golpe cuerpo a cuerpo a un humanoide ({f}) con {r} de vida o menos lo mata. El último {r} de su vida no hace falta pegarlo." if es else
                    "Finishing blow: a melee hit on a humanoid ({f}) at {r} health or less kills it. You never have to deal the last {r} of its health.").format(
            f=lk("faction.castoffs"), r=pct(EXECUTE, lang)))
    elif f == "skill.firearms":
        slow = [w for w in ws if CM.interval(w) > SUPPRESS_WINDOW]
        out.append(("Supresión: +{s} por golpe seguido al mismo objetivo (dentro de {w} s), hasta +{m} desde el {c}.º golpe; cambiar de objetivo o una pausa la reinicia. En una pelea de {h} golpes, +{v} en promedio." if es else
                    "Suppression: +{s} per consecutive hit on the same target (within {w} s), up to +{m} from hit {c}; switching targets or a pause resets it. Over a {h}-hit fight, +{v} on average.").format(
            s=pct(CM.SUPPRESS_STEP, lang), w=n(SUPPRESS_WINDOW, lang), m=pct(CM.SUPPRESS_STEP * CM.SUPPRESS_MAX, lang), c=CM.SUPPRESS_MAX,
            h=FIGHT_HITS, v=pct(avg_ramp(CM.SUPPRESS_STEP, CM.SUPPRESS_MAX), lang, 1)))
        if slow:
            out.append(", ".join(lk(w["id"]) for w in slow) + (": demasiado lenta para encadenar." if es else ": too slow to chain."))
        spread = [w for w in ws if w.get("properties", {}).get("spread_targets", 0) > 0]
        for w in spread:
            p = w["properties"]
            out.append(("{w}: también pega a {t} enemigos más en un cono de {a}°, con {d} del daño." if es else
                        "{w}: also hits {t} more enemies in a {a}° cone, for {d} of the damage.").format(
                w=lk(w["id"]), t=p["spread_targets"], a=n(p.get("spread_half_angle", 15) * 2, lang), d=pct(p.get("spread_damage", 0), lang)))
    elif f == "skill.precision":
        rs = [w["properties"].get("attack_range", 0) for w in ws]
        out.append(("Alcance: +{p} a {d} m o más. Estas armas llegan a {r} m, así que la tenés en cada disparo si mantenés la distancia." if es else
                    "Range: +{p} at {d} m or more. These weapons reach {r} m, so you get it on every shot if you keep your distance.").format(
            p=pct(CM.PRECISION, lang), d=n(CM.PRECISION_DIST, lang), r=(n(min(rs), lang) + "–" + n(max(rs), lang)) if min(rs) != max(rs) else n(min(rs), lang)))
    elif f == "skill.tech":
        bs = batteries()
        for w in ws:
            eps = w["properties"].get("energy_per_shot", 0)
            if not eps or not bs:
                continue
            lo, hi = bs[0], bs[-1]
            shots = lambda b: int(b["properties"]["battery_capacity"] * (1 - CM.OVERCHARGE_MIN) // eps)
            out.append(("{w} ({x} de energía por disparo): +{p} mientras la batería está por encima de la mitad: {a} disparos con Sobrecarga con una {la} llena, {b} con una {lb}, antes de recargar." if es else
                        "{w} ({x} energy per shot): +{p} while your battery is above half: {a} Overcharged shots from a full {la}, {b} from a {lb}, before any recharge.").format(
                w=lk(w["id"]), x=n(eps, lang), p=pct(CM.OVERCHARGE, lang), a=n(shots(lo), lang), la=lk(lo["id"]), b=n(shots(hi), lang), lb=lk(hi["id"])))
    elif f == "skill.spores":
        for a in sorted([a for a in ITEMS.values() if a.get("properties", {}).get("poison_per_second") and not a.get("planned")], key=lambda a: a["properties"]["poison_per_second"]):
            p = a["properties"]
            out.append(("{a}: {d} de daño por segundo durante {s} s; cada golpe lo renueva (no se acumula): +{d} DPS mientras sigas pegando, {t} de un golpe suelto. Daño fijo: no crece con la habilidad. El golpe hace ×{m}." if es else
                        "{a}: {d} damage per second for {s} s; every hit renews it (it does not stack): +{d} DPS while you keep hitting, {t} from a single hit. Flat: it does not grow with skill. The hit itself does ×{m}.").format(
                a=lk(a["id"]), d=n(p["poison_per_second"], lang), s=n(p["poison_seconds"], lang), t=n(p["poison_per_second"] * int(p["poison_seconds"]), lang), m=n(p.get("ammo_multiplier", 1), lang)))
    elif f == "skill.vitalism":
        for a in sorted([a for a in ITEMS.values() if a.get("properties", {}).get("ally_heal") and not a.get("planned")], key=lambda a: a["properties"]["ally_heal"]):
            p = a["properties"]
            line = ("{a}: cura {h} a un operador que toca" if es else "{a}: heals an operator it strikes for {h}").format(a=lk(a["id"]), h=n(p["ally_heal"], lang))
            if p.get("surge_heal"):
                line += ("; un golpe a un enemigo cura {s} a cada operador a {r} m o menos de vos (vos incluido)" if es else
                         "; a hit on an enemy heals every operator within {r} m of you (you too) for {s}").format(s=n(p["surge_heal"], lang), r=n(p.get("surge_radius", 0), lang))
            out.append(line + ".")
        for w in ws:
            a = CM.ammo_of(w, ITEMS)
            if a and a["properties"].get("ally_heal"):
                out.append(("{w}: {h} de vida por segundo a un compañero. Curar es fijo (no crece con la habilidad) y cada cura entrena Vitalismo ({x} XP)." if es else
                            "{w}: {h} health per second to a teammate. Heals are flat (they do not grow with skill) and every heal trains Vitalism ({x} XP).").format(
                    w=lk(w["id"]), h=n(round(a["properties"]["ally_heal"] / CM.interval(w), 1), lang), x=n(SK.get("XP_PER_HIT", 10), lang)))
    elif f == "skill.shielding":
        lvls = [1, 10, 20, 35, 45, 55, SK.get("MAX_LEVEL", 100)]
        vals = " · ".join(f'{n(lv, lang)}: {pct(shield_red(lv), lang, 1)}' for lv in lvls)
        out.append(("Daño recibido de menos, por nivel de habilidad: {v}. Entrena {x} XP por golpe que recibe." if es else
                    "Less damage taken, by skill level: {v}. Trains {x} XP per hit it takes.").format(v=vals, x=n(SK.get("XP_PER_BLOCKED_HIT", 8), lang)))
        for w in sorted([i for i in ITEMS.values() if i.get("weapon_family") == "skill.shielding" and not i.get("planned")], key=lambda i: i.get("properties", {}).get("armor_defense", 0)):
            p = w["properties"]
            sp = p.get("speed_modifier", 0)
            out.append(("{w}: +{a} de armadura, +{r} de resistencia{s}." if es else "{w}: +{a} armour, +{r} resistance{s}.").format(
                w=lk(w["id"]), a=n(p.get("armor_defense", 0), lang), r=n(p.get("resistance_bonus", 0), lang),
                s=(f", {pct(sp, lang)} de velocidad" if es else f", {pct(sp, lang)} speed") if sp else ""))
    return out


def perk_short(f, lang):
    es = lang == "es"
    if f == "skill.edge":
        return ("Calor +" if es else "Heat +") + pct(CM.HEAT_STEP * CM.HEAT_MAX, lang)
    if f == "skill.blunt":
        cr = sorted({CM.crush(w) for w in weapons() if w["weapon_family"] == f}) or [0]
        span = pct(cr[0], lang) if cr[0] == cr[-1] else f"{pct(cr[0], lang)}–{pct(cr[-1], lang)}"
        return ("Aplastar +" if es else "Crush +") + span + (" · Desestabilizar" if es else " · Stagger")
    if f == "skill.blades":
        return ("Emboscada +" if es else "Ambush +") + pct(CM.AMBUSH, lang) + (" · remate" if es else " · finishing blow")
    if f == "skill.firearms":
        return ("Supresión +" if es else "Suppression +") + pct(CM.SUPPRESS_STEP * CM.SUPPRESS_MAX, lang)
    if f == "skill.precision":
        return ("+{p} a {d} m o más" if es else "+{p} at {d} m or more").format(p=pct(CM.PRECISION, lang), d=n(CM.PRECISION_DIST, lang))
    if f == "skill.spores":
        ps = sorted({a["properties"]["poison_per_second"] for a in ITEMS.values() if a.get("properties", {}).get("poison_per_second") and not a.get("planned")}) or [0]
        span = n(ps[0], lang) if ps[0] == ps[-1] else f"{n(ps[0], lang)}–{n(ps[-1], lang)}"
        return ("Veneno " if es else "Poison ") + span + "/s"
    if f == "skill.vitalism":
        hs = sorted({a["properties"]["ally_heal"] for a in ITEMS.values() if a.get("properties", {}).get("ally_heal") and not a.get("planned")})
        return ("Cura {a}–{b} por dardo" if es else "Heals {a}–{b} per dart").format(a=n(hs[0], lang), b=n(hs[-1], lang)) if hs else "—"
    if f == "skill.tech":
        return ("Sobrecarga +" if es else "Overcharge +") + pct(CM.OVERCHARGE, lang)
    if f == "skill.shielding":
        return ("{a}–{b} menos daño" if es else "{a}–{b} less damage").format(a=pct(shield_red(1), lang, 1), b=pct(shield_red(SK.get("MAX_LEVEL", 100)), lang, 1))
    return "—"


def planned_line(f, lang):
    later = SK.get("LATER", {}).get(f, "")
    if not later:
        return ""
    if lang == "es":
        en, es = LATER_ES.get(f, ("", ""))
        if en != later:
            K.gap(f"skills_page.LATER_ES[{f!r}] is out of date with the game's LATER line: {later!r}")
            return ""
        text = es[0].upper() + es[1:]
    else:
        text = later.split(":", 1)[-1].strip()
        text = text[0].upper() + text[1:]
    return f'<p class="wk-sub"><span class="wk-plan">{e(tt("planned", lang))}</span> {e(text)}</p>'


def radio_planned(lang):
    import wiki_mech as MX
    plans = MX.TX.get("rd_plans", [])
    if not plans:
        return f'<p class="wk-sub"><span class="wk-plan">{e(tt("planned", lang))}</span></p>'
    items = "; ".join(tt("lv_x", lang, l=n(lv, lang), u=u[lang]) for lv, u in plans)
    return f'<p class="wk-sub"><span class="wk-plan">{e(tt("planned", lang))}</span> {e(tt("radio_plan", lang))}: {e(items)}.</p>'


def family_card(f, lang):
    K_ = SK
    ws = [lk(w["id"]) for w in ITEMS.values() if w.get("weapon_family") == f]
    nums = perk_numbers(f, lang)
    box = (f'<div class="sk-nums"><b>{e(tt("nums_t", lang))}</b>' + ul(nums) + '</div>') if nums else ""
    return (f'<article class="wk-skill" id="{S.skill_anchor(f)}"><h3>{e(FAMILIES[f][lang])} <small>{e(K_.get("NAMES", {}).get(f, ""))}</small></h3>'
            f'<p>{e(COVERS[f][lang])}</p>{box}{planned_line(f, lang)}'
            f'<p class="wk-sub">{e(K.t("weapons", lang))}: {", ".join(ws) or "—"}</p></article>')


# --- Sections (points 2-8) -------------------------------------------------------------------------------------
def sec_suits(lang):
    rows = []
    for f in SK.get("FAMILIES", list(FAMILIES)):
        st, be, we = STYLE[f]
        rows.append([fam_link(f, lang), reach(f, lang), e(st[lang]), e(be[lang]), e(we[lang]), e(perk_short(f, lang))])
    return sec("suits", tt("suits_t", lang), f'<p>{e(tt("suits_lead", lang))}</p>' + table(
        [(tt("c_skill", lang), "text"), (tt("c_reach", lang), "text"), (tt("c_style", lang), "text"), (tt("c_best", lang), "text"),
         (tt("c_weak", lang), "text"), (tt("c_perk", lang), "text")], rows, sortable=False, cls="wrap-cells", keys=(3, 4, 5)))


def bench_rows():
    """[(family, [(skill, weapon, dps normal, dps elite)])] for the damage families."""
    out = []
    for f in SK.get("FAMILIES", list(FAMILIES)):
        cells = []
        for s in BENCH_SKILLS:
            w = best_of_family(f, s)
            if not w:
                continue
            el = next((m for m in targets() if is_elite(m)), None)
            cells.append((s, w, dps(w, s, lv_for(w)), dps(w, s, lv_for(w), el) if el else None))
        if cells:
            out.append((f, cells))
    return out


def chart(rows, lang):
    """Horizontal grouped bars (one group per skill, one bar per bench skill level): a static SVG, readable on phones."""
    colors = ("#7a6440", "#b97835", "#e2c88f")
    W_, left, right, bar, gap, head = 360, 8, 44, 9, 3, 18
    mx = max(c[2] for _f, cs in rows for c in cs)
    y, parts = 30, []
    leg = "".join(f'<rect x="{left + i * 92}" y="6" width="10" height="10" fill="{colors[i]}"/><text x="{left + 14 + i * 92}" y="15" class="sk-cl">{e(tt("c_at", lang, s=s))}</text>'
                  for i, s in enumerate(BENCH_SKILLS))
    for f, cs in rows:
        parts.append(f'<text x="{left}" y="{y + 11}" class="sk-cf">{e(FAMILIES[f][lang])}</text>')
        y += head
        for i, (s, _w, d, _el) in enumerate(cs):
            wd = (W_ - left - right) * d / mx
            parts.append(f'<rect x="{left}" y="{y}" width="{wd:.1f}" height="{bar}" rx="1" fill="{colors[BENCH_SKILLS.index(s)]}"/>'
                         f'<text x="{left + wd + 4:.1f}" y="{y + bar - 1}" class="sk-cv">{n(round(d, 1), lang, 1)}</text>')
            y += bar + gap
        y += 6
    label = tt("chart_t", lang)
    return (f'<figure class="sk-chart"><svg viewBox="0 0 {W_} {y}" role="img" aria-label="{e(label)}"><title>{e(label)}</title>{leg}{"".join(parts)}</svg>'
            f'<figcaption>{e(label)}</figcaption></figure>')


def assumptions(lang):
    es = lang == "es"
    tg = targets()
    lv = ", ".join(f"T{i + 1} → {n(l, lang)}" for i, l in enumerate(TIER_LEVEL[:3]))
    items = [
        ("Arma: la de más DPS de esa habilidad que tu nivel de habilidad permite usar, con su propia munición y sin chip." if es else
         "Weapon: the highest-DPS weapon of that skill your skill level allows, with its own ammunition and no chip."),
        (f"Nivel de personaje: el que abre el rango del arma ({lv}). Cada nivel suma {pct(SK.get('DAMAGE_PER_CHARACTER_LEVEL', 0.006), lang, 1)} de daño; cada nivel de habilidad, {pct(SK.get('DAMAGE_PER_SKILL_LEVEL', 0.01), lang)}." if es else
         f"Character level: the one that opens the weapon's tier ({lv}). Each level adds {pct(SK.get('DAMAGE_PER_CHARACTER_LEVEL', 0.006), lang, 1)} damage; each skill level, {pct(SK.get('DAMAGE_PER_SKILL_LEVEL', 0.01), lang)}."),
        (f"Ventajas: Calor y Supresión crecen golpe a golpe (DPS con el máximo, el tiempo para matar cuenta la subida); Emboscada en la mitad de los golpes; Precisión siempre a {n(CM.PRECISION_DIST, lang)} m o más; Sobrecarga con la batería por encima de la mitad; Aplastar sólo contra élites y jefes; el veneno se renueva con cada golpe." if es else
         f"Perks: Heat and Suppression build up hit by hit (DPS at the cap, time to kill counts the build-up); Ambush on half the hits; Precision always from {n(CM.PRECISION_DIST, lang)} m or more; Overcharge with the battery above half; Crush only against elites and bosses; poison renewed by every hit."),
        ("Todos los golpes conectan, sin pausas, contra un solo objetivo. Las criaturas no tienen armadura contra tus golpes. Remates de Hojas cortas contra humanoides incluidos." if es else
         "Every hit lands, no pauses, against one target. Creatures have no armour against your hits. Short Blades finishing blows on humanoids included."),
        ("Objetivos de ejemplo: " if es else "Example targets: ") + ", ".join(f'{lk(m["id"])} {htier(m["hunt_tier"])} ({n(m["max_health"], lang)} ' + ("de vida" if es else "health") + ")" for m in tg) + ".",
        ("El Vitalismo se mide por su daño; sus curas están arriba, en su tarjeta." if es else "Vitalism is measured by its damage; its heals are on its card above."),
    ]
    return f'<details class="sk-det"><summary>{e(tt("assume_t", lang))}</summary>' + ul(items) + "</details>"


def sec_bench(lang):
    rows = bench_rows()
    es = lang == "es"
    drows = []
    for f, cs in rows:
        names = []
        for _s, w, _d, _el in cs:
            if w["id"] not in [x for x, _ in names]:
                names.append((w["id"], lk(w["id"])))
        by = {s: (d, el) for s, _w, d, el in cs}
        crush_col = by[BENCH_SKILLS[-1]][1] if BENCH_SKILLS[-1] in by else None
        drows.append([fam_link(f, lang), " → ".join(x for _, x in names)] + [n(round(by[s][0], 1), lang, 1) if s in by else "—" for s in BENCH_SKILLS]
                     + [n(round(crush_col, 1), lang, 1) if crush_col is not None and abs(crush_col - by[BENCH_SKILLS[-1]][0]) > 1e-9 else "="])
    head = [(tt("c_skill", lang), "text"), (tt("c_weapon", lang), "text")] + [(tt("c_at", lang, s=s), "num") for s in BENCH_SKILLS] + [(tt("c_vs_elite", lang, s=BENCH_SKILLS[-1]), "num")]
    tg = targets()
    trows = []
    for f, cs in rows:
        by = {s: w for s, w, _d, _el in cs}
        trows.append([fam_link(f, lang)] + [hits_cell(by[s], s, m, lang) if s in by else "—" for s, m in zip(BENCH_SKILLS, tg)])
    thead = [(tt("c_skill", lang), "text")] + [(tt("c_target", lang, m=m["display_name"], s=s), "text") for s, m in zip(BENCH_SKILLS, tg)]
    inner = (f'<p>{e(tt("bench_lead", lang))}</p>' + assumptions(lang)
             + f'<h3>{e(tt("dps_t", lang))}</h3>' + table(head, drows, keys=(2, 3, 4)) + chart(rows, lang)
             + f'<h3>{e(tt("ttk_t", lang))}</h3>' + table(thead, trows, sortable=False, keys=(1, 2, 3)))
    return sec("benchmarks", tt("bench_t", lang), inner)


def common(tier, k=3):
    c = placed()
    ms = [MOBS[i] for i in c if i in MOBS and i not in PRIVATE_MOBS and MOBS[i].get("hunt_tier") == tier and MOBS[i].get("tier") != "boss"]
    return sorted(ms, key=lambda m: (-c[m["id"]], m["max_health"], m["id"]))[:k]


def sec_kill(lang):
    tiers = sorted({m.get("hunt_tier") for m in MOBS.values() if m.get("hunt_tier")})
    max_wt = max(w.get("gear_tier", 1) for w in weapons())
    out = ""
    for i, ht in enumerate(tiers):
        if ht > len(TIER_SKILL):
            continue
        ms = common(ht)
        wt, s = min(ht, max_wt), TIER_SKILL[ht - 1]
        pick = [x for x in (best(None, s, False, wt), best(None, s, True, wt)) if x]
        if not ms or not pick:
            continue
        rows = [[lk(m["id"]) + (" <small>" + e(RANK[m["tier"]][lang]) + "</small>" if m.get("tier") in RANK else ""), n(m["max_health"], lang)]
                + [hits_cell(w, s, m, lang) for w in pick] for m in ms]
        head = [(tt("c_creature", lang), "text"), (tt("c_hp", lang), "num")] + [(w["display_name"], "text") for w in pick]
        out += (f'<details class="sk-det"{" open" if i == 0 else ""}><summary>{htier(ht)} {e(tt("kill_sum", lang, s=n(s, lang), w=wt))}</summary>'
                + f'<p class="wk-sub">{" · ".join(lk(w["id"]) + " (" + e(FAMILIES[w["weapon_family"]][lang]) + ")" for w in pick)}</p>'
                + table(head, rows, sortable=False, keys=(1, 2, 3)) + "</details>")
    return sec("time-to-kill", tt("kill_t", lang), f'<p>{e(tt("kill_lead", lang))}</p>' + out)


def sec_milestones(lang):
    fams = [f for f in SK.get("FAMILIES", list(FAMILIES)) if f != "skill.shielding" or any(i.get("weapon_family") == f for i in ITEMS.values())]
    allw = [i for i in ITEMS.values() if i.get("weapon_family") in FAMILIES and not i.get("planned")]
    head = [(tt("c_skill", lang), "text")] + [(tt("c_start", lang) if i == 0 else tt("c_unlocks", lang, s=s, w=i + 1), "text") for i, s in enumerate(TIER_SKILL)]
    rows = []
    for f in fams:
        cells = []
        for i, _s in enumerate(TIER_SKILL):
            ws = sorted([w for w in allw if w["weapon_family"] == f and int(w.get("gear_tier", 1) or 1) == i + 1], key=lambda w: w["display_name"])
            cells.append(", ".join(lk(w["id"]) for w in ws) or "—")
        rows.append([fam_link(f, lang)] + cells)
    empty = [i + 1 for i in range(len(TIER_SKILL)) if not any(int(w.get("gear_tier", 1) or 1) == i + 1 for w in allw)]
    note = f'<p class="wk-note">{e(tt("miles_none", lang, a=empty[0], b=empty[-1]))}</p>' if empty and empty == list(range(empty[0], len(TIER_SKILL) + 1)) else ""
    bonus = " · ".join(f'{n(s, lang)}: +{pct(SK.get("DAMAGE_PER_SKILL_LEVEL", 0.01) * (s - 1), lang)}' for s in TIER_SKILL[1:])
    lead = tt("miles_lead", lang) + (" Daño extra en cada hito: " if lang == "es" else " Extra damage at each milestone: ") + bonus + "."
    return sec("milestones", tt("miles_t", lang), f'<p>{e(lead)}</p>' + table(head, rows, sortable=False, keys=(1, 2, 3)) + note)


def zones_for(tier):
    zs = [z for z in WORLD["zones"] if z.get("status") == "playable" and (z.get("hunting") or {}).get("tiers")]
    return [z for z in sorted(zs, key=lambda z: z["name"]) if z["hunting"]["tiers"][0] <= tier <= z["hunting"]["tiers"][1]]


def zone_list(zs):
    """Zones by place: the floors of one dungeon ("Castoff Hideout · Floor 2") collapse into one link with a count."""
    groups = {}
    for z in zs:
        groups.setdefault(z["name"].split(" · ")[0], []).append(z)
    out = []
    for name, g in groups.items():
        if len(g) == 1:
            out.append(lk(g[0]["id"]))
        else:
            first = next((z for z in g if z["name"] == name), g[0])
            out.append(f'{lk(first["id"], label=name)} <small>(×{len(g)})</small>')
    return ", ".join(out)


def sec_train(lang):
    max_wt = max(w.get("gear_tier", 1) for w in weapons())
    rows = []
    for i, s in enumerate(TIER_SKILL):
        hi = TIER_SKILL[i + 1] - 1 if i + 1 < len(TIER_SKILL) else None
        band = f"{n(s, lang)}–{n(hi, lang)}" if hi else f"{n(s, lang)}+"
        wt = i + 1
        has = any(int(w.get("gear_tier", 1) or 1) == wt for w in weapons())
        zs = zones_for(wt)
        nxt = dur(G.skill_xp_for(hi + 1) / CM.XP_PER_ATTACK_SECOND - G.skill_xp_for(s) / CM.XP_PER_ATTACK_SECOND, lang) if hi else "—"
        rows.append([band, e(tt("tier_n", lang, w=wt)) if has else f'{e(tt("tier_n", lang, w=min(wt, max_wt)))} <small>({e(tt("no_weapons", lang, w=wt))})</small>',
                     htier(wt), zone_list(zs) or "—", nxt])
    head = [(tt("c_band", lang), "text"), (tt("c_weapons", lang), "text"), (tt("c_hunt", lang), "text"), (tt("c_where", lang), "text"), (tt("c_time", lang), "text")]
    return sec("where-to-train", tt("train_t", lang), f'<p>{e(tt("train_lead", lang, x=n(CM.XP_PER_ATTACK_SECOND, lang)))}</p>'
               + table(head, rows, sortable=False, cls="wrap-cells", keys=(1, 2, 3)))


# --- Calculator (point 8) --------------------------------------------------------------------------------------
def calc_data(lang):
    ws = sorted(weapons(), key=lambda w: (SK.get("FAMILIES", list(FAMILIES)).index(w["weapon_family"]), w.get("gear_tier", 1), w["display_name"]))
    ms = sorted([m for m in MOBS.values() if m["id"] not in PRIVATE_MOBS and m.get("max_health")], key=lambda m: (m.get("hunt_tier", 0), m["max_health"], m["display_name"]))
    return {
        "lang": lang,
        "k": {"skillStep": SK.get("DAMAGE_PER_SKILL_LEVEL", 0.01), "levelStep": SK.get("DAMAGE_PER_CHARACTER_LEVEL", 0.006),
              "heatStep": CM.HEAT_STEP, "heatMax": CM.HEAT_MAX, "heatWindow": HEAT_WINDOW,
              "supStep": CM.SUPPRESS_STEP, "supMax": CM.SUPPRESS_MAX, "supWindow": SUPPRESS_WINDOW,
              "precision": CM.PRECISION, "precisionDist": CM.PRECISION_DIST, "overcharge": CM.OVERCHARGE, "ambush": CM.AMBUSH, "ambushUptime": CM.AMBUSH_UPTIME,
              "execute": EXECUTE, "xpPerSecond": CM.XP_PER_ATTACK_SECOND, "xpBase": SK.get("XP_BASE", 800.0), "xpRatio": SK.get("XP_RATIO", 1.125),
              "maxSkill": SK.get("MAX_LEVEL", 100), "maxLevel": G.RPG.get("LEVEL_LIMIT", 65535)},
        "weapons": [{"id": w["id"], "name": w["display_name"], "fam": w["weapon_family"], "famName": FAMILIES[w["weapon_family"]][lang],
                     "type": w["weapon_type"], "base": CM.base(w), "itv": CM.interval(w), "ammo": CM.ammo_mult(w, ITEMS),
                     "ps": poison(w)[0], "psec": poison(w)[1], "fuel": CM.uses_fuel(w), "crush": CM.crush(w),
                     "reqSkill": CM.tier_requirement(w)[1], "reqLevel": CM.tier_requirement(w)[0], "tier": int(w.get("gear_tier", 1) or 1)} for w in ws],
        "mobs": [{"id": m["id"], "name": m["display_name"], "hp": m["max_health"], "elite": is_elite(m), "rank": m.get("tier", "normal"),
                  "humanoid": is_humanoid(m), "ht": m.get("hunt_tier", 0)} for m in ms],
    }


def sec_calc(lang):
    D = calc_data(lang)
    w_opts, last = "", None
    for w in D["weapons"]:
        if w["famName"] != last:
            w_opts += ("</optgroup>" if last else "") + f'<optgroup label="{e(w["famName"])}">'
            last = w["famName"]
        w_opts += f'<option value="{e(w["id"])}">{e(w["name"])} · T{w["tier"]}</option>'
    w_opts += "</optgroup>"
    m_opts, last = "", None
    tg = targets()
    default_m = tg[1]["id"] if len(tg) > 1 else None
    for m in D["mobs"]:
        if m["ht"] != last:
            m_opts += ("</optgroup>" if last is not None else "") + f'<optgroup label="T{m["ht"]}">'
            last = m["ht"]
        extra = f' · {RANK[m["rank"]][lang]}' if m["rank"] in RANK else ""
        sel = " selected" if m["id"] == default_m else ""
        m_opts += f'<option value="{e(m["id"])}"{sel}>T{m["ht"]} · {e(m["name"])}{e(extra)} · {n(m["hp"], lang)}</option>'
    m_opts += "</optgroup>"
    out = "".join(f'<span><b id="sk-{k}">—</b><small>{e(tt(lbl, lang))}</small></span>' for k, lbl in
                  (("hit", "o_hit"), ("dps", "o_dps"), ("hits", "o_hits"), ("ttk", "o_ttk"), ("next", "o_next")))
    html_ = f"""<div class="panel wk-calc sk-calc" id="skcalc">
<label>{e(tt("k_weapon", lang))}<select id="sk-w">{w_opts}</select></label>
<label>{e(tt("k_target", lang))}<select id="sk-m">{m_opts}</select></label>
<label>{e(tt("k_skill", lang))}<input type="number" id="sk-s" min="1" max="{D["k"]["maxSkill"]}" value="20" inputmode="numeric"></label>
<label>{e(tt("k_level", lang))}<input type="number" id="sk-l" min="1" max="{D["k"]["maxLevel"]}" value="15" inputmode="numeric"></label>
<p class="wk-calc-out sk-out" aria-live="polite">{out}</p>
<p class="calc-note sk-note" id="sk-note"></p>
<noscript><p class="wk-note">{e(tt("noscript", lang))}</p></noscript>
</div>
<script type="application/json" id="sk-data">{json.dumps(D, ensure_ascii=False).replace("</", "<\\/")}</script>"""
    return sec("calculator", tt("calc_t", lang), f'<p>{e(tt("calc_lead", lang))}</p>' + html_)


# --- Build-time check: the JS calculator against this module --------------------------------------------------
_CHECKED = []


def check_js():
    """Runs assets/js/skills.js in node on a spread of cases and asserts it matches dps()/kill()/hit()/xp_seconds()."""
    if _CHECKED:
        return _CHECKED[0]
    D = calc_data("en")
    wid = {w["id"]: w for w in weapons()}
    cases = []
    for w in D["weapons"]:
        for m in D["mobs"][:: max(1, len(D["mobs"]) // 7)] + [x for x in D["mobs"] if x["elite"] or x["humanoid"]][:6]:
            for s, lv in ((1, 1), (20, 15), (45, 29), (63, 7)):
                cases.append({"w": w["id"], "m": m["id"], "s": s, "l": lv})
    node = shutil.which("node")
    if not node:
        _CHECKED.append("skipped (node not found)")
        print("  skills calculator self-check skipped: node not found")
        return _CHECKED[0]
    js = os.path.join(ROOT, "assets", "js", "skills.js")
    prog = ("const SK=require(process.argv[1]);const D=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "process.stdout.write(JSON.stringify(D.cases.map(c=>SK.compute(D.data,c.w,c.m,c.s,c.l))));")
    res = subprocess.run([node, "-e", prog, js], input=json.dumps({"data": D, "cases": cases}), capture_output=True, text=True, check=True)
    got = json.loads(res.stdout)
    bad = []
    for c, g in zip(cases, got):
        w, m = wid[c["w"]], MOBS[c["m"]]
        h, secs_ = kill(w, c["s"], c["l"], m)
        bonus = CM.AMBUSH if w["weapon_family"] == "skill.blades" else perk_bonus(w, 99, m)
        want = {"hit": hit(w, c["s"], c["l"], bonus), "dps": round(dps(w, c["s"], c["l"], m), 6), "hits": h, "ttk": round(secs_, 3),
                "next": round(xp_seconds(c["s"]), 3)}
        g = {k: (round(v, 6) if k == "dps" else round(v, 3) if k in ("ttk", "next") else v) for k, v in g.items() if k in want}
        if g != want:
            bad.append((c, want, g))
    assert not bad, f"skills.js disagrees with skills_page.py on {len(bad)} of {len(cases)} cases, e.g. {bad[:3]}"
    _CHECKED.append(f"{len(cases)} cases agree")
    print(f"  skills calculator self-check (node vs Python): {len(cases)} cases agree")
    return _CHECKED[0]


def body(lang):
    """The new sections in page order: (before the families) suits; (after) benchmarks, time to kill, calculator,
    milestones, where to train."""
    check_js()
    return sec_suits(lang), sec_bench(lang) + sec_kill(lang) + sec_calc(lang) + sec_milestones(lang) + sec_train(lang)
