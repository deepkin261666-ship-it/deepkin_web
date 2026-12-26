"""Operators (0.10.0, 2026-12-26): one body for everyone, a look, power chips in MOD I and speed from gear.

The rules come from the game (docs/OPERATORS.md there) through the synced data: the chip items (data/items/item_chip_*.json,
their "chip" block), the look (data/appearance/appearance.json), and the constants of rpg_rules.gd, combat_skills.gd,
power_chips.gd, movement_rules.gd and energy_rules.gd (data/rules/). This module only adds the player-facing words
(EN + ES, voseo) and the old class -> chip / look mapping the migration uses. Numbers are never typed here.
"""
import json
import os

import gdconst as G
from i18n import L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RPG, COMBAT = G.RPG, G.COMBAT
CHIPS_GD = G.parse("power_chips.gd")
MOVE = G.parse("movement_rules.gd")


def _json(rel, default):
    try:
        return json.load(open(os.path.join(ROOT, "data", rel)))
    except (OSError, ValueError):
        return default


LOOK = _json("appearance/appearance.json", {"accents": [], "headgear": []})
CONST = _json("rules/constants.json", {})

# PowerChips.ALL: the chip case's order.
CHIP_IDS = CHIPS_GD.get("ALL", ["item.chip.bastion", "item.chip.long_shot", "item.chip.bloom", "item.chip.overload"])

# Player-facing words per chip. "portrait" is the old class render in assets/img/classes/ (the same kit and colours the
# migration gives that class's operators: accent + headgear below), "civ" the civilisation the chip's pattern comes from.
CHIPS = {
    "item.chip.bastion": {
        "key": "bastion", "power": "ability.bastion", "color": "e0902a", "portrait": "foundry", "old_class": "Foundry",
        "accent": "accent.amber", "headgear": "headgear.welder", "civ": L("La Forja", "La Forja"),
        "role": L("Front line · hold the room", "Primera línea · sostener la sala"),
        "pitch": L("For whoever stands in the doorway. Bastion pulls the room onto you and makes you hard to move; Momentum braces you and the people behind you when the hits keep coming.",
                   "Para el que se planta en la puerta. Bastion se trae a toda la sala encima y te vuelve difícil de mover; Momentum te refuerza a vos y a los que están atrás cuando los golpes no paran."),
        "power_desc": L("Provoke enemies within 7 m onto you and take 30% less damage for 4 s. You move slower while braced (×0.55).",
                        "Provocás a los enemigos a 7 m para que vayan por vos y recibís 30% menos daño durante 4 s. Mientras resistís te movés más lento (×0,55)."),
        "passive_desc": L("Every third hit you take braces you (35% less damage) and allies within 5 m (20% less) for 2 s.",
                          "Cada tercer golpe que recibís te refuerza (35% menos daño) y a los aliados a 5 m (20% menos) durante 2 s."),
    },
    "item.chip.long_shot": {
        "key": "long-shot", "power": "ability.long_shot", "color": "3aa8e0", "portrait": "drift", "old_class": "Drift",
        "accent": "accent.sky", "headgear": "headgear.goggles", "civ": L("La Deriva", "La Deriva"),
        "role": L("Range · pick your target", "Distancia · elegí el blanco"),
        "pitch": L("For whoever would rather not be close. Long Shot loads one big shot that reaches farther; Trailblazer rewards you for staying on the same target.",
                   "Para el que prefiere no estar cerca. Long Shot carga un disparo grande que llega más lejos; Trailblazer te premia por quedarte sobre el mismo blanco."),
        "power_desc": L("Your next shot within 4 s deals ×2.5 damage with 50% more range.",
                        "Tu próximo disparo dentro de 4 s hace ×2,5 de daño con 50% más de alcance."),
        "passive_desc": L("Hitting a target you hit in the last 4 s deals 8% more damage.",
                          "Golpear a un blanco que golpeaste en los últimos 4 s hace 8% más de daño."),
    },
    "item.chip.bloom": {
        "key": "bloom", "power": "ability.bloom", "color": "5cc25a", "portrait": "verdant", "old_class": "Verdant",
        "accent": "accent.moss", "headgear": "headgear.filter_mask", "civ": L("Lo Vivo", "Lo Vivo"),
        "role": L("Support · keep the crew breathing", "Apoyo · mantener viva a la cuadrilla"),
        "pitch": L("For whoever keeps the crew standing. Bloom heals you and everyone near you, or poisons the room if you carry a Spores weapon; Regrowth patches you up between fights.",
                   "Para el que mantiene en pie a la cuadrilla. Bloom te cura a vos y a todos los que tenés cerca, o envenena la sala si llevás un arma de Esporas; Regrowth te emparcha entre pelea y pelea."),
        "power_desc": L("Heal yourself and allies within 5 m over 6 s. With a Spores weapon in hand, Bloom poisons nearby enemies instead.",
                        "Te curás vos y los aliados a 5 m durante 6 s. Con un arma de Esporas en la mano, Bloom envenena a los enemigos cercanos."),
        "passive_desc": L("Out of combat you regenerate 2 health every 2 s.", "Fuera de combate regenerás 2 de vida cada 2 s."),
    },
    "item.chip.overload": {
        "key": "overload", "power": "ability.overload", "color": "9a6be0", "portrait": "relay", "old_class": "Relay",
        "accent": "accent.violet", "headgear": "headgear.visor", "civ": L("La Red", "La Red"),
        "role": L("Burst · one hit that counts", "Ráfaga · un golpe que cuenta"),
        "pitch": L("For whoever wants the next hit to count. Overload triples it and hands your Dash straight back; Relay shares the spark with the crew around you.",
                   "Para el que quiere que el próximo golpe cuente. Overload lo triplica y te devuelve el Dash al toque; Relay comparte la chispa con la cuadrilla que tenés alrededor."),
        "power_desc": L("Your next hit within 3 s deals triple damage, and your next Dash is ready at once.",
                        "Tu próximo golpe dentro de 3 s hace triple daño y tu próximo Dash queda listo al instante."),
        "passive_desc": L("Overload also gives allies within 8 m +5 energy and takes 2 s off their Dash.",
                          "Overload también les da +5 de energía a los aliados a 8 m y les descuenta 2 s del Dash."),
    },
}

POWER_NAMES = COMBAT.get("NAMES", {})
POWER_MULT = {"ability.long_shot": COMBAT.get("LONG_SHOT_DAMAGE", 2.5), "ability.overload": COMBAT.get("OVERLOAD_DAMAGE", 3.0)}

HEADGEAR_ES = {
    "headgear.cap": "La gorra de siempre.",
    "headgear.welder": "Gorra de soldador con el lente levantado y un respirador de dos filtros.",
    "headgear.goggles": "Antiparras de expedición con correa y una bufanda contra la arena.",
    "headgear.filter_mask": "Máscara de filtro orgánica, con filtros de vaina y sombreros de hongo.",
    "headgear.visor": "Visor envolvente y un auricular con antena.",
}

DASH = {
    "name": L("Dash", "Dash"),
    "desc": L("Burst a few metres in the direction you are moving (or facing). Everyone has it, chip or not.",
              "Te impulsás unos metros en la dirección en la que te movés (o mirás). Lo tiene todo el mundo, con chip o sin chip."),
}


def chip_item(items, cid):
    return items.get(cid) or {}


def chip_spec(items, cid):
    """The chip block of the item (power, passive, key_skills)."""
    return chip_item(items, cid).get("chip", {})


def passive_name(passive_id):
    return {"passive.momentum": "Momentum", "passive.trailblazer": "Trailblazer", "passive.regrowth": "Regrowth",
            "passive.relay": "Relay"}.get(passive_id, passive_id.split(".")[-1].title())


def power_cost(power_id):
    return COMBAT.get("POWER_ENERGY_COSTS", {}).get(power_id, COMBAT.get("ABILITY_ENERGY_COST", 15.0))


def power_cooldown(power_id):
    return COMBAT.get("POWER_COOLDOWNS", {}).get(power_id, COMBAT.get("ABILITY_COOLDOWN", 12.0))


def body():
    """The one operator body (RpgRules, EnergyRules, MovementRules)."""
    return {
        "health": RPG.get("BASE_HEALTH", 110), "health_lvl": RPG.get("HEALTH_PER_LEVEL", 2),
        "carry": RPG.get("CARRY_BASE", 60.0), "carry_lvl": RPG.get("CARRY_PER_LEVEL", 2.0),
        "armor": RPG.get("BASE_ARMOR", 10.0), "res": RPG.get("BASE_RESISTANCE", 10.0),
        "energy": CONST.get("OPERATOR_CORE", 110.0), "energy_lvl": CONST.get("LEVEL_GROWTH", 0.015),
        "speed": MOVE.get("BASE_WALK_SPEED", 5.5), "speed_min": MOVE.get("SPEED_FACTOR_MIN", 0.75),
        "speed_max": MOVE.get("SPEED_FACTOR_MAX", 1.15), "bastion_speed": MOVE.get("BASTION_SPEED_FACTOR", 0.55),
        "dash_cd": COMBAT.get("DASH_COOLDOWN", 5.0), "dash_cost": COMBAT.get("DASH_ENERGY_COST", 6.0),
        "boot": CHIPS_GD.get("CHIP_BOOT_SECONDS", 6.0), "lock": COMBAT.get("COMBAT_LOCK_SECONDS", 5.0),
        "max_eff": CONST.get("MAX_EFFICIENCY", 0.2), "eff_skill": CONST.get("EFFICIENCY_FULL_SKILL", 70),
    }


def speed_items(items):
    """Worn items with a speed_modifier, fastest first (MovementRules.walk_speed_for)."""
    out = [i for i in items.values() if i.get("properties", {}).get("speed_modifier")]
    return sorted(out, key=lambda i: (-i["properties"]["speed_modifier"], i["display_name"]))


def accent(aid):
    return next((a for a in LOOK.get("accents", []) if a["id"] == aid), {"name": aid, "color": "888888"})


def headgear(hid):
    return next((h for h in LOOK.get("headgear", []) if h["id"] == hid), {"name": hid, "description": ""})


def look_chip(look, lang):
    """A person's look ({"accent", "headgear"}) as a swatch chip: colour + accent name · headgear name."""
    if not look:
        return ""
    a, h = accent(look.get("accent", "")), headgear(look.get("headgear", ""))
    return f'<span class="chip"><i style="background:#{a["color"]}"></i>{a["name"]} · {h["name"]}</span>'


def look_color(look):
    return "#" + accent((look or {}).get("accent", "")).get("color", "e0902a") if look and look.get("accent") else None
