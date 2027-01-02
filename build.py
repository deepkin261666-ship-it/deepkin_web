#!/usr/bin/env python3
"""Genera el sitio de DEEPKIN (en/ y es/) a partir de data/ y src/.

    python3 build.py           # genera en/ es/ index.html
    python3 build.py --sync    # antes copia data/entities del repo del juego (../deepkin)
    python3 build.py --sync --commit <id>   # copia los datos de ese commit (git archive; el repo del juego no se toca)

Los numeros de operadores y armas usan las mismas formulas que el servidor
(shared/gameplay/rpg_rules.gd, weapon_skills.gd, combat_skills.gd, power_chips.gd del juego).
"""
import glob
import html
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from i18n import (ATTRS, FACTION, FAMILIES, FAMILY_DESC, FOUND_IN, ITEM_EN_FALLBACK,  # noqa: E402
                  ITEM_ES, MATERIAL_NAMES_ES, MOBS, NAV, SLOTS, TRAITS, UI, L)
from story import STORY  # noqa: E402
import gdconst as GD  # noqa: E402
import combat_math as CM  # noqa: E402
import slugs as SL  # noqa: E402
import texts as TX  # noqa: E402
import worldmap as WM  # noqa: E402
import atlas as AT  # noqa: E402
import lore as LO  # noqa: E402
import news as NEWS  # noqa: E402
import operators as OP  # noqa: E402
import overlay as OV  # noqa: E402
import places as PL  # noqa: E402
from wiki_i18n import MOB_ES, MOB_SHOTS  # noqa: E402
from wiki_es_p8 import ITEM_ES_P8, MOB_ES_P8  # noqa: E402

ITEM_ES.update(ITEM_ES_P8)  # Fase 8 (2026-10-23): textos en español del contenido nuevo, tambien para Arsenal/Equipo/Bestiario
MOB_ES.update(MOB_ES_P8)

LANGS = ("en", "es")
GAME_REPO = os.path.join(os.path.dirname(ROOT), "deepkin")

# --- Reglas del juego (copiadas de shared/gameplay/*.gd) -------------------
GEAR_TIER_LEVELS = GD.RPG.get("GEAR_TIER_MIN_LEVELS", [1, 8, 15, 22, 29, 36])
# Sin tope de nivel desde 2026-10-10 (curva de Tibia): el deslizador de la calculadora llega a 100.
MAX_LEVEL = 100
SKILL_MAX = 100


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def base_damage(w):
    return w.get("properties", {}).get("base_damage", 0)


def rule_const(name, default):
    """A game constant synced into data/rules/constants.json (build.py --sync)."""
    try:
        return json.load(open(os.path.join(ROOT, "data", "rules", "constants.json"))).get(name, default)
    except (OSError, ValueError):
        return default


def xp_to_next(level):
    return GD.xp_to_next(level)


def skill_xp_for(level):
    return GD.skill_xp_for(level)


# --- Datos -------------------------------------------------------------------
def load():
    items = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/items/*.json"))):
        d = json.load(open(f))
        if not d.get("retired"):
            items[d["id"]] = d
    npcs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "data/npcs/*.json")))]
    mats = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "data/materials/*.json")))]
    factions = json.load(open(os.path.join(ROOT, "data/factions/factions.json")))["factions"]
    return items, npcs, mats, factions


ITEMS, NPCS, MATS, FACTIONS = load()
ROLE_ES = {"swarm": "Enjambre", "brute": "Bruto", "skirmisher": "Hostigador"}
from wiki_i18n import ROLES as _ROLES  # noqa: E402  roles nuevos (Fases 2-3, 2026-10-23): a distancia, controlador, jefe...
ROLE_ES.update({k: v["es"] for k, v in _ROLES.items() if k not in ROLE_ES})


def merge_mob_texts():
    """Lore, habitat y reglas del bestiario: ingles desde data/npcs; español desde los overlays del juego (2026-12-30),
    si no desde wiki_i18n.MOB_ES (2026-10-10)."""
    for n in NPCS:
        es = MOB_ES.get(n["id"])
        if n.get("lore") and OV.es(n["lore"]) and OV.es(n.get("habitat", "")):
            es = {"lore": OV.es(n["lore"]).replace("PROVISIONAL. ", ""), "habitat": OV.es(n["habitat"]),
                  "rules": [OV.es(r) or r for r in n.get("rules", [])]}
        if not es or not n.get("lore"):
            continue
        M = MOBS.setdefault(n["id"], {})
        M["lore"] = L(n["lore"].replace("PROVISIONAL. ", ""), es["lore"])
        M["habitat"] = L(n["habitat"], es["habitat"])
        M["rules"] = L(n["rules"], es["rules"])
        if "role" not in M:
            M["role"] = L(n.get("role", "").title(), ROLE_ES.get(n.get("role"), n.get("role", "").title()))


merge_mob_texts()
WEAPONS = [i for i in ITEMS.values() if i.get("equipment_slot") == "primary_weapon"]


# --- Helpers de HTML ---------------------------------------------------------
def e(s):
    return html.escape(str(s), quote=True)


def t(d, lang):
    return d[lang] if isinstance(d, dict) and lang in d else d


def u(key, lang):
    return UI[key][lang]


def num(v, lang, digits=None):
    if digits is not None:
        s = f"{v:.{digits}f}"
    elif isinstance(v, float) and not v.is_integer():
        s = f"{v:g}"
    else:
        s = f"{int(v):,}" if isinstance(v, (int, float)) else str(v)
    if lang == "es":
        s = s.replace(",", " ").replace(".", ",")
    return s


def item_desc(item, lang):
    if lang == "es":
        if item.get("_tr_description"):
            return item["description"]  # the game's own Spanish (overlay, 2026-12-30)
        return ITEM_ES.get(item["id"], item.get("description", ""))
    return item.get("description") or ITEM_EN_FALLBACK.get(item["id"], "")


def icon(item_id, cls="icon", alt=""):
    path = f"../assets/img/icons/{item_id}.png"
    return f'<img class="{cls}" src="{path}" alt="{e(alt)}" loading="lazy" width="160" height="160">'


def shot(base, alt="", cls="", eager=False):
    """Captura del juego en webp (2026-10-10): base sin extension, con variante _800 para pantallas chicas."""
    c = f' class="{cls}"' if cls else ""
    return (f'<picture><source media="(max-width: 720px)" srcset="../assets/img/{base}_800.webp" type="image/webp">'
            f'<img{c} src="../assets/img/{base}.webp" alt="{e(alt)}" width="1600" height="900"{"" if eager else " loading=" + chr(34) + "lazy" + chr(34)} decoding="async"></picture>')


def shot_strip(more, lang):
    """Tira de capturas extra de una region (miniaturas de 800 px con epigrafe)."""
    if not more:
        return ""
    figs = "".join(f'<figure><a href="../assets/img/{b}.webp"><img src="../assets/img/{b}_800.webp" alt="{e(c[lang])}" width="800" height="450" loading="lazy" decoding="async"></a>'
                   f'<figcaption>{e(c[lang])}</figcaption></figure>' for b, c in more)
    return f'<div class="region-shots">{figs}</div>'


def status_tag(item, lang):
    if item.get("planned"):
        return f'<span class="tag tag-soon">{u("planned", lang)}</span>'
    if item["id"] == "item.weapon.provisional_rivet_caster":
        return f'<span class="tag tag-proto">{u("prototype", lang)}</span>'
    return ""


def bar(value, maximum, color="var(--amber)"):
    pct = clamp(100 * value / maximum, 2, 100) if maximum else 0
    return f'<span class="bar"><span style="width:{pct:.1f}%;background:{color}"></span></span>'


def chip_color(cid):
    """Colour of a power chip (the accent its old class wore; OP.CHIPS)."""
    return "#" + OP.CHIPS[cid]["color"]


def chip_name(cid):
    return OP.POWER_NAMES.get(OP.CHIPS[cid]["power"], cid.split(".")[-1].title())


def chip_chip(cid, lang, link=True):
    inner = f'<i style="background:{chip_color(cid)}"></i>{e(chip_name(cid))}'
    if link:
        return f'<a class="chip" href="operators.html#{OP.CHIPS[cid]["key"]}">{inner}</a>'
    return f'<span class="chip">{inner}</span>'


SVG_ICONS = {
    "explore": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm3.5 6.5-2 5-5 2 2-5 5-2Z"/>',
    "drill": '<path d="M4 10h9l3-2v8l-3-2H4zM16 9l5 3-5 3"/>',
    "gear": '<path d="M12 3 4 6v6c0 4.5 3.4 8.2 8 9 4.6-.8 8-4.5 8-9V6l-8-3Z"/>',
    "crew": '<circle cx="8" cy="9" r="3"/><circle cx="16" cy="9" r="3"/><path d="M2.5 20c.8-3 3-5 5.5-5s4.7 2 5.5 5M10.5 20c.8-3 3-5 5.5-5s4.7 2 5.5 5"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3Z"/>',
    # Barra de pestañas del celular y flecha de volver (2026-12-26)
    "t_home": '<path d="M3.5 11 12 4l8.5 7"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5.5h4V20"/>',
    "t_items": '<rect x="4" y="7.5" width="16" height="12.5" rx="2"/><path d="M9 7.5V6a3 3 0 0 1 6 0v1.5M4 12.5h16M10.5 12.5v2.5h3v-2.5"/>',
    "t_mobs": '<ellipse cx="12" cy="13.5" rx="4.8" ry="6.3"/><path d="M12 9v10.5M9.2 4.5l1.3 2.6M14.8 4.5l-1.3 2.6M7.2 11H3.8M7.2 15H4.3M16.8 11h3.4M16.8 15h2.9M8.3 18.6l-2.3 2M15.7 18.6l2.3 2"/>',
    "t_map": '<path d="M9 4.5 3.5 6.8v13l5.5-2.3 6 2.3 5.5-2.3v-13L15 6.8 9 4.5Z"/><path d="M9 4.5v13M15 6.8v13"/>',
    # Guide (a signpost with two arms: the forks of the path) and Quests (a clipboard with ticks), 0.17.0
    "t_guide": '<path d="M12 21V3"/><path d="M12 5h6.5l2 2.2-2 2.3H12"/><path d="M12 11.5H5.5l-2 2.2 2 2.3H12"/><path d="M9 21h6"/>',
    "t_quests": '<rect x="5" y="4.5" width="14" height="16.5" rx="2"/><path d="M9 4.5V3h6v1.5"/><path d="m8.2 10 1.3 1.3 2.3-2.5M13.5 10.2H16M8.2 15.5l1.3 1.3 2.3-2.5M13.5 15.7H16"/>',
    "t_news": '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15l1.5-2Z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    "back": '<path d="M15 4.5 7.5 12l7.5 7.5"/>',
}

# Pestañas del celular (2026-12-26): Inicio, Objetos, Criaturas, Mapa, Novedades. Cada pagina marca la suya.
# 0.17.0: Guide and Quests join the bar; six tabs fit a 375 px phone, so News moved to the menu (the home page shows the
# latest update) and the news page sits under Home.
TABS = [("index", "index.html", "t_home", L("Home", "Inicio")), ("guide", "guide.html", "t_guide", L("Guide", "Guía")),
        ("quests", "quests.html", "t_quests", L("Quests", "Misiones")), ("items", "items.html", "t_items", L("Items", "Objetos")),
        ("mobs", "bestiary.html", "t_mobs", L("Creatures", "Criaturas")), ("map", "world.html#map", "t_map", L("Map", "Mapa"))]


def tab_of(slug):
    # Operators (the page and its wiki twin) is a how-to-play page like the story and manual: it sits under Home.
    if slug in ("index", "story", "operators", "manual", "wiki/operators", "news"):
        return "index"
    if slug == "guide":
        return "guide"
    if slug in ("quests", "wiki/quests") or slug.startswith("wiki/quest-"):
        return "quests"
    # Bikes are gear you buy: the vehicles page and each bike's page (2026-12-26) sit under Items.
    if slug in ("items", "resources", "wiki/items", "wiki/geology", "wiki/vehicles") or slug.startswith(("wiki/item-", "wiki/material-", "wiki/vehicle-")):
        return "items"
    if slug in ("bestiary", "wiki/creatures") or slug.startswith(("wiki/mob-", "wiki/faction-")):
        return "mobs"
    if slug in ("world", "wiki/zones") or slug.startswith("wiki/zone-"):
        return "map"
    return ""


def tabbar(lang, slug, up):
    cur = tab_of(slug)
    links = "".join(f'<a href="{up}{href}"{" aria-current=" + chr(34) + "page" + chr(34) if k == cur else ""}>{svg(ico, "ico")}<span>{e(lab[lang])}</span></a>'
                    for k, href, ico, lab in TABS)
    return f'<nav class="tabbar" aria-label="{"Sections" if lang == "en" else "Secciones"}">{links}</nav>'


def quicknav(lang, slug, up):
    """Escritorio angosto (769-1320 px), donde el menu completo va al ☰: las secciones de las pestañas quedan a la vista."""
    cur = tab_of(slug)
    links = "".join(f'<a href="{up}{href}"{" aria-current=" + chr(34) + "page" + chr(34) if k == cur else ""}>{e(lab[lang])}</a>'
                    for k, href, _i, lab in TABS if k != "index")
    ncur = ' aria-current="page"' if slug == "news" else ""
    links += f'<a href="{up}news.html"{ncur}>{e(L("News", "Novedades")[lang])}</a>'
    wcur = ' aria-current="page"' if slug.startswith("wiki/") and not cur else ""
    return f'<nav class="quicknav" aria-label="{"Main sections" if lang == "en" else "Secciones principales"}">{links}<a href="{up}wiki/index.html"{wcur}>Wiki</a></nav>'


def back_link(body, lang):
    """Pagina interna del wiki: la flecha de la barra vuelve al ultimo enlace de las migas (su padre)."""
    m = re.search(r'<nav class="crumbs"[^>]*>(.*?)</nav>', body, re.S)
    links = re.findall(r'<a href="([^"]+)">([^<]+)</a>', m.group(1)) if m else []
    if not links:
        return ""
    href, label = links[-1]
    aria = ("Back to " if lang == "en" else "Volver a ") + html.unescape(label)
    return f'<a class="backbtn" href="{href}" aria-label="{e(aria)}">{svg("back")}<span>{label}</span></a>'



def svg(name, cls="ico"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{SVG_ICONS[name]}</svg>')


# --- Intro de terminal (2026-10-11): sólo portada, primera visita; ver site.js ----------------
INTRO_HEAD = ('<script>try{if(!localStorage.getItem("dk-intro")&&!/[?&]nointro/.test(location.search))'
              'document.documentElement.classList.add("dk-intro-on")}catch(e){}</script>\n')


def logo_file(lang):
    """The wordmark with its tagline: EN 'WHAT LIES BELOW', ES 'LO QUE YACE DEBAJO' (deepkin_logo_es.png: the game's
    logo with the English tagline erased and the Spanish one drawn in its place, like the v4 teaser's end card)."""
    return "deepkin_logo_es.png" if lang == "es" else "deepkin_logo.png"


def logo_alt(lang):
    return "DEEPKIN — Lo que yace debajo" if lang == "es" else "DEEPKIN — What lies below"


def intro_html(lang):
    skip = "Skip ▸" if lang == "en" else "Saltar ▸"
    return (f'<div class="dk-intro" id="dk-intro" role="dialog" aria-label="DEEPKIN"><canvas class="dki-rain" aria-hidden="true"></canvas>'
            f'<div class="dki-bar" aria-hidden="true"><i></i></div><div class="dki-in"><pre class="dki-log" aria-hidden="true"></pre>'
            f'<p class="dki-big" aria-live="polite"></p><img class="dki-logo" src="../assets/img/{logo_file(lang)}" alt="{logo_alt(lang)}" width="1356" height="559"></div>'
            f'<button type="button" class="dki-skip">{skip}</button><div class="dki-scan" aria-hidden="true"></div></div>\n')


# --- Layout ------------------------------------------------------------------
def page(lang, slug, title, body, desc=None, extra_head="", body_class="", alt=None):
    """slug puede llevar subcarpetas ("wiki/item-x"): las rutas relativas suben lo necesario (2026-10-10)."""
    other = "es" if lang == "en" else "en"
    up = "../" * slug.count("/")
    alt = alt or slug
    nav = ""
    own = {x for x, _l in NAV}
    for s, label in NAV:
        # Vehicles (2026-12-26) marks the vehicles page and every bike page; Wiki marks the rest of the wiki.
        hit = s == slug or (s == "wiki/vehicles" and slug.startswith("wiki/vehicle-"))
        hit = hit or (s == "wiki/index" and slug.startswith("wiki/") and slug not in own and not slug.startswith("wiki/vehicle-"))
        cur = ' aria-current="page"' if hit else ""
        nav += f'<a href="{up}{s}.html"{cur}>{e(label[lang])}</a>'
    full_title = "DEEPKIN — " + u("what_lies_below", lang) if slug == "index" else f"{title} · DEEPKIN"
    search_btn = (f'<button class="searchbtn" type="button" data-search-open aria-label="{e(u("search", lang))}">'
                  f'{svg("search")}<span>{e(u("search", lang))}</span><kbd>/</kbd></button>')
    back = back_link(body, lang) if slug.startswith("wiki/") and slug != "wiki/index" else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc or u('site_desc', lang))}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc or u('site_desc', lang))}">
<meta property="og:image" content="{up}../assets/img/concept/hero.jpg">
<meta name="theme-color" content="#0b0d0c">
<link rel="manifest" href="{up}manifest.webmanifest">
<link rel="apple-touch-icon" href="{up}../assets/img/app/apple-touch-icon.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="DEEPKIN">
<link rel="alternate" hreflang="{other}" href="{up}../{other}/{alt}.html">
<link rel="icon" href="{up}../assets/img/deepkin_mark.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500;600&family=Newsreader:opsz,wght@6..72,300;6..72,400&family=Saira+Condensed:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}../assets/css/site.css">
<script>document.documentElement.classList.add("js")</script>
{INTRO_HEAD if slug == "index" else ""}{extra_head}
</head>
<body class="{body_class}" data-lang="{lang}" data-root="{up}">
{intro_html(lang) if slug == "index" else ""}<a class="skip" href="#main">{'Skip to content' if lang == 'en' else 'Saltar al contenido'}</a>
<header class="topbar{' has-back' if back else ''}">
  {back}<a class="brand" href="{up}index.html" aria-label="DEEPKIN"><img src="{up}../assets/img/deepkin_mark.png" alt="" width="22" height="22"><span>DEEPKIN</span></a>
  {quicknav(lang, slug, up)}
  <nav class="mainnav" id="mainnav">{nav}<a class="navlang" href="{up}../{other}/{alt}.html" hreflang="{other}" data-setlang="{other}">{svg('globe')}<span>{u('switch_lang', lang)}</span></a></nav>
  {search_btn}
  <a class="lang" href="{up}../{other}/{alt}.html" hreflang="{other}" data-setlang="{other}">{svg('globe')}<span>{u('switch_lang', lang)}</span></a>
  <button class="navtoggle" aria-controls="mainnav" aria-expanded="false" aria-label="{'Menu' if lang == 'en' else 'Menú'}">{svg('menu', 'ico ico-open')}{svg('close', 'ico ico-close')}</button>
</header>
<div class="depth" aria-hidden="true"><span class="depth-line"><span class="depth-fill"></span></span><span class="depth-val">0000 m</span></div>
<main id="main">
{body}
</main>
<footer class="foot">
  <div class="foot-in">
    <div class="foot-brand"><img src="{up}../assets/img/{logo_file(lang)}" alt="{logo_alt(lang)}" width="220" height="91" loading="lazy"></div>
    <p>{u('footer_note', lang)}</p>
    <nav>{nav}</nav>
    <p class="signal">261.6.66</p>
  </div>
</footer>
<div class="search" id="search" hidden role="dialog" aria-modal="true" aria-label="{e(u('search', lang))}">
  <div class="search-box">
    <div class="search-in">{svg('search')}<input type="search" id="search-q" placeholder="{e(u('search_ph', lang))}" autocomplete="off" spellcheck="false" aria-controls="search-res">
    <button type="button" class="search-x" data-search-close aria-label="{'Close' if lang == 'en' else 'Cerrar'}">Esc</button></div>
    <div class="search-chips" id="search-chips" role="group" aria-label="{'Filter' if lang == 'en' else 'Filtrar'}">{search_chips(lang)}</div>
    <ul class="search-res" id="search-res" role="listbox"></ul>
    <p class="search-hint">{e(u('search_hint', lang))}</p>
  </div>
</div>
{tabbar(lang, slug, up)}
<script src="{up}../assets/js/site.js"></script>
</body>
</html>
"""


SEARCH_CHIPS = [("all", L("All", "Todo")), ("item", L("Items", "Objetos")), ("mob", L("Creatures", "Criaturas")), ("zone", L("Places", "Lugares")),
                ("quest", L("Quests", "Misiones")), ("npc", L("People", "Gente")), ("mech", L("Mechanics", "Mecánicas"))]


def search_chips(lang):
    """Filter chips of the search dialog (search v2, 2026-12-30)."""
    return "".join(f'<button type="button" class="chip" data-f="{k}" aria-pressed="{"true" if k == "all" else "false"}">{e(lab[lang])}</button>'
                   for k, lab in SEARCH_CHIPS)


def home_search(lang):
    """Search first on the home page (companion plan): a big box that opens the site search."""
    ph = "Search an item, creature, place, quest…" if lang == "en" else "Buscá un objeto, criatura, lugar, misión…"
    quick = [("guide.html", L("Guide", "Guía")), ("wiki/hunting-places.html", L("Hunting", "Caza")), ("quests.html", L("Quests", "Misiones")),
             ("wiki/trading.html", L("Shops", "Tiendas")), ("world.html#map", L("Map", "Mapa"))]
    links = "".join(f'<a class="chip" href="{h}">{e(lab[lang])}</a>' for h, lab in quick)
    return (f'<div class="home-search" role="search"><button type="button" class="hs-box" data-search-open>'
            f'{svg("search")}<span>{e(ph)}</span><kbd>/</kbd></button><nav class="hs-quick">{links}</nav></div>')


def wiki_header(lang, kicker, title, lead, img=None):
    bg = f'<div class="phead-img" style="background-image:url(../assets/img/{img})"></div>' if img else ""
    return f"""<section class="phead">{bg}
  <div class="wrap">
    <p class="kicker">{e(kicker)}</p>
    <h1>{e(title)}</h1>
    <p class="lead">{e(lead)}</p>
  </div>
</section>"""


def toc(lang, entries):
    links = "".join(f'<a href="#{a}">{e(label)}</a>' for a, label in entries)
    return f'<aside class="toc"><p>{u("on_this_page", lang)}</p><nav>{links}</nav></aside>'


def wiki(lang, entries, content, ghost_toc=False):
    # ghost_toc (2026-10-12): segunda grilla de la misma pagina; repite el indice solo como guia visual (sin foco ni lector).
    t = toc(lang, entries)
    if ghost_toc:
        t = t.replace('<aside class="toc">', '<aside class="toc toc-ghost" aria-hidden="true">', 1).replace("<a href=", '<a tabindex="-1" href=')
    return f'<div class="wrap wiki">{t}<div class="wiki-body">{content}</div></div>'


def section_title(anchor, kicker, title, lead=""):
    lead_html = f'<p class="sec-lead">{e(lead)}</p>' if lead else ""
    return f'<header class="sec-head" id="{anchor}"><p class="kicker">{e(kicker)}</p><h2>{e(title)}</h2>{lead_html}</header>'


# --- Paginas -----------------------------------------------------------------
# Home (0.17.0 redesign): a short hero, the latest update, then a scrollytelling descent (one big in-game picture and one
# line per place, surface to Ironhaven's gate), a style picker into the guide, the arsenal with a 3D model, creatures,
# captures and the call to play. Pictures: assets/img/home/ (frames of the v4 teaser and in-engine stills, webp).
# The player's journey, set by hand (owner's choice, 2027-01-02): where a new operator goes, in order, not a sort by
# depth. The map's depths do not fall steadily along it (Dustline and the Sump are on the surface, Verdant's locks sit
# above the Fungal Depths), so each step is labelled by its stratum (the zone's map `level`), never by invented metres.
DESCENT = [
    ("zone.salt_coast", "home/saltcoast", L("The surface", "La superficie"),
     L("Salt, wind and a dead sea. Nothing up here wants you alive.", "Sal, viento y un mar muerto. Acá arriba nada te quiere vivo.")),
    ("zone.outpost", "home/outpost", L("The Outpost", "The Outpost"),
     L("Every operator starts here, with a crate of gear and a lift down.", "Todo operador empieza acá, con un cajón de equipo y un elevador.")),
    ("zone.dustline", "home/dustline", L("Dustline", "Dustline"),
     L("The trading city. Sell what you found, take a contract, buy cover.", "La ciudad del comercio. Vendé lo que encontraste, tomá un contrato.")),
    ("zone.the_sump", "home/rootfall", L("The Sump", "The Sump"),
     L("A drowned reservoir. Machines and spores fight over the marsh.", "Un embalse ahogado. Máquinas y esporas se pelean el pantano.")),
    ("zone.fungal_depths", "home/fungal", L("The Fungal Depths", "The Fungal Depths"),
     L("Under the Sump, the Bloom glows. Go with friends.", "Debajo del Sump brilla el Bloom. Andá con amigos.")),
    ("zone.verdant_spillway_locks", "home/verdant_iris", L("Verdant Reach", "Verdant Reach"),
     L("Scientists behind a living gate. They want clean water first.", "Científicos detrás de una puerta viva. Primero piden agua limpia.")),
    ("zone.ironhaven_gate_terraces", "home/ironhaven", L("Ironhaven's gate", "La puerta de Ironhaven"),
     L("A city of furnaces behind a sealed door. And more below.", "Una ciudad de hornos tras una puerta sellada. Y más abajo.")),
]
HOME_STYLES = [("melee", "item.weapon.strata_katana", L("Melee", "Cuerpo a cuerpo"), L("Blades and hammers. No ammo.", "Hojas y martillos. Sin balas.")),
               ("firearms", "item.weapon.field_carbine", L("Firearms", "Armas de fuego"), L("Hit from range. Every shot costs.", "Pegá de lejos. Cada tiro cuesta.")),
               ("tech", "item.weapon.arc_emitter", L("Tech", "Tecnología"), L("Energy and spores, on your battery.", "Energía y esporas, con tu batería.")),
               ("tech", "item.drone.kestrel_ii", L("Drones", "Drones"), L("Fly it into the fight.", "Volalo hasta la pelea."))]
HOME_MOBS = ["npc.rustbound_chopper", "npc.bloom_fungal_golem", "npc.greater_dragon", "npc.rustbound_picket_walker",
             "npc.burrowborn_pit_wyrm", "npc.rustbound_sluice_maw"]
HOME_3D = "item.weapon.wyrmtooth_saw"
# How to join the closed test: set the invite link here when there is a public one; until then the button opens the manual.
JOIN_URL = None


def descent(lang):
    en = lang == "en"
    zones = {z["id"]: z for z in json.load(open(os.path.join(ROOT, "data", "world", "world_map.json")))["zones"]}
    steps = ""
    order = DESCENT  # journey order, hand-set above
    for i, (zid, img, name, line) in enumerate(order):
        lv = zones.get(zid, {}).get("level", 0) or 0
        depth = (f"{'Level' if en else 'Nivel'} {str(lv).replace('-', '−')}" if lv
                 else ("Surface" if en else "Superficie"))
        last = i == len(order) - 1
        steps += (f'<li class="dsc-step" data-i="{i}" data-img="../assets/img/{img}.webp" data-img-s="../assets/img/{img}_800.webp" data-depth="{e(depth)}">'
                  f'<figure class="dsc-own">{shot(img)}</figure>'
                  f'<div class="dsc-card"><p class="dsc-m">{e(depth)}</p><h2>{e(name[lang])}</h2><p>{e(line[lang])}</p>'
                  f'<a class="textlink" href="world.html?zone={zid}#map">{"On the map" if en else "En el mapa"} {svg("arrow")}</a>'
                  + (f' <a class="btn btn-solid dsc-go" href="guide.html">{"Start your path" if en else "Empezá tu camino"} {svg("arrow")}</a>' if last else "")
                  + '</div></li>')
    return (f'<section class="descent" id="descent" aria-label="{"The descent" if en else "El descenso"}">'
            f'<div class="dsc-stage" aria-hidden="true"><div class="dsc-imgs"></div><div class="dsc-shade"></div>'
            f'<div class="dsc-gauge"><span class="dsc-line"><i></i></span><b class="dsc-val">{"Surface" if en else "Superficie"}</b></div></div>'
            f'<ol class="dsc-steps">{steps}</ol></section>')


def page_index(lang):
    en = lang == "en"
    S = STORY[lang]
    WK, _MX = _wk()
    wlist = sorted([w for w in WEAPONS if not w.get("planned") and "provisional" not in w["id"] and has_icon(w["id"])], key=lambda w: -base_damage(w))[:8]
    weapons = "".join(
        f'<a class="wthumb reveal" href="items.html#{e(w["id"])}">{icon(w["id"], alt=w["display_name"])}<span>{e(w["display_name"])}</span><b>{base_damage(w)}</b></a>'
        for w in wlist)
    feat = ITEMS.get(HOME_3D)
    model = ""
    if feat and WK.has_model(HOME_3D):
        label = "Rotate in 3D" if en else "Girar en 3D"
        model = (f'<a class="home-3d-name" href="wiki/{SL.item(HOME_3D)[5:]}">{e(feat["display_name"])}</a>'
                 f'<div class="home-3d"><div class="wk-3d" data-glb="../assets/models/{HOME_3D}.glb" data-poster="../assets/img/icons/{HOME_3D}.png"'
                 f' data-alt="{e(feat["display_name"])}" data-src="{WK.MODEL_VIEWER_SRC}">{icon(HOME_3D, "wk-icon", feat["display_name"])}'
                 f'<button type="button" class="wk-3d-btn" aria-label="{e(label)}: {e(feat["display_name"])}"><span>3D</span></button></div></div>')
    styles = "".join(
        f'<a class="style-card reveal" href="guide.html?style={k}">{icon(iid, "sc-ico", "") if has_icon(iid) else ""}'
        f'<span class="sc-name">{e(name[lang])}</span><span class="sc-line">{e(line[lang])}</span></a>'
        for k, iid, name, line in HOME_STYLES)
    mobs = ""
    for mid in HOME_MOBS:
        m = next((x for x in NPCS if x["id"] == mid), None)
        if m and os.path.exists(os.path.join(ROOT, "assets", "img", "mobs", mid + ".webp")):
            mobs += (f'<a class="mob-card reveal" href="wiki/{SL.mob(mid)[5:]}"><img src="../assets/img/mobs/{mid}.webp" alt="" width="320" height="320" loading="lazy" decoding="async">'
                     f'<span>{e(m["display_name"])}</span></a>')
    gallery_imgs = ["home/nursery", "home/westgate", "shots/world_salt_pit", "shots/world_dustline_market", "shots/world_underworks_wyrm_lair", "shots/world_floodlands"]
    gallery = "".join(f'<figure class="reveal">{shot(g)}</figure>' for g in gallery_imgs)
    join = JOIN_URL or "manual.html"
    body = f"""
<section class="hero hero-lite">
  <div class="hero-img" style="background-image:url(../assets/img/concept/hero.jpg)"></div>
  <div class="hero-dark"></div>
  <div class="hero-in">
    <p class="kicker hero-kicker">{e(u('early', lang))}</p>
    <h1 class="hero-logo"><img src="../assets/img/{logo_file(lang)}" alt="{logo_alt(lang)}" width="1356" height="559"></h1>
    <p class="hero-sub">{'A co-op action RPG under the ground. Dig, fight, trade, and decide when to come back.' if en else 'Un RPG de acción cooperativo bajo tierra. Cavá, peleá, comerciá y decidí cuándo volver.'}</p>
    {home_search(lang)}
    <div class="cta">
      <a class="btn btn-solid" href="guide.html">{'Start your path' if en else 'Empezá tu camino'} {svg('arrow')}</a>
      <a class="btn" href="#descent">{'Go down' if en else 'Bajá'} ↓</a>
    </div>
  </div>
</section>

{latest_card(lang)}
{descent(lang)}

<section class="wrap block">
  {section_title('style', '01', 'Pick your style' if en else 'Elegí tu estilo', 'No classes: your gear decides. The guide takes it from there.' if en else 'No hay clases: decide tu equipo. La guía sigue desde ahí.')}
  <div class="style-cards">{styles}</div>
</section>

<section class="block block-dark">
  <div class="wrap split">
    <div>
      {section_title('arsenal', '02', 'Arsenal', 'Chainsaws, rifles, spore projectors and relay blades. Anyone can carry any of them.' if en else 'Motosierras, rifles, proyectores de esporas y cuchillas. Cualquiera puede llevar cualquiera.')}
      {model}
      <a class="btn" href="items.html#weapons">{u('open_archive', lang)} {svg('arrow')}</a>
    </div>
    <div class="wthumbs">{weapons}</div>
  </div>
</section>

<section class="wrap block">
  {section_title('bestiary', '03', 'What waits below' if en else 'Lo que espera abajo', 'They hit hard and they come back. Learn them first.' if en else 'Pegan fuerte y vuelven. Conocelos antes.')}
  <div class="mob-cards">{mobs}</div>
  <a class="btn" href="bestiary.html">{'Bestiary' if en else 'Bestiario'} {svg('arrow')}</a>
</section>

<section class="wrap block">
  {section_title('gallery', '04', 'From the field' if en else 'Desde el campo', 'Captures from the current build.' if en else 'Capturas de la versión actual.')}
  <div class="gallery">{gallery}</div>
</section>

<section class="closing">
  <div class="wrap">
    <p class="closing-q">{e(S['ending'])}</p>
    <p class="closing-sub">{'DEEPKIN is in a closed test. Read the manual before your first shift.' if en else 'DEEPKIN está en prueba cerrada. Leé el manual antes de tu primer turno.'}</p>
    <div class="cta"><a class="btn btn-solid" href="{join}">{'How to play' if en else 'Cómo jugar'} {svg('arrow')}</a>
    <a class="btn" href="guide.html">{'The guide' if en else 'La guía'}</a></div>
  </div>
</section>
"""
    return page(lang, "index", "DEEPKIN", body, body_class="home", extra_head='<script defer src="../assets/js/home.js"></script>')


# --- Novedades (2026-12-25): notas de version para los jugadores, datos en src/news.py ------------------------
RADIO_UI = {
    "en": {"hint": "› DRAG THE DIAL · OR TAP A LINE", "search": "› SEARCHING…", "lock": "LOCK", "noise": "› ░▒░ static ░▒░░▒",
           "on": "SOUND ON", "off": "SOUND OFF", "dial": "Tuning dial, 87.5 to 108 MHz", "fall": "Waterfall: bright lines are stations. Tap one to jump to it."},
    "es": {"hint": "› ARRASTRÁ EL DIAL · O TOCÁ UNA LÍNEA", "search": "› BUSCANDO…", "lock": "LOCK", "noise": "› ░▒░ estática ░▒░░▒",
           "on": "SONIDO SÍ", "off": "SONIDO NO", "dial": "Dial de sintonía, de 87,5 a 108 MHz", "fall": "Cascada: las líneas brillantes son estaciones. Tocá una para saltar a ella."},
}


def radio_demo(lang):
    """The news page's draggable radio (0.12.0): the LOCAL stations from data/wayfarer/radio.json, drawn by assets/js/radio.js."""
    try:
        rd = json.load(open(os.path.join(ROOT, "data", "wayfarer", "radio.json")))
    except (OSError, ValueError):
        return ""
    band = rd.get("bands", {}).get("local", {"min_khz": 87500, "max_khz": 108000})
    st = [{"f": x["khz"] / 1000, "name": x["name"], "call": x.get("call", ""), "kind": x.get("kind", ""),
           "s": round(min(1.0, max(s_["power"] for s_ in x.get("sources", [{"power": .5}]))), 2), "lines": x.get("lines", [])}
          for x in rd.get("stations", []) if x.get("band") == "local"]
    data = {"lo": band["min_khz"] / 1000, "hi": band["max_khz"] / 1000, "start": 94.0, "stations": st, "ui": RADIO_UI[lang]}
    ui = RADIO_UI[lang]
    return f"""<div class="ncard-media ncard-radio" data-radio>
  <div class="rx-top"><span class="rx-band">RX-1 · LOCAL</span><b class="rx-freq">94.00</b><span class="rx-unit">MHZ · FM</span>
    <span class="rx-meter" aria-hidden="true">{"<i></i>" * 10}</span>
    <button type="button" class="rx-snd" aria-pressed="false">{e(ui["off"])}</button></div>
  <canvas class="rx-fall" width="256" height="64" role="img" aria-label="{e(ui["fall"])}"></canvas>
  <canvas class="rx-scope" width="256" height="24" aria-hidden="true"></canvas>
  <div class="rx-dial" role="slider" tabindex="0" aria-label="{e(ui["dial"])}" aria-valuemin="{data["lo"]}" aria-valuemax="{data["hi"]}" aria-valuenow="94" aria-valuetext="94.00 MHz"><canvas width="600" height="52"></canvas></div>
  <p class="rx-log" aria-live="polite">{e(ui["hint"])}</p>
  <script type="application/json" class="rx-data">{json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}</script>
</div>"""


def news_media(m, alt="", lang="en"):
    if not m:
        return ""
    kind, val = m
    if kind == "radio":
        return radio_demo(lang)
    if kind == "shot":
        inner = f'<img src="../assets/img/{val}_800.webp" alt="{e(alt)}" width="800" height="450" loading="lazy" decoding="async">'
    elif kind == "img":
        inner = f'<img src="../assets/img/{val}" alt="{e(alt)}" width="800" height="450" loading="lazy" decoding="async">'
    elif kind == "icon":
        return f'<div class="ncard-media ncard-icon">{icon(val, alt=alt)}</div>'
    elif kind == "mob":
        return (f'<div class="ncard-media ncard-icon"><img class="mob" src="../assets/img/mobs/{val}.webp" alt="{e(alt)}" '
                f'width="320" height="320" loading="lazy" decoding="async"></div>')
    elif kind == "term":
        lines = "".join(f'<span>{e(x)}</span>' for x in val)
        return f'<div class="ncard-media ncard-term" aria-hidden="true"><pre>{lines}</pre></div>'
    else:
        return ""
    return f'<div class="ncard-media">{inner}</div>'


def news_when(r, lang):
    return f'<time datetime="{r["date"]}">{e(t(r["when"], lang))}</time>'


def page_news(lang):
    en = lang == "en"
    jump = "".join(f'<a href="#{r["id"]}"><b>{e(t(r["version"], lang))}</b><span>{e(t(r["when"], lang))}</span></a>' for r in NEWS.RELEASES)
    rels = ""
    for i, r in enumerate(NEWS.RELEASES):
        cards = ""
        for card in r["cards"]:
            title = card["title"][lang]
            link = ""
            if card.get("link"):
                href, label = card["link"]
                link = f'<a class="textlink" href="{href}">{e(label[lang])} {svg("arrow")}</a>'
            cls = ("" if card.get("media") else " ncard-plain") + (" ncard-wide" if card.get("wide") else "")
            cards += (f'<article class="ncard{cls}">{news_media(card.get("media"), title, lang)}'
                      f'<div class="ncard-body"><h3>{e(title)}</h3><p>{e(card["text"][lang])}</p>{link}</div></article>')
        latest = f'<span class="tag rel-latest">{"Latest" if en else "Última"}</span>' if i == 0 else ""
        rels += f"""<section class="rel" id="{r['id']}">
  <header class="rel-head"><p class="rel-meta"><span class="rel-ver">{e(t(r['version'], lang))}</span>{news_when(r, lang)}{latest}</p>
  <h2>{e(r['headline'][lang])}</h2><p class="sec-lead">{e(r['lead'][lang])}</p></header>
  <div class="ncards">{cards}</div>
</section>
"""
    body = f"""{wiki_header(lang, 'Field bulletin' if en else 'Boletín de campo', "What's new" if en else 'Novedades',
                        'What changed in each update, newest first.' if en else
                        'Qué cambió en cada actualización, de la más nueva a la más vieja.',
                        'shots/world_underworks_station.webp')}
<div class="wrap news">
  {f'<nav class="rel-jump" aria-label="{"Releases" if en else "Versiones"}">{jump}</nav>' if len(NEWS.RELEASES) > 1 else ''}
  {rels}
</div>
"""
    radio = any(cd.get("media") and cd["media"][0] == "radio" for r in NEWS.RELEASES for cd in r["cards"])
    return page(lang, "news", "What's new" if en else "Novedades", body,
                extra_head='<script defer src="../assets/js/radio.js"></script>' if radio else "",
                desc=("DEEPKIN release notes: what changed in each update." if en else
                      "Notas de versión de DEEPKIN: qué cambió en cada actualización."))


def latest_card(lang):
    """Tarjeta compacta de la portada con la ultima version (NEWS.RELEASES[0])."""
    en = lang == "en"
    r = NEWS.RELEASES[0]
    cover = r.get("cover") or next((cd["media"] for cd in r["cards"] if cd.get("media") and cd["media"][0] in ("img", "shot")), None)
    thumb = news_media(cover).replace("ncard-media", "latest-img") if cover else ""
    items = "".join(f'<li>{e(cd["title"][lang])}</li>' for cd in r["cards"][:4])
    return f"""<section class="wrap latest-wrap">
  <a class="latest reveal" href="news.html#{r['id']}">
    {thumb}
    <div class="latest-body">
      <p class="kicker">{'Latest update' if en else 'Última actualización'} · {e(t(r['version'], lang))} · {news_when(r, lang)}</p>
      <h2>{e(r['headline'][lang])}</h2>
      <ul>{items}</ul>
      <span class="textlink">{"What's new" if en else 'Novedades'} {svg('arrow')}</span>
    </div>
  </a>
</section>
"""


def civ_pattern(cid, lang):
    """"Bastion pattern" / "patrón Bastion": the chip a civilisation's workshops cut."""
    return f"{chip_name(cid)} pattern" if lang == "en" else f"patrón {chip_name(cid)}"


def page_story(lang):
    S = STORY[lang]
    out = []
    chapters_nav = []
    for i, (title, blocks) in enumerate(S["chapters"]):
        anchor = f"ch{i + 1}"
        chapters_nav.append((anchor, title))
        parts = []
        for kind, val in blocks:
            if kind == "p":
                parts.append(f'<p class="reveal">{e(val)}</p>')
            elif kind == "beat":
                parts.append(f'<p class="beat reveal">{e(val)}</p>')
            elif kind == "big":
                parts.append(f'<p class="big reveal">{e(val)}</p>')
            elif kind == "q":
                parts.append('<div class="maybe reveal">' + "".join(f"<p>{e(x)}</p>" for x in val) + "</div>")
            elif kind == "signal":
                parts.append(f'<p class="signal-line reveal">{e(val)} <span class="scramble" data-text="261.6.66">261.6.66</span></p>')
            elif kind == "cities":
                cards = ""
                for cid, (city, line) in S["cities"].items():
                    cards += (f'<a class="city reveal" href="operators.html#{OP.CHIPS[cid]["key"]}" style="--c:{chip_color(cid)}">'
                              f'<span class="city-name">{e(city)}</span><span class="city-civ">{e(OP.CHIPS[cid]["civ"][lang])} · {e(civ_pattern(cid, lang))}</span>'
                              f'<span class="city-line">{e(line)}</span></a>')
                parts.append(f'<div class="cities">{cards}</div>')
        out.append(f'<section class="chapter" id="{anchor}"><p class="chapter-n">{u("chapter", lang)} {["I", "II", "III", "IV"][i]}</p>'
                   f'<h2 class="reveal">{e(title)}</h2>{"".join(parts)}</section>')
    chap_links = "".join(f'<a href="#{a}"><span>{["I", "II", "III", "IV"][i]}</span>{e(tt)}</a>' for i, (a, tt) in enumerate(chapters_nav))
    body = f"""
<section class="story-hero">
  <div class="story-hero-img" style="background-image:url(../assets/img/concept/tile_deep.jpg)"></div>
  <div class="wrap narrow">
    <p class="kicker">DEEPKIN · 2318</p>
    <h1>{e(S['title'])}</h1>
    <nav class="chapnav">{chap_links}</nav>
  </div>
</section>
<article class="story wrap narrow">
{''.join(out)}
<div class="story-end">
  <p class="big reveal">{e(S['ending'])}</p>
  <p class="decrypt reveal"><span class="scramble" data-text="261.6.66">261.6.66</span></p>
  <a class="btn reveal" href="operators.html">{u('meet_operators', lang)} {svg('arrow')}</a>
</div>
</article>
"""
    return page(lang, "story", S["title"], body, body_class="story-page")


# --- Operadores (0.10.0, 2026-12-26): sin clases. Un cuerpo para todos, el aspecto, los chips de poder en MOD I y la
# velocidad que da el equipo. Datos: los chips (data/items/item_chip_*.json), data/appearance y las constantes de las
# reglas (src/operators.py). Reemplaza a la pagina de clases; classes.html redirige aca.
def chip_sources(cid, lang):
    """Where a chip comes from: the chip case, traders (price), crates and caches with their chance (wiki data)."""
    WK, MX = _wk()
    en = lang == "en"
    out = []
    for kind, a, q, extra in WK.FOUND.get(cid, []):
        if kind == "crate":
            pick = (ITEMS.get(a) or {}).get("pick")
            where = [x[1] for x in WK.FOUND.get(a, []) if x[0] == "placed"]
            at = (" · " + ", ".join(WK.lk(z, here="") for z in where)) if where else ""
            if isinstance(extra, tuple) and extra[0] == "one_of":
                out.append(f'{WK.lk(a, here="")}{at} <small>{pct_txt(extra[1], lang)} {"one random chip" if en else "un chip al azar"}</small>')
            elif pick:
                out.append(f'{WK.lk(a, here="")}{at} <small>{"free: take one of the four, once" if en else "gratis: elegís uno de los cuatro, una vez"}</small>')
            else:
                out.append(f'{WK.lk(a, here="")}{at}')
        elif kind == "cache":
            share = f' {"one random chip" if en else "un chip al azar"}' if len(extra) > 2 else ""
            out.append(f'<a href="wiki/excavations.html#caches">{"VDI excavation caches" if en else "Cofres de excavación VDI"}</a> '
                       f'<small>{"tier" if en else "rango"} {WK.cache_tiers(extra, lang)} · {pct_txt(q, lang)}{share}</small>')
    for npc, b, sl, stock in MX.shop_rows_for(cid):
        bits = []
        if b is not None:
            bits.append(f'${num(b, lang)}')
        if sl is not None:
            bits.append(f'{"buys back at" if en else "lo recompra a"} {num(sl, lang)}')
        if stock:
            bits.append(f'{"stock" if en else "stock"} {num(stock, lang)}')
        out.append(f'{WK.lk(npc, here="")} <small>{" · ".join(bits)}</small>')
    return out


def chip_section(cid, lang):
    en = lang == "en"
    ch, it, sp = OP.CHIPS[cid], ITEMS[cid], OP.chip_spec(ITEMS, cid)
    pw, col, k = ch["power"], chip_color(cid), ch["portrait"]
    b = OP.body()
    mult = OP.POWER_MULT.get(pw)
    acc, hg = OP.accent(ch["accent"]), OP.headgear(ch["headgear"])
    keys = ", ".join(f'<a href="wiki/skills.html#{SL.skill_anchor(f)}">{e(FAMILIES.get(f, {}).get(lang, f))}</a>' for f in sp.get("key_skills", []))
    src = "".join(f"<li>{x}</li>" for x in chip_sources(cid, lang))
    look = (f'Shown in the {acc["name"]} accent and the {hg["name"]} headgear, the look old {ch["old_class"]} operators kept.' if en
            else f'Acá con el acento {acc["name"]} y el equipo de cabeza {hg["name"]}, el aspecto que conservaron los operadores que eran {ch["old_class"]}.')
    return f"""<section class="cls" id="{ch['key']}" style="--c:{col}">
  <div class="cls-top">
    <figure class="cls-art"><picture><source media="(max-width: 720px)" srcset="../assets/img/classes/class_{k}_600.webp"><img src="../assets/img/classes/class_{k}.webp" alt="{e(look)}" width="960" height="1200" loading="lazy" decoding="async"></picture></figure>
    <div class="cls-intro">
      <p class="kicker">{'Power chip' if en else 'Chip de poder'} · {e(civ_pattern(cid, lang))}</p>
      <h2>{e(chip_name(cid).upper())}</h2>
      <p class="cls-fantasy">{e(ch['role'][lang])}</p>
      <p>{e(ch['pitch'][lang])}</p>
      <p class="cls-role"><span>{'Look shown' if en else 'Aspecto'}</span>{e(acc['name'])} · {e(hg['name'])}</p>
    </div>
    <div class="cls-radar cls-chipart"><a href="{SL.item(cid)}">{icon(cid, alt=it['display_name'])}</a><p><a href="{SL.item(cid)}">{e(it['display_name'])}</a><small>MOD I · {num(it.get('weight', 0), lang)} kg</small></p></div>
  </div>
  <div class="cls-grid three">
    <div class="panel skill"><p class="key">C</p><p class="kicker">{'Power' if en else 'Poder'}</p><h4>{e(chip_name(cid))}</h4><p>{e(ch['power_desc'][lang])}</p>
      <p class="skill-meta">{u('cooldown', lang)} {num(OP.power_cooldown(pw), lang)} s · {num(OP.power_cost(pw), lang)} {u('energy', lang).lower()}{f' · ×{num(mult, lang)}' if mult else ''}</p></div>
    <div class="panel skill"><p class="key key-p">P</p><p class="kicker">{u('passive', lang)}</p><h4>{e(OP.passive_name(sp.get('passive', '')))}</h4><p>{e(ch['passive_desc'][lang])}</p>
      <p class="skill-meta">{'Always on while the chip is worn' if en else 'Siempre activa mientras llevás el chip'}</p></div>
    <div class="panel skill"><p class="kicker">{'Key skills' if en else 'Habilidades clave'}</p><h4>{'Cheaper energy' if en else 'Energía más barata'}</h4>
      <p>{keys}</p><p>{(f'Your best key skill cuts every energy cost you pay (Dash, power, energy-weapon shots) by up to {num(round(b["max_eff"] * 100), lang)}% at skill {b["eff_skill"]}.' if en
          else f'Tu mejor habilidad clave baja todo costo de energía que pagás (Dash, poder, disparos de armas de energía) hasta un {num(round(b["max_eff"] * 100), lang)}% con habilidad {b["eff_skill"]}.')}</p></div>
  </div>
  <figure class="cls-power"><picture><source media="(max-width: 720px)" srcset="../assets/img/classes/class_{k}_power_600.webp"><img src="../assets/img/classes/class_{k}_power.webp" alt="{e(chip_name(cid))}" width="1200" height="675" loading="lazy" decoding="async"></picture>
    <figcaption><b>{e(chip_name(cid))}</b> · {e(ch['power_desc'][lang])}</figcaption></figure>
  <div class="panel"><h3>{'Where to get it' if en else 'Dónde conseguirlo'}</h3><ul class="srclist">{src}</ul></div>
</section>"""


def page_operators(lang):
    en = lang == "en"
    b = OP.body()
    lvl = u("level", lang).lower()
    entries = [("body", "The operator" if en else "El operador"), ("look", "Your look" if en else "Tu aspecto"),
               ("chips", "Power chips" if en else "Chips de poder")]
    entries += [(OP.CHIPS[c]["key"], chip_name(c)) for c in OP.CHIP_IDS]
    entries += [("speed", "Speed from gear" if en else "Velocidad del equipo"), ("kit", "Starter kit" if en else "Equipo inicial")]
    # El cuerpo
    def lvl_txt(v, unit=""):
        return f'+{num(v, lang)}{unit}/{lvl}'
    stats = [(u("health", lang), num(b["health"], lang), lvl_txt(b["health_lvl"])),
             (u("energy", lang), num(int(b["energy"]), lang), f'+{num(round(b["energy_lvl"] * 100, 1), lang)}%/{lvl}'),
             (u("carry", lang), f'{num(int(b["carry"]), lang)} kg', lvl_txt(b["carry_lvl"], " kg")),
             (u("move_speed", lang), num(b["speed"], lang), "m/s × " + ("gear" if en else "equipo")),
             (u("armor", lang), num(int(b["armor"]), lang), "+ " + ("gear" if en else "equipo")),
             (u("resistance", lang), num(int(b["res"]), lang), "+ " + ("gear" if en else "equipo"))]
    stat_html = "".join(f'<div class="st"><dt>{e(n_)}</dt><dd>{v}<small>{e(s_)}</small></dd></div>' for n_, v, s_ in stats)
    body_sec = (section_title("body", "One body" if en else "Un cuerpo", "The operator" if en else "El operador",
                              "There are no classes any more. Everyone goes down in the same body and grows the same way; your gear decides how hard you hit, how much you shrug off and how fast you move."
                              if en else "Ya no hay clases. Todos bajan con el mismo cuerpo y crecen igual; tu equipo decide cuánto pegás, cuánto aguantás y qué tan rápido te movés.")
                + f"""<div class="cls-grid">
  <div class="panel"><h3>{'At level 1' if en else 'En nivel 1'}</h3><dl class="stats">{stat_html}</dl>
    <p class="note">{(f'Energy is with Battery Cell I (rating 100); better cells multiply it. Level 10: {num(b["health"] + 9 * b["health_lvl"], lang)} health, {num(int(b["carry"] + 9 * b["carry_lvl"]), lang)} kg.' if en
        else f'La energía es con la Battery Cell I (potencia 100); las mejores celdas la multiplican. Nivel 10: {num(b["health"] + 9 * b["health_lvl"], lang)} de vida, {num(int(b["carry"] + 9 * b["carry_lvl"]), lang)} kg.')}</p></div>
  <div class="panel"><h3>{'What that means' if en else 'Qué significa'}</h3><ul class="plain">
    <li>{'Your hit is weapon × skill × traits: no class coefficient, no attribute bonus.' if en else 'Tu golpe es arma × habilidad × rasgos: sin coeficiente de clase ni bono de atributo.'}</li>
    <li>{'Every weapon skill trains at the same rate. Pick up anything and get good with it.' if en else 'Toda habilidad de arma entrena al mismo ritmo. Agarrá cualquier arma y mejorá con ella.'}</li>
    <li>{(f'Q is Dash for everyone: {num(b["dash_cd"], lang)} s cooldown, {num(b["dash_cost"], lang)} energy at level 1.' if en else f'La Q es el Dash para todos: {num(b["dash_cd"], lang)} s de recarga, {num(b["dash_cost"], lang)} de energía en nivel 1.')}</li>
    <li>{'C fires the power of the chip you wear. No chip, no power (the HUD reads NO CHIP).' if en else 'La C dispara el poder del chip que llevás. Sin chip no hay poder (el HUD dice NO CHIP).'}</li>
  </ul><a class="textlink" href="items.html#calculator">{u('calc_title', lang)} {svg('arrow')}</a></div>
</div>""")
    # El aspecto
    accs = "".join(f'<li class="swatch" style="--c:#{a["color"]}"><i></i><b>{e(a["name"])}</b></li>' for a in OP.LOOK.get("accents", []))
    hgs = "".join(f'<div><dt>{e(h["name"])}</dt><dd>{e(h["description"] if en else OP.HEADGEAR_ES.get(h["id"], h["description"]))}</dd></div>' for h in OP.LOOK.get("headgear", []))
    look_sec = (section_title("look", "Character creation" if en else "Creación del personaje", "Your look" if en else "Tu aspecto",
                              "When you create an operator you pick an accent colour and a headgear. It is only looks: it changes nothing in a fight."
                              if en else "Cuando creás un operador elegís un color de acento y un equipo de cabeza. Es sólo aspecto: no cambia nada en una pelea.")
                + f"""<div class="cls-grid">
  <div class="panel"><h3>{'Accent' if en else 'Acento'}</h3><p>{'The glow of your suit lines, lenses and headgear.' if en else 'El brillo de las líneas del traje, los lentes y el equipo de cabeza.'}</p><ul class="swatches">{accs}</ul>
    <p class="note">{'Your shoulder emblem follows the chip you wear: anvil, chevron, leaf or three nodes; none without a chip. The look cannot be changed later yet.' if en else 'El emblema del hombro sigue al chip que llevás: yunque, galón, hoja o tres nodos; ninguno sin chip. Por ahora el aspecto no se puede cambiar después.'}</p></div>
  <div class="panel"><h3>{'Headgear' if en else 'Equipo de cabeza'}</h3><dl class="kv kv-col">{hgs}</dl></div>
</div>""")
    # Los chips
    chips_lead = (f'A power chip slots behind the ear, in MOD I. It gives you the power on C and that power\'s passive, always on. MOD II stays locked for now.'
                  if en else 'Un chip de poder va detrás de la oreja, en MOD I. Te da el poder de la C y la pasiva de ese poder, siempre activa. MOD II por ahora está bloqueada.')
    rules = [
        (f'Swap chips from the inventory (I), but not in a fight: within {num(b["lock"], lang)} s of a hit dealt or taken the swap is refused.' if en
         else f'Cambiá de chip desde el inventario (I), pero no en plena pelea: si diste o recibiste un golpe en los últimos {num(b["lock"], lang)} s, el cambio se rechaza.'),
        (f'A newly fitted chip boots: its power waits {num(b["boot"], lang)} s before it can fire. A chip worn when you log in is ready.' if en
         else f'Un chip recién puesto arranca: su poder espera {num(b["boot"], lang)} s antes de poder dispararse. Si ya lo tenías puesto al entrar, está listo.'),
        ('The chip you wear never drops when you die. Spare chips in your backpack do, like the rest of your cargo.' if en
         else 'El chip que llevás puesto nunca se cae al morir. Los de repuesto en la mochila sí, como el resto de tu carga.'),
        ('Power costs grow with your level (and the battery tier you are expected to wear), so a power costs about the same share of your pool all game. The numbers here are level 1.' if en
         else 'El costo de los poderes crece con tu nivel (y con el rango de batería que se espera que lleves), así que un poder cuesta más o menos la misma parte de tu reserva todo el juego. Los números de acá son de nivel 1.'),
    ]
    rows = ""
    for cid in OP.CHIP_IDS:
        ch, sp = OP.CHIPS[cid], OP.chip_spec(ITEMS, cid)
        pw = ch["power"]
        mult = OP.POWER_MULT.get(pw)
        rows += (f'<tr><th><a class="mini-w" href="#{ch["key"]}">{icon(cid, alt="")}<span>{e(chip_name(cid))}</span></a></th>'
                 f'<td><b>{num(OP.power_cost(pw), lang)}</b></td><td><b>{num(OP.power_cooldown(pw), lang)} s</b></td>'
                 f'<td>{f"×{num(mult, lang)}" if mult else "—"}</td><td>{e(OP.passive_name(sp.get("passive", "")))}</td>'
                 f'<td>{", ".join(e(FAMILIES.get(f, {}).get(lang, f)) for f in sp.get("key_skills", []))}</td></tr>')
    table = (f'<div class="tablewrap"><table class="cmp chips"><thead><tr><th>{"Chip" if en else "Chip"}</th><th>{u("energy", lang)}</th><th>{u("cooldown", lang)}</th>'
             f'<th>{"Damage" if en else "Daño"}</th><th>{u("passive", lang)}</th><th>{"Key skills" if en else "Habilidades clave"}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    case = ITEMS.get("item.container.chip_case")
    where = [("Old Brannock hands you your first one: the chip case beside the Starter Crate at the Outpost holds all four, and you take one, free. Choose well." if en
              else "El viejo Brannock te da el primero: el estuche de chips junto al Starter Crate en el Outpost tiene los cuatro, y te llevás uno, gratis. Elegí bien.")]
    chips_sec = (section_title("chips", "MOD I", "Power chips" if en else "Chips de poder", chips_lead)
                 + table + f'<ul class="plain rules">{"".join(f"<li>{e(r)}</li>" for r in rules)}</ul>'
                 + f'<p class="note">{e(where[0])} {"The other three are bought in Dustline or found below; each chip page lists where." if en else "Los otros tres se compran en Dustline o se encuentran abajo; cada chip dice dónde."}'
                 + (f' <a href="{SL.item(case["id"])}">{e(case["display_name"])}</a>' if case else "") + '</p>'
                 + "".join(chip_section(c, lang) for c in OP.CHIP_IDS))
    # Velocidad
    sp_rows = "".join(f'<tr><th><a class="mini-w" href="{SL.item(i["id"])}">{icon(i["id"], alt="")}<span>{e(i["display_name"])}</span></a></th>'
                      f'<td>{e(SLOTS.get(i.get("equipment_slot"), {}).get(lang, "—"))}</td>'
                      f'<td><b>{"+" if i["properties"]["speed_modifier"] > 0 else "−"}{num(round(abs(i["properties"]["speed_modifier"]) * 100), lang)}%</b></td></tr>'
                      for i in OP.speed_items(ITEMS))
    lo, hi = b["speed"] * b["speed_min"], b["speed"] * b["speed_max"]
    speed_sec = (section_title("speed", "Movement" if en else "Movimiento", "Speed from gear" if en else "Velocidad del equipo",
                               "How fast you walk depends on what you wear. Light gear speeds you up a little; plate, big shields and a hauler frame slow you down."
                               if en else "Qué tan rápido caminás depende de lo que llevás puesto. El equipo liviano te acelera un poco; las placas, los escudos grandes y un armazón de carga te frenan.")
                 + f"""<div class="cls-grid">
  <div class="panel formula"><p class="kicker">{'Walk speed' if en else 'Velocidad al caminar'}</p>
    <p class="eq">{num(b['speed'], lang)} m/s × (1 + {'the sum of your gear\'s speed' if en else 'la suma de la velocidad de tu equipo'})</p>
    <p>{(f'The total is held between −{num(round((1 - b["speed_min"]) * 100), lang)}% and +{num(round((b["speed_max"] - 1) * 100), lang)}%, so you always walk between {num(round(lo, 2), lang)} and {num(round(hi, 2), lang)} m/s; a full plate set hits the floor. While Bastion is up you move at ×{num(b["bastion_speed"], lang)}. Every creature is slower than the slowest operator.' if en
        else f'El total queda entre −{num(round((1 - b["speed_min"]) * 100), lang)}% y +{num(round((b["speed_max"] - 1) * 100), lang)}%, así que siempre caminás entre {num(round(lo, 2), lang)} y {num(round(hi, 2), lang)} m/s; un juego de placas completo llega al piso. Con Bastion activo te movés a ×{num(b["bastion_speed"], lang)}. Toda criatura es más lenta que el operador más lento.')}</p></div>
  <div class="tablewrap"><table class="data compact"><thead><tr><th>{'Item' if en else 'Objeto'}</th><th>{u('slot', lang)}</th><th>{u('move_speed', lang)}</th></tr></thead><tbody>{sp_rows}</tbody></table></div>
</div>""")
    # Equipo inicial
    crate = ITEMS.get("item.container.gear_crate", {})
    kit = ""
    for entry in crate.get("crate_loot", []):
        iid = entry["item"] if isinstance(entry, dict) else entry
        q = entry.get("quantity", 1) if isinstance(entry, dict) else 1
        if iid in ITEMS:
            kit += (f'<a class="mini" href="{SL.item(iid)}">{icon(iid, alt=ITEMS[iid]["display_name"])}'
                    f'<span>{e(ITEMS[iid]["display_name"])}{f" ×{num(q, lang)}" if q > 1 else ""}</span></a>')
    chips_kit = "".join(f'<a class="mini" href="#{OP.CHIPS[c]["key"]}">{icon(c, alt=chip_name(c))}<span>{e(chip_name(c))}</span></a>' for c in OP.CHIP_IDS)
    kit_sec = (section_title("kit", "The Outpost" if en else "El Outpost", "Starter kit" if en else "Equipo inicial",
                             "Everyone starts with the same kit: a blade and a revolver, both one-handed, so the off-hand stays free for a shield when you find one."
                             if en else "Todos arrancan con el mismo equipo: una hoja y un revólver, los dos de una mano, así la otra queda libre para un escudo cuando lo consigas.")
               + f"""<div class="cls-grid">
  <div class="panel"><h3><a href="{SL.item('item.container.gear_crate')}">{e(crate.get('display_name', 'Gear Crate'))}</a></h3><div class="minis">{kit}</div>
    <p class="note">{'Blade on 1, revolver on 2, a capsule on 3: your hotkeys come set on your first arrival.' if en else 'Hoja en el 1, revólver en el 2, una cápsula en el 3: tus atajos vienen armados en tu primera llegada.'}</p></div>
  <div class="panel"><h3>{e(case['display_name']) if case else 'Chip Case'}</h3><div class="minis">{chips_kit}</div>
    <p class="note">{'Take one (or fit it straight from the case) and the case locks for you. Brannock\'s Fresh Boots quest walks you through it.' if en else 'Llevate uno (o ponételo directo desde el estuche) y el estuche se cierra para vos. La misión Fresh Boots de Brannock te guía.'} <a href="{SL.quest('quest.newcomer_kit')}">Fresh Boots</a></p></div>
</div>""")
    body = wiki_header(lang, "Operators" if en else "Operadores", "One body. Your gear. Your chip." if en else "Un cuerpo. Tu equipo. Tu chip.",
                       "Everyone is an operator. Pick a look, wear what fits the job and slot the power chip that fits the way you fight." if en
                       else "Todos son operadores. Elegí un aspecto, ponete lo que pida el trabajo y enchufá el chip de poder que vaya con tu forma de pelear.",
                       "shots/world_outpost.webp")
    body += wiki(lang, entries, body_sec + look_sec + chips_sec + speed_sec + kit_sec)
    return page(lang, "operators", "Operators" if en else "Operadores", body,
                desc=("DEEPKIN operators: one body for everyone, your look, the four power chips with their real numbers, speed from gear and the starter kit." if en
                      else "Operadores de DEEPKIN: un cuerpo para todos, tu aspecto, los cuatro chips de poder con sus números reales, la velocidad del equipo y el equipo inicial."))


# --- Objetos (2026-10-24): Arsenal y Equipo unificados en una sola pagina con tablas por categoria -----------------
# Las categorias salen de los ids de los objetos (wiki.item_cat); una categoria nueva sin seccion propia cae en "Otros".
# Numeros de armas: src/combat_math.py (formulas del servidor, docs/design/WEAPON_BALANCE.md del juego, seccion 8).
ITEM_SECTIONS = [
    ("weapons", ("weapon",)), ("shields", ("shield",)), ("armor", ("armor",)), ("ammunition", ("ammunition",)),
    ("chips", ("chip",)), ("lights", ("light",)), ("drones", ("drone",)), ("power", ("battery", "backpack")), ("tools", ("tool", "fuel")),
    ("consumables", ("consumable", "food")), ("crates", ("container",)),
    ("resources", ("ore", "mineral", "salvage", "component", "currency")), ("geology", ("concentrate", "geode", "specimen")),
    ("records", ("log", "contract", "service", "keepsake")),
]
ITEM_SEC_TEXT = {
    "weapons": (L("Weapons", "Armas"),
                L("Anyone can carry any weapon, and every operator hits the same with it. Hit and DPS are at skill 1 and level 1, sustained, with its own ammunition and no chip. Open a weapon for its hit with a chip, or try the calculator below.",
                  "Cualquiera puede llevar cualquier arma, y todo operador pega igual con ella. Golpe y DPS son con habilidad 1 y nivel 1, en régimen, con su propia munición y sin chip. Abrí un arma para ver su golpe con chip, o probá la calculadora de abajo.")),
    "chips": (L("Power chips", "Chips de poder"),
              L("Worn in MOD I: the chip sets your power on C and its passive. Brannock's chip case gives you one; Pell in Dustline sells all four, and a few turn up in the Warlord's strongbox and VDI caches.",
                "Se llevan en MOD I: el chip define tu poder de la C y su pasiva. El estuche de chips de Brannock te da uno; Pell, en Dustline, vende los cuatro, y algunos aparecen en el cofre del Warlord y en los cofres de VDI.")),
    "shields": (L("Shields", "Escudos"),
                L("Off-hand gear pairs with any one-handed weapon. Taking hits with a shield up trains Shielding: 8% less damage, up to 40%.",
                  "El equipo de mano secundaria combina con cualquier arma de una mano. Recibir golpes con el escudo en alto entrena Escudos: 8% menos daño, hasta 40%.")),
    "armor": (L("Armor", "Armadura"),
              L("Head, chest, arms, legs and boots are equipped separately. Armor reduces physical damage, resistance reduces everything else: reduction = rating ÷ (rating + 100), at most 75%. Heavy pieces slow you down, light ones speed you up (Speed column).",
                "Cabeza, torso, brazos, piernas y botas se equipan por separado. La armadura reduce el daño físico; la resistencia, todo lo demás: reducción = valor ÷ (valor + 100), como máximo 75%. Las piezas pesadas te frenan y las livianas te aceleran (columna Velocidad).")),
    "ammunition": (L("Ammunition", "Munición"),
                   L("A ranged weapon fires any ammunition of its family, the first stack in your cargo. Rounds feed the rifles and shotguns, spore cartridges poison, synapse darts wound enemies and heal operators. Tech weapons spend energy from the worn cell instead, and chainsaws burn gas from a can.",
                     "Un arma a distancia dispara cualquier munición de su familia, la primera pila de tu inventario. Las balas alimentan rifles y escopetas, los cartuchos de esporas envenenan y los dardos sinápticos hieren enemigos y curan operadores. Las armas de Tecnología gastan energía de la celda equipada, y las motosierras queman combustible de un bidón.")),
    "lights": (L("Lights", "Luces"),
               L("Your light is the difference between reading a cavern and guessing it. Brighter lights drain your battery faster; T toggles the lantern.",
                 "Tu luz es la diferencia entre leer una caverna y adivinarla. Las luces más potentes vacían la batería más rápido; T prende y apaga la linterna.")),
    "drones": (L("Drones", "Drones"),
               L("Launched from the cargo: a lamp, a gun, a scout you pilot or a bomb you fly in. They draw from your battery while they fly.",
                 "Se lanzan desde el inventario: una lámpara, un arma, un explorador que pilotás o una bomba que volás. Sacan energía de tu batería mientras vuelan.")),
    "power": (L("Batteries & backpacks", "Baterías y mochilas"),
              L("The battery feeds your light, drones, energy weapons and powers. Spare cells refill it between fights; Vesko recharges an empty one. A backpack adds cells and carry, and stays with what it holds when you drop it.",
                "La batería alimenta tu luz, tus drones, las armas de energía y tus poderes. Las celdas de repuesto la recargan entre peleas; Vesko recarga una vacía. Una mochila suma celdas y carga, y se queda con lo que tiene si la soltás.")),
    "tools": (L("Tools & fuel", "Herramientas y combustible"),
              L("The drill goes in the tool slot: hold F at a drill site. Gas cans fill at the pumps and feed bikes, the crane and the Foundry chainsaws.",
                "El taladro va en la ranura de herramienta: mantené F en un punto de perforación. Los bidones se llenan en los surtidores y alimentan motos, la grúa y las motosierras de La Forja.")),
    "consumables": (L("Consumables & food", "Consumibles y comida"),
                    L("Capsules heal at once, food heals over time. Both stack in the cargo.",
                      "Las cápsulas curan al instante; la comida cura con el tiempo. Las dos se apilan en el inventario.")),
    "crates": (L("Crates & cases", "Cajones y estuches"),
               L("Your first kit comes from personal crates in the Outpost; Document Cases hold Reading Logs, and boss strongboxes open once per operator.",
                 "Tu primer equipo sale de cajones personales en el Outpost; los Document Cases guardan registros y los cofres de jefes se abren una vez por operador.")),
    "resources": (L("Resources & salvage", "Recursos y chatarra"),
                  L("Ore, crystal, salvage and coin: what you dig, find and carry home. Everything you haul weighs something.",
                    "Mineral, cristal, chatarra y moneda: lo que excavás, encontrás y llevás a casa. Todo lo que acarreás pesa algo.")),
    "geology": (L("Geology: concentrates, geodes & specimens", "Geología: concentrados, geodas y especímenes"),
                L("What comes out of rock at an assay bench: concentrate worth two to four times the raw ore, geodes, and the eleven specimens of the catalogue.",
                  "Lo que sale de la roca en un banco de ensayo: concentrado que vale de dos a cuatro veces el mineral crudo, geodas y los once especímenes del catálogo.")),
    "records": (L("Logs, contracts & services", "Registros, contratos y servicios"),
                L("Tablets to read, contract drives to cash in and the VDI excavation service.",
                  "Tablets para leer, drives de contratos para cobrar y el servicio de excavación de VDI.")),
    "other": (L("Other items", "Otros objetos"), L("", "")),
}


def _wk():
    import wiki as WK  # noqa: E402  (tarde: el wiki carga sus propios datos al importarse)
    import wiki_mech as MX  # noqa: E402
    return WK, MX


def has_icon(iid):
    return os.path.exists(os.path.join(ROOT, "assets/img/icons", iid + ".png"))


def td(html_, v=None, numeric=False):
    dv = f' data-v="{e(v)}"' if v is not None else ""
    return f'<td{" class=" + chr(34) + "n" + chr(34) if numeric else ""}{dv}>{html_}</td>'


def name_td(i, lang):
    art = icon(i["id"], "ticon", "") if has_icon(i["id"]) else '<span class="ticon icon-ph" aria-hidden="true"></span>'
    # Cifra para comparar a la derecha del nombre (2026-12-26): sólo se ve en el celular, donde las columnas quedan fuera de pantalla.
    WK, _MX = _wk()
    k = WK.list_key(i, lang)
    kh = f'<span class="tn-k"><b>{k[1]}</b><small>{e(k[0])}</small></span>' if k else ""
    return (f'<td class="tn" data-v="{e(i["display_name"].lower())}"><span class="tn-in">{art}<span class="tn-t">'
            f'<a href="{SL.item(i["id"])}">{e(i["display_name"])}</a>{status_tag(i, lang)}</span>{kh}</span></td>')


def pct_txt(ch, lang):
    return num(round(ch * 100, 1), lang) + "%"


def where_to_get(i, lang, limit=3):
    """Tiendas (con precio), cajones, lugares, perforacion y criaturas que lo sueltan; enlazados al wiki."""
    if i.get("planned"):
        return "—"
    WK, MX = _wk()
    iid = i["id"]
    out = []
    for b, npc in sorted(((b, npc) for npc, b, _s, _st in MX.shop_rows_for(iid) if b is not None), key=lambda x: x[0]):
        out.append(f'{WK.lk(npc, here="")} <small>${num(b, lang)}</small>')
    caches = []
    for kind, a, _q, extra in WK.FOUND.get(iid, []):
        if kind == "cache":
            caches.append(extra)
            continue
        lab = WK.lk(a, here="")
        if kind == "crate" and isinstance(extra, tuple):
            lab += f' <small>{"start" if lang == "en" else "inicio"}</small>'
        out.append(lab)
    for m, ch, _a, _b in sorted(WK.DROPPED.get(iid, []), key=lambda x: -x[1]):
        out.append(f'{WK.lk(m, here="")} <small>{pct_txt(ch, lang)}</small>')
    for extra in caches:
        out.append(f'<a href="wiki/excavations.html#caches">{"VDI caches" if lang == "en" else "Cofres VDI"}</a> '
                   f'<small>{"tier" if lang == "en" else "rango"} {WK.cache_tiers(extra, lang)}</small>')
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    if not uniq:
        return "—"
    s = ", ".join(uniq[:limit])
    if len(uniq) > limit:
        s += f' <a class="more" href="{SL.item(iid)}" title="{"More sources" if lang == "en" else "Más fuentes"}">+{len(uniq) - limit}</a>'
    return s


def tier_td(i, lang):
    tier = int(i.get("gear_tier", 1) or 1)
    if i.get("weapon_family") and i.get("equipment_slot") == "primary_weapon":
        lv, sk = CM.tier_requirement(i)
    else:
        req = i.get("requirements") or {}
        lv = max(GEAR_TIER_LEVELS[min(tier, len(GEAR_TIER_LEVELS)) - 1], req.get("minimum_level", 1))
        sk = None
    bits = [f"T{tier}", f'{"Lv" if lang == "en" else "Nv"} {lv}']
    req = i.get("requirements") or {}
    for f, v in (req.get("minimum_skills") or {}).items():
        if f != i.get("weapon_family"):
            bits.append(f"{FAMILIES.get(f, {}).get(lang, f)} {v}")
    if sk and sk > 1:
        bits.append(f'{FAMILIES[i["weapon_family"]][lang]} {sk}')
    return td(" · ".join(bits), tier * 1000 + lv)


def weight_td(i, lang):
    w = i.get("weight", 0)
    return td(num(w, lang) if w else "—", w, True)


def item_row(i, cells, q=""):
    hay = " ".join([i["display_name"], i["id"], q]).lower()
    return f'<tr id="{e(i["id"])}" data-q="{e(hay)}">{"".join(cells)}</tr>'


def group_row(label, cols):
    return f'<tr class="grp"><th colspan="{cols}" scope="rowgroup">{label}</th></tr>'


# Columnas que la tarjeta del celular muestra sin desplegar (site.js; sin marca: las tres primeras despues del nombre).
CARD_KEYS = {"t-weapons": (3, 5, 10), "t-vehicles": (1, 2, 4)}


def itable(tid, head, body):
    keys = CARD_KEYS.get(tid, ())
    th = "".join(f'<th scope="col" data-sort="{k}"{" data-key" if i in keys else ""}>{e(h)}</th>' for i, (h, k) in enumerate(head))
    return (f'<div class="tablewrap itable"><table class="data sortable" id="{tid}"><thead><tr>{th}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def upkeep_html(w, lang):
    WK, _MX = _wk()
    p = w.get("properties", {})
    if CM.uses_fuel(w):
        return WK.lk("item.fuel.gas_can", here="") + " <small>" + e(TRAITS["per_cut"][lang].format(v=num(p["fuel_per_attack"], lang))) + "</small>", p["fuel_per_attack"]
    if p.get("energy_per_shot"):
        return e(TRAITS["energy_shot"][lang].format(v=num(p["energy_per_shot"], lang))), p["energy_per_shot"]
    if w.get("ammo_item_id"):
        return WK.lk(w["ammo_item_id"], here=""), 1
    return "—", 0


def sec_weapons(lang):
    en = lang == "en"
    fams = list(FAMILIES)
    ws = sorted(WEAPONS, key=lambda w: (fams.index(w["weapon_family"]) if w.get("weapon_family") in fams else 99, bool(w.get("planned")),
                                        -CM.row(CM.OPERATOR, w, ITEMS)["dps"]))
    head = [(u("weapon", lang), "text"), ("Skill" if en else "Habilidad", "text"), (u("hands", lang), "num"), (u("damage", lang), "num"),
            (u("interval", lang) + " (s)", "num"), ("Reach (m)" if en else "Alcance (m)", "num"),
            ("Hit · opening / sustained" if en else "Golpe · apertura / régimen", "num"), ("DPS", "num"),
            ("Feeds on" if en else "Consume", "text"), ("Trait & specials" if en else "Rasgo y especiales", "text"),
            ("Tier · requires" if en else "Rango · requiere", "num"), (u("weight", lang) + " (kg)", "num"), ("Where to get" if en else "Dónde conseguirla", "text")]
    body, last = "", None
    for w in ws:
        fam = w["weapon_family"]
        if fam != last:
            body += group_row(f'<a href="wiki/skills.html#{SL.skill_anchor(fam)}">{e(FAMILIES[fam][lang])}</a>', len(head))
            last = fam
        r = CM.row(CM.OPERATOR, w, ITEMS)
        p = w["properties"]
        up, upv = upkeep_html(w, lang)
        cells = [name_td(w, lang),
                 td(f'<a href="wiki/skills.html#{SL.skill_anchor(fam)}">{e(FAMILIES[fam][lang])}</a>', FAMILIES[fam][lang]),
                 td(f'{w.get("hands", 1)}H', w.get("hands", 1), True),
                 td(num(CM.base(w), lang), CM.base(w), True), td(num(r["interval"], lang), r["interval"], True),
                 td(num(p.get("attack_range", 0), lang), p.get("attack_range", 0), True),
                 td(f'{r["opening"]} / {r["sustained"]}', r["sustained"], True),
                 td(f'<span class="dps">{num(r["dps"], lang, 1)}</span>', round(r["dps"], 2), True),
                 td(up, upv), td(e(CM.trait_text(w, ITEMS, lang, TRAITS)) or "—"), tier_td(w, lang), weight_td(w, lang), td(where_to_get(w, lang))]
        body += item_row(w, cells, f'{FAMILIES[fam]["en"]} {FAMILIES[fam]["es"]} {u(w.get("weapon_type", "melee"), lang)}')
    traits = "".join(f'<li><b>{e(FAMILIES[f][lang])}</b><span>{e(FAMILY_DESC[f][lang])}</span></li>'
                     for f in fams if any(w.get("weapon_family") == f for w in WEAPONS))
    tb = num(round(CM.TRAILBLAZER * 100), lang)
    notes = (f'<details class="panel traitbox"><summary>{"How the numbers work" if en else "Cómo se calculan los números"}</summary>'
             f'<p class="eq">{"hit = base × skill & level bonus × ammo × (1 + trait %)" if en else "golpe = base × bono de habilidad y nivel × munición × (1 + rasgo %)"}</p>'
             f'<p>{"Opening is the first hit; sustained is the steady state (Heat and Suppression at their cap, Range at 6 m+, Overcharge with the cell above half). Ambush counts on half the hits; the Long Shot chip adds Trailblazer +" + tb + "% on the same target (left out of the table); spore poison is added per second. Crush only applies to elites and bosses, so it is left out of DPS." if en else "Apertura es el primer golpe; régimen es el estado estable (Calor y Supresión al máximo, Alcance a 6 m o más, Sobrecarga con la celda sobre la mitad). La Emboscada cuenta en la mitad de los golpes; el chip Long Shot suma Trailblazer +" + tb + "% al mismo blanco (no entra en la tabla); el veneno de esporas se suma por segundo. Aplastar sólo aplica a élites y jefes, así que no entra en el DPS."}</p>'
             f'<p>{"Every weapon trains its skill at the same rate per second of fighting: " if en else "Toda arma entrena su habilidad al mismo ritmo por segundo de pelea: "}{num(CM.XP_PER_ATTACK_SECOND, lang)} XP/s{", for everyone" if en else ", para todos"}. '
             f'{"Tier 2 and up also ask for your skill: " if en else "Desde el rango 2 también piden tu habilidad: "}'
             f'{", ".join(f"T{t_ + 1} {s}" for t_, s in enumerate(CM.TIER_SKILL) if t_ > 0)}.</p>'
             f'<ul class="fams">{traits}</ul></details>')
    return notes + itable("t-weapons", head, body)


def simple_section(cat_items, lang, anchor, head, cells_fn, group=None):
    body, last = "", None
    for i in cat_items:
        if group:
            g = group(i)
            if g != last:
                body += group_row(e(g), len(head))
                last = g
        cells, q = cells_fn(i)
        body += item_row(i, cells, q)
    return itable("t-" + anchor, head, body)


def sec_generic(anchor, its, lang):
    """Tablas de las demas categorias: columnas propias por seccion."""
    WK, MX = _wk()
    en = lang == "en"
    name_h, wt_h, where_h = (u("name", lang), "text"), (u("weight", lang) + " (kg)", "num"), ("Where to get" if en else "Dónde conseguirlo", "text")
    tier_h = ("Tier · requires" if en else "Rango · requiere", "num")
    cap = ITEMS.get("item.battery.provisional_relay_cell", {}).get("properties", {}).get("battery_capacity", 100)
    slot_order = {"head": 0, "chest": 1, "legs": 2, "boots": 3, "arms": 4}
    if anchor in ("armor", "shields"):
        its = sorted(its, key=lambda i: (slot_order.get(i.get("equipment_slot"), 9), bool(i.get("planned")), -i.get("properties", {}).get("armor_defense", 0), i["display_name"]))

        def cells(i):
            p = i.get("properties", {})
            slot = SLOTS.get(i.get("equipment_slot"), {}).get(lang, "—")
            spd = p.get("speed_modifier", 0)
            spd_t = (("+" if spd > 0 else "−") + num(round(abs(spd) * 100), lang) + "%") if spd else "—"
            return [name_td(i, lang), td(e(slot), slot_order.get(i.get("equipment_slot"), 9)), td("+" + num(p.get("armor_defense", 0), lang), p.get("armor_defense", 0), True),
                    td("+" + num(p.get("resistance_bonus", 0), lang), p.get("resistance_bonus", 0), True), td(spd_t, spd, True),
                    tier_td(i, lang), weight_td(i, lang), td(where_to_get(i, lang))], slot
        head = [name_h, (u("slot", lang), "text"), (u("armor", lang), "num"), (u("resistance", lang), "num"), (u("move_speed", lang), "num"), tier_h, wt_h, where_h]
        grp = (lambda i: SLOTS.get(i.get("equipment_slot"), {}).get(lang, "—")) if anchor == "armor" else None
        return simple_section(its, lang, anchor, head, cells, grp)
    if anchor == "chips":
        # 0.10.0: power chips (MOD I). Numbers from combat_skills.gd; src/operators.py.
        order = {c: k for k, c in enumerate(OP.CHIP_IDS)}
        its = sorted(its, key=lambda i: order.get(i["id"], 9))

        def cells(i):
            ch = OP.CHIPS.get(i["id"], {})
            pw = ch.get("power", "")
            sp = i.get("chip", {})
            mult = OP.POWER_MULT.get(pw)
            return [name_td(i, lang), td(f'<a href="operators.html#{ch.get("key", "")}">{e(OP.POWER_NAMES.get(pw, pw))}</a>' + (f' <small>×{num(mult, lang)}</small>' if mult else "")),
                    td(num(OP.power_cost(pw), lang), OP.power_cost(pw), True), td(num(OP.power_cooldown(pw), lang) + " s", OP.power_cooldown(pw), True),
                    td(e(OP.passive_name(sp.get("passive", "")))), td(", ".join(e(FAMILIES.get(f, {}).get(lang, f)) for f in sp.get("key_skills", []))),
                    td(where_to_get(i, lang))], ""
        head = [name_h, ("Power (C)" if en else "Poder (C)", "text"), (u("energy", lang), "num"), (u("cooldown", lang), "num"),
                (u("passive", lang), "text"), ("Key skills" if en else "Habilidades clave", "text"), where_h]
        return simple_section(its, lang, anchor, head, cells)
    if anchor == "ammunition":
        its = sorted(its, key=lambda a: (a.get("ammo_family", "rounds"), a.get("properties", {}).get("ammo_multiplier", 1), a["display_name"]))
        ranged = [w for w in WEAPONS if w.get("weapon_type") == "ranged" and not w.get("planned")]

        def cells(a):
            p = a.get("properties", {})
            fam = a.get("ammo_family", "rounds")
            fired = ", ".join(WK.lk(w["id"], here="") for w in ranged if MX.weapon_family(w) == fam) or "—"
            return [name_td(a, lang), td(e(MX.t("fam_" + fam, lang))),
                    td("×" + num(p.get("ammo_multiplier", 1), lang), p.get("ammo_multiplier", 1), True), td(e(MX.ammo_effect(a, lang))),
                    td(fired), td(num(p.get("stack_size", 1), lang), p.get("stack_size", 1), True), weight_td(a, lang), td(where_to_get(a, lang))], fam
        head = [name_h, ("Family" if en else "Familia", "text"), (u("damage", lang), "num"), ("Effect" if en else "Efecto", "text"),
                ("Fired by" if en else "La disparan", "text"), (u("stack", lang), "num"), wt_h, where_h]
        return simple_section(its, lang, anchor, head, cells)
    if anchor == "lights":
        its = sorted(its, key=lambda i: (bool(i.get("planned")), i.get("properties", {}).get("illumination_radius", 0)))

        def cells(i):
            p = i.get("properties", {})
            dr = p.get("light_energy_per_second", 0)
            mins = cap / dr / 60 if dr else 0
            return [name_td(i, lang), td(num(p.get("illumination_radius", 0), lang), p.get("illumination_radius", 0), True),
                    td(num(dr, lang) + "/s", dr, True), td("≈ " + num(mins, lang, 1) + " min" if dr else "—", round(mins, 2), True),
                    tier_td(i, lang), weight_td(i, lang), td(where_to_get(i, lang))], ""
        head = [name_h, (u("light_radius", lang) + " (m)", "num"), (u("drain", lang), "num"), (u("runtime", lang), "num"), tier_h, wt_h, where_h]
        return simple_section(its, lang, anchor, head, cells)
    if anchor == "drones":
        order = {"light": 0, "assault": 1, "scan": 2, "kamikaze": 3}
        its = sorted(its, key=lambda i: (order.get(i.get("drone", {}).get("function"), 9), i.get("drone", {}).get("energy_per_second", 0)))

        def cells(i):
            d = i.get("drone", {})
            fn = d.get("function", "")
            dur = d.get("duration", 0)
            tech = (i.get("requirements") or {}).get("minimum_skills", {}).get("skill.tech")
            return [name_td(i, lang), td(e(MX.t("fn_" + fn, lang)), order.get(fn, 9)), td(num(tech, lang) if tech else "—", tech or 0, True),
                    td(num(d.get("energy_per_second", 0), lang) + " E/s", d.get("energy_per_second", 0), True),
                    td(f"{int(dur // 60)}:{int(dur % 60):02d}", dur, True), td(e(MX.drone_stats(d, lang))), weight_td(i, lang), td(where_to_get(i, lang))], fn
        head = [name_h, ("Function" if en else "Función", "text"), ("Tech skill" if en else "Tecnología", "num"), (u("drain", lang), "num"),
                ("Flight" if en else "Vuelo", "num"), ("Stats" if en else "Datos", "text"), wt_h, where_h]
        return simple_section(its, lang, anchor, head, cells)
    if anchor == "power":
        def cells(i):
            p = i.get("properties", {})
            if i.get("container"):
                capv, capt = i["container"]["cells"], f'{i["container"]["cells"]} {u("cells", lang)}'
            else:
                capv, capt = p.get("battery_capacity", 0), f'{p.get("battery_capacity", 0)} {u("energy", lang).lower()}'
            cb = p.get("carry_bonus", 0)
            slot = SLOTS.get(i.get("equipment_slot"), {}).get(lang, "—")
            return [name_td(i, lang), td(e(slot)), td(capt, capv, True), td("+" + num(cb, lang) + " kg" if cb else "—", cb, True),
                    tier_td(i, lang), weight_td(i, lang), td(where_to_get(i, lang))], slot
        head = [name_h, (u("slot", lang), "text"), (u("capacity", lang), "num"), (u("carry", lang), "num"), tier_h, wt_h, where_h]
        return simple_section(sorted(its, key=lambda i: (i.get("equipment_slot", ""), i["display_name"])), lang, anchor, head, cells)
    if anchor == "tools":
        def cells(i):
            p = i.get("properties", {})
            if p.get("drill_power"):
                use, v = ("Drill power ×" if en else "Potencia ×") + num(p["drill_power"], lang), p["drill_power"]
            elif p.get("fuel_capacity"):
                use, v = num(p["fuel_capacity"], lang) + (" L of gas" if en else " L de combustible"), p["fuel_capacity"]
            else:
                use, v = "—", 0
            slot = SLOTS.get(i.get("equipment_slot"), {}).get(lang, "Cargo" if en else "Inventario")
            return [name_td(i, lang), td(e(slot)), td(e(use), v, True), weight_td(i, lang), td(where_to_get(i, lang))], ""
        head = [name_h, (u("slot", lang), "text"), ("Use" if en else "Uso", "num"), wt_h, where_h]
        return simple_section(its, lang, anchor, head, cells)
    if anchor == "consumables":
        def cells(i):
            p = i.get("properties", {})
            h = p.get("heal_amount", 0)
            how = (("over " if en else "en ") + num(p["heal_seconds"], lang) + " s") if p.get("heal_seconds") else (
                ("at once · " if en else "al instante · ") + num(p.get("use_cooldown", 0), lang) + (" s cooldown" if en else " s de espera"))
            return [name_td(i, lang), td("+" + num(h, lang) + " " + u("hp", lang), h, True), td(e(how)),
                    td(num(p.get("stack_size", 1), lang), p.get("stack_size", 1), True), weight_td(i, lang), td(where_to_get(i, lang))], ""
        head = [name_h, ("Heals" if en else "Cura", "num"), ("How" if en else "Cómo", "text"), (u("stack", lang), "num"), wt_h, where_h]
        return simple_section(its, lang, anchor, head, cells)
    if anchor == "crates":
        def cells(i):
            cl = i.get("container", {}).get("cells", 0)
            kind = ("Fixed in place" if en else "Fijo en su lugar") if i.get("fixed") else ("Portable" if en else "Se puede llevar")
            return [name_td(i, lang), td(f'{cl} {u("cells", lang)}', cl, True), td(e(kind)), td(where_to_get(i, lang))], ""
        head = [name_h, (u("capacity", lang), "num"), ("Kind" if en else "Tipo", "text"), ("Where" if en else "Dónde", "text")]
        return simple_section(sorted(its, key=lambda i: i["display_name"]), lang, anchor, head, cells)
    # Recursos, registros y cualquier categoria nueva: nombre, tipo, dato clave, peso, fuentes.
    order = list(WK.CATS)

    def cells(i):
        cat = WK.item_cat(i["id"])
        p = i.get("properties", {})
        if p.get("currency_value"):
            key, v = "$" + num(p["currency_value"], lang), p["currency_value"]
        elif p.get("drive_value"):
            key, v = "$" + num(p["drive_value"], lang), p["drive_value"]
        elif i.get("log"):
            key, v = e(i["log"].get("title", "")), 0
        else:
            key, v = WK.key_stat(i, lang), 0
        return [name_td(i, lang), td(e(WK.CATS.get(cat, {}).get(lang, cat)), order.index(cat) if cat in order else 99), td(key, v),
                weight_td(i, lang), td(where_to_get(i, lang))], WK.CATS.get(cat, {}).get(lang, cat)
    head = [name_h, ("Kind" if en else "Tipo", "text"), ("Value / note" if en else "Valor / nota", "text"), wt_h, where_h]
    its = sorted(its, key=lambda i: (order.index(WK.item_cat(i["id"])) if WK.item_cat(i["id"]) in order else 99, i.get("properties", {}).get("currency_value", 0), i["display_name"]))
    return simple_section(its, lang, anchor, head, cells)


def calculator(lang):
    WK, MX = _wk()
    ws = sorted(WEAPONS, key=lambda w: (list(FAMILIES).index(w["weapon_family"]) if w.get("weapon_family") in FAMILIES else 99, w["display_name"]))
    ammo = sorted([a for a in ITEMS.values() if WK.item_cat(a["id"]) == "ammunition"], key=lambda a: (a.get("ammo_family", "rounds"), a["display_name"]))
    calc_data = {
        # 0.10.0: no classes. The chip sets the power hit (Long Shot ×2.5 ranged only, Overload ×3) and Trailblazer.
        "chips": [{"id": "", "name": u("no_chip", lang), "color": "#e0902a", "power": "", "powerMult": 1, "tb": False, "rangedOnly": False}]
                 + [{"id": cid, "name": chip_name(cid), "color": chip_color(cid), "power": chip_name(cid),
                     "powerMult": OP.POWER_MULT.get(OP.CHIPS[cid]["power"], 1), "tb": OP.chip_spec(ITEMS, cid).get("passive") == "passive.trailblazer",
                     "rangedOnly": OP.CHIPS[cid]["power"] == "ability.long_shot"} for cid in OP.CHIP_IDS],
        "weapons": [{"id": w["id"], "name": w["display_name"], "type": w.get("weapon_type"), "base": CM.base(w), "interval": CM.interval(w),
                     "ammoFamily": MX.weapon_family(w) if w.get("ammo_item_id") else None, "ammoId": w.get("ammo_item_id"),
                     "trait": CM.trait_percent(w, "sustained"), "opening": CM.trait_percent(w, "opening"),
                     "ambush": w.get("weapon_family") == "skill.blades",
                     "family": FAMILIES[w["weapon_family"]][lang]} for w in ws],
        "ammo": [{"id": a["id"], "name": a["display_name"], "family": a.get("ammo_family", "rounds"), "mult": a["properties"]["ammo_multiplier"],
                  "poison": a["properties"].get("poison_per_second", 0)} for a in ammo],
        "trailblazer": CM.TRAILBLAZER, "ambushPct": CM.AMBUSH, "ambushUptime": CM.AMBUSH_UPTIME,
        "skillStep": CM.k("DAMAGE_PER_SKILL_LEVEL", 0.01), "levelStep": CM.k("DAMAGE_PER_CHARACTER_LEVEL", 0.006),
        "lang": lang,
    }
    cls_opts = "".join(f'<option value="{c["id"]}">{e(c["name"])}</option>' for c in calc_data["chips"])
    w_opts = "".join(f'<option value="{w["id"]}">{e(w["display_name"])}</option>' for w in ws)
    ammo_opts = "".join(f'<option value="{a["id"]}">{e(a["display_name"])}</option>' for a in ammo)
    return f"""{section_title('calculator', 'Tool' if lang == 'en' else 'Herramienta', u('calc_title', lang), u('calc_lead', lang))}
<div class="calc panel" id="calc">
  <div class="calc-in">
    <label>{u('weapon', lang)}<select id="c-weapon">{w_opts}</select></label>
    <label>{u('chip', lang)}<select id="c-class">{cls_opts}</select></label>
    <label>{u('ammo', lang)}<select id="c-ammo">{ammo_opts}</select></label>
    <label>{u('skill_level', lang)} <output id="c-skill-o">1</output><input type="range" id="c-skill" min="1" max="{SKILL_MAX}" value="1"></label>
    <label>{u('char_level', lang)} <output id="c-lvl-o">1</output><input type="range" id="c-lvl" min="1" max="{MAX_LEVEL}" value="1"></label>
  </div>
  <div class="calc-out">
    <div><span class="calc-big" id="c-hit">0</span><small>{u('per_hit', lang)}</small></div>
    <div><span class="calc-big" id="c-dps">0</span><small>{u('per_second', lang)}</small></div>
    <div><span class="calc-big alt" id="c-pow">0</span><small id="c-pow-l">{u('power_hit', lang)}</small></div>
  </div>
  <p class="calc-note" id="c-note"></p>
</div>
<script type="application/json" id="calc-data">{json.dumps(calc_data, ensure_ascii=False)}</script>"""


def page_items(lang):
    WK, _MX = _wk()
    en = lang == "en"
    by_cat = {}
    for i in ITEMS.values():
        by_cat.setdefault(WK.item_cat(i["id"]), []).append(i)
    covered = {c for _a, cats in ITEM_SECTIONS for c in cats}
    sections = list(ITEM_SECTIONS) + [("other", tuple(sorted(c for c in by_cat if c not in covered)))]
    content, entries = "", [("slots", "Loadout" if en else "Tu equipo")]
    for anchor, cats in sections:
        its = [i for c in cats for i in by_cat.get(c, [])]
        if not its:
            continue
        title, lead = ITEM_SEC_TEXT[anchor]
        entries.append((anchor, title[lang]))
        kicker = f'{len(its)} {"items" if en else "objetos"}'
        keys = " ".join([title["en"], title["es"]] + [WK.CATS[c][x] for c in cats if c in WK.CATS for x in ("en", "es")]).lower()
        content += f'<section class="isec" data-isec data-k="{e(keys)}">{section_title(anchor, kicker, title[lang], lead[lang])}'
        content += sec_weapons(lang) if anchor == "weapons" else sec_generic(anchor, its, lang)
        content += '</section>'
    # Motos (2026-12-26): no son objetos del inventario, pero se compran como equipo; cada una tiene su ficha.
    _np, _sh, vprice, vstock, _fr = _MX.bike_shop()
    vrows = ""
    for v in _MX.v_order():
        pt = _MX.v_ptype(v)
        va = WK.vehicle_art(v["id"], True)
        vicon = (f'<img class="ticon" src="../assets/img/{va}" alt="" loading="lazy" width="160" height="160">' if va
                 else '<span class="ticon icon-ph" aria-hidden="true"></span>')
        vrows += (f'<tr id="{e(v["id"])}" data-q="{e((v["display_name"] + " " + v["id"] + " bike moto vehicle vehículo " + pt).lower())}">'
                  f'<td class="tn" data-v="{e(v["display_name"].lower())}"><span class="tn-in">{vicon}<span class="tn-t">'
                  f'<a href="{SL.vehicle(v["id"])}">{e(v["display_name"])}</a></span></span></td>'
                  + td("$" + num(vprice.get(v["id"], 0), lang) + (f' <small>{e(_MX.t("ve_stock1", lang))}</small>' if vstock.get(v["id"]) == 1 else ""), vprice.get(v["id"], 0), True)
                  + td(e(_MX.t("pw_" + pt, lang)), pt) + td(num(v["max_speed"], lang) + " m/s", v["max_speed"], True)
                  + td(_MX.v_reach(v, lang), _MX.v_reach_m(v), True) + td(_MX.v_store(v, lang), 0)
                  + td(num(v["max_durability"], lang), v["max_durability"], True) + "</tr>")
    vhead = [(u("name", lang), "text"), ("Price" if en else "Precio", "num"), ("Power" if en else "Energía", "text"), ("Top speed" if en else "Velocidad máx.", "num"),
             ("Range when full" if en else "Alcance lleno", "num"), ("Tank / battery" if en else "Tanque / batería", "text"), ("Frame" if en else "Chasis", "num")]
    vtitle = "Vehicles" if en else "Vehículos"
    entries.append(("vehicles", vtitle))
    content += (f'<section class="isec" data-isec data-k="vehicles vehículos bikes motos">'
                + section_title("vehicles", f'{len(_MX.VEHICLES)} {"bikes" if en else "motos"}', vtitle,
                                "Bought at Oksana's bike shop in Dustline. Tap a bike for its page." if en else "Se compran en el taller de Oksana, en Dustline. Tocá una moto para ver su ficha.")
                + itable("t-vehicles", vhead, vrows) + f'<p class="note"><a href="wiki/vehicles.html">{"How bikes work" if en else "Cómo funcionan las motos"}</a></p></section>')
    entries.append(("calculator", u("calc_title", lang)))
    content += calculator(lang)
    slots = ["head", "chest", "arms", "legs", "boots", "primary_weapon", "secondary_weapon", "tool_special", "backpack", "battery", "light", "modification_1"]
    slot_html = "".join(f"<li>{e(SLOTS[s][lang])}</li>" for s in slots)
    intro = f"""<div id="slots" class="panel slots"><h3>{'Your loadout' if en else 'Tu equipo'}</h3>
<p>{'The slots you fill from the inventory (I). Nothing is locked to a kind of operator: only level and skill requirements gate gear. Weapon + Armor + Battery + Light + Power chip = Build.' if en
     else 'Las ranuras que llenás desde el inventario (I). Nada está reservado a un tipo de operador: sólo los requisitos de nivel y de habilidad limitan el equipo. Arma + Armadura + Batería + Luz + Chip de poder = Build.'}</p>
<ul class="slotlist">{slot_html}</ul></div>
<div class="ifilter" role="search"><label>{svg('search')}<span class="sr">{'Filter items' if en else 'Filtrar objetos'}</span>
<input type="search" id="items-q" placeholder="{'Filter by name, skill, slot…' if en else 'Filtrá por nombre, habilidad, ranura…'}" autocomplete="off" spellcheck="false"></label>
<output id="items-n" aria-live="polite"></output></div>
<p class="note">{'Click a column to sort. On a phone each item is a card: use Sort, and tap “+ more” for every stat.' if en else 'Hacé clic en una columna para ordenar. En el celular cada objeto es una tarjeta: usá Ordenar y tocá “+ datos” para ver todo.'}</p>"""
    body = wiki_header(lang, "Items" if en else "Objetos", "Everything you carry below" if en else "Todo lo que llevás abajo",
                       "Weapons, armor, ammunition, light, drones and the rest of your kit, with real numbers from the current build." if en
                       else "Armas, armadura, munición, luz, drones y el resto de tu equipo, con números reales de la versión actual.",
                       "shots/phase13_10-armory.jpg")
    body += wiki(lang, entries, intro + content)
    return page(lang, "items", "Items" if en else "Objetos", body)


def page_quests(lang):
    """Every quest with filters (0.17.0, src/quests_page.py)."""
    _wk()
    import quests_page as QP
    return QP.page(lang, page, wiki_header)


def page_guide(lang):
    """How to grow: a branching path from the Outpost (0.17.0, src/guide.py)."""
    _wk()
    import guide as GU
    return GU.page(lang, page, wiki_header)


# Las paginas viejas redirigen: Arsenal y Equipo a su seccion en Objetos (las anclas por id de objeto se conservan) y, desde
# la 0.10.0 (2026-12-26), Clases a Operadores (cada clase a su chip). (pagina destino, ancla por defecto, anclas viejas -> nuevas)
OLD_PAGES = {
    "arsenal": ("items", "weapons", {"weapons": "weapons", "compare-table": "weapons", "offhand": "shields", "ammunition": "ammunition", "calculator": "calculator"}),
    "gear": ("items", "armor", {"slots": "slots", "armor": "armor", "lights": "lights", "power": "power", "tools": "tools", "drones": "drones",
                                "field": "consumables", "crates": "crates"}),
    "classes": ("operators", "classes", {"foundry": "bastion", "drift": "long-shot", "verdant": "bloom", "relay": "overload",
                                         "compare": "body", "choose": "kit"}),
}
OLD_TITLES = {"items": L("Items", "Objetos"), "operators": L("Operators", "Operadores")}


def redirect_page(lang, slug, up="", target=None, default=None, mapping=None):
    """Pagina vieja que salta a la nueva (con nota visible por si el JS o el refresh no corren)."""
    if target is None:
        target, default, mapping = OLD_PAGES[slug]
    title = OLD_TITLES[target][lang] if target in OLD_TITLES else target
    if slug == "classes" or target.endswith("operators"):
        msg = ("Classes are gone since 0.10.0: everyone is an operator now, and each old class became a power chip. This page moved to"
               if lang == "en" else "Desde la 0.10.0 ya no hay clases: ahora todos son operadores y cada clase vieja pasó a ser un chip de poder. Esta página se mudó a")
    else:
        msg = "This page moved to" if lang == "en" else "Esta página se mudó a"
    href = f"{target}.html"
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · DEEPKIN</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{href}">
<script>(function(){{var m={json.dumps(mapping)},h=decodeURIComponent(location.hash.slice(1));location.replace("{href}#"+(m[h]||h||"{default}"));}})();</script>
<meta http-equiv="refresh" content="0; url={href}#{default}">
<link rel="stylesheet" href="{up}../assets/css/site.css">
</head>
<body class="gate"><main class="gate-in"><p>{msg} <a href="{href}#{default}">{title}</a>.</p></main></body>
</html>
"""


def page_resources(lang):
    ores = [i for i in ITEMS.values() if i["id"].startswith(("item.ore", "item.mineral"))]
    loot = [ITEMS[k] for k in ("item.ferrous_sample", "item.relic_fragment", "item.scrap_component", "item.component.servo_core") if k in ITEMS]
    cur = sorted([i for i in ITEMS.values() if i["id"].startswith("item.currency")], key=lambda i: i["properties"]["currency_value"])

    def rcard(i):
        found = FOUND_IN.get(i["id"])
        f = f'<p class="found"><span>{u("found_in", lang)}</span>{e(found[lang])}</p>' if found else ""
        art = icon(i["id"], alt=i["display_name"]) if os.path.exists(os.path.join(ROOT, "assets/img/icons", i["id"] + ".png")) else '<span class="icon icon-ph"></span>'
        return (f'<article class="gcard" id="{e(i["id"])}">{art}<div><p class="kicker">{status_tag(i, lang)}</p>'
                f'<h3><a href="{SL.item(i["id"])}">{e(i["display_name"])}</a></h3><p>{e(item_desc(i, lang))}</p>{f}</div></article>')

    coins = ""
    for i in cur:
        coins += (f'<article class="coin">{icon(i["id"], alt=i["display_name"])}<h3><a href="{SL.item(i["id"])}">{e(i["display_name"])}</a></h3>'
                  f'<p class="coin-v">{num(i["properties"]["currency_value"], lang)} <small>Metal</small></p><p>{e(item_desc(i, lang))}</p></article>')
    mats = sorted(MATS, key=lambda m: m["durability"] / m["drill_effectiveness"])
    mx = max(m["durability"] / m["drill_effectiveness"] for m in mats)
    mrows = ""
    for m in mats:
        name = m["display_name"] if lang == "en" or m.get("_tr_display_name") else MATERIAL_NAMES_ES.get(m["id"], m["display_name"])
        effort = m["durability"] / m["drill_effectiveness"]
        mrows += (f'<tr><td>{e(name)}</td><td class="n">{num(m["hardness"], lang)}</td><td class="n">{m["durability"]}</td>'
                  f'<td class="n">{round(m["drill_effectiveness"] * 100)}%</td><td class="effort">{bar(effort, mx)}<b>{num(effort, lang, 0)}</b></td></tr>')
    content = (section_title("ores", "Mining" if lang == "en" else "Minería", "Ores & minerals" if lang == "en" else "Minerales",
                             "Hold F at a deposit to bore it out. Everything you mine weighs something." if lang == "en"
                             else "Mantené F frente a un depósito para extraerlo. Todo lo que minás pesa algo.")
               + f'<div class="ggrid">{"".join(rcard(i) for i in ores)}</div>'
               + section_title("finds", "Salvage" if lang == "en" else "Rescate", "Finds & salvage" if lang == "en" else "Hallazgos y chatarra")
               + f'<div class="ggrid">{"".join(rcard(i) for i in loot)}</div>'
               + section_title("rock", "Geology" if lang == "en" else "Geología", "What the drill meets" if lang == "en" else "Contra qué choca el taladro",
                               "Harder rock with low drill effectiveness takes longer. Effort = durability ÷ effectiveness." if lang == "en"
                               else "La roca más dura con poca eficacia de perforación tarda más. Esfuerzo = durabilidad ÷ eficacia.")
               + f"""<div class="tablewrap"><table class="data"><thead><tr><th>{'Material' if lang == 'en' else 'Material'}</th><th>{u('hardness', lang)}</th>
<th>{u('durability', lang)}</th><th>{u('drill_eff', lang)}</th><th>{u('effort', lang)}</th></tr></thead><tbody>{mrows}</tbody></table></div>"""
               + section_title("currency", "Economy" if lang == "en" else "Economía", "Currency" if lang == "en" else "Moneda",
                               "Three coins, one stamp. Traders take the coins you carry first, then your bank balance, and pay every sale into the bank." if lang == "en"
                               else "Tres monedas, un sello. Los comerciantes cobran primero con las monedas que llevás y después con tu saldo del banco, y depositan cada venta en el banco.")
               + f'<div class="coins">{coins}</div>')
    entries = [("ores", "Ores" if lang == "en" else "Minerales"), ("finds", "Finds" if lang == "en" else "Hallazgos"),
               ("rock", "Geology" if lang == "en" else "Geología"), ("currency", "Currency" if lang == "en" else "Moneda")]
    body = wiki_header(lang, "Resources" if lang == "en" else "Recursos", "Everything we need comes from below" if lang == "en" else "Todo lo que necesitamos viene de abajo",
                       "Ore, crystal, salvage and coin: what you dig, find and carry home." if lang == "en"
                       else "Mineral, cristal, chatarra y moneda: lo que excavás, encontrás y llevás a casa.",
                       "shots/world_c3.webp")
    body += wiki(lang, entries, content)
    return page(lang, "resources", "Resources" if lang == "en" else "Recursos", body)


def page_bestiary(lang):
    fac = {f["id"]: f for f in FACTIONS}
    bb = fac["faction.burrowborn"]
    F = FACTION["faction.burrowborn"]
    traits = "".join(f"<li>{e(x)}</li>" for x in F["traits"][lang])
    hier_es = {"Swarm": "Enjambre", "Brute": "Bruto", "Alpha": "Alfa"}
    hier = " → ".join(f"<span>{e(hier_es.get(x, x) if lang == 'es' else x)}</span>" for x in bb["hierarchy"].split(" → "))
    faction_html = f"""{section_title('burrowborn', 'Faction' if lang == 'en' else 'Facción', 'The Burrowborn', F['identity'][lang])}
<div class="cls-grid"><div class="panel"><p>{e(F['visual'][lang])}</p><ul class="traits">{traits}</ul></div>
<div class="panel"><dl class="kv kv-col"><div><dt>{'Communication' if lang == 'en' else 'Comunicación'}</dt><dd>{e(F['communication'][lang])}</dd></div>
<div><dt>{'Territory' if lang == 'en' else 'Territorio'}</dt><dd>{e(F['territory'][lang])}</dd></div>
<div><dt>{'Hierarchy' if lang == 'en' else 'Jerarquía'}</dt><dd class="hier">{hier}</dd></div></dl></div></div>"""

    def mob(n):
        M = MOBS[n["id"]]
        dps = n["attack_damage"] / n["attack_cooldown"]
        rules = "".join(f"<li>{e(r)}</li>" for r in M["rules"][lang])
        verbs = "".join(f"<span>{e(v)}</span>" for v in n.get("verbs", []))
        abil = ""
        for a in n.get("abilities", []):
            # Formas de habilidad (2026-10-10, dragones): golpe, cono, linea, mordida, curacion. Solo lo que trae el dato.
            bits = []
            if a.get("damage"):
                bits.append(f'{a["damage"]} {u("damage", lang).lower()}')
            if a.get("heal"):
                bits.append(f'+{round(a["heal"] * 100)}% {u("hp", lang)}')
            if a.get("radius"):
                bits.append(f'{"radius" if lang == "en" else "radio"} {num(a["radius"], lang)} m')
            if a.get("range"):
                bits.append(f'{num(a.get("min_range", 0), lang)}–{num(a["range"], lang)} m')
            if a.get("width"):
                bits.append(f'{"width" if lang == "en" else "ancho"} {num(a["width"], lang)} m')
            if a.get("half_angle") and a.get("shape") == "cone":
                bits.append(f'{num(a["half_angle"] * 2, lang)}°')
            bits.append(f'{"wind-up" if lang == "en" else "carga"} {num(a["windup"], lang)} s')
            bits.append(f'{u("cooldown", lang).lower()} {num(a["cooldown"], lang)} s')
            abil += (f'<div class="mob-ab"><p class="kicker">{"Telegraphed attack" if lang == "en" else "Ataque anunciado"}</p><h4>{e(a["name"])}</h4>'
                     f'<p>{" · ".join(bits)}</p></div>')
        faction = fac[n["faction"]]["name"] if n.get("faction") in fac else M.get("faction", L("", ""))[lang]
        has_icon = os.path.exists(os.path.join(ROOT, "assets/img/icons", n["id"] + ".png"))
        # Retrato renderizado del juego (assets/img/mobs, 2026-10-10) antes que el icono viejo de 160 px.
        if os.path.exists(os.path.join(ROOT, "assets/img/mobs", n["id"] + ".webp")):
            art = f'<img class="mob-img" src="../assets/img/mobs/{e(n["id"])}.webp" alt="{e(n["display_name"])}" loading="lazy" width="320" height="320">'
        elif has_icon:
            art = icon(n["id"], "mob-img", n["display_name"])
        else:
            art = f'<span class="mob-img mob-ph">{e(n["display_name"][0])}</span>'
        # Botin completo en la ficha (2026-10-10): chatarra + monedas + tabla "loot" del juego, cada item enlazado al wiki.
        def item_name(iid):
            return ITEMS[iid]["display_name"] if iid in ITEMS else iid
        drops = [f'<a href="{SL.item("item.scrap_component")}">Scrap Component</a> 100%']
        if n.get("coins"):
            drops.append(f'<a href="wiki/currency.html">{"Metal Coins" if lang == "en" else "Monedas de metal"}</a> {n["coins"][0]}–{n["coins"][1]}')
        for x in n.get("loot", []):
            q = x.get("quantity", [1, 1])
            qty = f" ×{q[0]}" if q[0] == q[1] and q[0] > 1 else (f" ×{q[0]}–{q[1]}" if q[0] != q[1] else "")
            drops.append(f'<a href="{SL.item(x["item"])}">{e(item_name(x["item"]))}</a>{qty} {num(round(x.get("chance", 1) * 100), lang)}%')
        drops_html = f'<p class="found"><span>{"Drops" if lang == "en" else "Botín"}</span>{" · ".join(drops)}</p>'
        threat = n.get("threat")
        threat_html = f'<div><dt>{u("threat", lang)}</dt><dd>{"◆" * min(5, max(1, round(threat / 2)))}<small>{threat}</small></dd></div>' if threat else ""
        xp_html = f'<div><dt>{u("xp", lang)}</dt><dd>{n["xp"]}</dd></div>' if n.get("xp") else ""
        return f"""<article class="mob" id="{e(n['id'])}">
  <div class="mob-art">{art}<div class="verbs">{verbs}</div></div>
  <div class="mob-main">
    <p class="kicker">{f'<a class="htier" href="wiki/experience.html#hunting-tiers" title="{e(u("hunt_tier", lang))}">T{n["hunt_tier"]}</a> ' if n.get("hunt_tier") else ""}{e(faction)} · {e(M['role'][lang])}</p>
    <h3><a href="{SL.mob(n['id'])}">{e(n['display_name'])}</a></h3>
    <p class="mob-lore">{e(M['lore'][lang])}</p>
    <dl class="mob-stats">
      <div><dt>{u('hp', lang)}</dt><dd>{n['max_health']}</dd></div>
      <div><dt>{u('attack', lang)}</dt><dd>{n['attack_damage']}<small>/{num(n['attack_cooldown'], lang)}s</small></dd></div>
      <div><dt>{u('dps', lang)}</dt><dd>{num(dps, lang, 1)}</dd></div>
      <div><dt>{u('speed', lang)}</dt><dd>{num(n['movement_speed'], lang)}<small>m/s</small></dd></div>
      <div><dt>{u('detection', lang)}</dt><dd>{num(n['detection_range'], lang)}<small>m</small></dd></div>
      {threat_html}{xp_html}
    </dl>
    {abil}
    <div class="mob-how"><p class="kicker">{u('how_to_fight', lang)}</p><ul>{rules}</ul></div>
    <p class="found"><span>{u('habitat', lang)}</span>{e(M['habitat'][lang])}</p>
    {drops_html}
  </div>
</article>"""

    # Todas las criaturas del juego por faccion (2026-10-23): Burrowborn, Castoffs, Mutantes, Rustbound, Wyrms; en cada
    # faccion, de menor a mayor tier (el orden de los datos desempata).
    by_id = {n["id"]: n for n in NPCS}

    def of(fid):
        ms = [n for n in NPCS if n.get("faction") == fid and n["id"] in MOBS and MOBS[n["id"]].get("lore")]
        # El tier del dato es texto (normal / elite / boss): se ordena por rango, no alfabeticamente (2026-10-27).
        rank = {"normal": 0, "elite": 1, "boss": 2}
        return "".join(mob(n) for n in sorted(ms, key=lambda n: (n.get("hunt_tier", 0), rank.get(n.get("tier"), 0), n.get("max_health", 0))))
    burrow = of("faction.burrowborn")
    human = of("faction.castoffs")
    mutants = of("faction.mutants")
    rust = of("faction.rustbound")
    wyrms = of("faction.wyrms")
    bloom = of("faction.bloom")
    lineworks = of("faction.lineworks")
    # Capturas de los dragones en The Cinder Deep (2026-10-10): reposo y aviso de la ola de fuego.
    wyrm_shots = '<div class="wyrm-shots">' + "".join(
        f'<figure><a href="../assets/img/{b}.webp"><img src="../assets/img/{b}_800.webp" srcset="../assets/img/{b}_800.webp 800w, ../assets/img/{b}.webp 1600w" '
        f'sizes="(max-width: 680px) 100vw, 50vw" alt="{e(c[lang])}" width="800" height="450" loading="lazy" decoding="async"></a><figcaption>{e(c[lang])}</figcaption></figure>'
        for mid in ("npc.dragon", "npc.greater_dragon") for b, c in MOB_SHOTS.get(mid, [])) + "</div>"
    rumours = ""
    for fid in [f["id"] for f in FACTIONS if f.get("status") == "planned" and f["id"] in FACTION]:
        f = fac[fid]
        rumours += (f'<article class="rumour"><p class="kicker">{e(FACTION[fid]["identity"][lang])}</p><h3>{e(f["name"])}</h3>'
                    f'<p>{e(FACTION[fid]["rumour"][lang])}</p><span class="tag tag-soon">{u("planned", lang)}</span></article>')
    content = (faction_html + f'<div class="mobs">{burrow}</div>'
               + section_title("humans", "Faction" if lang == "en" else "Facción", "People" if lang == "en" else "Gente",
                               "Not everything down here is an animal." if lang == "en" else "No todo lo que hay acá abajo es un animal.")
               + f'<div class="mobs">{human}</div>'
               + section_title("mutants", "Faction" if lang == "en" else "Facción", fac["faction.mutants"]["name"] if "faction.mutants" in fac else "The Mutants",
                               "The Saltpan's edges belong to something that used to be people." if lang == "en" else "Los bordes del Saltpan son de algo que antes era gente.")
               + f'<div class="mobs">{mutants}</div>'
               + section_title("rustbound", "Faction" if lang == "en" else "Facción", fac["faction.rustbound"]["name"],
                               "Under the Sump, VDI's machines still receive instructions." if lang == "en" else "Bajo el Sump, las máquinas de VDI todavía reciben instrucciones.")
               + f'<div class="mobs">{rust}</div>'
               + (section_title("bloom", "Faction" if lang == "en" else "Facción", fac["faction.bloom"]["name"],
                                "Under the Sump's sinkhole, one fungus wears many bodies." if lang == "en" else "Bajo el sumidero del Sump, un solo hongo usa muchos cuerpos.")
                  + f'<div class="mobs">{bloom}</div>' if bloom else "")
               + (section_title("lineworks", "Faction" if lang == "en" else "Facción", fac["faction.lineworks"]["name"],
                                "In the Old Tunnels, the rail line still keeps its own staff." if lang == "en" else "En los Old Tunnels, la línea de trenes todavía tiene su propio personal.")
                  + f'<div class="mobs">{lineworks}</div>' if lineworks else "")
               + section_title("wyrms", "Faction" if lang == "en" else "Facción", "The Wyrms",
                               "Below Frontier Road east, something keeps a nest." if lang == "en" else "Bajo Frontier Road este, algo cuida un nido.")
               + wyrm_shots
               + f'<div class="mobs">{wyrms}</div>'
               + section_title("rumours", "Field reports" if lang == "en" else "Informes de campo", "Rumours from below" if lang == "en" else "Rumores de abajo",
                               "Operators come back with stories. Some of them are true." if lang == "en" else "Los operadores vuelven con historias. Algunas son ciertas.")
               + f'<div class="rumours">{rumours}</div>')
    entries = [("burrowborn", "Burrowborn"), ("humans", "People" if lang == "en" else "Gente"), ("mutants", "Mutants" if lang == "en" else "Mutantes"),
               ("rustbound", "Rustbound")] + ([("bloom", "The Bloom")] if bloom else []) + ([("lineworks", "Lineworks")] if lineworks else []) + [("wyrms", "Wyrms"),
               ("rumours", "Rumours" if lang == "en" else "Rumores")]
    body = wiki_header(lang, "Bestiary" if lang == "en" else "Bestiario", "What hunts below" if lang == "en" else "Lo que caza abajo",
                       "Know what you are fighting before it knows you are there." if lang == "en" else "Conocé contra qué peleás antes de que sepa que estás ahí.",
                       "concept/tile_wilds.jpg")
    body += wiki(lang, entries, content)
    return page(lang, "bestiary", "Bestiary" if lang == "en" else "Bestiario", body)


ATLAS_SIZES = {}


def atlas_section(lang):
    """Atlas ilustrado del mundo (2026-10-11): lamina generada por src/atlas.py. Desde 2026-10-12 va despues del mapa
    interactivo y su corte de profundidad se incrusta en linea (data-zone por placa) para resaltarse junto con el mapa."""
    sz = ATLAS_SIZES.get(lang) or {"wide": (1600, 1808), "tall": (640, 3400)}
    # En la pagina va la lamina SIN corte (el corte vive en linea arriba); los enlaces abren la lamina completa.
    (w, h), (tw_, th) = sz.get("page_wide", sz["wide"]), sz.get("page_tall", sz["tall"])
    base = f"../assets/img/world/atlas_{lang}"
    en = lang == "en"
    alt = ("Field atlas: plan of the playable region with every map, passage and service, a depth cross-section from the surface "
           "to the Deep Survey's floor 3 (520 m), the recommended route from the Outpost to Dustline and the stairs down to the Cinder Deep."
           if en else "Atlas de campo: planta de la región jugable con cada mapa, pasaje y servicio, un corte de profundidad desde la "
           "superficie hasta el piso 3 de The Deep Survey (520 m), la ruta recomendada del Outpost a Dustline y la escalera a The Cinder Deep.")
    hint = ("Ctrl / ⌘ + scroll, double-click or pinch to zoom · drag to move" if en
            else "Ctrl / ⌘ + rueda, doble clic o pellizco para hacer zoom · arrastrá para moverte")
    ctrl = (f'<div class="atlas-ctrl"><button type="button" data-azoom="in" aria-label="{"Zoom in" if en else "Acercar"}">+</button>'
            f'<button type="button" data-azoom="out" aria-label="{"Zoom out" if en else "Alejar"}">−</button>'
            f'<button type="button" data-azoom="reset" aria-label="{"Reset view" if en else "Restablecer vista"}">⤢</button></div>')
    sec = AT.section_inline(lang)
    sec_cap = ("Live with the map above: the zone you pick lights up here. Hover a plate to find it on the map, click it to open it on its level."
               if en else "Vive con el mapa de arriba: la zona que elegís se enciende acá. Pasá por una placa para ubicarla en el mapa, hacé clic para abrirla en su nivel.")
    sec_fig = (f'<figure class="atlas-sec" data-atlas-sec>{sec["w"]}{sec["t"]}<figcaption>{e(sec_cap)}</figcaption></figure>')
    return (section_title("atlas", "Field atlas" if en else "Atlas de campo", "How the maps connect" if en else "Cómo se conectan los mapas",
                          "The same world as a surveyor's sheet: the depth cross-section first, then the plan with surface and workings and every passage with the sign you will read in the game. Follow the amber line from the Outpost to Dustline; the full-size links open the complete sheet."
                          if en else "El mismo mundo como lámina de relevamiento: primero el corte de profundidad, después la planta con superficie y galerías y cada pasaje con el cartel que vas a leer en el juego. Seguí la línea ámbar del Outpost a Dustline; los enlaces de tamaño completo abren la lámina entera.")
            + sec_fig
            + f'<figure class="atlas" data-atlas><div class="atlas-vp" tabindex="0" aria-label="{e(alt)}"><div class="atlas-stage">'
            f'<picture><source media="(max-width: 720px)" srcset="{base}_page_m.svg" width="{tw_}" height="{th}">'
            f'<img src="{base}_page.svg" width="{w}" height="{h}" alt="{e(alt)}" decoding="async" draggable="false"></picture></div></div>{ctrl}'
            f'<figcaption><span class="atlas-hint">{e(hint)}</span><span class="atlas-links"><a href="{base}.svg" target="_blank" rel="noopener">'
            f'{"Open full size" if en else "Abrir en tamaño completo"} ↗</a><a href="{base}_m.svg" target="_blank" rel="noopener">{"Phone version" if en else "Versión para teléfono"} ↗</a></span></figcaption></figure>')


def lore_section(lang):
    def entry(eid, kicker, title, body, link, _col=None, extra=""):
        more = f'<a class="textlink" href="{link}">{"Read more" if lang == "en" else "Leer más"} {svg("arrow")}</a>' if link else ""
        return (f'<article class="lore-e reveal" id="lore-{eid}"><p class="kicker">{e(kicker[lang])}</p><h3>{e(title[lang])}</h3>'
                f'<p>{e(body[lang])}</p>{extra}{more}</article>')
    civs = "".join(f'<a class="lore-civ" href="operators.html#{OP.CHIPS[cid]["key"]}" style="--c:{chip_color(cid)}"><b>{e(name[lang])}</b>'
                   f'<span>{e(civ_pattern(cid, lang))} · {e(city)}</span><small>{e(line[lang])}</small></a>' for cid, name, city, line in LO.CIVS)
    first = entry(*LO.ENTRIES[0])
    second = entry(*LO.ENTRIES[1], extra=f'<div class="lore-civs">{civs}</div>')
    rest = "".join(entry(*m) for m in LO.MORE)
    return (section_title("lore", "Lore" if lang == "en" else "Historia", LO.TITLE[lang], LO.LEAD[lang])
            + f'<div class="lore">{first}{second}{rest}</div>')


def page_world(lang):
    route = ""
    for r in TX.REGIONS:
        pts = "".join(f"<li>{e(p)}</li>" for p in r["points"][lang])
        route += f"""<article class="region" id="{r['id']}">
  <figure>{shot(r['img'], r['cap'][lang])}<figcaption>{e(r['cap'][lang])}</figcaption></figure>
  <div class="region-body">
    <p class="kicker"><span class="stratum">{r['depth']}</span>{e(r['kind'][lang])}</p>
    <h3>{e(r['name'])}</h3>
    <p class="region-lead">{e(r['lead'][lang])}</p>
    <p>{e(r['body'][lang])}</p>
    <ul class="points">{pts}</ul>
  </div>
  {shot_strip(r.get('more'), lang)}
</article>"""
    surface = ""
    for r in TX.SURFACE:
        surface += f"""<article class="region region-wide" id="{r['id']}">
  <figure>{shot(r['img'], r['cap'][lang])}<figcaption>{e(r['cap'][lang])}</figcaption></figure>
  <div class="region-body"><p class="kicker">{e(r['kind'][lang])}</p><h3>{e(r['name'])}</h3><p class="region-lead">{e(r['lead'][lang])}</p><p>{e(r['body'][lang])}</p></div>
  {shot_strip(r.get('more'), lang)}
</article>"""
    # El camino al este (2026-10-10): Frontier Road, Dustline y The Cinder Deep, con capturas actuales.
    east = ""
    for r in TX.EAST:
        # Tarjetas sin captura todavia (2026-10-23): solo el texto, a todo el ancho.
        has_shot = os.path.exists(os.path.join(ROOT, "assets", "img", r["img"] + ".webp"))
        fig = f"<figure>{shot(r['img'], r['cap'][lang])}<figcaption>{e(r['cap'][lang])}</figcaption></figure>" if has_shot else ""
        east += f"""<article class="region region-wide" id="{r['id']}"{'' if has_shot else ' style="grid-template-columns: 1fr"'}>
  {fig}
  <div class="region-body"><p class="kicker">{e(r['kind'][lang])}</p><h3>{e(r['name'])}</h3><p class="region-lead">{e(r['lead'][lang])}</p><p>{e(r['body'][lang])}</p></div>
  {shot_strip(r.get('more'), lang)}
</article>"""
    tiles = "".join(f'<figure class="tile"><img src="../assets/img/concept/{img}.jpg" alt="" loading="lazy"><figcaption><b>{e(n[lang])}</b><span>{e(d[lang])}</span></figcaption></figure>'
                    for img, n, d in TX.CONCEPT_REGIONS)
    cities = ""
    for cid, (city, line) in STORY[lang]["cities"].items():
        cities += (f'<a class="city" href="operators.html#{OP.CHIPS[cid]["key"]}" style="--c:{chip_color(cid)}"><span class="city-name">{e(city)}</span>'
                   f'<span class="city-civ">{e(OP.CHIPS[cid]["civ"][lang])} · {e(civ_pattern(cid, lang))}</span><span class="city-line">{e(line)}</span></a>')
    machines = "".join(f'<figure class="machine" style="--c:{chip_color(cid)}"><img src="../assets/img/concept/{img}.jpg" alt="{n}" loading="lazy"><figcaption><b>{n}</b><span>{e(OP.CHIPS[cid]["civ"][lang])} · {e(d[lang])}</span></figcaption></figure>'
                       for img, n, cid, d in TX.MACHINES)
    content = (lore_section(lang)
               + section_title("route", "The way down" if lang == "en" else "El camino hacia abajo", "The starting region" if lang == "en" else "La región inicial",
                             "The Outpost → shaft lift → The Threshold → The Shallows → The Deep Survey.")
               + f'<div class="regions">{route}</div>'
               + section_title("surface", "Open sky" if lang == "en" else "Cielo abierto", "The surface" if lang == "en" else "La superficie",
                               "The surface was never completely abandoned. A shaft on The Scarp drops straight to The Threshold." if lang == "en"
                               else "La superficie nunca fue completamente abandonada. Un pozo en The Scarp baja directo a The Threshold.")
               + f'<div class="regions">{surface}</div>'
               + section_title("east", "Frontier Road" if lang == "en" else "Frontier Road", "The road east" if lang == "en" else "El camino al este",
                               "From The Saltpan the old road runs east to Dustline. A cleft on the way drops into The Cinder Deep." if lang == "en"
                               else "Desde The Saltpan la vieja ruta sigue al este hasta Dustline. Una grieta en el camino baja a The Cinder Deep.")
               + f'<div class="regions">{east}</div>'
               + section_title("civilisations", "Beyond the region" if lang == "en" else "Más allá de la región", "The four cities" if lang == "en" else "Las cuatro ciudades",
                               "Home of each civilisation. You will hear of them long before you reach them." if lang == "en" else "El hogar de cada civilización. Vas a oír de ellas mucho antes de llegar.")
               + f'<div class="cities">{cities}</div>'
               + section_title("regions", "The wider world" if lang == "en" else "El mundo", "Five kinds of place" if lang == "en" else "Cinco tipos de lugar")
               + f'<div class="tiles">{tiles}</div>'
               + section_title("machines", u("planned", lang), "Excavators" if lang == "en" else "Excavadoras",
                               "One day the drill becomes a machine you ride: your mount, your cargo and your way through the hardest rock." if lang == "en"
                               else "Algún día el taladro será una máquina que manejás: tu montura, tu carga y tu camino a través de la roca más dura.")
               + f'<div class="machines">{machines}</div>')
    entries = [("map", "Interactive map" if lang == "en" else "Mapa interactivo"), ("atlas", "Field atlas" if lang == "en" else "Atlas de campo"),
               ("lore", "Lore" if lang == "en" else "Historia"),
               ("route", "Starting region" if lang == "en" else "Región inicial"), ("surface", "Surface" if lang == "en" else "Superficie"),
               ("east", "The road east" if lang == "en" else "El camino al este"),
               ("civilisations", "Cities" if lang == "en" else "Ciudades"), ("regions", "The wider world" if lang == "en" else "El mundo"),
               ("machines", "Excavators" if lang == "en" else "Excavadoras")]
    body = wiki_header(lang, "World" if lang == "en" else "Mundo", "Every layer hides a history" if lang == "en" else "Cada estrato esconde una historia",
                       "Depth is not the only danger. A shallow flooded tunnel can be worse than a deep, dry cavern." if lang == "en"
                       else "La profundidad no es el único peligro. Un túnel inundado poco profundo puede ser peor que una caverna profunda y seca.",
                       "concept/city.jpg")
    # Orden (2026-10-12): primero el mapa interactivo con su leyenda y el viaje, despues el atlas de campo a todo el
    # ancho, y recien entonces el resto con el indice repetido como guia visual.
    body += wiki(lang, entries, WM.section(lang, section_title)).replace('class="wrap wiki"', 'class="wrap wiki wiki-first"', 1)
    body += f'<div class="wrap atlas-wrap">{atlas_section(lang)}</div>'
    body += wiki(lang, entries, content, ghost_toc=True)
    head = ('<link rel="stylesheet" href="../assets/css/worldmap.css">\n<script defer src="../assets/js/worldmap.js"></script>\n'
            '<script defer src="../assets/js/atlas.js"></script>')
    return page(lang, "world", "World" if lang == "en" else "Mundo", body, extra_head=head)


def fight_time(seconds, lang):
    """Attack-seconds as a readable time: minutes under 90 min, else hours (skill curve tables, 2026-11-03)."""
    minutes = seconds / 60
    if minutes < 90:
        return f"{num(max(1, round(minutes)), lang)} min"
    return f"{num(round(minutes / 60, 1 if minutes < 600 else None), lang)} h"


def page_manual(lang):
    steps = "".join(f'<li><h3>{e(a[lang])}</h3><p>{e(b[lang])}</p></li>' for a, b in TX.FIRST_STEPS)
    keys = "".join(f'<div class="kb"><kbd>{e(k)}</kbd><span>{e(d[lang])}</span></div>' for k, d in TX.CONTROLS)
    tiers = "".join(f'<div class="tierc"><b>T{i + 1}</b><span>{u("level", lang)} {lv}+</span></div>' for i, lv in enumerate(GEAR_TIER_LEVELS))
    xp_rows = "".join(f'<tr><td>{lv}</td><td class="n">{num(xp_to_next(lv), lang)}</td><td class="n">{num(GD.total_xp(lv + 1), lang)}</td></tr>'
                      for lv in (1, 2, 5, 10, 15, 20, 30, 40, 60, 100))
    mob_xp = {n["id"]: n.get("xp", 0) for n in NPCS}
    xps = num(CM.XP_PER_ATTACK_SECOND, lang)
    ob = OP.body()
    skill_rows = "".join(f'<tr><td>{lv}</td><td class="n">{num(skill_xp_for(lv), lang)}</td><td class="n">{fight_time(skill_xp_for(lv) / CM.XP_PER_ATTACK_SECOND, lang)}</td><td class="n">+{lv - 1}%</td></tr>'
                         for lv in (2, 5, 10, 20, 35, 50, 70, 100))
    fam_list = "".join(f'<li><b>{e(FAMILIES[f][lang])}</b><span>{e(FAMILY_DESC[f][lang])}</span></li>' for f in FAMILIES)
    en = lang == "en"
    content = f"""
{section_title('first', 'Newcomers' if en else 'Recién llegados', 'Your first descent' if en else 'Tu primer descenso')}
<ol class="steps">{steps}</ol>

{section_title('controls', 'Keyboard & mouse' if en else 'Teclado y mouse', 'Controls' if en else 'Controles')}
<div class="keys">{keys}</div>

{section_title('operator', 'Character' if en else 'Personaje', 'The operator' if en else 'El operador',
               'There are no classes: every operator has the same body. Your look is cosmetic, your gear sets damage, defence and speed, and the power chip in MOD I sets C.' if en
               else 'No hay clases: todo operador tiene el mismo cuerpo. Tu aspecto es sólo estético, tu equipo define el daño, la defensa y la velocidad, y el chip de poder en MOD I define la C.')}
<div class="cls-grid">
  <div class="panel formula">
    <p class="kicker">{'How it adds up' if en else 'Cómo se calcula'}</p>
    <p><b>{u('health', lang)}</b> = {ob['health']} + {ob['health_lvl']} × ({u('level', lang).lower()} − 1)</p>
    <p><b>{u('carry', lang)}</b> = {num(int(ob['carry']), lang)} kg + {num(ob['carry_lvl'], lang)} kg × ({u('level', lang).lower()} − 1) {'+ backpack' if en else '+ mochila'}</p>
    <p><b>{u('energy', lang)}</b> = {num(int(ob['energy']), lang)} × {'level factor × cell rating / 100' if en else 'factor de nivel × potencia de la celda / 100'}</p>
    <p><b>{u('move_speed', lang)}</b> = {num(ob['speed'], lang)} m/s × {'gear (−25% … +15%)' if en else 'equipo (−25% … +15%)'}</p>
  </div>
  <div class="panel"><p>{'Pick an accent and a headgear when you create your operator. Old Brannock lets you take one of four power chips from the case beside the Starter Crate: Bastion, Long Shot, Bloom or Overload. It goes in MOD I; swap it out of combat.' if en
      else 'Al crear tu operador elegís un acento y un equipo de cabeza. El viejo Brannock te deja llevar uno de los cuatro chips de poder del estuche que está junto al Starter Crate: Bastion, Long Shot, Bloom u Overload. Va en MOD I; cambialo fuera de combate.'}</p>
    <a class="textlink" href="operators.html">{u('meet_operators', lang)} {svg('arrow')}</a></div>
</div>

{section_title('combat', 'Combat' if en else 'Combate', 'Damage & defense' if en else 'Daño y defensa')}
<div class="cls-grid">
  <div class="panel formula">
    <p class="kicker">{'Your hit' if en else 'Tu golpe'}</p>
    <p class="eq">{'weapon base × skill & level bonus × ammo × (1 + trait %)' if en else 'base del arma × bono de habilidad y nivel × munición × (1 + rasgo %)'}</p>
    <p>{'Every operator hits the same with the same weapon. Each weapon skill adds its trait as a percentage (Heat, Ambush, Range, Suppression, Overcharge, Crush); Long Shot and Overload multiply one hit.' if en
        else 'Todo operador pega igual con la misma arma. Cada habilidad de arma suma su rasgo como porcentaje (Calor, Emboscada, Alcance, Supresión, Sobrecarga, Aplastar); Long Shot y Overload multiplican un golpe.'}</p>
    <a class="textlink" href="items.html#calculator">{u('calc_title', lang)} {svg('arrow')}</a>
  </div>
  <div class="panel formula">
    <p class="kicker">{'Their hit' if en else 'Su golpe'}</p>
    <p class="eq">{'reduction = rating ÷ (rating + 100), max 75%' if en else 'reducción = valor ÷ (valor + 100), máx. 75%'}</p>
    <p>{'Armor counts against physical damage, resistance against everything else. 100 armor halves a physical hit.' if en
        else 'La armadura cuenta contra el daño físico y la resistencia contra todo lo demás. 100 de armadura reduce un golpe físico a la mitad.'}</p>
    <p>{f'Everyone starts at {num(int(ob["armor"]), lang)} armor and {num(int(ob["res"]), lang)} resistance; the rest is gear. A full plate set is the most you can wear, and the slowest you can walk.' if en
        else f'Todos arrancan con {num(int(ob["armor"]), lang)} de armadura y {num(int(ob["res"]), lang)} de resistencia; el resto es equipo. Un juego de placas completo es lo máximo que podés llevar, y lo más lento que podés caminar.'}</p>
  </div>
</div>

{section_title('aiming', 'Combat' if en else 'Combate', 'Aiming & swinging' if en else 'Apuntar y golpear',
               'Guns have no auto-attack: every shot goes where you aim it, and it can miss.' if en
               else 'Las armas de fuego no atacan solas: cada disparo va a donde apuntás, y puede fallar.')}
<div class="cls-grid">
  <div class="panel"><p class="kicker">{'Ranged weapons' if en else 'Armas a distancia'}</p>
    <p>{'Every ranged weapon fires where you aim. On desktop, left-click fires at the cursor; hold it (or Space) to keep firing. A shot hits the first creature on its line (the shotgun hits inside its cone). Walls stop it, and a miss still spends the round.' if en
        else 'Toda arma a distancia dispara a donde apuntás. En la computadora, el clic izquierdo dispara al cursor; mantenelo (o la barra espaciadora) para seguir disparando. El disparo le pega a la primera criatura en su línea (la escopeta, adentro de su cono). Las paredes lo frenan, y un disparo errado igual gasta la bala.'}</p>
    <p>{'On a touchscreen, hold ATTACK: the aim line points at the nearest enemy in front of you. A short drag in any direction steers it (the aim follows your thumb, so turning right round is easy), release to fire, or slide back to where you pressed to cancel (it turns red).' if en
        else 'En pantalla táctil, mantené ATTACK: la línea de puntería apunta al enemigo más cercano delante tuyo. Un arrastre corto para cualquier lado la mueve (la puntería sigue a tu pulgar, así que darte vuelta es fácil), soltá para disparar, o volvé a donde apretaste para cancelar (se pone rojo).'}</p></div>
  <div class="panel"><p class="kicker">{'Melee weapons' if en else 'Cuerpo a cuerpo'}</p>
    <p>{'Space strikes the nearest enemy; right-click plus left-click strikes along the cursor\'s arc. Each weapon swings its own way: knives flick, blades slash, hammers and axes swing wide and heavy, chainsaws grind. Long chains mix forehand, backhand, overheads and thrusts. Hold Space (or ATTACK on a touchscreen) to keep striking at the weapon\'s pace; a press just before it is ready is kept, not lost.' if en
        else 'La barra espaciadora golpea al enemigo más cercano; clic derecho más clic izquierdo golpea en el arco del cursor. Cada arma golpea a su manera: los cuchillos cortan rápido, las hojas tajean, los martillos y las hachas barren amplio y pesado, las motosierras muelen. Las cadenas largas mezclan derechas, reveses, golpes por arriba y estocadas. Mantené la barra espaciadora (o ATTACK en pantalla táctil) para seguir golpeando al ritmo del arma; si apretás justo antes de que esté lista, el golpe no se pierde.'}</p></div>
</div>
<div class="region-shots">
  <figure><a href="../assets/img/shots/combat_aim_desktop.webp"><img src="../assets/img/shots/combat_aim_desktop_800.webp" alt="{'A Scout Rifle shot aimed at the cursor: the aim line runs out to the weapon’s reach.' if en else 'Un disparo de Scout Rifle apuntado al cursor: la línea de puntería llega hasta el alcance del arma.'}" width="800" height="450" loading="lazy" decoding="async"></a>
    <figcaption>{'Desktop: the shot goes to the cursor; the line shows the weapon’s real reach and width.' if en else 'Computadora: el disparo va al cursor; la línea muestra el alcance y el ancho reales del arma.'}</figcaption></figure>
  <figure><a href="../assets/img/shots/combat_aim_touch.webp"><img src="../assets/img/shots/combat_aim_touch_800.webp" alt="{'Touch controls: ATTACK held and the thumb dragged off it to steer the aim.' if en else 'Controles táctiles: ATTACK mantenido y el pulgar arrastrado afuera para mover la puntería.'}" width="800" height="450" loading="lazy" decoding="async"></a>
    <figcaption>{'Touch: hold ATTACK, drag off it to steer, release to fire.' if en else 'Táctil: mantené ATTACK, arrastrá afuera para apuntar, soltá para disparar.'}</figcaption></figure>
</div>

{section_title('skills', 'Training' if en else 'Entrenamiento', 'Weapon skills' if en else 'Habilidades de arma',
               'Skills belong to weapon families. Every hit that lands trains the family of the weapon that dealt it, at the same rate for everyone.' if en
               else 'Las habilidades pertenecen a familias de armas. Cada golpe que conectás entrena la familia del arma que lo dio, al mismo ritmo para todos.')}
<div class="cls-grid">
  <div class="panel"><ul class="fams">{fam_list}</ul></div>
  <div class="panel">
    <p>{f'Skills train by time spent fighting: {xps} skill XP per second of attacking with any weapon, 8 per hit blocked with a shield. Each level adds +1% damage with that family, up to 100, and costs 12.5% more than the last: skill 10 takes about 20 minutes, 35 about ten hours. From Tier 2 a weapon also asks for its skill: {", ".join(f"T{i + 1} {v}" for i, v in enumerate(CM.TIER_SKILL) if i > 0)}.' if en
        else f'Las habilidades se entrenan por tiempo de pelea: {xps} XP de habilidad por segundo de ataque con cualquier arma, 8 por golpe bloqueado con escudo. Cada nivel suma +1% de daño con esa familia, hasta 100, y cuesta un 12,5% más que el anterior: la habilidad 10 lleva unos 20 minutos, la 35 unas diez horas. Desde el rango 2 un arma también pide su habilidad: {", ".join(f"T{i + 1} {v}" for i, v in enumerate(CM.TIER_SKILL) if i > 0)}.'}</p>
    <div class="tablewrap"><table class="data compact"><thead><tr><th>{'Skill' if en else 'Nivel'}</th><th>{'Total XP' if en else 'XP total'}</th><th>{'Time fighting' if en else 'Tiempo de pelea'}</th><th>{u('damage', lang)}</th></tr></thead><tbody>{skill_rows}</tbody></table></div>
    <p class="note">{'Shielding: 8% damage reduction with a shield, +0.2% per level, up to 40%.' if en else 'Escudos: 8% de reducción con escudo, +0,2% por nivel, hasta 40%.'}</p>
  </div>
</div>

{section_title('levels', 'Progression' if en else 'Progresión', 'Levels & gear tiers' if en else 'Niveles y rangos de equipo',
               'There is no level cap, and every level costs more than the last. Creatures award XP when they fall; each level adds +0.6% to all your damage and unlocks better gear tiers.' if en
               else 'No hay tope de nivel, y cada nivel cuesta más que el anterior. Las criaturas dan XP al caer; cada nivel suma +0,6% a todo tu daño y desbloquea mejores rangos de equipo.')}
<div class="tiers">{tiers}</div>
<div class="cls-grid">
  <div class="tablewrap"><table class="data compact"><thead><tr><th>{u('level', lang)}</th><th>{'XP to next' if en else 'XP al siguiente'}</th><th>{'Total to reach next' if en else 'Total para el siguiente'}</th></tr></thead><tbody>{xp_rows}</tbody></table></div>
  <div class="panel"><p class="eq">{'total XP for level L = 50/3 · (L³ − 6L² + 17L − 12)' if en else 'XP total para el nivel L = 50/3 · (L³ − 6L² + 17L − 12)'}</p>
  <p>{f'Level 40 takes {num(GD.total_xp(40), lang)} XP in total. A Crawler is worth {mob_xp.get("npc.burrowborn_crawler")}, a Ravager {mob_xp.get("npc.burrowborn_ravager")}, a Dragon {mob_xp.get("npc.dragon")}.' if en else f'El nivel 40 requiere {num(GD.total_xp(40), lang)} XP en total. Un Crawler vale {mob_xp.get("npc.burrowborn_crawler")}; un Ravager, {mob_xp.get("npc.burrowborn_ravager")}; un Dragon, {mob_xp.get("npc.dragon")}.'}</p>
  <a class="textlink" href="wiki/experience.html">{'XP calculator & kill XP' if en else 'Calculadora de XP y XP por criatura'} {svg('arrow')}</a>
  <p>{'Gear can also ask for a minimum level or skill. No item is locked to a kind of operator.' if en else 'El equipo también puede pedir un nivel o una habilidad mínima. Ningún objeto está reservado a un tipo de operador.'}</p>
  <p>{'Every award shows where it came from: a pale-gold +N XP rises over the creature that gave it (cyan, with PARTY SHARE, for a party split; over you for a quest reward).' if en
      else 'Cada premio muestra de dónde salió: un +N XP dorado pálido sube sobre la criatura que lo dio (celeste, con PARTY SHARE, si es reparto de grupo; sobre vos si es premio de una misión).'}</p></div>
</div>

{section_title('light', 'Survival' if en else 'Supervivencia', 'Light & energy' if en else 'Luz y energía')}
<div class="cls-grid">
  <div class="panel"><p>{'Your energy pool is the operator core × your level × your battery: it grows 1.5% per level, and better cells (Tiers I–VI) multiply it. The lantern drains it every second it is on, and Dash, powers and energy weapons spend it too. When it hits zero, the light goes out.' if en
      else 'Tu reserva de energía es el núcleo del operador × tu nivel × tu batería: crece un 1,5% por nivel y las mejores celdas (rangos I–VI) la multiplican. La linterna la consume cada segundo que está encendida, y el Dash, los poderes y las armas de energía también gastan. Cuando llega a cero, la luz se apaga.'}</p>
      <p>{'Out of combat, spare cells feed the worn one (the least-charged spare first); with no spares a slow natural trickle still brings energy back. In a fight, use a spare from its number key to quick-charge 30% of the pool at once, like a mana potion.' if en
      else 'Fuera de combate, las celdas de repuesto alimentan a la puesta (primero la de repuesto menos cargada); sin repuestos, un goteo natural lento igual devuelve energía. En una pelea, usá un repuesto con su tecla numérica para una carga rápida del 30% de la reserva de golpe, como una poción de maná.'}</p>
      <a class="textlink" href="wiki/batteries.html">{'Batteries, tiers & quick-charge' if en else 'Baterías, rangos y carga rápida'} {svg('arrow')}</a>
      <p>{'Toggle the lantern with T. Unequipping the battery empties your energy; equipping it again does not refill it.' if en else 'Prendé o apagá la linterna con T. Quitar la batería vacía tu energía; volver a equiparla no la recarga.'}</p></div>
  <div class="panel"><p class="eq">{'Simple Lantern: 9 m radius · 0.15/s · ≈ 11 min on Battery Cell I' if en else 'Simple Lantern: radio 9 m · 0,15/s · ≈ 11 min con Battery Cell I'}</p>
      <a class="textlink" href="items.html#lights">{'Compare lights' if en else 'Comparar luces'} {svg('arrow')}</a></div>
</div>

{section_title('drilling', 'Excavation' if en else 'Excavación', 'Drilling' if en else 'Perforación')}
<div class="cls-grid">
  <div class="panel"><p>{'Equip the Big Daddy Drill in the tool slot and hold F at a drill site. Ore seams give up resources; sealed walls of basalt open new routes. Some routes only exist once you drill them.' if en
      else 'Equipá el Big Daddy Drill en la ranura de herramienta y mantené F en un punto de perforación. Las vetas sueltan recursos; los muros sellados de basalto abren rutas nuevas. Algunas rutas sólo existen cuando las perforás.'}</p>
      <p>{'Ore and Lumenita faces grow back a few minutes after they break (Lumenita and relic faces take longer). Gates and sealed walls stay open.' if en
      else 'Las vetas de mineral y de Lumenita vuelven a crecer unos minutos después de romperse (las de Lumenita y reliquia tardan más). Los portones y muros sellados quedan abiertos.'}</p>
      <a class="textlink" href="wiki/geology.html#regrowth">{'Regrowth times' if en else 'Tiempos de regeneración'} {svg('arrow')}</a></div>
  <div class="panel"><p>{'Every material has hardness, durability and a drill effectiveness. Soft rock gives way at once; reinforced relic material fights back. Hard rock (Lumenita, relic material, Cinder Ilmenite) wants a stronger drill, the Vein Cutter: the Big Daddy still cuts it, at about a third of the speed. For 15 s only you and your party can pick up what a face drops.' if en
      else 'Cada material tiene dureza, durabilidad y eficacia de perforación. La roca blanda cede enseguida; el material reliquia reforzado se resiste. La roca dura (Lumenita, material reliquia, Cinder Ilmenite) pide un taladro más fuerte, el Vein Cutter: el Big Daddy igual la corta, a un tercio de la velocidad más o menos. Lo que suelta una veta es tuyo y de tu grupo por 15 s.'}</p>
      <a class="textlink" href="resources.html#rock">{'See the rock table' if en else 'Ver la tabla de rocas'} {svg('arrow')}</a></div>
</div>

{section_title('carry', 'Logistics' if en else 'Logística', 'Carry weight' if en else 'Peso de carga')}
<div class="panel"><p>{f'Everything has weight: what you wear and what you haul. Every operator starts with {num(int(ob["carry"]), lang)} kg of carry and gains {num(ob["carry_lvl"], lang)} per level. A backpack adds 20 cells that travel with it and +15 kg; the Hauler Frame carries more and slows you down. Drop the pack, and everything in it stays with the pack. Ore is heavy (1.5–2 kg a lump, 25 to a cell): haul it in bulk on a bike.' if en
     else f'Todo pesa: lo que vestís y lo que acarreás. Todo operador arranca con {num(int(ob["carry"]), lang)} kg de carga y suma {num(ob["carry_lvl"], lang)} por nivel. Una mochila suma 20 celdas que viajan con ella y +15 kg; el Hauler Frame carga más y te frena. Si soltás la mochila, todo lo que tiene se queda con ella. El mineral pesa (1,5 a 2 kg por terrón, 25 por celda): para mover mucho, usá una moto.'}</p></div>


{section_title('touch', 'Phones & tablets' if en else 'Teléfonos y tablets', 'Playing on touch' if en else 'Jugar en pantalla táctil')}
<div class="cls-grid">
  <div class="panel"><p>{'On a touchscreen the title says TOUCH ANYWHERE. On the login and name screens the form slides above the keyboard, so the field and the SIGN IN or CREATE button stay in view. The keyboard\'s Go jumps to the next empty field and signs in from the last one.' if en
      else 'En una pantalla táctil el título dice TOUCH ANYWHERE. En las pantallas de inicio de sesión y del nombre, el formulario sube por encima del teclado, así el campo y el botón SIGN IN o CREATE quedan a la vista. El Ir del teclado salta al siguiente campo vacío e inicia sesión desde el último.'}</p></div>
  <div class="panel"><p>{'Walk with the stick on the left: it appears where your thumb lands, clear of the screen edges. Bottom right: ATTACK (shows your ammo), DASH, POWER (with a chip) and USE (near something usable). Under the radar: BAG, MAP, QUESTS and MORE. With a ranged weapon, hold ATTACK, drag to aim and release to fire; with a melee weapon, ATTACK strikes the nearest enemy. You keep walking while you aim. Tap your health plate for status, the radar for the map. Your ammo has its own plate beside ATTACK. Dialog replies are big rows, made for a finger.' if en
      else 'Caminá con el joystick de la izquierda: aparece donde apoyás el pulgar, lejos de los bordes. Abajo a la derecha: ATTACK (muestra tu munición), DASH, POWER (con un chip) y USE (cerca de algo que se pueda usar). Debajo del radar: BAG, MAP, QUESTS y MORE. Con un arma a distancia, mantené ATTACK, arrastrá para apuntar y soltá para disparar; con un arma cuerpo a cuerpo, ATTACK golpea al enemigo más cercano. Seguís caminando mientras apuntás. Tocá tu placa de vida para ver el estado y el radar para el mapa. Tu munición tiene su propia placa junto a ATTACK. Las respuestas de los diálogos son filas grandes, hechas para el dedo.'}</p></div>
  <div class="panel"><p class="kicker">AUTO</p><p>{'For long walks, tap AUTO (top left, right of your health; R on a keyboard): you keep walking. Steer with the stick and let go, you keep going that way. To stop, tap AUTO again or pull the stick hard backwards; opening a window, talking, a new map or a wall stops it too.' if en
      else 'Para las caminatas largas, tocá AUTO (arriba a la izquierda, junto a tu vida; R en el teclado): seguís caminando solo. Doblá con el joystick y soltalo: seguís para ese lado. Para frenar, tocá AUTO otra vez o tirá fuerte el joystick para atrás; abrir una ventana, hablar, un mapa nuevo o una pared también lo frenan.'}</p></div>
  <div class="panel"><p class="kicker">{'Cancel a shot' if en else 'Cancelar un disparo'}</p><p>{'While you hold ATTACK to aim, a red ✕ CANCEL spot takes USE\'s place. Slide your thumb onto it and lift: no shot.' if en
      else 'Mientras mantenés ATTACK para apuntar, un círculo rojo ✕ CANCEL ocupa el lugar de USE. Llevá el pulgar ahí y soltá: no dispara.'}</p></div>
</div>

<div class="cls-grid">
  <div class="panel"><p class="kicker">{'Item info' if en else 'Info de objetos'}</p>
    <p>{'Press and hold any item (bag, depot, shop, quickbar) to open its card: stats compared with what you wear, what it needs and what traders pay back. A quick tap still selects; a drag still moves it.' if en
      else 'Mantené apretado cualquier objeto (bolsa, depósito, tienda, barra rápida) para abrir su ficha: estadísticas comparadas con lo que tenés puesto, qué pide y cuánto pagan los comerciantes. Un toque corto sigue seleccionando; arrastrar lo sigue moviendo.'}</p></div>
  <div class="panel"><p class="kicker">{'Shops' if en else 'Tiendas'}</p>
    <p>{'The trade window lists the goods on the left; big shops add a category bar on top (rifles, blades, ammo…). Tap a good to read it, pick how many and see your money after the buy before you press BUY. Up top: a big TOTAL, with ON HAND and BANK under it. Money reads $1,250. At the bike shop, tap a bike for its stats, BUY and the crane.' if en
      else 'La ventana de comercio lista la mercadería a la izquierda; las tiendas grandes suman arriba una barra de categorías (rifles, hojas, munición…). Tocá algo para leerlo, elegí cuántas y mirá cuánta plata te queda antes de apretar BUY. Arriba: un TOTAL grande y, abajo, ON HAND y BANK. La plata se lee $1.250. En el taller de motos, tocá una moto para ver sus datos, BUY y la grúa.'}</p></div>
</div>

{section_title('help', 'Troubleshooting' if en else 'Problemas', 'If the game will not start' if en else 'Si el juego no arranca')}
<div class="panel"><p>{'Windows: if the game closes right after it starts, start it again: it switches itself to DirectX 12 and relaunches once. You can also pick it in Settings › Graphics › GRAPHICS API (AUTO, VULKAN or DIRECTX 12). A change applies the next time you start the game.' if en
     else 'Windows: si el juego se cierra apenas arranca, abrilo de nuevo: se pasa solo a DirectX 12 y se vuelve a abrir una vez. También podés elegirlo en Settings › Graphics › GRAPHICS API (AUTO, VULKAN o DIRECTX 12). Un cambio se aplica la próxima vez que abras el juego.'}</p>
  <p>{'No sound, or too loud? Settings › SOUND has master and effects volume, and PLAY A TEST SHOT.' if en
     else '¿Sin sonido, o muy fuerte? Settings › SOUND tiene el volumen general y el de efectos, y PLAY A TEST SHOT.'}</p></div>
"""
    entries = [("first", "First descent" if en else "Primer descenso"), ("controls", "Controls" if en else "Controles"),
               ("operator", "The operator" if en else "El operador"), ("combat", "Combat" if en else "Combate"), ("aiming", "Aiming" if en else "Puntería"),
               ("skills", "Weapon skills" if en else "Habilidades"), ("levels", "Levels" if en else "Niveles"),
               ("light", "Light" if en else "Luz"), ("drilling", "Drilling" if en else "Perforación"), ("carry", "Carry" if en else "Carga"),
               ("touch", "Touch" if en else "Táctil"), ("help", "Troubleshooting" if en else "Problemas")]
    body = wiki_header(lang, "Field Manual" if en else "Manual de campo", "How the deep works" if en else "Cómo funciona lo profundo",
                       "Controls, numbers and the rules the server plays by. Read it once; it will save your light." if en
                       else "Controles, números y las reglas con las que juega el servidor. Leelo una vez; te va a ahorrar luz.",
                       "shots/field_hud.jpg")
    body += wiki(lang, entries, content)
    return page(lang, "manual", "Field Manual" if en else "Manual de campo", body)


def root_index():
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>DEEPKIN — What lies below</title>
<meta name="description" content="DEEPKIN — a cooperative underground action RPG. Choose your language · Elige tu idioma.">
<link rel="icon" href="assets/img/deepkin_mark.png">
<link rel="alternate" hreflang="en" href="en/index.html">
<link rel="alternate" hreflang="es" href="es/index.html">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400&family=Saira+Condensed:wght@600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/css/site.css">
<script>
(function(){
  var p=null; try{p=localStorage.getItem('deepkin-lang')}catch(e){}
  if(location.search.indexOf('choose')>-1) return;
  var l=p||((navigator.language||'en').toLowerCase().indexOf('es')===0?'es':'en');
  location.replace(l+'/index.html');
})();
</script>
</head>
<body class="gate">
<main class="gate-in">
  <img src="assets/img/deepkin_logo.png" alt="DEEPKIN — What lies below" width="1356" height="559">
  <div class="cta">
    <a class="btn btn-solid" href="en/index.html" data-setlang="en">English</a>
    <a class="btn" href="es/index.html" data-setlang="es">Español</a>
  </div>
  <p class="signal">261.6.66</p>
</main>
<script src="assets/js/site.js"></script>
</body>
</html>
"""


# Lo que --sync copia del repo del juego (2026-10-10): entidades, mundo, dialogos, misiones y las reglas en .gd
# (se leen las constantes, nunca se copian a mano).
SYNC_ENTITIES = ("appearance", "items", "npcs", "materials", "factions", "discoveries", "vehicles")
SYNC_FILES = {
    "data/world/world_map.json": "world/world_map.json",
    "data/world/respawn_hubs.json": "world/respawn_hubs.json",
    "data/world/zone_banners.json": "world/zone_banners.json",
    "data/starting_region.json": "starting_region.json",
    "shared/gameplay/rpg_rules.gd": "rules/rpg_rules.gd",
    "shared/gameplay/weapon_skills.gd": "rules/weapon_skills.gd",
    "shared/gameplay/combat_skills.gd": "rules/combat_skills.gd",
    # Rasgos en porcentaje, Trailblazer e intervalo por defecto (pase de balance 2026-10-24, src/combat_math.py).
    "shared/gameplay/combat_system.gd": "rules/combat_system.gd",
    "server/death_penalty.gd": "rules/death_penalty.gd",
    # Geology (2026-12-25): the skill curve and the bench rules (wiki_mech.page_assay).
    "shared/gameplay/geology_rules.gd": "rules/geology_rules.gd",
    # Operators (0.10.0, 2026-12-26): power chips, gear speed (operators page, wiki_mech).
    "shared/gameplay/power_chips.gd": "rules/power_chips.gd",
    "shared/gameplay/movement_rules.gd": "rules/movement_rules.gd",
    # Radio (0.12.0): the LOCAL stations (wiki_mech.page_radio, the news page's radio demo).
    "data/wayfarer/radio.json": "wayfarer/radio.json",
    # Hunting tiers and level doors (0.13.0): the T badge on creatures and zones, "Requires level N" on gated passages.
    "data/progression/hunt_tiers.json": "progression/hunt_tiers.json",
    "data/world/level_gates.json": "world/level_gates.json",
    # Improved weapons and drill power (0.13.1): the improvements, who drops them (wiki improved-weapons page), and the
    # drill-power rule (material pages: power needed, seconds to break with each drill).
    "data/loot/weapon_mods.json": "loot/weapon_mods.json",
    "data/loot/improved_weapons.json": "loot/improved_weapons.json",
    "shared/gameplay/drill_system.gd": "rules/drill_system.gd",
    # The leather set's bonus (2026-12-30, the drops report): it was missing from the sync.
    "data/loot/leather_set.json": "loot/leather_set.json",
    # 0.17.0: quest gates (the quests page's "unlocks a place"), death cover (Vantage Assurance, the salvage tag, the Ash
    # Saint), level perks and skill pacing (kill training and catch-up).
    "data/world/quest_gates.json": "world/quest_gates.json",
    "data/progression/cover.json": "progression/cover.json",
    "data/progression/perks.json": "progression/perks.json",
    "data/progression/skill_pacing.json": "progression/skill_pacing.json",
}
# Tiendas, casas y plantillas de excavacion (Fases 3-7, 2026-10-23): los lee el wiki (comercio, casas, excavaciones).
SYNC_DIRS = {"data/world/sets": "world/sets", "data/dialog": "dialog", "data/quests": "quests",
             "data/shops": "shops", "data/houses": "houses", "data/excavation": "excavation",
             "data/geology": "geology",
             # The game's translations (2026-12-30): Spanish names, dialogue, quest text and roles come from these overlays
             # (src/overlay.py), never from hand-written copies. locales.json holds the languages and version titles.
             "data/i18n": "i18n"}
# Constantes sueltas de archivos grandes del juego: (archivo, nombre) -> se guardan en data/rules/constants.json.
SYNC_CONSTANTS = [
    ("server/server_world.gd", "SCRAP_COMPONENT_ID"), ("server/server_world.gd", "COIN_ITEM_ID"),
    ("server/server_world.gd", "STARTER_AMMUNITION_ID"), ("shared/gameplay/player_inventory.gd", "POUCH_CELLS"),
    ("shared/networking/messages/depot_view.gd", "CELLS"), ("shared/networking/messages/computer_command.gd", "REACH"),
    ("client/terminal_commands.gd", "NETWORK_ADDRESS"),
    # Banco y combustible (2026-10-11): tope del saldo y alcances del surtidor.
    ("shared/gameplay/bank_rules.gd", "MAX_BALANCE"), ("world/fuel_station.gd", "COMPUTER_REACH"),
    ("world/fuel_station.gd", "PUMP_REACH"),
    # Fases 2-7 (2026-10-23): grupos, drones, regeneracion de bateria, ejecuciones, vehiculos y excavaciones (wiki_mech.py).
    ("shared/gameplay/party_rules.gd", "MAX_MEMBERS"), ("shared/gameplay/party_rules.gd", "SHARE_RANGE"),
    ("shared/gameplay/party_rules.gd", "INVITE_SECONDS"), ("shared/gameplay/party_rules.gd", "INVITE_RANGE"),
    ("shared/gameplay/drone_rules.gd", "MAX_PER_OWNER"), ("shared/gameplay/drone_rules.gd", "MIN_LAUNCH_SECONDS"),
    ("shared/gameplay/drone_rules.gd", "ASSAULT_HARD_DAMAGE_CAP"), ("shared/gameplay/drone_rules.gd", "ASSAULT_TIER_FACTOR"),
    ("shared/gameplay/drone_rules.gd", "KAMIKAZE_HARD_DAMAGE_CAP"), ("shared/gameplay/drone_rules.gd", "KAMIKAZE_TIER_FACTOR"),
    ("shared/gameplay/drone_rules.gd", "BLAST_EDGE_FACTOR"), ("shared/gameplay/drone_rules.gd", "TARGET_MEMORY"),
    ("shared/gameplay/execution_rules.gd", "EXECUTE_HEALTH_RATIO"),
    # Energia (2026-11-03): pozos por nivel, alimentacion de repuestos, goteo natural, carga rapida, eficiencia.
    ("shared/gameplay/energy_rules.gd", "OPERATOR_CORE"), ("shared/gameplay/energy_rules.gd", "LEVEL_GROWTH"), ("shared/gameplay/energy_rules.gd", "FEED_FRACTION"),
    ("shared/gameplay/energy_rules.gd", "TRICKLE_FRACTION"), ("shared/gameplay/energy_rules.gd", "HIT_DRAIN"),
    ("shared/gameplay/energy_rules.gd", "QUICK_CHARGE_FRACTION"), ("shared/gameplay/energy_rules.gd", "QUICK_CHARGE_EXHAUST"),
    ("shared/gameplay/energy_rules.gd", "MAX_EFFICIENCY"), ("shared/gameplay/energy_rules.gd", "EFFICIENCY_FULL_SKILL"),
    ("shared/gameplay/vehicle_rules.gd", "MAX_OWNED"),
    ("shared/gameplay/excavation_rules.gd", "CALL_OUT_AHEAD"), ("shared/gameplay/excavation_rules.gd", "SITE_SPACING"),
    ("shared/gameplay/excavation_rules.gd", "DROP_SECONDS"), ("shared/gameplay/excavation_rules.gd", "TRANSIT_SECONDS"),
    ("shared/gameplay/excavation_rules.gd", "MAX_ROSTER"), ("shared/gameplay/excavation_rules.gd", "ENERGY_MAX"),
    ("shared/gameplay/excavation_rules.gd", "FUEL_MAX"), ("shared/gameplay/excavation_rules.gd", "START_ENERGY"),
    ("shared/gameplay/excavation_rules.gd", "START_FUEL"), ("shared/gameplay/excavation_rules.gd", "ENERGY_PER_DEPTH"),
    ("shared/gameplay/excavation_rules.gd", "FUEL_PER_DEPTH"), ("shared/gameplay/excavation_rules.gd", "MAX_FLOORS"),
]


# Creatures the game repo already defines for content that is not released yet (file names in data/entities/npcs). The
# sync leaves them out so no wiki page, bestiary row or faction list shows them. Empty since the Underworks Stage 1 shipped.
UNRELEASED_NPCS = set()
SYNC_COMMIT = None


SYNC_STAMP = os.path.join(ROOT, "data", "sync.json")


def synced_sources():
    """(game path, site path) of every file the sync copies, for the stamp and the drift check."""
    pairs = []
    for sub in SYNC_ENTITIES:
        base = os.path.join(GAME_REPO, "data", "entities", sub)
        for f in glob.glob(os.path.join(base, "**", "*"), recursive=True):
            if os.path.isfile(f):
                rel = os.path.relpath(f, base)
                if sub == "npcs" and rel in UNRELEASED_NPCS:
                    continue
                pairs.append((os.path.relpath(f, GAME_REPO), os.path.join("data", sub, rel)))
    for a, b in SYNC_FILES.items():
        pairs.append((a, os.path.join("data", b)))
    for a, b in SYNC_DIRS.items():
        base = os.path.join(GAME_REPO, a)
        for f in glob.glob(os.path.join(base, "**", "*"), recursive=True):
            if os.path.isfile(f) and not f.endswith((".pyc", ".import")) and "__pycache__" not in f:
                rel = os.path.relpath(f, base)
                pairs.append((os.path.relpath(f, GAME_REPO), os.path.join("data", b, rel)))
    return sorted(pairs)


def blob_hash(path):
    """Git's blob id of a file (sha1 of "blob <size>\\0" + bytes), to compare a synced copy with the game's commit."""
    import hashlib
    try:
        data = open(path, "rb").read()
    except OSError:
        return None
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check_drift():
    """Warn when the game's data changed since the last sync (2026-12-30, the drops report). Compares the synced copies
    with the files of the game repo's HEAD commit (git blob ids, so other people's uncommitted edits do not count).
    Never fails the build: the site is synced from a release commit on purpose and may trail HEAD."""
    import subprocess
    try:
        out = subprocess.run(["git", "-C", GAME_REPO, "ls-tree", "-r", "HEAD"], check=True, capture_output=True,
                             text=True).stdout
        head = subprocess.run(["git", "-C", GAME_REPO, "rev-parse", "--short", "HEAD"], check=True, capture_output=True,
                              text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return
    blobs = {}
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        blobs[path] = meta.split()[2]
    try:
        stamp = json.load(open(SYNC_STAMP))
    except (OSError, ValueError):
        stamp = {}
    changed, added = [], []
    for game_path, site_path in synced_sources():
        if game_path not in blobs:
            continue
        ours = blob_hash(os.path.join(ROOT, site_path))
        if ours is None:
            added.append(game_path)
        elif ours != blobs[game_path]:
            changed.append(game_path)
    if changed or added:
        print(f"WARNING: game data changed since the last sync (synced from {stamp.get('commit', 'an unknown commit')}"
              f" on {stamp.get('date', '?')}; game HEAD is {head}): {len(changed)} changed, {len(added)} new file(s).")
        for p in (changed + added)[:12]:
            print("  -", p)
        if len(changed) + len(added) > 12:
            print(f"  … and {len(changed) + len(added) - 12} more.")
        print("  If that commit is released: python3 build.py --sync --commit <id>")


def export_commit(commit):
    """Copies one game commit into a scratch folder with git archive (the game repo and its working tree are untouched)."""
    import subprocess
    import tempfile
    out = tempfile.mkdtemp(prefix="dk_sync_")
    arch = subprocess.run(["git", "-C", GAME_REPO, "archive", commit], check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", out], input=arch, check=True)
    full = subprocess.run(["git", "-C", GAME_REPO, "rev-parse", "--short", commit], check=True, capture_output=True,
                          text=True).stdout.strip()
    return out, full


def sync():
    src = os.path.join(GAME_REPO, "data", "entities")
    for sub in SYNC_ENTITIES:
        dst = os.path.join(ROOT, "data", sub)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(os.path.join(src, sub), dst)
    for name in UNRELEASED_NPCS:
        path = os.path.join(ROOT, "data", "npcs", name)
        if os.path.exists(path):
            os.remove(path)
    for a, b in SYNC_FILES.items():
        dst = os.path.join(ROOT, "data", b)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(os.path.join(GAME_REPO, a), dst)
    for a, b in SYNC_DIRS.items():
        dst = os.path.join(ROOT, "data", b)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(os.path.join(GAME_REPO, a), dst, ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.import"))
    consts = {}
    for path, name in SYNC_CONSTANTS:
        text = open(os.path.join(GAME_REPO, path)).read()
        m = re.search(r"^const " + name + r"\s*:?=\s*(.+)$", text, re.M)
        if m:
            raw = m.group(1).strip()
            consts[name] = json.loads(raw) if raw[:1] in ('"', "{", "[") else (float(raw) if "." in raw else int(raw))
    # Municion del cajon de equipo: la cantidad la fija _seed_crate (server_world.gd).
    sw = open(os.path.join(GAME_REPO, "server/server_world.gd")).read()
    m = re.search(r'"\$starting_ammo":\s*\n.*?\n\s*quantity = (\d+)', sw)
    if m:
        consts["STARTER_AMMUNITION_CRATE_QUANTITY"] = int(m.group(1))
    with open(os.path.join(ROOT, "data", "rules", "constants.json"), "w") as fh:
        json.dump(consts, fh, indent=1, sort_keys=True)
    icons = os.path.join(GAME_REPO, "docs", "items", "icons")
    for f in glob.glob(os.path.join(icons, "*.png")):
        shutil.copy(f, os.path.join(ROOT, "assets", "img", "icons"))
    import datetime
    stamp = {"commit": SYNC_COMMIT or "working tree", "date": datetime.date.today().isoformat()}
    with open(SYNC_STAMP, "w") as fh:
        json.dump(stamp, fh, indent=1)
        fh.write("\n")
    print("synced from", GAME_REPO, f"({stamp['commit']})")


def prepare_es(sw):
    """Spanish pass of the main pages: the game's overlay names and descriptions in the shared data (src/overlay.py)."""
    for it in ITEMS.values():
        sw.field(it, "display_name")
        sw.field(it, "description")
    for m in NPCS:
        for k in ("display_name", "species"):
            sw.field(m, k)
        for ab in m.get("abilities", []):
            sw.field(ab, "name")
    for m in MATS:
        sw.field(m, "display_name")
        sw.field(m, "description")
    for f in FACTIONS:
        sw.field(f, "name")


def manifest(lang):
    """Manifiesto de app web por idioma (2026-12-26): "Agregar a inicio" abre el sitio a pantalla completa con el icono de DEEPKIN."""
    en = lang == "en"
    icons = [{"src": f"../assets/img/app/icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png", "purpose": "any"} for s in (192, 512)]
    icons.append({"src": "../assets/img/app/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"})
    return json.dumps({
        "name": "DEEPKIN — Field Archive" if en else "DEEPKIN — Archivo de campo",
        "short_name": "DEEPKIN",
        "description": "Items, creatures, the world map and what's new in DEEPKIN." if en
        else "Objetos, criaturas, el mapa del mundo y las novedades de DEEPKIN.",
        "lang": lang, "id": f"./?lang={lang}", "start_url": "./index.html", "scope": "./", "display": "standalone",
        "orientation": "any", "background_color": "#0b0d0c", "theme_color": "#0b0d0c", "icons": icons,
        "shortcuts": [{"name": lab[lang], "url": href} for k, href, _i, lab in TABS if k != "index"],
    }, ensure_ascii=False, indent=1) + "\n"


def main():
    global GAME_REPO, SYNC_COMMIT
    if "--sync" in sys.argv:
        if "--game" in sys.argv:
            # A copy of the game already extracted (git archive <commit> | tar -x); --commit only names it in the stamp.
            game = GAME_REPO
            GAME_REPO = os.path.abspath(sys.argv[sys.argv.index("--game") + 1])
            if "--commit" in sys.argv:
                SYNC_COMMIT = sys.argv[sys.argv.index("--commit") + 1]
            try:
                sync()
            finally:
                GAME_REPO = game
        elif "--commit" in sys.argv:
            game = GAME_REPO
            GAME_REPO, SYNC_COMMIT = export_commit(sys.argv[sys.argv.index("--commit") + 1])
            try:
                sync()
            finally:
                shutil.rmtree(GAME_REPO, ignore_errors=True)
                GAME_REPO = game
        else:
            sync()
        global ITEMS, NPCS, MATS, FACTIONS, WEAPONS
        ITEMS, NPCS, MATS, FACTIONS = load()
        WEAPONS = [i for i in ITEMS.values() if i.get("equipment_slot") == "primary_weapon"]
        import importlib
        importlib.reload(OV)  # the overlays and the place list were read at import, before the sync copied the new ones
        importlib.reload(PL)
    ATLAS_SIZES.update(AT.write_all())
    builders = {"index": page_index, "story": page_story, "operators": page_operators, "items": page_items,
                "resources": page_resources, "bestiary": page_bestiary, "world": page_world, "manual": page_manual, "news": page_news,
                "quests": page_quests, "guide": page_guide}
    for lang in LANGS:
        os.makedirs(os.path.join(ROOT, lang), exist_ok=True)
        for slug, fn in builders.items():
            if lang == "es" and slug in ("quests", "guide"):
                WK, _MX = _wk()
                with OV.spanish(WK.prepare_es):  # quest titles, people and places: the wiki's Spanish pass
                    html_ = fn(lang)
            elif lang == "es":
                with OV.spanish(prepare_es):  # the game's Spanish names and descriptions (2026-12-30)
                    html_ = fn(lang)
            else:
                html_ = fn(lang)
            if lang == "es":
                html_ = PL.prose(html_)  # place names stay English, with the Spanish article (2026-12-30)
            with open(os.path.join(ROOT, lang, slug + ".html"), "w") as fh:
                fh.write(html_)
        for old in OLD_PAGES:
            with open(os.path.join(ROOT, lang, old + ".html"), "w") as fh:
                fh.write(redirect_page(lang, old))
        with open(os.path.join(ROOT, lang, "manifest.webmanifest"), "w") as fh:
            fh.write(manifest(lang))
        # Wiki: la vieja pagina de mecanicas "Clases" (2026-10-11) salta a "Operadores" (0.10.0).
        os.makedirs(os.path.join(ROOT, lang, "wiki"), exist_ok=True)
        with open(os.path.join(ROOT, lang, "wiki", "classes.html"), "w") as fh:
            fh.write(redirect_page(lang, "wiki/classes", up="../", target="operators", default="chips",
                                   mapping={"classes": "chips", "choose": "chips", "starters": "chips"}))
    with open(os.path.join(ROOT, "index.html"), "w") as fh:
        fh.write(root_index())
    import wiki as WK
    wiki_pages = WK.build(page)
    print(f"wiki: {wiki_pages} pages per language")
    if WK.GAPS:
        print(f"data gaps ({len(WK.GAPS)}):")
        for g in WK.GAPS:
            print("  -", g)
    check_drift()
    import writing
    writing.report()
    PL.check()
    print(f"built {len(builders) * len(LANGS)} pages · {len(WEAPONS)} weapons · {len(ITEMS)} items · {len(NPCS)} creatures")


if __name__ == "__main__":
    main()
