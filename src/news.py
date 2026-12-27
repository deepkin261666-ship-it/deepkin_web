"""What's new / Novedades (2026-12-25): release notes for the players, EN + ES (voseo).

One entry per release, newest first. Today there is one: 0.12.0 (2026-12-27), which also holds what 0.11.0 brought (merged
at the owner's request on 2026-12-27). The 0.10.1 entry and the *Coming next* block were removed on 2026-12-26. Adding a release = adding an entry at the top of RELEASES; the home
page card reads RELEASES[0] (its optional "cover" media, else its first card with a capture). Player-facing only: what
you can do now, in short sentences; no engineering detail, no protocol or save numbers.

Card fields:
  title, text  L(en, es)
  media        one of ("shot", "<path under assets/img, no extension>")   16:9 capture, uses the _800 variant
                      ("img", "<path under assets/img>")                     16:9 image used as is
                      ("icon", "<item id>")                                  item icon, centred
                      ("mob", "<npc id>")                                    creature portrait, centred
                      ("term", ["line", ...])                                a phosphor terminal, first line typed
                      ("radio", None)                                        the draggable radio demo (assets/js/radio.js,
                                                                             stations from data/wayfarer/radio.json)
               or None
  wide         optional True: the card spans the whole row (media left, text right on wide screens)
  link         ("<page path relative to <lang>/>", L(label_en, label_es)) or None
"""
from i18n import L


RELEASES = [
    {
        "id": "v0-12-0",
        "version": "0.12.0",
        "date": "2026-12-27",
        "when": L("27 December 2026", "27 de diciembre de 2026"),
        "headline": L("Tune in: a radio, a new HUD and seven bikes.", "Sintonizá: una radio, un HUD nuevo y siete motos."),
        "cover": ("img", "news/v0110_dustline_market.webp"),
        "lead": L("A radio for your unit, a screen made for thumbs, a repainted Dustline, seven bikes, new weapons and eleven quests.",
                  "Una radio para tu unidad, una pantalla pensada para los pulgares, Dustline repintada, siete motos, armas nuevas y once misiones."),
        "cards": [
            {
                "media": ("radio", None),
                "wide": True,
                "title": L("The radio", "La radio"),
                "text": L("Your unit has an empty radio bay. Sela Moro, by the dish in Dustline, fits an RX-1 in her quest DEAD BAY. Open M › RADIO and drag the dial: six stations, from the Dustline Tannoy to a pirate station and a voice that only reads numbers. Each new station levels the Radio skill, which you never lose on death. Try the dial here: hold the needle on a line until it locks.",
                          "Tu unidad tiene la bahía de radio vacía. Sela Moro, junto a la antena en Dustline, te instala un RX-1 en su misión DEAD BAY. Abrí M › RADIO y arrastrá el dial: seis estaciones, del Tannoy de Dustline a una pirata y una voz que sólo lee números. Cada estación nueva sube la habilidad Radio, que nunca se pierde al morir. Probá el dial acá: mantené la aguja sobre una línea hasta que enganche."),
                "link": ("wiki/radio.html", L("Stations and the Radio skill", "Estaciones y la habilidad Radio")),
            },
            {
                "media": ("term", ["FIELD HUD · TOUCH", "ATTACK", "5 / 54 RDS · BASTION READY", "BAG · MAP · QUESTS · MORE"]),
                "title": L("A new HUD, made for thumbs", "Un HUD nuevo, pensado para los pulgares"),
                "text": L("Health and energy sit top left, your target top centre, the radar top right with BAG, MAP, QUESTS and MORE. ATTACK shows your ammo; POWER appears only with a chip, USE only near something usable. The joystick and aimed ATTACK stay clear of the screen edges, so you can turn all the way round. On PC, everything sits in one row.",
                          "Vida y energía arriba a la izquierda, tu objetivo arriba al centro, el radar arriba a la derecha con BAG, MAP, QUESTS y MORE. ATTACK muestra tu munición; POWER aparece sólo con un chip, USE sólo cerca de algo que se pueda usar. El joystick y el ATTACK con apuntado quedan lejos de los bordes, así que podés girar para cualquier lado. En la PC, todo va en una sola fila."),
                "link": ("manual.html", L("Field manual", "Manual de campo")),
            },
            {
                "media": ("img", "news/v0120_bikes.webp"),
                "title": L("Seven bikes, three kinds of power", "Siete motos, tres tipos de energía"),
                "text": L("Oksana sells seven bikes, from the 1,500-Metal Scrapper to the 12,000-Metal Turbine: fuel, electric (VDI Commuter \"Solar\", Vantage Nightline) or hybrid (Vantage Hazard). Each Vantage is one per server run. Charge at GATE FUEL or the Caravan Yard post, or carry a power pack. Lend your bike with a key and take it back any time.",
                          "Oksana vende siete motos, desde la Scrapper de 1.500 Metal hasta la Turbine de 12.000: a combustible, eléctricas (VDI Commuter \"Solar\", Vantage Nightline) o híbrida (Vantage Hazard). Hay una de cada Vantage por reinicio del servidor. Cargá en GATE FUEL o en el poste del Caravan Yard, o llevá un power pack. Prestá tu moto con una llave y sacásela cuando quieras."),
                "link": ("wiki/vehicles.html", L("Vehicles and keys", "Vehículos y llaves")),
            },
            {
                "media": ("img", "news/v0110_dustline_market.webp"),
                "title": L("Dustline, repainted", "Dustline, repintada"),
                "text": L("Each district has its own colours and signs, and lamps light the oil-stained, cracked streets. Robot arms work the forge and the yard, a coin robot runs the Exchange and the PAWN sign flickers. Roofs and the Exchange tower got real detail, light falls down the lift shafts, and the drillship screens glitch when the floor changes.",
                          "Cada distrito tiene sus colores y sus carteles, y las lámparas iluminan calles con aceite y grietas. Brazos robot trabajan en la forja y el corralón, un robot de monedas atiende el Exchange y el cartel PAWN titila. Los techos y la torre del Exchange tienen detalle de verdad, la luz cae por los pozos de los elevadores y las pantallas del buque fallan cuando cambia el piso."),
                "link": ("wiki/zone-dustline.html", L("Dustline", "Dustline")),
            },
            {
                "media": ("img", "news/bench_glint.webp"),
                "title": L("Read the rock", "Leé la roca"),
                "text": L("Your ore is worth more opened. At an assay bench, strike where the grain lines cross: out comes concentrate worth two to four times the raw lump, and sometimes a geode with one of eleven specimens inside. "
                          "Every split trains Geology, a skill you never lose. Ore faces grow back on their own. Vesko's FIRST CUT, in Dustline's market, shows you how.",
                          "Tu mineral vale más abierto. En un banco de ensayo, golpeá donde se cruzan las vetas: sale concentrado que vale de dos a cuatro veces el terrón crudo, y a veces una geoda con uno de once especímenes adentro. "
                          "Cada corte entrena Geología, una habilidad que nunca perdés. Las vetas vuelven a crecer solas. FIRST CUT, de Vesko, en el mercado de Dustline, te muestra cómo."),
                "link": ("wiki/assay.html", L("Geology & assay benches", "Geología y bancos de ensayo")),
            },
            {
                "media": ("icon", "item.weapon.strata_katana"),
                "title": L("Tier II and III weapons", "Armas de Rango II y III"),
                "text": L("Ten new weapons across six skills. Rask sells seven Tier II pieces (level 8, weapon skill 10). The Strata Katana, Nightwire Knife and Press Hammer are Tier III (level 15, skill 20): elites, bosses and VDI caches drop them, and Fuse sells a katana and a hammer. Shops show what a piece needs before you buy, and traders buy their gear back at a quarter of the price.",
                          "Diez armas nuevas en seis habilidades. Rask vende siete de Rango II (nivel 8, habilidad del arma 10). La Strata Katana, el Nightwire Knife y el Press Hammer son de Rango III (nivel 15, habilidad 20): los sueltan élites, jefes y cajas de VDI, y Fuse vende una katana y un martillo. Las tiendas muestran qué pide cada pieza antes de comprarla, y los comerciantes recompran su equipo a un cuarto del precio."),
                "link": ("items.html#weapons", L("All weapons", "Todas las armas")),
            },
            {
                "media": ("mob", "npc.rustbound_chopper"),
                "title": L("Eleven new quests", "Once misiones nuevas"),
                "text": L("Eight people have work for you: hunt the Ravager in its den, switch off the Chopper on the Switchyard, read what the machines left behind and find Survey Team 3. Three bounties (CAMP SWEEP, FLATS PATROL, HOLLOW COUNT) come back every 20 hours. Jobs pay in contract drives, now also worth 150 and 500 Metal.",
                          "Ocho personas tienen trabajo para vos: cazá al Ravager en su cueva, apagá al Chopper en el Switchyard, leé lo que dejaron las máquinas y encontrá al Survey Team 3. Tres recompensas (CAMP SWEEP, FLATS PATROL, HOLLOW COUNT) vuelven cada 20 horas. Los trabajos pagan con pendrives de contrato, ahora también de 150 y 500 Metal."),
                "link": ("wiki/quests.html", L("All quests", "Todas las misiones")),
            },
            {
                "media": ("img", "news/v0120_gas_station.webp"),
                "title": L("Quicker terminals, a better gas station", "Terminales más rápidas, una estación de servicio mejor"),
                "text": L("Depot terminals connect by themselves: press E and the menu opens. The gate gas station got concrete, rust, paint and lit signs. Feet no longer sink into the floor there or on the depot square, and your own bike no longer says NOT YOURS after a trip.",
                          "Las terminales del depósito se conectan solas: apretá E y se abre el menú. La estación de servicio de la puerta tiene hormigón, óxido, pintura y carteles iluminados. Los pies ya no se hunden en el piso ahí ni en la plaza del depósito, y tu propia moto ya no dice NOT YOURS después de un viaje."),
                "link": ("wiki/computers.html", L("Terminals", "Terminales")),
            },
            {
                "media": ("term", ["> VDI FIELD ARCHIVE · PLAYBACK", "2148.", "THE NETWORK STOPS ANSWERING.", "What is left of us goes down."]),
                "title": L("Arrival, lifts and a lighter game", "Llegada, elevadores y un juego más liviano"),
                "text": L("Your first arrival is a short film, ending with the cable car down to the Outpost; hold to skip it, or replay it from the Esc menu. Elevators show every floor of the shaft (G, or USE on a phone): pick one and go. The Outpost has one Starter Crate with your whole kit, once per character. The Android game is about 300 MB smaller and sets its graphics for your device.",
                          "Tu primera llegada es una película corta que termina con el teleférico al Outpost; mantené apretado para saltearla, o volvé a verla desde el menú de Esc. Los elevadores muestran todos los pisos del pozo (G, o USE en el celular): elegí uno y listo. El Outpost tiene un solo Starter Crate con todo tu kit, una vez por personaje. En Android el juego pesa unos 300 MB menos y ajusta los gráficos a tu dispositivo."),
                "link": None,
            },
        ],
    },
]
