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
        (L("A quest log", "Un registro de misiones"),
         L("Every quest you carry, its step and your progress, in one window.", "Todas tus misiones, su paso y tu avance, en una sola ventana.")),
        (L("Bounties on Lister's board", "Recompensas en el tablero de Lister"),
         L("Kill-count contracts that go back up on the board after a while: hunt, collect, repeat.",
           "Contratos por cantidad de bajas que vuelven al tablero al rato: cazá, cobrá, repetí.")),
        (L("Party credit for quest kills", "Bajas compartidas en grupo"),
         L("Party members standing near a kill get it on their quest too.", "Los del grupo que estén cerca de una baja también la suman a su misión.")),
        (L("A livelier world", "Un mundo más vivo"),
         L("Townsfolk talking as you pass, announcements over the town speakers, and ambient sound in towns and tunnels.",
           "Gente que habla cuando pasás, avisos por los parlantes del pueblo y sonido ambiente en pueblos y túneles.")),
    ],
}
