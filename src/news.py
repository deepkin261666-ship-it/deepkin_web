"""What's new / Novedades (2026-12-25): release notes for the players, EN + ES (voseo).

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
        (L("A new HUD", "Un HUD nuevo"),
         L("A cleaner screen on phones and on PC, built for touch first.", "Una pantalla más limpia en el celular y en la PC, pensada primero para táctil.")),
        (L("Dustline, repainted", "Dustline, repintada"),
         L("More colour, signs and light, ground detail and new props in the city.", "Más color, carteles y luz, detalle en el suelo y objetos nuevos en la ciudad.")),
        (L("A graphical elevator menu", "Un menú de elevador gráfico"),
         L("See every floor, where you are and where you are going, with keys or a tap.", "Ver cada piso, dónde estás y adónde vas, con teclas o con un toque.")),
        (L("Lighter on your phone", "Más liviano en tu celular"),
         L("A smaller download and graphics settings that pick themselves for your device.", "Una descarga más chica y ajustes gráficos que se eligen solos según tu dispositivo.")),
    ],
}
