"""What's new / Novedades (2026-12-25): release notes for the players, EN + ES (voseo).

One entry per release, newest first: 0.13.1 (2026-12-28, the Lower Warrens, improved weapons, mineral balance, the
house radio and records) and 0.13.0 (2026-12-27), which also holds what 0.11.0 and 0.12.0
brought (merged at the owner's request on 2026-12-27; headline and the first six cards in the owner's order). The 0.10.1 entry and the *Coming next* block were removed on 2026-12-26. Adding a release = adding an entry at the top of RELEASES; the home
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
        "id": "v0-17-0",
        "version": "0.17.0",
        "date": "2027-01-02",
        "when": L("2 January 2027", "2 de enero de 2027"),
        "headline": L("Verdant Reach opens: a city of scientists, death cover, new gear and skills that train as you fight.",
                      "Se abre Verdant Reach: una ciudad de científicos, cobertura ante la muerte, equipo nuevo y habilidades que entrenan peleando."),
        "cover": ("shot", "home/verdant_iris"),
        "lead": L("The biggest update since the Warrens: a new city, new places to hunt and a safety net for hard deaths. Update your game: the old version cannot join.",
                  "La actualización más grande desde los Warrens: una ciudad nueva, lugares nuevos para cazar y una red para las muertes duras. Actualizá el juego: la versión vieja no entra."),
        "cards": [
            {
                "media": ("shot", "home/verdant_iris"),
                "wide": True,
                "title": L("Verdant Reach: CLEAN WATER", "Verdant Reach: AGUA LIMPIA"),
                "text": L("Vesko in Dustline has a job from level 15: CLEAN WATER. It leads to the Iris, a living gate in the Sump's dam. Behind it wait the Spillway Locks and the Canopy Terraces. A council of scientists rules there, and they trust only samples.",
                          "Vesko, en Dustline, tiene un trabajo desde el nivel 15: AGUA LIMPIA. Lleva al Iris, una puerta viva en la represa del Sump. Detrás esperan los Spillway Locks y los Canopy Terraces. Ahí manda un consejo de científicos, y sólo confían en muestras."),
                "link": ("wiki/quest-verdant-clean-water.html", L("CLEAN WATER", "AGUA LIMPIA")),
            },
            {
                "media": ("term", ["VANTAGE ASSURANCE · CLAIMS", "> COVER POLICY ×3", "> SALVAGE TAG", "> ASH SAINT · BLESSING"]),
                "title": L("Cover for hard deaths", "Cobertura para las muertes duras"),
                "text": L("From level 8, a death costs more unless you are covered. Ivette at Vantage Assurance sells up to three policies. Each one lowers the XP and skill you lose. A salvage tag keeps your remains yours. The Ash Saint in the Warrens blesses you cheaply. Below level 8, cover is free.",
                          "Desde el nivel 8, morir cuesta más si no tenés cobertura. Ivette, en Vantage Assurance, vende hasta tres pólizas. Cada una baja la XP y la habilidad que perdés. Una etiqueta de rescate deja tus restos sólo para vos. El Ash Saint, en los Warrens, te bendice barato. Debajo del nivel 8 la cobertura es gratis."),
                "link": ("wiki/death.html", L("Death", "La muerte")),
            },
            {
                "media": ("icon", "item.weapon.wyrmtooth_saw"),
                "title": L("New gear, now in 3D", "Equipo nuevo, ahora en 3D"),
                "text": L("Six weapons, three shields and three tier-3 armour sets close the gaps between tiers. There is also the Survey Pack and the Kestrel II and III drones. Helmets got new sources. Every item page here now turns the model in 3D.",
                          "Seis armas, tres escudos y tres juegos de armadura de rango 3 cierran los huecos entre rangos. También está la mochila Survey y los drones Kestrel II y III. Los cascos tienen fuentes nuevas. Cada ficha de objeto acá ahora gira el modelo en 3D."),
                "link": ("items.html", L("Items", "Objetos")),
            },
            {
                "media": ("term", ["> KILL · +420 XP", "> BLADES · +210 SKILL XP", "> CATCH-UP ×2.4", "> PERK POINT +1"]),
                "title": L("Skills train as you fight", "Las habilidades entrenan peleando"),
                "text": L("Every kill now trains the weapon that dealt the damage. If your skill falls behind your level, it learns faster, up to three times. Each level gives a perk point: a training boost or a small passive.",
                          "Cada muerte ahora entrena el arma que hizo el daño. Si tu habilidad queda atrás de tu nivel, aprende más rápido, hasta tres veces. Cada nivel da un punto de mejora: un impulso de entrenamiento o una ventaja chica."),
                "link": ("wiki/skills.html", L("Skills & powers", "Habilidades y poderes")),
            },
            {
                "media": ("shot", "home/nursery"),
                "title": L("New places to hunt", "Lugares nuevos para cazar"),
                "text": L("The Sump's reaches hide new Bloom kin. Under the Fungal Depths lies the Rot Nursery and its Queen. The Old Tunnels still run on a timetable. The Westgate Canyons lead to Ironhaven's sealed gate. The Salt Coast waits south of the Pit.",
                          "Los rincones del Sump esconden parientes nuevos del Bloom. Debajo de las Fungal Depths está la Rot Nursery y su Reina. The Old Tunnels todavía siguen un horario. Los Westgate Canyons llevan a la puerta sellada de Ironhaven. La Salt Coast espera al sur del Pit."),
                "link": ("world.html#map", L("The map", "El mapa")),
            },
            {
                "media": ("mob", "npc.bloom_rot_queen"),
                "title": L("New creatures", "Criaturas nuevas"),
                "text": L("Meet the Rot Queen, her Brood Sacs and Larvae, the Bog Warden and the Mire Sporelings. In the Old Tunnels, the Lineworks send a Dispatcher and a Tunnel Weaver.",
                          "Conocé a la Rot Queen, sus Brood Sacs y Larvas, el Bog Warden y los Mire Sporelings. En The Old Tunnels, los Lineworks mandan un Dispatcher y un Tunnel Weaver."),
                "link": ("bestiary.html", L("Bestiary", "Bestiario")),
            },
            {
                "media": ("term", ["> GUIDE · YOUR PATH", "MELEE · FIREARMS · TECH", "LEVEL 8 · 15 · 20 · 25", "> QUESTS · 26"]),
                "title": L("On this site: a guide and every quest", "En este sitio: una guía y todas las misiones"),
                "text": L("New here? The guide walks you from the Outpost to Ironhaven's gate, one fork at a time. The Quests page lists every quest with filters.",
                          "¿Recién llegás? La guía te lleva del Outpost a la puerta de Ironhaven, un cruce a la vez. La página de Misiones lista todas, con filtros."),
                "link": ("guide.html", L("The guide", "La guía")),
            },
        ],
    },
    {
        "id": "v0-13-1",
        "version": "0.13.1",
        "date": "2026-12-28",
        "when": L("28 December 2026", "28 de diciembre de 2026"),
        "headline": L("Go down: the Lower Warrens, rare drops are in, ore with weight, a radio at home and the Scarp–Sump road.",
                      "Bajá, papacho: los Lower Warrens, llegaron los drops raros, mineral que pesa, radio en casa y el camino Scarp–Sump."),
        "cover": ("shot", "shots/world_scarp"),
        "lead": L("A market under the city, better weapons from tough creatures, mining that rewards going deeper and two new things to use in your house. Update your game: the old version cannot join.",
                  "Un mercado bajo la ciudad, armas mejores de criaturas duras, minería que premia bajar más hondo y dos cosas nuevas para usar en tu casa. Actualizá el juego: la versión vieja no entra."),
        "cards": [
            {
                "media": ("term", ["STAIRS DOWN · THE LOWER WARRENS", "OLD CONCOURSE · PLATFORM 1", "ROOMS · THE FENCE · BROTH", "MEDIC · RUMOURS · THE DRAIN"]),
                "wide": True,
                "title": L("The Lower Warrens", "Los Lower Warrens"),
                "text": L("Stairs off Dustline's Gate Road go down to the old station platform under the city. Kobi the fence buys scrap, servos and ore and sells rounds, Old Tam sells empanadas, Doc Vell sells capsules, Mother Ossa's rooms are full and Whisper sells rumours. Behind Brand's gate is the Drain: Brood and Red Mandibles, and Whisper's bounty THE DRAIN pays a drive every 20 hours. The West Line, the North Line and the Undergrid hatch are sealed.",
                          "Una escalera desde la Gate Road de Dustline baja al andén de la vieja estación bajo la ciudad. Kobi, el reducidor, compra chatarra, servos y mineral y vende balas; el viejo Tam vende empanadas, Doc Vell vende cápsulas, los cuartos de Mother Ossa están llenos y Whisper vende rumores. Detrás del portón de Brand está el Drain: Brood y Red Mandibles, y la recompensa de Whisper, THE DRAIN, paga un drive cada 20 horas. La West Line, la North Line y la escotilla del Undergrid están selladas."),
                "link": ("wiki/zone-dustline-warrens.html", L("The Lower Warrens", "Los Lower Warrens")),
            },
            {
                "media": ("term", ["> LOOT · ELITE KILL", "IMPROVED ×2", "SERRATED STRATA KATANA OF REACH", "SELL? · KEEP / SELL"]),
                "title": L("Rare drops are in", "Llegaron los drops raros"),
                "text": L("Creatures of hunting tier T3 and up can drop a better weapon: 10% of a normal creature's weapon drops, 30% of an elite's, 50% of a boss's, 75% of a rare spawn's, plus a small extra roll on every kill. One improvement, or two (one time in four), from ten: Honed, Tuned, Long, Serrated and more. At most halfway to the next tier. The item card shows the real numbers, traders pay ×1.5 or ×2 and ask before you sell, and machines don't bleed.",
                          "Las criaturas de rango de caza T3 para arriba pueden soltar un arma mejor: el 10% de las armas que suelta una común, el 30% de las de un élite, el 50% de las de un jefe, el 75% de las de una aparición rara, más una tirada chica extra en cada muerte. Una mejora, o dos (una vez de cada cuatro), entre diez: Honed, Tuned, Long, Serrated y más. Como mucho, a mitad de camino del rango siguiente. La tarjeta del objeto muestra los números reales, los comerciantes pagan ×1,5 o ×2 y preguntan antes de vender, y las máquinas no sangran."),
                "link": ("wiki/improved-weapons.html", L("Improved weapons", "Armas mejoradas")),
            },
            {
                "media": ("icon", "item.ore.ilmenite"),
                "title": L("Mining that goes deeper", "Minería que baja más hondo"),
                "text": L("Ore weighs now (1.5–2 kg a lump, 25 to a stack): bring a bike. Cinder Ilmenite, a new tier-4 ore, waits in the Cinder Deep, Haul East, the Old Workings and the Bore Foot: $11 raw, $27 as concentrate. Lumenita moved deeper. Hard rock wants Odo's Vein Cutter ($950); the starter drill still cuts it, slowly. Vesko buys Lumenita, the VDI agent buys Relic Fragments, and what a face drops is yours for 15 s.",
                          "Ahora el mineral pesa (1,5 a 2 kg por terrón, 25 por pila): traé una moto. Cinder Ilmenite, un mineral nuevo de rango 4, espera en The Cinder Deep, Haul East, las Old Workings y el Bore Foot: $11 en bruto, $27 como concentrado. La Lumenita se fue más abajo. La roca dura pide el Vein Cutter de Odo ($950); el taladro inicial igual la corta, despacio. Vesko compra Lumenita, el agente de VDI compra Relic Fragments, y lo que suelta una veta es tuyo por 15 s."),
                "link": ("wiki/geology.html", L("Rocks and drill power", "Rocas y potencia de taladro")),
            },
            {
                "media": ("term", ["VDI-80 · OPERATOR RECORDS", "RECORDS · ARCHIVE", "★ BOSSES DEFEATED", "OLD SET · ROOM RADIO"]),
                "title": L("A radio and your records at home", "Radio y registros en casa"),
                "text": L("The old set on your bench is a radio now: Dustline's stations plus Rust FM and the Outpost PA, playing while you stay. The old terminal in the corner keeps your records: every creature you have killed, bosses, your deepest point, the level doors you passed, your specimens and quests, and every log you have read, ready to read again.",
                          "El aparato viejo de tu banco ahora es una radio: las estaciones de Dustline más Rust FM y el PA del Outpost, sonando mientras te quedes. La terminal vieja del rincón guarda tus registros: cada criatura que mataste, los jefes, tu punto más profundo, las puertas de nivel que pasaste, tus especímenes y misiones, y cada registro que leíste, listo para releer."),
                "link": ("wiki/houses.html#radio-records", L("Your house", "Tu casa")),
            },
            {
                "media": ("term", ["SKILLS · K", "PERK · IN HAND", "YOUR BEST DPS", "SKILL 20 → TIER III"]),
                "title": L("Skills in numbers", "Habilidades en números"),
                "text": L("Tap a skill on the K screen for its card: the damage your level adds, the perk in numbers, what the weapon in your hand hits and how many hits each hunting tier takes, your best DPS, and the time to your next level and next tier of weapons.",
                          "Tocá una habilidad en la pantalla K para ver su tarjeta: el daño que suma tu nivel, la ventaja en números, cuánto pega el arma que tenés en la mano y cuántos golpes pide cada rango de caza, tu mejor DPS y el tiempo hasta tu próximo nivel y tu próximo rango de armas."),
                "link": ("wiki/skills.html", L("Skills & powers", "Habilidades y poderes")),
            },
            {
                "media": ("shot", "shots/world_floodlands"),
                "title": L("A road and real water", "Un camino y agua de verdad"),
                "text": L("A trail now joins the Scarp and the Sump, under a rope bridge. The Floodlands' lagoons are open water, with lit stilt camps and an island hamlet across them. The Outpost, the Threshold, the Shallows, the Castoff Hideout and the Pump Works got lamps, belts and pipes, and stair pits got kerbs and railings.",
                          "Un sendero ahora une el Scarp con el Sump, bajo un puente colgante. Las lagunas de los Floodlands son agua abierta, con campamentos sobre pilotes iluminados y un caserío en una isla del otro lado. El Outpost, The Threshold, The Shallows, el Castoff Hideout y The Pump Works tienen lámparas, cintas y caños, y los pozos de escalera tienen cordón y baranda."),
                "link": ("world.html#map", L("World map", "Mapa del mundo")),
            },
            {
                "media": ("icon", "item.weapon.arc_emitter"),
                "title": L("Sound and fixes", "Sonido y arreglos"),
                "text": L("The Relay Carbine zaps like a railgun and the Arc Emitter has a heavier arc. Geology finds got new finishes. The two chalked faces by the Threshold lift grow back fast for newcomers on Fresh Boots and at the usual pace for everyone else. Your house desk plate can be picked again.",
                          "La Relay Carbine suena como un cañón de riel y el Arc Emitter tiene un arco más pesado. Los hallazgos de geología tienen terminaciones nuevas. Las dos vetas marcadas con tiza junto al elevador de The Threshold vuelven rápido para los recién llegados en Fresh Boots y al ritmo de siempre para los demás. La placa sobre el escritorio de tu casa se puede volver a elegir."),
                "link": None,
            },
        ],
    },
    {
        "id": "v0-13-0",
        "version": "0.13.0",
        "date": "2026-12-27",
        "when": L("27 December 2026", "27 de diciembre de 2026"),
        "headline": L("Tune in: radio, geology, 7 bikes, a new HUD, eleven new quests and rare drops.",
                      "Sintonizá, papacho: radio, geología, 7 motos, HUD nuevo, once misiones nuevas y drops raros."),
        "cover": ("img", "news/v0110_dustline_market.webp"),
        "lead": L("A radio for your unit, rocks worth opening, seven bikes, a screen made for thumbs and new work. Plus: combat that answers at once, hunting tiers, level doors and real sound.",
                  "Una radio para tu unidad, rocas que vale la pena abrir, siete motos, una pantalla pensada para los pulgares y trabajo nuevo. Además: un combate que responde al toque, rangos de caza, puertas de nivel y sonido de verdad."),
        "cards": [
            {
                "media": ("radio", None),
                "wide": True,
                "title": L("Tune in", "Sintonizá"),
                "text": L("Sela Moro, by the dish in Dustline, fits an RX-1 radio in your unit (her quest DEAD BAY). Open M › RADIO and drag the dial: six stations, from the Dustline Tannoy to Rust FM, which plays music, and a voice that only reads numbers. Each new station levels the Radio skill, which you never lose. Try the dial here: hold the needle on a line until it locks.",
                          "Sela Moro, junto a la antena de Dustline, te instala una radio RX-1 (su misión DEAD BAY). Abrí M › RADIO y arrastrá el dial: seis estaciones, del Tannoy de Dustline a Rust FM, que pasa música, y una voz que sólo lee números. Cada estación nueva sube la habilidad Radio, que nunca perdés. Probá el dial acá: mantené la aguja sobre una línea hasta que enganche."),
                "link": ("wiki/radio.html", L("Stations and the Radio skill", "Estaciones y la habilidad Radio")),
            },
            {
                "media": ("img", "news/bench_glint.webp"),
                "title": L("Read the rock", "Leé la roca"),
                "text": L("Your ore is worth more opened. At an assay bench, strike where the grain lines cross: out comes concentrate worth two to four times the raw lump, and sometimes a geode with one of eleven specimens. Every split trains Geology, a skill you never lose. Ore faces grow back. Vesko's FIRST CUT, in Dustline's market, shows you how.",
                          "Tu mineral vale más abierto. En un banco de ensayo, golpeá donde se cruzan las vetas: sale concentrado que vale de dos a cuatro veces el terrón crudo, y a veces una geoda con uno de once especímenes. Cada corte entrena Geología, una habilidad que nunca perdés. Las vetas vuelven a crecer. FIRST CUT, de Vesko, en el mercado de Dustline, te enseña."),
                "link": ("wiki/assay.html", L("Geology & assay benches", "Geología y bancos de ensayo")),
            },
            {
                "media": ("img", "news/v0120_bikes.webp"),
                "title": L("Seven bikes", "Siete motos"),
                "text": L("Oksana sells seven, from the $1,500 Scrapper to the $12,000 Turbine: fuel, electric or hybrid. Each Vantage is one per server run. Tap a bike in her shop for its stats. Charge at GATE FUEL or the Caravan Yard post, or carry a power pack. Lend your bike with a key and take it back any time.",
                          "Oksana vende siete, desde la Scrapper de $1.500 hasta la Turbine de $12.000: a combustible, eléctricas o híbrida. Hay una de cada Vantage por reinicio del servidor. Tocá una moto en su taller para ver sus datos. Cargá en GATE FUEL o en el poste del Caravan Yard, o llevá un power pack. Prestá tu moto con una llave y recuperala cuando quieras."),
                "link": ("wiki/vehicles.html", L("Vehicles and keys", "Vehículos y llaves")),
            },
            {
                "media": ("term", ["FIELD HUD · TOUCH", "AUTO ON", "ATTACK · ✕ CANCEL", "TOTAL $16,515"]),
                "title": L("A new HUD", "HUD nuevo"),
                "text": L("Made for thumbs: health top left, target top centre, radar top right. AUTO walks for you on long trips; tap it again or pull back to stop. While you aim, a ✕ CANCEL spot drops the shot. Ammo has its own plate, and dialog replies are big enough for a finger. Shops show a big TOTAL in $, with a category bar at the weapon seller.",
                          "Pensado para los pulgares: vida arriba a la izquierda, objetivo al centro, radar a la derecha. AUTO camina por vos en los viajes largos; tocalo de nuevo o tirá para atrás para frenar. Mientras apuntás, un círculo ✕ CANCEL anula el disparo. La munición tiene su propia placa y las respuestas de los diálogos son grandes para el dedo. Las tiendas muestran un TOTAL grande en $, con barra de categorías en el armero."),
                "link": ("manual.html#touch", L("Playing on touch", "Jugar en pantalla táctil")),
            },
            {
                "media": ("mob", "npc.rustbound_chopper"),
                "title": L("Eleven new quests", "Once misiones nuevas"),
                "text": L("Nine people have eleven jobs for you: hunt the Ravager in its den, switch off the Chopper on the Switchyard, find Survey Team 3. Three bounties come back every 20 hours. With DEAD BAY, the radio quest, that makes twelve. And Fresh Boots, your first quest, is now quick: kit, a chip, one floor down and back with your first ore.",
                          "Nueve personas tienen once trabajos para vos: cazá al Ravager en su cueva, apagá al Chopper en el Switchyard, encontrá al Survey Team 3. Tres recompensas vuelven cada 20 horas. Con DEAD BAY, la de la radio, son doce. Y Fresh Boots, tu primera misión, ahora es rápida: equipo, un chip, un piso abajo y de vuelta con tu primer mineral."),
                "link": ("wiki/quests.html", L("All quests", "Todas las misiones")),
            },
            {
                "media": ("term", ["> LOOT · ELITE KILL", "RARE ● ●", "+ DAMAGE · + BLEED", "COMING NEXT UPDATE"]),
                "title": L("Rare drops", "Drops raros"),
                "text": L("Coming in the next update. Tough monsters, elites and bosses will sometimes drop a better weapon: one or two improvements, like more damage, speed, range or bleed. Gold marks on the icon show it. A lucky drop can beat anything in the shops.",
                          "Llega en la próxima actualización. Los monstruos duros, los élites y los jefes a veces van a soltar un arma mejor: una o dos mejoras, como más daño, velocidad, alcance o sangrado. Lo marcan unos puntos dorados en el ícono. Un drop con suerte le gana a cualquier arma de tienda."),
                "link": ("wiki/improved-weapons.html", L("Out in 0.13.1", "Ya en 0.13.1")),
            },
            {
                "media": ("shot", "shots/combat_aim_desktop"),
                "title": L("Combat that answers", "Un combate que responde"),
                "text": L("A strike pressed just before your weapon is ready is kept, not lost. Hold to keep striking. Your body stays turned to what you hit, even on the move. Hits land when the shot does, and creatures flinch, flash and stagger back.",
                          "Si apretás justo antes de que tu arma esté lista, el golpe no se pierde. Mantené apretado para seguir golpeando. Tu cuerpo sigue mirando a lo que golpeás, aunque te muevas. Los golpes llegan cuando llega el disparo, y las criaturas se sacuden, brillan y retroceden."),
                "link": ("manual.html#combat", L("Combat", "Combate")),
            },
            {
                "media": ("mob", "npc.dragon"),
                "title": L("Hunting tiers and level doors", "Rangos de caza y puertas de nivel"),
                "text": L("Every creature wears a tier, T1 and up. Its colour tells you how it compares with you: grey, green, yellow, orange, red. Maps show what you will meet (HUNTING T2–T4). Tiers 2–4 hit harder and pay more. Some doors want a level: the Warlord's Hall and the Switchyard 15; the Cinder Deep, Haul East and the Bore Foot 20.",
                          "Cada criatura lleva un rango, de T1 para arriba. Su color te dice cómo está frente a vos: gris, verde, amarillo, naranja, rojo. Los mapas muestran lo que vas a cruzar (HUNTING T2–T4). Los rangos 2 a 4 pegan más fuerte y dan más. Algunas puertas piden nivel: el salón del Warlord y el Switchyard, 15; The Cinder Deep, Haul East y el Bore Foot, 20."),
                "link": ("wiki/experience.html#hunting-tiers", L("Tiers and doors", "Rangos y puertas")),
            },
            {
                "media": ("term", ["RUST FM · 103.70 MHz", "NOW PLAYING:", "ISLE OF THE DEAD", "NIGHT ON BALD MOUNTAIN"]),
                "title": L("Real sound, and music in moments", "Sonido real y música en momentos"),
                "text": L("Weapons, blades, shields and the drill sound recorded. Footsteps change with the ground. Dustline's market has a crowd. Music is rare: the descent, a boss, the dawn after, from Isle of the Dead and Night on Bald Mountain. Want more? Lock Rust FM. Settings › SOUND has footstep and music sliders.",
                          "Las armas, las hojas, los escudos y el taladro suenan grabados. Los pasos cambian con el suelo. El mercado de Dustline tiene gentío. La música es rara: el descenso, un jefe, el amanecer después, con La isla de los muertos y Una noche en el Monte Pelado. ¿Querés más? Enganchá Rust FM. Ajustes › SOUND tiene barras para pasos y música."),
                "link": None,
            },
            {
                "media": ("img", "news/v0110_dustline_market.webp"),
                "title": L("Dustline, repainted", "Dustline, repintada"),
                "text": L("Each district has its own colours, signs and lamps. Robot arms work the forge, a coin robot runs the Exchange, the gas station got lit signs. Stairs, lifts and the Sump got real textures, the scrap buyer's junk is one solid heap, and boots rest on the floor everywhere.",
                          "Cada distrito tiene sus colores, carteles y lámparas. Brazos robot trabajan en la forja, un robot de monedas atiende el Exchange y la estación de servicio tiene carteles iluminados. Las escaleras, los elevadores y el Sump tienen texturas de verdad, la chatarra del comprador es una sola pila y las botas pisan el piso en todos lados."),
                "link": ("wiki/zone-dustline.html", L("Dustline", "Dustline")),
            },
            {
                "media": ("icon", "item.weapon.strata_katana"),
                "title": L("Tier II and III weapons", "Armas de Rango II y III"),
                "text": L("Ten new weapons across six skills. Rask sells seven Tier II pieces; the Strata Katana, Nightwire Knife and Press Hammer are Tier III, dropped by elites, bosses and VDI caches. Shops show what a piece needs before you buy, and traders buy their gear back at a quarter of the price.",
                          "Diez armas nuevas en seis habilidades. Rask vende siete de Rango II; la Strata Katana, el Nightwire Knife y el Press Hammer son de Rango III y los sueltan élites, jefes y cajas de VDI. Las tiendas muestran qué pide cada pieza antes de comprar, y los comerciantes recompran su equipo a un cuarto del precio."),
                "link": ("items.html#weapons", L("All weapons", "Todas las armas")),
            },
            {
                "media": ("term", ["> VDI FIELD ARCHIVE · PLAYBACK", "2148.", "THE NETWORK STOPS ANSWERING.", "What is left of us goes down."]),
                "title": L("Arrival, terminals and fixes", "Llegada, terminales y arreglos"),
                "text": L("Your first arrival is a short film; hold to skip it. Elevators show every floor (G, or USE on a phone). Depot terminals connect by themselves: press E. Busy maps stay joinable, the Pump Works Miner Units fight again, and the Android game is about 300 MB smaller.",
                          "Tu primera llegada es una película corta; mantené apretado para saltearla. Los elevadores muestran todos los pisos (G, o USE en el celular). Las terminales del depósito se conectan solas: apretá E. Los mapas llenos ya no rechazan a nadie, los Miner Units de The Pump Works vuelven a pelear y en Android el juego pesa unos 300 MB menos."),
                "link": ("wiki/computers.html", L("Terminals", "Terminales")),
            },
        ],
    },
]
