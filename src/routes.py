# Map deep links (companion plan phases 3–4, 2026-12-30): pins and zone-to-zone routes.
#   world.html?pin=<id>#map            every zone where a creature spawns, a person stands or an item comes from
#   world.html?to=<zone>&from=<zone>#map   the shortest way in passages (zone hops; lifts switch the depth level)
#   world.html?quest=<id>&step=<n>#map  the zones of one quest step, with the route from the start zone
# The zone graph comes from the synced passages (data/world/world_map.json connections and one-way extractions), the
# same data the map draws. Routes are zone hops, not footpaths, and say so. Pins are per zone, never coordinates.
import collections
import json
import os

import worldmap as WM
from i18n import L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = WM.load()
ZONES = {z["id"]: z for z in DATA["zones"]}
SUB = WM.sub_floors(DATA)
START = "zone.outpost"
HOME = "zone.dustline"

T = {
    "route_t": L("Route", "Ruta"), "from": L("from", "desde"),
    "hops_note": L("Zone by zone, not a footpath.", "Zona por zona, no es un camino a pie."),
    "door": L("level {n}+", "nivel {n}+"),
    "on_map": L("Show on the map", "Ver en el mapa"), "route_map": L("Route on the map", "Ruta en el mapa"),
}


def tt(key, lang, **kw):
    v = T[key][lang]
    return v.format(**kw) if kw else v


def zone_of(zid):
    """A sub-floor (C-3's Rig, the Salt Pit's floor) counts as its map, as in the game."""
    return SUB.get(zid, zid)


def _graph():
    g = collections.defaultdict(list)
    for c in DATA.get("connections", []):
        if c.get("status") != "playable":
            continue
        a, b = c["ends"][0], c["ends"][1]
        for x, y in ((a, b), (b, a)):
            if ZONES.get(x["zone"], {}).get("status") == "playable" and ZONES.get(y["zone"], {}).get("status") == "playable":
                g[x["zone"]].append((y["zone"], c["kind"]))
    for z in DATA["zones"]:
        ex = z.get("extraction")
        if ex and z.get("status") == "playable":
            g[z["id"]].append((ex["zone"], "lift"))  # one way up
    return g


GRAPH = _graph()


def route(a, b):
    """[(zone, passage kind into it)] from a to b, shortest in hops (None when there is no way)."""
    a, b = zone_of(a), zone_of(b)
    if a == b:
        return [(a, None)]
    prev = {a: None}
    q = collections.deque([a])
    while q:
        cur = q.popleft()
        for nxt, kind in GRAPH.get(cur, []):
            if nxt not in prev:
                prev[nxt] = (cur, kind)
                if nxt == b:
                    q.clear()
                    break
                q.append(nxt)
    if b not in prev:
        return None
    path, cur = [], b
    while cur != a:
        p, kind = prev[cur]
        path.append((cur, kind))
        cur = p
    path.append((a, None))
    return path[::-1]


def nearest(a, zones):
    """The route from a to the closest of zones (fewest hops), or None."""
    best = None
    for z in zones:
        p = route(a, z)
        if p and (best is None or len(p) < len(best)):
            best = p
    return best


def route_text(path, lang):
    """'The Outpost → elevator → The Scarp → The Saltpan': lifts and tubes named, level doors marked."""
    if not path:
        return ""
    doors = WM.level_doors()
    out = []
    for zid, kind in path:
        if kind in ("elevator", "lift", "tube", "shaft"):
            out.append(WM.L_(WM.CONN[kind], lang).lower())
        name = ZONES.get(zid, {}).get("name", zid)
        if doors.get(zid):
            name += f" ({tt('door', lang, n=doors[zid])})"
        out.append(name)
    return " → ".join(out)


# --- Pins ----------------------------------------------------------------------------------------------------------
def pins(K, MX):
    """{pin id: [zone ids]} for creatures, people, items and materials (K = wiki, MX = wiki_mech)."""
    out = {}

    def add(pid, zid):
        zid = zone_of(zid)
        if zid in ZONES:
            out.setdefault(pid, [])
            if zid not in out[pid]:
                out[pid].append(zid)

    for zid, lst in K.ZONE_MOBS.items():
        for x in lst:
            add(x["mob"], zid)
    for pid, p in K.PEOPLE.items():
        if p.get("zone"):
            add(pid, p["zone"])
    for iid, drops in K.DROPPED.items():
        if iid == K.CONST.get("SCRAP_COMPONENT_ID", "item.scrap_component") or iid == K.CONST.get("COIN_ITEM_ID"):
            continue
        for mid, _ch, _a, _b in sorted(drops, key=lambda x: -x[1]):
            for z in out.get(mid, []):
                add(iid, z)
    for iid, found in K.FOUND.items():
        for kind, a, _q, extra in found:
            if kind in ("ground", "placed", "drill"):
                add(iid, a)
    for npc, sh in MX.SHOPS.items():
        z = (K.PEOPLE.get(npc) or {}).get("zone")
        if z:
            for g in sh.get("goods", []):
                add(g["item"], z)
    for zid, sites in K.DRILL.items():
        for s in sites:
            add(s.get("content_id", ""), zid)
    return {k: v for k, v in out.items() if v}


def step_zones(step, K):
    """The zones a quest step points at: where to kill, who to talk to, where to go or drill."""
    goal = step.get("goal", {}) or {}
    gt = goal.get("type")
    zs = []
    if gt == "kill":
        for mid in goal.get("targets") or ([goal["target"]] if goal.get("target") else []):
            for zid, lst in K.ZONE_MOBS.items():
                if any(x["mob"] == mid for x in lst):
                    zs.append(zone_of(zid))
    elif gt in ("talk_to", "deliver"):
        p = K.PEOPLE.get(goal.get("target"))
        if p and p.get("zone"):
            zs.append(zone_of(p["zone"]))
    elif gt == "enter_zone" and goal.get("target"):
        zs.append(zone_of(goal["target"]))
    elif gt in ("drill", "reach") and goal.get("zone"):
        zs.append(zone_of(goal["zone"]))
    elif gt == "any_of":
        for o in goal.get("options", []):
            zs += step_zones({"goal": o.get("goal", {})}, K)
    hz = (step.get("highlight") or {}).get("zone")
    if not zs and hz:
        zs.append(zone_of(hz))
    hl = (step.get("highlight") or {}).get("npc")
    if not zs and hl in K.PEOPLE and K.PEOPLE[hl].get("zone"):
        zs.append(zone_of(K.PEOPLE[hl]["zone"]))
    return [z for z in dict.fromkeys(zs) if z in ZONES]


def quest_steps(K):
    """{"<quest id>#<n>": [zone ids]} (n from 1)."""
    out = {}
    for q in K.QUESTS:
        for i, st in enumerate(q.get("steps", [])):
            zs = step_zones(st, K)
            if zs:
                out[f'{q["id"]}#{i + 1}'] = zs
    return out


def write(lang, K, MX):
    """<lang>/map-pins.json: names and zones, fetched by worldmap.js only for a ?pin= or ?quest= link."""
    names = {cid: en.name for cid, en in K.REG.items()}
    data = {"pins": pins(K, MX), "steps": quest_steps(K), "names": {}, "start": START, "home": HOME,
            "t": {k: tt(k, lang) for k in ("route_t", "from", "hops_note")}}
    for pid in list(data["pins"]):
        data["names"][pid] = names.get(pid, pid)
    for key in data["steps"]:
        qid = key.split("#")[0]
        data["names"][qid] = names.get(qid, qid)
    with open(os.path.join(ROOT, lang, "map-pins.json"), "w") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return len(data["pins"])


def map_href(up, **kw):
    """../world.html?pin=…#map from a wiki page (up = "../")."""
    q = "&".join(f"{k}={v}" for k, v in kw.items() if v is not None)
    return f"{up}world.html?{q}#map"
