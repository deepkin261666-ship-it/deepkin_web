# The growth guide (guide.html, 0.17.0): a short branching path for players, from "you just arrived at the Outpost"
# to Ironhaven's gate. Each step says where to hunt, which quests to take, what gear to aim for and one tip, then offers
# the next forks (style, company, money or exploring, then the level forks). The reader's path is kept in this browser
# (localStorage "dk-guide"; assets/js/guide.js). Without JS every step is on the page, in order, with anchor links.
#
# Built from the game data so it stays right: places, people, quests and gear are game IDs resolved at build time
# (names in the reader's language, links to the map and the wiki); the good-XP / good-money tags come from the Hunting
# places model (src/hunt_econ.py); danger notes from each place's hunting tiers and level doors; the gear from the
# weapons and armour of the right tier that can be had (a trader, a drop or a quest). Only the short guidance is
# hand-written. The build reports any ID that is missing from the data.
import re

import answers as AN
import hunting as HU
import quests_page as QP
import wiki as WK
import worldmap as WM
from i18n import L

STYLES = {
    "melee": {"families": ("skill.edge", "skill.blunt", "skill.blades"), "label": L("Melee", "Cuerpo a cuerpo"),
              "hint": L("Blades, hammers and knives. Tough, cheap to run, no ammo.",
                        "Hojas, martillos y cuchillos. Aguantás mucho, cuesta poco y no gasta balas.")},
    "firearms": {"families": ("skill.firearms", "skill.precision"), "label": L("Firearms", "Armas de fuego"),
                 "hint": L("Rifles and revolvers. Hit from range, but every shot costs.",
                           "Rifles y revólveres. Pegás de lejos, pero cada tiro cuesta.")},
    "tech": {"families": ("skill.tech", "skill.spores", "skill.vitalism"), "label": L("Tech", "Tecnología"),
             "hint": L("Energy, spores and drones. Runs on your battery, not on bullets.",
                       "Energía, esporas y drones. Funciona con tu batería, no con balas.")},
}

T = {
    "title": L("Guide", "Guía"),
    "kicker": L("How to grow", "Cómo crecer"),
    "head": L("Your path below", "Tu camino hacia abajo"),
    "lead": L("A short guide for new operators. Pick a way at each fork; this browser remembers your path.",
              "Una guía corta para operadores nuevos. Elegí un camino en cada cruce; este navegador recuerda tu recorrido."),
    "where": L("Where", "Dónde"), "quests": L("Quests", "Misiones"), "gear": L("Aim for", "Buscá"), "tip": L("Tip", "Consejo"),
    "next": L("Choose your next step", "Elegí tu próximo paso"), "back": L("Back", "Volver"),
    "restart": L("Start over", "Empezar de nuevo"), "path": L("Your path", "Tu camino"),
    "lv": L("Level {a}–{b}", "Nivel {a}–{b}"), "lv1": L("Level {a}+", "Nivel {a}+"),
    "xp": L("good XP", "buena XP"), "money": L("good money", "buena plata"),
    "danger": L("dangerous at your level: go with friends", "peligroso a tu nivel: andá con amigos"),
    "door": L("level door {n}+", "puerta de nivel {n}+"),
    "tough": L("tough at your level", "difícil a tu nivel"),
    "map": L("map", "mapa"), "style": L("Your style", "Tu estilo"),
    "other": L("Or the other way:", "O por el otro lado:"),
    "end": L("The end of the guide, not of the game. Below Ironhaven there is more.",
             "El final de la guía, no del juego. Debajo de Ironhaven hay más."),
    "nojs": L("Every step is below, in order. Follow the links to jump between forks.",
              "Todos los pasos están abajo, en orden. Seguí los enlaces para saltar entre cruces."),
    "hardcore": L("The world is open and hard. Nothing is locked by the guide: go where you dare.",
                  "El mundo es abierto y duro. La guía no te cierra nada: andá adonde te animes."),
    "quests_all": L("All quests", "Todas las misiones"), "hunting": L("Hunting places", "Lugares de caza"),
}

# The path. "lv": the level band the step is for. "where": places (zones or sub-floors), "quests": quest ids, "people":
# people worth meeting there. "gear": computed per style unless "kit" names items. "tip": one short tip;
# "solo" / "friends": a line for the company the reader picked. "next": (choice id, label, next step, {var: value}).
# Text may name a game ID in braces ({npc.x}, {zone.y}); the build turns it into a link with the name in that language.
STEPS = [
    {"id": "arrive", "lv": (1, 2),
     "name": L("You just arrived at the Outpost", "Acabás de llegar al Outpost"),
     "say": L("Everyone starts here, with a crate of gear and a lift down.",
              "Todos empiezan acá, con un cajón de equipo y un elevador para bajar."),
     "where": ["zone.outpost", "zone.threshold", "zone.shallows"], "quests": ["quest.newcomer_kit"],
     "people": ["npc.miner_guide"],
     "kit": ["item.weapon.aether_spark_revolver", "item.weapon.foundry_scrapblade"],
     "tip": L("Open the gear crate first. Then follow {npc.miner_guide}: his quest teaches the basics.",
              "Abrí primero el cajón de equipo. Después seguí a {npc.miner_guide}: su misión te enseña lo básico."),
     "ask": L("How do you like to fight?", "¿Cómo te gusta pelear?"),
     "next": [("melee", STYLES["melee"]["label"], "first", {"style": "melee"}),
              ("firearms", STYLES["firearms"]["label"], "first", {"style": "firearms"}),
              ("tech", STYLES["tech"]["label"], "first", {"style": "tech"})]},
    {"id": "first", "lv": (2, 5),
     "name": L("First hunts", "Primeras cacerías"),
     "say": L("The Shallows and the Scarp are close and forgiving. Learn your weapon here.",
              "The Shallows y el Scarp quedan cerca y perdonan. Aprendé a usar tu arma acá."),
     "where": ["zone.shallows", "zone.surface_scarp", "zone.castoff_hideout_f1"],
     "quests": ["quest.signal_check", "quest.the_den", "quest.bounty_camp_sweep"],
     "people": ["npc.outpost_gate_guard"],
     "tip": L("Kills train the skill of the weapon you use. Stick to one weapon for a while.",
              "Las muertes entrenan la habilidad del arma que usás. Quedate con un arma un tiempo."),
     "ask": L("Will you play alone or with friends?", "¿Vas a jugar solo o con amigos?"),
     "next": [("solo", L("Solo", "Solo"), "road", {"company": "solo"}),
              ("friends", L("With friends", "Con amigos"), "road", {"company": "friends"})]},
    {"id": "road", "lv": (4, 8),
     "name": L("The road to Dustline", "El camino a Dustline"),
     "say": L("Frontier Road leads east to Dustline, the trading city. Sell, buy and find work there.",
              "Frontier Road lleva al este, a Dustline, la ciudad del comercio. Ahí vendés, comprás y conseguís trabajo."),
     "where": ["zone.surface_saltpan", "zone.frontier_road_east", "zone.dustline", "zone.castoff_hideout_f2"],
     "quests": ["quest.relay_envoy", "quest.vdi_expedition", "quest.the_den"],
     "people": ["npc.dustline_weapons_merchant", "npc.dustline_board_keeper"],
     "tip": L("Until level 8 a death costs less: cover is free. Take risks now.",
              "Hasta el nivel 8 morir cuesta menos: la cobertura es gratis. Arriesgate ahora."),
     "solo": L("Alone, pull one enemy at a time. Raiders come in groups on the road.",
               "Solo, atraé de a un enemigo. En el camino los saqueadores andan en grupo."),
     "friends": L("In a party, everyone near a kill shares its XP. Stay within 30 m.",
                  "En grupo, todos los que están cerca de una muerte comparten la XP. Quedate a 30 m."),
     "ask": L("What do you want most right now?", "¿Qué querés más ahora?"),
     "next": [("money", L("Money", "Plata"), "money", {"focus": "money"}),
              ("explore", L("Exploring", "Explorar"), "explore", {"focus": "explore"})]},
    {"id": "money", "lv": (5, 8),
     "name": L("Money first", "Primero la plata"),
     "say": L("The Castoff Hideout and the contract board pay well. Sell everything in Dustline.",
              "El Castoff Hideout y el tablero de contratos pagan bien. Vendé todo en Dustline."),
     "where": ["zone.castoff_hideout_f1", "zone.castoff_hideout_f2", "zone.floodlands_cellar"],
     "quests": ["quest.bounty_camp_sweep", "quest.the_den", "quest.bounty_warrens_drain"],
     "people": ["npc.dustline_board_keeper"],
     "tip": L("Bounties come back every 20 hours. Take them each day you play.",
              "Las recompensas vuelven cada 20 horas. Tomalas cada día que juegues."),
     "ask": L("Level 8: where next?", "Nivel 8: ¿adónde ahora?"),
     "next": [("saltpit", L("The Salt Pit", "The Salt Pit"), "saltpit", {}),
              ("warrens", L("The Warrens", "The Warrens"), "warrens", {})]},
    {"id": "explore", "lv": (5, 8),
     "name": L("See the world", "Conocé el mundo"),
     "say": L("Walk the surface and learn the roads. Radio and geology skills never drop on death.",
              "Recorré la superficie y aprendé los caminos. Las habilidades de radio y geología no se pierden al morir."),
     "where": ["zone.surface_scarp", "zone.the_sump", "zone.salt_pit", "zone.westgate_canyons"],
     "quests": ["quest.geology_first_cut", "quest.relay_envoy", "quest.news_costs_extra"],
     "people": ["npc.dustline_alchemist", "npc.dustline_relay_envoy"],
     "tip": L("Do {quest.geology_first_cut} now. Verdant Reach asks for it later.",
              "Hacé {quest.geology_first_cut} ahora. Verdant Reach te lo pide más adelante."),
     "ask": L("Level 8: where next?", "Nivel 8: ¿adónde ahora?"),
     "next": [("saltpit", L("The Salt Pit", "The Salt Pit"), "saltpit", {}),
              ("warrens", L("The Warrens", "The Warrens"), "warrens", {})]},
    {"id": "saltpit", "lv": (8, 14),
     "name": L("The Salt Pit", "The Salt Pit"),
     "say": L("An open pit south of the road, full of Castoff crews and old robots.",
              "Un pozo a cielo abierto al sur del camino, lleno de bandas Castoff y robots viejos."),
     "where": ["zone.salt_pit", "zone.salt_coast", "zone.c3_site"],
     "quests": ["quest.bounty_saltbacks", "quest.contract_brine", "quest.contract_warlord"],
     "people": ["npc.dustline_board_keeper"],
     "tip": L("From level 8 buy cover from {npc.dustline_vantage_clerk} before you hunt. It lowers what a death takes.",
              "Desde el nivel 8 comprá cobertura a {npc.dustline_vantage_clerk} antes de cazar. Baja lo que te quita una muerte."),
     "ask": L("Level 15: where next?", "Nivel 15: ¿adónde ahora?"),
     "next": [("verdant", L("CLEAN WATER", "AGUA LIMPIA"), "verdant", {}), ("sump", L("The Sump", "The Sump"), "sump", {})]},
    {"id": "warrens", "lv": (8, 14),
     "name": L("The Warrens and the Pump Works", "The Warrens y The Pump Works"),
     "say": L("Under Dustline lies an undercity market. North, the Sump hides the Pump Works.",
              "Debajo de Dustline hay un mercado subterráneo. Al norte, el Sump esconde The Pump Works."),
     "where": ["zone.dustline_warrens", "zone.robot_hideout_f1", "zone.robot_hideout_f2", "zone.castoff_hideout_f3"],
     "quests": ["quest.bounty_warrens_drain", "quest.contract_switchyard", "quest.bounty_copper_thieves"],
     "people": ["npc.warrens_broker", "npc.warrens_ash_saint"],
     "tip": L("The Ash Saint's shrine in the Warrens sells a cheap blessing. It counts as cover.",
              "El santuario del Ash Saint en The Warrens vende una bendición barata. Cuenta como cobertura."),
     "ask": L("Level 15: where next?", "Nivel 15: ¿adónde ahora?"),
     "next": [("verdant", L("CLEAN WATER", "AGUA LIMPIA"), "verdant", {}), ("sump", L("The Sump", "The Sump"), "sump", {})]},
    {"id": "verdant", "lv": (15, 20),
     "name": L("Verdant Reach: CLEAN WATER", "Verdant Reach: AGUA LIMPIA"),
     "say": L("Vesko in Dustline sends you to the scientists behind the Iris. Their city needs clean water.",
              "Vesko, en Dustline, te manda con los científicos detrás del Iris. Su ciudad necesita agua limpia."),
     "where": ["zone.the_sump", "zone.verdant_spillway_locks", "zone.verdant_canopy_terraces"],
     "quests": ["quest.verdant_clean_water"],
     "people": ["npc.dustline_alchemist"],
     "tip": L("For the Faculty's sample, three Bog Pearls are safer than the Fungal Golem.",
              "Para la muestra de la Facultad, tres Bog Pearls son más seguras que el Fungal Golem."),
     "friends": L("With friends, the Golem in the Fungal Depths is a great hunt.",
                  "Con amigos, el Golem de las Fungal Depths es una gran cacería."),
     "ask": L("Level 20: where next?", "Nivel 20: ¿adónde ahora?"),
     "next": [("pump9", L("Pump Station 9", "Pump Station 9"), "pump9", {}), ("c3", L("The C-3 site", "El sitio C-3"), "c3", {})]},
    {"id": "sump", "lv": (15, 20),
     "name": L("The Sump and the Old Tunnels", "The Sump y The Old Tunnels"),
     "say": L("The Pump Works go deeper, to the Chopper. West, the Old Tunnels still run on a timetable.",
              "The Pump Works bajan más, hasta el Chopper. Al oeste, The Old Tunnels todavía siguen un horario."),
     "where": ["zone.robot_hideout_f3", "zone.robot_hideout_f4", "zone.floodlands", "zone.old_metro"],
     "quests": ["quest.contract_switchyard", "quest.old_tunnels_last_timetable", "quest.bounty_flats_patrol"],
     "people": ["npc.old_tunnels_signalwoman"],
     "tip": L("The Switchyard's grid drops every 30 s. Fight the Chopper when the turrets go dark.",
              "La red del Switchyard se corta cada 30 s. Peleá con el Chopper cuando se apagan las torretas."),
     "ask": L("Level 20: where next?", "Nivel 20: ¿adónde ahora?"),
     "next": [("pump9", L("Pump Station 9", "Pump Station 9"), "pump9", {}), ("c3", L("The C-3 site", "El sitio C-3"), "c3", {})]},
    {"id": "pump9", "lv": (20, 25),
     "name": L("Pump Station 9", "Pump Station 9"),
     "say": L("The only lit, safe room deep in the haul tunnels. Traders, a medic and hard work around it.",
              "El único cuarto iluminado y seguro en los túneles de acarreo. Alrededor hay comerciantes, una médica y trabajo duro."),
     "where": ["zone.haul_level_140", "zone.salt_pit_old_workings", "zone.salt_pit_haul_east"],
     "quests": ["quest.acid_burns", "quest.read_the_rock", "quest.its_listening", "quest.bounty_hollow_count"],
     "people": ["npc.underworks_fuse", "npc.underworks_doc_amari"],
     "tip": L("{npc.underworks_fuse} sells the Survey armour and pack. Save up for the pack first.",
              "{npc.underworks_fuse} vende la armadura y la mochila Survey. Juntá primero para la mochila."),
     "ask": L("Level 25: the last fork.", "Nivel 25: el último cruce."),
     "next": [("gate", L("Ironhaven's gate", "La puerta de Ironhaven"), "gate", {})]},
    {"id": "c3", "lv": (20, 25),
     "name": L("The C-3 site", "El sitio C-3"),
     "say": L("VDI's open pit still runs its machines. The Bore Cage drops into their workings.",
              "El pozo abierto de VDI todavía hace andar sus máquinas. La Bore Cage baja a sus galerías."),
     "where": ["zone.c3_site", "zone.c3_bore_station", "zone.c3_bore_foot"],
     "quests": ["quest.unit14_last_order", "quest.acid_burns"],
     "people": ["npc.underworks_vdi_android"],
     "tip": L("Sapper Pods blow up on contact. Shoot them first, or back away.",
              "Los Sapper Pods explotan al tocarte. Tirales primero, o alejate."),
     "ask": L("Level 25: the last fork.", "Nivel 25: el último cruce."),
     "next": [("gate", L("Ironhaven's gate", "La puerta de Ironhaven"), "gate", {})]},
    {"id": "gate", "lv": (25, 30),
     "name": L("Ironhaven's gate", "La puerta de Ironhaven"),
     "say": L("A city of furnaces behind a sealed door in the Westgate Canyons. It opens for a warrant.",
              "Una ciudad de hornos detrás de una puerta sellada en los Westgate Canyons. Se abre con una orden."),
     "where": ["zone.old_metro", "zone.westgate_canyons", "zone.ironhaven_gate_terraces", "zone.fungal_depths_f2"],
     "quests": ["quest.old_tunnels_last_timetable", "quest.ironhaven_warrant", "quest.contract_rot_beneath"],
     "people": ["npc.westgate_waystation_drover"],
     "tip": L("The warrant starts with the Old Tunnels' timetable. Finish that one first.",
              "La orden empieza con el horario de The Old Tunnels. Terminá esa primero."),
     "end": True, "next": []},
]


def tt(k, lang, **kw):
    s = T[k][lang]
    return s.format(**kw) if kw else s


MISSING = []


def _zone_url(zid):
    base = WK.SUB_FLOORS.get(zid, zid)
    return f"world.html?zone={base}#map"


def _fix(html_):
    """Links written for wiki/ pages -> links from the language folder (this page is not in wiki/)."""
    return re.sub(r'href="(?!https?:|#|\.\./|/)([^"]+)"', r'href="wiki/\1"', html_).replace('href="../', 'href="')


def _links(text, lang):
    def rep(m):
        cid = m.group(1)
        if cid not in WK.REG and cid not in WK.SUB_FLOORS:
            MISSING.append(cid)
            return WK.e(cid)
        return WK.lk(cid, lang, here="")
    return re.sub(r"\{((?:npc|zone|quest|item|mob)\.[a-z0-9_.]+)\}", rep, WK.e(text).replace("&#x27;", "'"))


def _verdict(zid):
    _res, ver = HU.results()
    subs = [zid] + [s for s, z in WK.SUB_FLOORS.items() if z == zid]
    vs = {ver.get(s) for s in subs}
    return ("xp" if vs & {"exp", "both"} else None, "money" if vs & {"money", "both"} else None)


def _zone_tier(zid):
    """The tier most of the place's kills belong to (the Hunting places model), else the zone's lowest hunting tier."""
    res, _ver = HU.results()
    tiers = [r["main_tier"] for s, r in res.items() if s == zid or WK.SUB_FLOORS.get(s) == zid]
    if tiers:
        return min(tiers)
    z = WK.ZONES.get(WK.SUB_FLOORS.get(zid, zid)) or {}
    return ((z.get("hunting") or {}).get("tiers") or [0, 0])[0]


def place_chip(zid, st, lang):
    if zid not in WK.REG and zid not in WK.SUB_FLOORS:
        MISSING.append(zid)
        return ""
    lo, hi = st["lv"]
    tags = []
    xp, money = _verdict(zid)
    if xp:
        tags.append(f'<span class="gd-tag gd-xp">{WK.e(tt("xp", lang))}</span>')
    if money:
        tags.append(f'<span class="gd-tag gd-money">{WK.e(tt("money", lang))}</span>')
    door = WM.level_doors().get(WK.SUB_FLOORS.get(zid, zid))
    if door and door > lo:
        tags.append(f'<span class="gd-tag gd-door">{WK.e(tt("door", lang, n=door))}</span>')
    th = _zone_tier(zid)
    if th and 1 + 7 * (th - 1) > hi:
        tags.append(f'<span class="gd-tag gd-danger">⚠ {WK.e(tt("danger", lang))}</span>')
    return (f'<li>{WK.lk(zid, lang, here="")} <a class="gd-map" href="{_zone_url(zid)}">📍 {WK.e(tt("map", lang))}</a>'
            f'{" " + "".join(tags) if tags else ""}</li>')


def quest_chip(qid, st, lang):
    q = next((x for x in WK.QUESTS if x["id"] == qid), None)
    if not q:
        MISSING.append(qid)
        return ""
    fit = QP.fit_level(q)
    # A quest a level or two above the band is the band's goal, not a danger; far above it, say so.
    tough = f' <span class="gd-tag gd-danger">⚠ {WK.e(tt("tough", lang))}</span>' if fit > st["lv"][1] + 2 else ""
    return f'<li>{WK.lk(qid, lang, here="")}{tough}</li>'


def _tier_for(level):
    import combat_math as CM
    return max(i + 1 for i, lv in enumerate(CM.TIER_LEVEL) if lv <= level)


def _has_source(it, lang):
    return AN.item_get(it, lang)


def gear_for(style, level, lang):
    """The two best weapons of the style that this level can use and that can be had, plus one chest piece."""
    tier = _tier_for(level)
    fams = STYLES[style]["families"]
    pool = [it for it in WK.ITEMS.values() if it.get("weapon_family") in fams and it.get("equipment_slot") == "primary_weapon"
            and not it.get("planned") and it.get("gear_tier") == tier and WK.required(it)[0] <= max(level, 1)]
    pool = [it for it in pool if _has_source(it, lang)]
    pool.sort(key=lambda it: (0 if "sells" in " ".join(AN.item_get(it, "en")) else 1, it["display_name"]))
    picks = pool[:2]
    if style == "tech":
        drones = [it for it in WK.ITEMS.values() if WK.item_cat(it["id"]) == "drone" and not it.get("planned")
                  and (it.get("gear_tier") or 1) <= tier and _has_source(it, lang)]
        drones.sort(key=lambda it: -(it.get("gear_tier") or 1))
        picks += drones[:1]
    chest = [it for it in WK.ITEMS.values() if it.get("equipment_slot") == "chest" and it.get("gear_tier") == tier
             and not it.get("planned") and _has_source(it, lang)]
    chest.sort(key=lambda it: it["display_name"])
    picks += chest[:1]
    return picks


def gear_li(it, lang):
    src = AN.item_get(it, lang)
    where = f'<small>{_fix(src[0])}</small>' if src else ""
    return f'<li>{WK.img(it["id"], "ticon", 40).replace("../../", "../")}<span>{WK.lk(it["id"], lang, here="")}{where}</span></li>'


def step_html(st, lang, by_id):
    lo, hi = st["lv"]
    lvl = tt("lv", lang, a=lo, b=hi)
    places = "".join(place_chip(z, st, lang) for z in st["where"])
    quests = "".join(quest_chip(q, st, lang) for q in st["quests"])
    if st.get("kit"):
        gear = "".join(gear_li(WK.ITEMS[i], lang) for i in st["kit"] if i in WK.ITEMS)
        gear_html = f'<ul class="gd-gear">{gear}</ul>'
    else:
        gear_html = ""
        for sk, sv in STYLES.items():
            lis = "".join(gear_li(it, lang) for it in gear_for(sk, lo, lang))
            gear_html += (f'<div class="gd-style" data-style="{sk}"><p class="gd-sname">{WK.e(sv["label"][lang])}</p>'
                          f'<ul class="gd-gear">{lis}</ul></div>')
    tip = f'<p class="gd-tip"><b>{WK.e(tt("tip", lang))}</b> {_links(st["tip"][lang], lang)}</p>'
    for comp in ("solo", "friends"):
        if st.get(comp):
            tip += f'<p class="gd-tip gd-comp" data-company="{comp}">{_links(st[comp][lang], lang)}</p>'
    nxt = ""
    if st["next"]:
        btns = "".join(
            f'<a class="gd-choice" href="#g-{to}" data-go="{to}" data-set="{WK.e(",".join(k + "=" + v for k, v in sets.items()))}">'
            f'<span>{WK.e(label[lang])}</span>'
            + (f'<small>{WK.e(STYLES[sets["style"]]["hint"][lang])}</small>' if "style" in sets else
               f'<small>{WK.e(tt("lv", lang, a=by_id[to]["lv"][0], b=by_id[to]["lv"][1]))}</small>')
            + '</a>' for _cid, label, to, sets in st["next"])
        nxt = (f'<div class="gd-next"><p class="gd-ask">{WK.e(st["ask"][lang])}</p>'
               f'<p class="gd-nlab">{WK.e(tt("next", lang))}</p><div class="gd-choices">{btns}</div></div>')
    else:
        nxt = (f'<div class="gd-next gd-end"><p>{WK.e(tt("end", lang))}</p>'
               f'<p class="gd-links"><a href="quests.html">{WK.e(tt("quests_all", lang))}</a> · '
               f'<a href="wiki/hunting-places.html">{WK.e(tt("hunting", lang))}</a></p></div>')
    return (f'<section class="gd-step" id="g-{st["id"]}" data-step="{st["id"]}">'
            f'<header><p class="gd-lv">{WK.e(lvl)}</p><h2>{WK.e(st["name"][lang])}</h2><p class="gd-say">{WK.e(st["say"][lang])}</p></header>'
            f'<div class="gd-grid"><div><h3>{WK.e(tt("where", lang))}</h3><ul class="gd-list">{places}</ul></div>'
            f'<div><h3>{WK.e(tt("quests", lang))}</h3><ul class="gd-list">{quests}</ul></div>'
            f'<div class="gd-gearbox"><h3>{WK.e(tt("gear", lang))}</h3>{gear_html}</div></div>'
            f'{tip}{nxt}</section>')


def page(lang, page_fn, header):
    WK.CUR_LANG[0] = lang
    WK.use_aliases(lang)
    del MISSING[:]
    by_id = {s["id"]: s for s in STEPS}
    for s in STEPS:
        for _c, _l, to, _s in s["next"]:
            assert to in by_id, f"guide: step {s['id']} points at a missing step {to}"
    steps = "".join(step_html(s, lang, by_id) for s in STEPS)
    body = header(lang, tt("kicker", lang), tt("head", lang), tt("lead", lang), "shots/world_dustline_exchange.webp")
    body += (f'<div class="wrap gd" id="guide" data-start="arrive">'
             f'<p class="gd-hard">{WK.e(tt("hardcore", lang))}</p>'
             f'<nav class="gd-trail" id="gd-trail" aria-label="{WK.e(tt("path", lang))}" hidden></nav>'
             f'<p class="gd-nojs note">{WK.e(tt("nojs", lang))}</p>{steps}'
             f'<div class="gd-bar" id="gd-bar" hidden><button type="button" class="chip" id="gd-back">← {WK.e(tt("back", lang))}</button>'
             f'<button type="button" class="chip" id="gd-restart">{WK.e(tt("restart", lang))}</button></div></div>')
    WK.use_aliases("en")
    for cid in sorted(set(MISSING)):
        WK.gap(f"guide: {cid} is not in the game data (src/guide.py).")
    return page_fn(lang, "guide", tt("title", lang), body, desc=tt("lead", lang),
                   extra_head='<script defer src="../assets/js/guide.js"></script>')
