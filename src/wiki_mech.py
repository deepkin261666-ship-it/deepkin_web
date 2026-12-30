# Paginas de mecanicas de las Fases 2-7 del juego (2026-10-23, Fase 8 del sitio): grupo, drones, casas, excavaciones
# VDI, contratos, comercio y tiendas, comida, registros de lectura, municion por familias y armas de energia, baterias
# (recarga del Alquimista) y vehiculos (taller de motos, moto de carga y grua).
# Todo numero sale de data/ (copiado con build.py --sync) o de las constantes de las reglas del juego
# (data/rules/constants.json); los textos son EN + ES (voseo rioplatense). Fuente de verdad: los docs del juego
# (docs/PARTY.md, DRONES.md, INTERIORS.md, EXCAVATIONS.md, ECONOMY.md, ITEMS.md, COMBAT.md, VEHICLES.md, QUESTS.md).
# Se importa desde wiki.build() (wiki ya esta cargado), asi que puede usar sus helpers.
import glob
import json
import math
import os

import slugs as S
import wiki as K
from wiki_es_p8 import SPECIMEN_LORE_ES
from i18n import FAMILIES, L
from wiki import (CONST, FLOORS, ITEMS, MOBS, PEOPLE, QUESTS, REG, ROOT, VEHICLES, W, ZONES, article, e, has_icon, img, infobox,
                  item_cat, lk, n, pct, rel, sec, secs_toc, seealso, t, table, ul)

# --- Datos ---------------------------------------------------------------------------------------------------------
SHOPS = {}  # npc id -> shop (data/shops/*.json)
for _f in sorted(glob.glob(os.path.join(ROOT, "data", "shops", "*.json"))):
    SHOPS.update(json.load(open(_f)).get("shops", {}))
HOUSES = (K.jload("houses/houses.json") or {}).get("houses", {})
VEH = {v["id"]: v for v in VEHICLES}
CELL_ID = "item.battery.provisional_relay_cell"


def C(name, default):
    return CONST.get(name, default)


def shop_rows_for(item_id):
    """(npc id, buy, sell, stock) de cada tienda que vende o compra el objeto."""
    out = []
    for npc, sh in SHOPS.items():
        for g in sh.get("goods", []):
            if g["item"] == item_id:
                out.append((npc, g.get("buy"), g.get("sell"), g.get("stock")))
    return out


def cost_items_of(npc, item_id):
    """The materials a good takes besides Metal (Brack's forge, ShopCatalog.cost_items): [{item, quantity}]."""
    for g in SHOPS.get(npc, {}).get("goods", []):
        if g["item"] == item_id:
            return g.get("cost_items") or []
    return []


def materials(cost, lang):
    """'12 × Mycel Thread, 2 × Relic Fragment' with links."""
    return ", ".join(f'{n(c.get("quantity", 1), lang)} × {lk(c["item"])}' for c in cost)


def buy_cell(npc, item_id, b, lang):
    """The buy price, plus the materials a forge good takes."""
    cost = cost_items_of(npc, item_id)
    return price(b, lang) + (f'<br><small>+ {materials(cost, lang)}</small>' if cost and b is not None else "")


def forged_with(material_id):
    """[(npc, good)] of every forge good that takes this material."""
    return [(npc, g) for npc, sh in SHOPS.items() for g in sh.get("goods", [])
            if any(c["item"] == material_id for c in g.get("cost_items") or [])]


def price(v, lang):
    return ("$" + n(v, lang)) if v is not None else "—"


def ilink(cid):
    return f'<span class="tn-in">{img(cid, "wk-ticon", 40)}{lk(cid)}</span>'


def mlink(slug, lang, anchor=""):
    return f'<a href="{slug}.html{("#" + anchor) if anchor else ""}">{e(t(MECH_NEW.get(slug, K.MECH.get(slug, slug)), lang))}</a>'


def shots_html(shots):
    """Game screenshots (assets/img/shots/<base>.webp + _800.webp) as the wiki's figure row: [(base, caption)]."""
    figs = "".join(f'<figure><a href="../../assets/img/{b}.webp"><img src="../../assets/img/{b}_800.webp" srcset="../../assets/img/{b}_800.webp 800w, ../../assets/img/{b}.webp 1280w" '
                   f'sizes="(max-width: 720px) 100vw, 50vw" alt="{e(c)}" width="800" height="450" loading="lazy" decoding="async"></a><figcaption>{e(c)}</figcaption></figure>'
                   for b, c in shots)
    return f'<div class="wyrm-shots">{figs}</div>'


def steps(items):
    return '<ol class="wk-steps wk-plain">' + "".join(f"<li>{x}</li>" for x in items) + "</ol>"


def where(npc, lang):
    p = PEOPLE.get(npc)
    if not p or not p.get("zone"):
        return "—"
    sign, sub, _d = K.person_place(p)
    return lk(p["zone"]) + (f' · <span class="wk-sign">{e(sign)}</span>' if sign else "")


# --- Textos ----------------------------------------------------------------------------------------------------------
TX = {
    # titulos y descripciones de las tarjetas de mecanicas
    "m_party": L("Party", "Grupo"), "m_party_d": L("Follow, invites, the panel, shared XP", "Seguir, invitaciones, el panel, XP compartida"),
    "m_drones": L("Drones", "Drones"), "m_drones_d": L("Light, assault, scan and strike drones", "Drones de luz, asalto, escaneo y ataque"),
    "m_houses": L("Houses", "Casas"), "m_houses_d": L("Your Dustline container home, terminal and wall mounts", "Tu casa contenedor en Dustline, terminal y soportes de pared"),
    "m_excavations": L("Excavations (VDI)", "Excavaciones (VDI)"), "m_excavations_d": L("Call a drillship, the control room, generated floors", "Llamá un buque perforador, la sala de control, pisos generados"),
    "m_contracts": L("Contracts", "Contratos"), "m_contracts_d": L("Jobs from the board, paid on a crypto drive", "Trabajos del tablero, pagados en un drive cripto"),
    "m_trading": L("Trading & shops", "Comercio y tiendas"), "m_trading_d": L("Every trader, price and stock", "Cada comerciante, precio y stock"),
    "m_food": L("Food", "Comida"), "m_food_d": L("Heal over time, one meal at a time", "Curación en el tiempo, una comida por vez"),
    "m_logs": L("Reading Logs", "Registros de lectura"), "m_logs_d": L("Readable tablets and Document Cases", "Tablets legibles y Document Cases"),
    "m_ammo": L("Ammunition & energy weapons", "Munición y armas de energía"), "m_ammo_d": L("Ammo families, poison, heals, shots per cell", "Familias de munición, veneno, curas, disparos por celda"),
    "m_batteries": L("Batteries & recharge", "Baterías y recarga"), "m_batteries_d": L("Energy drains, spare cells, the Alchemist's recharge", "Consumos de energía, celdas de repuesto, la recarga del Alquimista"),
    "m_assay": L("Geology & assay benches", "Geología y bancos de ensayo"),
    "m_assay_d": L("Split ore into concentrate, open geodes, collect specimens", "Partí mineral en concentrado, abrí geodas, juntá especímenes"),
    # comunes
    "mx_how": L("How it works", "Cómo funciona"), "mx_rules": L("Rules", "Reglas"), "mx_play": L("Playing it", "Cómo se juega"),
    "mx_trader": L("Trader", "Comerciante"), "mx_buy": L("You pay", "Pagás"), "mx_sell": L("They pay", "Te pagan"), "mx_stock": L("Stock", "Stock"),
    "mx_price": L("Price", "Precio"), "mx_where": L("Where", "Dónde"), "mx_item": L("Item", "Objeto"), "mx_service": L("Service", "Servicio"),
    "mx_unlimited": L("unlimited", "sin límite"), "mx_per_run": L("{n} per server run", "{n} por sesión del servidor"),
    "mx_provisional": L("Prices and numbers are provisional balance and may change.", "Los precios y números son de balance provisorio y pueden cambiar."),
    "mx_trades": L("Trades", "Comercio"), "mx_traders_t": L("Bought and sold by", "Lo compran y venden"),
    "mx_none": L("Nothing", "Nada"),
    # comercio
    "tr_lead": L("Every trader works the same way: talk to them, pick BUY or SELL. You pay with carried coins first, then your bank; sales go into your bank.",
                 "Todos los comerciantes funcionan igual: hablales y elegí BUY o SELL. Pagás primero con las monedas que llevás y después con el banco; lo que vendés va al banco."),
    "tr_rules": L([
        "Talk to a trader (E) and choose BUY or SELL. − / + set the quantity (Shift ×10); MAX jumps to the most you can take.",
        "A purchase never goes past what you can afford, the stock left, the room in your cells or your carry limit. The status line says what stops you (NOT ENOUGH METAL, NO MORE ROOM, TOO HEAVY, THAT'S ALL THE STOCK).",
        "SELL ALL (SELL tab) sells everything that trader buys from your cargo in one go: press once to see the total, then CONFIRM. Your kit stays: bags, logs, contract drives, capsules, food, batteries, gas cans, drones, Expedition Services and the ammo your weapon fires.",
        "Stand within 3.5 m of the trader, in the same zone. Walk away and the window closes.",
        "Paying: carried coins first (pouch and worn backpack, not a spare bag), then the bank. Sales go into your bank; a full bank refuses the sale.",
        "Change comes back in the largest coins. If a trade does not fit your cells or carry limit, nothing moves.",
        "You can only sell what is in your top-level cargo; a bag must be empty to be sold.",
        "A trader never buys something for more than it sells it. Limited stock resets when the server restarts.",
        "Sell-back: traders buy back the gear they sell (weapons, shields, armour, lights, packs, cells, drones) at a quarter of the price. They only buy what they list.",
        "Gear you cannot wear yet still sells; the window shows what it needs (LEVEL 8 · BLADES 10 · CAN'T WEAR YET). Rask sells Tier II weapons; the only Tier III for sale are Fuse's Strata Katana and Press Hammer, one each per server run.",
    ], [
        "Hablale a un comerciante (E) y elegí BUY o SELL. − / + cambian la cantidad (Shift ×10); MAX salta a lo máximo que podés llevarte.",
        "Una compra nunca pasa de lo que podés pagar, el stock que queda, el lugar en tus celdas o tu límite de carga. La línea de estado dice qué te frena (NOT ENOUGH METAL, NO MORE ROOM, TOO HEAVY, THAT'S ALL THE STOCK).",
        "SELL ALL (pestaña SELL) vende de una vez todo lo que ese comerciante compra de tu inventario: un toque muestra el total, después CONFIRM. Tu equipo se queda: bolsas, registros, pendrives de contrato, cápsulas, comida, baterías, bidones, drones, Expedition Services y la munición de tu arma.",
        "Parate a menos de 3,5 m del comerciante, en la misma zona. Si te alejás, la ventana se cierra.",
        "Cómo se paga: primero las monedas encima (bolsa y mochila puesta, no una bolsa de repuesto), después el banco. Las ventas van a tu banco; con el banco lleno, la venta se rechaza.",
        "El vuelto vuelve en las monedas más grandes. Si la compra no entra en tus celdas o tu límite de carga, no se mueve nada.",
        "Sólo podés vender lo que está en el primer nivel de tu inventario; una bolsa tiene que estar vacía para venderla.",
        "Un comerciante nunca te compra algo más caro de lo que lo vende. El stock limitado se repone cuando el servidor reinicia.",
        "Recompra: los comerciantes te recompran el equipo que venden (armas, escudos, armadura, linternas, mochilas, celdas, drones) a un cuarto del precio. Sólo compran lo que tienen en su lista.",
        "El equipo que todavía no podés usar igual se vende; la ventana muestra lo que pide (LEVEL 8 · BLADES 10 · CAN'T WEAR YET). Rask vende armas de Rango II; lo único de Rango III a la venta son la Strata Katana y el Press Hammer de Fuse, uno de cada uno por reinicio del servidor.",
    ]),
    "tr_traders": L("The traders", "Los comerciantes"), "tr_services": L("Services", "Servicios"),
    "tr_services_lead": L("Some counters sell services instead of goods.", "Algunos mostradores venden servicios en vez de mercadería."),
    "tr_recharge": L("Recharges one empty battery cell: ${price} + {q} × {reagent}", "Recarga una celda de batería vacía: ${price} + {q} × {reagent}"),
    "tr_vehicle": L("Sells the {v} for ${price}", "Vende la {v} a ${price}"),
    "tr_crane": L("Crane service: hauls one of your stranded bikes to the shop for {p} of its price", "Servicio de grúa: trae al taller una de tus motos varadas por el {p} de su precio"),
    "tr_property": L("Sells {what} for ${price}", "Vende {what} a ${price}"),
    "tr_no_goods": L("Sells services only.", "Sólo vende servicios."),
    # comida
    "food_lead": L("Food heals slowly: the health of a meal is released evenly over its eating time instead of at once.",
                   "La comida cura despacio: la vida de una comida se libera de a poco durante el tiempo que tardás en comerla, en vez de toda junta."),
    "food_rules": L([
        "Eat from the cargo or a hotkey, like a capsule. One unit is spent and its health arrives a little every tick until the meal ends.",
        "One meal at a time: a second one is refused with the time left (\"Still eating\").",
        "At full health the server refuses the meal and nothing is spent.",
        "A meal has its own timer: you can still crack a Health Capsule while you eat, and food ignores the capsule cooldown.",
        "Death ends the meal. Meals are not saved: a disconnect loses what was left of it.",
    ], [
        "Comé desde el inventario o una tecla rápida, como una cápsula. Se gasta una unidad y la vida llega de a poco en cada tick hasta que termina la comida.",
        "Una comida por vez: una segunda se rechaza con el tiempo que falta (\"Still eating\").",
        "Con la vida llena el servidor rechaza la comida y no se gasta nada.",
        "La comida tiene su propio contador: podés usar una Health Capsule mientras comés, y la comida no respeta el enfriamiento de la cápsula.",
        "Morir corta la comida. Las comidas no se guardan: si te desconectás, perdés lo que faltaba.",
    ]),
    "food_t": L("Food and healing", "Comida y curación"), "food_heal": L("Heals", "Cura"), "food_time": L("Over", "Durante"),
    "food_rate": L("Per second", "Por segundo"), "food_cost_hp": L("$ per 10 HP", "$ cada 10 PV"),
    "food_instant": L("at once", "de golpe"),
    # registros
    "logs_lead": L("Reading Logs are tablets with text on them: field notes, ledgers, memos and telemetry left behind by VDI and the Castoffs.",
                   "Los registros de lectura son tablets con texto: notas de campo, libros de cuentas, memos y telemetría que dejaron VDI y los Castoffs."),
    "logs_rules": L([
        "Right-click a log in your cargo or a bag → READ, or double-click it. The tablet opens in the middle of the screen and types its text; ES / EN switches language when the log has both.",
        "Reading spends nothing, and the log stays an ordinary item (one per cell, 0.3 kg): drop it, store it in the depot or carry it.",
        "Movement is blocked while the reader is open; Esc or CLOSE closes it. The world keeps running.",
        "A quest can ask you to read a log (goal \"read item\").",
    ], [
        "Clic derecho sobre un registro en tu inventario o en una bolsa → READ, o doble clic. La tablet se abre en el medio de la pantalla y escribe su texto; ES / EN cambia el idioma cuando el registro tiene los dos.",
        "Leer no gasta nada y el registro sigue siendo un objeto común (uno por celda, 0,3 kg): podés tirarlo, guardarlo en el depósito o llevarlo.",
        "No te podés mover mientras el lector está abierto; Esc o CLOSE lo cierran. El mundo sigue andando.",
        "Una misión puede pedirte que leas un registro (objetivo \"read item\").",
    ]),
    "logs_cases": L("Where logs are found", "Dónde se encuentran"),
    "logs_cases_lead": L("Most logs sit in Document Cases: fixed containers that glow faint cyan. Every operator finds their own copy, and a case is empty for you once you carry its log. Boss crates hold the rest; they open once per operator.",
                         "La mayoría está en Document Cases: contenedores fijos con un brillo cian tenue. Cada operador encuentra su propia copia, y un estuche está vacío para vos si ya llevás su registro. El resto está en los cofres de los jefes, que se abren una vez por operador."),
    "logs_list": L("The logs", "Los registros"), "logs_title": L("Title on the tablet", "Título en la tablet"),
    "logs_found": L("Found in", "Se encuentra en"), "logs_lang": L("Languages", "Idiomas"),
    # municion
    "ammo_lead": L("Every ranged weapon fires only its own ammunition family; energy weapons fire from your battery cell instead.",
                   "Cada arma a distancia dispara sólo su propia familia de munición; las armas de energía disparan de tu celda de batería."),
    "ammo_rules": L([
        "The weapon loads the first stack of its family in your top-level cargo; other families are skipped (a Spore Projector never fires Field Rounds).",
        "The stronger kind of a family (Hardened, Virulent, Surge) is drawn heavier for everyone.",
        "The HUD ammo panel names the family and the loaded kind (ROUNDS · FIELD, SPORES · VIRULENT, SYNAPSE · SURGE); for an energy weapon it reads CELL · cost per shot.",
        "Ammunition multipliers scale the weapon hit; poison ticks and heals are flat (no skill scaling).",
    ], [
        "El arma carga la primera pila de su familia en las celdas de primer nivel de tu inventario; las otras familias se saltean (un Spore Projector nunca dispara Field Rounds).",
        "La variante fuerte de cada familia (Hardened, Virulent, Surge) se dibuja más pesada para todos.",
        "El panel de munición del HUD nombra la familia y lo que está cargado (ROUNDS · FIELD, SPORES · VIRULENT, SYNAPSE · SURGE); con un arma de energía dice CELL · costo por disparo.",
        "Los multiplicadores de munición escalan el golpe del arma; los ticks de veneno y las curas son fijos (no escalan con la habilidad).",
    ]),
    "ammo_fams": L("The families", "Las familias"), "ammo_family": L("Family", "Familia"), "ammo_weapons": L("Weapons", "Armas"),
    "ammo_effect": L("Effect", "Efecto"), "ammo_mult": L("Damage", "Daño"),
    "fam_rounds": L("Rounds", "Balas"), "fam_spores": L("Spores", "Esporas"), "fam_synapse": L("Synapse", "Sinapsis"), "fam_energy": L("Energy", "Energía"), "fam_fuel": L("Gas (chainsaws)", "Combustible (motosierras)"),
    "per_cut_l": L("{v} L per cut", "{v} L por corte"),
    "eff_poison": L("poisons {p}/s for {s} s ({tot} total)", "envenena {p}/s durante {s} s ({tot} en total)"),
    "eff_heal": L("heals an ally {h}", "cura {h} a un aliado"),
    "eff_area": L("; on an enemy hit heals every operator within {r} m of you (you too) for {h}", "; al pegarle a un enemigo cura {h} a cada operador a {r} m tuyo (a vos también)"),
    "eff_dmg": L("damage only", "sólo daño"),
    "spores_t": L("Spores: poison", "Esporas: veneno"),
    "spores_p": L("A hit poisons the creature: flat ticks once a second, credited to the shooter (kill XP and aggro). Hitting it again keeps the tick clock and takes the stronger poison and the later end: poison does not stack. It only affects creatures.",
                  "Un golpe envenena a la criatura: ticks fijos una vez por segundo, acreditados a quien disparó (XP de la muerte y agresión). Volver a pegarle mantiene el ritmo y se queda con el veneno más fuerte y el final más tardío: el veneno no se acumula. Sólo afecta a criaturas."),
    "synapse_t": L("Synapse: healing darts", "Sinapsis: dardos que curan"),
    "synapse_p": L("Aimed at (or clicked on) another operator, a dart heals instead of damaging: there is no friendly fire. The nearest operator on the line of fire wins over an enemy farther along it. Heals cap at full health and never revive; a heal trains Vitalism. A dart at a full-health ally is still spent.",
                   "Apuntado (o con clic) sobre otro operador, un dardo cura en vez de dañar: no hay fuego amigo. El operador más cercano en la línea de tiro gana sobre un enemigo más lejos. Las curas no pasan de la vida máxima y nunca reviven; curar entrena Vitalismo. Un dardo a un aliado con la vida llena se gasta igual."),
    "energy_t": L("Energy weapons", "Armas de energía"),
    "energy_p": L("Tech ranged weapons load no rounds: every shot draws {c} energy from your worn battery cell. Below one shot's cost the trigger is refused (NO CHARGE). A bare {cap}-energy cell holds {s} shots; hits train Tech. The energy readout counts sustained fire as a drain.",
                  "Las armas a distancia de Tecnología no cargan balas: cada disparo saca {c} de energía de tu celda puesta. Si no alcanza para un disparo, el gatillo se rechaza (NO CHARGE). Una celda sola de {cap} de energía tiene {s} disparos; los golpes entrenan Tecnología. El indicador de energía cuenta el fuego sostenido como un consumo."),
    "shots_cell": L("Shots per cell", "Disparos por celda"), "per_shot": L("Energy per shot", "Energía por disparo"),
    "exec_t": L("Short Blades: executions", "Hojas cortas: ejecuciones"),
    "exec_p": L("Any Short Blades hit ({ws}) on a humanoid creature at or below {p} of its health finishes it: the hit deals at least its remaining health and plays an execution. The server decides it; dragons, Burrowborn and other non-humanoids are never executed.",
                "Cualquier golpe de Hojas cortas ({ws}) a una criatura humanoide con {p} de vida o menos la remata: el golpe hace por lo menos la vida que le queda y se ve una ejecución. Lo decide el servidor; los dragones, los Burrowborn y otros no humanoides nunca se ejecutan."),
    # baterias
    "bat_lead": L("Your battery is your energy pool: lights, drones, energy weapons, Dash and chip powers all draw from the cell you wear. How big the pool is depends on your level and the cell.",
                  "Tu batería es tu reserva de energía: las luces, los drones, las armas de energía, el Dash y los poderes de los chips sacan de la celda que llevás puesta. Qué tan grande es depende de tu nivel y de la celda."),
    "bat_pool_t": L("Your energy pool", "Tu reserva de energía"),
    "bat_pool": L("Max energy = the operator core ({core}, the same for everyone) × (1 + {g} per level above 1) × the cell's rating / 100. Battery Cell I (rating 100) is the reference, so at level 1 with it you have exactly {core}. No cell, no pool. Spare cells hold energy the same way, so moving charge never makes or loses any; every login refills the worn cell.",
                  "Energía máxima = el núcleo del operador ({core}, igual para todos) × (1 + {g} por nivel arriba del 1) × la potencia de la celda / 100. La Battery Cell I (potencia 100) es la referencia: en nivel 1 con ella tenés exactamente {core}. Sin celda no hay reserva. Las celdas de repuesto guardan energía igual, así que pasar carga nunca crea ni pierde nada; cada inicio de sesión llena la celda puesta."),
    "bat_pool_tbl": L("Max energy with each tier's standard cell, at the level that unlocks the tier", "Energía máxima con la celda estándar de cada rango, en el nivel que desbloquea el rango"),
    "bat_cell": L("Cell", "Celda"), "bat_rating": L("Rating", "Potencia"), "bat_trait": L("Trait", "Rasgo"),
    "bat_tiers_t": L("Battery tiers I–VI", "Rangos de batería I–VI"),
    "bat_tiers": L("Batteries are gated by character level like weapons (Tier 2 from level 8, then 15, 22, 29 and 36). The standard cell of each tier holds about {step} more than the one before; the others trade along one axis, so none is simply best inside its tier:",
                   "Las baterías se habilitan por nivel de personaje como las armas (rango 2 desde el nivel 8, después 15, 22, 29 y 36). La celda estándar de cada rango guarda cerca de un {step} más que la anterior; las otras cambian una cosa por otra, así que ninguna es la mejor sin más dentro de su rango:"),
    "bat_traits": L([
        "Bulk: a quarter more capacity, three times the weight.",
        "Quick: 80% capacity, but its natural trickle runs three times faster and keeps running in combat, and a quick-charge from it gives {qb} of the pool instead of {q}.",
        "Stable: 90% capacity and a little heavier, but you lose no energy when you are hit.",
    ], [
        "Bulk (pesada): un cuarto más de capacidad, al triple de peso.",
        "Quick (rápida): 80% de capacidad, pero su goteo natural va tres veces más rápido y sigue en combate, y una carga rápida con ella da {qb} de la reserva en vez de {q}.",
        "Stable (estable): 90% de capacidad y un poco más pesada, pero no perdés energía cuando te golpean.",
    ]),
    "bat_tr_std": L("standard", "estándar"), "bat_tr_bulk": L("bulk: +25% capacity, ×3 weight", "pesada: +25% de capacidad, ×3 de peso"),
    "bat_tr_quick": L("quick: fast trickle, in combat too; bigger quick-charge", "rápida: goteo rápido, también en combate; carga rápida más grande"),
    "bat_tr_stable": L("stable: no energy lost when hit", "estable: no pierde energía al recibir golpes"),
    "bat_where_note": L("VDI caches are the reward crates on VDI excavation floors; each battery only rolls on floors of its tier band, and a cache holds about one battery at most. Pell in Dustline stocks Tier 2 only.",
                        "Los cofres VDI son las cajas de recompensa de los pisos de una excavación VDI; cada batería sólo sale en pisos de su franja de rango, y un cofre trae a lo sumo una batería, más o menos. Pell, en Dustline, sólo tiene rango 2."),
    "bat_regen_t": L("Regen: spares and the natural trickle", "Regeneración: repuestos y goteo natural"),
    "bat_regen": L([
        "Spare cells in your pouch or worn backpack (never inside a spare bag) feed the worn cell out of combat at {feed} of your pool a second, with no loss: a full refill takes about two minutes at any size. Combat pauses it (5 s after the last hit given or taken).",
        "The least-charged spare that still holds charge feeds first, until it is empty, then the next; full spares stay full until they are the only ones left.",
        "With no spare feeding, everyone still recovers {trickle} of their pool a second out of combat (a quarter of the spare feed, full from empty in about eight minutes), so nobody is stuck at zero. The trickle is off while your lantern is on or a drone flies; quick cells run it three times faster and keep it in combat.",
        "A hit that takes a share of your health drains {drain} of that share from your energy (losing half your health costs 7.5% of the pool). Stable cells lose nothing. Heals never drain.",
        "Spares keep their charge across logins. The Outpost Starter Crate gives three cells.",
    ], [
        "Las celdas de repuesto en la bolsa o en la mochila puesta (nunca dentro de una bolsa de repuesto) alimentan a la celda puesta fuera de combate a {feed} de tu reserva por segundo, sin pérdida: llenarla toda lleva unos dos minutos, sea del tamaño que sea. El combate la pausa (5 s después del último golpe dado o recibido).",
        "Primero alimenta el repuesto menos cargado que todavía tenga carga, hasta vaciarlo, y después el siguiente; los repuestos llenos se quedan llenos hasta que sean los únicos que quedan.",
        "Sin repuestos alimentando, todos igual recuperan {trickle} de su reserva por segundo fuera de combate (un cuarto de lo que dan los repuestos; de vacía a llena en unos ocho minutos), así nadie se queda en cero. El goteo se corta mientras tu linterna está prendida o vuela un dron; las celdas rápidas lo hacen tres veces más rápido y lo mantienen en combate.",
        "Un golpe que te saca una parte de la vida te drena {drain} de esa parte en energía (perder media vida cuesta el 7,5% de la reserva). Las celdas estables no pierden nada. Las curas nunca drenan.",
        "Los repuestos conservan la carga entre sesiones. El Starter Crate del Outpost trae tres celdas.",
    ]),
    "bat_quick_t": L("Quick-charge: a battery like a mana potion", "Carga rápida: una batería como poción de maná"),
    "bat_quick": L([
        "Use a spare cell from its hotkey (put it on 1–9), with a double-click in the cargo or QUICK-CHARGE in its right-click menu: {q} of your pool moves into the worn cell at once, in combat too. Quick cells give {qb}.",
        "It draws from the cells of that item you carry in the cargo, least-charged first, so a nearly empty cell finishes before a full one is opened. The dose is capped by the room in the pool and the charge left; nothing is lost, the cell keeps the rest (a full Cell I gives three and a third doses).",
        "After a quick-charge every battery waits {ex} s (the exhaust), separate from the health capsules' cooldown: a capsule and a quick-charge can go in the same second.",
        "The battery key shows how many of those cells you carry, a gauge of their charge and the exhaust sweep; an accepted charge floats a blue +N EN over you. A full pool, no cell left or no worn battery refuses it with nothing spent.",
        "To swap the worn cell, equip it in the loadout (or drag it onto the battery slot): a battery on a number key now quick-charges instead.",
    ], [
        "Usá una celda de repuesto con su tecla rápida (ponela en 1–9), con doble clic en la carga o con QUICK-CHARGE en su menú del clic derecho: {q} de tu reserva pasa de golpe a la celda puesta, también en combate. Las celdas rápidas dan {qb}.",
        "Saca de las celdas de ese objeto que llevás en la carga, la menos cargada primero, así una celda casi vacía se termina antes de abrir una llena. La dosis tiene el tope del lugar libre en la reserva y de la carga que queda; no se pierde nada, la celda se queda con el resto (una Cell I llena da tres dosis y un tercio).",
        "Después de una carga rápida toda batería espera {ex} s (el agotamiento), aparte del tiempo de espera de las cápsulas de vida: una cápsula y una carga rápida pueden ir en el mismo segundo.",
        "La tecla de la batería muestra cuántas de esas celdas llevás, un indicador de su carga y el barrido del agotamiento; una carga aceptada hace flotar un +N EN azul sobre vos. Con la reserva llena, sin celdas o sin batería puesta se rechaza sin gastar nada.",
        "Para cambiar la celda puesta, equipala en el equipo (o arrastrala a la ranura de batería): una batería en una tecla numérica ahora hace carga rápida.",
    ]),
    "bat_eff_t": L("Skill efficiency", "Eficiencia por habilidad"),
    "bat_eff": L("The key skills of the chip you wear cut every energy cost you pay (Dash, power, energy-weapon shots) by up to {mx}, linearly from skill 1 to skill {sk}; the best of them counts. No chip, no discount. Lantern and drone drains are not discounted.",
                 "Las habilidades clave del chip que llevás bajan todo costo de energía que pagás (Dash, poder, disparos de armas de energía) hasta un {mx}, de forma lineal desde habilidad 1 hasta habilidad {sk}; cuenta la mejor. Sin chip no hay descuento. Lo que gastan la linterna y los drones no se descuenta."),
    "bat_key_skills": L("Key skills", "Habilidades clave"),
    "bat_costs_note": L("Dash and chip powers grow with your level, so a power costs about the same share of your pool at every level; the costs above are at level 1. A better cell buys more casts. Lantern, drones and energy shots cost a flat amount, so a bigger pool runs them longer.",
                        "El Dash y los poderes de los chips suben con tu nivel, así que un poder cuesta más o menos la misma parte de tu reserva en todo nivel; los costos de arriba son en nivel 1. Una celda mejor da más usos. La linterna, los drones y los disparos de energía cuestan un monto fijo, así que una reserva más grande los aguanta más."),
    "bat_drains": L("What drains it", "Qué la consume"), "bat_source": L("Source", "Fuente"), "bat_cost": L("Cost", "Costo"),
    "bat_lasts": L("A full cell lasts", "Una celda llena dura"),
    "per_s": L("{v} per second", "{v} por segundo"), "per_shot_v": L("{v} per shot", "{v} por disparo"), "per_use": L("{v} per use", "{v} por uso"),
    "bat_power": L("Chip power", "Poder del chip"), "bat_max": L("Max energy", "Energía máxima"), "bat_dash": L("Dash", "Dash"),
    "bat_spares_t": L("Spare cells", "Celdas de repuesto"),
    "bat_spares": L("Carry spare cells in your pouch or worn backpack (never inside a spare bag) and the server moves charge from the fullest spare into the worn cell at {r} energy a second, with no loss. Regen pauses in combat (5 s after the last hit given or taken): the spares are a reserve between fights, not a heal. Spares keep their charge across logins. The Outpost Starter Crate gives three cells.",
                     "Llevá celdas de repuesto en la bolsa o en la mochila puesta (nunca dentro de una bolsa de repuesto) y el servidor pasa carga de la más llena a la celda puesta a {r} de energía por segundo, sin pérdida. La regeneración se pausa en combate (5 s después del último golpe dado o recibido): los repuestos son una reserva entre peleas, no una cura. Los repuestos conservan la carga entre sesiones. El Starter Crate del Outpost trae tres celdas."),
    "bat_recharge_t": L("Recharge at the Alchemist", "Recarga en el Alquimista"),
    "bat_recharge": L("{who} refills one empty cell (charge at or below {empty}) for ${price} (coins first, then the bank) + {q} × {reagent}; the same cell comes back full. It shows as a blue service row under BUY that names what is missing.",
                      "{who} recarga una celda vacía (carga de {empty} o menos) por ${price} (primero monedas, después el banco) + {q} × {reagent}; la misma celda vuelve llena. Aparece como una fila azul de servicio bajo BUY que te dice qué te falta."),
    "bat_buy": L("A new cell costs ${price} at {who}: more than eight recharges, so recharging is the cheap way to keep a cell and a new one is for when you have no Lumenita or want another spare.",
                 "Una celda nueva cuesta ${price} en {who}: más que ocho recargas, así que recargar es la forma barata de mantener una celda y una nueva es para cuando no tenés Lumenita o querés otro repuesto."),
    "bat_caches": L("VDI caches", "Cofres VDI"), "bat_tier": L("tier", "rango"),
    "bat_vdi": L("Empty cells are also what you pour into a VDI drillship's energy reserve (load energy).", "Las celdas también se vuelcan en la reserva de energía de un buque perforador VDI (load energy)."),
    "lumenita_src": L("Where Lumenita comes from", "De dónde sale la Lumenita"),
    # grupo
    "party_lead": L("Team up in the field: right-click another operator to follow them or invite them to your party.",
                    "Formá equipo en el campo: clic derecho sobre otro operador para seguirlo o invitarlo a tu grupo."),
    "party_play": L([
        "Right-click another operator in your zone: FOLLOW or INVITE TO PARTY (greyed out, with the reason, when you can't).",
        "Follow walks you to them and stops {stop} m short. Any movement key ends it.",
        "An invite shows ACCEPT / DECLINE for {s} s. A newer invite replaces the old one.",
        "The party panel (left, under your plate) shows each member's level, callsign, zone, health and battery. The leader switches SHARED XP and can PROMOTE or KICK; anyone can LEAVE. In a big party, scroll the panel (mouse wheel) or open CREW for the full list.",
    ], [
        "Clic derecho sobre otro operador de tu zona: FOLLOW o INVITE TO PARTY (en gris, con el motivo, cuando no se puede).",
        "Seguir te lleva hasta él y frena a {stop} m. Cualquier tecla de movimiento lo corta.",
        "Una invitación muestra ACCEPT / DECLINE durante {s} s. Una nueva reemplaza a la anterior.",
        "El panel del grupo (a la izquierda, bajo tu placa) muestra nivel, indicativo, zona, vida y batería de cada miembro. El líder prende o apaga SHARED XP y puede PROMOTE o KICK; cualquiera puede LEAVE. En un grupo grande, desplazá el panel (rueda del mouse) o abrí CREW para ver la lista completa.",
    ]),
    # Sin tope de miembros (0.12.0: el juego saco el limite de grupo; MAX_MEMBERS = 64 es solo un tope tecnico, no se muestra).
    "party_rules": L([
        "Parties have no size limit.",
        "Invite an online operator in your zone, within {r} m, who is not in a party. If you are in a party, only the leader invites.",
        "The party starts on the first accept, led by whoever invited. If the leader leaves, the longest-standing member leads; a party of one disbands.",
        "Only the leader can kick, promote and switch shared XP. The setting stays if the leader changes.",
        "Parties last while the server runs: disconnecting leaves the party.",
        "Members see each other's zone, level, health and battery wherever they are, never cargo. Positions only show in the same zone: see the party locator below.",
        "Quest kills are shared with members in the kill's zone within {share} m of the creature.",
        "A scan drone's radar is shared with the whole party.",
    ], [
        "Los grupos no tienen límite de miembros.",
        "Invitá a un operador conectado de tu zona, a menos de {r} m, que no esté en un grupo. Si estás en un grupo, sólo invita el líder.",
        "El grupo se crea con la primera aceptación y lo lidera quien invitó. Si el líder se va, manda el miembro más antiguo; un grupo de uno se disuelve.",
        "Sólo el líder puede expulsar, promover y cambiar la XP compartida. El ajuste sigue si cambia el líder.",
        "Los grupos duran mientras el servidor corre: desconectarte es dejar el grupo.",
        "Los miembros ven la zona, el nivel, la vida y la batería de los demás estén donde estén, nunca el inventario. La posición sólo se ve en la misma zona: mirá el localizador de grupo, más abajo.",
        "Las bajas de misión se comparten con los miembros que estén en la zona de la baja a menos de {share} m de la criatura.",
        "El radar de un dron de escaneo se comparte con todo el grupo.",
    ]),
    "party_xp_t": L("Shared experience", "Experiencia compartida"),
    "pa_size": L("Members", "Miembros"), "pa_nolimit": L("No limit", "Sin límite"),
    "party_xp": L("With SHARED XP on, kill XP is pooled and split equally among members in the kill's zone within {r} m of the creature, hit or not, as long as the lowest level is at least 2/3 of the highest. Otherwise each keeps their own share. Players outside the party are not affected.",
                  "Con SHARED XP prendido, la XP de cada baja se junta y se reparte en partes iguales entre los miembros que estén en la zona a menos de {r} m de la criatura, le hayan pegado o no, siempre que el nivel más bajo sea al menos 2/3 del más alto. Si no, cada uno se queda con su parte. A quienes no están en el grupo no les cambia nada."),
    "party_ex": L("Example", "Ejemplo"), "party_ex_lead": L("A {xp} XP kill, three members in range, levels {a}, {b} and {c}:", "Una muerte de {xp} XP, tres miembros en rango, niveles {a}, {b} y {c}:"),
    "party_ex_ok": L("{lo} ≥ 2/3 × {hi} = {lim}: each gets {each} XP.", "{lo} ≥ 2/3 × {hi} = {lim}: cada uno recibe {each} XP."),
    "party_ex_no": L("With levels {a} and {b}: {a} < 2/3 × {b} = {lim}, so the panel shows LV GAP and each keeps their own share.",
                     "Con niveles {a} y {b}: {a} < 2/3 × {b} = {lim}, así que el panel muestra LV GAP y cada uno se queda con su parte."),
    "callsign_note": L("The party shows each member by a callsign like OPERATOR·001.", "El grupo muestra a cada integrante con un indicativo como OPERATOR·001."),
    # drones
    "dr_lead": L("Drones are cargo items you launch to fly for a while: a lamp, a gun, a scout or a bomb.", "Los drones son objetos del inventario que lanzás para que vuelen un rato: una lámpara, un arma, un explorador o una bomba."),
    "dr_rules": L([
        "Launch from a cargo cell (double-click, or right-click → DEPLOY DRONE) or from a hotkey; the same key recalls it. The key reads AIR while it flies.",
        "The item never leaves your cargo: it is marked DEPLOYED and comes back when you recall it, the cell runs dry, its flight time ends, the item leaves your cargo, you die or you disconnect. A following drone can never be lost.",
        "While it flies it draws energy from your worn cell (spare-cell regen still applies). Launching needs at least {s} s of flight in the cell.",
        "One drone per operator: launching another recalls the first.",
        "Only its owner commands it; there is no command that names someone else's drone.",
    ], [
        "Se lanza desde una celda del inventario (doble clic, o clic derecho → DEPLOY DRONE) o desde una tecla rápida; la misma tecla lo llama de vuelta. La tecla dice AIR mientras vuela.",
        "El objeto nunca sale de tu inventario: queda marcado DEPLOYED y vuelve cuando lo llamás, cuando la celda se vacía, cuando termina su tiempo de vuelo, cuando el objeto sale de tu inventario, cuando morís o cuando te desconectás. Un dron que te sigue nunca se pierde.",
        "Mientras vuela saca energía de tu celda puesta (la regeneración de los repuestos sigue funcionando). Para lanzarlo hacen falta por lo menos {s} s de vuelo en la celda.",
        "Un dron por operador: lanzar otro llama de vuelta al primero.",
        "Sólo su dueño lo controla; no hay comando que nombre el dron de otro.",
    ]),
    "dr_table": L("The drones", "Los drones"), "dr_fn": L("Function", "Función"), "dr_drain": L("Drain", "Consumo"), "dr_flight": L("Flight", "Vuelo"),
    "dr_stats": L("Key numbers", "Números clave"), "dr_tech": L("Tech", "Tecnología"),
    "fn_light": L("Light", "Luz"), "fn_assault": L("Assault", "Asalto"), "fn_scan": L("Scan (piloted)", "Escaneo (pilotado)"), "fn_kamikaze": L("Strike (piloted, spent)", "Ataque (pilotado, se gasta)"),
    "st_lamp": L("lamp {r} m", "lámpara {r} m"), "st_gun": L("{d} dmg (max {m}) every {i} s, {rg} m", "{d} de daño (máx. {m}) cada {i} s, {rg} m"),
    "st_scan": L("{sp} m/s, {cr} m range, radar {sr} m", "{sp} m/s, {cr} m de alcance, radar {sr} m"),
    "st_blast": L("{sp} m/s, {cr} m range, blast {br} m, {d} (max {m})", "{sp} m/s, {cr} m de alcance, explosión {br} m, {d} (máx. {m})"),
    "dr_follow_t": L("Following drones: light and assault", "Drones que te siguen: luz y asalto"),
    "dr_follow": L([
        "They hover at a fixed offset beside you, keep up at 7.5 m/s, jump to you if left 14 m behind and cross passages with you.",
        "The assault drone fights your fight: the creature you last hit or, if you are not fighting anything else, the one that last hit you (for {m} s). It never picks its own targets and holds fire while you ride.",
        "Each shot spends one Field or Hardened round from your cargo (at most 24 a flight); with none it does not launch. Its damage scales with the round and your Tech, capped at {cap}, then ×{el} against elites and ×{bo} against bosses. You get the aggro, the damage share, the kill XP and the quest kills.",
    ], [
        "Flotan a tu lado a una distancia fija, te siguen a 7,5 m/s, saltan hasta vos si quedan 14 m atrás y cruzan los pasajes con vos.",
        "El dron de asalto pelea tu pelea: la criatura a la que le pegaste último o, si no estás peleando con otra, la que te pegó último (durante {m} s). Nunca elige blancos propios y no dispara mientras manejás.",
        "Cada disparo gasta una Field o Hardened round de tu inventario (máximo 24 por vuelo); sin balas no despega. Su daño escala con la bala y tu Tecnología, con tope {cap}, y después ×{el} contra élites y ×{bo} contra jefes. La agresión, la parte del daño, la XP y las muertes de misión son tuyas.",
    ]),
    "dr_pilot_t": L("Piloted drones: scan and strike", "Drones pilotados: escaneo y ataque"),
    "dr_pilot": L([
        "You stand still and fly them with the movement keys, holding a laptop (scan) or a rugged tablet (strike). Moving, getting hit, mounting a vehicle or changing zone drops the link and the drone ends its flight.",
        "Scan drones: the camera follows the ground under the drone. Every half second its radar marks creatures (by tier), ore, loot and operators within its radius, for you and your party. When the scan ends the overlay clears.",
        "Strike drones fly in first person (A / D turn, W throttle, S brake). They arm after half a second and blow up on a wall, the ground, a creature within reach, DETONATE (Space or its key), or when the flight time, the cell or the link runs out.",
        "The blast hits up to 8 creatures in its radius (not behind a wall), from full damage at the centre to {edge} at the edge, capped at {cap}, then ×{el} elites, ×{bo} bosses. Players are never hurt. One drone is spent per blast.",
    ], [
        "Te quedás quieto y los volás con las teclas de movimiento, con una laptop (escaneo) o una tablet reforzada (ataque) en las manos. Moverte, recibir un golpe, subirte a un vehículo o cambiar de zona corta el enlace y el dron termina su vuelo.",
        "Drones de escaneo: la cámara sigue el suelo bajo el dron. Cada medio segundo su radar marca criaturas (por nivel), mineral, botín y operadores dentro de su radio, para vos y tu grupo. Cuando termina el escaneo, la capa se borra.",
        "Los drones de ataque vuelan en primera persona (A / D giran, W acelera, S frena). Se arman a los medio segundo y explotan contra una pared, el suelo, una criatura al alcance, con DETONATE (Espacio o su tecla) o cuando se acaba el tiempo de vuelo, la celda o el enlace.",
        "La explosión golpea hasta 8 criaturas en su radio (no detrás de una pared), del daño completo en el centro al {edge} en el borde, con tope {cap}, y después ×{el} élites, ×{bo} jefes. Nunca lastima a jugadores. Cada explosión gasta un dron.",
    ]),
    "dr_where": L("Rask sells them in Dustline for now; their home is Relay Nine.", "Por ahora los vende Rask en Dustline; su origen es Relay Nine."),
    # casas
    "ho_lead": L("A private container apartment in Dustline, bought from the house agent and walked in first person.", "Un departamento contenedor privado en Dustline, que le comprás a la agente inmobiliaria y recorrés en primera persona."),
    "ho_play": L([
        "Buy it from {agent} by the CONTAINER HOMES board, east of the Lower Warrens shacks near the East Gate road. Her dialog leads with BUY; the trade window lists the house and its upgrade. Paid like any trade: carried coins first, then the bank.",
        "The steel door (UNIT 7) only opens for its owner (\"LOCKED · OWNER ONLY\"); on foot only. Inside, the view switches to first person: WASD to move, the mouse to look, E to use, G for the door.",
        "Every owner stands in a private copy of the room: two owners at home at the same time never see each other.",
        "No combat inside: attacks, powers and drone launches are refused.",
    ], [
        "Comprala a {agent}, junto al cartel CONTAINER HOMES, al este de las casillas de los Lower Warrens, cerca del camino de la East Gate. Su diálogo empieza con BUY; la ventana de comercio lista la casa y su mejora. Se paga como cualquier compra: primero las monedas encima y después el banco.",
        "La puerta de acero (UNIT 7) sólo se abre para su dueño (\"LOCKED · OWNER ONLY\"); sólo a pie. Adentro la vista pasa a primera persona: WASD para moverte, el mouse para mirar, E para usar, G para la puerta.",
        "Cada dueño está en una copia privada del cuarto: dos dueños en casa al mismo tiempo nunca se ven.",
        "Adentro no hay combate: se rechazan ataques, poderes y lanzamientos de drones.",
    ]),
    "ho_terminal_t": L("The terminal upgrade", "La mejora de terminal"),
    "ho_terminal": L("The {name} upgrade installs a 261.6.66 computer on the desk under the window: the same BANK and DEPOT apps as the Exchange, from home. Before the upgrade the desk holds a crate marked NOT INSTALLED.",
                     "La mejora {name} instala una computadora 261.6.66 en el escritorio bajo la ventana: las mismas apps BANK y DEPOT del Exchange, desde tu casa. Antes de la mejora, en el escritorio hay un cajón que dice NOT INSTALLED."),
    # 0.13.1: the room radio and the old terminal (houses.json "fixtures"); they come with the house.
    "ho_fix_t": L("The radio and the old terminal", "La radio y la terminal vieja"),
    "ho_radio": L("E · RADIO on the old set on the bench opens a tuner: drag the dial or tap a station. It hears what reaches Dustline (the Tannoy, THIRTEEN, the relay test tone) and, through its aerial, Rust FM and the Outpost PA. It keeps playing with the tuner closed and stops when you leave. It is for the room: no Radio XP and no RX-1 needed.",
                  "E · RADIO en el aparato viejo del banco abre un sintonizador: arrastrá el dial o tocá una estación. Escucha lo que llega a Dustline (el Tannoy, THIRTEEN, el tono de prueba del relé) y, por su antena, Rust FM y el PA del Outpost. Sigue sonando con el sintonizador cerrado y se apaga cuando salís. Es para el cuarto: no da XP de Radio ni hace falta el RX-1."),
    "ho_records": L("E · OLD TERMINAL on the CRT in the corner opens your records. RECORDS: every creature you have killed with its tier badge and count, the bosses you have beaten, the deepest point you reached, the level doors you have passed, your specimen collection with its empty slots, and the quests you finished. ARCHIVE: every log you have read; tap one to read it again.",
                    "E · OLD TERMINAL en el monitor del rincón abre tus registros. RECORDS: cada criatura que mataste con su insignia de rango y la cuenta, los jefes que venciste, el punto más profundo al que llegaste, las puertas de nivel que pasaste, tu colección de especímenes con sus huecos vacíos y las misiones que terminaste. ARCHIVE: cada registro que leíste; tocá uno para releerlo."),
    "ho_mounts_t": L("Wall mounts", "Soportes de pared"),
    "ho_mounts": L("The room has {n} wall slots. E on an empty slot opens a picker with your cargo cells: the whole cell (a stack, a charged battery, a bag with its contents) goes on the wall and shows its own model. TAKE puts it back. Mounted items are not in your cargo, so death never reaches them.",
                   "El cuarto tiene {n} soportes de pared. E sobre uno vacío abre un selector con las celdas de tu inventario: la celda entera (una pila, una batería cargada, una bolsa con lo que tiene) va a la pared y se ve su modelo. TAKE la devuelve. Lo colgado no está en tu inventario, así que la muerte nunca lo alcanza."),
    "ho_slot": L("Slot", "Soporte"), "ho_prices": L("Prices", "Precios"),
    # excavaciones
    "ex_lead": L("Vantage Deep Industries will drop a drillship anywhere open you call it and bore floors for you: generated per call-out, not fixed zones.",
                 "Vantage Deep Industries te tira un buque perforador en cualquier lugar abierto donde lo llames y perfora pisos para vos: se generan en cada llamado, no son zonas fijas."),
    "ex_play": L([
        "Get an Expedition Service: {agent} sells it for ${price}, and his contract {quest} gives the first one free.",
        "Use it (double-click, its right-click menu or a hotkey): the ship lands {ahead} m ahead of you. Not in settlements, underground, on roads, near passages, arrivals or fuel stations, at a map's edge, within {sp} m of another ship, or on ground that is not open and clear. The service is spent; you are the Owner; one open excavation per owner.",
        "For {drop} s an amber ring marks the site while the ship falls; anyone under it is pushed to the edge. Then it stays: a huge cylinder with one door and a floor display.",
        "Roster members press E at the door: inside is the first-person control room (no combat). E at the terminal opens the VDI Excavation software; E at the door steps out on the floor the ship is on.",
        "The owner closes it (close, then close confirm): everyone is put back on the surface, the floors and everything in them are removed and the ground is free again.",
    ], [
        "Conseguí un Expedition Service: {agent} lo vende a ${price}, y su contrato {quest} te da el primero gratis.",
        "Usalo (doble clic, su menú del clic derecho o una tecla rápida): el buque aterriza {ahead} m adelante tuyo. No en asentamientos, bajo tierra, en caminos, cerca de pasajes, llegadas o estaciones de combustible, en el borde del mapa, a menos de {sp} m de otro buque, ni en suelo que no esté abierto y libre. El servicio se gasta; sos el Owner; una excavación abierta por dueño.",
        "Durante {drop} s un anillo ámbar marca el lugar mientras el buque cae; a quien esté debajo lo empuja al borde. Después se queda: un cilindro enorme con una puerta y un cartel de piso.",
        "Los miembros de la lista apretan E en la puerta: adentro está la sala de control en primera persona (sin combate). E en la terminal abre el software VDI Excavation; E en la puerta te deja en el piso donde está el buque.",
        "El dueño la cierra (close, después close confirm): todos vuelven a la superficie, los pisos y todo lo que hay en ellos desaparece y el suelo queda libre otra vez.",
    ]),
    "ex_room_t": L("The control room", "La sala de control"),
    "ex_room": L("You arrive facing the window consoles. The window shows the bore telemetry, the end wall a live cross-section of the bore (the ship, every floor and your party). E at the VDI terminal opens the software; E at the door steps out.",
                 "Llegás mirando a las consolas de la ventana. La ventana muestra la telemetría de la perforación, y la pared del fondo un corte en vivo (el buque, cada piso y tu grupo). E en la terminal VDI abre el software; E en la puerta te deja salir."),
    "ex_scanner": L("The retro radar scanner in the middle of the room is decoration: its sweep turns while the head swivels.",
                    "El escáner de radar retro del medio de la sala es decoración: el barrido gira mientras el cabezal se mueve."),
    "ex_room_shot1": L("The control room from the arrival point: the scanner on its pedestal, the bore cross-section behind it.",
                       "La sala de control desde el punto de llegada: el escáner sobre su pedestal y el corte de la perforación detrás."),
    "ex_room_shot2": L("The scanner's radar up close, on the room's CRT screen material.", "El radar del escáner de cerca, con el material de pantalla CRT de la sala."),
    "ex_caches_t": L("Reward caches", "Cofres de recompensa"),
    "ex_caches": L("Each floor has reward rooms with a VDI cache. What a cache can hold depends on the floor's tier: the host map's danger plus the floor's depth minus one (floor −3 on a danger-1 map is tier 3), up to tier {mx}. Every entry rolls on its own chance; quantities grow with the tier.",
                   "Cada piso tiene salas de recompensa con un cofre VDI. Lo que puede traer depende del rango del piso: el peligro del mapa más la profundidad del piso menos uno (el piso −3 en un mapa de peligro 1 es rango 3), hasta el rango {mx}. Cada entrada sale con su propia chance; las cantidades suben con el rango."),
    "ex_tiers": L("Floor tiers", "Rangos de piso"),
    "ex_soft_t": L("The VDI Excavation software", "El software VDI Excavation"),
    "ex_cmd": L("Command", "Comando"), "ex_does": L("What it does", "Qué hace"),
    "ex_cmds": [("status", L("the ship, its floor, reserves and roster", "el buque, su piso, reservas y lista")),
                ("roster", L("who is on the roster and where they stand", "quién está en la lista y dónde está")),
                ("reserves", L("energy and fuel in the ship", "energía y combustible del buque")),
                ("invite <callsign> · remove <callsign>", L("owner: add or remove a member (up to {max})", "dueño: suma o saca un miembro (hasta {max})")),
                ("load energy", L("pours your fullest spare battery cell into the reserve (the cell stays, empty)", "vuelca tu celda de repuesto más llena en la reserva (la celda queda, vacía)")),
                ("load fuel", L("pours your fullest gas can into the reserve (the can stays, empty)", "vuelca tu bidón más lleno en la reserva (el bidón queda, vacío)")),
                ("floor <n> · descend · ascend", L("moves the ship (0 = surface)", "mueve el buque (0 = superficie)")),
                ("close · close confirm", L("owner: ends the excavation", "dueño: termina la excavación")),
                ("connect 261.6.66", L("times out: VDI ships are off the DEEPKIN network", "no responde: los buques VDI están fuera de la red de DEEPKIN"))],
    "ex_res_t": L("Reserves and floors", "Reservas y pisos"),
    "ex_res": L("The ship arrives with {e0} energy and {f0} L of fuel (max {emax} / {fmax}). Each leg down to depth d costs {ed}·d energy and {fd}·d L, so the costs add up as you go deeper; going up is free. A trip locks the door for {tr} s. The ship will not leave a floor while a member still stands on it. The number of floors is rolled per excavation from the map's danger: 2–3 in the starting areas, up to {mx}.",
                "El buque llega con {e0} de energía y {f0} L de combustible (máx. {emax} / {fmax}). Cada tramo hacia abajo hasta la profundidad d cuesta {ed}·d de energía y {fd}·d L, así que los costos se suman a medida que bajás; subir es gratis. Un viaje traba la puerta {tr} s. El buque no deja un piso mientras haya un miembro parado en él. La cantidad de pisos se sortea en cada excavación según el peligro del mapa: 2–3 en las zonas iniciales, hasta {mx}."),
    "ex_cost": L("Cost to go down from the surface", "Costo para bajar desde la superficie"), "ex_depth": L("Depth", "Profundidad"),
    "ex_persist": L("Open excavations survive a server restart (the ship stands again on the surface, reserves and roster kept); floors are regenerated from their seed with fresh creatures and resources. Creatures, drops and remains below are lost on a restart or a close.",
                    "Las excavaciones abiertas sobreviven a un reinicio del servidor (el buque vuelve a estar en la superficie, con reservas y lista); los pisos se regeneran desde su semilla con criaturas y recursos nuevos. Las criaturas, el botín y los restos de abajo se pierden con un reinicio o al cerrar."),
    "ex_fixed": L("Not to be confused with The Deep Survey: that is an old, fixed VDI survey below the Shallows, reached from the Outpost through the Threshold and the Shallows.",
                  "No confundir con The Deep Survey: ése es un relevamiento viejo y fijo de VDI bajo The Shallows, al que se llega desde el Outpost pasando por The Threshold y The Shallows."),
    "ex_site": L("Nor with Excavation C-3, VDI's Contract Site 3: the fixed spiral pit in the south-west of the map, with the Bore Cage down to the Underworks.",
                 "Ni con Excavation C-3, el Sitio Contratado 3 de VDI: la cantera en espiral fija del suroeste del mapa, con la Jaula del Pozo que baja a The Underworks."),
    # contratos
    "co_lead": L("A contract is a job that pays on a Contract Drive. Cash it at any bank terminal.",
                 "Un contrato es un trabajo que se paga con un Contract Drive. Lo cobrás en cualquier terminal del banco."),
    "co_rules": L([
        "Take the job from the giver, do it and come back: the last step hands you the drive.",
        "Bounties repeat: CAMP SWEEP (Korvin), FLATS PATROL (Harl), HOLLOW COUNT (Ilsa Varga) and SALT IN THE WOUND (Lister) come back 20 hours after you are paid.",
        "Cash it in the BANK app of any 261.6.66 terminal: type insert drive (or click the hint). Its value goes into your balance.",
        "A drive in a spare bag does not count, and a drive that would push your balance past its limit stays with you.",
        "Until you cash it, a drive is an ordinary item: it can be dropped, stored or lost when you die, and it pays whoever slots it.",
    ], [
        "Tomá el trabajo de quien lo da, hacelo y volvé: el último paso te entrega el drive.",
        "Las recompensas se repiten: CAMP SWEEP (Korvin), FLATS PATROL (Harl), HOLLOW COUNT (Ilsa Varga) y SALT IN THE WOUND (Lister) vuelven 20 horas después de cobrarlas.",
        "Cobralo en la app BANK de cualquier terminal 261.6.66: escribí insert drive (o hacé clic en la pista). Su valor va a tu saldo.",
        "Un drive dentro de una bolsa de repuesto no cuenta, y un drive que pasaría tu saldo del límite se queda con vos.",
        "Hasta que lo cobres, un drive es un objeto común: se puede tirar, guardar o perder al morir, y le paga a quien lo enchufe.",
    ]),
    "co_unpaid": L("No job pays {d} yet.", "Todavía ningún trabajo paga {d}."),
    "co_list": L("Contracts", "Contratos"), "co_giver": L("Giver", "Lo da"), "co_pays": L("Pays", "Paga"), "co_job": L("Job", "Trabajo"),
    "co_drives": L("Drives", "Drives"), "co_value": L("Value", "Valor"),
    "vdi_quest": L("Also from a board-style job: the VDI agent's {q} hands over a free Expedition Service instead of a drive.",
                   "También como trabajo: {q} del agente de VDI te da un Expedition Service gratis en vez de un drive."),
    # vehiculos
    "ve_cmp": L("The machines", "Las máquinas"), "ve_hold": L("Hold", "Baúl"), "ve_hold_v": L("{c} cells · {kg} kg", "{c} celdas · {kg} kg"),
    "ve_price": L("Price at the bike shop", "Precio en el taller"), "ve_crane": L("Crane haul", "Grúa"),
    "ve_shop_t": L("The bike shop", "El taller de motos"),
    "ve_shop": L("MOTO · DUSTLINE is a small garage against the Caravan Yard's north fence. {who} sells the bikes and runs the crane; sold and craned bikes park on the painted bay in front ({spots} spots).",
                 "MOTO · DUSTLINE es un garaje chico contra el alambrado norte del Caravan Yard. {who} vende las motos y maneja la grúa; las motos vendidas y rescatadas se estacionan en la bahía pintada de enfrente ({spots} lugares)."),
    "ve_shop_rules": L([
        "To buy: stand by the dealer, pay with coins and then the bank, own fewer than {max} vehicles and leave a free spot in the bay. New bikes come part-filled, with a full frame.",
        "The two Vantage bikes are VDI machines: one of each per server run. Once sold, the shop shows SOLD OUT until the next restart.",
        "Crane: brings one of your stranded bikes (empty or wrecked, with no rider) to the bay for {p} of its list price. It does not refuel or charge.",
        "The shop does not buy bikes back.",
    ], [
        "Para comprar: parate cerca del vendedor, pagá con monedas y después con el banco, tené menos de {max} vehículos y dejá un lugar libre en la bahía. Las motos nuevas vienen con algo de carga y el chasis entero.",
        "Las dos Vantage son máquinas de VDI: hay una de cada una por reinicio del servidor. Cuando se venden, el taller muestra SOLD OUT hasta el próximo reinicio.",
        "Grúa: trae a la bahía una de tus motos varadas (vacía o destruida, sin nadie arriba) por el {p} de su precio de lista. No carga combustible ni batería.",
        "El taller no recompra motos.",
    ]),
    "ve_bike": L("Bike", "Moto"), "ve_power": L("Power", "Energía"), "ve_store": L("Tank / battery (start / max)", "Tanque / batería (inicio / máx.)"),
    "ve_use": L("Use per metre", "Consumo por metro"), "ve_range": L("Range when full", "Alcance lleno"),
    "ve_stock1": L("1 per server run", "1 por reinicio del servidor"),
    # ficha de cada moto (2026-12-26)
    "vp_price": L("Price", "Precio"), "vp_frame": L("Frame", "Chasis"),
    "vp_lead_fuel": L("A fuel bike. Fill it at a pump or with a gas can.", "Moto a combustible. Se carga en un surtidor o con un bidón."),
    "vp_lead_electric": L("An electric bike. Charge it at a post, with a power pack or a spare battery cell.",
                          "Moto eléctrica. Se carga en un poste, con un power pack o con una celda de batería de repuesto."),
    "vp_lead_hybrid": L("A hybrid: it runs on its battery, then on fuel.", "Moto híbrida: anda a batería y después a combustible."),
    "vp_buy_t": L("Where to buy", "Dónde comprarla"),
    "vp_buy": L("{who} sells it at the bike shop in Dustline's Caravan Yard: {price}.", "{who} la vende en el taller del Caravan Yard, en Dustline: {price}."),
    "vp_stock": L("Only one per server run. Once sold, the shop shows SOLD OUT until the next restart.",
                  "Hay una sola por reinicio del servidor. Cuando se vende, el taller muestra SOLD OUT hasta el próximo reinicio."),
    "vp_own": L("It arrives with {start}. You can own up to {max} vehicles.", "Llega con {start}. Podés tener hasta {max} vehículos."),
    "vp_crane": L("Stranded? The crane brings it back to the bay for {fee}.", "¿Quedó varada? La grúa la trae a la bahía por {fee}."),
    "vp_power_t": L("Fuel and charging", "Combustible y carga"),
    "vp_pw_fuel": L("Fill it at a gas station's pump computer (paid from the bank) or pour a gas can into it anywhere.",
                    "Cargala en la computadora del surtidor de una estación (se paga con el banco) o volcale un bidón en cualquier lugar."),
    "vp_pw_electric": L("Charge it at a post, pour in a power pack, or feed it a spare battery cell from your pack.",
                        "Cargala en un poste, con un power pack o dándole una celda de batería de repuesto de tu mochila."),
    "vp_pw_hybrid": L("It takes both fuel and charge.", "Acepta combustible y carga."),
    "vp_can": L("{can}: {l} L ≈ {m} m", "{can}: {l} L ≈ {m} m"), "vp_pack": L("{pack}: {k} kWh ≈ {m} m", "{pack}: {k} kWh ≈ {m} m"),
    "vp_cell": L("{cell}: a spare cell from your pack", "{cell}: una celda de repuesto de tu mochila"),
    "vp_use": L("You spend fuel or charge per metre, never standing still. At {low} the gauge turns amber.",
                "Gastás combustible o carga por metro recorrido, nunca estando quieto. Al {low} el indicador se pone ámbar."),
    "vp_keys": L("Lend it: tap your bike to open KEYS and give a key to someone within 6 m or in your party. Up to 8 key holders; revoke any time.",
                 "Prestala: tocá tu moto para abrir KEYS y dale una llave a alguien a menos de 6 m o de tu grupo. Hasta 8 llaves; las sacás cuando quieras."),
    "vp_keys_more": L("How keys work", "Cómo funcionan las llaves"),
    "pw_fuel": L("Fuel", "Combustible"), "pw_electric": L("Electric", "Eléctrica"), "pw_hybrid": L("Hybrid", "Híbrida"),
    "ve_cmp_note": L("Cheapest first. Range assumes a full tank and battery on flat ground. Numbers are provisional.",
                     "De la más barata a la más cara. El alcance es con tanque y batería llenos, en llano. Los números son provisorios."),
    "ve_keys_t": L("Keys: lending your bike", "Llaves: prestar tu moto"),
    "ve_keys_p": L("A key is a permission, not an item. Tap your bike to open KEYS: give a key to anyone within 6 m or in your party, and REVOKE it any time.",
                   "Una llave es un permiso, no un objeto. Tocá tu moto para abrir KEYS: dale llave a quien esté a menos de 6 m o en tu grupo, y sacásela (REVOKE) cuando quieras."),
    "ve_keys_rules": L([
        "Up to 8 key holders per bike. A borrowed bike does not count toward the rider's own.",
        "Key holders can ride and refuel or charge it (they pay). The hold stays shut to them unless you turn on HOLD FOR KEY HOLDERS.",
        "Only the owner calls the crane and gives or takes keys.",
        "Revoke a key mid-ride and the rider gets off on the spot; the bike stays there.",
        "If you log out while someone rides your bike, they ride until they get off; then the bike leaves with you.",
    ], [
        "Hasta 8 llaves por moto. Una moto prestada no cuenta como propia de quien la maneja.",
        "Quien tiene llave puede manejarla y cargarle combustible o batería (lo paga él). El baúl sigue cerrado para esa persona salvo que actives HOLD FOR KEY HOLDERS.",
        "Sólo el dueño llama a la grúa y da o quita llaves.",
        "Si sacás una llave en pleno viaje, la persona se baja ahí mismo; la moto se queda en ese lugar.",
        "Si te desconectás mientras alguien maneja tu moto, sigue hasta que se baja; después la moto se va con vos.",
    ]),
    "ve_hold_t": L("Bikes with a hold", "Motos con baúl"),
    "ve_hold_p": L("The {name} has a hold of {c} cells, up to {kg} kg. Tap the bike (or press I beside it) to open it, within 4 m or riding. Loose items only, no bags; it is saved with the bike.",
                   "La {name} tiene un baúl de {c} celdas, hasta {kg} kg. Tocá la moto (o apretá I al lado) para abrirlo, a menos de 4 m o arriba de ella. Sólo objetos sueltos, sin bolsas; se guarda con la moto."),

    # localizador de grupo (2026-12-25)
    "party_loc_t": L("Party locator", "Localizador de grupo"),
    "party_loc": L([
        "Radar: a member in your zone is a cyan diamond with their name (hollow while down). Out of range, a cyan arrow on the rim points to them, with the distance.",
        "M tablet: members show on the local and world maps, marked DOWN or RESPAWNING when it applies.",
        "Party panel: shows the distance to each member you can locate (◆ ZONE · 34M).",
    ], [
        "Radar: un miembro de tu zona es un rombo cian con su nombre (hueco mientras está caído). Fuera de alcance, una flecha cian en el borde apunta hacia él, con la distancia.",
        "Tablet M: los miembros aparecen en los mapas local y del mundo, con DOWN o RESPAWNING cuando corresponde.",
        "Panel del grupo: muestra la distancia a cada miembro que podés ubicar (◆ ZONE · 34M).",
    ]),
    # geologia y bancos de ensayo (2026-12-25)
    "as_lead": L("Rock you already carry is worth more opened. Sit at an assay bench, read the grain under the lamp, strike where the lines cross: out comes concentrate, now and then a geode, and inside a geode one of eleven specimens.",
                 "La roca que ya llevás vale más abierta. Sentate en un banco de ensayo, leé la veta bajo la lámpara y golpeá donde se cruzan las líneas: sale concentrado, a veces una geoda, y dentro de una geoda uno de once especímenes."),
    "as_benches_t": L("The benches", "Los bancos"),
    "as_bench_k": L("Keeper", "Encargado"), "as_fee": L("Fee per job", "Tarifa por trabajo"), "as_n": L("Benches", "Bancos"), "as_top": L("Top", "Tablero"),
    "as_top_wood": L("scarred wood", "madera marcada"), "as_top_steel": L("oiled steel", "acero aceitado"),
    "as_benches": L("Public benches: anyone can work one, and the fee is paid when the job finishes (carried coins first, then the bank). The rock and what comes out of it stay yours.",
                    "Bancos públicos: cualquiera puede usarlos, y la tarifa se paga al terminar el trabajo (primero las monedas que llevás, después el banco). La roca y lo que sale de ella son tuyos."),
    "as_split_t": L("SPLIT, step by step", "SPLIT, paso a paso"),
    "as_split": L([
        "Stand at a bench (within {reach} m) and press E (or tap it), pick the rock from your cargo. The rock turns slowly under the lamp; drag to turn it yourself.",
        "Grain lines run across it. Where two lines cross, the point glints as it passes the lamp: click or tap there to strike the chisel.",
        "A strike right on a crossing counts the most: two true strikes crack it, three good ones, and the eighth strike always cracks it. Nothing breaks the rock.",
        "The rock parts along the grain and the result card slides up: what came out, ROUGH / CLEAN / PERFECT SPLIT, and the Geology XP. ANOTHER offers the next rock of the same kind.",
        "An ore gives 1 to 3 units of concentrate (a cleaner split gives more) and sometimes a geode; a geode opens on one specimen.",
        "Walking more than 4 m away, changing zone, dying or being hit drops the job; nothing is lost and no fee is paid. If your cargo is full, what does not fit drops at your feet (the card says so, and the picker warns BAG FULL before you start).",
    ], [
        "Parate junto a un banco (a menos de {reach} m), apretá E (o tocalo) y elegí la roca de tu inventario. La roca gira despacio bajo la lámpara; arrastrá para girarla vos.",
        "La cruzan líneas de veta. Donde dos líneas se cruzan, el punto brilla al pasar por la lámpara: hacé clic o tocá ahí para golpear con el cincel.",
        "Un golpe justo en un cruce cuenta más: dos golpes certeros la parten, tres buenos también, y el octavo golpe siempre la parte. La roca nunca se rompe.",
        "La roca se abre por la veta y sube la tarjeta de resultado: lo que salió, ROUGH / CLEAN / PERFECT SPLIT y la XP de Geología. ANOTHER te ofrece la siguiente roca del mismo tipo.",
        "Un mineral da de 1 a 3 unidades de concentrado (cuanto más limpio el corte, más) y a veces una geoda; una geoda se abre sobre un espécimen.",
        "Alejarte más de 4 m, cambiar de mapa, morir o recibir un golpe cancela el trabajo; no se pierde nada ni se cobra la tarifa. Si tu inventario está lleno, lo que no entra cae a tus pies (la tarjeta lo avisa, y el selector advierte BAG FULL antes de empezar)."
    ]),
    "as_watch": L("Watching: anyone who can see you working sees the rock and the result; walk up (same zone, within 10 m) and watch from your own screen. Watchers cannot help.",
                  "Mirar: cualquiera que te vea trabajando ve la roca y el resultado; acercate (mismo mapa, a menos de 10 m) y miralo desde tu propia pantalla. Quien mira no puede ayudar."),
    "as_rocks_t": L("What each rock gives", "Qué da cada roca"),
    "as_input": L("Rock", "Roca"), "as_output": L("Comes out", "Sale"), "as_geode": L("Geode chance", "Chance de geoda"),
    "as_xp": L("Geology XP", "XP de Geología"),
    "as_specimen_of": L("one specimen ({t} table)", "un espécimen (tabla {t})"),
    "as_table_rough": L("Rough", "Rough"), "as_table_deep": L("Deep", "Deep"),
    "as_below": L("below Geology {lv}: the Rough table", "debajo de Geología {lv}: la tabla Rough"),
    "as_refused": L("{item} is refused: “{line}”", "{item} no se acepta: “{line}”"),
    "as_geodes_t": L("Where geodes come from", "De dónde salen las geodas"),
    "as_geodes": L("Drilling: each breakthrough of these veins can turn up a geode.", "Perforando: cada perforación de estas vetas puede dar una geoda."),
    "as_geodes_mobs": L("Creatures that carry them:", "Criaturas que las llevan:"),
    "as_specimens_t": L("The eleven specimens", "Los once especímenes"),
    "as_specimens": L("Each specimen is logged in your catalogue the first time you find it. Odds per tier: Rough Geode {rough}; Deep Geode {deep}. Every level of Geology moves a little more toward rare and exceptional.",
                      "Cada espécimen se anota en tu catálogo la primera vez que lo encontrás. Probabilidad por rango: Rough Geode {rough}; Deep Geode {deep}. Cada nivel de Geología corre un poco más la balanza hacia raros y excepcionales."),
    "as_tier": L("Tier", "Rango"), "as_tables": L("Geodes", "Geodas"), "as_lore": L("Catalogue line", "Línea del catálogo"),
    "as_sell": L("Sells for", "Se vende a"),
    "as_skill_t": L("The Geology skill", "La habilidad Geología"),
    "as_skill": L([
        "Every finished job pays Geology XP ({ore} for an ore, {geode} for a geode, more for a cleaner split). It is shown as its own amber constellation in the skill tree (K).",
        "Everyone trains it at the same rate, and Geology is never lost on death.",
        "Third unit of concentrate on a clean split: {base} at level 1, +{per} per level, at most {cap}.",
        "Rarer specimens: +{shift} per level moved into the rare and exceptional pool, at most +{shcap}.",
        "Deep Geodes open on their full table from Geology {deep}; below that they open like a Rough Geode, never refused.",
    ], [
        "Cada trabajo terminado da XP de Geología ({ore} por un mineral, {geode} por una geoda, más cuanto más limpio el corte). Aparece como su propia constelación ámbar en el árbol de habilidades (K).",
        "Todos la entrenan al mismo ritmo, y Geología nunca se pierde al morir.",
        "Tercera unidad de concentrado en un corte limpio: {base} en el nivel 1, +{per} por nivel, como máximo {cap}.",
        "Especímenes más raros: +{shift} por nivel pasa a la bolsa de raros y excepcionales, como máximo +{shcap}.",
        "Las Deep Geodes se abren con su tabla completa desde Geología {deep}; antes se abren como una Rough Geode, nunca se rechazan.",
    ]),
    "as_curve": L("Geology level", "Nivel de Geología"), "as_jobs": L("Ore jobs (about)", "Trabajos de mineral (aprox.)"),
    "as_sell_t": L("Who buys it", "Quién lo compra"),
    "as_quest": L("New to it? Vesko's {q} walks you through your first split and pays a Rough Geode.",
                  "¿Recién empezás? {q}, de Vesko, te guía en tu primer corte y te paga con una Rough Geode."),
    # faccion: planeados
    "planned_members": L("Planned", "Planeados"),
    # Radio (0.12.0): el RX-1, las estaciones LOCAL y la habilidad Radio (data/wayfarer/radio.json, RADIO.md)
    "m_radio": L("Radio", "Radio"),
    "m_radio_d": L("The RX-1, the LOCAL stations and the Radio skill", "El RX-1, las estaciones LOCAL y la habilidad Radio"),
    "rd_lead": L("Your unit has an empty radio bay. Sela Moro in Dustline fits a listen-only RX-1. Tune in, find who is still on the air, and level the Radio skill.",
                 "Tu unidad tiene la bahía de radio vacía. Sela Moro, en Dustline, te instala un RX-1 que sólo escucha. Sintonizá, encontrá quién sigue al aire y subí la habilidad Radio."),
    "rd_get_t": L("Getting the radio", "Conseguir la radio"),
    "rd_get": L("After {fb}, talk to {sela} by the dish in Dustline. Her quest {q} fits the RX-1 and asks you to tune her test tone on 99.90 MHz. Reward: {xp} XP.",
                "Después de {fb}, hablá con {sela} junto a la antena en Dustline. Su misión {q} te instala el RX-1 y te pide sintonizar su tono de prueba en 99,90 MHz. Recompensa: {xp} XP."),
    "rd_tune_t": L("How to tune", "Cómo sintonizar"),
    "rd_tune": L([
        "Open your unit (M) and pick RADIO. The dial covers 87.50–108.00 MHz.",
        "Bright lines on the waterfall are stations in range. Drag the dial, use ← → (Shift for fine steps) or tap a line to jump to it.",
        "Near a station the meter climbs and the hiss drops. Hold the needle on it (within 0.05 MHz) for about a second: LOCK.",
        "On a lock, the station's name and broadcast type out in the RX log.",
        "Rock eats the signal: underground the band goes quiet fast. The radio only plays while the app is open.",
    ], [
        "Abrí tu unidad (M) y elegí RADIO. El dial va de 87,50 a 108,00 MHz.",
        "Las líneas brillantes en la cascada son estaciones al alcance. Arrastrá el dial, usá ← → (Shift para pasos finos) o tocá una línea para saltar a ella.",
        "Cerca de una estación el medidor sube y el ruido baja. Mantené la aguja encima (a menos de 0,05 MHz) más o menos un segundo: LOCK.",
        "Al enganchar, el nombre de la estación y lo que transmite se escriben en el registro RX.",
        "La roca se come la señal: bajo tierra la banda se apaga rápido. La radio sólo suena con la app abierta.",
    ]),
    "rd_st_t": L("Stations", "Estaciones"),
    "rd_st_lead": L("Six stations on the LOCAL band. Each one is heard only in some places, and fades with distance.",
                    "Seis estaciones en la banda LOCAL. Cada una se escucha sólo en algunos lugares y se apaga con la distancia."),
    "rd_freq": L("MHz", "MHz"), "rd_station": L("Station", "Estación"), "rd_kind": L("Type", "Tipo"), "rd_where": L("Heard in", "Se escucha en"),
    "rd_xp": L("Radio XP", "XP de Radio"), "rd_near": L("near one spot", "cerca de un punto"),
    "rd_kinds": {"broadcast": L("broadcast", "difusión"), "pirate": L("pirate", "pirata"), "chatter": L("chatter", "charla"),
                 "numbers": L("numbers", "números"), "tone": L("test tone", "tono de prueba")},
    "rd_skill_t": L("The Radio skill", "La habilidad Radio"),
    "rd_skill": L([
        "A non-combat skill, like Geology. It levels only by listening.",
        "The first lock of each station gives its Radio XP, once per character. The six stations give {total} XP in all: enough for level {lv}.",
        "Radio is never lost on death. It shows as its own column in the skill tree (K), with the stations you logged.",
        "For now the level has no effect. What it unlocks comes in later updates.",
    ], [
        "Una habilidad que no es de combate, como Geología. Sólo sube escuchando.",
        "El primer enganche de cada estación da su XP de Radio, una vez por personaje. Las seis estaciones dan {total} XP en total: alcanza para el nivel {lv}.",
        "Radio nunca se pierde al morir. Aparece como su propia columna en el árbol de habilidades (K), con las estaciones que registraste.",
        "Por ahora el nivel no tiene efecto. Lo que desbloquea llega en próximas actualizaciones.",
    ]),
    "rd_curve": L("Radio level", "Nivel de Radio"),
    "rd_plan_t": L("Planned", "Planeado"),
    "rd_plan_lead": L("Not in the game yet. Levels are expected to unlock:", "Todavía no está en el juego. Se espera que los niveles desbloqueen:"),
    "rd_level": L("Level", "Nivel"), "rd_unlock": L("Unlock", "Desbloquea"),
    "rd_plans": [(5, L("the lock window drawn on the dial, numbers on the meter", "la ventana de enganche dibujada en el dial, números en el medidor")),
                 (10, L("SCAN: jump to the next station", "SCAN: saltar a la próxima estación")),
                 (15, L("the RELAY band (with an RX-2 from Relay Nine)", "la banda RELAY (con un RX-2 de Relay Nine)")),
                 (20, L("a decoder for tone bursts and number groups", "un decodificador de pulsos y grupos de números")),
                 (30, L("a direction finder for fox hunts", "un radiogoniómetro para cacerías de señal")),
                 (40, L("the DEEP band", "la banda DEEP")),
                 (50, L("a transmitting licence", "una licencia para transmitir"))],
    "rd_plan_more": L("More Radio XP is planned too: clean locks, hidden beacons, decoded messages and contacts with other operators.",
                      "También hay más XP de Radio planeada: enganches limpios, balizas escondidas, mensajes decodificados y contactos con otros operadores."),
}
W.update(TX)

MECH_NEW = {"party": "m_party", "drones": "m_drones", "houses": "m_houses", "excavations": "m_excavations", "contracts": "m_contracts",
            "trading": "m_trading", "food": "m_food", "reading-logs": "m_logs", "ammunition": "m_ammo", "batteries": "m_batteries",
            "assay": "m_assay", "radio": "m_radio"}
K.MECH.update(MECH_NEW)


def lst(key, lang, **kw):
    return [x.format(**kw) if kw else x for x in TX[key][lang]]


def mech(lang, slug, lead_key, body, box=""):
    return K.mech_article(lang, slug, t(lead_key, lang), body, box)


def drop_sources(item_id, lang):
    rows = sorted(K.DROPPED.get(item_id, []), key=lambda x: -x[1])
    return ", ".join(f"{lk(m)} ({pct(ch, lang)})" for m, ch, _a, _b in rows)


# --- Comercio --------------------------------------------------------------------------------------------------------
def shop_services(npc, sh, lang):
    out = []
    rc = sh.get("recharge")
    if rc:
        out.append(f'{t("tr_recharge", lang, price=n(rc["price"], lang), q=n(rc.get("reagent_quantity", 1), lang), reagent=lk(rc["reagent"]))} · {mlink("batteries", lang, "recharge")}')
    for v in sh.get("vehicles", []):
        name = VEH.get(v["vehicle"], {}).get("display_name", v["vehicle"])
        out.append(f'{e(t("tr_vehicle", lang, v=name, price=n(v["buy"], lang)))} · {mlink("vehicles", lang, "bike-shop")}')
    if sh.get("crane"):
        out.append(f'{e(t("tr_crane", lang, p=pct(sh["crane"]["fraction"], lang)))}')
    for pr in sh.get("property", []):
        name = HOUSES.get(pr["id"], {}).get("name") or next((u["name"] for h in HOUSES.values() for k, u in h.get("upgrades", {}).items() if k == pr["id"]), pr["id"])
        out.append(f'{e(t("tr_property", lang, what=name, price=n(pr["buy"], lang)))} · {mlink("houses", lang)}')
    return out


def goods_table(sh, lang, npc=None):
    rows = [[ilink(g["item"]), buy_cell(npc, g["item"], g.get("buy"), lang), price(g.get("sell"), lang),
             n(g["stock"], lang) if g.get("stock") else (e(t("mx_unlimited", lang)) if g.get("buy") is not None else "—")] for g in sh.get("goods", [])]
    if not rows:
        return ""
    return table([(t("mx_item", lang), "text"), (t("mx_buy", lang), "num"), (t("mx_sell", lang), "num"), (t("mx_stock", lang), "num")], rows, sortable=False)


def page_trading(lang):
    body = sec("how", t("mx_how", lang), steps([e(x) for x in lst("tr_rules", lang)]) + f'<p class="note">{e(t("mx_provisional", lang))}</p>')
    blocks = ""
    for npc, sh in sorted(SHOPS.items(), key=lambda kv: (PEOPLE.get(kv[0], {}).get("zone") or "", PEOPLE.get(kv[0], {}).get("name", kv[0]))):
        p = PEOPLE.get(npc, {})
        role = f' <small>{e(p.get("role", ""))}</small>' if p.get("role") else ""
        svc = shop_services(npc, sh, lang)
        inner = goods_table(sh, lang, npc) + (ul(svc) if svc else "")
        if not sh.get("goods") and not svc:
            inner = f'<p>{e(t("tr_no_goods", lang))}</p>'
        blocks += f'<article class="wk-skill" id="{e(npc.split(".")[-1].replace("_", "-"))}"><h3>{lk(npc)}{role}</h3><p class="wk-sub">{where(npc, lang)}</p>{inner}</article>'
    body += sec("traders", t("tr_traders", lang), blocks)
    svc = []
    for npc, sh in SHOPS.items():
        for x in shop_services(npc, sh, lang):
            svc.append(f"{lk(npc)}: {x}")
    vdi = [f'{lk(npc)}: {ilink(g["item"])} · {mlink("excavations", lang)}' for npc, sh in SHOPS.items() for g in sh.get("goods", []) if item_cat(g["item"]) == "service"]
    body += sec("services", t("tr_services", lang), f'<p>{e(t("tr_services_lead", lang))}</p>' + ul(svc + vdi))
    body += seealso(lang, [f'<a href="currency.html">{e(t("m_currency", lang))}</a>', mlink("batteries", lang), mlink("food", lang), mlink("vehicles", lang),
                           mlink("houses", lang), mlink("excavations", lang), lk("zone.dustline")])
    return mech(lang, "trading", "tr_lead", body)


def item_trade_section(it, lang):
    """Seccion "Lo compran y venden" de la ficha de un objeto."""
    rows = [[lk(npc), where(npc, lang), buy_cell(npc, it["id"], b, lang), price(s, lang), n(st, lang) if st else ("—" if b is None else e(t("mx_unlimited", lang)))]
            for npc, b, s, st in shop_rows_for(it["id"])]
    if not rows:
        return ""
    return sec("traders", t("mx_traders_t", lang), table([(t("mx_trader", lang), "text"), (t("mx_where", lang), "text"), (t("mx_buy", lang), "num"),
                                                          (t("mx_sell", lang), "num"), (t("mx_stock", lang), "num")], rows, sortable=False)
               + f'<p class="wk-sub">{mlink("trading", lang)}</p>')


def person_trade_section(p, lang):
    sh = SHOPS.get(p["id"])
    if not sh:
        return ""
    svc = shop_services(p["id"], sh, lang)
    return sec("trades", t("mx_trades", lang), goods_table(sh, lang, p["id"]) + (ul(svc) if svc else "") + f'<p class="wk-sub">{mlink("trading", lang)}</p>')


def item_mech_links(it, lang):
    """Enlaces a mecanicas para "Ver tambien" de un objeto."""
    cat = item_cat(it["id"])
    out = {"drone": ["drones", "batteries"], "food": ["food"], "log": ["reading-logs"], "contract": ["contracts"], "service": ["excavations"],
           "ammunition": ["ammunition"], "battery": ["batteries"], "light": ["batteries"]}.get(cat, [])
    if it.get("weapon_type") == "ranged" or it.get("weapon_family") == "skill.blades":
        out.append("ammunition")
    if it["id"] == "item.container.document_case":
        out.append("reading-logs")
    if shop_rows_for(it["id"]):
        out.append("trading")
    return [mlink(s, lang) for s in dict.fromkeys(out)]


# --- Comida ----------------------------------------------------------------------------------------------------------
def page_food(lang):
    rows = []
    for it in sorted(ITEMS.values(), key=lambda i: i["display_name"]):
        p = it.get("properties", {})
        if item_cat(it["id"]) not in ("food", "consumable") or not p.get("heal_amount"):
            continue
        secs_ = p.get("heal_seconds", 0)
        buy = min((b for _n, b, _s, _st in shop_rows_for(it["id"]) if b is not None), default=None)
        rows.append([ilink(it["id"]), "+" + n(p["heal_amount"], lang), (n(secs_, lang) + " s") if secs_ else e(t("food_instant", lang)),
                     n(p["heal_amount"] / secs_, lang, 1) if secs_ else "—", price(buy, lang), n(buy / p["heal_amount"] * 10, lang, 1) if buy else "—",
                     n(p.get("stack_size", 1), lang), n(it.get("weight", 0), lang) + " kg"])
    body = sec("table", t("food_t", lang), table([(t("mx_item", lang), "text"), (t("food_heal", lang), "num"), (t("food_time", lang), "text"),
                                                   (t("food_rate", lang), "num"), (t("mx_price", lang), "num"), (t("food_cost_hp", lang), "num"),
                                                   (t("stack", lang), "num"), (t("weight", lang), "num")], rows))
    body += sec("rules", t("mx_rules", lang), ul([e(x) for x in lst("food_rules", lang)]))
    food = [it["id"] for it in ITEMS.values() if item_cat(it["id"]) == "food"]
    sellers = sorted({npc for f in food for npc, b, _s, _st in shop_rows_for(f) if b is not None})
    body += seealso(lang, [lk(x) for x in food] + [lk(s) for s in sellers] + [lk("item.consumable.health_capsule"), mlink("trading", lang)])
    return mech(lang, "food", "food_lead", body)


# --- Registros de lectura ----------------------------------------------------------------------------------------
def page_logs(lang):
    body = sec("how", t("mx_how", lang), ul([e(x) for x in lst("logs_rules", lang)]))
    rows = []
    for it in sorted(ITEMS.values(), key=lambda i: i["display_name"]):
        if item_cat(it["id"]) != "log":
            continue
        lg = it.get("log", {})
        found = []
        for kind, a, _q, _x in K.FOUND.get(it["id"], []):
            if kind == "crate":
                zones = [x[1] for x in K.FOUND.get(a, []) if x[0] == "placed"]
                found.append(lk(a) + (" · " + ", ".join(dict.fromkeys(lk(z) for z in zones)) if zones else ""))
            elif kind in ("placed", "ground"):
                found.append(lk(a))
        # Estuches colocados que nombran su registro en el propio registro de la entidad.
        for en in K.REGION.get("entities", []):
            if it["id"] in (en.get("crate_loot") or []):
                found.append(lk(en["content_id"]) + " · " + lk(en["zone_id"]))
        langs = "EN" + (" · ES" if lg.get("text_es") else "")
        rows.append([ilink(it["id"]), f'<span class="wk-sign">{e(lg.get("title", ""))}</span>', "<br>".join(dict.fromkeys(found)) or "—", langs])
    body += sec("cases", t("logs_cases", lang), f'<p>{e(t("logs_cases_lead", lang))}</p>'
                + table([(t("mx_item", lang), "text"), (t("logs_title", lang), "text"), (t("logs_found", lang), "text"), (t("logs_lang", lang), "text")], rows, sortable=False, cls="wrap-cells"))
    body += seealso(lang, [lk("item.container.document_case"), f'<a href="quests.html">{e(t("quests", lang))}</a>'])
    return mech(lang, "reading-logs", "logs_lead", body)


# --- Municion y armas de energia ------------------------------------------------------------------------------------
def weapon_family(w):
    a = ITEMS.get(w.get("ammo_item_id") or "", {})
    if w.get("properties", {}).get("energy_per_shot"):
        return "energy"
    return a.get("ammo_family", "rounds") if a else None


def ammo_effect(a, lang):
    p = a.get("properties", {})
    out = []
    if p.get("poison_per_second"):
        out.append(t("eff_poison", lang, p=n(p["poison_per_second"], lang), s=n(p["poison_seconds"], lang), tot=n(p["poison_per_second"] * p["poison_seconds"], lang)))
    if p.get("ally_heal") or p.get("heal_ally") or p.get("heal_amount"):
        out.append(t("eff_heal", lang, h=n(p.get("ally_heal") or p.get("heal_ally") or p.get("heal_amount"), lang)))
    if p.get("surge_heal"):
        out[-1:] = [(out[-1] if out else "") + t("eff_area", lang, r=n(p.get("surge_radius", 6), lang), h=n(p["surge_heal"], lang))]
    return "; ".join(out) or t("eff_dmg", lang)


def page_ammo(lang):
    body = sec("how", t("mx_how", lang), ul([e(x) for x in lst("ammo_rules", lang)]))
    ranged = [w for w in ITEMS.values() if w.get("weapon_type") == "ranged" and not w.get("planned")]
    rows = []
    for fam in ("rounds", "spores", "synapse"):
        ammo = [a for a in ITEMS.values() if item_cat(a["id"]) == "ammunition" and a.get("ammo_family", "rounds") == fam]
        ws = [w for w in ranged if weapon_family(w) == fam]
        for i, a in enumerate(ammo):
            rows.append([e(t("fam_" + fam, lang)) if i == 0 else "", ", ".join(lk(w["id"]) for w in ws) if i == 0 else "", ilink(a["id"]),
                         "×" + n(a.get("properties", {}).get("ammo_multiplier", 1), lang), e(ammo_effect(a, lang))])
    ew = [w for w in ranged if weapon_family(w) == "energy"]
    cap = ITEMS.get(CELL_ID, {}).get("properties", {}).get("battery_capacity", 100)
    if ew:
        cost = ew[0]["properties"]["energy_per_shot"]
        rows.append([e(t("fam_energy", lang)), ", ".join(lk(w["id"]) for w in ew), lk(CELL_ID), "—", e(t("per_shot_v", lang, v=n(cost, lang)))])
    # Motosierras de La Forja (2026-10-24): queman combustible de un bidon por corte.
    fw = sorted([w for w in ITEMS.values() if w.get("weapon_type") == "melee" and w.get("properties", {}).get("fuel_per_attack", 0) > 0 and not w.get("planned")],
                key=lambda w: w["properties"]["fuel_per_attack"])
    if fw and "item.fuel.gas_can" in ITEMS:
        rows.append([e(t("fam_fuel", lang)), ", ".join(lk(w["id"]) for w in fw), lk("item.fuel.gas_can"), "—",
                     e(" · ".join(f'{w["display_name"]} {t("per_cut_l", lang, v=n(w["properties"]["fuel_per_attack"], lang))}' for w in fw))])
    body += sec("families", t("ammo_fams", lang), table([(t("ammo_family", lang), "text"), (t("ammo_weapons", lang), "text"), (t("ammo", lang), "text"),
                                                         (t("ammo_mult", lang), "num"), (t("ammo_effect", lang), "text")], rows, sortable=False, cls="wrap-cells"))
    body += sec("spores", t("spores_t", lang), f'<p>{e(t("spores_p", lang))}</p>')
    body += sec("synapse", t("synapse_t", lang), f'<p>{e(t("synapse_p", lang))}</p>')
    if ew:
        cost = ew[0]["properties"]["energy_per_shot"]
        erows = [[ilink(w["id"]), n(w["properties"]["energy_per_shot"], lang), n(math.floor(cap / w["properties"]["energy_per_shot"]), lang),
                  n(K.base_damage(w), lang), n(w["properties"].get("attack_interval", 1), lang) + " s"] for w in ew]
        body += sec("energy", t("energy_t", lang), f'<p>{e(t("energy_p", lang, c=n(cost, lang), cap=n(cap, lang), s=n(math.floor(cap / cost), lang)))}</p>'
                    + table([(t("ammo_weapons", lang), "text"), (t("per_shot", lang), "num"), (t("shots_cell", lang), "num"), (t("damage", lang), "num"),
                             (t("interval", lang), "num")], erows, sortable=False) + f'<p class="wk-sub">{mlink("batteries", lang)}</p>')
    blades = [w for w in ITEMS.values() if w.get("weapon_family") == "skill.blades" and not w.get("planned")]
    body += sec("executions", t("exec_t", lang), f'<p>{e(t("exec_p", lang, p=pct(C("EXECUTE_HEALTH_RATIO", 0.25), lang), ws=short_blades()))}</p>'
                + '<p class="wk-see">' + " · ".join(lk(w["id"]) for w in blades) + "</p>")
    sellers = sorted({npc for a in ITEMS.values() if item_cat(a["id"]) == "ammunition" for npc, b, _s, _st in shop_rows_for(a["id"]) if b is not None})
    body += seealso(lang, [lk(s) for s in sellers] + [mlink("trading", lang), f'<a href="skills.html">{e(t("m_skills", lang))}</a>', f'<a href="../items.html#ammunition">{e(t("gear", lang))}</a>'])
    return mech(lang, "ammunition", "ammo_lead", body)


def short_blades():
    """The Short Blades weapons, from the data (2026-12-30: the list was hand-written and missed three)."""
    return ", ".join(sorted(i["display_name"] for i in ITEMS.values() if i.get("weapon_family") == "skill.blades"
                            and i.get("equipment_slot") == "primary_weapon" and not i.get("planned")))


def execution_section(it, lang):
    if it.get("weapon_family") != "skill.blades":
        return ""
    return sec("executions", t("exec_t", lang), f'<p>{e(t("exec_p", lang, p=pct(C("EXECUTE_HEALTH_RATIO", 0.25), lang), ws=short_blades()))}</p>')


# --- Baterias ------------------------------------------------------------------------------------------------------
# 2026-11-03 (juego 2026-10-27 a 11-02, docs/design/ENERGY.md; 0.10.0: un nucleo para todos): reserva por nivel, rangos I-VI con variantes,
# goteo natural, repuestos del menos cargado al mas cargado, carga rapida como pocion de mana, eficiencia por habilidad.
STANDARD_CELLS = ["item.battery.provisional_relay_cell", "item.battery.cell_ii", "item.battery.cell_iii",
                  "item.battery.canister_iv", "item.battery.canister_v", "item.battery.canister_vi"]
ROMAN = ["I", "II", "III", "IV", "V", "VI"]


def battery_items():
    return sorted((i for i in ITEMS.values() if i.get("equipment_slot") == "battery" and not i.get("planned")),
                  key=lambda i: (int(i.get("gear_tier") or 1), i["id"] not in STANDARD_CELLS, -i["properties"].get("battery_capacity", 0)))


def battery_trait(it, lang):
    p = it.get("properties", {})
    tier = int(it.get("gear_tier") or 1)
    std = 100 * C("TIER_CAPACITY_STEP", 1.3) ** (tier - 1)
    if p.get("trickle_bonus") or p.get("combat_trickle"):
        return t("bat_tr_quick", lang)
    if p.get("hit_shielding"):
        return t("bat_tr_stable", lang)
    if p.get("battery_capacity", 0) > std * 1.1:
        return t("bat_tr_bulk", lang)
    return t("bat_tr_std", lang)


def battery_sources(iid, lang):
    out = []
    for npc, buy, _sell, _st in shop_rows_for(iid):
        if buy is not None:
            out.append(f"{lk(npc)} ({price(buy, lang)})")
    for kind, a, q, extra in K.FOUND.get(iid, []):
        if kind == "crate":
            out.append(lk(a))
        elif kind == "cache":
            out.append(f'<a href="excavations.html#caches">{e(t("bat_caches", lang))}</a> ({e(t("bat_tier", lang))} {K.cache_tiers(extra, lang)}, {pct(q, lang)})')
    for m, ch, _a, _b in sorted(K.DROPPED.get(iid, []), key=lambda x: -x[1]):
        out.append(f"{lk(m)} ({pct(ch, lang)})")
    return ", ".join(dict.fromkeys(out)) or "—"


def page_batteries(lang):
    cell = ITEMS.get(CELL_ID, {})
    cap = cell.get("properties", {}).get("battery_capacity", 100)
    growth = C("LEVEL_GROWTH", 0.015)
    gates = K.G.RPG.get("GEAR_TIER_MIN_LEVELS", [1, 8, 15, 22, 29, 36])
    # La reserva: nucleo del operador x nivel x celda (0.10.0: el mismo nucleo para todos).
    core = C("OPERATOR_CORE", 110.0)
    chips = [cid for cid in K.OP.CHIP_IDS if cid in ITEMS]
    rows_p = []
    for tier, cid in enumerate(STANDARD_CELLS):
        it = ITEMS.get(cid)
        if not it:
            continue
        rating = it["properties"]["battery_capacity"]
        for lv in ([gates[tier]] if tier < 5 else [gates[tier], 100]):
            rows_p.append([f"T{tier + 1}", ilink(cid), n(rating, lang), n(lv, lang), n(round(core * (1 + growth * (lv - 1)) * rating / 100), lang)])
    body = sec("pool", t("bat_pool_t", lang), f'<p>{e(t("bat_pool", lang, g=pct(growth, lang, 1), core=n(int(core), lang)))}</p><h3>{e(t("bat_pool_tbl", lang))}</h3>'
               + table([(t("tier", lang), "text"), (t("bat_cell", lang), "text"), (t("bat_rating", lang), "num"), (t("level", lang), "num"),
                        (t("bat_max", lang), "num")], rows_p, sortable=False))
    # Rangos y variantes.
    q, qb = C("QUICK_CHARGE_FRACTION", 0.3), C("QUICK_CHARGE_FRACTION", 0.3) + 0.05
    rows_t = []
    for it in battery_items():
        tier = int(it.get("gear_tier") or 1)
        rows_t.append([f"T{tier}", ilink(it["id"]), n(it["properties"]["battery_capacity"], lang), n(it.get("weight", 1), lang) + " kg",
                       e(battery_trait(it, lang)), n(gates[min(tier, len(gates)) - 1], lang), battery_sources(it["id"], lang)])
    body += sec("tiers", t("bat_tiers_t", lang), f'<p>{e(t("bat_tiers", lang, step=pct(C("TIER_CAPACITY_STEP", 1.3) - 1, lang)))}</p>'
                + ul([e(x) for x in lst("bat_traits", lang, q=pct(q, lang), qb=pct(qb, lang))])
                + table([(t("tier", lang), "text"), (t("bat_cell", lang), "text"), (t("bat_rating", lang), "num"), (t("weight", lang), "num"),
                         (t("bat_trait", lang), "text"), (t("level", lang), "num"), (t("where", lang), "text")], rows_t, cls="wrap-cells")
                + f'<p class="note">{e(t("bat_where_note", lang))}</p>')
    # Que la consume (celda I, nivel 1, habilidad 1).
    rows = []
    for it in sorted(ITEMS.values(), key=lambda i: i["display_name"]):
        p = it.get("properties", {})
        if it.get("planned"):
            continue
        if p.get("light_energy_per_second"):
            v = p["light_energy_per_second"]
            rows.append([ilink(it["id"]), e(t("per_s", lang, v=n(v, lang))), "≈ " + n(cap / v / 60, lang, 1) + " min"])
        elif it.get("drone"):
            v = it["drone"]["energy_per_second"]
            rows.append([ilink(it["id"]), e(t("per_s", lang, v=n(v, lang))), "≈ " + n(cap / v / 60, lang, 1) + " min"])
        elif p.get("energy_per_shot"):
            v = p["energy_per_shot"]
            rows.append([ilink(it["id"]), e(t("per_shot_v", lang, v=n(v, lang))), n(math.floor(cap / v), lang) + " " + t("shots_cell", lang).lower()])
    costs = K.G.COMBAT.get("POWER_ENERGY_COSTS", {})
    names = K.G.COMBAT.get("NAMES", {})
    for cid in chips:
        aid = K.OP.CHIPS[cid]["power"]
        base = costs.get(aid, K.G.COMBAT.get("ABILITY_ENERGY_COST", 15))
        rows.append([f'{e(t("bat_power", lang))}: <b>{e(names.get(aid, aid))}</b> ({K.chip_chip(cid, lang)})', e(t("per_use", lang, v=n(base, lang))),
                     n(math.floor(core / base), lang) + "×"])
    dash = K.G.COMBAT.get("DASH_ENERGY_COST", 6)
    rows.append([e(t("bat_dash", lang)), e(t("per_use", lang, v=n(dash, lang))), n(math.floor(cap / dash), lang) + "×"])
    body += sec("drains", t("bat_drains", lang), table([(t("bat_source", lang), "text"), (t("bat_cost", lang), "text"), (t("bat_lasts", lang), "text")], rows, sortable=False)
                + f'<p class="note">{e(t("bat_costs_note", lang))}</p>')
    body += sec("regen", t("bat_regen_t", lang), ul([e(x) for x in lst("bat_regen", lang, feed=pct(C("FEED_FRACTION", 0.008), lang, 1),
                                                                         trickle=pct(C("TRICKLE_FRACTION", 0.002), lang, 1), drain=pct(C("HIT_DRAIN", 0.15), lang))]))
    body += sec("quick-charge", t("bat_quick_t", lang), ul([e(x) for x in lst("bat_quick", lang, q=pct(q, lang), qb=pct(qb, lang),
                                                                             ex=n(C("QUICK_CHARGE_EXHAUST", 1.5), lang))]))
    rows_e = [[K.chip_chip(cid, lang), ", ".join(e(FAMILIES.get(sk, {}).get(lang, sk)) for sk in ITEMS[cid].get("chip", {}).get("key_skills", []))] for cid in chips]
    body += sec("efficiency", t("bat_eff_t", lang), f'<p>{e(t("bat_eff", lang, mx=pct(C("MAX_EFFICIENCY", 0.2), lang), sk=n(C("EFFICIENCY_FULL_SKILL", 70), lang)))}</p>'
                + table([(t("chip_col", lang), "text"), (t("bat_key_skills", lang), "text")], rows_e, sortable=False)
                + f'<p class="wk-sub"><a href="skills.html">{e(t("m_skills", lang))}</a></p>')
    rc_npc, rc = next(((k, v["recharge"]) for k, v in SHOPS.items() if v.get("recharge")), (None, None))
    if rc:
        txt = t("bat_recharge", lang, who=lk(rc_npc), empty=pct(rc.get("empty_below", 0.05), lang), price=n(rc["price"], lang),
                q=n(rc.get("reagent_quantity", 1), lang), reagent=lk(rc["reagent"]))
        new = next(((npc, b) for npc, b, _s, _st in shop_rows_for(CELL_ID) if b is not None), None)
        extra = f'<p>{t("bat_buy", lang, price=n(new[1], lang), who=lk(new[0]))}</p>' if new else ""
        src = drop_sources(rc["reagent"], lang)
        body += sec("recharge", t("bat_recharge_t", lang), f'<p>{txt}</p>{extra}'
                    + (f'<p><b>{e(t("lumenita_src", lang))}:</b> {src}</p>' if src else "") + f'<p class="note">{e(t("mx_provisional", lang))}</p>')
    body += sec("vdi", t("m_excavations", lang), f'<p>{e(t("bat_vdi", lang))} {mlink("excavations", lang, "reserves")}</p>')
    box = infobox(cell.get("display_name", "Battery Cell I"), img(CELL_ID), [(t("capacity", lang), n(cap, lang) + " " + t("energy", lang).lower()),
                                                                           (t("weight", lang), n(cell.get("weight", 1), lang) + " kg"), ("ID", f"<code>{CELL_ID}</code>")])
    body += seealso(lang, [lk(CELL_ID), mlink("ammunition", lang, "energy"), mlink("drones", lang), mlink("trading", lang), mlink("excavations", lang, "caches")])
    return mech(lang, "batteries", "bat_lead", body, box)


# --- Grupo ---------------------------------------------------------------------------------------------------------
def page_party(lang):
    rr, sr, inv = C("INVITE_RANGE", 40), C("SHARE_RANGE", 30), C("INVITE_SECONDS", 60)  # sin tope de miembros desde 2026-12-26
    body = sec("play", t("mx_play", lang), ul([e(x) for x in lst("party_play", lang, stop=n(2.2, lang), s=n(inv, lang))]) + f'<p class="wk-sub">{e(t("callsign_note", lang))}</p>')
    body += sec("rules", t("mx_rules", lang), ul([e(x) for x in lst("party_rules", lang, r=n(rr, lang), share=n(sr, lang))]))
    xp, lv = 300, (12, 15, 17)
    ex = (f'<p>{e(t("party_ex_lead", lang, xp=n(xp, lang), a=lv[0], b=lv[1], c=lv[2]))}</p><p class="eq">{e(t("party_ex_ok", lang, lo=lv[0], hi=lv[2], lim=n(max(lv) * 2 / 3, lang, 1), each=n(xp // 3, lang)))}</p>'
          f'<p>{e(t("party_ex_no", lang, a=9, b=17, lim=n(17 * 2 / 3, lang, 1)))}</p>')
    body += sec("shared-xp", t("party_xp_t", lang), f'<p>{e(t("party_xp", lang, r=n(sr, lang)))}</p><h3>{e(t("party_ex", lang))}</h3>' + ex)
    body += sec("locator", t("party_loc_t", lang), ul([e(x) for x in lst("party_loc", lang)]))
    box = infobox(t("m_party", lang), '<span class="wk-icon wk-ph">⬡</span>', [(t("pa_size", lang), e(t("pa_nolimit", lang))), ("Invite" if lang == "en" else "Invitación", f"{n(rr, lang)} m · {n(inv, lang)} s"),
                                                                              ("Shared XP" if lang == "en" else "XP compartida", f"{n(sr, lang)} m · 2/3")])
    body += seealso(lang, [f'<a href="experience.html">{e(t("m_experience", lang))}</a>', mlink("drones", lang, "pilot"), mlink("excavations", lang)])
    return mech(lang, "party", "party_lead", body, box)


# --- Drones --------------------------------------------------------------------------------------------------------
def drone_stats(d, lang):
    f = d["function"]
    if f == "light":
        return t("st_lamp", lang, r=n(d.get("light_radius", 10), lang))
    if f == "assault":
        return t("st_gun", lang, d=n(d.get("damage", 6), lang), m=n(d.get("max_damage", 9), lang), i=n(d.get("fire_interval", d.get("attack_interval", 1.4)), lang),
                 rg=n(d.get("range", d.get("attack_range", 9)), lang))
    if f == "scan":
        return t("st_scan", lang, sp=n(d["speed"], lang), cr=n(d["control_range"], lang), sr=n(d["scan_radius"], lang))
    return t("st_blast", lang, sp=n(d["speed"], lang), cr=n(d["control_range"], lang), br=n(d["blast_radius"], lang), d=n(d["damage"], lang), m=n(d["max_damage"], lang))


def page_drones(lang):
    body = sec("rules", t("mx_rules", lang), ul([e(x) for x in lst("dr_rules", lang, s=n(C("MIN_LAUNCH_SECONDS", 5), lang))]))
    rows = []
    order = {"light": 0, "assault": 1, "scan": 2, "kamikaze": 3}
    for it in sorted([i for i in ITEMS.values() if i.get("drone")], key=lambda i: (order.get(i["drone"]["function"], 9), i["drone"].get("energy_per_second", 0))):
        d = it["drone"]
        tech = (it.get("requirements") or {}).get("minimum_skills", {}).get("skill.tech")
        buy = min((b for _n, b, _s, _st in shop_rows_for(it["id"]) if b is not None), default=None)
        dur = d.get("duration", 0)
        rows.append([ilink(it["id"]), e(t("fn_" + d["function"], lang)), price(buy, lang), n(tech, lang) if tech else "—",
                     n(d["energy_per_second"], lang) + " E/s", f"{int(dur // 60)}:{int(dur % 60):02d}", e(drone_stats(d, lang)), n(it.get("weight", 0), lang) + " kg"])
    body += sec("table", t("dr_table", lang), table([(t("name", lang), "text"), (t("dr_fn", lang), "text"), (t("mx_price", lang), "num"), (t("dr_tech", lang), "num"),
                                                     (t("dr_drain", lang), "num"), (t("dr_flight", lang), "text"), (t("dr_stats", lang), "text"), (t("weight", lang), "num")], rows, cls="wrap-cells")
                + f'<p class="wk-sub">{e(t("dr_where", lang))} {e(t("mx_provisional", lang))}</p>')
    af, kf = C("ASSAULT_TIER_FACTOR", {"elite": 0.6, "boss": 0.35}), C("KAMIKAZE_TIER_FACTOR", {"elite": 0.45, "boss": 0.15})
    body += sec("follow", t("dr_follow_t", lang), ul([e(x) for x in lst("dr_follow", lang, m=n(C("TARGET_MEMORY", 8), lang), cap=n(C("ASSAULT_HARD_DAMAGE_CAP", 15), lang),
                                                                         el=n(af["elite"], lang), bo=n(af["boss"], lang))]))
    body += sec("pilot", t("dr_pilot_t", lang), ul([e(x) for x in lst("dr_pilot", lang, edge=pct(C("BLAST_EDGE_FACTOR", 0.4), lang), cap=n(C("KAMIKAZE_HARD_DAMAGE_CAP", 90), lang),
                                                                       el=n(kf["elite"], lang), bo=n(kf["boss"], lang))]))
    body += seealso(lang, [lk("npc.dustline_weapons_merchant"), mlink("batteries", lang), mlink("party", lang), mlink("ammunition", lang), lk("zone.relay_nine")])
    return mech(lang, "drones", "dr_lead", body)


# --- Casas ---------------------------------------------------------------------------------------------------------
def page_houses(lang):
    h = next(iter(HOUSES.values()), {})
    agent = next((npc for npc, sh in SHOPS.items() if sh.get("property")), "npc.dustline_house_agent")
    body = sec("play", t("mx_play", lang), ul([x for x in lst("ho_play", lang, agent=lk(agent))]))
    up = next(iter(h.get("upgrades", {}).values()), {"name": "261.6.66 Terminal"})
    body += sec("terminal", t("ho_terminal_t", lang), f'<p>{e(t("ho_terminal", lang, name=up["name"]))}</p><p class="wk-sub"><a href="computers.html">{e(t("m_computers", lang))}</a></p>')
    if h.get("fixtures"):
        body += sec("radio-records", t("ho_fix_t", lang), f'<p>{e(t("ho_radio", lang))}</p><p>{e(t("ho_records", lang))}</p>'
                    f'<p class="wk-sub"><a href="radio.html">{e(t("m_radio", lang))}</a> · <a href="reading-logs.html">{e(t("m_logs", lang))}</a></p>')
    mounts = h.get("mounts", [])
    body += sec("mounts", t("ho_mounts_t", lang), f'<p>{e(t("ho_mounts", lang, n=n(len(mounts), lang)))}</p>'
                + ul([f'<span class="wk-sign">{e(m["label"])}</span>' for m in mounts]))
    prices = []
    for pr in SHOPS.get(agent, {}).get("property", []):
        name = HOUSES.get(pr["id"], {}).get("name") or next((u["name"] for hh in HOUSES.values() for k, u in hh.get("upgrades", {}).items() if k == pr["id"]), pr["id"])
        prices.append([e(name), price(pr["buy"], lang)])
    body += sec("prices", t("ho_prices", lang), table([(t("mx_item", lang), "text"), (t("mx_price", lang), "num")], prices, sortable=False) + f'<p class="note">{e(t("mx_provisional", lang))}</p>')
    rows = [(t("zone", lang), lk("zone.dustline")), (t("mx_trader", lang), lk(agent)), (t("ho_mounts_t", lang), n(len(mounts), lang)),
            ("ID", f'<code>{e(next(iter(HOUSES), ""))}</code>')]
    box = infobox(h.get("name", "House"), '<span class="wk-icon wk-ph">⌂</span>', rows)
    body += seealso(lang, [lk(agent), lk("zone.dustline"), f'<a href="computers.html">{e(t("m_computers", lang))}</a>', f'<a href="death.html">{e(t("m_death", lang))}</a>'])
    return mech(lang, "houses", "ho_lead", body, box)


# --- Excavaciones --------------------------------------------------------------------------------------------------
def page_excavations(lang):
    svc = "item.service.expedition_service"
    agent, pr = next(((npc, g["buy"]) for npc, sh in SHOPS.items() for g in sh.get("goods", []) if g["item"] == svc), ("npc.dustline_vdi_agent", 10000))
    quest = next((q["id"] for q in QUESTS if q.get("giver") == agent), None)
    body = sec("play", t("mx_play", lang), steps(lst("ex_play", lang, agent=lk(agent), price=n(pr, lang), quest=lk(quest) if quest else "—",
                                                       ahead=n(C("CALL_OUT_AHEAD", 13), lang), sp=n(C("SITE_SPACING", 36), lang), drop=n(C("DROP_SECONDS", 6), lang))))
    body += sec("control-room", t("ex_room_t", lang), f'<p>{e(t("ex_room", lang))}</p><p>{e(t("ex_scanner", lang))}</p>'
                + shots_html([("shots/excavation_control_room", t("ex_room_shot1", lang)), ("shots/excavation_scanner", t("ex_room_shot2", lang))]))
    cmds = [[f'<code>{e(c)}</code>', e(d[lang].format(max=n(C("MAX_ROSTER", 8), lang)))] for c, d in TX["ex_cmds"]]
    body += sec("software", t("ex_soft_t", lang), table([(t("ex_cmd", lang), "text"), (t("ex_does", lang), "text")], cmds, sortable=False, cls="wrap-cells")
                + '<pre class="wk-term">vdi@drillship:~$ status\n&gt;&gt; VDI · SURFACE · ENERGY 40 / 600 · FUEL 10 / 120 L\nvdi@drillship:~$ connect 261.6.66\n… HOST CANNOT BE REACHED</pre>')
    e0, f0, ed, fd = C("START_ENERGY", 40), C("START_FUEL", 10), C("ENERGY_PER_DEPTH", 25), C("FUEL_PER_DEPTH", 6)
    txt = t("ex_res", lang, e0=n(e0, lang), f0=n(f0, lang), emax=n(C("ENERGY_MAX", 600), lang), fmax=n(C("FUEL_MAX", 120), lang),
            ed=n(ed, lang), fd=n(fd, lang), tr=n(C("TRANSIT_SECONDS", 5), lang), mx=n(C("MAX_FLOORS", 15), lang))
    crow = []
    for d in (1, 2, 3, 5, 10, int(C("MAX_FLOORS", 15))):
        cost_e, cost_f = sum(ed * k for k in range(1, d + 1)), sum(fd * k for k in range(1, d + 1))
        crow.append([f"−{d}", n(cost_e, lang), n(cost_f, lang) + " L"])
    body += sec("reserves", t("ex_res_t", lang), f"<p>{e(txt)}</p>" + f'<h3>{e(t("ex_cost", lang))}</h3>'
                + table([(t("ex_depth", lang), "text"), (t("energy", lang), "num"), (t("fuel", lang).split(" (")[0], "num")], crow, sortable=False)
                + f'<p class="wk-sub">{mlink("batteries", lang)} · <a href="fuel.html">{e(t("m_fuel", lang))}</a></p>')
    loot = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "excavation", "templates", "*.json"))):
        for entry in (json.load(open(f)).get("rewards") or {}).get("loot", []):
            qmin, qmax = entry.get("quantity", [1, 1])
            # 0.10.0: {"one_of": [...]} gives one item of the list at random (the power chips).
            what = ilink(entry["item"]) if entry.get("item") else (e(t("one_of_cell", lang)) + " " + ", ".join(lk(x) for x in entry.get("one_of", [])))
            loot.append((int(entry.get("min_tier", 1)), [what, K.cache_tiers((int(entry.get("min_tier", 1)), entry.get("max_tier")), lang),
                                                         pct(float(entry.get("chance", 1.0)), lang), K.rng(qmin, qmax, lang)]))
    if loot:
        body += sec("caches", t("ex_caches_t", lang), f'<p>{e(t("ex_caches", lang, mx=9))}</p>'
                    + table([(t("mx_item", lang), "text"), (t("ex_tiers", lang), "text"), (t("chance", lang), "num"), (t("quantity", lang), "text")],
                            [r for _k, r in sorted(loot, key=lambda x: x[0])], sortable=False)
                    + f'<p class="wk-sub">{mlink("batteries", lang, "tiers")}</p>')
    body += sec("persistence", t("mx_rules", lang), f'<p>{e(t("ex_persist", lang))}</p><p class="note">{e(t("ex_fixed", lang))} {lk("zone.excavation_c3")}</p><p class="note">{e(t("ex_site", lang))} {lk("zone.c3_site")}</p>')
    rows = [(t("mx_trader", lang), lk(agent)), (t("mx_price", lang), price(pr, lang)), (t("quests", lang), lk(quest) if quest else ""),
            ("Roster", n(C("MAX_ROSTER", 8), lang)), (t("ex_depth", lang), f"−1 … −{n(C('MAX_FLOORS', 15), lang)}"), ("ID", f"<code>{svc}</code>")]
    box = infobox(ITEMS.get(svc, {}).get("display_name", "Expedition Service"), K.model_viewer(svc, "Expedition Service") if K.has_model(svc) else img(svc), rows)
    body += seealso(lang, [lk(svc), lk(agent), lk(quest) if quest else "", lk("zone.frontier_road_east"), mlink("party", lang), '<a href="../world.html#map">' + e(t("world_map", lang)) + "</a>"])
    return mech(lang, "excavations", "ex_lead", body, box)


# --- Contratos -----------------------------------------------------------------------------------------------------
def page_contracts(lang):
    body = sec("how", t("mx_how", lang), steps([e(x) for x in lst("co_rules", lang)])
               + '<pre class="wk-term">bank@261.6.66:~$ insert drive\n&gt;&gt; DRIVE VERIFIED. CONTRACT PAYMENT OF 800 METAL CREDITED.</pre>')
    rows = []
    for q in QUESTS:
        drives = [g["item"] for st in q.get("steps", []) for g in (st.get("grant") or {}).get("items", []) if item_cat(g["item"]) == "contract"]
        drives += [ri["item"] for ri in q.get("reward_items", []) if item_cat(ri["item"]) == "contract"]  # bounties pay on completion (2026-12-25)
        if not drives:
            continue
        job = "; ".join(st.get("objective", "") for st in q["steps"][:-1])
        if lang == "es":
            job = "; ".join(K.QUEST_ES.get(q["id"], {}).get(st["id"], st.get("objective", "")) for st in q["steps"][:-1])
        val = sum(ITEMS[d]["properties"]["drive_value"] for d in drives if d in ITEMS)
        rows.append([lk(q["id"]), lk(q["giver"]), e(job), " + ".join(lk(d) for d in drives) + f" · ${n(val, lang)}", n(q.get("reward", {}).get("xp", 0), lang)])
    body += sec("list", t("co_list", lang), table([(t("quest", lang), "text"), (t("co_giver", lang), "text"), (t("co_job", lang), "text"), (t("co_pays", lang), "text"),
                                                   (t("xp", lang), "num")], rows, sortable=False, cls="wrap-cells"))
    drows = [[ilink(d["id"]), "$" + n(d["properties"]["drive_value"], lang), n(d.get("weight", 0), lang) + " kg", n(d["properties"].get("stack_size", 1), lang)]
             for d in sorted(ITEMS.values(), key=lambda d: d.get("properties", {}).get("drive_value", 0)) if item_cat(d["id"]) == "contract"]
    paid = {g for q in QUESTS for g in [x["item"] for st in q.get("steps", []) for x in (st.get("grant") or {}).get("items", [])] + [ri["item"] for ri in q.get("reward_items", [])]}
    unpaid = [d["id"] for d in ITEMS.values() if item_cat(d["id"]) == "contract" and d["id"] not in paid]
    body += sec("drives", t("co_drives", lang), table([(t("mx_item", lang), "text"), (t("co_value", lang), "num"), (t("weight", lang), "num"), (t("stack", lang), "num")], drows, sortable=False)
                + (f'<p class="wk-note">{t("co_unpaid", lang, d=", ".join(ilink(d) for d in unpaid))}</p>' if unpaid else ""))
    vq = next((q["id"] for q in QUESTS if q["id"] == "quest.vdi_expedition"), None)
    if vq:
        body += f'<p class="wk-note">{t("vdi_quest", lang, q=lk(vq))}</p>'
    body += seealso(lang, [f'<a href="currency.html#bank">{e(t("bank_t", lang))}</a>', f'<a href="quests.html">{e(t("quests", lang))}</a>', lk("npc.dustline_board_keeper"), mlink("excavations", lang)])
    return mech(lang, "contracts", "co_lead", body)


# --- Vehiculos (reemplaza la pagina de una sola moto, 2026-10-23) --------------------------------------------------
# --- Vehiculos (0.11.0, Vehicles v2): helpers compartidos por la pagina de mecanica y la ficha de cada moto ----------
def bike_shop():
    """(npc id, tienda) del taller de motos, precios de lista, stock y fraccion de la grua."""
    npc, shop = next(((k, v) for k, v in SHOPS.items() if v.get("vehicles")), (None, {}))
    return npc, shop, {g["vehicle"]: g["buy"] for g in shop.get("vehicles", [])}, {g["vehicle"]: g.get("stock") for g in shop.get("vehicles", [])}, shop.get("crane", {}).get("fraction")


def v_ptype(v):
    return v.get("power_type", "fuel")


def v_engine(v):
    # La hibrida con el motor quema fuel_per_meter + hybrid_extra_fuel_per_meter (VehicleRules, docs/VEHICLES.md "Hybrid").
    return round(v["fuel_per_meter"] + (v.get("hybrid_extra_fuel_per_meter", 0) if v_ptype(v) == "hybrid" else 0), 4)


def v_store(v, lang, start=False):
    bits = []
    if v_ptype(v) != "electric":
        bits.append(f'{n(v["starting_fuel"], lang)} / {n(v["max_fuel"], lang)} L' if start else f'{n(v["max_fuel"], lang)} L')
    if v_ptype(v) != "fuel":
        bits.append(f'{n(v["starting_charge"], lang)} / {n(v["max_charge"], lang)} kWh' if start else f'{n(v["max_charge"], lang)} kWh')
    return " + ".join(bits)


def v_use(v, lang):
    bits = []
    if v_ptype(v) != "fuel":
        bits.append(n(v["charge_per_meter"], lang) + " kWh")
    if v_ptype(v) != "electric":
        bits.append(n(v_engine(v), lang) + " L")
    return " · ".join(bits)


def v_reach_m(v):
    if v_ptype(v) == "fuel":
        m = v["max_fuel"] / v["fuel_per_meter"]
    elif v_ptype(v) == "electric":
        m = v["max_charge"] / v["charge_per_meter"]
    else:  # tanque en motor, mas la bateria llena y lo que el motor le devuelve
        d = v["max_fuel"] / v_engine(v)
        m = d + (v["max_charge"] + d * v.get("hybrid_charge_per_meter", 0)) / v["charge_per_meter"]
    return round(m / 10) * 10


def v_reach(v, lang):
    return "≈ " + n(v_reach_m(v), lang) + " m"


def v_link(v):
    return f'<a href="{rel(S.vehicle(v["id"]))}">{e(v["display_name"])}</a>'


def v_order():
    _npc, _shop, vprice, _stock, _frac = bike_shop()
    return sorted(VEHICLES, key=lambda v: (vprice.get(v["id"], 10 ** 9), v["id"]))


def v_power_list(v, lang):
    """Donde se carga esta moto: surtidores, postes, bidon, power pack, celda de repuesto."""
    pt = v_ptype(v)
    out = []
    if pt != "electric":
        cap = ITEMS.get("item.fuel.gas_can", {}).get("properties", {}).get("fuel_capacity", 20)
        out += [f'{lk(st["zone_id"])}: <b>{e(st["name"])}</b> · ${n(st["price_per_litre"], lang)}/L' for st in K.FUEL_STATIONS if "price_per_litre" in st]
        out.append(t("vp_can", lang, can=lk("item.fuel.gas_can"), l=n(cap, lang), m=n(round(cap / v_engine(v)), lang)))
    if pt != "fuel":
        out += [f'{lk(st["zone_id"])}: <b>{e(st["name"])}</b> · ${n(st["charge"]["price_per_kwh"], lang)}/kWh' for st in K.FUEL_STATIONS if st.get("charge")]
        pk = ITEMS.get("item.fuel.power_pack", {}).get("properties", {}).get("charge_capacity")
        if pk:
            out.append(t("vp_pack", lang, pack=lk("item.fuel.power_pack"), k=n(pk, lang), m=n(round(pk / v["charge_per_meter"]), lang)))
        out.append(t("vp_cell", lang, cell=lk(CELL_ID)))
    return out


def vehicle_page(v, lang):
    """Ficha de una moto (2026-12-26): cabecera con cifras, donde se compra, como se carga, llaves y las demas motos."""
    vid = v["id"]
    npc, shop, vprice, stock, frac = bike_shop()
    pt = v_ptype(v)
    cost = vprice.get(vid)
    crane = math.ceil(cost * frac) if frac and cost else None
    chips = [(e(t("pw_" + pt, lang)), "tier"), (e(t("ve_stock1", lang)), "soon") if stock.get(vid) == 1 else ("", ""),
             (e(t("ve_hold", lang)) + " · " + t("ve_hold_v", lang, c=n(v["cargo_cells"], lang), kg=n(v["cargo_max_kg"], lang)), "") if v.get("cargo_cells") else ("", "")]
    figs = [(t("vp_price", lang), "$" + n(cost, lang) if cost else "—", ""), (t("max_speed", lang), n(v["max_speed"], lang), "m/s"),
            (t("ve_range", lang), "≈ " + n(v_reach_m(v), lang), "m")]
    rows = [(t("ve_power", lang), e(t("pw_" + pt, lang))), (t("ve_store", lang), v_store(v, lang, True)), (t("ve_use", lang), v_use(v, lang)),
            (t("ve_range", lang), v_reach(v, lang)), (t("max_speed", lang), n(v["max_speed"], lang) + " m/s"), (t("accel", lang), n(v["acceleration"], lang)),
            (t("decel", lang), n(v["deceleration"], lang)), (t("turn", lang), n(v["turn_rate"], lang)), (t("vp_frame", lang), n(v["max_durability"], lang)),
            (t("ve_hold", lang), t("ve_hold_v", lang, c=n(v["cargo_cells"], lang), kg=n(v["cargo_max_kg"], lang)) if v.get("cargo_cells") else "—"),
            (t("seats", lang), n(v.get("seats", 1), lang)), (t("ve_price", lang), price(cost, lang)), (t("ve_crane", lang), price(crane, lang)),
            ("ID", f"<code>{e(vid)}</code>")]
    box = infobox(v["display_name"], "", rows, lang=lang)
    buy = [t("vp_buy", lang, who=lk(npc) if npc else "—", price=price(cost, lang))]
    if stock.get(vid) == 1:
        buy.append(e(t("vp_stock", lang)))
    buy += [e(t("vp_own", lang, max=n(C("MAX_OWNED", 4), lang), start=v_store(v, lang, True).replace(" / ", " of ") if lang == "en" else v_store(v, lang, True).replace(" / ", " de ")))]
    if crane:
        buy.append(e(t("vp_crane", lang, fee=price(crane, lang))))
    body = sec("buy", t("vp_buy_t", lang), ul(buy))
    pw = f'<p>{e(t("vp_pw_" + pt, lang))}</p>'
    if pt == "hybrid":
        pw += f'<p>{e(t("v_hybrid", lang, name=v["display_name"], r=pct(v.get("hybrid_resume_fraction", 0.5), lang)))}</p>'
    body += sec("power", t("vp_power_t", lang), pw + ul(v_power_list(v, lang)) + f'<p class="wk-sub">{e(t("vp_use", lang, low=pct(v.get("low_fuel_fraction", v.get("low_charge_fraction", 0.2)), lang)))}</p>')
    if v.get("cargo_cells"):
        body += sec("hold", t("ve_hold", lang), f'<p>{e(t("ve_hold_p", lang, name=v["display_name"], c=n(v["cargo_cells"], lang), kg=n(v["cargo_max_kg"], lang)))}</p>')
    body += sec("keys", t("ve_keys_t", lang), f'<p>{e(t("vp_keys", lang))} <a href="vehicles.html#keys">{e(t("vp_keys_more", lang))}</a></p>')
    others = [v_link(o) + f' <small>{price(vprice.get(o["id"]), lang)}</small>' for o in v_order() if o["id"] != vid]
    body += seealso(lang, [f'<a href="vehicles.html">{e(t("m_vehicles", lang))}</a>', f'<a href="fuel.html">{e(t("m_fuel", lang))}</a>'] + others)
    trail = [(t("mechanics", lang), "index.html#mechanics"), (t("m_vehicles", lang), "vehicles.html"), (v["display_name"], None)]
    kicker = e(t("m_vehicles", lang)) + " · " + e(t("pw_" + pt, lang))
    # Render de la moto (assets/img/vehicles, 2026-12-27); sin render, el panel de respaldo con el pictograma del mapa.
    art = img(vid, "wk-icon", 320) if K.vehicle_art(vid) else (
        '<span class="wk-icon wk-ph wk-ph-bike" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="5.5" cy="16" r="3.5"/><circle cx="18.5" cy="16" r="3.5"/><path d="M5.5 16 9 9h6l3.5 7M9 9 7.5 6H5M15 9l-1.5-3h3M12 16l3-7"/></svg></span>')
    return article(lang, trail, kicker, v["display_name"], e(t("vp_lead_" + pt, lang)), box, body, [("details", t("details", lang))] + secs_toc(body),
                   head=K.hero(art, chips, figs))


def page_vehicles(lang):
    shop_npc, shop, vprice, stock, frac = bike_shop()
    # 0.11.0 (Vehicles v2): siete motos a combustible, electricas o hibrida; una fila por moto, de la mas barata a la mas cara.
    order = v_order()
    rows = [[f'<span class="tn-in">{img(v["id"], "wk-ticon", 40)}<b id="{e(v["id"].split(".")[-1])}">{v_link(v)}</b></span>',
             price(vprice.get(v["id"]), lang) + (f' <small>{e(t("ve_stock1", lang))}</small>' if stock.get(v["id"]) == 1 else ""),
             e(t("pw_" + v_ptype(v), lang)), n(v["max_speed"], lang) + " m/s", v_store(v, lang, True), v_use(v, lang), v_reach(v, lang), n(v["max_durability"], lang),
             t("ve_hold_v", lang, c=n(v["cargo_cells"], lang), kg=n(v["cargo_max_kg"], lang)) if v.get("cargo_cells") else "—",
             price(math.ceil(vprice[v["id"]] * frac), lang) if frac and v["id"] in vprice else "—"] for v in order]
    body = sec("machines", t("ve_cmp", lang), table([(t("ve_bike", lang), "text"), (t("ve_price", lang), "text"), (t("ve_power", lang), "text"), (t("max_speed", lang), "text"),
                                                     (t("ve_store", lang), "text"), (t("ve_use", lang), "text"), (t("ve_range", lang), "text"), (t("vp_frame", lang), "text"),
                                                     (t("ve_hold", lang), "text"), (t("ve_crane", lang), "text")], rows, sortable=False, keys=(1, 2, 6))
                + f'<p class="note">{e(t("ve_cmp_note", lang))}</p>')
    v0 = VEH.get("vehicle.motorcycle", VEHICLES[0])
    hyb = next((v for v in VEHICLES if v_ptype(v) == "hybrid"), None)
    lis = [t("v_get", lang, max=n(C("MAX_OWNED", 4), lang)), t("v_controls", lang, r=n(v0["mount_range"], lang)), t("v_fuel", lang, f=n(v0["fuel_per_meter"], lang), m=n(1 / v0["fuel_per_meter"], lang)),
           t("v_power", lang)]
    if hyb:
        lis.append(t("v_hybrid", lang, name=hyb["display_name"], r=pct(hyb.get("hybrid_resume_fraction", 0.5), lang)))
    lis += [t("v_empty", lang, low=pct(v0["low_fuel_fraction"], lang)), t("v_rules", lang), t("v_owner", lang)]
    body += sec("rules", t("v_rules_t", lang), ul([e(x) for x in lis]))
    body += sec("keys", t("ve_keys_t", lang), f'<p>{e(t("ve_keys_p", lang))}</p>' + ul([e(x) for x in lst("ve_keys_rules", lang)]))
    if shop_npc:
        bay = next((b for fl in FLOORS.values() for b in fl.get("vehicle_bays", []) if b["id"] == shop.get("bay")), {})
        body += sec("bike-shop", t("ve_shop_t", lang), f'<p>{t("ve_shop", lang, who=lk(shop_npc), spots=n(bay.get("spots", 3), lang))}</p>'
                    + ul([e(x) for x in lst("ve_shop_rules", lang, max=n(C("MAX_OWNED", 4), lang), p=pct(frac or 0.3, lang))]) + f'<p class="note">{e(t("mx_provisional", lang))}</p>')
    holds = [v for v in order if v.get("cargo_cells")]
    if holds:
        body += sec("hold", t("ve_hold_t", lang), "".join(f'<p>{e(t("ve_hold_p", lang, name=v["display_name"], c=n(v["cargo_cells"], lang), kg=n(v["cargo_max_kg"], lang)))}</p>' for v in holds))
    can = ITEMS.get("item.fuel.gas_can", {})
    cap = can.get("properties", {}).get("fuel_capacity", 20)
    pk = ITEMS.get("item.fuel.power_pack", {}).get("properties", {}).get("charge_capacity")
    body += sec("refuel", t("refuel_t", lang), f'<p>{e(t("v_refuel", lang))}</p>'
                + ul([f'{lk(st["zone_id"])}: <b>{e(st["name"])}</b> · {K.station_prices(st, lang)}' for st in K.FUEL_STATIONS]
                     + [f'{lk("item.fuel.gas_can")}: {n(cap, lang)} L ≈ ' + " · ".join(f'{n(cap / v["fuel_per_meter"], lang)} m ({e(v["display_name"])})' for v in order if v_ptype(v) != "electric")]
                     + ([f'{lk("item.fuel.power_pack")}: {n(pk, lang)} kWh ≈ ' + " · ".join(f'{n(pk / v["charge_per_meter"], lang)} m ({e(v["display_name"])})' for v in order if v_ptype(v) != "fuel")] if pk else []))
                + f'<p><a class="btn" href="fuel.html">{e(t("m_fuel", lang))}</a></p>')
    kinds = {}
    for tr in K.REGION.get("transitions", []):
        if tr.get("from_zone") not in ZONES or ZONES[tr["from_zone"]]["status"] != "playable":
            continue
        kinds.setdefault(tr.get("presentation") or "road", []).append(tr["label"])
    for el in K.REGION.get("elevators", []):
        kinds.setdefault("elevator", []).extend(f["label"] for f in el["floors"])
    prow = [[e(t("pr_" + k, lang)), e(t("ride_yes", lang)) if K.rides_through({"presentation": k} if k != "road" else None) else e(t("ride_no", lang)),
             " ".join(f'<span class="wk-sign">{e(x)}</span>' for x in labels[:4])] for k, labels in sorted(kinds.items())]
    body += sec("passages", t("v_passages_t", lang), f'<p>{e(t("v_zone", lang))}</p>'
                + table([(t("passage", lang), "text"), (t("with_bike", lang), "text"), (t("examples", lang), "text")], prow, sortable=False, cls="wrap-cells"))
    body += sec("planned", t("soon", lang), ul([e(x) for x in W["v_planned"][lang]]))
    box = infobox(t("ve_shop_t", lang), '<img class="wk-icon" src="../../assets/img/concept/machine_mule.jpg" alt="" loading="lazy">',
                  [(t("mx_trader", lang), lk(shop_npc) if shop_npc else ""), (t("zone", lang), lk("zone.dustline"))]
                  + [(v["display_name"], f'<a href="{rel(S.vehicle(v["id"]))}">{price(vprice.get(v["id"]), lang)}</a>') for v in order])
    body += seealso(lang, [f'<a href="fuel.html">{e(t("m_fuel", lang))}</a>', lk("item.fuel.gas_can"), lk("item.fuel.power_pack") if "item.fuel.power_pack" in ITEMS else "", lk(shop_npc) if shop_npc else "", mlink("trading", lang),
                           f'<a href="../world.html#machines">{e(t("excavators", lang))}</a>', lk("zone.frontier_road_east")])
    return K.mech_article(lang, "vehicles", t("vehicles_lead", lang), body, box)


# --- Facciones: miembros planeados (droides, 2026-10-23) ------------------------------------------------------------
PLANNED_MEMBERS = {
    "faction.rustbound": [{"en": ("Crab Droid", "A low, many-legged maintenance droid of the Pump Works; it waits for a usable model."),
                           "es": ("Crab Droid", "Un droide de mantenimiento bajo y de muchas patas de la Pump Works; espera un modelo usable.")}],
}


def faction_planned_section(fid, lang):
    items = PLANNED_MEMBERS.get(fid, [])
    if not items:
        return ""
    return sec("planned", t("planned_members", lang), ul([f'<b>{e(x[lang][0])}</b> <span class="tag tag-soon">{e(t("soon", lang))}</span> — {e(x[lang][1])}' for x in items]))


# --- Geologia y bancos de ensayo (2026-12-25, docs/design/GEOLOGY.md del juego) ---------------------------------------
BENCH_REACH, BENCH_DROP, WATCH_RANGE = 2.6, 4, 10  # world/assay_bench.gd REACH; GEOLOGY.md "Phase 1 decisions"


def page_assay(lang):
    import gdconst as G
    GR = G.GEOLOGY
    geo = K.GEO
    # Bancos, agrupados por encargado
    by_keeper = {}
    for b in K.BENCHES:
        by_keeper.setdefault((b.get("keeper"), b["zone_id"]), []).append(b)
    rows = []
    for (keeper, zid), bs in by_keeper.items():
        tops = ", ".join(dict.fromkeys(t("as_top_" + b.get("top", "wood"), lang) for b in bs))
        rows.append([lk(keeper) if keeper else "—", where(keeper, lang) if keeper in PEOPLE else lk(zid), n(len(bs), lang),
                     price(bs[0].get("fee"), lang), e(tops)])
    body = sec("benches", t("as_benches_t", lang), f'<p>{e(t("as_benches", lang))}</p>'
               + table([(t("as_bench_k", lang), "text"), (t("mx_where", lang), "text"), (t("as_n", lang), "num"), (t("as_fee", lang), "num"), (t("as_top", lang), "text")], rows, sortable=False))
    body += sec("split", t("as_split_t", lang), steps([e(x) for x in lst("as_split", lang, reach=n(BENCH_REACH, lang))]) + f'<p>{e(t("as_watch", lang))}</p>')
    # Que da cada roca
    rrows = []
    for rid, r in geo.get("rocks", {}).items():
        if r.get("output"):
            out = ilink(r["output"]) + " ×1–3"
        else:
            out = e(t("as_specimen_of", lang, t=t("as_table_" + r.get("table", "rough"), lang)))
            if r.get("table_below_level"):
                out += f' <small>({e(t("as_below", lang, lv=r["table_below_level"]["level"]))})</small>'
        gch = f'{lk(r["geode"])} {pct(r.get("geode_chance", 0), lang)}' if r.get("geode") else "—"
        rrows.append([ilink(rid), out, gch, n(r.get("xp", 0), lang)])
    ref = "".join(f'<p class="wk-note">{t("as_refused", lang, item=lk(i), line=e(line))}</p>' for i, line in geo.get("refusals", {}).items())
    body += sec("rocks", t("as_rocks_t", lang), table([(t("as_input", lang), "text"), (t("as_output", lang), "text"), (t("as_geode", lang), "text"), (t("as_xp", lang), "num")],
                                                      rrows, sortable=False, cls="wrap-cells") + ref)
    # Geodas
    glis = []
    for m in sorted(K.MATS.values(), key=lambda m: m["display_name"]):
        g = m.get("geode")
        if g:
            glis.append(f'{lk(m["id"])}: {lk(g["item"])} {pct(g.get("chance", 0), lang)}')
    mobs = []
    for gid in sorted({g for g in (ITEMS.keys()) if item_cat(g) == "geode"}):
        for mid, ch, _a, _b in sorted(K.DROPPED.get(gid, []), key=lambda x: -x[1]):
            mobs.append(f'{lk(mid)}: {lk(gid)} {pct(ch, lang)}')
    gbody = f'<p>{e(t("as_geodes", lang))}</p>' + ul(glis)
    if mobs:
        gbody += f'<p>{e(t("as_geodes_mobs", lang))}</p>' + ul(mobs)
    body += sec("geodes", t("as_geodes_t", lang), gbody)
    # Especimenes
    tabs = geo.get("tables", {})
    order = ["common", "uncommon", "rare", "exceptional"]

    def odds(tab):
        w = tabs.get(tab, {}).get("weights", [])
        tot = sum(w) or 1
        return " / ".join(f'{t("tier_" + order[i], lang)} {pct(v / tot, lang)}' for i, v in enumerate(w))
    srows = []
    for sp in geo.get("specimens", []):
        sid = sp["item"]
        ins = [t("as_table_" + tb, lang) for tb, tab in tabs.items() if any(sid in ids for ids in tab.get("specimens", {}).values())]
        sells = [b for _npc, _b, b, _st in shop_rows_for(sid) if b is not None]
        srows.append([ilink(sid), e(t("tier_" + sp.get("tier", "common"), lang)), e(", ".join(ins)), f'<span class="wk-sign">{e(SPECIMEN_LORE_ES.get(sid, sp.get("lore", "")) if lang == "es" else sp.get("lore", ""))}</span>',
                      price(max(sells), lang) if sells else "—"])
    body += sec("specimens", t("as_specimens_t", lang), f'<p>{e(t("as_specimens", lang, rough=odds("rough"), deep=odds("deep")))}</p>'
                + table([(t("mx_item", lang), "text"), (t("as_tier", lang), "text"), (t("as_tables", lang), "text"), (t("as_lore", lang), "text"), (t("as_sell", lang), "num")],
                        srows, sortable=False, cls="wrap-cells"))
    # Habilidad
    ore_xp = next((r["xp"] for r in geo.get("rocks", {}).values() if r.get("output")), 20)
    geode_xp = next((r["xp"] for r in geo.get("rocks", {}).values() if r.get("table")), 30)
    deep = next((r["table_below_level"]["level"] for r in geo.get("rocks", {}).values() if r.get("table_below_level")), 8)
    skl = lst("as_skill", lang, ore=n(ore_xp, lang), geode=n(geode_xp, lang), base=pct(GR.get("THIRD_UNIT_BASE", 0.1), lang),
              per=pct(GR.get("THIRD_UNIT_PER_LEVEL", 0.02), lang), cap=pct(GR.get("THIRD_UNIT_CAP", 0.6), lang),
              shift=pct(GR.get("RARITY_SHIFT_PER_LEVEL", 0.0015), lang, 2), shcap=pct(GR.get("RARITY_SHIFT_CAP", 0.06), lang), deep=n(deep, lang))
    crows = [[n(lv, lang), n(G.geology_xp_to_next(lv), lang), n(G.geology_xp_for(lv), lang), n(math.ceil(G.geology_xp_for(lv) / ore_xp), lang)]
             for lv in (2, 5, 8, 10, 15, 20, 30)]
    body += sec("skill", t("as_skill_t", lang), ul([e(x) for x in skl])
                + f'<p class="eq">xp(L → L+1) = {n(GR.get("XP_BASE", 100), lang)} × {n(GR.get("XP_RATIO", 1.125), lang)}^(L − 1)</p>'
                + table([(t("as_curve", lang), "num"), (t("xp_next", lang), "num"), (t("total_xp", lang), "num"), (t("as_jobs", lang), "num")], crows, sortable=False))
    # Quien compra
    buy_rows = []
    for it in sorted((i for i in ITEMS.values() if item_cat(i["id"]) == "concentrate"), key=lambda i: i["display_name"]):
        who = [f"{lk(npc)} ({price(sl, lang)})" for npc, _b, sl, _st in shop_rows_for(it["id"]) if sl is not None]
        buy_rows.append([ilink(it["id"]), ", ".join(who) or "—"])
    body += sec("sell", t("as_sell_t", lang), table([(t("mx_item", lang), "text"), (t("mx_traders_t", lang), "text")], buy_rows, sortable=False, cls="wrap-cells")
                + f'<p class="wk-note">{e(t("mx_provisional", lang))}</p>')
    fq = next((q["id"] for q in QUESTS if q["id"] == "quest.geology_first_cut"), None)
    if fq:
        body += f'<p class="wk-note">{t("as_quest", lang, q=lk(fq))}</p>'
    box = infobox(t("m_assay", lang), img("item.geode.deep"), [(t("as_n", lang), n(len(K.BENCHES), lang)),
                                                                (t("as_specimens_t", lang), n(len(geo.get("specimens", [])), lang)),
                                                                (t("as_skill_t", lang), f'1–{n(GR.get("MAX_LEVEL", 100), lang)}')])
    body += seealso(lang, [lk("npc.dustline_alchemist"), lk("npc.underworks_tamsin"), f'<a href="skills.html#skill-geology">{e(t("m_skills", lang))}</a>',
                           mlink("trading", lang), f'<a href="geology.html">{e(t("geology", lang))}</a>'])
    return mech(lang, "assay", "as_lead", body, box)


RADIO = K.jload("wayfarer/radio.json") or {"bands": {}, "stations": []}


def page_radio(lang):
    import gdconst as G
    st = RADIO.get("stations", [])
    q = next((x for x in QUESTS if x["id"] == "quest.relay_envoy"), None)
    body = ""
    if q:
        body += sec("start", t("rd_get_t", lang), f'<p>{t("rd_get", lang, fb=lk("quest.newcomer_kit"), sela=lk("npc.dustline_relay_envoy"), q=lk(q["id"]), xp=n(q.get("reward", {}).get("xp", 0), lang))}</p>')
    body += sec("tune", t("rd_tune_t", lang), '<ol class="wk-steps wk-plain">' + "".join(f"<li>{e(x)}</li>" for x in TX["rd_tune"][lang]) + "</ol>")
    rows = []
    for x in sorted(st, key=lambda x: x["khz"]):
        zs = []
        for src in x.get("sources", []):
            z = lk(src["zone"]) + (f' <small>({e(t("rd_near", lang))})</small>' if src.get("position") else "")
            if z not in zs:
                zs.append(z)
        kind = TX["rd_kinds"].get(x.get("kind"))
        rows.append([f'<b>{e(x["name"])}</b>' + (f' <small>{e(x["call"])}</small>' if x.get("call", "").strip("-") else ""), f'<b>{n(x["khz"] / 1000, lang, 2)}</b>',
                     e(kind[lang] if kind else x.get("kind", "")), ", ".join(zs), n(x.get("xp", 0), lang)])
    body += sec("stations", t("rd_st_t", lang), f'<p>{e(t("rd_st_lead", lang))}</p>'
                + table([(t("rd_station", lang), "text"), (t("rd_freq", lang), "num"), (t("rd_kind", lang), "text"), (t("rd_where", lang), "text"), (t("rd_xp", lang), "num")],
                        rows, sortable=False, cls="wrap-cells", keys=(1, 2, 4)))
    total = sum(x.get("xp", 0) for x in st)
    lv = 1
    while G.geology_xp_for(lv + 1) <= total and lv < 100:
        lv += 1
    crows = [[n(l_, lang), n(G.geology_xp_to_next(l_), lang), n(G.geology_xp_for(l_), lang)] for l_ in (2, 3, 4, 5, 6, 10)]
    body += sec("skill", t("rd_skill_t", lang), ul([e(x) for x in lst("rd_skill", lang, total=n(total, lang), lv=n(lv, lang))])
                + table([(t("rd_curve", lang), "num"), (t("xp_next", lang), "num"), (t("total_xp", lang), "num")], crows, sortable=False))
    prow = [[n(l_, lang), e(u_[lang])] for l_, u_ in TX["rd_plans"]]
    body += sec("planned", t("rd_plan_t", lang), f'<p>{e(t("rd_plan_lead", lang))}</p>'
                + table([(t("rd_level", lang), "num"), (t("rd_unlock", lang), "text")], prow, sortable=False)
                + f'<p class="wk-note">{e(t("rd_plan_more", lang))}</p>')
    band = RADIO.get("bands", {}).get("local", {"min_khz": 87500, "max_khz": 108000})
    box = infobox(t("m_radio", lang), f'<span class="wk-icon wk-ph">RX</span>',
                  [(t("rd_st_t", lang), n(len(st), lang)), ("LOCAL", f'{n(band["min_khz"] / 1000, lang, 2)}–{n(band["max_khz"] / 1000, lang, 2)} MHz'),
                   (t("rd_skill_t", lang), f'1–{n(100, lang)}'), (t("rd_xp", lang), n(total, lang))])
    body += seealso(lang, [lk("npc.dustline_relay_envoy"), lk("quest.relay_envoy") if q else "", f'<a href="skills.html#skill-radio">{e(t("m_skills", lang))}</a>',
                           lk("zone.dustline"), mlink("assay", lang)])
    return mech(lang, "radio", "rd_lead", body, box)


BUILDERS = {"party": page_party, "drones": page_drones, "houses": page_houses, "excavations": page_excavations, "contracts": page_contracts,
            "trading": page_trading, "food": page_food, "reading-logs": page_logs, "ammunition": page_ammo, "batteries": page_batteries,
            "vehicles": page_vehicles, "assay": page_assay, "radio": page_radio}
