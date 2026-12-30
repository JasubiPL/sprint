# Progreso

## Trabajo en curso

| Tarea | Agente | Rama | Archivos reservados | Estado | Desde |
| --- | --- | --- | --- | --- | --- |
| Prueba realista de la intro con Cycles | Claude Code | Sin rama; crear al retomar | `assets/scenes/race-intro/` | Un cuadro listo; espera la decisión del usuario | 2026-12-23 |



## Siguientes pasos

1. Intro de carrera: decidir si se rehace con el acabado realista de Cycles (unas 12 h) y si va de día o al atardecer.
2. Usar el Mustang como referencia de calidad para el siguiente exterior.
3. Probar el APK 1.0.0 en celulares reales: botones, música y pistas con vuelo.
4. Resolver las preguntas abiertas de `decisions.md` antes de integrar los modelos al juego.
5. [Salas con amigos en la app](../tools/unity/README.md#con-amigos), versión 1.1.0: confirmar con el usuario cómo va entre dos celulares reales, uno en WiFi y otro con datos, y cómo se oyen las naves.
6. **Primera temporada:** la app 1.2.0 ya recibe [contenido descargable](downloadable-content.md). Falta que el usuario elija qué trae y pruebe una descarga en un celular real.

## Historial

| Fecha | Agente | Qué se hizo |
| --- | --- | --- |
| 2026-12-30 | Claude Code | [Temporadas](../tools/unity/README.md#temporadas): la app cambia imagen de carga, colores, música, pinturas, vinilos, autos, texturas y pistas sin otro APK. Probado en la computadora y en el emulador de Android, también sin internet, con una temporada de demostración de 10 MB: un auto, dos pistas, tres pinturas y música nuevos. También se corrigieron los números de las postas, que se pisaban entre pistas. La base ya tiene la migración `any_track`. Publicado en el [APK 1.2.0](https://github.com/JasubiPL/sprint/releases/tag/android-v1.2.0) junto con la portada. |
| 2026-12-29 | Claude Code | [Salas con amigos en la app](../tools/unity/README.md#con-amigos): cuenta, crear sala, entrar con código y carrera de hasta 4, con las cuentas y salas de la web. Las posiciones van directo entre celulares por UDP y, si no se puede, por Supabase. Probado con una base local, con tres jugadores en la computadora y con el emulador de Android corriendo contra la computadora por enlace directo, también al ir a segundo plano y volver. La base ya tiene la migración `four_laps`. Publicado en el [APK 1.1.0](https://github.com/JasubiPL/sprint/releases/tag/android-v1.1.0) junto con la portada. |
| 2026-12-29 | Claude Code | [Cada nave tiene su sonido](../tools/unity/README.md#sonido-de-las-naves) en vuelo, en vez del motor del auto: caza, posquemador, turbina, ventiladores o iones, según el auto. En la misma rama que las salas, a petición del usuario. Falta su opinión al oírlo en un celular. |
| 2026-12-29 | Claude Code | [APK 1.0.1](https://github.com/JasubiPL/sprint/releases/tag/android-v1.0.1), publicado junto con la portada: [chocar o recargarse en el muro y salirse volando](../web/README.md#errores-que-cuestan) quitan velocidad, igual a jugador y rivales y en las tres dificultades; todas las pistas a 4 vueltas; la versión se ve en Acerca de y la app [avisa si hay una nueva](../tools/unity/README.md#aviso-de-versión-nueva). El inicio dice JasubiP en vez de la dirección del sitio. Probado por USB en un celular real, de donde salió el [ajuste del muro](learnings.md); falta la opinión del usuario al manejarlo. |
| 2026-12-28 | Claude Code | APK 1.0.0: los botones táctiles ya no desaparecen en celulares que registran un sensor como control, el taller tiene [música y efectos propios](../tools/unity/README.md#música-y-efectos) y los botones se leen sobre fondos claros. Comprobado en el emulador con un control falso. |
| 2026-12-28 | Claude Code | [Portada](../web/README.md#portada) para `sprint.jasubip.com` con descarga del APK, GitHub y jasubip.com. El juego web deja de publicarse por decisión del usuario; su código se queda como base de la app. |
| 2026-12-28 | Claude Code | [Sprint para Android con Unity](../tools/unity/README.md): las seis pistas, los once autos con sus naves, menús, controles táctiles y sonidos de la web en un APK firmado de 126 MB. En modo avión acelera sola. La física da las mismas carreras que la web. Probado en el emulador; faltan un celular real y las salas con amigos. |
| 2026-12-28 | Claude Code | [Juego web](../web/README.md#menús): al abrir se ve el escudo de JasubiP y su sitio sobre fondo negro, y Ajustes tiene la pestaña Acerca de. Probado en Chrome en tamaños de computadora y celular, con teclado y con un control simulado. |
| 2026-12-28 | Claude Code | Tres [pistas con vuelo](../web/README.md#pistas-con-vuelo) nuevas: Ciudad Neón, Glaciar Boreal y Cañón Rojo, de 5 a 6 km, con dos o tres vuelos por vuelta. Versión v3.0.0. Probadas con carreras simuladas, en Chrome y en sala con una base local. |
| 2026-12-28 | Claude Code | [Piloto de avión](../web/README.md#pistas-con-vuelo) pasa a ser el tercer nivel: se avanza a él al ganar Sierra Alta y se puede correr en salas. Probado con dos navegadores y una base local. |
| 2026-12-28 | Claude | [Piloto de avión](../web/README.md#pistas-con-vuelo) con los once autos: cada uno se transforma en su nave, con sus llamas, estelas, ventiladores y color. Probado en Chrome sin pantalla con WebGPU y WebGL 2, y con carreras simuladas. Falta publicarlo y probarlo en celulares reales. |
| 2026-12-28 | Claude | Las diez naves del [catálogo aéreo](../assets/vehicles/README.md#formas-aéreas) rehechas sobre su lámina: ocho desde cero y los Ferri 458 y 488 corregidos. Cada ficha tiene la comparación lámina y modelo, y las diferencias que quedan. Aprobadas por el usuario. |
| 2026-12-28 | Codex | Revisó los Ferri 458 y 488 y modeló los ocho exteriores restantes. El [catálogo aéreo](../assets/vehicles/README.md#formas-aéreas) reúne once naves con sus láminas, vistas de revisión y generadores de Blender. |
| 2026-12-28 | Claude | Naves del [Ferri 458 Italia](../assets/vehicles/ferrari/458-italia-2010/concepts/flight/README.md) y del [Ferri 488 GTB](../assets/vehicles/ferrari/488-gtb-2015/concepts/flight/README.md): exterior en Blender, renders de estudio y módulo común `tools/blender/shared/aircraft.py`. Falta la transformación. |
| 2026-12-28 | Codex | [Maro ZL1 1LE rediseñado](../assets/vehicles/chevrolet/camaro-zl1-1le-2018/concepts/flight/README.md): lámina de cuatro vistas con ventiladores en posición de despegue vertical. |
| 2026-12-28 | Codex | Se archivaron diez conceptos aéreos y nueve láminas actuales en la carpeta de cada vehículo. El Maro rediseñado tiene concepto en vuelo y conserva la lámina previa como referencia histórica. |
| 2026-12-27 | Claude Code | [Piloto de avión](../web/README.md#pistas-con-vuelo): nivel de prueba donde el Ferri SF90 XX cruza un portal, se vuelve nave y vuela dos tercios de la vuelta. Versión de prueba en [sprint-prueba.jasubip.com](https://sprint-prueba.jasubip.com/?track=piloto), en un proyecto de Vercel separado del juego. Falta probarlo en celulares reales. |
| 2026-12-27 | Codex | [Transición holográfica del Ferri SF90 XX](../assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/transition/README.md#prueba-3d-en-blender) aprobada en baja resolución. GIF y video a velocidad normal y lenta en la rama de prueba. |
| 2026-12-27 | Codex | [Nave del Ferri SF90 XX en vuelo](../assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/README.md#tomas-en-vuelo): frontal, perfil y trasera a 4096 × 2304 en Cycles. |
| 2026-12-27 | Codex | [Forma aérea del Ferri SF90 XX](../assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/README.md): exterior editable en Blender, seis vistas de revisión y generador en `test/sf90-flight-blueprint`. |
| 2026-12-26 | Codex | [Transición nanotecnológica del Ferri SF90 XX](../assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/transition/README.md): doce poses clave y guía para probar la transición entre las dos mallas en `test/sf90-flight-blueprint`. |
| 2026-12-26 | Codex | [Ferri SF90 XX en modo aéreo](../assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/README.md): lámina de cuatro vistas y referencia en vuelo en `test/sf90-flight-blueprint`, listas para iniciar el bloqueo 3D. |
| 2026-12-26 | Claude Code | [Juego web](../web/README.md#controles) v2.0.1: el control funciona en todos los menús y cierra la pausa. Probado por el usuario con un DualSense en Mac. |
| 2026-12-26 | Claude Code | [Juego web](../web/README.md) v2.0.0: menús nuevos con [taller](../web/README.md#menús), sala de amigos, carrera limpia y pausa lateral, elegidos por el usuario entre [varias opciones](../art/ui/menu-options/README.md). También [ayuda de giro](../web/README.md#ayuda-de-giro) y el Arger Redeye jugable. Falta probarlo en celulares reales. |
| 2026-12-26 | Claude Code | [Arger Redeye](../assets/vehicles/dodge/charger-srt-hellcat-redeye-2023/README.md): exterior morado encimado en fotos reales, luces, escudo y placa con su nombre. |
| 2026-12-26 | Claude (chat) | [Juego web](../web/README.md): Ferri SF90 XX, Maro ZL1 1LE y Chaleger Demon 170 jugables, también en línea. |
| 2026-12-26 | Claude (chat) | [Multijugador web](../web/README.md#con-amigos) en `feat/web-multiplayer`: cuentas, salas de 4 y carrera en línea con Supabase. Falta probarlo en equipos reales. |
| 2026-12-26 | Claude Code | [Chaleger Demon 170](../assets/vehicles/dodge/challenger-srt-demon-170-2023/README.md): exterior plata encimado en cinco fotos, luces, escudo y placa con su nombre. Aprobado por el usuario. |
| 2026-12-26 | Claude Code | [Maro ZL1 1LE](../assets/vehicles/chevrolet/camaro-zl1-1le-2018/README.md): exterior blanco encimado en ocho fotos, con frente y trasera rehechos a petición del usuario, luces, escudo y placa. Aprobado por el usuario. |
| 2026-12-26 | Claude Code | [Ferri SF90 XX](../assets/vehicles/ferrari/sf90-xx-stradale-2023/README.md): exterior gris con detalles naranjas encimado en diez fotos, luces, escudo y placa con su nombre. Aprobado por el usuario. |
| 2026-12-26 | Codex y Claude Code | Corregidos los apagones de imagen en carrera con WebGPU (bloom acotado). Pruebas con piloto automático en el circuito y Sierra Alta. |
| 2026-12-26 | Codex | Corregida la carrocería negra en WebGPU. Pruebas en el circuito y Sierra Alta. |
| 2026-12-26 | Codex | Avance automático a Sierra Alta al ganar el circuito original y récords separados. |
| 2026-12-26 | Codex | [Diez vistas de Sierra Alta en Cycles](../tools/blender/sierra.md), 1920 × 1080 con OptiX y acabado de cámara. |
| 2026-12-26 | Codex | Se sustituyeron los recortes por 17 modelos CC0 de Mint con mallas compartidas. |
| 2026-12-26 | Codex | Público en 19 zonas de Sierra Alta, con visor y exportación. |
| 2026-12-26 | Codex | Meta, semáforos, parrilla y paneles de frenado revisados en el visor de Sierra Alta. |
| 2026-12-26 | Codex | Sierra Alta en web, visor y exportación GLB. Pendiente revisión visual y prueba con los modelos generados. |
| 2026-12-23 | Claude Code | [Juego web](../web/README.md) v1.1.0: VYD Yangwang U9 y VYD Seal jugables, y potencia, peso, velocidad máxima y 0 a 100 [reales](../web/README.md#cifras-reales) en los siete autos. |
| 2026-12-23 | Claude Code | [VYD Yangwang U9](../assets/vehicles/byd/yangwang-u9-2024/README.md) y [VYD Seal](../assets/vehicles/byd/seal-2022/README.md): exteriores encimados en fotos reales, luces, escudo y placa con su nombre. Aprobados por el usuario. |
| 2026-12-23 | Claude Code | Autos, intro y juego web unidos en `main`, README nuevo y versión v1.0.0, jugable en [sprint.jasubip.com](https://sprint.jasubip.com). |
| 2026-12-23 | Claude (chat) | [Juego web](../web/README.md): aplicación instalable, pantalla completa desde el menú y botones táctiles 22 % más chicos con ajuste de tamaño. |
| 2026-12-23 | Claude (chat) | [Juego web](../web/README.md) en `feat/web-race`: carrera de 4 vueltas con los cinco autos, IA, sonido, controles de teclado, control y celular. Falta medir la fluidez en equipos reales. |
| 2026-12-23 | Claude Code | [Intro de carrera](../assets/scenes/race-intro/README.md) en `feat/race-intro`: 30 s con cinco autos, diez tomas, ruedas, alerones y gradas con público. Movimiento aprobado por el usuario. [Video final](../assets/scenes/race-intro/renders/race-intro-1080p.mp4) en Full HD. |
| 2026-12-23 | Claude Code | [Claren 750S](../assets/vehicles/mclaren/750s-2023/README.md): variante del mismo generador con frente, faros, escape, panal, difusor y rines propios. |
| 2026-12-23 | Claude Code | [Claren 720S](../assets/vehicles/mclaren/720s-2017/README.md): exterior encimado en cinco fotos reales, luces, escudo y placa con su nombre. |
| 2026-12-23 | Claude Code | [Ferri 458 Italia](../assets/vehicles/ferrari/458-italia-2010/README.md): exterior encimado en fotos reales, faros con LED por celdas, luces, escudo y placa con su nombre. Aprobado por el usuario. |
| 2026-12-23 | Claude Code | Placa con el nombre de cada auto en MUST DH 2026, Ferri 488 GTB y Ferri 458 Italia. |
| 2026-12-23 | Claude Code | [Ferri 488 GTB](../assets/vehicles/ferrari/488-gtb-2015/README.md): exterior medido sobre foto, faros con interior completo, luces y escudo. Aprobado por el usuario. |
| 2026-12-23 | Claude Code | [MUST DH 2026](../assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md): luces encendibles, escudo de JasubiP iluminado y renders en exterior. Aprobado por el usuario. |
| 2026-12-22 | Codex | [Catálogo por marca](../assets/vehicles/README.md), geometría compartida y guía de exteriores. Regeneración comprobada en Blender. |
| 2026-12-22 | Codex | [Estudio exterior del Mustang SC](../assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md) en rama independiente, sin integración en el juego. |
| 2026-12-22 | Claude (chat) | Reglas, skills, guías y ejemplo del cuadro de referencia |
