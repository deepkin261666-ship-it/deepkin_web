# Hunting economics (2026-12-28, the owner: "a table with hunting spots, what there is, the level recommended, and if
# it's good for EXP, gold making or both"). A Tibia-style model, profit = loot - supplies, per hunting spot (one zone or
# floor with hostile spawns), computed from the game data only: creatures (health, blow, XP, coins, loot), spawn groups
# (counts, respawn, max alive), weapons and ammunition, trader prices and the combat rules through combat_math. Nothing
# is hand-typed, so a re-sync picks up new zones and creatures by itself.
#
# Pure functions over a data bundle (load()), so the same model runs on the site's synced snapshot (hunting.py, the
# wiki page) and on a game checkout (the analysis the game repo's docs/ECONOMY.md quotes). ASSUMPTIONS lists every
# choice the numbers depend on; the page prints them.
import glob
import json
import math
import os

import combat_math as CM
import gdconst as G

RPG = G.RPG
TIER_LEVEL, TIER_SKILL = CM.TIER_LEVEL, CM.TIER_SKILL

# --- Assumptions (printed on the page; change them here, never in the tables) -------------------------------------
OVERHEAD_SECONDS = 15.0     # per kill: finding the next creature, walking to it, picking up the loot, a bite to eat
RANGED_ACCURACY = 0.85      # share of ranged shots that hit (a miss still spends its round or energy)
EXPOSURE = {"melee": 0.8, "ranged": 0.35}  # share of the fight a creature's basic blow lands on you (ranged kites)
SKILL_OVER_GATE = 5         # weapon skill = the band's tier minimum + this (a hunter a little past the gate)
LOADOUTS = ("melee", "rounds", "precision", "energy", "gas")
LOADOUT_FAMILIES = {"rounds": ("skill.firearms",), "precision": ("skill.precision",), "energy": ("skill.tech",)}


def _json(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def load(root, layout="web"):
    """The data bundle. layout "web": the site's data/ snapshot (data/items, data/npcs ...); "game": a game checkout
    (data/entities/items ...)."""
    ent = os.path.join(root, "data", "entities") if layout == "game" else os.path.join(root, "data")
    items = {}
    for f in sorted(glob.glob(os.path.join(ent, "items", "*.json"))):
        d = _json(f)
        if d.get("id") and not d.get("retired"):
            items[d["id"]] = d
    mobs = {}
    for f in sorted(glob.glob(os.path.join(ent, "npcs", "*.json"))):
        d = _json(f)
        if d.get("id"):
            mobs[d["id"]] = d
    vehicles = [_json(f) for f in sorted(glob.glob(os.path.join(ent, "vehicles", "*.json")))]
    shops = {}
    for f in sorted(glob.glob(os.path.join(root, "data", "shops", "*.json"))):
        shops.update(_json(f).get("shops", {}))
    region = _json(os.path.join(root, "data", "starting_region.json"))
    world = _json(os.path.join(root, "data", "world", "world_map.json"))
    tiers = _json(os.path.join(root, "data", "progression", "hunt_tiers.json"))
    gates = _json(os.path.join(root, "data", "world", "level_gates.json"))
    banners = _json(os.path.join(root, "data", "world", "zone_banners.json")).get("zones", {})
    mods_path = os.path.join(root, "data", "loot", "weapon_mods.json")
    mods = _json(mods_path) if os.path.exists(mods_path) else {}
    return {"items": items, "mobs": mobs, "vehicles": vehicles, "shops": shops, "region": region, "world": world,
            "tiers": tiers, "gates": gates, "banners": banners, "mods": mods}


# --- Zones ----------------------------------------------------------------------------------------------------------
def map_zone(D, zid):
    """The world-map zone a game zone belongs to: itself, or the map whose `game.floors` holds it (C-3's benches, the
    Salt Pit's terraces)."""
    zones = {z["id"]: z for z in D["world"].get("zones", [])}
    if zid in zones:
        return zones[zid]
    return next((z for z in zones.values() if zid in (z.get("game") or {}).get("floors", [])), None)


def zone_name(D, zid, lang="en"):
    """The map's name, or for a sub-floor its field banner's title ("The Salt Pit · Terraces")."""
    z = next((z for z in D["world"].get("zones", []) if z["id"] == zid), None)
    if z:
        return z["name"]
    b = D["banners"].get(zid) or {}
    title = ((b.get("es") or {}).get("title") if lang == "es" else None) or b.get("title")
    if title:
        small = {"of", "the", "de", "la", "las", "los", "el", "del", "y"}
        words = title.lower().split(" ")
        return " ".join(w if (i and w in small and words[i - 1] != "·") else (w.upper() if "-" in w and len(w) <= 4 else w.capitalize()) for i, w in enumerate(words))
    return zid


def zone_depth(D, zid):
    """The map level (0 surface, -1, -2 ...) of a zone or of the map a sub-floor belongs to."""
    z = map_zone(D, zid)
    return int(z.get("level", 0)) if z else 0


# --- Prices -------------------------------------------------------------------------------------------------------
def buy_price(D, item_id):
    ps = [g["buy"] for sh in D["shops"].values() for g in sh.get("goods", []) if g["item"] == item_id and g.get("buy")]
    return min(ps) if ps else None


def sell_price(D, item_id):
    ps = [g["sell"] for sh in D["shops"].values() for g in sh.get("goods", []) if g["item"] == item_id and g.get("sell")]
    return max(ps) if ps else None


def heal_price_per_hp(D):
    """The cheapest Metal per health point a trader sells (food or capsules): what healing a fight costs."""
    best = None
    for iid, it in D["items"].items():
        hp = (it.get("properties") or {}).get("heal_amount", 0)
        p = buy_price(D, iid)
        if hp and p:
            best = min(best, p / hp) if best is not None else p / hp
    return best or 0.0


def gas_price(D):
    ps = [st["price_per_litre"] for fl in D["region"].get("floors", []) for st in fl.get("fuel_stations", []) if st.get("price_per_litre")]
    return min(ps) if ps else 0.0


def kwh_price(D):
    ps = [(st.get("charge") or {}).get("price_per_kwh") for fl in D["region"].get("floors", []) for st in fl.get("fuel_stations", [])]
    ps = [p for p in ps if p]
    return min(ps) if ps else 0.0


def recharge_service(D):
    for sh in D["shops"].values():
        if sh.get("recharge"):
            return sh["recharge"]
    return None


def item_value(D, item_id):
    """What a dropped item is worth: its best trader buy-back; healing items at the food price of the health they give."""
    it = D["items"].get(item_id) or {}
    hp = (it.get("properties") or {}).get("heal_amount", 0)
    p = sell_price(D, item_id)
    if p:
        return float(p)
    return hp * heal_price_per_hp(D) if hp else 0.0


# --- Levels, gear and the operator ----------------------------------------------------------------------------------
def band(D, tier):
    for t in D["tiers"].get("tiers", []):
        if t["tier"] == tier:
            lo, hi = t["levels"]
            return lo, (hi if hi else lo + 10)
    return None


def gear_tier_for_level(level):
    return max(i + 1 for i, lv in enumerate(TIER_LEVEL) if lv <= max(1, level))


def skill_for_tier(tier):
    return TIER_SKILL[min(tier, len(TIER_SKILL)) - 1] + (SKILL_OVER_GATE if tier > 1 else 0)


def armour(D, gtier):
    """Armour rating of the best non-planned piece per body slot the gear tier allows (no shield), plus the base."""
    best = {}
    for it in D["items"].values():
        slot, p = it.get("equipment_slot"), it.get("properties") or {}
        if it.get("planned") or not slot or slot in ("primary_weapon", "secondary_weapon") or not p.get("armor_defense"):
            continue
        if int(it.get("gear_tier") or 1) <= gtier:
            best[slot] = max(best.get(slot, 0), p["armor_defense"])
    return RPG.get("BASE_ARMOR", 10.0) + sum(best.values())


def reduction(rating):
    return min(RPG.get("MAX_DAMAGE_REDUCTION", 0.75), rating / (rating + 100.0))


CONST = _json(os.path.join(G.RULES, "constants.json"))


def energy_pool(cell_capacity, level):
    """EnergyRules.pool: the one operator core x the level factor x the cell rating / 100."""
    core, growth = CONST.get("OPERATOR_CORE", 110.0), CONST.get("LEVEL_GROWTH", 0.015)
    return core * (1 + growth * (max(level, 1) - 1)) * cell_capacity / 100.0


def best_cell(D, gtier):
    cells = [it for it in D["items"].values() if it.get("equipment_slot") == "battery" and not it.get("planned")
             and (it.get("properties") or {}).get("battery_capacity", 0) > 0 and int(it.get("gear_tier") or 1) <= gtier]
    return max(cells, key=lambda c: (c["properties"]["battery_capacity"], c["id"])) if cells else None


def energy_price(D, level):
    """Metal per energy point: a spare cell recharged by the trader (price + the reagent's buy-back value) refills the
    best cell the level may wear."""
    rc = recharge_service(D)
    cell = best_cell(D, gear_tier_for_level(level))
    if not rc or not cell:
        return 0.0
    # A full recharge's worth; partial recharges (2026-12-28) cost the same per point of energy (TradeRules.recharge_cost).
    metal = rc.get("price", 0) + rc.get("reagent_quantity", 1) * (rc.get("reagent_value") or sell_price(D, rc.get("reagent", "")) or 0)
    return metal / energy_pool(cell["properties"]["battery_capacity"], level)


def weapons(D):
    return [w for w in D["items"].values() if w.get("weapon_type") and w.get("weapon_family") and not w.get("planned")]


def pick_weapon(D, loadout, level):
    """The weapon a hunter of this level uses for a loadout: the highest sustained damage per second among the
    weapons the gear tier and the weapon skill allow."""
    gt = gear_tier_for_level(level)
    skill = skill_for_tier(gt)
    pool = []
    for w in weapons(D):
        lv, sk = CM.tier_requirement(w)
        if lv > level or sk > skill or w["weapon_family"] == "skill.vitalism":
            continue
        gas = CM.uses_fuel(w)
        if loadout == "melee" and (w["weapon_type"] != "melee" or gas):
            continue
        if loadout == "gas" and not gas:
            continue
        if loadout in LOADOUT_FAMILIES and (w["weapon_family"] not in LOADOUT_FAMILIES[loadout] or w["weapon_type"] != "ranged"):
            continue
        pool.append(w)
    if not pool:
        return None, skill
    return max(pool, key=lambda w: (CM.row(CM.OPERATOR, w, D["items"], skill, level)["dps"], w["id"])), skill


def ammo_cost_per_shot(D, w, level):
    """(Metal, what) one attack spends: a round, litres of gas or energy."""
    p = w.get("properties") or {}
    if CM.uses_fuel(w):
        return p["fuel_per_attack"] * gas_price(D), "gas"
    if p.get("energy_per_shot"):
        return p["energy_per_shot"] * energy_price(D, level), "energy"
    a = w.get("ammo_item_id")
    if a:
        return float(buy_price(D, a) or 0) * (1.0 - free_round_share(D, w)), a
    return 0.0, None


def free_round_share(D, w):
    """Share of shots that spend no round, built in (2026-12-28, weapon_mods.json "fast_firearm"; the game's
    WeaponMods.fast_firearm_saving): a gun of the listed families faster than max_interval. Improvements left out."""
    rule = (D.get("mods") or {}).get("fast_firearm") or {}
    p = w.get("properties") or {}
    if not rule or CM.uses_fuel(w) or p.get("energy_per_shot") or not w.get("ammo_item_id"):
        return 0.0
    if w.get("weapon_family") not in rule.get("families", []):
        return 0.0
    iv = p.get("attack_interval", 0.0)
    return min(float(rule.get("chance", 0.0)), float(rule.get("max_chance", 1.0))) if 0 < iv < rule.get("max_interval", 0.0) else 0.0


# --- One creature, one loadout --------------------------------------------------------------------------------------
def mob_dps(m):
    return m.get("attack_damage", 0) / max(0.1, m.get("attack_cooldown", 1.0))


def loot_value(D, m, ammo_used=None):
    """Average Metal a kill drops: coins, the scrap every kill gives, and each loot entry's chance x average quantity x
    value (the ammunition the hunter fires counts at its shop price: it saves buying it)."""
    c = m.get("coins") or [0, 0]
    v = (c[0] + c[1]) / 2.0
    v += item_value(D, "item.scrap_component")
    for e in m.get("loot", []):
        q = e.get("quantity", [1, 1])
        each = float(buy_price(D, e["item"]) or 0) if ammo_used and e["item"] == ammo_used else item_value(D, e["item"])
        v += float(e.get("chance", 1.0)) * (q[0] + q[1]) / 2.0 * each
    return v


def fight(D, m, loadout, level):
    """Per kill of m at `level` with the loadout's weapon: attacks, seconds, Metal spent (attacks + healing), loot and
    XP. None when the level has no weapon for that loadout."""
    w, skill = pick_weapon(D, loadout, level)
    if w is None:
        return None
    r = CM.row(CM.OPERATOR, w, D["items"], skill, level)
    per_hit = r["dps"] * r["interval"]  # the average perk and any poison per attack
    ranged = w["weapon_type"] == "ranged"
    acc = RANGED_ACCURACY if ranged else 1.0
    hits = max(1, math.ceil(m["max_health"] / max(1e-6, per_hit)))
    attacks = hits / acc
    secs = (attacks - 1) * r["interval"]
    shot, what = ammo_cost_per_shot(D, w, level)
    gt = gear_tier_for_level(level)
    taken = mob_dps(m) * secs * EXPOSURE["ranged" if ranged else "melee"] * (1 - reduction(armour(D, gt)))
    heal = taken * heal_price_per_hp(D)
    loot = loot_value(D, m, what if what and what.startswith("item.") else None)
    rounds = attacks * (1.0 - free_round_share(D, w)) if what and what.startswith("item.") else 0.0
    return {"weapon": w["id"], "skill": skill, "attacks": attacks, "rounds": rounds, "seconds": secs, "ammo": attacks * shot, "ammo_kind": what,
            "heal": heal, "taken": taken, "supplies": attacks * shot + heal, "loot": loot, "xp": m.get("xp", 0),
            "profit": loot - attacks * shot - heal}


# --- Spots ----------------------------------------------------------------------------------------------------------
def hostile(D, mid):
    m = D["mobs"].get(mid)
    return m is not None and bool(m.get("faction")) and bool(m.get("hunt_tier"))


def spots(D):
    """Every zone with hostile spawns: {zone, slots: [{mob, slots, respawn}], rare: [...], static: {mob: n}}."""
    out = {}
    for g in D["region"].get("spawn_groups", []):
        z = out.setdefault(g["zone_id"], {"zone": g["zone_id"], "groups": [], "rare": []})
        members = [(mem["content_id"], mem["count"]) for mem in g["members"] if hostile(D, mem["content_id"])]
        if not members:
            continue
        total = sum(c for _m, c in members)
        alive = min(total, g.get("max_alive") or total)
        rs = g.get("respawn_seconds") or [60, 60]
        z["groups"].append({"id": g["id"], "members": members, "alive": alive, "respawn": (rs[0] + rs[1]) / 2.0, "respawn_range": (rs[0], rs[1])})
        if g.get("rare") and hostile(D, g["rare"]["content_id"]):
            z["rare"].append(dict(g["rare"], group=g["id"]))
    for en in D["region"].get("entities", []):
        if en.get("entity_type") == 2 and hostile(D, en["content_id"]):
            z = out.setdefault(en["zone_id"], {"zone": en["zone_id"], "groups": [], "rare": []})
            z["groups"].append({"id": "static", "members": [(en["content_id"], 1)], "alive": 1, "respawn": None})
    # A place whose creatures never come back (placed once, no spawn group) is not a hunting spot.
    return {k: v for k, v in out.items() if any(g["respawn"] for g in v["groups"])}


def spawn_rates(D, spot):
    """Kills per hour each creature can give at most (every slot refilled as soon as its respawn allows), and its share
    of the spot's kills. A boss is kept apart (one boss a respawn)."""
    rates = {}
    for g in spot["groups"]:
        total = sum(c for _m, c in g["members"])
        per_hour = (g["alive"] * 3600.0 / g["respawn"]) if g["respawn"] else 0.0  # static mobs never come back
        for mid, c in g["members"]:
            rates[mid] = rates.get(mid, 0.0) + per_hour * c / total
    return rates


def counts(spot):
    c = {}
    for g in spot["groups"]:
        for mid, n in g["members"]:
            c[mid] = c.get(mid, 0) + n
    return c


def main_tier(D, spot):
    """The tier most of the spot's kills are (spawn-weighted, bosses aside), rounded down from the average."""
    rates = spawn_rates(D, spot)
    w = {mid: r for mid, r in rates.items() if D["mobs"][mid].get("tier") != "boss"} or rates
    tot = sum(w.values()) or 1.0
    avg = sum(D["mobs"][mid]["hunt_tier"] * r for mid, r in w.items()) / tot
    if not any(w.values()):  # only static creatures
        c = counts(spot)
        avg = sum(D["mobs"][mid]["hunt_tier"] * n for mid, n in c.items()) / sum(c.values())
    return int(math.floor(avg + 0.5))


def recommended_level(D, spot):
    lo, hi = band(D, main_tier(D, spot))
    return lo, hi, (lo + hi) // 2


def hour(D, spot, loadout, level):
    """A solo hour at the spot: kills (the slower of fighting speed and respawns), XP, loot, supplies and profit. Bosses
    are left out (their own row in boss_rows)."""
    rates = spawn_rates(D, spot)
    mix = {mid: r for mid, r in rates.items() if D["mobs"][mid].get("tier") != "boss" and r > 0}
    if not mix:
        return None
    tot = sum(mix.values())
    per = {mid: fight(D, D["mobs"][mid], loadout, level) for mid in mix}
    if any(v is None for v in per.values()):
        return None
    share = {mid: r / tot for mid, r in mix.items()}
    secs = sum(share[m] * (per[m]["seconds"] + OVERHEAD_SECONDS) for m in mix)
    kills = min(3600.0 / secs, tot)
    avg = {k: sum(share[m] * per[m][k] for m in mix) for k in ("xp", "loot", "ammo", "heal", "supplies", "profit")}
    out = {k + "_h": v * kills for k, v in avg.items()}
    out.update({"kills_h": kills, "spawn_cap": tot, "spawn_limited": kills >= tot - 1e-9, "weapon": next(iter(per.values()))["weapon"],
                "per_kill": avg, "mobs": per})
    return out


def levels_per_hour(xp_h, level):
    return xp_h / max(1, G.xp_to_next(level))


def boss_rows(D, spot, level):
    out = []
    for g in spot["groups"]:
        for mid, _n in g["members"]:
            m = D["mobs"][mid]
            if m.get("tier") == "boss":
                out.append({"mob": mid, "respawn": g["respawn"], "fights": {lo: fight(D, m, lo, level) for lo in LOADOUTS}})
    for r in spot["rare"]:
        m = D["mobs"][r["content_id"]]
        out.append({"mob": r["content_id"], "respawn": None, "rare": r, "fights": {lo: fight(D, m, lo, level) for lo in LOADOUTS}})
    return out


def analyse(D):
    """Every spot at its recommended level: {zone: {tiers, level, hours: {loadout: hour}, bosses, ...}}."""
    res = {}
    for zid, sp in spots(D).items():
        lo, hi, lv = recommended_level(D, sp)
        hours = {lo_: hour(D, sp, lo_, lv) for lo_ in LOADOUTS}
        c = counts(sp)
        res[zid] = {"spot": sp, "main_tier": main_tier(D, sp), "levels": (lo, hi), "level": lv, "hours": hours,
                    "tiers": sorted({D["mobs"][m]["hunt_tier"] for m in c} | {D["mobs"][r["content_id"]]["hunt_tier"] for r in sp["rare"]}),
                    "bosses": boss_rows(D, sp, lv), "counts": c}
    return res


def verdicts(res):
    """EXP / money / both / neither, each against the spots within one hunting tier of this one (so a tier-1 cave is
    not compared with the dragons): XP per hour and the best loadout's profit per hour against those spots' medians."""
    xp = {z: (r["hours"]["melee"] or {}).get("xp_h", 0.0) for z, r in res.items()}
    best = {z: best_profit(r)[1] for z, r in res.items()}
    out = {}
    for z, r in res.items():
        near = [o for o, q in res.items() if abs(q["main_tier"] - r["main_tier"]) <= 1]
        exp = xp[z] >= _median([xp[o] for o in near])
        money = best[z] > 0 and best[z] >= _median([best[o] for o in near])
        out[z] = "both" if exp and money else "exp" if exp else "money" if money else "neither"
    return out


def best_profit(r):
    cands = [(lo, h["profit_h"]) for lo, h in r["hours"].items() if h]
    return max(cands, key=lambda x: x[1]) if cands else (None, 0.0)


def _median(xs):
    xs = sorted(xs)
    if not xs:
        return 0.0
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


# --- Travel ---------------------------------------------------------------------------------------------------------
def vehicle_costs(D):
    """Per bike: Metal per km, range on a full store, cost of a full store, Metal per hour at top speed."""
    gas, kwh = gas_price(D), kwh_price(D)
    out = []
    for v in D["vehicles"]:
        pt = v.get("power_type", "fuel")
        f, c = v.get("fuel_per_meter", 0.0), v.get("charge_per_meter", 0.0)
        if pt == "electric":
            per_km, rng, full = c * 1000 * kwh, v["max_charge"] / c / 1000, v["max_charge"] * kwh
        elif pt == "hybrid":
            per_km = c * 1000 * kwh  # on its battery; on the engine it burns fuel + the extra
            rng = (v["max_charge"] / c + v["max_fuel"] / (f + v.get("hybrid_extra_fuel_per_meter", 0.0))) / 1000
            full = v["max_charge"] * kwh + v["max_fuel"] * gas
        else:
            per_km, rng, full = f * 1000 * gas, v["max_fuel"] / f / 1000, v["max_fuel"] * gas
        out.append({"id": v["id"], "name": v.get("display_name", v["id"]), "power": pt, "per_km": per_km, "range_km": rng,
                    "full": full, "per_hour": per_km * v.get("max_speed", 10) * 3.6})
    return out
