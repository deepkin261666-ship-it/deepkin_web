# Wiki de referencia (estilo Tibia/Medivia, 2026-10-10): una pagina por entidad con ficha (infobox), todo
# enlazado entre si, "lo sueltan", "se encuentra en", tablas ordenables, migas de pan y un indice de busqueda.
# Todo sale de data/ (copiado del juego con build.py --sync) y de las constantes de data/rules/*.gd.
# Salida: en/wiki/*.html y es/wiki/*.html, mas wiki/search.js por idioma.
import glob
import html
import sys
import places as PL
import json
import math
import os
import re

import combat_math as CM
import operators as OP
import gdconst as G
import slugs as S
import texts as TX
import worldmap as WM
from i18n import ATTRS, FACTION as FACTION_TXT, FAMILIES, FAMILY_DESC, ITEM_EN_FALLBACK, ITEM_ES, SLOTS, TRAITS, L
from i18n import MOBS as MOB_TXT
from wiki_i18n import (ABILITY_SHAPE, BILLBOARDS, CATS, FACTION_ES, LURE, MOB_ES, MOB_SHOTS, OWN_SERVICE, POSE, QUEST_ES, ROLES, SERVICE_STALL, SIGN_DISTRICT, W)
from worldmap import floor_label
from wiki_es_p8 import FACTION_ES_P8, ITEM_ES_P8, MOB_ES_P8, QUEST_ES_P8

# Fase 8 (2026-10-23): textos en español del contenido nuevo (src/wiki_es_p8.py).
ITEM_ES.update(ITEM_ES_P8)
MOB_ES.update(MOB_ES_P8)
FACTION_ES.update(FACTION_ES_P8)
QUEST_ES.update(QUEST_ES_P8)


def quest_title(q):
    """English quest titles are title-cased (SALT IN THE WOUND -> Salt In The Wound); Spanish ones sentence-cased."""
    import overlay as OV
    return OV.sentence(q["title"]) if q.get("_tr_title") else q["title"].title()


def role_name(r, lang):
    return ROLES[r][lang] if r in ROLES else (r or "—").title()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUR_LANG = ["en"]  # the language being built (wiki.build sets it): lk() names sub-floors in it
GAPS = []  # huecos de datos encontrados al generar (se informan al final del build)


def gap(msg):
    if msg not in GAPS:
        GAPS.append(msg)


def jload(rel):
    path = os.path.join(ROOT, "data", rel)
    return json.load(open(path)) if os.path.exists(path) else None


# --- Datos ----------------------------------------------------------------------------------------------------
def _load_dir(rel):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", rel, "*.json"))):
        out.append(json.load(open(f)))
    return out


ALL_ITEMS = {d["id"]: d for d in _load_dir("items")}
ITEMS = {k: v for k, v in ALL_ITEMS.items() if not v.get("retired")}
MOBS = {d["id"]: d for d in _load_dir("npcs")}
MATS = {d["id"]: d for d in _load_dir("materials")}
DISCS = {d["id"]: d for d in _load_dir("discoveries")}
VEHICLES = _load_dir("vehicles")
FACTIONS = {f["id"]: f for f in (jload("factions/factions.json") or {"factions": []})["factions"]}
LOOK = jload("appearance/appearance.json") or {"accents": [], "headgear": []}  # 0.10.0: the operator look (accent, headgear)
WORLD = jload("world/world_map.json") or {"zones": [], "connections": []}
ZONES = {z["id"]: z for z in WORLD["zones"]}
REGIONS = {r["id"]: r for r in WORLD.get("regions", [])}
REGION = jload("starting_region.json") or {"floors": [], "transitions": [], "entities": [], "spawn_groups": [], "discoveries": []}
FLOORS = {f["zone_id"]: f for f in REGION["floors"]}
HUBS = jload("world/respawn_hubs.json") or {"hubs": []}
BANNERS = (jload("world/zone_banners.json") or {}).get("zones", {})
CONST = jload("rules/constants.json") or {}
QUESTS = _load_dir("quests")
# Geologia (2026-12-25): lo que parte un banco de ensayo, las tablas de especimenes y el catalogo (data/geology/geology.json).
GEO = jload("geology/geology.json") or {"rocks": {}, "tables": {}, "specimens": []}
SPECIMEN_TIER = {sp["item"]: sp.get("tier", "common") for sp in GEO.get("specimens", [])}
BENCHES = [dict(b, zone_id=f["zone_id"]) for f in REGION["floors"] for b in f.get("benches", [])]
SPEAKERS = {}
for _f in sorted(glob.glob(os.path.join(ROOT, "data", "dialog", "*.json"))):
    SPEAKERS.update(json.load(open(_f)).get("speakers", {}))
SETS = {}
for _zid, _fl in FLOORS.items():
    if _fl.get("set"):
        SETS[_zid] = jload("world/sets/" + os.path.basename(_fl["set"]))

ICON_DIR = os.path.join(ROOT, "assets", "img", "icons")
# Retratos de criaturas renderizados del juego (2026-10-10): assets/img/mobs/<npc id>.webp, 320 px; mandan sobre el icono.
MOB_ART_DIR = os.path.join(ROOT, "assets", "img", "mobs")


def mob_art(content_id):
    """Ruta relativa a assets/img/ del retrato de una criatura, o None."""
    return f"mobs/{content_id}.webp" if os.path.exists(os.path.join(MOB_ART_DIR, content_id + ".webp")) else None


def has_icon(content_id):
    return os.path.exists(os.path.join(ICON_DIR, content_id + ".png"))


# Motos renderizadas del juego (2026-12-27): assets/img/vehicles/<vehicle id>.webp (320 px) y <id>_160.webp (tablas).
VEHICLE_ART_DIR = os.path.join(ROOT, "assets", "img", "vehicles")


def vehicle_art(content_id, small=False):
    """Ruta relativa a assets/img/ del render de una moto (small: la variante de 160 px), o None."""
    name = content_id + ("_160" if small else "") + ".webp"
    return f"vehicles/{name}" if os.path.exists(os.path.join(VEHICLE_ART_DIR, name)) else None


# Modelos 3D de items (2026-10-13): GLB chicos (<= 1 MB) exportados desde el juego con tools/export_web_models.gd a
# assets/models/<id>.glb. La ficha los muestra con <model-viewer> (carga diferida; el icono es el poster y el
# respaldo si el script no carga). Version fijada del componente.
MODEL_DIR = os.path.join(ROOT, "assets", "models")
MODEL_VIEWER_SRC = "https://unpkg.com/@google/model-viewer@3.5.0/dist/model-viewer.min.js"


def has_model(content_id):
    return os.path.exists(os.path.join(MODEL_DIR, content_id + ".glb"))


def model_viewer(cid, name):
    """3D item model, lazy (0.17.0): the icon is the picture until the model is wanted. site.js loads <model-viewer> (the
    pinned script, only then) when the panel comes into view on a desktop, or when the reader taps "3D" on a phone (the
    model opens in a sheet there). No JS: the icon stays."""
    lang = CUR_LANG[0]
    label = "Rotate in 3D" if lang == "en" else "Girar en 3D"
    poster = f"../../assets/img/icons/{cid}.png" if has_icon(cid) else ""
    return (f'<div class="wk-3d" data-glb="../../assets/models/{e(cid)}.glb" data-poster="{poster}" data-alt="{e(name)}"'
            f' data-src="{MODEL_VIEWER_SRC}">{img(cid, "wk-icon")}'
            f'<button type="button" class="wk-3d-btn" aria-label="{e(label)}: {e(name)}"><span>3D</span></button></div>')


def item_cat(item_id):
    p = item_id.split(".")
    return p[1] if len(p) == 3 else "salvage"


# --- Personas: lugar y nombre --------------------------------------------------------------------------------
def split_name(raw):
    """"HESK  ·  ROCK DRILLER" -> ("Hesk", "Rock Driller")."""
    parts = [p.strip() for p in raw.split("·")]

    def tc(s):
        # Siglas que el juego escribe en mayusculas (VDI, 2026-10-27): "VDI FIELD UNIT" -> "VDI Field Unit".
        return " ".join(w if w in ("&", "VDI") else (w[:1] + w[1:].lower()) for w in s.split()).replace("Ms.", "Ms.")
    name = tc(parts[0]) if parts else raw
    name = re.sub(r"-([a-z])", lambda m: "-" + m.group(1).upper(), name)
    role = tc(parts[1]) if len(parts) > 1 else ""
    return name, role


# Servicios de distrito que ya funcionan en el juego (2026-10-27): comercio en cada puesto (SELL ALL incluido), el tablero
# de contratos de Lister, el banco y el deposito de The Exchange. El resto (reparacion, caravanas, cuartos...) sigue planeado.
LIVE_SERVICES = {"service.vendor_consumables": "trading.html", "service.salvage_buyer": "trading.html",
                 "service.contract_board": "contracts.html", "service.currency_exchange": "currency.html#bank",
                 "service.depot": "computers.html"}


def service_tag(s, lang):
    label = WM.SERVICES[s][lang] if s in WM.SERVICES else s
    if s in LIVE_SERVICES:
        return f'<a href="{LIVE_SERVICES[s]}">{e(label)}</a> <span class="tag tag-live">{e(t("works", lang))}</span>'
    return f'{e(label)} <span class="tag tag-soon">{e(t("soon", lang))}</span>'


def zone_signs(zone_id):
    """Carteles de la zona en coordenadas locales: (x, z, texto, subtitulo)."""
    out = []
    fl = FLOORS.get(zone_id, {})
    for s in fl.get("signs", []):
        p = s["position"]
        lines = s["text"].split("\n")
        out.append((p[0], p[2], lines[0], " ".join(lines[1:])))
    st = SETS.get(zone_id) or {}
    for s in st.get("signs", []):
        p = s["p"]
        out.append((p[0], p[2], s["text"].split("\n")[0], s.get("sub", "")))
    return out


PEOPLE = {}  # id -> {id, name, role, zone, pos, look, pose, lines, dialog} (look: 0.10.0 accent + headgear)
for _zid, _fl in FLOORS.items():
    for _w in _fl.get("workers", []):
        PEOPLE[_w["id"]] = {"id": _w["id"], "zone": _zid, "pos": _w["position"], "look": _w.get("look"), "pose": _w.get("pose"), "kind": "worker"}
    for _n in _fl.get("npcs", []):
        PEOPLE[_n["id"]] = {"id": _n["id"], "zone": _zid, "pos": _n["position"], "look": _n.get("look"), "pose": _n.get("pose"),
                            "kind": "npc", "raw_name": _n.get("name", ""), "dialog": _n.get("dialog")}
for _sid, _sp in SPEAKERS.items():
    p = PEOPLE.setdefault(_sid, {"id": _sid, "zone": None, "pos": None, "look": None, "pose": None, "kind": "speaker"})
    p["raw_name"] = _sp.get("name", p.get("raw_name", ""))
    p["lines"] = _sp.get("lines", [])
    p["own_services"] = _sp.get("services", [])
# Silent figures (0.17.0: the Verdant Reach sealers at the Iris and the hall doors): workers the game places with no lines
# and no dialog. They are scenery, not people you talk to, so they get no page.
for _pid in [k for k, v in PEOPLE.items() if v["kind"] == "worker" and not v.get("lines") and not v.get("dialog")]:
    del PEOPLE[_pid]
for _pid, _p in PEOPLE.items():
    _p["name"], _p["role"] = split_name(_p.get("raw_name") or _pid.split(".")[-1].replace("_", " ").upper())
    if not _p.get("lines") and not _p.get("dialog"):
        gap(f"Person {_pid} is placed in {_p['zone']} but has no dialog lines (data/dialog/*.json).")
    if not _p.get("zone"):
        gap(f"Person {_pid} has dialog lines but no placement in data/starting_region.json.")


def person_place(p):
    """Cartel mas cercano (y distrito de Dustline si aplica)."""
    if not p.get("pos") or not p.get("zone"):
        return None, None, None
    x, z = p["pos"]
    best = None
    for sx, sz, text, sub in zone_signs(p["zone"]):
        # Carteles publicitarios no ubican a nadie (2026-10-10): el de The Exchange junto a la puerta mandaba a Rask
        # (Caravan Yard) al distrito del Exchange.
        if (text, sub) in BILLBOARDS:
            continue
        d = math.hypot(sx - x, sz - z)
        if best is None or d < best[0]:
            best = (d, text, sub)
    if not best:
        return None, None, None
    d, text, sub = best
    district = SIGN_DISTRICT.get(text) if p["zone"] == WORLD.get("dustline", {}).get("zone") else None
    return (text if d <= 14 else None), (sub if d <= 14 else None), district


# --- Registro de entidades y enlazado automatico --------------------------------------------------------------
class Ent:
    def __init__(self, kind, cid, name, url, sort=None):
        self.kind, self.id, self.name, self.url, self.sort = kind, cid, name, url, sort
        self.name_en = name  # never swapped: the English subtitle and search alias on Spanish pages


REG = {}


def reg(kind, cid, name, url):
    if cid in REG:
        return REG[cid]
    REG[cid] = Ent(kind, cid, name, url)
    return REG[cid]


for _i in ITEMS.values():
    reg("item", _i["id"], _i["display_name"], S.item(_i["id"]))
for _m in MOBS.values():
    reg("mob", _m["id"], _m["display_name"], S.mob(_m["id"]))
for _p in PEOPLE.values():
    reg("npc", _p["id"], _p["name"], S.person(_p["id"]))
for _z in WORLD["zones"]:
    reg("zone", _z["id"], _z["name"], S.zone(_z["id"]))
for _f in FACTIONS.values():
    reg("faction", _f["id"], _f["name"], S.faction(_f["id"]))
for _m in MATS.values():
    reg("material", _m["id"], _m["display_name"], S.material(_m["id"]))
for _q in QUESTS:
    reg("quest", _q["id"], quest_title(_q), S.quest(_q["id"]))
for _v in VEHICLES:  # 2026-12-26: a page per bike
    reg("vehicle", _v["id"], _v["display_name"], S.vehicle(_v["id"]))
_urls = [e.url for e in REG.values()]
assert len(_urls) == len(set(_urls)), "duplicate wiki slugs"

MECH = {  # paginas de mecanicas: slug -> clave de titulo
    "experience": "m_experience", "death": "m_death", "skills": "m_skills", "operators": "m_operators",
    "vehicles": "m_vehicles", "currency": "m_currency", "fuel": "m_fuel", "computers": "m_computers",
}

# Estaciones de servicio y presentacion de pasajes (2026-10-11): datos de starting_region.json.
FUEL_STATIONS = [dict(st, zone_id=zid) for zid, fl in FLOORS.items() for st in fl.get("fuel_stations", [])]


def station_prices(st, lang):
    """Lo que vende una estacion (0.11.0): combustible y bidon, y/o carga electrica y power pack (un poste de carga no vende nafta)."""
    bits = []
    if "price_per_litre" in st:
        bits += [f'${n(st["price_per_litre"], lang)}/L', f'{e(t("can_price", lang))} ${n(st["can_price"], lang)}']
    ch = st.get("charge") or {}
    if ch:
        bits.append(f'${n(ch["price_per_kwh"], lang)}/kWh')
        if ch.get("pack_price"):
            bits.append(f'{e(t("pack_price", lang))} ${n(ch["pack_price"], lang)}')
    return " · ".join(bits)
TRANSITIONS = {x["entity_id"]: x for x in REGION.get("transitions", [])}


def rides_through(tr):
    """Misma regla que VehicleRules.passage_allows_vehicles: el flag explicito gana; tunnel/lift/gate y cruces sin
    presentacion si; stairs/ladder/rope no."""
    if tr is None:
        return True
    if "vehicles" in tr:
        return bool(tr["vehicles"])
    # Puertas (casas, 2026-10-23): fuera de la lista de pasajes para vehiculos, igual que en el juego.
    pr = tr.get("presentation") or ""
    return pr == "" or pr in ("tunnel", "lift", "gate", "elevator")


def _aliases():
    """(texto, url) para el enlazado automatico. Los nombres quedan como en el juego en ambos idiomas."""
    out = []
    for e in REG.values():
        if e.kind == "vehicle":
            continue  # "Motorcycle", "Scrapper", "Turbine" are common words in other texts: no auto-links
        if e.kind == "npc":
            out.append((e.name, e.url))
            first = e.name.split()
            if len(first) > 1 and first[0] in ("Old", "Doc", "Auntie", "Ms."):
                out.append((" ".join(first[1:]), e.url))
            continue
        out.append((e.name, e.url))
        if e.kind == "mob":
            out.append((e.name + "s", e.url))
        if e.kind == "zone" and e.name.startswith("The ") and ZONES[e.id]["status"] == "playable":
            out.append((e.name[4:], e.url))
        if e.kind == "faction" and e.name.startswith("The "):
            out.append((e.name[4:], e.url))
    out += [("C-3", S.zone("zone.c3_site")), ("Castoff", S.faction("faction.castoffs")),
            ("Limonite", S.item("item.ore.limonite")), ("Hematite", S.item("item.ore.hematite")),
            ("Magnetite", S.item("item.ore.magnetite")), ("Lumenita", S.item("item.mineral.lumenita"))]
    city = WORLD.get("dustline")
    if city:
        for d in city["districts"]:
            url = S.zone(city["zone"]) + "#" + S.district_anchor(d["id"])
            out.append((d["name"]["en"], url))
            if d["name"]["en"].startswith("The "):
                out.append((d["name"]["en"][4:], url))
    seen, uniq = set(), []
    for a, u in sorted(out, key=lambda x: -len(x[0])):
        if a and a not in seen and len(a) > 2:
            seen.add(a)
            uniq.append((a, u))
    return uniq


ALIASES = _aliases()
_ALIAS_URL = dict(ALIASES)
_ALIAS_RE = re.compile(r"(?<![\w\-])(" + "|".join(re.escape(a) for a, _ in ALIASES) + r")(?![\w\-])")
_ALIAS_EN = (_ALIAS_URL, _ALIAS_RE)


def use_aliases(lang):
    """Auto-links in lang: the Spanish pass also links the game's Spanish names (2026-12-30), longest first."""
    global _ALIAS_URL, _ALIAS_RE
    if lang != "es":
        _ALIAS_URL, _ALIAS_RE = _ALIAS_EN
        return
    pairs = dict(ALIASES)
    for en in REG.values():
        if en.kind in ("vehicle",) or en.name == en.name_en or len(en.name) < 4:
            continue
        pairs.setdefault(en.name, en.url)
        if en.kind == "mob":
            pairs.setdefault(en.name + "s", en.url)
    keys = sorted(pairs, key=lambda a: -len(a))
    _ALIAS_URL = pairs
    _ALIAS_RE = re.compile(r"(?<![\w\-])(" + "|".join(re.escape(a) for a in keys) + r")(?![\w\-])")


def rel(url, here="wiki/"):
    """URL relativa a la carpeta de idioma -> relativa a la pagina actual (todas las del wiki viven en wiki/)."""
    if here == "wiki/":
        return url[5:] if url.startswith("wiki/") else "../" + url
    return url


class Linker:
    """Enlaza la primera mencion de cada entidad por pagina (como un wiki); nunca a la pagina actual."""

    def __init__(self, self_url):
        self.self_url = self_url
        self.done = set()

    def __call__(self, text):
        out, last = [], 0
        for m in _ALIAS_RE.finditer(text):
            url = _ALIAS_URL[m.group(1)]
            if url.split("#")[0] == self.self_url or url in self.done:
                continue
            out.append(html.escape(text[last:m.start()]))
            out.append(f'<a href="{rel(url)}">{html.escape(m.group(1))}</a>')
            self.done.add(url)
            last = m.end()
        out.append(html.escape(text[last:]))
        return "".join(out)


def mentions(text):
    return {_ALIAS_URL[m.group(1)].split("#")[0] for m in _ALIAS_RE.finditer(text)}


MENTIONED_BY = {}  # url -> [person ids] (dialogos que nombran la entidad)
for _p in PEOPLE.values():
    texts = list(_p.get("lines", []))
    for node in ((_p.get("dialog") or {}).get("nodes") or {}).values():
        texts.append(node.get("text", ""))
    for _t in texts:
        for _u in mentions(_t):
            if S.person(_p["id"]) != _u:
                MENTIONED_BY.setdefault(_u, [])
                if _p["id"] not in MENTIONED_BY[_u]:
                    MENTIONED_BY[_u].append(_p["id"])


# --- Indices derivados: donde aparece cada cosa ------------------------------------------------------------------
def _derive():
    found = {}    # item id -> list of (kind, data)
    dropped = {}  # item id -> list of (mob id, chance, qmin, qmax)
    zone_mobs = {}  # zone id -> list of dict(mob, count, respawn, safe, group)
    scrap = CONST.get("SCRAP_COMPONENT_ID", "item.scrap_component")
    coin = CONST.get("COIN_ITEM_ID", "item.currency.metal_coin")
    for m in MOBS.values():
        dropped.setdefault(scrap, []).append((m["id"], 1.0, 1, 1))
        if m.get("coins") and m["coins"][1] > 0:
            dropped.setdefault(coin, []).append((m["id"], 1.0, m["coins"][0], m["coins"][1]))
        for entry in m.get("loot", []):
            q = entry.get("quantity", [1, 1])
            dropped.setdefault(entry["item"], []).append((m["id"], float(entry.get("chance", 1.0)), q[0], q[1]))
            if entry["item"] not in ITEMS:
                gap(f"{m['id']} loot references unknown item {entry['item']}.")
    for g in REGION.get("spawn_groups", []):
        for mem in g["members"]:
            zone_mobs.setdefault(g["zone_id"], []).append({"mob": mem["content_id"], "count": mem["count"], "respawn": g.get("respawn_seconds"),
                                                           "safe": g.get("safe_radius"), "group": g["id"]})
        if g.get("rare"):  # jefe ocasional (2026-11-04): toma un lugar del grupo al reaparecer; no suma al total del mapa
            zone_mobs.setdefault(g["zone_id"], []).append({"mob": g["rare"]["content_id"], "count": 1, "respawn": None, "safe": g.get("safe_radius"), "group": g["id"],
                                                           "rare": g["rare"]})
    static = {}
    for en in REGION.get("entities", []):
        if en["entity_type"] == 2:
            static[(en["zone_id"], en["content_id"])] = static.get((en["zone_id"], en["content_id"]), 0) + 1
        elif en["entity_type"] == 4:
            if en["content_id"].startswith("item.container."):
                found.setdefault(en["content_id"], []).append(("placed", en["zone_id"], en.get("quantity", 1), None))
            else:
                found.setdefault(en["content_id"], []).append(("ground", en["zone_id"], en.get("quantity", 1), None))
    for (zid, mid), n in static.items():
        zone_mobs.setdefault(zid, []).append({"mob": mid, "count": n, "respawn": None, "safe": None, "group": None})
    drill = {}  # zone -> list of sites
    for zid, fl in FLOORS.items():
        for s in fl.get("drill_sites", []):
            drill.setdefault(zid, []).append(s)
            y = s.get("yield")
            if y:
                found.setdefault(y["item_id"], []).append(("drill", zid, y.get("quantity", 1), s["content_id"]))
    for c in ITEMS.values():
        for entry in c.get("crate_loot", []):
            if isinstance(entry, dict) and entry.get("one_of"):
                # 0.10.0: {"one_of": [...], "chance": p} gives one random item of the list (the Warlord's chip).
                for iid in entry["one_of"]:
                    found.setdefault(iid, []).append(("crate", c["id"], 1, ("one_of", float(entry.get("chance", 1.0)), len(entry["one_of"]))))
                continue
            iid = entry["item"] if isinstance(entry, dict) else entry
            qty = entry.get("quantity", 1) if isinstance(entry, dict) else 1
            found.setdefault(iid, []).append(("crate", c["id"], qty, None))
    # VDI excavation reward caches (2026-11-03): each loot entry rolls only on floors of its tier band. A "one_of" entry
    # (0.10.0, the power chips) gives one random item of its list; extra gets a third value, "one_of".
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "excavation", "templates", "*.json"))):
        tpl = json.load(open(f))
        for entry in (tpl.get("rewards") or {}).get("loot", []):
            tiers = (int(entry.get("min_tier", 1)), entry.get("max_tier"))
            for iid in entry.get("one_of") or [entry["item"]]:
                found.setdefault(iid, []).append(("cache", tpl.get("id", ""), float(entry.get("chance", 1.0)),
                                                  tiers + (("one_of", len(entry["one_of"])) if entry.get("one_of") else ())))
    # Geologia (2026-12-25): geodas al perforar (por material), lo que sale de un banco de ensayo y premios de misiones.
    for m in MATS.values():
        g = m.get("geode")
        if g:
            found.setdefault(g["item"], []).append(("drill_geode", m["id"], float(g.get("chance", 0)), None))
    for rock, r in GEO.get("rocks", {}).items():
        if r.get("output"):
            found.setdefault(r["output"], []).append(("bench", rock, None, None))
        if r.get("geode"):
            found.setdefault(r["geode"], []).append(("split_geode", rock, float(r.get("geode_chance", 0)), None))
        if r.get("table"):
            tab = GEO.get("tables", {}).get(r["table"], {})
            for tier, ids in tab.get("specimens", {}).items():
                for sid in ids:
                    found.setdefault(sid, []).append(("geode", rock, None, tier))
    for q in QUESTS:
        for ri in q.get("reward_items", []):
            found.setdefault(ri["item"], []).append(("reward", q["id"], ri.get("quantity", 1), None))
    return found, dropped, zone_mobs, drill


FOUND, DROPPED, ZONE_MOBS, DRILL = _derive()


def cache_tiers(extra, lang):
    """Tier band of a cache entry: '3–4', or '8+' when it has no upper tier."""
    lo, hi = extra[0], extra[1]
    return f"{n(lo, lang)}–{n(hi, lang)}" if hi else f"{n(lo, lang)}+"


# --- Helpers HTML -------------------------------------------------------------------------------------------------
def e(s):
    return html.escape(str(s), quote=True)


def t(key, lang, **kw):
    v = W[key][lang] if isinstance(W[key], dict) else W[key]
    return v.format(**kw) if kw else v


def n(v, lang, d=None):
    if d is not None:
        s = f"{v:,.{d}f}"
    elif isinstance(v, float) and not v.is_integer():
        s = f"{v:,g}" if abs(v) < 1e6 else f"{v:,.0f}"
    else:
        s = f"{int(v):,}"
    if lang == "es":
        s = s.replace(",", " ").replace(".", ",")
    return s


def pct(v, lang, d=0):
    return n(v * 100, lang, d) + "%"


SUB_FLOORS = WM.sub_floors(WORLD)  # C-3's benches and Rig, the Salt Pit's terraces and floor: each counts as its map


def sub_floor_name(cid, lang="en"):
    """'Excavation C-3 · The Rig' from the floor's banner (2026-12-30: the Pelter's spawn table showed a raw id)."""
    title = (BANNERS.get(cid) or {}).get("title", "")
    if not title:
        return ZONES.get(SUB_FLOORS.get(cid), {}).get("name", cid)
    import overlay as OV
    title = OV.tr(title, lang)
    return " · ".join(" ".join(w if any(c.isdigit() for c in w) or w in ("VDI",) else w.capitalize() for w in part.split())
                      for part in title.split("·")).replace("  ", " ").strip()


def lk(cid, lang=None, label=None, here="wiki/"):
    en = REG.get(cid)
    if not en and cid in SUB_FLOORS and SUB_FLOORS[cid] in REG:
        return f'<a href="{rel(REG[SUB_FLOORS[cid]].url, here)}">{e(label or sub_floor_name(cid, lang or CUR_LANG[0]))}</a>'
    if not en:
        # Objeto retirado que un comerciante todavia compra (Rask, 2026-10-27): su nombre, sin enlace ni id crudo.
        return e(label or ALL_ITEMS.get(cid, {}).get("display_name") or cid)
    return f'<a href="{rel(en.url, here)}">{e(label or en.name)}</a>'


def img(cid, cls="wk-icon", size=160):
    art = mob_art(cid) or vehicle_art(cid, size <= 160)
    if art:
        return f'<img class="{cls}" src="../../assets/img/{art}" alt="" width="{size}" height="{size}" loading="lazy">'
    if has_icon(cid):
        return f'<img class="{cls}" src="../../assets/img/icons/{cid}.png" alt="" width="{size}" height="{size}" loading="lazy">'
    en = REG.get(cid)
    letter = (en.name if en else cid.split(".")[-1])[:1].upper()
    return f'<span class="{cls} wk-ph" aria-hidden="true">{e(letter)}</span>'


def tag_status(planned, lang):
    return f'<span class="tag tag-soon">{e(t("soon", lang))}</span>' if planned else ""


def crumbs(lang, trail):
    parts = [f'<a href="../index.html">{e(t("home", lang))}</a>', f'<a href="index.html">Wiki</a>']
    for label, url in trail:
        parts.append(f'<a href="{url}">{e(label)}</a>' if url else f'<span aria-current="page">{e(label)}</span>')
    return '<nav class="crumbs" aria-label="breadcrumb">' + '<span aria-hidden="true">›</span>'.join(parts) + "</nav>"


def infobox(title, art, rows, extra="", lang=None):
    """Ficha lateral. Con lang y sin arte (paginas con cabecera de datos, 2026-12-26) es un <details> abierto "Todos los datos":
    site.js lo cierra en el celular; sin JS queda abierto."""
    rows = [(k, v) for k, v in rows if v not in (None, "")]
    body = "".join(f'<div><dt>{e(k)}</dt><dd>{v}</dd></div>' for k, v in rows)
    if lang and not art:
        return (f'<aside class="infobox ib-lite" id="details"><details class="ib-det" open><summary class="ib-title">{e(t("details", lang))}'
                f' <small>{len(rows)}</small></summary><dl>{body}</dl></details>{extra}</aside>')
    return f'<aside class="infobox"><div class="ib-art">{art}</div><p class="ib-title">{e(title)}</p><dl>{body}</dl>{extra}</aside>'


def hero(art, chips, figs):
    """Cabecera de datos (2026-12-26): el arte en un panel iluminado, chips de rango/tipo y tres cifras grandes."""
    ch = "".join(f'<span class="wh-chip{" " + c if c else ""}">{h}</span>' for h, c in chips if h)
    fg = "".join(f'<div><dt>{e(lb)}</dt><dd>{v}{f"<small>{sub}</small>" if sub else ""}</dd></div>' for lb, v, sub in figs[:3])
    return {"art": art, "chips": ch, "figs": fg}


def sec(anchor, title, inner):
    return f'<section class="wk-sec" id="{anchor}"><h2>{e(title)}</h2>{inner}</section>' if inner else ""


def table(head, rows, sortable=True, cls="", keys=()):
    """keys: column indexes the phone card shows before "+ more" (site.js; default: the first three after the name)."""
    th = "".join(f'<th{" data-sort=" + chr(34) + k + chr(34) if sortable and k else ""}{" data-key" if i in keys else ""}>{e(h)}</th>' for i, (h, k) in enumerate(head))
    tb = "".join("<tr>" + "".join(f"<td{' class=n' if (head[i][1] == 'num') else ''}>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="tablewrap"><table class="data{" sortable" if sortable else ""} {cls}"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'


def ul(items, cls="wk-list"):
    items = [i for i in items if i]
    return f'<ul class="{cls}">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>" if items else ""


def seealso(lang, links):
    links = [x for x in links if x]
    return sec("see-also", t("see_also", lang), '<p class="wk-see">' + " · ".join(links) + "</p>") if links else ""


def article(lang, trail, kicker, title, lead, box, body, toc=None, head=None):
    toc_html = ""
    if toc:
        toc_html = '<nav class="wk-toc" aria-label="' + e(t("contents", lang)) + '">' + "".join(f'<a href="#{a}">{e(l)}</a>' for a, l in toc) + "</nav>"
    lead_html = (lead if lead.startswith(("<ul", "<a")) else f'<p class="lead">{lead}</p>') if lead else ""
    if head:
        # Pagina con cabecera de datos (2026-12-26): arte, chips y cifras arriba; el indice es una fila de pestañas pegajosa.
        figs = f'<dl class="wh-figs">{head["figs"]}</dl>' if head["figs"] else ""
        chips = f'<p class="wh-chips">{head["chips"]}</p>' if head["chips"] else ""
        return f"""<div class="wrap wk wk-stat">
{crumbs(lang, trail)}
<header class="wk-head wk-hero"><div class="wh-art">{head["art"]}</div><div class="wh-main"><p class="kicker">{kicker}</p><h1>{e(title)}</h1>{en_sub(title, lang)}{lead_html}{chips}{figs}</div></header>
{toc_html}
<div class="wk-grid{' no-box' if not box else ''}">{box}<div class="wk-body">{body}</div></div>
</div>"""
    return f"""<div class="wrap wk">
{crumbs(lang, trail)}
<header class="wk-head"><p class="kicker">{kicker}</p><h1>{e(title)}</h1>{en_sub(title, lang)}{lead_html}</header>
<div class="wk-grid{' no-box' if not box else ''}">{box}<div class="wk-body">{toc_html}{body}</div></div>
</div>"""


def en_sub(title, lang):
    """On a Spanish page, the game's English name in small under the title (players of both versions find it)."""
    if lang != "es":
        return ""
    for en in REG.values():
        if en.name == title and en.name_en != title:
            return f'<p class="wk-en" lang="en">{e(en.name_en)}</p>'
    return ""


def secs_toc(body):
    return [(m.group(1), html.unescape(m.group(2))) for m in re.finditer(r'<section class="wk-sec" id="([^"]+)"><h2>([^<]+)</h2>', body)]


def map_link(lang, zone_id=None, district=None):
    q = f"zone={zone_id}" if zone_id else f"district={district}"
    return f'<a class="btn wk-map" href="../world.html?{q}#map">{e(t("open_map", lang))}</a>'


def secs(v, lang):
    return n(v, lang) + " s"


def rng(a, b, lang, unit=""):
    return (n(a, lang) if a == b else f"{n(a, lang)}–{n(b, lang)}") + unit


def chip_chip(cid, lang):
    """A power chip as a colour chip linking to its section of the Operators page (0.10.0)."""
    ch = OP.CHIPS.get(cid)
    if not ch:
        return ""
    return f'<a class="chip" href="../operators.html#{ch["key"]}"><i style="background:#{ch["color"]}"></i>{e(OP.POWER_NAMES.get(ch["power"], cid))}</a>'


def item_desc(it, lang):
    if lang == "es":
        if it.get("_tr_description"):
            return it["description"]  # the game's own Spanish (overlay)
        return ITEM_ES.get(it["id"]) or it.get("description") or ITEM_EN_FALLBACK.get(it["id"], "")
    return it.get("description") or ITEM_EN_FALLBACK.get(it["id"], "")


def respawn_text(x, lang):
    """Columna de reaparicion: rango de un grupo, ubicacion fija o jefe ocasional (chance y espera del `rare` del dato)."""
    r = x.get("rare")
    if r:
        lo, hi = r["cooldown_seconds"]
        return e(t("rare_spawn", lang, pct=pct(r["chance"], lang), a=n(lo // 60, lang), b=n(hi // 60, lang)))
    return rng(x["respawn"][0], x["respawn"][1], lang, " s") if x["respawn"] else e(t("fixed_spawn", lang))


def mob_text(m, key, lang):
    """lore/habitat/rules: ingles desde los datos; español desde la traduccion del sitio."""
    if lang == "en":
        v = m.get(key)
        if v:
            # The data sometimes points at the game's docs ("(Fresh Boots, docs/QUESTS.md)"): players get the quest name only.
            return re.sub(r",\s*docs/[\w./-]+\)", ")", v) if isinstance(v, str) else v
        old = MOB_TXT.get(m["id"], {}).get(key)
        return old["en"] if old else ([] if key == "rules" else "")
    if m.get("_tr_" + key):
        v = m[key]  # the game's own Spanish (overlay)
        return re.sub(r",\s*docs/[\w./-]+\)", ")", v) if isinstance(v, str) else v
    v = MOB_ES.get(m["id"], {}).get(key)
    if v:
        return v
    old = MOB_TXT.get(m["id"], {}).get(key)
    return old["es"] if old else ([] if key == "rules" else "")


# --- Calculos de juego -----------------------------------------------------------------------------------------
def base_damage(w):
    return w.get("properties", {}).get("base_damage", 0)


def op_damage(w):
    """Golpe base sin rasgo, con la municion propia (formulas del servidor: src/combat_math.py, 2026-10-24)."""
    return CM.hit(CM.OPERATOR, w, ITEMS)


def weapon_chip_section(it, lang):
    """Hit and DPS at skill 1 and level 1 with its own ammunition: no chip, the Long Shot chip's Trailblazer on the same
    target, and the hit of the two damage powers (Long Shot fires only with a ranged weapon). 0.10.0: no classes."""
    r = CM.row(CM.OPERATOR, it, ITEMS)
    rt = CM.row(CM.OPERATOR, it, ITEMS, trailblazer=True)
    sus = CM.trait_percent(it, "sustained") if it.get("weapon_family") != "skill.blades" else CM.AMBUSH
    rows = [[e(t("no_chip_row", lang)), f'{r["opening"]} / {r["sustained"]}', n(r["dps"], lang, 1)],
            [chip_chip("item.chip.long_shot", lang) + " " + e(t("tb_row", lang)), f'{rt["opening"]} / {rt["sustained"]}', n(rt["dps"], lang, 1)]]
    for cid in ("item.chip.long_shot", "item.chip.overload"):
        pw = OP.CHIPS[cid]["power"]
        if pw == "ability.long_shot" and it.get("weapon_type") != "ranged":
            continue
        mult = OP.POWER_MULT[pw]
        h = CM.hit(CM.OPERATOR, it, ITEMS, sus + (CM.TRAILBLAZER if pw == "ability.long_shot" else 0.0), mult=mult)
        rows.append([chip_chip(cid, lang) + " " + e(t("power_row", lang, m=n(mult, lang))), str(h), "—"])
    return sec("damage-chips", t("dmg_chips", lang),
               f'<p>{e(t("dmg_chips_lead", lang))} <a href="../items.html#calculator">{e(t("calc", lang))}</a>.</p>'
               + table([(t("chip_col", lang), "text"), (t("hit_os", lang), "num"), (t("dps", lang), "num")], rows, sortable=False))


def chip_item_section(it, lang):
    """A power chip's page (0.10.0): its power on C, its passive, its key skills and the rules of MOD I."""
    ch = OP.CHIPS.get(it["id"])
    if not ch:
        return ""
    sp, b = it.get("chip", {}), OP.body()
    pw = ch["power"]
    mult = OP.POWER_MULT.get(pw)
    rows = [[f'<b>C · {e(OP.POWER_NAMES.get(pw, pw))}</b>', e(ch["power_desc"][lang]),
             e(t("chip_power_meta", lang, cd=n(OP.power_cooldown(pw), lang), en=n(OP.power_cost(pw), lang))) + (f" · ×{n(mult, lang)}" if mult else "")],
            [f'<b>{e(OP.passive_name(sp.get("passive", "")))}</b>', e(ch["passive_desc"][lang]), e(t("chip_always", lang))],
            [f'<b>{e(t("chip_keys", lang))}</b>', ", ".join(f'<a href="skills.html#{S.skill_anchor(f)}">{e(FAMILIES.get(f, {}).get(lang, f))}</a>' for f in sp.get("key_skills", [])),
             e(t("chip_eff", lang, p=n(round(b["max_eff"] * 100), lang), s=n(b["eff_skill"], lang)))]]
    rules = [t("chip_r_slot", lang), t("chip_r_swap", lang, s=n(b["lock"], lang)), t("chip_r_boot", lang, s=n(b["boot"], lang)), t("chip_r_death", lang)]
    return sec("chip", t("chip_sec", lang),
               table([(t("name", lang), "text"), (t("description", lang), "text"), ("", "text")], rows, sortable=False, cls="wrap-cells")
               + ul([e(x) for x in rules]) + f'<p><a href="../operators.html#{ch["key"]}">{e(t("chip_more", lang))}</a></p>')


def stack_of(it):
    return it.get("properties", {}).get("stack_size", 1)


# =================================================================================================================
# Paginas de objetos
# =================================================================================================================
def item_page(it, lang):
    iid = it["id"]
    url = S.item(iid)
    L_ = Linker(url)
    p = it.get("properties", {})
    cat = item_cat(iid)
    slot = it.get("equipment_slot")
    rows = [(t("category", lang), f'<a href="items.html#cat-{cat}">{e(CATS[cat][lang])}</a>')]
    if slot:
        rows.append((t("slot", lang), e(SLOTS.get(slot, {}).get(lang, slot))))
    status = t("soon", lang) if it.get("planned") else (t("prototype", lang) if "provisional_rivet" in iid else t("in_game", lang))
    rows.append((t("status", lang), e(status)))
    if it.get("weapon_type"):
        w_t = t("melee", lang) if it["weapon_type"] == "melee" else t("ranged", lang)
        rows.append((t("type", lang), e(w_t)))
    fam = it.get("weapon_family")
    if fam:
        rows.append((t("skill", lang), f'<a href="skills.html#{S.skill_anchor(fam)}">{e(FAMILIES[fam][lang])}</a>'))
    if base_damage(it):
        itv = CM.interval(it)
        rows += [(t("damage", lang), n(base_damage(it), lang)), (t("interval", lang), secs(itv, lang)), (t("range", lang), n(p.get("attack_range", 0), lang) + " m")]
        if fam and it.get("equipment_slot") == "primary_weapon":
            r = CM.row(CM.OPERATOR, it, ITEMS)
            rows += [(t("hit_os", lang), f'{r["opening"]} / {r["sustained"]}'), (t("dps", lang), n(r["dps"], lang, 1))]
            tr = CM.trait_text(it, ITEMS, lang, TRAITS)
            if tr:
                rows.append((t("trait", lang), e(tr)))
            if CM.uses_fuel(it):
                rows.append((t("feeds", lang), lk("item.fuel.gas_can") + f' <small>{e(t("per_cut_v", lang, v=n(p["fuel_per_attack"], lang)))}</small>'))
                if p.get("unpowered_damage"):
                    # Out of gas (game 0.13.2, ItemDefinition.unpowered_damage): it still swings as a club, softer and slower.
                    rows.append((t("unpowered", lang), e(t("unpowered_v", lang, d=n(p["unpowered_damage"], lang),
                                                          s=secs(p.get("unpowered_attack_interval", itv), lang)))))
            elif p.get("energy_per_shot"):
                rows.append((t("feeds", lang), e(t("energy_shot_v", lang, v=n(p["energy_per_shot"], lang)))))
    if it.get("damage_type"):
        rows.append((t("damage_type", lang), e(t("dt_" + it["damage_type"], lang))))
    if it.get("hands"):
        rows.append((t("hands", lang), e(t("two_hand", lang) if it["hands"] == 2 else t("one_hand", lang))))
    if it.get("ammo_item_id"):
        rows.append((t("ammo", lang), lk(it["ammo_item_id"]) + f' <small>{e(t("any_ammo", lang))}</small>'))
    if "ammo_multiplier" in p:
        rows.append((t("damage", lang), "×" + n(p["ammo_multiplier"], lang)))
    if slot in ("head", "chest", "legs", "boots", "arms", "secondary_weapon") and "armor_defense" in p:
        rows.append((t("armor", lang), "+" + n(p["armor_defense"], lang)))
        rows.append((t("resistance", lang), "+" + n(p.get("resistance_bonus", 0), lang)))
    if p.get("illumination_radius"):
        rows.append((t("light_radius", lang), n(p["illumination_radius"], lang) + " m"))
    if p.get("light_energy_per_second"):
        rows.append((t("drain", lang), n(p["light_energy_per_second"], lang) + "/s"))
        cell = ITEMS.get("item.battery.provisional_relay_cell", {}).get("properties", {}).get("battery_capacity")
        if cell:
            rows.append((t("runtime", lang), "≈ " + n(cell / p["light_energy_per_second"] / 60, lang, 1) + " min"))
    if p.get("battery_capacity"):
        rows.append((t("capacity", lang), n(p["battery_capacity"], lang) + " " + t("energy", lang).lower()))
    if it.get("container"):
        rows.append((t("capacity", lang), n(it["container"]["cells"], lang) + " " + t("cells", lang)))
    if p.get("carry_bonus"):
        rows.append((t("carry", lang), "+" + n(p["carry_bonus"], lang) + " kg"))
    if p.get("drill_power"):
        rows.append((t("drill_power", lang), "×" + n(p["drill_power"], lang)))
    if p.get("heal_amount"):
        rows.append((t("heals", lang), "+" + n(p["heal_amount"], lang) + " " + t("health", lang).lower()))
        rows.append((t("use_cooldown", lang), secs(p.get("use_cooldown", 0), lang)))
    if p.get("currency_value"):
        rows.append((t("value", lang), "$" + n(p["currency_value"], lang)))
    if CM.stagger_seconds(it):
        rows.append((t("stagger", lang), secs(round(CM.stagger_seconds(it), 2), lang)))
    if CM.crush(it):
        rows.append((t("crush", lang), e(t("crush_v", lang, p=pct(CM.crush(it), lang)))))
    if it.get("weapon_type") == "ranged" and p.get("spread_targets"):
        rows.append((t("spread", lang), e(t("spread_v", lang, n=n(p["spread_targets"], lang), a=n(p.get("spread_half_angle", 15) * 2, lang), p=pct(p.get("spread_damage", 0), lang)))))
    if "weight" in it:
        rows.append((t("weight", lang), n(it["weight"], lang) + " kg"))
    else:
        # Sin "weight" el juego usa 0 (ItemDefinition: "0 until items are weighed").
        gap(f"{iid} has no weight in its item definition (the game treats it as 0 kg).")
        rows.append((t("weight", lang), f'0 kg <small>{e(t("not_weighed", lang))}</small>'))
    st = stack_of(it)
    rows.append((t("stack", lang), n(st, lang) if st > 1 else e(t("no_stack", lang))))
    if it.get("gear_tier"):
        rows.append((t("tier", lang), f'<a href="experience.html#tiers">T{it["gear_tier"]}</a>'))
    req = it.get("requirements") or {}
    reqs = []
    tier_lv, tier_sk = required(it)
    if tier_lv > 1:
        reqs.append(f'{t("level", lang)} {tier_lv}')
    if tier_sk > 1 and fam not in (req.get("minimum_skills") or {}):
        reqs.append(f'{FAMILIES[fam][lang]} {tier_sk}')
    for a, v in (req.get("minimum_attributes") or {}).items():
        reqs.append(f'{ATTRS[a][lang]} {v}')
    for f, v in (req.get("minimum_skills") or {}).items():
        reqs.append(f'{FAMILIES[f][lang]} {v}')
    rows.append((t("requires", lang), e(" · ".join(reqs)) if reqs else e(t("none_req", lang))))
    if it.get("fixed"):
        rows.append((t("pickup", lang), e(t("fixed", lang))))
    rows.append(("ID", f'<code>{e(iid)}</code>'))
    if not it.get("description"):
        gap(f"{iid} has no description in its item definition" + (" (the site uses its own fallback text)." if item_desc(it, "en") else "."))
    art = model_viewer(iid, it["display_name"]) if has_model(iid) else img(iid, "wk-icon")
    box = infobox(it["display_name"], "", rows, lang=lang)

    body = sec("description", t("description", lang), f'<p class="wk-lead2">{L_(item_desc(it, lang))}</p>' if item_desc(it, lang) else "")
    if it.get("planned"):
        body += f'<p class="wk-note">{e(t("planned_item", lang))}</p>'
    # Armas: el golpe con y sin chip (0.10.0: sin clases; Long Shot suma Trailblazer, Long Shot y Overload multiplican)
    if base_damage(it) and it.get("equipment_slot") == "primary_weapon":
        body += weapon_chip_section(it, lang)
    # Chips de poder (0.10.0): poder, pasiva, habilidades clave
    if it.get("chip"):
        body += chip_item_section(it, lang)
    # Lo sueltan
    drops = DROPPED.get(iid, [])
    if drops:
        rows_d = [[lk(mid), pct(ch, lang), rng(a, b, lang), f'<a href="{rel(S.zone(z))}">{e(ZONES[z]["name"])}</a>' if (z := mob_zone(mid)) else "—"]
                  for mid, ch, a, b in sorted(drops, key=lambda x: -x[1])]
        body += sec("dropped-by", t("dropped_by", lang), table([(t("creature", lang), "text"), (t("chance", lang), "num"),
                                                                (t("quantity", lang), "text"), (t("where", lang), "text")], rows_d))
    # Copia mejorada: chance por baja (2026-12-30, the drops report)
    if it.get("equipment_slot") == "primary_weapon" and it.get("weapon_type"):
        import improved as IW
        wl = IW.weapon_line(it, lang)
        if wl:
            body += sec("improved", t("iw_m_improved", lang) if "iw_m_improved" in W else "Improved", f'<p class="wk-answer">{wl}</p>')
    # Se encuentra en
    lis = []
    for kind, a, q, extra in FOUND.get(iid, []):
        if kind == "crate":
            who = ""
            if isinstance(extra, tuple) and extra[0] == "one_of":
                who = " — " + t("one_of", lang, p=pct(extra[1], lang), n=n(extra[2], lang))
            elif ITEMS.get(a, {}).get("pick"):
                who = " — " + t("pick_one", lang, n=n(ITEMS[a].get("pick", 1), lang))
            where = [x[1] for x in FOUND.get(a, []) if x[0] == "placed"]
            lis.append(f'{lk(a)} ×{n(q, lang)}{e(who)}' + (" · " + ", ".join(lk(z) for z in where) if where else ""))
        elif kind == "ground":
            lis.append(t("on_ground", lang, zone=lk(a), q=n(q, lang)))
        elif kind == "placed":
            lis.append(t("placed_in", lang, zone=lk(a)))
        elif kind == "drill":
            lis.append(t("drilled_in", lang, site=lk(extra), zone=lk(a), q=n(q, lang)))
        elif kind == "cache":
            lis.append(t("in_cache", lang, url="excavations.html#caches", tiers=cache_tiers(extra, lang), p=pct(q, lang))
                       + (" " + e(t("one_random", lang, n=n(extra[3], lang))) if len(extra) > 3 else ""))
        elif kind == "drill_geode":
            lis.append(t("geo_drill", lang, mat=lk(a), p=pct(q, lang)))
        elif kind == "bench":
            lis.append(t("geo_bench", lang, rock=lk(a), url="assay.html"))
        elif kind == "split_geode":
            lis.append(t("geo_split", lang, rock=lk(a), p=pct(q, lang), url="assay.html"))
        elif kind == "geode":
            lis.append(t("geo_inside", lang, geode=lk(a), tier=e(t("tier_" + extra, lang)), url="assay.html#specimens"))
        elif kind == "reward":
            lis.append(t("geo_reward", lang, quest=lk(a), q=n(q, lang)))
    if iid == G.DEATH.get("REMAINS_ITEM_ID"):
        lis.append(t("remains_found", lang))
    body += sec("found-in", t("found_in", lang), ul(lis))
    # Contenido (cajones)
    if it.get("crate_loot"):
        lis = []
        for entry in it["crate_loot"]:
            if isinstance(entry, dict) and entry.get("one_of"):
                lis.append(f'<b>{e(t("one_of_list", lang, p=pct(entry.get("chance", 1.0), lang)))}</b>: ' + ", ".join(lk(x) for x in entry["one_of"]))
                continue
            cid = entry["item"] if isinstance(entry, dict) else entry
            q = entry.get("quantity", 1) if isinstance(entry, dict) else 1
            lis.append(f'{img(cid, "wk-ticon", 40)}{lk(cid)}' + (f" ×{n(q, lang)}" if q > 1 else ""))
        note = t("crate_note", lang) + (" " + t("pick_note", lang, n=n(it["pick"], lang)) if it.get("pick") else "")
        body += sec("contents", t("contents", lang), f'<p>{e(note)}</p>' + ul(lis, "wk-list wk-items"))
    # Comercio y ejecuciones (Fase 8, 2026-10-23: wiki_mech.py)
    import wiki_mech as MX
    body += MX.item_trade_section(it, lang) + MX.execution_section(it, lang)
    # Para que sirve
    body += sec("used-for", t("used_for", lang), ul(used_for(it, lang)))
    # Mencionado por
    who = MENTIONED_BY.get(url, [])
    if who:
        body += sec("mentioned", t("mentioned_by", lang), '<p class="wk-see">' + " · ".join(lk(p) for p in who) + "</p>")
    same = [lk(o["id"]) for o in sorted(ITEMS.values(), key=lambda x: x["display_name"]) if item_cat(o["id"]) == cat and o["id"] != iid]
    extra = [f'<a href="items.html">{e(t("all_items", lang))}</a>']
    if fam:
        extra.append(f'<a href="skills.html#{S.skill_anchor(fam)}">{e(FAMILIES[fam][lang])}</a>')
    item_sec = {"weapon": "weapons", "ammunition": "ammunition", "shield": "shields", "armor": "armor", "light": "lights", "drone": "drones",
                "battery": "power", "backpack": "power", "tool": "tools", "fuel": "tools", "consumable": "consumables", "food": "consumables",
                "container": "crates", "concentrate": "geology", "geode": "geology", "specimen": "geology"}.get(cat)
    if item_sec:
        extra.append(f'<a href="../items.html#{e(iid)}">{e(t("gear", lang))}</a>')
    if cat == "currency":
        extra.append(f'<a href="currency.html">{e(t("m_currency", lang))}</a>')
    if iid == G.DEATH.get("REMAINS_ITEM_ID") or cat == "backpack":
        extra.append(f'<a href="death.html">{e(t("m_death", lang))}</a>')
    body += seealso(lang, same + extra + MX.item_mech_links(it, lang))
    trail = [(t("items", lang), "items.html"), (CATS[cat][lang], f"items.html#cat-{cat}"), (it["display_name"], None)]
    kicker = e(CATS[cat][lang]) + (" · " + e(SLOTS[slot][lang]) if slot in SLOTS else "") + tag_status(it.get("planned"), lang)
    import answers as AN
    return article(lang, trail, kicker, it["display_name"], AN.item_answer(it, lang), box, body, [("details", t("details", lang))] + secs_toc(body),
                   head=hero(art, item_chips(it, lang), item_figs(it, lang)))


def min_price(iid):
    import wiki_mech as MX
    prices = [b for _npc, b, _s, _st in MX.shop_rows_for(iid) if b is not None]
    return min(prices) if prices else None


def required(it):
    """(nivel, habilidad propia) que pide el objeto, como RpgRules.required_level del juego (0.11.0): el mayor entre su
    minimum_level y la puerta de su rango (1 / 8 / 15 / 22 / 29 / 36); las armas suman la habilidad minima de su rango."""
    if it.get("weapon_family") and it.get("equipment_slot") == "primary_weapon":
        return CM.tier_requirement(it)
    req = it.get("requirements") or {}
    tier = int(it.get("gear_tier") or 0)
    gate = CM.TIER_LEVEL[min(tier, len(CM.TIER_LEVEL)) - 1] if tier >= 1 else 1
    return max(req.get("minimum_level", 1), gate), 1


def req_chip(it, lang):
    """Chip de la cabecera con lo que pide el objeto: "Nv 15 · Hojas 20" (vacio si no pide nada)."""
    lv, sk = required(it)
    fam = it.get("weapon_family")
    bits = [f'{"Lv" if lang == "en" else "Nv"} {lv}'] if lv > 1 else []
    skills = dict((it.get("requirements") or {}).get("minimum_skills") or {})
    if sk > 1 and fam:
        skills[fam] = max(sk, skills.get(fam, 1))
    bits += [f'{FAMILIES[f][lang]} {v}' for f, v in skills.items() if f in FAMILIES]
    return " · ".join(bits)


def item_chips(it, lang):
    p = it.get("properties", {})
    chips = []
    if it.get("gear_tier"):
        chips.append((f'T{it["gear_tier"]}', "tier"))
        rc = req_chip(it, lang)
        if rc:
            chips.append((e(rc), "tier"))
    if it.get("planned"):
        chips.append((e(t("soon", lang)), "soon"))
    if it.get("weapon_type"):
        chips.append((e(t("melee", lang) if it["weapon_type"] == "melee" else t("ranged", lang)), ""))
    if it.get("weapon_family"):
        chips.append((e(FAMILIES[it["weapon_family"]][lang]), ""))
    if it.get("hands"):
        chips.append((e(t("two_hand", lang) if it["hands"] == 2 else t("one_hand", lang)), ""))
    if it.get("damage_type") and it["damage_type"] != "physical":
        chips.append((e(t("dt_" + it["damage_type"], lang).split(" (")[0]), ""))
    slot = it.get("equipment_slot")
    if slot in SLOTS and not it.get("weapon_type"):
        chips.append((e(SLOTS[slot][lang]), ""))
    if "ammo_multiplier" in p:
        import wiki_mech as MX
        chips.append((e(MX.t("fam_" + it.get("ammo_family", "rounds"), lang)), ""))
    return chips


def item_figs(it, lang):
    """Las tres cifras grandes de la cabecera: las que mas sirven para comparar segun el tipo de objeto."""
    p = it.get("properties", {})
    iid = it["id"]
    fam = it.get("weapon_family")
    out = []
    if base_damage(it):
        if fam and it.get("equipment_slot") == "primary_weapon":
            r = CM.row(CM.OPERATOR, it, ITEMS)
            out += [(t("dps", lang), n(r["dps"], lang, 1), e(t("dps_sub", lang))),
                    (t("hit", lang), f'{r["opening"]}<i>/</i>{r["sustained"]}', e(t("hit_sub", lang)))]
        else:
            out.append((t("damage", lang), n(base_damage(it), lang), e(t("per_hit_s", lang, s=secs(CM.interval(it), lang)))))
        out.append((t("range", lang), n(p.get("attack_range", 0), lang) + "<i>m</i>", e(secs(CM.interval(it), lang))))
    if "armor_defense" in p and it.get("equipment_slot") in ("head", "chest", "legs", "boots", "arms", "secondary_weapon"):
        out += [(t("armor", lang), "+" + n(p["armor_defense"], lang), ""), (t("resistance", lang), "+" + n(p.get("resistance_bonus", 0), lang), "")]
    if "ammo_multiplier" in p:
        out.append((t("damage", lang), "×" + n(p["ammo_multiplier"], lang), ""))
    if p.get("illumination_radius"):
        out.append((t("light_radius", lang), n(p["illumination_radius"], lang) + "<i>m</i>", ""))
    if p.get("light_energy_per_second"):
        out.append((t("drain", lang), n(p["light_energy_per_second"], lang) + "<i>/s</i>", ""))
    if p.get("battery_capacity"):
        out.append((t("capacity", lang), n(p["battery_capacity"], lang), e(t("energy", lang).lower())))
    if it.get("container"):
        out.append((t("capacity", lang), n(it["container"]["cells"], lang), e(t("cells", lang))))
    if p.get("carry_bonus"):
        out.append((t("carry", lang), "+" + n(p["carry_bonus"], lang) + "<i>kg</i>", ""))
    if p.get("drill_power"):
        out.append((t("drill_power", lang), "×" + n(p["drill_power"], lang), ""))
    if p.get("heal_amount"):
        out += [(t("heals", lang), "+" + n(p["heal_amount"], lang), e(t("health", lang).lower())),
                (t("use_cooldown", lang), n(p.get("use_cooldown", 0), lang) + "<i>s</i>", "")]
    if p.get("currency_value"):
        out.append((t("value", lang), "$" + n(p["currency_value"], lang), ""))
    pr = min_price(iid)
    if pr is not None:
        out.append((t("price", lang), "$" + n(pr, lang), e(t("from_price", lang))))
    if len(out) < 3:
        out.append((t("weight", lang), n(it.get("weight", 0), lang) + "<i>kg</i>", ""))
    if len(out) < 3 and stack_of(it) > 1:
        out.append((t("stack", lang), n(stack_of(it), lang), ""))
    if len(out) < 3 and it.get("gear_tier"):
        out.append((t("tier", lang), f'T{it["gear_tier"]}', ""))
    return out


def list_key(i, lang):
    """Cifra para comparar en las listas (2026-12-26): (etiqueta, texto, valor para ordenar) o None."""
    p = i.get("properties", {})
    fam = i.get("weapon_family")
    if base_damage(i) and fam and i.get("equipment_slot") == "primary_weapon":
        r = CM.row(CM.OPERATOR, i, ITEMS)
        return (t("dps", lang), n(r["dps"], lang, 1), round(r["dps"], 2))
    if base_damage(i):
        return (t("damage", lang), n(base_damage(i), lang), base_damage(i))
    if "armor_defense" in p and i.get("equipment_slot") in ("head", "chest", "legs", "boots", "arms", "secondary_weapon"):
        return (t("armor", lang), "+" + n(p["armor_defense"], lang), p["armor_defense"])
    if "ammo_multiplier" in p:
        return (t("damage", lang), "×" + n(p["ammo_multiplier"], lang), p["ammo_multiplier"])
    if p.get("illumination_radius"):
        return (t("light_radius", lang), n(p["illumination_radius"], lang) + " m", p["illumination_radius"])
    if p.get("battery_capacity"):
        return (t("energy", lang), n(p["battery_capacity"], lang), p["battery_capacity"])
    if p.get("heal_amount"):
        return (t("heals", lang), "+" + n(p["heal_amount"], lang), p["heal_amount"])
    if p.get("currency_value"):
        return (t("value", lang), n(p["currency_value"], lang), p["currency_value"])
    pr = min_price(i["id"])
    if pr is not None:
        return (t("price", lang), n(pr, lang), pr)
    if i.get("container"):
        return (t("capacity", lang), n(i["container"]["cells"], lang), i["container"]["cells"])
    if p.get("drill_power"):
        return (t("drill_power", lang), "×" + n(p["drill_power"], lang), p["drill_power"])
    return None


def mob_zone(mid):
    for zid, lst in ZONE_MOBS.items():
        if any(x["mob"] == mid for x in lst):
            return zid
    return None


def used_for(it, lang):
    iid = it["id"]
    cat = item_cat(iid)
    out = []
    if cat == "ammunition":
        # Familias de municion (2026-10-13): cada arma dispara solo la familia de su ammo_item_id.
        fam = it.get("ammo_family", "rounds")
        ws = [w for w in ITEMS.values() if w.get("weapon_type") == "ranged" and w.get("ammo_item_id") in ITEMS
              and ITEMS[w["ammo_item_id"]].get("ammo_family", "rounds") == fam]
        out.append(t("ammo_used", lang) + " " + ", ".join(lk(w["id"]) for w in ws))
    if cat == "battery":
        pc = G.COMBAT.get("POWER_ENERGY_COSTS", {})
        cost = " · ".join(f'{G.COMBAT.get("NAMES", {}).get(k, k)} {n(v, lang)}' for k, v in sorted(pc.items(), key=lambda kv: kv[1])) or n(G.COMBAT.get("ABILITY_ENERGY_COST", 15), lang)
        out.append(t("battery_used", lang, cost=e(cost), dash=n(G.COMBAT.get("DASH_ENERGY_COST", 6), lang))
                   + " " + ", ".join(lk(i["id"]) for i in ITEMS.values() if i.get("equipment_slot") == "light"))
    if cat == "light":
        out.append(t("light_used", lang, battery=lk("item.battery.provisional_relay_cell")))
    if cat == "tool":
        out.append(t("drill_used", lang) + " " + ", ".join(lk(m) for m in MATS))
    if cat == "backpack":
        out.append(t("backpack_used", lang, cells=n(it.get("container", {}).get("cells", 0), lang), pouch=n(CONST.get("POUCH_CELLS", 4), lang)))
    if cat == "consumable":
        out.append(t("capsule_used", lang))
    if cat == "currency":
        out.append(t("coin_used", lang) if not it.get("planned") else t("coin_planned", lang))
    if cat == "fuel":
        out.append(t("can_used", lang))
    rock = GEO.get("rocks", {}).get(iid)
    if rock and rock.get("output"):
        out.append(t("rock_used", lang, out=lk(rock["output"]), geode=lk(rock["geode"]) if rock.get("geode") else "—", url="assay.html"))
    elif rock and rock.get("table"):
        out.append(t("geode_used", lang, url="assay.html#specimens"))
    elif iid in GEO.get("refusals", {}):
        out.append(t("rock_refused", lang, line=e(GEO["refusals"][iid])))
    elif cat == "concentrate":
        out.append(t("conc_used", lang))
    elif cat == "specimen":
        out.append(t("spec_used", lang, url="assay.html#specimens"))
    elif cat in ("ore", "mineral", "salvage", "material"):
        import wiki_mech as MX
        # Only when nothing uses or buys it (2026-12-30: "today it only weighs" sat above a $55 buyer and Brack's recipes).
        if not MX.forged_with(iid) and not any(s_ for _n, _b, s_, _st in MX.shop_rows_for(iid)):
            out.append(t("salvage_used", lang))
    if it.get("equipment_slot") == "secondary_weapon":
        out.append(t("shield_used", lang))
    for q in QUESTS:
        for i, step in enumerate(q["steps"]):
            goal = step.get("goal", {})
            hit = (goal.get("type") == "open_container" and iid in goal.get("targets", [])) or \
                  (goal.get("type") == "equip_slot" and it.get("equipment_slot") in goal.get("slots", []) and
                   any(iid in [(x["item"] if isinstance(x, dict) else x) for x in c.get("crate_loot", []) if not (isinstance(x, dict) and x.get("one_of"))]
                       for c in ITEMS.values() if c.get("crate_loot")))
            if hit:
                out.append(t("quest_step", lang, quest=lk(q["id"]), n=i + 1))
                break
    import wiki_mech as MX
    for npc, g in MX.forged_with(iid):
        q = next(c.get("quantity", 1) for c in g["cost_items"] if c["item"] == iid)
        out.append(t("forged_into", lang, who=lk(npc), what=lk(g["item"]), q=n(q, lang), price=MX.price(g.get("buy"), lang)))
    if iid == G.DEATH.get("REMAINS_ITEM_ID"):
        out.append(t("remains_used", lang, cells=n(it["container"]["cells"], lang), mins=n(G.DEATH.get("CORPSE_DECAY_SECONDS", 1800) / 60, lang)))
    return out


def items_index(lang):
    order = list(CATS)
    groups = ""
    rows = []
    chips = []
    for cat in order:
        its = sorted([i for i in ITEMS.values() if item_cat(i["id"]) == cat], key=lambda i: (bool(i.get("planned")), i["display_name"]))
        if not its:
            continue
        cards = ""
        for i in its:
            k = list_key(i, lang)
            kh = f'<span class="wk-k"><b>{k[1]}</b><small>{e(k[0])}</small></span>' if k else ""
            cards += (f'<a class="wk-card{" soon" if i.get("planned") else ""}" href="{rel(S.item(i["id"]))}" data-k="{k[2] if k else ""}">{img(i["id"], "wk-cicon", 64)}'
                      f'<span><b>{e(i["display_name"])}</b><small>{e(SLOTS.get(i.get("equipment_slot"), {}).get(lang, CATS[cat][lang]))}'
                      f'{" · " + e(t("soon", lang)) if i.get("planned") else ""}</small></span>{kh}</a>')
        groups += f'<section class="wk-sec" id="cat-{cat}" data-lsec><h2>{e(CATS[cat][lang])} <small>{len(its)}</small></h2><div class="wk-cards">{cards}</div></section>'
        chips.append(f'<a class="fchip" href="#cat-{cat}" data-lchip="cat-{cat}">{e(CATS[cat][lang])}</a>')
        for i in its:
            key = key_stat(i, lang)
            rows.append([f'<span class="tn-in">{img(i["id"], "wk-ticon", 40)}<a href="{rel(S.item(i["id"]))}">{e(i["display_name"])}</a></span>',
                         e(CATS[cat][lang]), e(SLOTS.get(i.get("equipment_slot"), {}).get(lang, "—")),
                         n(i.get("weight", 0), lang), n(stack_of(i), lang), key,
                         e(t("soon", lang)) if i.get("planned") else e(t("in_game", lang))])
    tbl = sec("all", t("all_items", lang), table([(t("name", lang), "text"), (t("category", lang), "text"), (t("slot", lang), "text"),
                                                  (t("weight", lang) + " (kg)", "num"), (t("stack", lang), "num"), (t("key_stat", lang), "text"),
                                                  (t("status", lang), "text")], rows))
    body = listbar(lang, chips) + groups + tbl
    toc = [x for x in secs_toc(body) if x[0] == "all"]  # las categorias ya estan en los chips
    return article(lang, [(t("items", lang), None)], e(t("category_k", lang)), t("items", lang), e(t("items_lead", lang, n=len(ITEMS))),
                   "", body, toc)


def listbar(lang, chips):
    """Chips de categoria (sin JS son anclas; con JS filtran) y orden A–Z / dato clave (2026-12-26)."""
    allc = f'<a class="fchip" href="#main" data-lchip="" aria-pressed="true">{e(t("filter_all", lang))}</a>'
    sort = (f'<label class="fsort" hidden data-lsort><span>{e(t("sort", lang))}</span><select>'
            f'<option value="">{e(t("sort_name", lang))}</option><option value="k">{e(t("sort_key", lang))}</option></select></label>')
    return f'<div class="filters listbar" data-listbar><div class="fchips" role="group" aria-label="{e(t("filter_lbl", lang))}">{allc}{"".join(chips)}</div>{sort}</div>'



def key_stat(i, lang):
    p = i.get("properties", {})
    if base_damage(i):
        return f'{n(base_damage(i), lang)} {t("damage", lang).lower()}'
    if i.get("equipment_slot") in ("head", "chest", "legs", "boots", "secondary_weapon"):
        return f'+{p.get("armor_defense", 0)} {t("armor", lang).lower()}'
    if p.get("illumination_radius"):
        return f'{n(p["illumination_radius"], lang)} m'
    if p.get("battery_capacity"):
        return f'{p["battery_capacity"]} {t("energy", lang).lower()}'
    if p.get("heal_amount"):
        return f'+{p["heal_amount"]} {t("health", lang).lower()}'
    if p.get("currency_value"):
        return f'${n(p["currency_value"], lang)}'
    if "ammo_multiplier" in p:
        return f'×{n(p["ammo_multiplier"], lang)}'
    if i.get("container"):
        return f'{i["container"]["cells"]} {t("cells", lang)}'
    if p.get("drill_power"):
        return f'×{n(p["drill_power"], lang)}'
    if i["id"] in SPECIMEN_TIER:
        return t("tier_" + SPECIMEN_TIER[i["id"]], lang)
    src = [r for r, x in GEO.get("rocks", {}).items() if x.get("output") == i["id"]]
    if src:
        return t("from_rock", lang, rock=", ".join(ALL_ITEMS[r]["display_name"] for r in src if r in ALL_ITEMS))
    return "—"


# =================================================================================================================
# Criaturas
# =================================================================================================================
def ability_rows(m, lang):
    out = []
    tips = []
    for a in m.get("abilities", []):
        shape = a.get("shape") or ("position" if a.get("target") == "position" else "position")
        S_ = ABILITY_SHAPE[shape]
        dmg = n(a["damage"], lang) if a.get("damage") else ("+" + pct(a["heal"], lang) if a.get("heal") else "—")
        dt = a.get("damage_type", "physical" if a.get("damage") else "")
        area = []
        if a.get("radius"):
            area.append(f'{t("radius", lang)} {n(a["radius"], lang)} m')
        if a.get("half_angle"):
            area.append(f'{n(a["half_angle"] * 2, lang)}°')
        if a.get("reach"):
            area.append(f'{t("reach", lang)} {n(a["reach"], lang)} m')
        if a.get("range"):
            area.append(f'{n(a.get("min_range", 0), lang)}–{n(a["range"], lang)} m')
        if a.get("width"):
            area.append(f'{t("width", lang)} {n(a["width"], lang)} m')
        out.append([f'<b>{e(a.get("name", a["id"]))}</b>', e(S_["name"][lang]), dmg, e(t("dt_" + dt, lang)) if dt else "—",
                    secs(a.get("windup", 0), lang), e(" · ".join(area)) or "—", secs(a.get("cooldown", 0), lang),
                    secs(a.get("recovery", 0), lang) if a.get("recovery") else "—"])
        hp = round(m["max_health"] * a.get("heal", 0))
        tip = S_["tip"][lang].format(radius=n(a.get("radius", 0), lang), windup=n(a.get("windup", 0), lang), arc=n(a.get("half_angle", 0) * 2, lang),
                                     reach=n(a.get("reach", 0), lang), range=n(a.get("range", 0), lang), min=n(a.get("min_range", 0), lang),
                                     width=n(a.get("width", 0), lang), pct=pct(a.get("heal", 0), lang), hp=n(hp, lang),
                                     below=pct(a.get("below_health", 0), lang), quiet=n(a.get("quiet_seconds", 0), lang),
                                     retreat=n(a.get("retreat", 0), lang))
        if a.get("retreat"):
            tip += " " + t("then_retreat", lang, s=n(a["retreat"], lang))
        if a.get("los"):
            tip += " " + t("needs_los", lang)
        if dt and dt != "physical":
            tip += " " + t("mitigated_res", lang)
        elif a.get("damage"):
            tip += " " + t("mitigated_arm", lang)
        tips.append(f'<b>{e(a.get("name", a["id"]))}</b> — {e(tip)}')
    return out, tips


# Mobs the server spawns for one operator only (0.13.0: the Fresh Boots crawler), so no spawn group places them.
PRIVATE_MOBS = {"npc.burrowborn_shaft_crawler"}


def mob_page(m, lang):
    mid = m["id"]
    url = S.mob(mid)
    L_ = Linker(url)
    per, mov = m.get("perception", {}), m.get("movement", {})
    fac = m.get("faction")
    rows = [(t("faction", lang), lk(fac) if fac else "—"), (t("species", lang), e(m.get("species", "—"))),
            (t("role", lang), e(role_name(m.get("role"), lang))), (t("archetype", lang), e(role_name(m.get("archetype"), lang))),
            (t("hunting_t", lang), f'<a href="experience.html#hunting-tiers">T{m["hunt_tier"]}</a>' if m.get("hunt_tier") else "—"),
            (t("threat", lang), n(m["threat"], lang) if m.get("threat") else "—"),
            (t("hp", lang), n(m["max_health"], lang)), (t("speed", lang), n(m["movement_speed"], lang) + " m/s"),
            (t("xp", lang), f'<a href="experience.html#kill-xp">{n(m.get("xp", G.RPG.get("XP_PER_NPC_KILL", 35)), lang)}</a>'),
            (t("coins", lang), f'<a href="currency.html">{rng(m["coins"][0], m["coins"][1], lang)}</a>' if m.get("coins") else "—"),
            (t("attack", lang), f'{n(m["attack_damage"], lang)} / {secs(m["attack_cooldown"], lang)} · {n(m["attack_range"], lang)} m'),
            (t("dps", lang), n(m["attack_damage"] / m["attack_cooldown"], lang, 1)),
            (t("detection", lang), n(m["detection_range"], lang) + " m"),
            (t("aggro", lang), n(per["aggro_radius"], lang) + " m" if per.get("aggro_radius") else "—"),
            (t("memory", lang), secs(per["memory_seconds"], lang) if per.get("memory_seconds") else "—"),
            (t("call", lang), n(per["call_radius"], lang) + " m" if per.get("call_radius") else "—"),
            (t("leash", lang), n(mov["leash_radius"], lang) + " m" if mov.get("leash_radius") else "—"),
            (t("lure", lang), e(LURE[mov["lure"]]["name"][lang]) if mov.get("lure") in LURE else "—"),
            (t("resistances", lang), e(t("none_data", lang))),
            ("ID", f"<code>{e(mid)}</code>")]
    for k in ("faction", "perception", "movement", "lore", "habitat", "rules", "threat"):
        if k not in m:
            gap(f"{mid} has no '{k}' in its definition (data/entities/npcs).")
    box = infobox(m["display_name"], "", rows, lang=lang)
    lore = mob_text(m, "lore", lang)
    body = sec("lore", t("lore", lang), f'<p class="wk-lead2">{L_(lore.replace("PROVISIONAL. ", ""))}</p>' if lore else "")
    # Comportamiento
    beh = []
    if per.get("aggro_radius"):
        beh.append(t("b_aggro", lang, a=n(per["aggro_radius"], lang), d=n(m["detection_range"], lang), mem=n(per.get("memory_seconds", 0), lang)))
    else:
        beh.append(t("b_detect", lang, d=n(m["detection_range"], lang)))
    if mov.get("anchored"):
        # Plantado (torretas, Sluice Maw; 2026-10-27): nunca se mueve, asi que no hay "correa" que contar.
        beh.append(t("b_anchored", lang))
    elif mov.get("lure") in LURE:
        beh.append(LURE[mov["lure"]]["text"][lang].format(leash=n(mov.get("leash_radius", 0), lang), call=n(per.get("call_radius", 0), lang)))
    if per.get("call_radius"):
        beh.append(t("b_call", lang, r=n(per["call_radius"], lang)))
    if mov.get("retreat_health"):
        beh.append(t("b_retreat", lang, p=pct(mov["retreat_health"], lang), s=n(mov.get("retreat_seconds", 0), lang)))
    if mov.get("preferred_range"):
        a, b = mov["preferred_range"]
        beh.append(t("b_range", lang, a=n(a, lang), b=n(b, lang)))
    verbs = " ".join(f"<span>{e(v)}</span>" for v in m.get("verbs", []))
    shots = MOB_SHOTS.get(mid, [])
    if shots:
        figs = "".join(f'<figure><a href="../../assets/img/{b}.webp"><img src="../../assets/img/{b}_800.webp" srcset="../../assets/img/{b}_800.webp 800w, ../../assets/img/{b}.webp 1600w" '
                       f'sizes="(max-width: 720px) 100vw, 50vw" alt="{e(c[lang])}" width="800" height="450" loading="lazy" decoding="async"></a><figcaption>{e(c[lang])}</figcaption></figure>'
                       for b, c in shots)
        body += sec("in-game", t("in_game_shots", lang), f'<div class="wyrm-shots">{figs}</div>')
    body += sec("behaviour", t("behaviour", lang), (f'<p class="verbs wk-verbs">{verbs}</p>' if verbs else "") + ul([e(x) for x in beh]))
    ab_rows, tips = ability_rows(m, lang)
    basic = [f'<b>{e(t("basic_attack", lang))}</b>', e(t("melee", lang)), n(m["attack_damage"], lang), e(t("dt_physical", lang)), "—",
             e(t("reach", lang) + " " + n(m["attack_range"], lang) + " m"), secs(m["attack_cooldown"], lang), "—"]
    body += sec("attacks", t("attacks", lang),
                table([(t("attack", lang), ""), (t("shape", lang), ""), (t("damage", lang), ""), (t("damage_type", lang), ""), (t("windup", lang), ""),
                       (t("area", lang), ""), (t("cooldown", lang), ""), (t("recovery", lang), "")], [basic] + ab_rows, sortable=False)
                + (f'<p class="wk-sub">{e(t("telegraphs", lang))}</p>' + ul(tips) if tips else f'<p class="wk-note">{e(t("no_telegraphs", lang))}</p>'))
    rules = mob_text(m, "rules", lang)
    tactics = [L_(r) for r in rules]
    if any(a.get("shape") == "cone" for a in m.get("abilities", [])):
        tactics.append(e(t("tac_cover", lang)))
    if any(a.get("shape") == "heal" for a in m.get("abilities", [])):
        tactics.append(e(t("tac_pressure", lang)))
    if mov.get("lure") == "territorial" and not mov.get("anchored"):
        tactics.append(e(t("tac_leash", lang, leash=n(mov.get("leash_radius", 0), lang))))
    body += sec("tactics", t("how_to_fight", lang), ul(tactics))
    # Botin
    loot = [[lk(CONST.get("SCRAP_COMPONENT_ID", "item.scrap_component")), "100%", "1"]]
    if m.get("coins"):
        loot.append([lk(CONST.get("COIN_ITEM_ID", "item.currency.metal_coin")), "100%", rng(m["coins"][0], m["coins"][1], lang)])
    for entry in m.get("loot", []):
        q = entry.get("quantity", [1, 1])
        loot.append([f'{img(entry["item"], "wk-ticon", 40)}{lk(entry["item"])}', pct(entry.get("chance", 1), lang), rng(q[0], q[1], lang)])
    import improved as IW
    iw = IW.mob_line(m, lang)
    body += sec("loot", t("loot", lang), f'<p>{e(t("loot_note", lang))}</p>' + (f'<p class="wk-answer">{iw}</p>' if iw else "") + table([(t("item", lang), "text"), (t("chance", lang), "num"), (t("quantity", lang), "text")], loot))
    # Donde
    rows_w = []
    for zid, lst in ZONE_MOBS.items():
        for x in lst:
            if x["mob"] != mid:
                continue
            resp = respawn_text(x, lang)
            rows_w.append([lk(zid), n(x["count"], lang), resp, n(x["safe"], lang) + " m" if x["safe"] else "—",
                           f'<code>{e(x["group"])}</code>' if x["group"] else "—"])
    hab = mob_text(m, "habitat", lang)
    where = (f'<p>{L_(hab)}</p>' if hab else "") + (table([(t("zone", lang), "text"), (t("count", lang), "num"), (t("respawn", lang), "text"),
                                                           (t("safe_radius", lang), "text"), (t("spawn_group", lang), "text")], rows_w) if rows_w else "")
    if not rows_w and mid not in PRIVATE_MOBS:
        gap(f"{mid} is not placed anywhere in data/starting_region.json (no spawn group or entity).")
        where += f'<p class="wk-note">{e(t("not_placed", lang))}</p>'
    body += sec("where", t("where_to_find", lang), where)
    # XP
    xp = m.get("xp", G.RPG.get("XP_PER_NPC_KILL", 35))
    xp_rows = [[f"{lv} → {lv + 1}", n(G.xp_to_next(lv), lang), n(math.ceil(G.xp_to_next(lv) / xp), lang)] for lv in (1, 5, 10, 20, 40)]
    body += sec("xp", t("xp_value", lang), f'<p>{e(t("xp_share", lang, xp=n(xp, lang)))}</p>'
                + table([(t("level", lang), ""), (t("xp_needed", lang), ""), (t("kills", lang), "")], xp_rows, sortable=False))
    who = MENTIONED_BY.get(url, [])
    if who:
        body += sec("mentioned", t("mentioned_by", lang), '<p class="wk-see">' + " · ".join(lk(p) for p in who) + "</p>")
    kin = [lk(o["id"]) for o in MOBS.values() if o.get("faction") == fac and o["id"] != mid and fac]
    body += seealso(lang, kin + [f'<a href="creatures.html">{e(t("creatures", lang))}</a>', f'<a href="../bestiary.html">{e(t("bestiary", lang))}</a>'])
    kicker = e(FACTIONS[fac]["name"] if fac in FACTIONS else t("creature", lang)) + (" · " + e(role_name(m["role"], lang)) if m.get("role") else "")
    chips = [(e(role_name(m["role"], lang)), "") if m.get("role") else None, (e(m["species"]), "") if m.get("species") and m["species"] != m["display_name"] else None]
    if fac in FACTIONS:
        chips.insert(0, (e(FACTIONS[fac]["name"]), "tier"))
    if m.get("hunt_tier"):
        chips.insert(0, (f'T{m["hunt_tier"]}', "htier"))
    figs = [(t("hp", lang), n(m["max_health"], lang), ""),
            (t("dmg_s", lang), n(m["attack_damage"] / m["attack_cooldown"], lang, 1),
             e(f'{n(m["attack_damage"], lang)} / {secs(m["attack_cooldown"], lang)}')),
            (t("threat", lang), n(m["threat"], lang), e(f'{n(m.get("xp", G.RPG.get("XP_PER_NPC_KILL", 35)), lang)} XP')) if m.get("threat")
            else (t("xp", lang), n(m.get("xp", G.RPG.get("XP_PER_NPC_KILL", 35)), lang), "")]
    import answers as AN
    return article(lang, [(t("creatures", lang), "creatures.html"), (m["display_name"], None)], kicker, m["display_name"], AN.mob_answer(m, lang), box, body,
                   [("details", t("details", lang))] + secs_toc(body), head=hero(img(mid, "wk-icon"), [c for c in chips if c], figs))


def creatures_index(lang):
    rows = []
    for m in sorted(MOBS.values(), key=lambda x: x["max_health"]):
        zs = sorted({z for z, lst in ZONE_MOBS.items() for x in lst if x["mob"] == m["id"]})
        rows.append([f'<span class="tn-in">{img(m["id"], "wk-ticon", 40)}<a href="{rel(S.mob(m["id"]))}">{e(m["display_name"])}</a>'
                     f'<span class="tn-k"><b>{n(m["max_health"], lang)}</b><small>{e(t("hp", lang))}</small></span></span>',
                     f'<span class="htier">T{m["hunt_tier"]}</span>' if m.get("hunt_tier") else "—",
                     lk(m["faction"]) if m.get("faction") else "—", n(m["max_health"], lang), n(m.get("xp", 0), lang),
                     rng(m["coins"][0], m["coins"][1], lang) if m.get("coins") else "—", n(m["attack_damage"] / m["attack_cooldown"], lang, 1),
                     n(m["movement_speed"], lang), n(len(m.get("abilities", [])), lang), ", ".join(lk(z) for z in zs) or "—"])
    body = sec("list", t("creatures", lang), f'<p>{t("hunt_lead_short", lang)}</p>' + table([(t("name", lang), "text"), (t("hunting_t", lang), "text"), (t("faction", lang), "text"), (t("hp", lang), "num"),
                                                    (t("xp", lang), "num"), (t("coins", lang), "text"), (t("dps", lang), "num"),
                                                    (t("speed", lang), "num"), (t("abilities", lang), "num"), (t("where", lang), "text")], rows))
    fac = "".join(f'<a class="wk-card" href="{rel(S.faction(f["id"]))}"><span><b>{e(f["name"])}</b><small>{e(t("st_" + f.get("status", "planned"), lang))}</small></span></a>'
                  for f in FACTIONS.values())
    body += sec("factions", t("factions", lang), f'<div class="wk-cards">{fac}</div>')
    return article(lang, [(t("creatures", lang), None)], e(t("category_k", lang)), t("creatures", lang), e(t("creatures_lead", lang)), "", body, secs_toc(body))


# =================================================================================================================
# Facciones
# =================================================================================================================
def faction_page(f, lang):
    fid = f["id"]
    url = S.faction(fid)
    L_ = Linker(url)
    es = FACTION_ES.get(fid, {})
    old = FACTION_TXT.get(fid, {})

    def tx(key):
        if lang == "es":
            if key in es:
                return es[key]
            if key in old and isinstance(old[key], dict):
                return old[key]["es"]
        return f.get(key, "")
    rows = [(t("category", lang), e(t("fc_" + f.get("category", ""), lang)) if ("fc_" + f.get("category", "")) in W else e(f.get("category", ""))),
            (t("status", lang), e(t("st_" + f.get("status", "planned"), lang))), (t("identity", lang), e(tx("identity"))),
            (t("hierarchy", lang), e(tx("hierarchy"))), ("ID", f"<code>{e(fid)}</code>")]
    box = infobox(f["name"], f'<span class="wk-icon wk-ph">{e(f["name"].replace("The ", "")[:1])}</span>', rows)
    traits = tx("traits")
    if isinstance(traits, dict):
        traits = traits[lang]
    body = sec("traits", t("traits", lang), ul([L_(x[:1].upper() + x[1:]) for x in (traits or [])]))
    kv = [(t("communication", lang), tx("communication")), (t("territory", lang), tx("territory")), (t("look", lang), tx("visual"))]
    if f.get("status") == "planned" and old.get("rumour"):
        kv.append((t("rumour", lang), old["rumour"][lang]))
    body += sec("about", t("about", lang), '<dl class="kv kv-col">' + "".join(f"<div><dt>{e(a)}</dt><dd>{L_(b)}</dd></div>" for a, b in kv if b) + "</dl>")
    members = [m for m in MOBS.values() if m.get("faction") == fid]
    if members:
        body += sec("members", t("members", lang), '<div class="wk-cards">' + "".join(
            f'<a class="wk-card" href="{rel(S.mob(m["id"]))}">{img(m["id"], "wk-cicon", 64)}<span><b>{e(m["display_name"])}</b><small>{e(role_name(m.get("role"), lang))} · {n(m["max_health"], lang)} {e(t("hp", lang))}</small></span></a>'
            for m in members) + "</div>")
    elif f.get("status") == "planned":
        body += f'<p class="wk-note">{e(t("faction_planned", lang))}</p>'
    import wiki_mech as MX
    body += MX.faction_planned_section(fid, lang)  # droides planeados (2026-10-23)
    body += seealso(lang, [lk(o) for o in FACTIONS if o != fid] + [f'<a href="creatures.html">{e(t("creatures", lang))}</a>'])
    return article(lang, [(t("creatures", lang), "creatures.html"), (t("factions", lang), "creatures.html#factions"), (f["name"], None)],
                   e(t("faction", lang)) + tag_status(f.get("status") == "planned", lang), f["name"], "", box, body, secs_toc(body))


# =================================================================================================================
# Gente
# =================================================================================================================
def person_page(p, lang):
    pid = p["id"]
    url = S.person(pid)
    L_ = Linker(url)
    sign, sub, district = person_place(p)
    city = WORLD.get("dustline", {})
    dname = None
    if district:
        d = next((x for x in city.get("districts", []) + city.get("entrances", []) if x["id"] == district), None)
        dname = d["name"][lang] if d else None
    gives = [q for q in QUESTS if q.get("giver") == pid]
    services = []
    # Radio (0.12.0): who fits the RX-1 (a quest step that grants the radio module) is not the stall keeper beside them.
    fits_radio = any("device.radio_module" in st.get("grant", {}).get("devices", []) for q in gives for st in q["steps"])
    if fits_radio:
        services.append(f'<a href="radio.html">{e(t("svc_radio", lang))}</a> <span class="tag tag-live">{e(t("works", lang))}</span>')
    elif sign and sign in SERVICE_STALL:
        services.append(e(SERVICE_STALL[sign][lang]) + (f' <small>({e(sub)})</small>' if sub else ""))
    if p.get("zone") and p.get("pos"):
        for comp in FLOORS.get(p["zone"], {}).get("computers", []):
            if math.hypot(comp["position"][0] - p["pos"][0], comp["position"][1] - p["pos"][1]) < 6:
                services.append(f'<a href="computers.html">{e(t("svc_depot", lang))}</a> <span class="tag tag-live">{e(t("works", lang))}</span>')
    rows = [(t("role", lang), e(p["role"] or "—")), (t("zone", lang), lk(p["zone"]) if p.get("zone") else "—"),
            (t("district", lang), f'<a href="{rel(S.zone(city["zone"]))}#{S.district_anchor(district)}">{e(dname)}</a>' if dname and district.startswith("district.") else (e(dname) if dname else "")),
            (t("location", lang), e(t("near_sign", lang, sign=sign)) if sign else ""),
            (t("look", lang), OP.look_chip(p.get("look"), lang)),
            (t("pose", lang), e(POSE.get(p.get("pose"), {}).get(lang, p.get("pose") or "")) if p.get("pose") else ""),
            (t("talk", lang), e(t("talk_e", lang))),
            (t("quests", lang), ", ".join(lk(q["id"]) for q in gives) if gives else ""),
            ("ID", f"<code>{e(pid)}</code>")]
    col = OP.look_color(p.get("look")) or "var(--amber)"
    art = f'<span class="wk-icon wk-ph wk-person" style="--c:{col}">{e(p["name"][:1])}</span>'
    box = infobox(p["name"], art, rows)
    # Donde
    where = []
    if p.get("zone"):
        z = ZONES.get(p["zone"], {})
        txt = t("lives_in", lang, zone=lk(p["zone"]))
        if dname:
            txt += " " + t("in_district", lang, d=e(dname))
        if sign:
            txt += " " + t("by_sign", lang, sign=e(sign)) + (f' <small>({e(sub)})</small>' if sub else "")
        where.append(f"<p>{txt}.</p>")
        if district and district.startswith("district."):
            where.append(map_link(lang, district=district))
        elif z:
            where.append(map_link(lang, zone_id=p["zone"]))
    else:
        where.append(f'<p class="wk-note">{e(t("unplaced", lang))}</p>')
    body = sec("where", t("where_to_find", lang), "".join(where))
    # Lo que dice
    lines = p.get("lines") or []
    note = f'<p class="wk-sub">{e(t("lines_note", lang))}</p>'
    if lines:
        body += sec("lines", t("what_they_say", lang), note + "".join(f'<blockquote class="wk-quote">{L_(x)}</blockquote>' for x in lines))
    dlg = p.get("dialog")
    if dlg:
        nodes = dlg.get("nodes", {})
        tree = ""
        for nid, node in nodes.items():
            opts = "".join(f'<li>{"<a href=" + chr(34) + "#dlg-" + to + chr(34) + ">" if to else ""}{e(lab)}{"</a>" if to else ""}'
                           f'{"" if to else " <small>" + e(t("ends", lang)) + "</small>"}</li>' for lab, to in node.get("options", []))
            tree += f'<div class="wk-dlg" id="dlg-{e(nid)}"><p class="kicker">{e(nid)}{" · " + e(t("start", lang)) if nid == dlg.get("start") else ""}</p><blockquote class="wk-quote">{L_(node["text"])}</blockquote><ul class="wk-opts">{opts}</ul></div>'
        body += sec("dialog", t("conversation", lang), note + tree)
    # Misiones
    if gives:
        q_html = "".join(f'<p>{lk(q["id"])} — {e(t("reward_xp", lang, xp=n(q.get("reward", {}).get("xp", 0), lang)))}</p>' for q in gives)
        body += sec("quests", t("quests", lang), q_html)
    # Servicios
    svc = list(services)
    # Servicios propios del dialogo (2026-10-10, Rask: "weapons (coming soon)").
    # Quien comercia (data/shops) ya muestra su mercaderia en "Comercio": su lista del dialogo puede estar atrasada
    # (Rask todavia dice "drones (not yet)" y los vende desde 2026-10-23), asi que se omite (2026-10-27).
    import wiki_mech as _MX
    for own in ([] if p["id"] in _MX.SHOPS else p.get("own_services", [])):
        key = own.replace("(coming soon)", "").strip()
        label = OWN_SERVICE.get(key, {}).get(lang, key[:1].upper() + key[1:])
        svc.append(f'{e(label)} <span class="tag tag-soon">{e(t("soon", lang))}</span>' if "coming soon" in own else e(label))
    if p.get("zone") == city.get("zone") and district and district.startswith("district."):
        d = next(x for x in city["districts"] if x["id"] == district)
        svc += [service_tag(s, lang) for s in d["services"] if not (s == "service.depot" and any("computers.html" in x for x in services))]
    if svc:
        body += sec("services", t("services", lang), ul(svc) + (f'<p class="wk-note">{e(t("services_note", lang))}</p>' if p.get("zone") == city.get("zone") else ""))
    import wiki_mech as MX
    body += MX.person_trade_section(p, lang)  # lo que vende y compra (data/shops, 2026-10-23)
    # Menciona
    ment = sorted({u_ for x in lines for u_ in mentions(x)} - {url})
    if ment:
        names = [f'<a href="{rel(u_)}">{e(next((en.name for en in REG.values() if en.url == u_), u_))}</a>' for u_ in ment if u_.startswith("wiki/")]
        if names:
            body += sec("mentions", t("mentions", lang), '<p class="wk-see">' + " · ".join(names) + "</p>")
    others = [lk(o["id"]) for o in PEOPLE.values() if o.get("zone") == p.get("zone") and o["id"] != pid]
    body += seealso(lang, others + [f'<a href="people.html">{e(t("people", lang))}</a>'])
    kicker = e(p["role"] or t("person", lang)) + (" · " + e(ZONES[p["zone"]]["name"]) if p.get("zone") in ZONES else "")
    return article(lang, [(t("people", lang), "people.html"), (p["name"], None)], kicker, p["name"], "", box, body, secs_toc(body))


def people_index(lang):
    body = ""
    order = [z["id"] for z in WORLD["zones"]]
    by_zone = {}
    for p in PEOPLE.values():
        by_zone.setdefault(p.get("zone"), []).append(p)
    for zid in sorted(by_zone, key=lambda z: order.index(z) if z in order else 99):
        ps = by_zone[zid]
        rows = []
        for p in sorted(ps, key=lambda x: x["name"]):
            sign, _, district = person_place(p)
            dn = ""
            if district:
                city = WORLD["dustline"]
                d = next((x for x in city["districts"] + city["entrances"] if x["id"] == district), None)
                dn = d["name"][lang] if d else ""
            rows.append([f'<a href="{rel(S.person(p["id"]))}">{e(p["name"])}</a>', e(p["role"] or "—"), e(dn or sign or "—"),
                         OP.look_chip(p.get("look"), lang) or "—",
                         ", ".join(lk(q["id"]) for q in QUESTS if q.get("giver") == p["id"]) or "—"])
        title = ZONES[zid]["name"] if zid in ZONES else t("unplaced_t", lang)
        body += sec("z-" + (S.tail(zid) if zid else "none"), title + f" ({len(ps)})",
                    (f'<p>{lk(zid)}</p>' if zid else "") + table([(t("name", lang), "text"), (t("role", lang), "text"), (t("location", lang), "text"),
                                                                  (t("look", lang), "text"), (t("quests", lang), "text")], rows))
    return article(lang, [(t("people", lang), None)], e(t("category_k", lang)), t("people", lang), e(t("people_lead", lang, n=len(PEOPLE))), "", body, secs_toc(body))


# =================================================================================================================
# Zonas
# =================================================================================================================
ZONE_OF_REGION = {"outpost": "zone.outpost", "threshold": "zone.threshold", "shallows": "zone.shallows", "c3": "zone.excavation_c3",
                  "scarp": "zone.surface_scarp", "saltpan": "zone.surface_saltpan", "frontier": "zone.frontier_road_east",
                  "dustline": "zone.dustline", "cinder": "zone.dragon_lair"}


def zone_page(z, lang):
    zid = z["id"]
    url = S.zone(zid)
    L_ = Linker(url)
    fl = FLOORS.get(zid, {})
    hub = next((h for h in HUBS.get("hubs", []) if h["zone_id"] == zid), None)
    ban = BANNERS.get(zid)
    danger_i = WM.DANGER_ORDER.index(z["danger"])
    meter = '<span class="wm-meter" aria-hidden="true">' + "".join(f'<i class="{"on dg-" + str(danger_i) if i <= danger_i else ""}"></i>' for i in range(5)) + "</span>"
    depth = z.get("depth_m")
    rows = [(t("kind", lang), e(WM.KIND[z["kind"]][lang])),
            (t("biome", lang), f'<i class="sw" style="background:{WM.BIOME_COLOR[z["biome"]]}"></i>{e(WM.BIOME[z["biome"]][lang])}'),
            (t("layer", lang), e(WM.LAYER[z["layer"]][lang])),
            (t("depth", lang), (f"{n(depth, lang)} m" + (" " + e(t("below_surface", lang)) if depth else "")) if depth is not None else "—"),
            (t("map_level", lang), (n(z["level"], lang) + (f' · {e(floor_label(z))}' if floor_label(z) else "")) if "level" in z else "—"),
            (t("tier", lang), f'<a href="experience.html#tiers">T{z["tier"]}</a>'),
            (t("hunting_t", lang), f'<a href="experience.html#hunting-tiers">{WM.hunt_tiers(z)}</a>' if WM.hunt_tiers(z) else ""),
            (t("level_door", lang), f'<a href="experience.html#level-doors">{e(t("level_plus", lang, n=n(WM.level_doors()[zid], lang)))}</a>' if zid in WM.level_doors() else ""),
            (t("danger", lang), meter + e(WM.DANGER[z["danger"]][lang])),
            (t("status", lang), e(WM.STATUS[z["status"]][lang])), (t("region", lang), e(REGIONS[z["region"]]["name"][lang]) if z.get("region") in REGIONS else "—"),
            (t("size", lang), f'{z["size_m"][0]} × {z["size_m"][1]} m' if z.get("size_m") else ""),
            (t("floors", lang), n(z["floors"], lang) if z.get("floors") else ""),
            (t("respawn_hub", lang), f'<a href="death.html#hubs">{e(t("yes", lang))}</a>' if hub else e(t("no", lang))),
            ("ID", f"<code>{e(zid)}</code>")]
    if z["status"] == "playable" and zid not in FLOORS:
        gap(f"{zid} is playable in world_map.json but has no floor in data/starting_region.json.")
    banner = ""
    if ban:
        banner = f'<div class="wk-banner"><b>{e(ban["title"])}</b><span>{e(ban.get("subtitle", ""))}</span><small>{e(ban.get("objective", ""))}</small></div>'
    elif z["status"] == "playable":
        gap(f"{zid} has no banner in data/world/zone_banners.json.")
    box = infobox(z["name"], banner or f'<span class="wk-icon wk-ph">{e(z["name"].replace("The ", "")[:1])}</span>', rows,
                  f'<p class="ib-map">{map_link(lang, zone_id=zid)}</p>')
    import routes as RT
    how = ""
    if z["status"] == "playable" and zid not in (RT.START,):
        path = RT.route(RT.START, zid)
        if path and len(path) > 1:
            # Companion (2026-12-30): the way in, zone by zone, and the route drawn on the map.
            how = (f'<p class="q-route"><b>{e(t("q_route", lang))}</b> {e(RT.route_text(path, lang))}</p>'
                   f'<a class="wk-pin" href="../world.html?to={e(zid)}&amp;from={RT.START}#map">📍 {e(RT.tt("route_map", lang))}</a>')
    body = sec("overview", t("overview", lang), f'<p class="wk-lead2">{L_(z["summary"][lang])}</p>' + how
               + (f'<p class="wk-note">{e(t("zone_planned", lang))}</p>' if z["status"] == "planned" else ""))
    # Capturas actuales de la zona (2026-10-10): las mismas de la pagina Mundo, con su epigrafe.
    zshots = [(x["img"], x["cap"]) for x in TX.REGIONS + TX.SURFACE + TX.EAST if x.get("zone", ZONE_OF_REGION.get(x["id"])) == zid]
    zshots += [m for x in TX.REGIONS + TX.SURFACE + TX.EAST if x.get("zone", ZONE_OF_REGION.get(x["id"])) == zid for m in x.get("more", [])]
    if zshots:
        figs = "".join(f'<figure><a href="../../assets/img/{b}.webp"><img src="../../assets/img/{b}_800.webp" srcset="../../assets/img/{b}_800.webp 800w, ../../assets/img/{b}.webp 1600w" '
                       f'sizes="(max-width: 720px) 100vw, 50vw" alt="{e(c[lang])}" width="800" height="450" loading="lazy" decoding="async"></a><figcaption>{e(c[lang])}</figcaption></figure>'
                       for b, c in zshots)
        body += f'<div class="wyrm-shots">{figs}</div>'
    # Primer viaje
    for r in WORLD.get("routes", []):
        for i, st in enumerate(r.get("steps", [])):
            if st["zone"] == zid:
                body += f'<p class="wk-step"><span>{e(r["name"][lang])} · {e(t("step", lang))} {i + 1}/{len(r["steps"])}</span>{L_(st["text"][lang])}</p>'
    # Salidas
    rows_x = []
    for c in WORLD["connections"]:
        mine = next((x for x in c["ends"] if x["zone"] == zid), None)
        if not mine:
            continue
        other = c["ends"][1] if c["ends"][0] is mine else c["ends"][0]
        o = ZONES[other["zone"]]
        pres = ""
        tr = TRANSITIONS.get(mine.get("transition"))
        if tr and tr.get("presentation"):
            pres = t("pr_" + tr["presentation"], lang)
        elif c.get("elevator") in WM.ELEVATOR_NAME:
            pres = WM.ELEVATOR_NAME[c["elevator"]][lang]
        lock = f' <small>({e(t("locked_until", lang))})</small>' if tr and tr.get("requires_drill_site_cleared") else ""
        if mine.get("transition") in WM.gated_passages():
            lock += f' <small>(<a href="experience.html#level-doors">{e(t("level_plus", lang, n=n(WM.gated_passages()[mine["transition"]], lang)))}</a>)</small>'
        bike = ((e(t("ride_yes", lang)) if rides_through(tr) else e(t("ride_no", lang))) if c["status"] == "playable" else "—")
        rows_x.append([lk(o["id"]), e(WM.CONN[c["kind"]][lang]) + (f" · {e(pres)}" if pres else ""), f'<span class="wk-sign">{e(mine["exit"])}</span>{lock}',
                       e(mine.get("edge", "")), f'<a href="vehicles.html#passages">{bike}</a>' if bike != "—" else bike, e(WM.STATUS[c["status"]][lang])])
    ex = z.get("extraction")
    if ex:
        tr = TRANSITIONS.get(ex.get("transition"))
        rows_x.append([lk(ex["zone"]), e(t("extraction", lang)) + " · " + e(t("pr_lift", lang)) + f' <small>({e(t("one_way", lang))})</small>',
                       f'<span class="wk-sign">{e(ex["exit"])}</span>', "UP", e(t("ride_yes", lang)) if rides_through(tr) else e(t("ride_no", lang)),
                       e(WM.STATUS["playable"][lang])])
    for o in WORLD["zones"]:
        oex = o.get("extraction")
        if oex and oex["zone"] == zid:
            rows_x.append([lk(o["id"]), e(t("extraction", lang)) + f' <small>({e(t("one_way", lang))}, ← {e(floor_label(o) or o["name"])})</small>',
                           f'<span class="wk-sign">{e(oex["exit"])}</span>', "—", "—", e(WM.STATUS[o["status"]][lang])])
    parent = z.get("stack", {}).get("parent")
    below = [o for o in WORLD["zones"] if o.get("stack", {}).get("parent") == zid]
    stack = ""
    if parent:
        stack += f'<p>{e(t("stacked_under", lang))} {lk(parent)}.</p>'
    if below:
        stack += f'<p>{e(t("levels_below", lang))} ' + ", ".join(f'{lk(o["id"])} ({floor_label(o) or n(o.get("level", 0), lang)})' for o in below) + ".</p>"
    body += sec("exits", t("exits", lang), stack + (table([(t("to", lang), "text"), (t("kind", lang), "text"), (t("exit_sign", lang), "text"),
                                                           (t("edge", lang), "text"), (t("bike", lang), "text"), (t("status", lang), "text")], rows_x) if rows_x else ""))
    # Criaturas
    mobs = ZONE_MOBS.get(zid, [])
    if mobs:
        rows_m = [[f'<span class="tn-in">{img(x["mob"], "wk-ticon", 40)}{lk(x["mob"])}</span>', n(x["count"], lang),
                   respawn_text(x, lang),
                   n(MOBS[x["mob"]].get("xp", 0), lang), n(MOBS[x["mob"]]["max_health"], lang)] for x in mobs if x["mob"] in MOBS]
        total = sum(x["count"] for x in mobs if not x.get("rare"))
        body += sec("creatures", t("creatures", lang), f'<p>{e(t("creature_total", lang, n=total))}</p>'
                    + table([(t("creature", lang), "text"), (t("count", lang), "num"), (t("respawn", lang), "text"), (t("xp", lang), "num"), (t("hp", lang), "num")], rows_m))
    # Gente
    ppl = [p for p in PEOPLE.values() if p.get("zone") == zid]
    if ppl:
        cards = ""
        for p in sorted(ppl, key=lambda x: x["name"]):
            sign, _, _ = person_place(p)
            col = OP.look_color(p.get("look")) or "var(--amber)"
            cards += (f'<a class="wk-card" href="{rel(S.person(p["id"]))}"><span class="wk-cicon wk-ph wk-person" style="--c:{col}">{e(p["name"][:1])}</span>'
                      f'<span><b>{e(p["name"])}</b><small>{e(" · ".join(x for x in (p["role"], sign) if x) or "—")}</small></span></a>')
        body += sec("people", t("people", lang), f'<div class="wk-cards">{cards}</div>')
    # Distritos de Dustline
    city = WORLD.get("dustline")
    if city and city.get("zone") == zid:
        body += districts_html(city, lang, L_)
    # Recursos
    sites = DRILL.get(zid, [])
    if sites:
        agg = {}
        for s in sites:
            y = s.get("yield")
            key = (s["content_id"], y["item_id"] if y else None, y.get("quantity", 1) if y else 0, s.get("reveal_discovery_id"))
            agg[key] = agg.get(key, 0) + 1
        rows_r = []
        for (mat, yi, q, disc), cnt in agg.items():
            res = f'{lk(yi)} ×{n(q, lang)}' if yi else (e(t("reveals", lang)) + " " + e(DISCS[disc]["display_name"]) if disc in DISCS else "—")
            rows_r.append([lk(mat), n(cnt, lang), res])
        body += sec("resources", t("drill_sites", lang), f'<p>{e(t("drill_hint", lang))} <a href="{rel(S.item("item.tool.big_daddy_drill"))}">Big Daddy Drill</a>.</p>'
                    + table([(t("material", lang), "text"), (t("sites", lang), "num"), (t("yield", lang), "text")], rows_r))
    agg = {}
    for x in REGION.get("entities", []):
        if x["zone_id"] == zid and x["entity_type"] == 4:
            agg[x["content_id"]] = agg.get(x["content_id"], 0) + x.get("quantity", 1)
    if agg:
        body += sec("finds", t("finds", lang), ul([f'{img(i, "wk-ticon", 40)}{lk(i)} ×{n(q, lang)}' for i, q in agg.items()], "wk-list wk-items"))
    comps = fl.get("computers", [])
    if comps:
        body += sec("computers", t("computers", lang), ul([f'<a href="computers.html">{e(t("bank_booth", lang))}</a> <code>{e(c["id"])}</code> · '
                                                            f'<a href="currency.html#bank">{e(t("bank_t", lang))}</a>' for c in comps]))
    stations = [st for st in FUEL_STATIONS if st["zone_id"] == zid]
    if stations:
        body += sec("fuel", t("station_t", lang), ul([f'<b>{e(st["name"])}</b> · {station_prices(st, lang)} · '
                                                      f'<a href="fuel.html">{e(t("pump_computer", lang))}</a> <code>{e(st["id"])}</code>' for st in stations]))
    discs = [d for d in REGION.get("discoveries", []) if d["zone_id"] == zid]
    if discs:
        body += sec("discoveries", t("discoveries", lang), ul([f'<b>{e(DISCS[d["content_id"]]["display_name"])}</b> — {e(t("hidden_disc", lang))}' for d in discs if d["content_id"] in DISCS]))
    signs = zone_signs(zid)
    if signs:
        body += sec("signs", t("signs", lang), '<div class="wk-signs">' + "".join(
            f'<span class="wk-sign"><b>{e(a)}</b>{"<small>" + e(b) + "</small>" if b else ""}</span>' for _, _, a, b in signs) + "</div>")
    who = MENTIONED_BY.get(url, [])
    if who:
        body += sec("mentioned", t("mentioned_by", lang), '<p class="wk-see">' + " · ".join(lk(p) for p in who) + "</p>")
    nb = []
    for c in WORLD["connections"]:
        ids = [x["zone"] for x in c["ends"]]
        if zid in ids:
            nb += [lk(x) for x in ids if x != zid]
    body += seealso(lang, list(dict.fromkeys(nb)) + [f'<a href="zones.html">{e(t("zones", lang))}</a>', f'<a href="../world.html?zone={zid}#map">{e(t("world_map", lang))}</a>'])
    kicker = e(WM.KIND[z["kind"]][lang]) + " · " + e(WM.LAYER[z["layer"]][lang]) + (" · " + e(z["subtitle"][lang]) if z.get("subtitle") else "") + tag_status(z["status"] == "planned", lang)
    return article(lang, [(t("zones", lang), "zones.html"), (z["name"], None)], kicker, z["name"], "", box, body, secs_toc(body))


def districts_html(city, lang, L_):
    out = ""
    by_d = {}
    for p in PEOPLE.values():
        if p.get("zone") == city["zone"]:
            _, _, d = person_place(p)
            by_d.setdefault(d, []).append(p)
    for d in city["districts"] + city["entrances"]:
        svc = [service_tag(s, lang) for s in d.get("services", [])]
        lms = [lm for lm in city["landmarks"] if lm["id"] in d.get("landmarks", []) or lm.get("district") == d["id"]]
        lm_html = "".join(f'<p class="wk-lm"><b>{e(lm["name"][lang])}</b> — {L_(lm["note"][lang])}</p>' for lm in lms)
        ppl = ", ".join(f'<a href="{rel(S.person(p["id"]))}">{e(p["name"])}</a>' for p in sorted(by_d.get(d["id"], []), key=lambda x: x["name"]))
        num = f'<span class="wk-dnum">{e(d.get("number", "→"))}</span>'
        out += (f'<article class="wk-district" id="{S.district_anchor(d["id"])}">{num}<div><h3>{e(d["name"][lang])}</h3><p>{L_(d["purpose"][lang])}</p>'
                + (ul(svc) if svc else "") + lm_html + (f'<p class="wk-sub">{e(t("people", lang))}: {ppl}</p>' if ppl else "")
                + (f'<p>{map_link(lang, district=d["id"])}</p>' if d["id"].startswith("district.") else "") + "</div></article>")
    loose = by_d.get(None, [])
    if loose:
        out += f'<p class="wk-sub">{e(t("streets", lang))}: ' + ", ".join(f'<a href="{rel(S.person(p["id"]))}">{e(p["name"])}</a>' for p in loose) + "</p>"
    return sec("districts", t("districts", lang), f'<p>{e(t("services_note", lang))}</p>' + out)


def zones_index(lang):
    body = ""
    for status in ("playable", "planned"):
        rows = []
        for z in sorted((z for z in WORLD["zones"] if z["status"] == status), key=lambda z: (z["tier"], z["name"])):
            rows.append([f'<a href="{rel(S.zone(z["id"]))}">{e(z["name"])}</a>', e(WM.KIND[z["kind"]][lang]),
                         f'<i class="sw" style="background:{WM.BIOME_COLOR[z["biome"]]}"></i>{e(WM.BIOME[z["biome"]][lang])}',
                         e(WM.LAYER[z["layer"]][lang]), n(z.get("depth_m", 0), lang), f'T{z["tier"]}',
                         f'<span data-v="{WM.DANGER_ORDER.index(z["danger"])}">{e(WM.DANGER[z["danger"]][lang])}</span>',
                         n(sum(x["count"] for x in ZONE_MOBS.get(z["id"], []) if not x.get("rare")), lang), n(len([p for p in PEOPLE.values() if p.get("zone") == z["id"]]), lang)])
        body += sec(status, t("zones_" + status, lang), table([(t("name", lang), "text"), (t("kind", lang), "text"), (t("biome", lang), "text"),
                                                              (t("layer", lang), "text"), (t("depth", lang) + " (m)", "num"), (t("tier", lang), "text"),
                                                              (t("danger", lang), "text"), (t("creatures", lang), "num"), (t("people", lang), "num")], rows))
    body += f'<p><a class="btn" href="../world.html#map">{e(t("world_map", lang))}</a></p>'
    return article(lang, [(t("zones", lang), None)], e(t("category_k", lang)), t("zones", lang), e(t("zones_lead", lang)), "", body, secs_toc(body))


# =================================================================================================================
# Materiales (puntos de perforacion)
# =================================================================================================================
def regrow(m, lang):
    """Mineral respawn (0.12.0): the material's "respawn" range in minutes, else never."""
    r = m.get("respawn")
    if not r:
        return t("regrow_never", lang)
    a, b = r["min_seconds"] / 60, r["max_seconds"] / 60
    return f'{n(a, lang, 0)}–{n(b, lang, 0)} min'


DRILL_RULES = G.parse("drill_system.gd") if os.path.exists(os.path.join(ROOT, "data", "rules", "drill_system.gd")) else {}


def drills():
    """Every drill (an item with drill_power), weakest first."""
    return sorted((i for i in ITEMS.values() if i.get("properties", {}).get("drill_power") and not i.get("planned")),
                  key=lambda i: i["properties"]["drill_power"])


def drill_need(m):
    """DrillSystem.required_power: max(1, floor(hardness / HARDNESS_PER_POWER))."""
    return max(1, math.floor(m["hardness"] / DRILL_RULES.get("HARDNESS_PER_POWER", 1.5)))


def drill_seconds(m, d):
    """DrillSystem.seconds_to_break: durability / (power per second x effectiveness / hardness x speed factor)."""
    p = d["properties"]["drill_power"]
    f = DRILL_RULES.get("UNDERPOWERED_FACTOR", 0.35) if p + 0.001 < drill_need(m) else 1 + DRILL_RULES.get("POWER_BONUS_PER_STEP", 0.25) * max(0, p - 1)
    return m["durability"] / (DRILL_RULES.get("DRILL_POWER_PER_SECOND", 20.0) * m["drill_effectiveness"] / m["hardness"] * f)


def material_page(m, lang):
    mid = m["id"]
    url = S.material(mid)
    effort = m["durability"] / m["drill_effectiveness"]
    rows = [(t("hardness", lang), n(m["hardness"], lang)), (t("durability", lang), n(m["durability"], lang)),
            (t("drill_eff", lang), pct(m["drill_effectiveness"], lang)), (t("effort", lang), n(effort, lang, 0)),
            (t("regrows", lang), e(regrow(m, lang))),
            (t("disc_cat", lang), e(m.get("discovery_category", "").split(".")[-1].replace("_", " "))), ("ID", f"<code>{e(mid)}</code>")]
    if m.get("geode"):
        rows.insert(-1, (t("geode_k", lang), f'{lk(m["geode"]["item"])} {pct(m["geode"].get("chance", 0), lang)}'))
    # Drill power (0.13.1, DrillSystem): the power a face needs for full speed, and each drill's time on a fresh face.
    need = drill_need(m)
    rows.insert(4, (t("power_need", lang), n(need, lang)))
    for k, d in enumerate(drills()):
        rows.insert(5 + k, (t("break_with", lang, d=d["display_name"]), f'{n(drill_seconds(m, d), lang, 0)} s'))
    box = infobox(m["display_name"], f'<span class="wk-icon wk-ph">{e(m["display_name"][:1])}</span>', rows)
    slow = ""
    if need > 1:
        weak = [d for d in drills() if d.get("properties", {}).get("drill_power", 0) + 0.001 < need]
        strong = [d for d in drills() if d.get("properties", {}).get("drill_power", 0) + 0.001 >= need]
        slow = " " + t("power_slow", lang, p=n(need, lang), f=pct(DRILL_RULES.get("UNDERPOWERED_FACTOR", 0.35), lang),
                       weak=", ".join(d["display_name"] for d in weak) or "—", strong=", ".join(d["display_name"] for d in strong) or "—")
    body = sec("about", t("about", lang), f'<p>{e(t("mat_lead", lang, eff=n(effort, lang, 0)) + slow)}</p>')
    rows_s = []
    for zid, sites in DRILL.items():
        for s in sites:
            if s["content_id"] != mid:
                continue
            y = s.get("yield")
            res = f'{lk(y["item_id"])} ×{n(y.get("quantity", 1), lang)}' if y else (e(t("reveals", lang)) + " " + e(DISCS.get(s.get("reveal_discovery_id"), {}).get("display_name", "—")))
            rows_s.append([lk(zid), res])
    body += sec("sites", t("drill_sites", lang), table([(t("zone", lang), "text"), (t("yield", lang), "text")], rows_s) if rows_s else f'<p class="wk-note">{e(t("no_sites", lang))}</p>')
    body += seealso(lang, [lk(o) for o in MATS if o != mid] + [f'<a href="../resources.html#rock">{e(t("rock_table", lang))}</a>', lk("item.tool.big_daddy_drill")])
    return article(lang, [(t("geology", lang), "geology.html"), (m["display_name"], None)], e(t("material", lang)), m["display_name"], "", box, body, secs_toc(body))


def geology_index(lang):
    rows = []
    for m in sorted(MATS.values(), key=lambda m: m["durability"] / m["drill_effectiveness"]):
        cnt = sum(1 for s in sum(DRILL.values(), []) if s["content_id"] == m["id"])
        ys = sorted({s["yield"]["item_id"] for s in sum(DRILL.values(), []) if s["content_id"] == m["id"] and s.get("yield")})
        rows.append([f'<a href="{rel(S.material(m["id"]))}">{e(m["display_name"])}</a>', n(m["hardness"], lang), n(m["durability"], lang),
                     pct(m["drill_effectiveness"], lang), n(m["durability"] / m["drill_effectiveness"], lang, 0), n(drill_need(m), lang), n(cnt, lang), ", ".join(lk(y) for y in ys) or "—"])
    body = sec("materials", t("materials", lang), table([(t("material", lang), "text"), (t("hardness", lang), "num"), (t("durability", lang), "num"),
                                                         (t("drill_eff", lang), "num"), (t("effort", lang), "num"), (t("power_need", lang), "num"), (t("sites", lang), "num"), (t("yield", lang), "text")], rows)
                + f'<p class="note">{e(t("power_note", lang, h=n(DRILL_RULES.get("HARDNESS_PER_POWER", 1.5), lang), f=pct(DRILL_RULES.get("UNDERPOWERED_FACTOR", 0.35), lang), b=pct(DRILL_RULES.get("POWER_BONUS_PER_STEP", 0.25), lang)))}</p>')
    drows = []
    placed = {d["content_id"]: d["zone_id"] for d in REGION.get("discoveries", [])}
    for d in DISCS.values():
        drows.append([e(d["display_name"]), e(d.get("category", "").split(".")[-1].replace("_", " ")), lk(placed[d["id"]]) if d["id"] in placed else e(t("not_placed_short", lang))])
    rg = [[f'<a href="{rel(S.material(m["id"]))}">{e(m["display_name"])}</a>', e(regrow(m, lang))]
          for m in sorted(MATS.values(), key=lambda m: (m.get("respawn") or {}).get("min_seconds", 10 ** 9))]
    body += sec("regrowth", t("regrow_t", lang), f'<p>{e(t("regrow_lead", lang))}</p>'
                + table([(t("material", lang), "text"), (t("regrows", lang), "text")], rg, sortable=False))
    body += sec("discoveries", t("discoveries", lang), f'<p>{e(t("disc_lead", lang))}</p>' + table([(t("name", lang), "text"), (t("category", lang), "text"), (t("zone", lang), "text")], drows))
    return article(lang, [(t("geology", lang), None)], e(t("category_k", lang)), t("geology", lang), e(t("geology_lead", lang)), "", body, secs_toc(body))


# =================================================================================================================
# Misiones
# =================================================================================================================
def goal_html(goal, lang):
    gt = goal.get("type")
    if gt == "open_container":
        return t("g_open", lang) + " " + ", ".join(lk(x) for x in goal.get("targets", []))
    if gt == "equip_slot":
        return t("g_equip", lang) + " " + ", ".join(e(SLOTS.get(s, {}).get(lang, s)) for s in goal.get("slots", []))
    if gt == "light_on":
        return t("g_light", lang)
    if gt == "talk_to":
        return t("g_talk", lang) + " " + lk(goal.get("target"))
    if gt == "enter_zone":
        return t("g_enter", lang) + " " + lk(goal.get("target"))
    if gt == "call_out":
        return t("g_call_out", lang, url="excavations.html") + (" " + lk(goal["target"]) if goal.get("target") else "")
    if gt == "kill":
        targets = goal.get("targets") or ([goal["target"]] if goal.get("target") else [])
        return t("g_kill", lang, n=n(goal.get("count", 1), lang)) + " " + (" " + t("or", lang) + " ").join(lk(x) for x in targets)
    if gt == "checklist":
        return t("g_check", lang) + " " + " · ".join(e(x.get("label", "")) for x in goal.get("items", []))
    if gt == "drill":
        return t("g_drill", lang) + " " + lk(goal.get("zone"))
    if gt == "deliver":
        return (t("g_deliver", lang, n=n(goal.get("count", 1), lang), who=lk(goal.get("target")))
                + " " + (" " + t("or", lang) + " ").join(lk(x) for x in goal.get("items", [])))
    if gt == "tune":
        st = next((x for x in (jload("wayfarer/radio.json") or {}).get("stations", []) if x["id"] == goal.get("target")), None)
        return t("g_tune", lang, url="radio.html#stations") + " " + (e(f'{st["name"]} · {n(st["khz"] / 1000, lang, 2)} MHz') if st else e(goal.get("target", "")))
    if gt == "assay":
        return t("g_assay", lang, url="assay.html")
    if gt == "reach":
        hrs = goal.get("hours")
        return (t("g_reach", lang) + " " + lk(goal.get("zone"))
                + (" " + e(t("g_hours", lang, a=hrs[0], b=hrs[1])) if hrs else ""))
    if gt == "read_item":
        return t("g_read", lang) + " " + lk(goal.get("target"))
    if gt == "equip":
        return t("g_equip_bar", lang) + " " + ", ".join(e(SLOTS.get(s, {}).get(lang, s)) for s in goal.get("slots", []))
    if gt == "level":
        return e(t("g_level", lang, n=n(goal.get("min", 1), lang)))
    if gt == "any_of":
        return t("g_any", lang) + " " + " · ".join(f'<b>{e(o.get("label", ""))}</b> ({goal_html(o.get("goal", {}), lang)})'
                                                  for o in goal.get("options", []))
    return e(gt or "—")


def quest_page(q, lang):
    """A quest as a checklist (companion plan, 2026-12-30): answer first (reward, giver, repeat), then the steps with a
    checkbox each (progress kept in the browser, site.js), the objective and the map link always shown, and the "how"
    (route, the giver's lines, replies) in a DATOS CLASIFICADOS spoiler panel, closed unless "show spoilers always"."""
    import answers as AN
    import routes as RT
    url = S.quest(q["id"])
    L_ = Linker(url)
    giver = PEOPLE.get(q.get("giver"))
    xp = q.get("reward", {}).get("xp", 0)
    rows = [(t("giver", lang), lk(q.get("giver")) if giver else e(q.get("giver", "—"))),
            (t("zone", lang), lk(giver["zone"]) if giver and giver.get("zone") else "—"),
            (t("steps", lang), n(len(q["steps"]), lang)),
            (t("reward", lang), f'{n(xp, lang)} XP' + "".join(f' + {lk(ri["item"])}' for ri in q.get("reward_items", []))),
            ("ID", f'<code>{e(q["id"])}</code>')]
    if q.get("repeatable"):
        rows.insert(-1, (t("repeats", lang), t("every_h", lang, h=n(round(q["repeatable"].get("cooldown_seconds", 0) / 3600, 1), lang))))
    if giver is None:
        gap(f"{q['id']} giver {q.get('giver')} is not placed anywhere.")
    box = infobox(quest_title(q), "", rows, lang=lang)
    steps = ""
    es_old = QUEST_ES.get(q["id"], {})
    start = (giver or {}).get("zone") or RT.START
    for i, st in enumerate(q["steps"]):
        obj = st["objective"] if (lang == "en" or st.get("_tr_objective")) else es_old.get(st["id"], st["objective"])
        hl = st.get("highlight", {})
        hl_txt = (t("hl_sign", lang, s=hl["sign"]) if hl.get("sign") else (t("hl_npc", lang, p=REG[hl["npc"]].name) if hl.get("npc") in REG else ""))
        zs = RT.step_zones(st, sys.modules[__name__])
        pin = (f'<a class="wk-pin" href="../world.html?quest={e(q["id"])}&amp;step={i + 1}#map">📍 {e(t("q_map", lang))}</a>' if zs else "")
        secret = ""
        if zs:
            path = RT.nearest(start, zs)
            if path and len(path) > 1:
                secret += f'<p class="q-route"><b>{e(t("q_route", lang))}</b> {e(RT.route_text(path, lang))}</p>'
        if st.get("lines"):
            secret += f'<blockquote class="wk-quote">{L_(st["lines"])}</blockquote>'
        if st.get("reply"):
            secret += f'<p class="wk-opts-inline"><span>“{e(st["reply"])}”</span></p>'
        if (st.get("grant") or {}).get("items"):
            secret += (f'<p class="wk-sub">{e(t("g_grant", lang))}: '
                       + ", ".join(f'{lk(gi["item"])} ×{n(gi.get("quantity", 1), lang)}' for gi in st["grant"]["items"]) + "</p>")
        spoiler = (f'<details class="spoiler"><summary><span>{e(t("q_secret", lang))}</span><small>{e(t("q_tap", lang))}</small></summary>'
                   f'<div class="spoiler-in">{secret}</div></details>') if secret else ""
        steps += (f'<li class="qstep" data-step="{e(st["id"])}"><label class="qcheck"><input type="checkbox" aria-label="{e(t("q_done", lang))}">'
                  f'<span class="qnum">{i + 1}</span><b>{e(obj)}</b></label>'
                  f'<div class="qbody"><p class="wk-sub">{goal_html(st.get("goal", {}), lang)}{" · " + e(hl_txt) if hl_txt else ""}</p>{pin}{spoiler}</div></li>')
    bar = (f'<div class="qbar"><span class="qcount" data-of="{len(q["steps"])}">{e(t("steps", lang))} <b>0</b> / {n(len(q["steps"]), lang)}</span>'
           f'<label class="qalways"><input type="checkbox" data-spoilers-always> {e(t("q_always", lang))}</label>'
           f'<button type="button" class="qreset" hidden>{e(t("q_reset", lang))}</button></div>')
    body = sec("steps", t("steps", lang), bar + f'<ol class="qsteps" data-quest="{e(q["id"])}">{steps}</ol>'
               + f'<p class="wk-sub">{e(t("q_saved", lang))}</p>')
    rw = f'<p>{t("reward_line", lang, xp=n(xp, lang), pct=pct(xp / max(1, G.xp_to_next(1)), lang))}</p>'
    grants = [gi for st in q["steps"] for gi in (st.get("grant") or {}).get("items", [])]
    if q.get("reward_items") or grants:
        rw += ul([f'{img(ri["item"], "wk-ticon", 40)}{lk(ri["item"])} ×{n(ri.get("quantity", 1), lang)}' for ri in q.get("reward_items", []) + grants], "wk-list wk-items")
    if q.get("repeatable"):
        rw += f'<p>{t("repeat_line", lang, h=n(round(q["repeatable"].get("cooldown_seconds", 0) / 3600, 1), lang))}</p>'
    if any(st.get("goal", {}).get("type") == "kill" for st in q["steps"]):
        rw += f'<p class="wk-note">{t("party_kill_note", lang, m=n(CONST.get("SHARE_RANGE", 30), lang), url="party.html")}</p>'
    body += sec("rewards", t("rewards", lang), rw)
    off = q.get("offer", {})
    who = REG[q["giver"]].name if q.get("giver") in REG else ""
    body += sec("offer", t("offer", lang),
                f'<details class="wk-lore"><summary>{e(t("q_says", lang, who=who))} <small>{e(t("q_archive", lang))}</small></summary>'
                f'<blockquote class="wk-quote">{L_(off.get("text", ""))}</blockquote>'
                f'<p class="wk-opts-inline"><span>“{e(off.get("accept", ""))}”</span> / <span>“{e(off.get("decline", ""))}”</span></p></details>')
    first = [lk("item.container.gear_crate"), lk("item.container.chip_case"), lk("zone.threshold")] if q["id"] == "quest.newcomer_kit" else []
    more = [f'<a href="assay.html">{e(t("m_assay", lang))}</a>'] if any(st.get("goal", {}).get("type") == "assay" for st in q["steps"]) else []
    more += [f'<a href="radio.html">{e(t("m_radio", lang))}</a>'] if any(st.get("goal", {}).get("type") == "tune" for st in q["steps"]) else []
    body += seealso(lang, [lk(q.get("giver"))] + first + more + [f'<a href="quests.html">{e(t("quests", lang))}</a>'])
    kicker = e(t("quest", lang)) + (" · " + e(t("every_h", lang, h=n(round(q["repeatable"].get("cooldown_seconds", 0) / 3600, 1), lang))) if q.get("repeatable") else "")
    return article(lang, [(t("quests", lang), "quests.html"), (quest_title(q), None)], kicker, quest_title(q), AN.quest_answer(q, lang), box, body,
                   [("details", t("details", lang))] + secs_toc(body))


def quests_index(lang):
    rows = [[lk(q["id"]), lk(q.get("giver")), lk(PEOPLE[q["giver"]]["zone"]) if q.get("giver") in PEOPLE and PEOPLE[q["giver"]].get("zone") else "—",
             n(len(q["steps"]), lang), n(q.get("reward", {}).get("xp", 0), lang)] for q in QUESTS]
    more = ("Filters, levels, rewards and your progress: the <a href=\"../quests.html\">Quests page</a>." if lang == "en"
            else "Filtros, niveles, premios y tu progreso: la <a href=\"../quests.html\">página de Misiones</a>.")
    body = f'<p class="note">{more}</p>' + sec("list", t("quests", lang), table([(t("quest", lang), "text"), (t("giver", lang), "text"), (t("zone", lang), "text"),
                                                 (t("steps", lang), "num"), (t("reward", lang) + " (XP)", "num")], rows))
    return article(lang, [(t("quests", lang), None)], e(t("category_k", lang)), t("quests", lang), e(t("quests_lead", lang)), "", body, secs_toc(body))


# =================================================================================================================
# Mecanicas
# =================================================================================================================
def mech_article(lang, slug, lead, body, box=""):
    return article(lang, [(t("mechanics", lang), "index.html#mechanics"), (t(MECH[slug], lang), None)], e(t("mechanics", lang)),
                   t(MECH[slug], lang), e(lead), box, body, secs_toc(body))


def page_experience(lang):
    num_, den = G.RPG.get("XP_CURVE_NUMERATOR", 50), G.RPG.get("XP_CURVE_DENOMINATOR", 3)
    body = sec("curve", t("xp_curve", lang),
               f'<p class="eq">total_xp(L) = {num_}/{den} · (L³ − 6L² + 17L − 12)</p><p>{e(t("xp_curve_lead", lang, limit=n(G.RPG.get("LEVEL_LIMIT", 65535), lang)))}</p>'
               f'<p>{e(t("xp_popup", lang))}</p>')
    calc = f"""<div class="panel wk-calc" id="xpcalc" data-num="{num_}" data-den="{den}" data-lang="{lang}">
<label>{e(t("level", lang))} <input type="number" id="xp-l" min="1" max="65535" value="10" inputmode="numeric"></label>
<p class="wk-calc-out"><span><b id="xp-tot">—</b><small>{e(t("total_xp", lang))}</small></span><span><b id="xp-next">—</b><small>{e(t("xp_next", lang))}</small></span></p>
<label>{e(t("have_xp", lang))} <input type="number" id="xp-x" min="0" value="5000" inputmode="numeric"></label>
<p class="wk-calc-out"><span><b id="xp-lv">—</b><small>{e(t("level", lang))}</small></span><span><b id="xp-pct">—</b><small>{e(t("progress", lang))}</small></span></p>
</div>"""
    body += sec("calculator", t("xp_calc", lang), calc)
    levels = list(range(1, 21)) + [25, 30, 35, 40, 50, 60, 70, 80, 90, 100]
    rows = [[n(lv, lang), n(G.total_xp(lv), lang), n(G.xp_to_next(lv), lang), f'T{min(6, (lv - 1) // 7 + 1)}'] for lv in levels]
    body += sec("table", t("xp_table", lang), table([(t("level", lang), "num"), (t("total_xp", lang), "num"), (t("xp_next", lang), "num"), (t("tier", lang), "text")], rows))
    krows = []
    for m in sorted(MOBS.values(), key=lambda m: m.get("xp", 0)):
        xp = m.get("xp", G.RPG.get("XP_PER_NPC_KILL", 35))
        krows.append([lk(m["id"]), n(xp, lang), n(math.ceil(G.total_xp(2) / xp), lang), n(math.ceil(G.total_xp(10) / xp), lang),
                      n(math.ceil(G.total_xp(20) / xp), lang), n(math.ceil(G.total_xp(40) / xp), lang)])
    for q in QUESTS:
        krows.append([lk(q["id"]) + f' <small>({e(t("quest", lang))})</small>', n(q.get("reward", {}).get("xp", 0), lang), "—", "—", "—", "—"])
    body += sec("kill-xp", t("kill_xp", lang), f'<p>{e(t("kill_xp_lead", lang))}</p>'
                + table([(t("source", lang), "text"), (t("xp", lang), "num"), (t("kills_to", lang, l=2), "num"), (t("kills_to", lang, l=10), "num"),
                         (t("kills_to", lang, l=20), "num"), (t("kills_to", lang, l=40), "num")], krows))
    tiers = G.RPG.get("GEAR_TIER_MIN_LEVELS", [])
    trows = [[f"T{i + 1}", n(lv, lang), ", ".join(lk(it["id"]) for it in ITEMS.values() if it.get("gear_tier") == i + 1 and not it.get("planned")) or "—"]
             for i, lv in enumerate(tiers)]
    body += sec("tiers", t("gear_tiers", lang), f'<p>{e(t("tiers_lead", lang))}</p>' + table([(t("tier", lang), "text"), (t("from_level", lang), "num"), (t("items", lang), "text")], trows, sortable=False))
    # 0.13.0: hunting tiers (the T badge, a colour against your level, never a level range) and level doors.
    shades = "".join(f'<li><span class="htier sh-{k}">T3</span>{e(t("shade_" + k, lang))}</li>' for k in ("grey", "green", "yellow", "orange", "red"))
    hz = [[lk(z["id"]), f'<span class="htier">{WM.hunt_tiers(z)}</span>'] for z in sorted([z for z in WORLD["zones"] if (z.get("hunting") or {}).get("tiers")], key=lambda z: (z["hunting"]["tiers"][1], z["hunting"]["tiers"][0], z["name"]))
          if z.get("status") == "playable" and WM.hunt_tiers(z)]
    body += sec("hunting-tiers", t("hunting_tiers_t", lang), f'<p>{e(t("hunt_lead", lang))}</p><ul class="htier-key">{shades}</ul>'
                + f'<p>{e(t("hunt_zones", lang))}</p>' + table([(t("zone", lang), "text"), (t("hunting_t", lang), "text")], hz))
    doors = WM.level_doors()
    drows = [[lk(zid), e(t("level_plus", lang, n=n(lv, lang)))] for zid, lv in sorted(doors.items(), key=lambda x: (x[1], ZONES[x[0]]["name"] if x[0] in ZONES else x[0]))]
    body += sec("level-doors", t("level_doors_t", lang), f'<p>{e(t("doors_lead", lang))}</p>' + table([(t("zone", lang), "text"), (t("level_door", lang), "text")], drows, sortable=False))
    per_lvl = G.SKILLS.get("DAMAGE_PER_CHARACTER_LEVEL", 0.006)
    b = OP.body()  # 0.10.0: one body for every operator (RpgRules)
    crow = [[e(t("health", lang)), n(b["health"], lang), "+" + n(b["health_lvl"], lang), n(b["health"] + b["health_lvl"] * 19, lang)],
            [e(t("carry", lang)), n(b["carry"], lang) + " kg", "+" + n(b["carry_lvl"], lang) + " kg", n(b["carry"] + b["carry_lvl"] * 19, lang) + " kg"]]
    body += sec("per-level", t("per_level_t", lang), f'<p>{e(t("per_level_lead", lang, p=pct(per_lvl, lang, 1)))}</p>'
                + table([("", "text"), (t("at_level", lang, l=1), "text"), (t("per_level", lang), "text"), (t("at_level", lang, l=20), "text")], crow, sortable=False))
    body += seealso(lang, [f'<a href="death.html">{e(t("m_death", lang))}</a>', f'<a href="skills.html">{e(t("m_skills", lang))}</a>', f'<a href="creatures.html">{e(t("creatures", lang))}</a>'])
    return mech_article(lang, "experience", t("xp_lead", lang), body)


COVER_T = {
    "t": L("Cover (death insurance)", "Cobertura (seguro ante la muerte)"),
    "lead": L("From level {lv}, cover lowers what a death takes. Below level {lv}, every death counts as fully covered, free.",
              "Desde el nivel {lv}, la cobertura baja lo que te quita una muerte. Debajo del nivel {lv}, toda muerte cuenta como cubierta, gratis."),
    "lapse": L("Every policy and the blessing end when you die. Buy them again before the next hunt.",
               "Cada póliza y la bendición se terminan al morir. Volvé a comprarlas antes de la próxima cacería."),
    "n": L("Policies", "Pólizas"), "xp": L("XP lost", "XP perdida"), "sk": L("Weapon skill lost", "Habilidad de arma perdida"),
    "policy": L("Cover policy: one of up to {n}. Sold by {who}.", "Póliza de cobertura: una de hasta {n}. La vende {who}."),
    "tag": L("Salvage tag: one use. No random extra drops, and your remains stay yours for {m} minutes. The backpack still drops.",
             "Etiqueta de rescate: un solo uso. Sin objetos extra al azar, y tus restos quedan para vos {m} minutos. La mochila igual cae."),
    "bless": L("The Ash Saint's blessing: counts as one policy. Sold at the shrine by {who}. It ends after {h} hours played.",
               "La bendición del Ash Saint: cuenta como una póliza. Se compra en el santuario, con {who}. Se termina a las {h} horas de juego."),
    "vow": L("Seed vow: counts as one policy and survives your first death. Sold in Verdant Reach after {q}.",
             "Voto de semilla: cuenta como una póliza y aguanta tu primera muerte. Se vende en Verdant Reach después de {q}."),
    "price": L("A policy costs about {a} at level {la} and {b} at level {lb}. The others are priced from it.",
               "Una póliza cuesta cerca de {a} al nivel {la} y {b} al nivel {lb}. Lo demás se calcula a partir de eso."),
}


def cover_section(lang):
    """Death cover (0.17.0) from the synced data/progression/cover.json: Vantage Assurance's policies, the salvage tag,
    the Ash Saint's blessing and the seed vow."""
    c = jload("progression/cover.json")
    if not c:
        return ""
    T_ = lambda k, **kw: COVER_T[k][lang].format(**kw) if kw else COVER_T[k][lang]  # noqa: E731
    lv = c.get("free_below_level", 8)
    rows = [[n(i, lang), pct(c["xp_loss"][i], lang), pct(c["skill_loss"][i], lang)] for i in range(len(c.get("xp_loss", [])))]
    pr = c.get("policy_price", [])
    items = [T_("policy", n=c.get("max_policies", 3), who=lk("npc.dustline_vantage_clerk")),
             e(T_("tag", m=n(round(c.get("tag_lock_seconds", 600) / 60), lang))),
             T_("bless", who=lk("npc.warrens_ash_saint"), h=n(round(c.get("blessing_play_seconds", 86400) / 3600), lang))]
    vow = next((o for o in c.get("offers", []) if o.get("kind") == "vow"), None)
    if vow and vow.get("requires_quest"):
        items.append(T_("vow", q=lk(vow["requires_quest"])))
    body = f'<p>{e(T_("lead", lv=lv))}</p>' + ul(items, "wk-list")
    if len(pr) >= 2:
        body += f'<p>{e(T_("price", a="$" + n(pr[0][1], lang), la=pr[0][0], b="$" + n(pr[-1][1], lang), lb=pr[-1][0]))}</p>'
    body += table([(T_("n"), "num"), (T_("xp"), "num"), (T_("sk"), "num")], rows, sortable=False)
    body += f'<p class="wk-note">{e(T_("lapse"))}</p>'
    return sec("cover", T_("t"), body)


def page_death(lang):
    D = G.DEATH
    xl, sl = D.get("XP_LOSS_FRACTION", 0.1), D.get("SKILL_XP_LOSS_FRACTION", 0.05)
    p1, p2 = D.get("EXTRA_DROP_CHANCE", 0.5), D.get("SECOND_DROP_CHANCE", 0.25)
    slots = D.get("EXTRA_DROP_SLOTS", [])
    all_slots = ["head", "chest", "arms", "legs", "boots", "primary_weapon", "secondary_weapon", "tool_special", "backpack", "battery", "light"]
    protected = [s for s in all_slots if s not in slots and s != "backpack"]
    remains = ITEMS.get(D.get("REMAINS_ITEM_ID"), {})
    lis = [t("d_xp", lang, p=pct(xl, lang)), t("d_skill", lang, p=pct(sl, lang)) + " " + t("d_noncombat", lang),
           t("d_backpack", lang, bp=lk("item.backpack.provisional_drift_pack")),
           t("d_extra", lang, a=pct(p1, lang), b=pct(p2, lang), both=pct(p1 * p2, lang, 1)),
           t("d_slots", lang, slots=", ".join(SLOTS.get(s, {}).get(lang, s.replace("_", " ").title()) for s in slots)),
           t("d_protected", lang, slots=", ".join(SLOTS[s][lang] for s in protected if s in SLOTS)),
           t("d_unqualified", lang),
           t("d_remains", lang, r=lk(D.get("REMAINS_ITEM_ID")), cells=n(remains.get("container", {}).get("cells", 0), lang), mins=n(D.get("CORPSE_DECAY_SECONDS", 1800) / 60, lang)),
           t("d_respawn", lang, s=n(D.get("RESPAWN_DELAY_SECONDS", 4), lang))]
    body = sec("rules", t("death_rules", lang), '<ol class="wk-steps wk-plain">' + "".join(f"<li>{x}</li>" for x in lis) + "</ol>")
    prob = [[n(0, lang), pct(1 - p1, lang, 1)], [n(1, lang), pct(p1 * (1 - p2), lang, 1)], [n(2, lang), pct(p1 * p2, lang, 1)]]
    body += sec("odds", t("drop_odds", lang), f'<p>{e(t("odds_lead", lang))}</p>' + table([(t("extra_items", lang), ""), (t("chance", lang), "")], prob, sortable=False))
    rows = []
    for lv in (2, 5, 10, 20, 40, 100):
        xp = G.total_xp(lv)
        after = xp - math.floor(xp * xl)
        rows.append([n(lv, lang), n(xp, lang), n(xp - after, lang), n(G.level_for_xp(after), lang)])
    body += sec("examples", t("death_examples", lang), f'<p>{e(t("examples_lead", lang))}</p>'
                + table([(t("level", lang), "num"), (t("total_xp", lang), "num"), (t("xp_lost", lang), "num"), (t("level_after", lang), "num")], rows, sortable=False))
    hrows = [[e(h["name"]), lk(h["zone_id"]), e(t("yes", lang)) if h["id"] == HUBS.get("default_hub") else "—"] for h in HUBS.get("hubs", [])]
    body += sec("hubs", t("respawn_hubs", lang), f'<p>{e(t("hubs_lead", lang))}</p>' + table([(t("hub", lang), "text"), (t("zone", lang), "text"), (t("default", lang), "text")], hrows, sortable=False))
    body += cover_section(lang)
    body += seealso(lang, [lk(D.get("REMAINS_ITEM_ID")), f'<a href="experience.html">{e(t("m_experience", lang))}</a>', f'<a href="skills.html">{e(t("m_skills", lang))}</a>'])
    return mech_article(lang, "death", t("death_lead", lang), body)


PACE_T = {
    "t": L("Kill training, catch-up and perks", "Entrenar matando, ponerse al día y mejoras"),
    "kill": L("Every kill trains your weapon skills: {p} of the kill's XP, split by the damage each weapon family dealt. Drones count as Tech.",
              "Cada muerte entrena tus habilidades de arma: el {p} de la XP de la muerte, repartido según el daño de cada familia. Los drones cuentan como Tecnología."),
    "no": L("Quest XP never trains a skill. Shielding, Geology and Radio get no kill training.",
            "La XP de misiones nunca entrena habilidades. Escudos, Geología y Radio no entrenan matando."),
    "catch": L("A skill behind your level learns faster: each level behind adds {a}× to its gains, up to ×{m} in all.",
               "Una habilidad atrasada respecto de tu nivel aprende más rápido: cada nivel de atraso suma {a}× a lo que gana, hasta ×{m} en total."),
    "lv": L("Character level", "Nivel de personaje"), "sk": L("Skill level it expects", "Nivel de habilidad esperado"),
    "perks": L("Each level above 1 gives a perk point. Spend it on a ×{b} training boost for one skill, or on a passive below.",
               "Cada nivel arriba del 1 da un punto de mejora. Usalo en un impulso de entrenamiento ×{b} para una habilidad, o en una ventaja de abajo."),
    "perk": L("Perk", "Mejora"), "what": L("Per rank", "Por rango"), "ranks": L("Ranks", "Rangos"),
}
PERK_ES = {"carry": "+3 % de peso que cargás por rango.", "energy_pool": "+4 % de reserva de energía por rango.",
           "vehicle_use": "Tus vehículos gastan 5 % menos de combustible y carga por metro, por rango.",
           "lantern_drain": "Tu linterna gasta 10 % menos de energía por rango.",
           "field_mending": "Fuera de combate, curás 1 PV cada 5 s por rango (5 / 2,5 / 1,7 s).",
           "sell_back": "Los comerciantes te pagan 2 % más por lo que vendés, por rango (siempre menos de lo que cobran)."}


def pacing_section(lang):
    """Skill pacing and level perks (0.17.0) from the synced data/progression/skill_pacing.json and perks.json."""
    sp, pk = jload("progression/skill_pacing.json"), jload("progression/perks.json")
    if not sp:
        return ""
    T_ = lambda k, **kw: PACE_T[k][lang].format(**kw) if kw else PACE_T[k][lang]  # noqa: E731
    cu = sp.get("catch_up", {})
    body = (f'<p>{e(T_("kill", p=pct(sp.get("kill_share", 0.5), lang)))} {e(T_("no"))}</p>'
            f'<p>{e(T_("catch", a=n(cu.get("per_level_behind", 1), lang), m=n(cu.get("max", 3), lang)))}</p>')
    body += table([(T_("lv"), "num"), (T_("sk"), "num")], [[n(a, lang), n(b, lang)] for a, b in cu.get("targets", [])], sortable=False)
    if pk:
        body += f'<p>{e(T_("perks", b=n(pk.get("boost", {}).get("multiplier", 2), lang)))}</p>'
        rows = [[e(x["name"]), e(x["description"] if lang == "en" else PERK_ES.get(x.get("effect"), x["description"])), n(x.get("max_rank", 1), lang)]
                for x in pk.get("perks", [])]
        body += table([(T_("perk"), "text"), (T_("what"), "text"), (T_("ranks"), "num")], rows, sortable=False, cls="wrap-cells")
    return sec("pacing", T_("t"), body)


def page_skills(lang):
    K = G.SKILLS
    import skills_page as SP  # 2026-12-27: perks in numbers, benchmarks, time to kill, calculator, milestones, where to train
    fams = K.get("FAMILIES", list(FAMILIES))
    rows = [SP.family_card(f, lang) for f in fams]
    suits, extra = SP.body(lang)
    body = suits + sec("families", t("families", lang), f'<p>{e(t("skills_lead2", lang, hit=n(CM.XP_PER_ATTACK_SECOND, lang), tiers=", ".join(f"T{i_ + 1} {s_}" for i_, s_ in enumerate(CM.TIER_SKILL) if i_ > 0), block=K.get("XP_PER_BLOCKED_HIT", 8), max=K.get("MAX_LEVEL", 100), dmg=pct(K.get("DAMAGE_PER_SKILL_LEVEL", 0.01), lang)))}</p>' + "".join(rows))
    # Geologia (2026-12-25): la primera habilidad que no es de combate; su pagina es la de los bancos de ensayo.
    body += (f'<article class="wk-skill" id="{S.skill_anchor("geology")}"><h3>{e(t("geo_skill_t", lang))} <small>{"NON-COMBAT · NEVER LOST ON DEATH" if lang == "en" else "NO ES DE COMBATE · NUNCA SE PIERDE AL MORIR"}</small></h3>'
             f'<p>{e(t("geo_skill", lang))}</p><p class="wk-sub"><a href="assay.html#skill">{e(t("m_assay", lang))}</a></p></article>')
    # Radio (0.12.0): la segunda habilidad que no es de combate; su pagina es la de la radio.
    body += (f'<article class="wk-skill" id="{S.skill_anchor("radio")}"><h3>{e(t("rad_skill_t", lang))} <small>{"NON-COMBAT · NEVER LOST ON DEATH" if lang == "en" else "NO ES DE COMBATE · NUNCA SE PIERDE AL MORIR"}</small></h3>'
             f'<p>{e(t("rad_skill", lang))}</p>{SP.radio_planned(lang)}<p class="wk-sub"><a href="radio.html#skill">{e(t("m_radio", lang))}</a></p></article>')
    def fight(sec_):
        mins = sec_ / 60
        return f"{n(max(1, round(mins)), lang)} min" if mins < 90 else f"{n(round(mins / 60, 1 if mins < 600 else None), lang)} h"
    srows = [[n(lv, lang), n(G.skill_xp_to_next(lv), lang), n(G.skill_xp_for(lv), lang), fight(G.skill_xp_for(lv) / CM.XP_PER_ATTACK_SECOND), "+" + pct(K.get("DAMAGE_PER_SKILL_LEVEL", 0.01) * (lv - 1), lang)]
             for lv in (2, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 70, 100)]
    import improved as IMP  # 0.13.1: armas mejoradas (resumen; la pagina completa es improved-weapons.html)
    body += extra + IMP.skills_section(lang)
    body += sec("curve", t("skill_curve", lang), f'<p class="eq">xp(L → L+1) = {n(G.SKILLS.get("XP_BASE", 800), lang)} × {n(G.SKILLS.get("XP_RATIO", 1.125), lang)}^(L − 1)</p><p>{e(t("skill_curve_lead", lang))}</p>' + table([(t("skill_level", lang), "num"), (t("xp_next", lang), "num"), (t("total_xp", lang), "num"), (t("hits", lang), "num"), (t("damage", lang), "text")], srows, sortable=False)
                + f'<p class="note">{e(t("shield_note", lang, base=pct(K.get("SHIELD_REDUCTION_BASE", 0.08), lang), per=pct(K.get("SHIELD_REDUCTION_PER_LEVEL", 0.002), lang, 1), top=pct(SP.shield_red(K.get("MAX_LEVEL", 100)), lang, 1), max=K.get("MAX_LEVEL", 100)))}</p>')
    C = G.COMBAT
    prow = []
    for sid in C.get("ALL", []):
        owner = [cid for cid in OP.CHIP_IDS if OP.CHIPS[cid]["power"] == sid]
        prow.append([f'<b>{e(C["NAMES"].get(sid, sid))}</b>', ", ".join(chip_chip(cid, lang) for cid in owner) or e(t("every_class", lang)),
                     e("Q" if sid in C.get("MOBILITY", []) else "C"), secs(C.get("DASH_COOLDOWN") if sid == C.get("DASH") else C.get("POWER_COOLDOWNS", {}).get(sid, C.get("ABILITY_COOLDOWN", 12)), lang),
                     n(C.get("DASH_ENERGY_COST") if sid == C.get("DASH") else C.get("POWER_ENERGY_COSTS", {}).get(sid, C.get("ABILITY_ENERGY_COST", 15)), lang),
                     e(C.get("DESCRIPTIONS", {}).get(sid, "")) if lang == "en" else e(power_es(sid))])
    body += pacing_section(lang)
    body += sec("powers", t("powers", lang), f'<p>{e(t("powers_lead", lang))}</p>' + table([(t("name", lang), ""), (t("chip_col", lang), ""), (t("key", lang), ""), (t("cooldown", lang), ""), (t("energy", lang), ""), (t("description", lang), "")], prow, sortable=False, cls="wrap-cells"))
    pas = [[chip_chip(cid, lang), f'<b>{e(OP.passive_name(ITEMS.get(cid, {}).get("chip", {}).get("passive", "")))}</b>', e(OP.CHIPS[cid]["passive_desc"][lang])]
           for cid in OP.CHIP_IDS]
    body += sec("passives", t("passives", lang), table([(t("chip_col", lang), ""), (t("name", lang), ""), (t("description", lang), "")], pas, sortable=False, cls="wrap-cells"))
    body += seealso(lang, [f'<a href="operators.html">{e(t("m_operators", lang))}</a>', f'<a href="../items.html#calculator">{e(t("calc", lang))}</a>', f'<a href="death.html">{e(t("m_death", lang))}</a>'])
    return mech_article(lang, "skills", t("skills_lead", lang), body)


def power_es(sid):
    m = {ch["power"]: ch["power_desc"]["es"] for ch in OP.CHIPS.values()}
    if sid in m:
        return m[sid]
    return "Te impulsás unos metros en la dirección en la que te movés (o mirás)." if sid == G.COMBAT.get("DASH") else ""


def page_operators(lang):
    """Operators (0.10.0, 2026-12-26): the one body, the four chips, the look. The full page is ../operators.html."""
    b = OP.body()
    rows = [[e(t("health", lang)), n(b["health"], lang), "+" + n(b["health_lvl"], lang)],
            [e(t("energy", lang)), n(int(b["energy"]), lang), "+" + pct(b["energy_lvl"], lang, 1)],
            [e(t("carry", lang)), n(int(b["carry"]), lang) + " kg", "+" + n(b["carry_lvl"], lang) + " kg"],
            [e(t("armor", lang)) + " / " + e(t("resistance", lang)), n(int(b["armor"]), lang) + " / " + n(int(b["res"]), lang), "—"],
            [e(t("op_speed", lang)), n(b["speed"], lang) + " m/s", "—"]]
    body = sec("body", t("op_body", lang), f'<p>{e(t("op_body_lead", lang))}</p>'
               + table([("", "text"), (t("at_level", lang, l=1), "text"), (t("per_level", lang), "text")], rows, sortable=False))
    crow = []
    for cid in OP.CHIP_IDS:
        ch, it = OP.CHIPS[cid], ITEMS.get(cid, {})
        pw = ch["power"]
        crow.append([f'<span class="tn-in">{img(cid, "wk-ticon", 40)}{lk(cid)}</span>', f'<b>{e(OP.POWER_NAMES.get(pw, pw))}</b> · {e(ch["power_desc"][lang])}',
                     n(OP.power_cost(pw), lang), secs(OP.power_cooldown(pw), lang), e(OP.passive_name(it.get("chip", {}).get("passive", "")))])
    body += sec("chips", t("op_chips", lang), f'<p>{e(t("op_chips_lead", lang))}</p>'
                + table([(t("chip_col", lang), "text"), (t("power", lang), "text"), (t("energy", lang), "num"), (t("cooldown", lang), "num"), (t("passive", lang), "text")], crow, sortable=False, cls="wrap-cells"))
    accs = " ".join(f'<span class="chip"><i style="background:#{a["color"]}"></i>{e(a["name"])}</span>' for a in LOOK.get("accents", []))
    hgs = ", ".join(e(h["name"]) for h in LOOK.get("headgear", []))
    body += sec("look", t("op_look", lang), f'<p>{e(t("op_look_lead", lang))}</p><p>{accs}</p><p class="wk-sub">{e(t("headgear", lang))}: {hgs}</p>')
    body += f'<p><a class="btn" href="../operators.html">{e(t("full_operators", lang))}</a></p>'
    body += seealso(lang, [f'<a href="skills.html#powers">{e(t("m_skills", lang))}</a>', f'<a href="batteries.html">{e(t("m_batteries", lang))}</a>' if "m_batteries" in W else "",
                           lk("item.container.chip_case")])
    return mech_article(lang, "operators", t("operators_lead", lang), body)


# page_vehicles vive en wiki_mech.py desde 2026-10-23 (dos motos, el taller, la grua y el baul).


def page_currency(lang):
    coins = sorted([i for i in ITEMS.values() if item_cat(i["id"]) == "currency"], key=lambda i: i["properties"]["currency_value"])
    rows = [[f'<span class="tn-in">{img(c["id"], "wk-ticon", 40)}{lk(c["id"])}</span>', "$" + n(c["properties"]["currency_value"], lang),
             n(c["properties"].get("stack_size", 1), lang), n(c.get("weight", 0), lang) + " kg",
             n(c.get("weight", 0) * c["properties"].get("stack_size", 1), lang) + " kg", e(t("soon", lang)) if c.get("planned") else e(t("in_game", lang))] for c in coins]
    body = sec("coins", t("coins_t", lang), table([(t("name", lang), "text"), (t("value", lang), "num"), (t("stack", lang), "num"), (t("weight", lang), "num"),
                                                   (t("full_stack", lang), "num"), (t("status", lang), "text")], rows))
    mrows = [[lk(m["id"]), rng(m["coins"][0], m["coins"][1], lang), n((m["coins"][0] + m["coins"][1]) / 2, lang, 1),
              n((m["coins"][0] + m["coins"][1]) / 2 / max(1, m.get("xp", 1)) * 100, lang, 1)] for m in sorted(MOBS.values(), key=lambda m: m.get("coins", [0, 0])[1]) if m.get("coins")]
    body += sec("sources", t("coin_sources", lang), f'<p>{e(t("coin_sources_lead", lang))}</p>'
                + table([(t("creature", lang), "text"), (t("coins", lang), "text"), (t("average", lang), "num"), (t("per_100xp", lang), "num")], mrows))
    # Conversion (2026-10-11): todas las monedas valen una cantidad fija de Metal.
    real = [c for c in coins if not c.get("planned")]
    crow = []
    for a in real:
        va = a["properties"]["currency_value"]
        crow.append([f'<span class="tn-in">{img(a["id"], "wk-ticon", 40)}{lk(a["id"])}</span>']
                    + [(n(va / b["properties"]["currency_value"], lang) if va >= b["properties"]["currency_value"] else "—") for b in real])
    body += sec("conversion", t("conversion", lang), f'<p>{e(t("conversion_lead", lang))}</p>'
                + table([("1 ×", "text")] + [(b["display_name"], "num") for b in real], crow, sortable=False))
    # Banco
    where = ", ".join(lk(zid) for zid, fl in FLOORS.items() if fl.get("computers"))
    cmds = [("balance", "bc_balance"), ("deposit all", "bc_deposit_all"), ("deposit <n>", "bc_deposit_n"), ("withdraw all", "bc_withdraw_all"),
            ("withdraw <n>", "bc_withdraw_n"), ("transfer <n> to <name>", "bc_transfer"), ("help · clear · exit", "bc_other")]
    term = ("guest@outpost-7:~$ connect 261.6.66\n…\nbank@261.6.66:~$ deposit all\n&gt;&gt; DEPOSITED 237 METAL. BALANCE 1,530 METAL\n"
            "bank@261.6.66:~$ withdraw all\n&gt;&gt; PAID OUT 10,000 METAL OF 10,230 METAL — YOUR CARGO IS FULL\n"
            "bank@261.6.66:~$ transfer 50 to nobody\nERR NO OPERATOR BY THAT NAME …")
    body += sec("bank", t("bank_t", lang), f'<p>{t("bank_lead", lang, max=n(CONST.get("MAX_BALANCE", 10 ** 12), lang), where=where)}</p>'
                + f'<h3>{e(t("bank_cmds", lang))}</h3>'
                + table([(t("bank_cmd_t", lang), "text"), (t("bank_does", lang), "text")], [[f'<code>{e(c)}</code>', e(t(k, lang))] for c, k in cmds], sortable=False, cls="wrap-cells")
                + f'<p class="note">{e(t("bank_amounts", lang))}</p><h3>{e(t("bank_example", lang))}</h3><pre class="wk-term">{term}</pre>'
                + f'<h3>{e(t("bank_rules_t", lang))}</h3>' + ul([e(x) for x in W["bank_rules"][lang]]))
    body += sec("sinks", t("coin_sinks", lang), f'<p>{t("coin_sinks_lead", lang, death="death.html", fuel="fuel.html")}</p>')
    body += seealso(lang, [lk(c["id"]) for c in coins] + [f'<a href="computers.html">{e(t("m_computers", lang))}</a>', f'<a href="fuel.html">{e(t("m_fuel", lang))}</a>',
                                                         lk("zone.dustline"), f'<a href="../resources.html#currency">{e(t("resources", lang))}</a>'])
    return mech_article(lang, "currency", t("currency_lead", lang), body)


def page_fuel(lang):
    v = next((x for x in VEHICLES if x["id"] == "vehicle.motorcycle"), VEHICLES[0] if VEHICLES else {"max_fuel": 100, "fuel_per_meter": 0.05, "low_fuel_fraction": 0.2})
    can = ITEMS.get("item.fuel.gas_can", {})
    cap = can.get("properties", {}).get("fuel_capacity", 20)
    def cell(v, unit):
        return "$" + n(v, lang) + unit if v is not None else "—"
    rows = [[lk(st["zone_id"]), f'<b>{e(st["name"])}</b>', cell(st.get("price_per_litre"), "/L"), cell(st.get("can_price"), ""),
             cell((st.get("charge") or {}).get("price_per_kwh"), "/kWh"), cell((st.get("charge") or {}).get("pack_price"), "")] for st in FUEL_STATIONS]
    body = sec("stations", t("station_t", lang), table([(t("zone", lang), "text"), (t("name", lang), "text"), (t("price_l", lang), "text"), (t("can_price", lang), "text"),
                                                        (t("price_kwh", lang), "text"), (t("pack_price", lang), "text")], rows, sortable=False)
               + f'<p>{e(t("station_desc", lang))}</p><p class="ib-map">{map_link(lang, zone_id="zone.frontier_road_east")}</p>')
    st = next((x for x in FUEL_STATIONS if "price_per_litre" in x), {"price_per_litre": 2, "can_price": 25})
    steps = [e(x).format(r=n(CONST.get("PUMP_REACH", 3.6), lang), c=n(CONST.get("COMPUTER_REACH", 2.5), lang), can=n(st["can_price"], lang)) for x in W["pump_steps"][lang]]
    body += sec("pump", t("pump_t", lang), '<ol class="wk-steps wk-plain">' + "".join(f"<li>{x}</li>" for x in steps) + "</ol>"
                + f'<p>{e(t("pump_pay", lang))}</p>'
                + f'<pre class="wk-term">PUMP COMPUTER · {e(st.get("name", "GATE FUEL"))}\n1 FILL TANK   2 FILL GAS CAN   3 BUY GAS CAN ({n(st["can_price"], "en")} METAL)   ESC EXIT\n'
                  '&gt;&gt; PUMPED 21.5 L INTO YOUR TANK FOR 43 METAL\nERR NO VEHICLE OF YOURS AT A PUMP …</pre>')
    pl = st["price_per_litre"]
    low = v["max_fuel"] * (1 - v["low_fuel_fraction"])
    crow = [[e(t("tank_empty", lang)), n(v["max_fuel"], lang), n(math.ceil(v["max_fuel"] * pl), lang)],
            [e(t("tank_low", lang)), n(low, lang), n(math.ceil(low * pl), lang)],
            [e(t("can_fill", lang)), n(cap, lang), n(math.ceil(cap * pl), lang)],
            [e(t("can_price", lang)), "—", n(st["can_price"], lang)]]
    body += sec("costs", t("fill_cost", lang), table([("", "text"), (t("litres", lang), "num"), (t("metal", lang), "num")], crow, sortable=False))
    body += sec("can", t("can_t", lang), f'<p>{t("can_desc", lang, can=lk("item.fuel.gas_can"), cap=n(cap, lang), w=n(can.get("weight", 4), lang))}</p>'
                + f'<p class="note">{e(t("fuel_tip", lang, km=n(round(cap / v["fuel_per_meter"]), lang) + " m"))}</p>')
    chg = [x for x in FUEL_STATIONS if x.get("charge")]
    if chg:
        pack = ITEMS.get("item.fuel.power_pack", {})
        body += sec("charge", t("charge_t", lang), f'<p>{e(t("charge_p", lang))}</p>'
                    + ul([f'{lk(x["zone_id"])}: <b>{e(x["name"])}</b> · {station_prices(x, lang)}' for x in chg])
                    + ul([e(y) for y in W["charge_rules"][lang]])
                    + (f'<p>{t("pack_desc", lang, pack=lk("item.fuel.power_pack"), kwh=n(pack.get("properties", {}).get("charge_capacity", 4), lang), w=n(pack.get("weight", 3), lang))}</p>' if pack else "")
                    + '<pre class="wk-term">4 CHARGE VEHICLE   5 FILL PACK   6 BUY PACK</pre>')
    body += seealso(lang, [f'<a href="vehicles.html">{e(t("m_vehicles", lang))}</a>', f'<a href="currency.html#bank">{e(t("bank_t", lang))}</a>', lk("item.fuel.gas_can"),
                           lk("item.fuel.power_pack") if "item.fuel.power_pack" in ITEMS else "",
                           lk("zone.frontier_road_east"), lk("zone.dustline")])
    box = infobox(st.get("name", "GATE FUEL"), img("item.fuel.gas_can") if has_icon("item.fuel.gas_can") else "",
                  [(t("zone", lang), lk(st.get("zone_id", "zone.frontier_road_east"))), (t("price_l", lang), "$" + n(pl, lang) + "/L"),
                   (t("can_price", lang), "$" + n(st["can_price"], lang)), ("ID", f'<code>{e(st.get("id", ""))}</code>')])
    return mech_article(lang, "fuel", t("fuel_lead", lang), body, box)


def page_computers(lang):
    rows = []
    for zid, fl in FLOORS.items():
        for c in fl.get("computers", []):
            best = None
            for sx, sz, txt, sub in zone_signs(zid):
                d = math.hypot(sx - c["position"][0], sz - c["position"][1])
                if best is None or d < best[0]:
                    best = (d, txt)
            rows.append([lk(WM.sub_floors(WORLD).get(zid, zid)), f'<code>{e(c["id"])}</code>', e(t("near_sign", lang, sign=best[1])) if best and best[0] < 12 else "—"])
    for st in FUEL_STATIONS:
        rows.append([lk(st["zone_id"]), f'<code>{e(st["id"])}</code>', f'<a href="fuel.html">{e(t("pump_computer", lang))}</a> · {e(st["name"])}'])
    body = sec("booths", t("booths", lang), table([(t("zone", lang), "text"), ("ID", "text"), (t("location", lang), "text")], rows))
    lis = [t("c_use", lang, r=n(CONST.get("REACH", 2.5), lang)), t("c_login", lang, addr=e(CONST.get("NETWORK_ADDRESS", "261.6.66"))),
           t("c_menu", lang), t("c_command", lang), t("c_depot", lang, cells=n(CONST.get("CELLS", 40), lang)), t("c_shared", lang)]
    body += sec("how", t("how_it_works", lang), '<ol class="wk-steps wk-plain">' + "".join(f"<li>{x}</li>" for x in lis) + "</ol>"
                + '<pre class="wk-term">guest@outpost-7:~$ connect 261.6.66\nCONNECTING 261.6.66 ...\nSESSION OPEN.</pre>')
    body += seealso(lang, [f'<a href="currency.html#bank">{e(t("bank_t", lang))}</a>', f'<a href="fuel.html">{e(t("m_fuel", lang))}</a>',
                           lk("zone.outpost"), lk("zone.dustline"), lk("npc.dustline_exchange_clerk")])
    return mech_article(lang, "computers", t("computers_lead", lang), body)


# =================================================================================================================
# Portada del wiki
# =================================================================================================================
def wiki_index(lang):
    cats = [("items.html", t("items", lang), len(ITEMS), t("items_d", lang)), ("creatures.html", t("creatures", lang), len(MOBS), t("creatures_d", lang)),
            ("people.html", t("people", lang), len(PEOPLE), t("people_d", lang)), ("zones.html", t("zones", lang), len(ZONES), t("zones_d", lang)),
            ("quests.html", t("quests", lang), len(QUESTS), t("quests_d", lang)), ("creatures.html#factions", t("factions", lang), len(FACTIONS), t("factions_d", lang)),
            ("geology.html", t("geology", lang), len(MATS), t("geology_d", lang))]
    cards = "".join(f'<a class="wk-cat" href="{u_}"><b>{n(c, lang)}</b><h3>{e(a)}</h3><p>{e(d)}</p></a>' for u_, a, c, d in cats)
    mech = "".join(f'<a class="wk-card" href="{k}.html"><span><b>{e(t(v, lang))}</b><small>{e(t(v + "_d", lang))}</small></span></a>' for k, v in MECH.items())
    start = [lk("zone.outpost"), lk("npc.miner_guide"), lk(QUESTS[0]["id"]) if QUESTS else "", lk("item.container.gear_crate"), lk("item.container.chip_case"), lk("zone.dustline"), lk("npc.dragon"), lk("zone.dragon_lair")]
    search = (f'<button type="button" class="wk-search" data-search-open><svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
              f'<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/></svg><span>{e(t("search_wiki", lang))}</span><kbd>/</kbd></button>')
    pages = len(REG) + len(MECH) + 7
    body = f"""<div class="wrap wk wk-home">
<nav class="crumbs" aria-label="breadcrumb"><a href="../index.html">{e(t("home", lang))}</a><span aria-hidden="true">›</span><span aria-current="page">Wiki</span></nav>
<header class="wk-head"><p class="kicker">{e(t("field_archive", lang))}</p><h1>{e(t("wiki_title", lang))}</h1><p class="lead">{e(t("wiki_lead", lang, n=pages))}</p>{search}</header>
<section class="wk-sec" id="categories"><h2>{e(t("categories", lang))}</h2><div class="wk-cats">{cards}</div></section>
<section class="wk-sec" id="mechanics"><h2>{e(t("mechanics", lang))}</h2><div class="wk-cards">{mech}</div></section>
<section class="wk-sec" id="start"><h2>{e(t("start_here", lang))}</h2><p class="wk-see">{" · ".join(x for x in start if x)}</p></section>
<section class="wk-sec" id="guides"><h2>{e(t("guides", lang))}</h2><p class="wk-see"><a href="../manual.html">{e(t("manual", lang))}</a> · <a href="../operators.html">{e(t("full_operators", lang))}</a> · <a href="../items.html">{e(t("gear", lang))}</a> · <a href="../bestiary.html">{e(t("bestiary", lang))}</a> · <a href="../world.html">{e(t("world_map", lang))}</a> · <a href="../story.html">{e(t("story", lang))}</a></p></section>
</div>"""
    return body


# =================================================================================================================
# Indice de busqueda
# =================================================================================================================
def search_index(lang):
    """Search v2 (companion plan phase 2, 2026-12-30): one index per language with both names (the other language's
    name is an alias, so "relic" and "reliquia" find the same page), a few tags and the answer in each row."""
    import answers as AN
    import overlay as OV
    out = []
    for en in REG.values():
        tags = []
        if en.kind == "item":
            it = ITEMS[en.id]
            sub = CATS[item_cat(en.id)][lang] + (" · " + t("soon", lang) if it.get("planned") else "")
            if it.get("gear_tier"):
                tags.append(f'T{it["gear_tier"]}')
        elif en.kind == "mob":
            mm = MOBS[en.id]
            sub = " · ".join(x for x in (FACTIONS[mm["faction"]]["name"] if mm.get("faction") in FACTIONS else "", role_name(mm.get("role"), lang) if mm.get("role") else "") if x)
        elif en.kind == "npc":
            p = PEOPLE[en.id]
            sub = (p["role"] + " · " if p["role"] else "") + (ZONES[p["zone"]]["name"] if p.get("zone") in ZONES else "")
        elif en.kind == "zone":
            z = ZONES[en.id]
            sub = WM.STATUS[z["status"]][lang] + ((" · " + WM.hunt_tiers(z)) if WM.hunt_tiers(z) else "")
        elif en.kind == "vehicle":
            sub = t("m_vehicles", lang) + " · " + t("pw_" + next(v for v in VEHICLES if v["id"] == en.id).get("power_type", "fuel"), lang)
        else:
            sub = ""  # the kind label already says it (material, faction, quest)
        other = en.name_en if lang == "es" else (OV.es(en.name_en) or "")
        row = {"n": en.name, "s": sub, "u": en.url, "k": en.kind,
               "i": ("../assets/img/" + (mob_art(en.id) or vehicle_art(en.id, True))) if (mob_art(en.id) or vehicle_art(en.id, True)) else (("../assets/img/icons/" + en.id + ".png") if has_icon(en.id) else "")}
        if other and other != en.name:
            row["a"] = other
        try:
            ans = AN.snippet(en, lang)
        except (KeyError, StopIteration):
            ans = ""
        if ans:
            row["x"] = ans
        if tags:
            row["t"] = " ".join(tags)
        out.append(row)
    for k, v in MECH.items():
        out.append({"n": t(v, lang), "s": t("mechanics", lang), "u": f"wiki/{k}.html", "k": "mech", "i": "", "a": t(v, "en" if lang == "es" else "es")})
    for f in FAMILIES:
        out.append({"n": FAMILIES[f][lang], "s": t("skill", lang), "u": f"wiki/skills.html#{S.skill_anchor(f)}", "k": "mech", "i": "", "a": FAMILIES[f]["en" if lang == "es" else "es"]})
    for cid in OP.CHIP_IDS:  # 0.10.0: the four powers lead to their chip on the Operators page
        pw = OP.CHIPS[cid]["power"]
        out.append({"n": OP.POWER_NAMES.get(pw, pw), "s": t("power", lang) + " · " + t("chip_sec", lang), "u": f"operators.html#{OP.CHIPS[cid]['key']}", "k": "mech", "i": ""})
    out.append({"n": t("m_operators", lang), "s": t("page", lang), "u": "operators.html", "k": "page", "i": ""})
    city = WORLD.get("dustline")
    if city:
        for d in city["districts"]:
            out.append({"n": d["name"][lang], "s": t("district", lang) + " · Dustline", "u": S.zone(city["zone"]) + "#" + S.district_anchor(d["id"]), "k": "zone", "i": "",
                        "a": d["name"]["en" if lang == "es" else "es"]})
    for slug, label in (("story", "story"), ("manual", "manual"), ("items", "gear"), ("bestiary", "bestiary"), ("world", "world_map"), ("resources", "resources")):
        out.append({"n": t(label, lang), "s": t("page", lang), "u": f"{slug}.html", "k": "page", "i": "", "a": t(label, "en" if lang == "es" else "es")})
    out.append({"n": t("m_trading", lang), "s": t("mechanics", lang), "u": "wiki/trading.html", "k": "mech", "i": "",
                "a": "sell buy vender comprar quien compra who buys"})
    for r in out:
        if r.get("a") == r["n"]:
            del r["a"]
    return "window.DKS=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n"


# =================================================================================================================
def build(page):
    """page = build.page; escribe en/wiki y es/wiki. Devuelve la cantidad de paginas por idioma."""
    import wiki_mech as MX  # Fase 8 (2026-10-23): registra las mecanicas nuevas en MECH y W antes de la portada
    import improved  # noqa: F401  0.13.1: registra la pagina de armas mejoradas (MECH, W, MX.BUILDERS)
    import hunting  # noqa: F401  2026-12-28: registra la pagina de lugares de caza (MECH, W, MX.BUILDERS)
    count = 0
    for lang in ("en", "es"):
        if lang == "es":
            import overlay as OV
            with OV.spanish(prepare_es):
                use_aliases("es")
                count = _build_lang(page, lang, MX)
                use_aliases("en")
        else:
            count = _build_lang(page, lang, MX)
    return count


def prepare_es(sw):
    """The Spanish pass (2026-12-30): game text from the game's overlays (src/overlay.py), swapped into the shared data."""
    for it in ALL_ITEMS.values():
        sw.field(it, "display_name")
        sw.field(it, "description")
        if isinstance(it.get("log"), dict):
            sw.tree(it["log"])
    for m in MOBS.values():
        for k in ("display_name", "lore", "habitat", "species", "rules"):
            sw.field(m, k)
        for ab in m.get("abilities", []):
            sw.field(ab, "name")
        if isinstance(m.get("boss"), dict):
            sw.field(m["boss"], "title")
    for x in list(MATS.values()) + list(VEHICLES):
        sw.field(x, "display_name")
        sw.field(x, "description")
    for f in FACTIONS.values():
        for k, v in list(f.items()):
            if k != "id" and isinstance(v, (str, list)):
                sw.field(f, k)
    for q in QUESTS:
        sw.field(q, "title")
        sw.tree(q.get("offer") or {})
        sw.tree(q.get("steps") or [])
    for p in PEOPLE.values():
        raw = p.get("raw_name") or ""
        import overlay as OV
        if OV.es(raw):
            name, role = split_name(OV.es(raw))
            sw.put(p, "role", role or p.get("role", ""))
            sw.put(p, "_tr_role", True)
        sw.field(p, "lines")
        if isinstance(p.get("dialog"), dict):
            sw.tree(p["dialog"])
    for sid, sp in SPEAKERS.items():
        sw.field(sp, "lines")
    names = {}
    for it in ALL_ITEMS.values():
        names[it["id"]] = it["display_name"]
    for m in MOBS.values():
        names[m["id"]] = m["display_name"]
    for x in list(MATS.values()) + list(VEHICLES):
        names[x["id"]] = x["display_name"]
    for f in FACTIONS.values():
        names[f["id"]] = f["name"]
    for q in QUESTS:
        names[q["id"]] = quest_title(q)
    for cid, en in REG.items():
        if cid in names and names[cid] != en.name:
            sw.put(en, "name", names[cid])


def _build_lang(page, lang, MX):
    CUR_LANG[0] = lang
    os.makedirs(os.path.join(ROOT, lang, "wiki"), exist_ok=True)
    out = {}
    out["index"] = (t("wiki_title", lang), wiki_index(lang), t("wiki_lead", lang, n=len(REG)))
    out["items"] = (t("items", lang), items_index(lang), None)
    out["creatures"] = (t("creatures", lang), creatures_index(lang), None)
    out["people"] = (t("people", lang), people_index(lang), None)
    out["zones"] = (t("zones", lang), zones_index(lang), None)
    out["quests"] = (t("quests", lang), quests_index(lang), None)
    out["geology"] = (t("geology", lang), geology_index(lang), None)
    for it in ITEMS.values():
        out[S.item(it["id"])[5:-5]] = (it["display_name"], item_page(it, lang), item_desc(it, lang)[:160] or None)
    for m in MOBS.values():
        out[S.mob(m["id"])[5:-5]] = (m["display_name"], mob_page(m, lang), None)
    for f in FACTIONS.values():
        out[S.faction(f["id"])[5:-5]] = (f["name"], faction_page(f, lang), None)
    for p in PEOPLE.values():
        out[S.person(p["id"])[5:-5]] = (p["name"], person_page(p, lang), None)
    for z in WORLD["zones"]:
        out[S.zone(z["id"])[5:-5]] = (z["name"], zone_page(z, lang), z["summary"][lang][:160])
    for m in MATS.values():
        out[S.material(m["id"])[5:-5]] = (m["display_name"], material_page(m, lang), None)
    for q in QUESTS:
        out[S.quest(q["id"])[5:-5]] = (quest_title(q), quest_page(q, lang), None)
    for v in VEHICLES:
        out[S.vehicle(v["id"])[5:-5]] = (v["display_name"], MX.vehicle_page(v, lang), None)
    builders = {"experience": page_experience, "death": page_death, "skills": page_skills, "operators": page_operators,
                "currency": page_currency, "fuel": page_fuel, "computers": page_computers}
    builders.update(MX.BUILDERS)  # vehiculos, grupo, drones, casas, excavaciones, contratos, comercio, comida, registros, municion, baterias
    for k, fn in builders.items():
        out[k] = (t(MECH[k], lang), fn(lang), None)
    for slug, (title, body, desc) in out.items():
        extra = ('<script defer src="../../assets/js/wiki.js"></script>' if slug == "experience" else
                 '<script defer src="../../assets/js/skills.js"></script>' if slug == "skills" else "")
        with open(os.path.join(ROOT, lang, "wiki", slug + ".html"), "w") as fh:
            html_ = page(lang, "wiki/" + slug, title, body, desc=desc, extra_head=extra, body_class="wiki-page")
            fh.write(PL.prose(html_) if lang == "es" else html_)
    with open(os.path.join(ROOT, lang, "wiki", "search.js"), "w") as fh:
        fh.write(search_index(lang))
    import routes as RT
    RT.write(lang, sys.modules[__name__], MX)
    return len(out)

