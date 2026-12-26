"""What's new / Novedades (2026-12-25): release notes for the players, EN + ES (voseo).

One entry per release, newest first. Adding a release = adding an entry at the top of RELEASES; the home page card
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
        "id": "v0-10-0",
        "version": "0.10.0",
        "date": "2026-12-26",
        "when": L("26 December 2026", "26 de diciembre de 2026"),
        "headline": L("No more classes.", "Se terminaron las clases."),
        "cover": ("img", "classes/class_relay_power.webp"),
        "lead": L("Everyone is an operator now. What you wear decides how you fight, and a power chip behind the ear gives you your power.",
                  "Ahora todos son operadores. Lo que llevás puesto define cómo peleás, y un chip de poder detrás de la oreja te da tu poder."),
        "cards": [
            {
                "media": ("img", "classes/class_foundry.webp"),
                "title": L("Classless operators", "Operadores sin clase"),
                "text": L("There are no classes any more. Every operator has the same body: 110 health, the same armour, carry and energy to start, "
                          "and every weapon and skill works the same for everyone. You no longer pick a discipline when you create your operator: "
                          "you pick how you look. What you carry, what you wear and the chip you slot decide how you play, and you can change all of it.",
                          "Ya no hay clases. Todo operador tiene el mismo cuerpo: 110 de vida y la misma armadura, carga y energía para arrancar, "
                          "y toda arma y habilidad funciona igual para todos. Al crear tu operador ya no elegís una disciplina: "
                          "elegís cómo te ves. Lo que llevás, lo que vestís y el chip que te ponés definen cómo jugás, y podés cambiar todo."),
                "link": ("operators.html", L("Meet the operators", "Conocer a los operadores")),
            },
            {
                "media": ("icon", "item.chip.long_shot"),
                "title": L("Four power chips", "Cuatro chips de poder"),
                "text": L("The old class powers live on as power chips worn in MOD I: Bastion, Long Shot, Bloom and Overload, each with its power on C and an always-on passive. "
                          "Old Brannock lets you take one from the case beside the newcomer crates. Pell in Dustline sells all four, and they also turn up in the Warlord's strongbox and in VDI caches. "
                          "Swap chips only out of combat; after a swap the chip needs a few seconds to boot. The chip you wear is never lost on death.",
                          "Los poderes de las viejas clases siguen como chips de poder que van en MOD I: Bastion, Long Shot, Bloom y Overload, cada uno con su poder en la C y una pasiva siempre activa. "
                          "El viejo Brannock te deja llevarte uno del estuche que está junto a los cajones de recién llegados. Pell, en Dustline, vende los cuatro, que también aparecen en el cofre del Warlord y en los cofres de VDI. "
                          "Cambiá de chip sólo fuera de combate; después del cambio, el chip tarda unos segundos en arrancar. El chip que llevás puesto nunca se pierde al morir."),
                "link": ("operators.html#chips", L("The four chips", "Los cuatro chips")),
            },
            {
                "media": ("icon", "item.armor.runner_boots"),
                "title": L("Speed comes from your gear", "La velocidad sale de tu equipo"),
                "text": L("Heavy gear slows you down and light gear speeds you up: plate, the Breach Wall shield and the Hauler Frame cost you pace, runner boots and jacket give it back. "
                          "New gear joins the trade: plate vest and greaves, the first gloves for the arms slot (work gloves and plated gauntlets), a filter mask, a buckler, a heavy riot shield and a big hauler pack.",
                          "El equipo pesado te frena y el liviano te acelera: las placas, el escudo Breach Wall y el Hauler Frame te cuestan ritmo, y las botas y la campera de corredor te lo devuelven. "
                          "Llega equipo nuevo a los puestos: chaleco y grebas de placa, los primeros guantes para la ranura de brazos (de trabajo y con placas), una máscara de filtro, un broquel, un escudo antidisturbios pesado y una mochila de carga grande."),
                "link": ("operators.html#speed", L("Gear and speed", "Equipo y velocidad")),
            },
            {
                "media": ("icon", "item.weapon.aether_spark_revolver"),
                "title": L("The same starter kit for everyone", "El mismo kit inicial para todos"),
                "text": L("The Gear Crate now holds the same kit for every newcomer: a Scrapblade, an Aether Spark Revolver with 60 Field Rounds, a lantern, three battery cells, the drill and two health capsules. "
                          "The revolver is one-handed, so the Supply Crate's shield still fits.",
                          "El Gear Crate ahora trae el mismo kit para todos los recién llegados: una Scrapblade, un Aether Spark Revolver con 60 Field Rounds, una linterna, tres celdas de batería, el taladro y dos cápsulas de vida. "
                          "El revólver se usa con una mano, así que el escudo del Supply Crate igual entra."),
                "link": ("operators.html#kit", L("The starter kit", "El kit inicial")),
            },
            {
                "media": None,
                "title": L("Played before? You keep your operator", "¿Ya jugabas? Conservás tu operador"),
                "text": L("Your operator, level, skills and items carry over. Your old class becomes its chip, already in MOD I, and its colours: "
                          "Foundry becomes Bastion, Drift becomes Long Shot, Verdant becomes Bloom and Relay becomes Overload.",
                          "Tu operador, tu nivel, tus habilidades y tus objetos se mantienen. Tu clase vieja pasa a ser su chip, ya puesto en MOD I, y sus colores: "
                          "Forja pasa a Bastion, Deriva a Long Shot, Lo Vivo a Bloom y La Red a Overload."),
                "link": ("operators.html#classes", L("Classes became operators", "Las clases pasaron a ser operadores")),
            },
            {
                "media": None,
                "title": L("Android fixes", "Arreglos en Android"),
                "text": L("The Inventory no longer locks up and crashes the game on Android at large UI sizes (around 180 %). "
                          "The APK now shows its real version in Android's app info, so installing a new build over the old one updates it properly.",
                          "El inventario ya no se traba ni cierra el juego en Android con la interfaz grande (alrededor del 180 %). "
                          "El APK ahora muestra su versión real en la información de la app de Android, así que instalar una versión nueva encima de la vieja la actualiza bien."),
                "link": None,
            },
        ],
    },
    {
        "id": "v0-9-1",
        "version": "0.9.1",
        "date": "2026-12-26",
        "when": L("26 December 2026", "26 de diciembre de 2026"),
        "headline": L("See every hit.", "Mirá cada golpe."),
        "lead": L("Big damage numbers, a damage readout on the N tablet and a fix at the Scarp shaft head.",
                  "Números de daño grandes, una lectura de daño en la tablet N y un arreglo en la boca del pozo de la Scarp."),
        "cards": [
            {
                "media": None,
                "title": L("Damage numbers", "Números de daño"),
                "text": L("Your hits now pop in large amber numbers. Power hits, heavy hits and kills get their own size, colour and tag, and quick hits stack instead of piling on top of each other. "
                          "A small plate beside the action bar shows your last hit and your damage per second.",
                          "Tus golpes ahora saltan en números grandes de color ámbar. Los golpes de poder, los golpes pesados y las bajas tienen su propio tamaño, color y etiqueta, y los golpes rápidos se apilan en vez de encimarse. "
                          "Una placa chica al lado de la barra de acciones muestra tu último golpe y tu daño por segundo."),
                "link": None,
            },
            {
                "media": None,
                "title": L("Measured damage on the N tablet", "Daño medido en la tablet N"),
                "text": L("The N tablet opens with what you actually dealt this session: last and best hit, damage per second over the last 10 s and your best 10 s, hits, kills and total damage, "
                          "next to the damage per second your sheet promises. Its rows also wrap now, so nothing hides under the bezel at large UI sizes.",
                          "La tablet N arranca con lo que realmente hiciste en la sesión: último golpe y mejor golpe, daño por segundo de los últimos 10 s y tus mejores 10 s, golpes, bajas y daño total, "
                          "al lado del daño por segundo que promete tu ficha. Además, sus filas ahora se acomodan, así que nada queda tapado por el borde con la interfaz grande."),
                "link": None,
            },
            {
                "media": None,
                "title": L("Fixes", "Arreglos"),
                "text": L("Your boots no longer sink into the pad when the lift drops you at the Scarp shaft head.",
                          "Tus botas ya no se hunden en la plataforma cuando el elevador te deja en la boca del pozo de la Scarp."),
                "link": None,
            },
        ],
    },
    {
        "id": "v0-9-0",
        "version": "0.9.0",
        "date": "2026-12-25",
        "when": L("25 December 2026", "25 de diciembre de 2026"),
        "headline": L("Read the rock.", "Leé la roca."),
        "cover": ("img", "news/bench_glint.webp"),
        "lead": L("Assay benches and a new skill, a quest log with bounties, and an old survey tablet that still tries to call home.",
                  "Bancos de ensayo y una habilidad nueva, un registro de misiones con recompensas y una vieja tablet de relevamiento que todavía intenta llamar a casa."),
        "cards": [
            {
                "media": ("img", "news/bench_glint.webp"),
                "title": L("Assay benches and the Geology skill", "Bancos de ensayo y la habilidad Geología"),
                "text": L("Your ore is worth more opened. Vesko runs two assay benches by his cart in Dustline's market, and Old Tamsin keeps one at Pump Station 9. "
                          "Turn the rock under the lamp, strike where the grain lines cross, and it splits: two clean strikes are enough, and the eighth always does it. "
                          "Every job trains Geology, a new skill that is never lost on death. New to it? Vesko's FIRST CUT walks you through your first split and pays you a geode.",
                          "Tu mineral vale más abierto. Vesko atiende dos bancos de ensayo junto a su carro en el mercado de Dustline, y la vieja Tamsin tiene uno en Pump Station 9. "
                          "Girá la roca bajo la lámpara, golpeá donde se cruzan las vetas y se parte: alcanzan dos golpes limpios, y el octavo siempre la abre. "
                          "Cada trabajo entrena Geología, una habilidad nueva que nunca se pierde al morir. ¿Recién empezás? FIRST CUT, de Vesko, te guía en tu primer corte y te paga con una geoda."),
                "link": ("wiki/assay.html", L("Geology & assay benches", "Geología y bancos de ensayo")),
            },
            {
                "media": ("img", "news/quest_log.webp"),
                "title": L("A quest log, and bounties", "Registro de misiones y recompensas"),
                "text": L("L (QST on touch) opens the quest log: every quest you carry, its step and your kill count. "
                          "Lister's board has its first repeatable bounty, SALT IN THE WOUND: eight Saltback Beetles or Brine Grubs under the Salt Pit for a 300 Metal drive, back on the board every 20 hours. "
                          "Hunt together: party members in the same zone within 30 m of a kill get it on their tally too.",
                          "L (QST en táctil) abre el registro de misiones: todas las que llevás, su paso y tu cuenta de bajas. "
                          "El tablero de Lister tiene su primera recompensa repetible, SALT IN THE WOUND: ocho Saltback Beetles o Brine Grubs bajo el Salt Pit por un drive de 300 Metal, que vuelve al tablero cada 20 horas. "
                          "Cazá en grupo: los integrantes del mismo mapa a menos de 30 m de una baja también la suman."),
                "link": ("wiki/quest-bounty-saltbacks.html", L("Salt In The Wound", "Salt In The Wound")),
            },
            {
                "media": ("img", "news/wayfarer_home.webp"),
                "title": L("WAYFARER OS on the M tablet", "WAYFARER OS en la tablet M"),
                "text": L("The M tablet turns out to be an old VDI field-survey unit, and it boots like one: nine apps on keys 1–9. "
                          "MAP, SURROUNDINGS (a scan of what is near), JOURNAL, CREW and SYSTEM; NET 261.6.66, which dials and dials and never quite connects; "
                          "RADIO and BESTIARY, still waiting for parts. And FILES: notes left on the unit by whoever carried it before you. Read them.",
                          "La tablet M resulta ser una vieja unidad de relevamiento de campo de VDI, y arranca como tal: nueve apps en las teclas 1 a 9. "
                          "MAP, SURROUNDINGS (un escaneo de lo que tenés cerca), JOURNAL, CREW y SYSTEM; NET 261.6.66, que marca y marca y nunca termina de conectar; "
                          "RADIO y BESTIARY, que todavía esperan piezas. Y FILES: notas que dejó en la unidad quien la llevaba antes que vos. Leelas."),
                "link": None,
            },
            {
                "media": ("img", "news/bench_split.webp"),
                "title": L("Concentrate, geodes, eleven specimens", "Concentrado, geodas, once especímenes"),
                "text": L("Ore splits into concentrate worth two to four times the raw lump; Vesko, Mama Zuri and Fuse buy it. "
                          "Now and then a geode turns up: in the rock, at a drill face, or on burrowing creatures and mining machines. "
                          "Split a geode and one of eleven specimens comes out, logged in your catalogue with a line of its own. Some are very rare. "
                          "Friends can walk up to your bench and watch (E).",
                          "El mineral se parte en concentrado que vale de dos a cuatro veces el terrón crudo; lo compran Vesko, Mama Zuri y Fuse. "
                          "A veces aparece una geoda: en la roca, en un frente de perforación o encima de criaturas de las galerías y máquinas mineras. "
                          "Partí una geoda y sale uno de once especímenes, que se anota en tu catálogo con una línea propia. Algunos son muy raros. "
                          "Tus amigos pueden acercarse a tu banco y mirar (E)."),
                "link": ("wiki/assay.html#specimens", L("The eleven specimens", "Los once especímenes")),
            },
            {
                "media": None,
                "title": L("Find your party", "Encontrá a tu grupo"),
                "text": L("Party members in your zone show on the radar as cyan diamonds; out of range, an arrow on the rim points the way, with the distance. "
                          "They also appear on the M tablet's maps, and the party panel shows how far away each one is.",
                          "Los integrantes de tu grupo en el mismo mapa aparecen en el radar como rombos cian; fuera de alcance, una flecha en el borde marca hacia dónde y a qué distancia. "
                          "También aparecen en los mapas de la tablet M, y el panel del grupo muestra a cuánto está cada uno."),
                "link": ("wiki/party.html#locator", L("Party", "Grupo")),
            },
            {
                "media": None,
                "title": L("A world that talks back", "Un mundo que contesta"),
                "text": L("Townsfolk mutter as you pass, the Outpost PA crackles into your field log, and towns and tunnels have their own sound and drifting dust. "
                          "Too much? Settings › WORLD AMBIENCE: AUTO, FULL, NO DUST or OFF.",
                          "La gente murmura cuando pasás, los parlantes del Outpost se cuelan en tu registro de campo, y pueblos y túneles tienen su propio sonido y polvo flotando. "
                          "¿Demasiado? Ajustes › WORLD AMBIENCE: AUTO, FULL, NO DUST u OFF."),
                "link": None,
            },
            {
                "media": ("img", "news/server_restart.webp"),
                "title": L("Server notices and the daily save", "Avisos del servidor y el guardado diario"),
                "text": L("Messages from the server now show at the top of the screen. Every day at 06:00 (UTC-3) the server saves and restarts: "
                          "you get a warning 5 minutes, 1 minute and 10 seconds before, with a live countdown, and you can reconnect about a minute later.",
                          "Los mensajes del servidor ahora aparecen arriba de la pantalla. Todos los días a las 06:00 (UTC-3) el servidor guarda y se reinicia: "
                          "te avisa 5 minutos, 1 minuto y 10 segundos antes, con una cuenta regresiva, y podés volver a entrar más o menos un minuto después."),
                "link": None,
            },
            {
                "media": None,
                "title": L("Fixes", "Arreglos"),
                "text": L("A full bag no longer keeps you from logging in: if your class weapon has no room, you come in without it. "
                          "At a bench, whatever does not fit in your cargo drops at your feet, and the rock picker warns BAG FULL before you start.",
                          "Un inventario lleno ya no te impide entrar: si tu arma de clase no entra, llegás sin ella. "
                          "En un banco, lo que no entra en tu inventario cae a tus pies, y el selector de rocas avisa BAG FULL antes de empezar."),
                "link": None,
            },
        ],
    },
    {
        "id": "v0-8-0",
        "version": "0.8.0",
        "date": "2026-11-08",
        "when": L("8 November 2026", "8 de noviembre de 2026"),
        "headline": L("Back where you left off.", "De vuelta donde lo dejaste."),
        "cover": ("img", "news/ground_drag.webp"),
        "lead": L("A small update about what lies on the floor, and about where you wake up.",
                  "Una actualización chica sobre lo que queda tirado en el piso y sobre dónde te despertás."),
        "cards": [
            {
                "media": ("img", "news/login_spot.webp"),
                "title": L("Log in where you logged out", "Entrás donde saliste"),
                "text": L("Same zone, same spot, same facing. Died before logging out? You start at your respawn point, as always. "
                          "Left inside an excavation? You come back beside the drillship. On a bike? On foot, where you would have got off. "
                          "Your first login after this update still starts at the respawn point.",
                          "Misma zona, mismo lugar, misma orientación. ¿Moriste antes de salir? Arrancás en tu punto de reaparición, como siempre. "
                          "¿Saliste dentro de una excavación? Volvés al lado del buque perforador. ¿En moto? A pie, donde te habrías bajado. "
                          "El primer ingreso después de esta actualización todavía arranca en el punto de reaparición."),
                "link": ("wiki/death.html", L("Death & respawn", "Muerte y reaparición")),
            },
            {
                "media": ("img", "news/ground_drag.webp"),
                "title": L("Kick it across the floor", "Pateá las cosas por el piso"),
                "text": L("Press on an item lying within reach and drag it: a ring shows where it will land, green if it can go, red with the reason if not "
                          "(too far, something in the way, no floor). Throws reach about 6 m. Drop it on your loadout to pick it up. "
                          "On touch: long-press, then drag. Cargo dragged out of a window lands on the marked spot too.",
                          "Apretá sobre un objeto que tengas al alcance y arrastralo: un anillo marca dónde va a caer, verde si puede ir, rojo con el motivo si no "
                          "(muy lejos, algo en el medio, no hay piso). Llega a unos 6 m. Soltalo sobre tu equipo para levantarlo. "
                          "En táctil: mantené apretado y arrastrá. La carga que sacás de una ventana también cae en el lugar marcado."),
                "link": ("manual.html#carry", L("Field Manual · Logistics", "Manual de campo · Logística")),
            },
            {
                "media": ("img", "news/ground_ammo.webp"),
                "title": L("Ammo you can actually see", "Munición que se ve"),
                "text": L("Dropped ammunition now stands on its pickup ring as its icon, like coins do, instead of a cartridge too small to find.",
                          "La munición tirada ahora aparece parada sobre su anillo como su ícono, igual que las monedas, y no como un cartucho tan chico que no se encontraba."),
                "link": ("wiki/ammunition.html", L("Ammunition & energy weapons", "Munición y armas de energía")),
            },
        ],
    },
    {
        "id": "v0-7",
        "version": "0.7.x",
        "date": "2026-11-03",
        "when": L("3–4 November 2026", "3–4 de noviembre de 2026"),
        "headline": L("The Underworks open.", "Abren The Underworks."),
        "lead": L("Five floors under C-3 and the Salt Pit, joined 140 m down by an old haul tunnel with one lit room on it.",
                  "Cinco pisos bajo C-3 y el Salt Pit, unidos a 140 m por un viejo túnel de acarreo con un solo cuarto iluminado."),
        "cards": [
            {
                "media": ("shot", "shots/world_underworks_station"),
                "title": L("Five new floors below", "Cinco pisos nuevos abajo"),
                "text": L("Bore Station and Bore Foot under C-3, the Old Workings and Haul East behind the Salt Pit's ADIT 1, and Haul Level 140 between them. "
                          "Pump Station 9, halfway along the tunnel, is the only safe room down there: a doctor, a trader, a map table. Ride the Bore Cage down from the C-3 rig; a Tube in the Old Workings is the quick way back up.",
                          "Bore Station y Bore Foot bajo C-3, The Old Workings y Haul East detrás del ADIT 1 del Salt Pit, y Haul Level 140 entre los dos. "
                          "Pump Station 9, a mitad del túnel, es el único cuarto seguro allá abajo: un médico, un comerciante, una mesa de mapas. Bajá en la Bore Cage desde la plataforma de C-3; un Tube en The Old Workings es el atajo de vuelta arriba."),
                "link": ("world.html#underworks", L("World · The Underworks", "Mundo · The Underworks")),
            },
            {
                "media": ("shot", "shots/world_underworks_charging_bay"),
                "title": L("Eight new creatures", "Ocho criaturas nuevas"),
                "text": L("Rustbound machines on the C-3 side (Haul Crawler, Sapper Pod, Line Android, Picket Walker) and mutants and Burrowborn on the salt side "
                          "(Brine Grub, Saltback Beetle, Hollow Man, Brute). Sapper Pods blow themselves up: shoot them before they reach you.",
                          "Máquinas Rustbound del lado de C-3 (Haul Crawler, Sapper Pod, Line Android, Picket Walker) y mutantes y Burrowborn del lado de la sal "
                          "(Brine Grub, Saltback Beetle, Hollow Man, Brute). Los Sapper Pods se hacen volar: bajalos antes de que te alcancen."),
                "link": ("bestiary.html", L("Bestiary", "Bestiario")),
            },
            {
                "media": ("mob", "npc.burrowborn_pit_wyrm"),
                "title": L("Brine and Teeth", "Brine and Teeth"),
                "text": L("Lister's new contract sends you into the Old Workings after the Pit Wyrm. It is not always home: now and then it comes up through the brine, "
                          "and the whole floor feels it coming.",
                          "El contrato nuevo de Lister te manda a The Old Workings a buscar al Pit Wyrm. No siempre está: cada tanto sube por la salmuera "
                          "y todo el piso lo siente venir."),
                "link": ("wiki/quest-contract-brine.html", L("The contract", "El contrato")),
            },
            {
                "media": ("shot", "shots/world_underworks_wyrm_lair"),
                "title": L("Lived-in, and lit", "Habitado, y con luz"),
                "text": L("Every floor got dressed: bunks, a stove and a clinic at Pump Station 9, lamp posts down the haul tunnel (some dead), a stalled ore train, "
                          "brine pools, nests and bones. And brighter, so you can see where you are going.",
                          "Se vistió cada piso: cuchetas, una estufa y una enfermería en Pump Station 9, faroles por el túnel (algunos muertos), un tren de mineral parado, "
                          "piletas de salmuera, nidos y huesos. Y más luz, para que veas por dónde vas."),
                "link": ("wiki/zone-haul-level-140.html", L("Haul Level 140", "Haul Level 140")),
            },
            {
                "media": ("term", ["guest@outpost-7:~$ connect", "DEEPKIN", "1 DEPOT   2 BANK   3 MARKET"]),
                "title": L("Terminals: just type connect", "Terminales: escribí connect y listo"),
                "text": L("A depot terminal logs in with a plain connect, no address needed. On phones a typing row opens the keyboard, the view lifts above it, "
                          "and BACK stands in for Esc.",
                          "Una terminal de depósito entra con un simple connect, sin dirección. En el celular una fila de escritura abre el teclado, la vista sube por encima "
                          "y BACK hace de Esc."),
                "link": ("wiki/computers.html", L("Computers & depot", "Computadoras y depósito")),
            },
            {
                "media": ("shot", "shots/combat_aim_desktop"),
                "title": L("A quieter aim line", "Una línea de mira más discreta"),
                "text": L("The ranged aim indicator now shows only while you hold right-click, so it stays out of the way the rest of the time.",
                          "El indicador de puntería a distancia ahora aparece solo mientras mantenés el clic derecho, así no molesta el resto del tiempo."),
                "link": ("manual.html#aiming", L("Field Manual · Aiming", "Manual de campo · Puntería")),
            },
        ],
    },
    {
        "id": "early-november",
        "version": L("Early November", "Principios de noviembre"),
        "date": "2026-11-02",
        "when": L("2–3 November 2026", "2–3 de noviembre de 2026"),
        "headline": L("Aim every shot.", "Apuntá cada disparo."),
        "lead": L("Ranged combat stops choosing for you, batteries work like potions, and the bank pays at every counter.",
                  "El combate a distancia deja de elegir por vos, las baterías funcionan como pociones y el banco paga en cada mostrador."),
        "cards": [
            {
                "media": ("shot", "shots/combat_aim_touch"),
                "title": L("Aimed shots", "Disparos apuntados"),
                "text": L("Ranged weapons no longer pick a target. Left-click fires at the cursor, hold to keep firing; walls stop shots and the shotgun throws a cone. "
                          "On touch: hold ATTACK, drag off it to steer, release to fire. Melee is unchanged.",
                          "Las armas a distancia ya no eligen blanco. El clic izquierdo dispara al cursor, mantenelo para seguir tirando; las paredes frenan los tiros y la escopeta abre en cono. "
                          "En táctil: mantené ATTACK, arrastrá fuera del botón para apuntar y soltá para disparar. El cuerpo a cuerpo no cambia."),
                "link": ("manual.html#aiming", L("Field Manual · Aiming", "Manual de campo · Puntería")),
            },
            {
                "media": ("icon", "item.battery.quickcell_ii"),
                "title": L("Quick-charge", "Carga rápida"),
                "text": L("Use a spare cell from its hotkey, or double-click it, and 30 % of your energy pool comes back at once (35 % with a quick cell), even mid-fight. "
                          "1.5 s between charges.",
                          "Usá una celda de repuesto desde su tecla, o con doble clic, y vuelve de una el 30 % de tu reserva de energía (35 % con una celda rápida), también en plena pelea. "
                          "1,5 s entre cargas."),
                "link": ("wiki/batteries.html", L("Batteries & recharge", "Baterías y recarga")),
            },
            {
                "media": ("shot", "shots/world_dustline_exchange"),
                "title": L("The bank at every counter", "El banco en cada mostrador"),
                "text": L("Every trader takes the coins you carry first and your bank balance for the rest. What you sell goes straight into the bank.",
                          "Cada comerciante cobra primero con las monedas que llevás y el resto del saldo del banco. Lo que vendés va directo al banco."),
                "link": ("wiki/trading.html", L("Trading & shops", "Comercio y tiendas")),
            },
            {
                "media": ("shot", "shots/world_dustline_barbican"),
                "title": L("The Frontier Gate barbican", "La barbacana del Frontier Gate"),
                "text": L("Dustline's gate grew a barbican: a walled container yard between the outer gate and the city gate.",
                          "La puerta de Dustline ganó una barbacana: un patio amurallado de contenedores entre la puerta exterior y la de la ciudad."),
                "link": ("wiki/zone-dustline.html", L("Dustline", "Dustline")),
            },
        ],
    },
    {
        "id": "late-october",
        "version": L("Late October", "Fines de octubre"),
        "date": "2026-10-25",
        "when": L("25–28 October 2026", "25–28 de octubre de 2026"),
        "headline": L("Energy that grows with you.", "Energía que crece con vos."),
        "lead": L("Bigger batteries, names over every head, faster trading and a game that fits a phone.",
                  "Baterías más grandes, nombres sobre cada cabeza, comercio más rápido y un juego que entra en un celular."),
        "cards": [
            {
                "media": ("icon", "item.battery.canister_vi"),
                "title": L("Energy and battery tiers II–VI", "Energía y baterías de nivel II a VI"),
                "text": L("Your energy pool now grows with your level and depends on your class, and batteries come in tiers II to VI: quick, stable and bulk cells among them. "
                          "Out of combat, energy trickles back slowly on its own.",
                          "Tu reserva de energía ahora crece con tu nivel y depende de tu clase, y las baterías vienen en niveles II a VI, con celdas rápidas, estables y de gran capacidad. "
                          "Fuera de combate la energía vuelve sola, de a poco."),
                "link": ("wiki/batteries.html", L("Batteries & recharge", "Baterías y recarga")),
            },
            {
                "media": ("img", "news/nameplates.webp"),
                "title": L("Nameplates, Look and +XP", "Nombres, Mirar y +XP"),
                "text": L("Everyone shows a name and level overhead. Shift-click anything to Look at it (long-press on touch). "
                          "Experience now floats up over the creature that paid it.",
                          "Todos muestran nombre y nivel sobre la cabeza. Shift + clic sobre cualquier cosa para Mirarla (mantener apretado en táctil). "
                          "La experiencia ahora sube flotando sobre la criatura que la dio."),
                "link": ("wiki/experience.html", L("Experience & levels", "Experiencia y niveles")),
            },
            {
                "media": ("icon", "item.currency.metal_coin"),
                "title": L("SELL ALL, SORT, MAX", "SELL ALL, SORT, MAX"),
                "text": L("Sell everything a trader buys in one go, sort and merge your cargo and the depot with one button, and BUY stops at what you can carry, with a MAX button.",
                          "Vendé todo lo que un comerciante compra de una vez, ordená y juntá tu carga y el depósito con un botón, y BUY se frena en lo que podés llevar, con un botón MAX."),
                "link": ("wiki/trading.html", L("Trading & shops", "Comercio y tiendas")),
            },
            {
                "media": ("mob", "npc.rustbound_sluice_maw"),
                "title": L("The Sluice Maw", "El Sluice Maw"),
                "text": L("A rooted Rustbound heavy now guards the Floodlands' quay and marsh. And the Acid Spitter gathers acid in its throat before it spits: watch for it.",
                          "Un pesado Rustbound, clavado en su lugar, ahora custodia el muelle y el pantano de Floodlands. Y el Acid Spitter junta ácido en la garganta antes de escupir: atento."),
                "link": ("wiki/mob-rustbound-sluice-maw.html", L("Sluice Maw", "Sluice Maw")),
            },
            {
                "media": None,
                "title": L("Made for touch", "Hecho para táctil"),
                "text": L("An Esc menu (resume, settings, log out, quit), optional on-screen touch controls, a UI scale that starts bigger on phones, "
                          "and login fields that stay above the soft keyboard.",
                          "Un menú Esc (seguir, ajustes, salir de la sesión, cerrar), controles táctiles en pantalla opcionales, una escala de interfaz que arranca más grande en celulares "
                          "y campos de ingreso que quedan por encima del teclado."),
                "link": ("manual.html#touch", L("Field Manual · Phones & tablets", "Manual de campo · Celulares y tablets")),
            },
        ],
    },
]

COMING = {
    "kicker": L("Coming next · not in the game yet", "Lo que viene · todavía no está en el juego"),
    "items": [
        (L("More for the tablet", "Más para la tablet"),
         L("RADIO and BESTIARY are still locked on WAYFARER OS.", "RADIO y BESTIARY todavía están bloqueadas en WAYFARER OS.")),
        (L("A second chip slot", "Una segunda ranura de chip"),
         L("MOD II is on the loadout but still locked, and every chip is MOD I for now.", "MOD II ya está en el equipo pero sigue bloqueada, y por ahora todos los chips son MOD I.")),
        (L("A first-arrival intro", "Una intro de llegada"),
         L("A short arrival for new operators before the Outpost.", "Una llegada corta para los operadores nuevos antes del Outpost.")),
    ],
}
