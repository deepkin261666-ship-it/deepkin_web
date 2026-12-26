"""What's new / Novedades (2026-12-25): release notes for the players, EN + ES (voseo). 0.11.0 added on top (2026-12-26).

Since 2026-12-26 there is one entry, 0.10.1, the first version players see (nobody had played the earlier ones, so their
notes were folded into it): it describes the game as it is, not what changed. Later releases go one entry per release,
newest first. Adding a release = adding an entry at the top of RELEASES; the home page card
reads RELEASES[0] (its optional "cover" media, else its first card with a capture). Player-facing only: what you can do now, no engineering detail, no protocol or save numbers.

Card fields:
  title, text  L(en, es)
  media        one of ("shot", "<path under assets/img, no extension>")   16:9 capture, uses the _800 variant
                      ("img", "<path under assets/img>")                     16:9 image used as is
                      ("icon", "<item id>")                                  item icon, centred
                      ("mob", "<npc id>")                                    creature portrait, centred
                      ("term", ["line", ...])                                a phosphor terminal, first line typed
               or None
  link         ("<page path relative to <lang>/>", L(label_en, label_es)) or None
"""
from i18n import L


RELEASES = [
    {
        "id": "v0-11-0",
        "version": "0.11.0",
        "date": "2026-12-26",
        "when": L("26 December 2026", "26 de diciembre de 2026"),
        "headline": L("A new HUD, a repainted Dustline and electric bikes.", "Un HUD nuevo, Dustline repintada y motos eléctricas."),
        "cover": ("img", "news/v0110_dustline_market.webp"),
        "lead": L("A cleaner screen on your phone and your PC, more colour and life in the city, seven bikes, new weapons and eleven new quests. And a smaller download.",
                  "Una pantalla más limpia en el celular y en la PC, más color y vida en la ciudad, siete motos, armas nuevas y once misiones nuevas. Y una descarga más chica."),
        "cards": [
            {
                "media": ("term", ["FIELD HUD · TOUCH", "ATTACK", "5 / 54 RDS · BASTION READY", "BAG · MAP · QUESTS · MORE"]),
                "title": L("A new HUD, made for thumbs", "Un HUD nuevo, pensado para los pulgares"),
                "text": L("On phones the screen is yours again: your health and energy top left, what you are fighting top centre, the radar top right with BAG, MAP, QUESTS and MORE under it. ATTACK shows your ammo, POWER only appears when you wear a chip and USE only when there is something to use. "
                          "The joystick and the aimed ATTACK now stay clear of the screen edges, so you can turn and aim all the way round. On PC everything sits in one row: weapon, Q, C, T and your hotkeys.",
                          "En el celular la pantalla vuelve a ser tuya: tu vida y tu energía arriba a la izquierda, lo que estás peleando arriba al centro, el radar arriba a la derecha con BAG, MAP, QUESTS y MORE abajo. ATTACK muestra tu munición, POWER aparece sólo si llevás un chip y USE sólo cuando hay algo para usar. "
                          "El joystick y el ATTACK con apuntado ahora quedan lejos de los bordes, así que podés girar y apuntar para cualquier lado. En la PC todo va en una sola fila: arma, Q, C, T y tus teclas rápidas."),
                "link": ("manual.html", L("Field manual", "Manual de campo")),
            },
            {
                "media": ("img", "news/v0110_dustline_market.webp"),
                "title": L("Dustline, repainted", "Dustline, repintada"),
                "text": L("Every district has its own colours, the big signs stand out from the small ones and lamps throw pools of light on the ground, now worn with oil, cracks and paths. Machines move: robot arms at the forge and in the yard, a coin robot at the Exchange, a maintenance robot, a flickering PAWN sign. "
                          "The roofs and the Exchange tower got real detail, light falls in shafts down the gates and lift shafts, water shimmers, and the drillship's control-room screens glare, roll and lose sync when the floor changes.",
                          "Cada distrito tiene sus propios colores, los carteles grandes se distinguen de los chicos y las lámparas tiran charcos de luz en el suelo, que ahora tiene aceite, grietas y caminos gastados. Las máquinas se mueven: brazos robot en la forja y en el corralón, un robot de monedas en el Exchange, un robot de mantenimiento, un cartel PAWN que titila. "
                          "Los techos y la torre del Exchange tienen detalle de verdad, la luz cae en haces por las puertas y los pozos de los elevadores, el agua brilla, y las pantallas de la sala de control del buque reflejan, se corren y pierden la señal cuando cambia el piso."),
                "link": ("wiki/zone-dustline.html", L("Dustline", "Dustline")),
            },
            {
                "media": ("shot", "shots/world_dustline_yard"),
                "title": L("Seven bikes, three kinds of power", "Siete motos, tres tipos de energía"),
                "text": L("Oksana's bike shop now runs from the 1,500-Metal Scrapper to the 12,000-Metal Turbine, with the electric VDI Commuter \"Solar\", the hybrid Vantage Hazard and the armoured, electric Vantage Nightline (one of each Vantage per server run). "
                          "Charge electric bikes at GATE FUEL or the new post in the Caravan Yard, carry a power pack, or feed the bike a spare battery cell. And lend your bike: give a friend a key and take it back whenever you want.",
                          "El taller de Oksana ahora va desde la Scrapper de 1.500 Metal hasta la Turbine de 12.000, con la eléctrica VDI Commuter \"Solar\", la híbrida Vantage Hazard y la Vantage Nightline, blindada y eléctrica (una de cada Vantage por reinicio del servidor). "
                          "Cargá las eléctricas en GATE FUEL o en el poste nuevo del Caravan Yard, llevá un power pack o dale a la moto una celda de batería de repuesto. Y prestá tu moto: dale una llave a alguien y sacásela cuando quieras."),
                "link": ("wiki/vehicles.html", L("Vehicles and keys", "Vehículos y llaves")),
            },
            {
                "media": ("icon", "item.weapon.strata_katana"),
                "title": L("Tier II and III weapons", "Armas de Rango II y III"),
                "text": L("Ten new weapons across six skills. Rask sells seven Tier II pieces, from the Haul Cleaver to the Arc Emitter (level 8 and the weapon's skill at 10); the Strata Katana, the Nightwire Knife and the Press Hammer are Tier III (level 15, skill 20), dropped by elites and bosses and found in VDI caches, and Fuse keeps one katana and one hammer. "
                          "Shops show what each piece asks for before you buy, and every trader buys back the gear it sells at a quarter of its price.",
                          "Diez armas nuevas en seis habilidades. Rask vende siete de Rango II, desde la Haul Cleaver hasta el Arc Emitter (nivel 8 y la habilidad del arma en 10); la Strata Katana, el Nightwire Knife y el Press Hammer son de Rango III (nivel 15, habilidad 20), los sueltan élites y jefes y aparecen en cajas de VDI, y Fuse guarda una katana y un martillo. "
                          "Las tiendas muestran qué pide cada pieza antes de que la compres, y cada comerciante te recompra el equipo que vende a un cuarto de su precio."),
                "link": ("items.html#weapons", L("All weapons", "Todas las armas")),
            },
            {
                "media": ("mob", "npc.rustbound_chopper"),
                "title": L("Eleven new quests", "Once misiones nuevas"),
                "text": L("Korvin, Harl, Oda, Doc Amari, Old Tamsin, the Hermit, Unit 14 and Lister have work for you: hunt the Ravager in its den, switch off the Chopper on the Switchyard, read what the machines left behind and find out what happened to Survey Team 3. "
                          "Three bounties (CAMP SWEEP, FLATS PATROL, HOLLOW COUNT) can be taken again every 20 hours. Jobs pay on contract drives, now also of 150 and 500 Metal.",
                          "Korvin, Harl, Oda, Doc Amari, la vieja Tamsin, el Hermit, Unit 14 y Lister tienen trabajo para vos: cazá al Ravager en su cueva, apagá al Chopper en el Switchyard, leé lo que dejaron las máquinas y averiguá qué le pasó al Survey Team 3. "
                          "Tres recompensas (CAMP SWEEP, FLATS PATROL, HOLLOW COUNT) se pueden volver a tomar cada 20 horas. Los trabajos pagan con pendrives de contrato, ahora también de 150 y 500 Metal."),
                "link": ("wiki/quests.html", L("All quests", "Todas las misiones")),
            },
            {
                "media": ("term", ["> VDI FIELD ARCHIVE · PLAYBACK", "2148.", "THE NETWORK STOPS ANSWERING.", "What is left of us goes down."]),
                "title": L("Arrival, lifts and a lighter game", "Llegada, elevadores y un juego más liviano"),
                "text": L("Your first arrival is now a short film: the fall of the Network, the road at dusk and the ride down to the Outpost by cable car. Hold to skip it, or replay it from the Esc menu. "
                          "Elevators open a drawing of the shaft with every floor (G, or USE on a phone): pick one and go. The Outpost has one Starter Crate with your whole kit, yours once. And the game is about 300 MB smaller on Android and picks its graphics for your device, adjusting the resolution as you play.",
                          "Tu primera llegada ahora es una película corta: la caída de la Red, el camino al atardecer y la bajada al Outpost en teleférico. Mantené apretado para saltearla, o volvé a verla desde el menú de Esc. "
                          "Los elevadores abren un dibujo del pozo con todos los pisos (G, o USE en el celular): elegí uno y listo. El Outpost tiene un solo Starter Crate con todo tu kit, tuyo una vez. Y el juego pesa unos 300 MB menos en Android y elige sus gráficos según tu dispositivo, ajustando la resolución mientras jugás."),
                "link": None,
            },
        ],
    },
    {
        "id": "v0-10-1",
        "version": "0.10.1",
        "date": "2026-12-26",
        "when": L("26 December 2026", "26 de diciembre de 2026"),
        "headline": L("The closed test is open.", "Arranca la prueba cerrada."),
        "cover": ("img", "classes/class_relay_power.webp"),
        "lead": L("The first version you can play. Arrive at the Outpost, take your kit and go down: here is what is waiting.",
                  "La primera versión que podés jugar. Llegá al Outpost, agarrá tu equipo y bajá: esto es lo que te espera."),
        "cards": [
            {
                "media": ("img", "classes/class_foundry.webp"),
                "title": L("Operators and power chips", "Operadores y chips de poder"),
                "text": L("Every operator starts with the same body and the same kit; you choose how you look. What you wear decides how you fight: heavy plate and big shields slow you down, runner gear speeds you up. "
                          "A power chip behind the ear gives you your power on C and a passive: Bastion, Long Shot, Bloom or Overload. Old Brannock lets you take your first one at the Outpost, and the chip you wear is never lost on death.",
                          "Todo operador arranca con el mismo cuerpo y el mismo kit; vos elegís cómo te ves. Lo que llevás puesto define cómo peleás: las placas pesadas y los escudos grandes te frenan, el equipo de corredor te acelera. "
                          "Un chip de poder detrás de la oreja te da tu poder en la C y una pasiva: Bastion, Long Shot, Bloom u Overload. El viejo Brannock te deja llevarte el primero en el Outpost, y el chip que llevás puesto nunca se pierde al morir."),
                "link": ("operators.html", L("Meet the operators", "Conocer a los operadores")),
            },
            {
                "media": ("shot", "shots/world_underworks_station"),
                "title": L("A world that goes down", "Un mundo que baja"),
                "text": L("From the Outpost and the city of Dustline, out across the Scarp, the Saltpan and the Floodlands, and down: the C-3 pit, the Salt Pit and the Underworks, five floors 140 m below, "
                          "where Pump Station 9 is the only safe room. Lifts, the Bore Cage, stairs and Tubes join the levels, and every ranged shot is aimed by you: walls stop it.",
                          "Desde el Outpost y la ciudad de Dustline, hacia el Scarp, el Saltpan y las Floodlands, y para abajo: el pozo de C-3, el Salt Pit y The Underworks, cinco pisos a 140 m de profundidad, "
                          "donde Pump Station 9 es el único cuarto seguro. Elevadores, la Bore Cage, escaleras y Tubes unen los niveles, y cada disparo a distancia lo apuntás vos: las paredes lo frenan."),
                "link": ("world.html#map", L("The world map", "El mapa del mundo")),
            },
            {
                "media": ("shot", "shots/excavation_control_room"),
                "title": L("Call a VDI drillship", "Llamá un buque perforador de VDI"),
                "text": L("Buy an Expedition Service in Dustline (your first one comes free with a contract), use it anywhere open and a drillship falls from the sky and bores fresh floors for you, different every call. "
                          "Bring your crew into the control room, pick a floor on the scanner and step out into the dark.",
                          "Comprá un Expedition Service en Dustline (el primero te sale gratis con un contrato), usalo en cualquier lugar abierto y cae del cielo un buque perforador que te abre pisos nuevos, distintos en cada llamado. "
                          "Subí a tu equipo a la sala de control, elegí un piso en el escáner y salí a la oscuridad."),
                "link": ("wiki/excavations.html", L("VDI excavations", "Excavaciones VDI")),
            },
            {
                "media": ("img", "news/bench_glint.webp"),
                "title": L("Read the rock", "Leé la roca"),
                "text": L("Your ore is worth more opened. At an assay bench, turn the rock under the lamp and strike where the grain lines cross: out comes concentrate worth two to four times the raw lump, now and then a geode, "
                          "and inside a geode one of eleven specimens for your catalogue. Every split trains Geology, a skill you never lose. Vesko's FIRST CUT, in Dustline's market, walks you through your first one.",
                          "Tu mineral vale más abierto. En un banco de ensayo, girá la roca bajo la lámpara y golpeá donde se cruzan las vetas: sale concentrado que vale de dos a cuatro veces el terrón crudo, a veces una geoda, "
                          "y adentro de la geoda uno de once especímenes para tu catálogo. Cada corte entrena Geología, una habilidad que nunca perdés. FIRST CUT, de Vesko, en el mercado de Dustline, te guía en el primero."),
                "link": ("wiki/assay.html", L("Geology & assay benches", "Geología y bancos de ensayo")),
            },
            {
                "media": ("icon", "item.drone.scan"),
                "title": L("Party, drones and bikes", "Grupo, drones y motos"),
                "text": L("Right-click another operator to invite them: your party shows on the radar, shares the kills on its bounties and, if the leader turns it on, shares the experience. "
                          "Launch drones for light, firepower, a scout's eye or a bomb, ride your own motorcycle between the zones, and when you have the Metal, buy a container apartment in Dustline.",
                          "Clic derecho sobre otro operador para invitarlo: tu grupo aparece en el radar, comparte las bajas de las recompensas y, si el líder lo activa, comparte la experiencia. "
                          "Lanzá drones para tener luz, potencia de fuego, un ojo explorador o una bomba, andá en tu propia moto entre las zonas y, cuando juntes el Metal, comprate un departamento contenedor en Dustline."),
                "link": ("wiki/party.html", L("Party", "Grupo")),
            },
            {
                "media": None,
                "title": L("New in 0.10.1: keep me signed in", "En la 0.10.1: mantener la sesión iniciada"),
                "text": L("Stay signed in on your phone or computer: next time a WELCOME BACK card lets you continue as your account, or enter the field straight away as the last operator you played. "
                          "This version also keeps the Inventory steady on Android at any UI size, keeps the drillship's control-room door shut behind you, and tidies the touch HUD on phones.",
                          "Quedate con la sesión iniciada en tu celular o tu computadora: la próxima vez, una tarjeta WELCOME BACK te deja seguir con tu cuenta o entrar directo al campo con el último operador que jugaste. "
                          "Esta versión además deja el inventario estable en Android con cualquier tamaño de interfaz, mantiene cerrada detrás tuyo la puerta de la sala de control del buque y ordena el HUD táctil en los celulares."),
                "link": None,
            },
        ],
    },
]

COMING = {
    "kicker": L("Coming next · not in the game yet", "Lo que viene · todavía no está en el juego"),
    "items": [
        (L("Hunt boards and crew contracts", "Tableros de caza y contratos de equipo"),
         L("Daily hunting tasks at the Outpost, Dustline and Pump Station 9, and jobs a party takes on together.",
           "Tareas de caza diarias en el Outpost, Dustline y Pump Station 9, y trabajos que un grupo encara junto.")),
        (L("Brack's forge", "La forja de Brack"),
         L("Bring relics, servo cores and Lumenita to the smith in Scrapper's Row for gear above Tier III.",
           "Llevale reliquias, servo cores y Lumenita al herrero de Scrapper's Row a cambio de equipo por encima del Rango III.")),
        (L("Four new power chips", "Cuatro chips de poder nuevos"),
         L("Anvil, Flare, Mend and Static: a new way to play for each role.", "Anvil, Flare, Mend y Static: una forma nueva de jugar para cada rol.")),
        (L("New cities", "Ciudades nuevas"),
         L("Ironhaven, Relay Nine and Verdant Reach, further out across the wastes.", "Ironhaven, Relay Nine y Verdant Reach, más allá en los páramos.")),
    ],
}
