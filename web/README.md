# Sitio y versión web de Sprint

**El juego web ya no se publica desde el 2026-12-28.** En `sprint.jasubip.com` solo está la [portada](#portada) con la descarga del APK. El código sigue aquí porque la [app](../tools/unity/README.md) toma de él la física, las pistas, las texturas y los sonidos, y se compara con él.

![Carrera con el Ferri 458 Italia](renders/race.webp)

Carreras con los once autos del catálogo en seis pistas: el circuito de la [intro](../assets/scenes/race-intro/README.md), Sierra Alta y cuatro [pistas con vuelo](#pistas-con-vuelo), en las que el auto se convierte en nave. Usa Three.js sobre WebGPU y pasa a WebGL 2 si el navegador no lo admite. Es un prototipo: **no decide el motor del juego**, que sigue abierto en [`decisions.md`](../knowledge/decisions.md).

| Taller | Pista y carrera |
| --- | --- |
| ![Selección de auto](renders/menu.webp) | ![Selección de pista](renders/tracks.webp) |
| **En carrera, en celular** | **Pausa** |
| ![Celular en horizontal](renders/touch.webp) | ![Menú de pausa](renders/pause.webp) |

## Menús

Todo ocurre en el taller y sin recargar la página. Se ven todos los autos, colores y pistas a la vez.

- **Taller:** autos en la tira de abajo y colores encima. El auto cambia de pintura al instante, con sus reflejos en el piso.
- **Pista y carrera:** las seis pistas con foto y trazado, rivales, parrilla y ayudas.
- **Con amigos:** cuenta, crear sala, entrar con código y sala con cuatro lugares.
- **Ajustes:** controles, gráficos, pantalla completa, instalar, sonido y Acerca de, con el escudo de JasubiP, su sitio y el código.
- **Pantalla de carga:** el escudo de JasubiP y su sitio sobre fondo negro. Al abrir el juego se ve solo el logo durante 2.4 s; antes de cada carrera incluye la barra de avance. `python3 tools/branding/shield_svg.py` genera `icons/jasubip.svg` a partir de `assets/branding/jasubip-shield.json`.
- **Pausa:** seguir, reiniciar, controles y salir. En línea la carrera no se detiene.

El menú aparece primero y la pista se prepara detrás; la línea amarilla de Correr muestra el avance. En el menú no se dibuja la escena 3D.

Las imágenes del taller están en `garage/` y salen de Blender con `python3 tools/web/garage.py` (`--only f458` para un solo auto). Cada auto se renderiza con pintura negra y blanca; `js/garage.js` mezcla las dos por canal para obtener cualquier color. Antes de agregar un auto al juego, genera también estas imágenes.

## Con amigos

Hasta 4 jugadores por sala. Toca **Con amigos**, entra con tu cuenta, crea una sala y manda el enlace o el código. Cada quien elige auto y color en el taller sin salir de la sala, el anfitrión elige pista y da la salida. No hay choques entre jugadores ni rivales de la máquina.

- **Cuentas:** usuario y contraseña, sin correo. Supabase exige uno, así que se usa `usuario@usuarios.sprint.jasubip.com`, que nadie recibe. No hay recuperación automática: la contraseña se cambia desde el panel de Supabase, en Authentication.
- **Sala:** la función `sala` de la base decide lugares, anfitrión, salida y resultados. Las tablas están en el esquema `private`, que la API no expone.
- **Posiciones:** directo entre jugadores por WebRTC, 30 veces por segundo. Si no hay conexión directa pasan por Supabase Realtime, con menos envíos para caber en el plan gratis.
- **Rivales:** `Ghost`, en `js/net.js`, calcula dónde va cada auto en este momento a partir de su último dato.

El proyecto de Supabase es `sprint`. Su SQL está en [`supabase/migrations`](../supabase/migrations) y la función que crea cuentas en [`supabase/functions/cuenta`](../supabase/functions/cuenta). Esa función solo responde a `sprint.jasubip.com` y a `localhost:8000`. `node tools/web/net-test.mjs` mide el error de posición con distintas redes.

## Sierra Alta

Al ganar una carrera se avanza a la siguiente pista: circuito, Sierra Alta, Piloto de avión, Ciudad Neón, Glaciar Boreal y Cañón Rojo, donde termina. Los resultados muestran una cuenta regresiva de cinco segundos; el botón con el nombre de la pista permite avanzar antes y cualquier otra opción cancela el avance. Se conservan el auto, el color, la dificultad, la parrilla y las ayudas. Cada pista guarda sus récords por separado. El orden es el de `COURSES`, en `js/track.js`.

Se elige en **Pista y carrera** o con `?track=sierra`. La carretera mide 1 977 m en 3D, con 10 m de asfalto y 51 m de desnivel. La física usa coordenadas en planta y proyecta la gravedad sobre la pendiente. Ejecuta `node tools/web/sierra.mjs` desde la raíz para medir el recorrido y simular cuatro vueltas.

Abre [el visor](sierra.html) desde el servidor para inspeccionar el paisaje sin generar los autos. Exporta GLB en metros con Y vertical. El importador debe admitir EXT_mesh_gpu_instancing. En el motor de PC habrá que configurar colisiones, niveles de detalle, iluminación y física. El visor usa asfalto convencional para exportarlo y el juego conserva su material procedural.

## Pistas con vuelo

| Pista | Vuelta | Vuelos | Vueltas | Ambiente |
| --- | --- | --- | --- | --- |
| Piloto de avión, `piloto` | 3,005 m, 68 % en vuelo | 1 | 4 | Lago entre cerros, de día |
| Ciudad Neón, `neon` | 5,055 m, 61 % en vuelo | 2 | 4 | Rascacielos de noche, lluvia y avenidas con tráfico |
| Glaciar Boreal, `glaciar` | 5,315 m, 51 % en vuelo | 2 | 4 | Aurora, arcos de hielo y mar congelado. El asfalto tiene 14 % menos agarre |
| Cañón Rojo, `desierto` | 6,012 m, 61 % en vuelo | 3 | 4 | Mesetas, arcos de roca, dunas, oasis y ruinas |

![Ciudad Neón](renders/neon.webp)

| Glaciar Boreal | Cañón Rojo |
| --- | --- |
| ![Glaciar Boreal](renders/glaciar.webp) | ![Cañón Rojo](renders/desierto.webp) |

Cada uno de los once autos se convierte en su propia nave. Las pistas se eligen en **Pista y carrera**, en una sala con amigos o con `?track=` y su nombre corto.

Con amigos, cada equipo envía además altura, cabeceo y alabeo, y `Ghost` hace la transformación de los demás. La base necesita las migraciones `20261228210000_flight_track.sql` y `20261228220000_three_worlds.sql`. Sin ellas, una sala no puede elegir estas pistas. `20261229120000_four_laps.sql` pasa sus carreras a 4 vueltas.

- **Recorrido:** `js/courses.js` guarda los puntos del trazado y, por cada vuelo, dónde despega, dónde aterriza, su perfil de altura y sus postas. El portal AVIÓN está en la rampa y el portal AUTO, sobre el asfalto.
- **Transformación:** 0.88 s, sin quitar el control. `js/hologram.js` repite el barrido, los tiempos y el color de la [prueba en Blender](../assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/transition/README.md).
- **Naves:** con el color de serie, cada nave lleva el tono de su lámina. Si eliges otro color, la nave también lo toma. Toberas, rotores, puntas de ala y tono vienen dentro de cada modelo, desde su generador de Blender. El Maro no tiene llamas: giran sus dos ventiladores.
- **Vuelo:** todas las naves vuelan igual; las diferencias entre autos están en el asfalto. La separación entre naves depende de su envergadura (`span` en `js/physics.js`). Una pista holográfica marca la ruta. La altura máxima, de 120 a 135 m según la pista, baja al acercarse al aterrizaje. Con Ayudas, la nave sigue la altura de la ruta si no tocas subir ni bajar.
- **Salirse:** a más de 34 m del centro la nave cae en segundo y medio de 324 a unos 200 km/h, y recupera al volver. Las cifras están en `AIR`, en `js/flight.js`.
- **Postas:** de 9 a 19 anillos por vuelta. Pasar por uno da 1.5 s de impulso; fallarlo solo pierde ese impulso.
- **Código:** `js/airway.js` (ruta, límites y postas), `js/flight.js` (física), `js/airscene.js` (rampas, portales y guía), `js/landscapes.js` (relieve y objetos de cada ambiente) y `js/themes.js` (cielo, luz, niebla, asfalto y clima).

`node tools/web/piloto.mjs neon` mide una pista y simula carreras completas; sin nombre usa `piloto`. `build.py` construye autos y naves; `--air` rehace solo las naves en menos de un minuto si los autos ya están extraídos.

![Las once naves en el juego](renders/flight-fleet.webp)

## Probarlo

Los modelos y texturas no están en el repo; se generan. Hacen falta Python 3.13, Node 22 y Blender 5.3, o el módulo `bpy` de `requirements.txt`. Desde la raíz:

```bash
pip install -r requirements.txt
python3 tools/web/build.py
python3 -m http.server -d web 8000
```

Tarda unos 5 min la primera vez. `--only f458` construye un solo auto y `--force` lo rehace todo. `orient.py` voltea las piezas que miran hacia adentro, que se ven en Blender y faltan en el juego. Los GLB quedan en `_out/web/glb/` (o en `$SPRINT_HEAVY`) para usarlos en otros proyectos.

## Cifras reales

El menú muestra estos datos y la física los cumple en una recta infinita. `node tools/web/bench.mjs` lo comprueba auto por auto.

| Auto | Potencia | 0 a 100 km/h | Velocidad máxima | Peso | Fuente |
| --- | --- | --- | --- | --- | --- |
| MUST DH 2026 | 806 cv (795 hp) | 3.2 s, estimado | 290 km/h, limitada | 1,859 kg | [Prueba de Car and Driver](https://www.gumtree.com/news/cars/ford-mustang-dark-horse-sc-test) |
| Ferri 458 Italia | 570 cv | 3.4 s | 325 km/h | 1,485 kg | [cars-data](https://cars-data.com/en/ferrari/458/2010/italia--57410/specs), [Ultimate Specs](https://www.ultimatespecs.com/car-specs/Ferrari/35710/Ferrari-458-Italia-.html) |
| Ferri 488 GTB | 670 cv | 3.0 s | 330 km/h | 1,475 kg | [Ferrari](https://www.ferrari.com/en-US/auto/488-gtb), [Ultimate Specs](https://www.ultimatespecs.com/car-specs/Ferrari/71232/Ferrari-488-GTB.html) |
| Claren 720S | 720 cv | 2.9 s | 341 km/h | 1,419 kg | [McLaren](https://720s.mclaren.com) |
| Claren 750S | 750 cv | 2.8 s | 332 km/h | 1,389 kg | [McLaren](https://cars.mclaren.com/en/750s), [ZigWheels](https://zigwheels.com/mclaren-cars/750s/specifications) para el peso |
| VYD Yangwang U9 | 1,306 cv (960 kW) | 2.36 s | 309 km/h | 2,475 kg | [CarNewsChina](https://db.carnewschina.com/yangwang/yangwang-u9/2024/params), [Wikipedia](https://en.wikipedia.org/wiki/Yangwang_U9) |
| Ferri SF90 XX | 1,030 cv | 2.3 s | 320 km/h | 1,560 kg en seco | [Ferrari](https://ferrari.com/en-RU/media-centre/articles/the-ferrari-sf90-xx-stradale-sets-a-1-17309-lap-record-at-fiorano-for-a-road-going-car) |
| Maro ZL1 1LE | 659 cv (650 hp) | 3.6 s | 306 km/h | 1,746 kg, estimado | [Car and Driver](https://news.yahoo.com/2018-chevrolet-camaro-zl1-1le-130000702.html), [FastestLaps](https://fastestlaps.com/models/chevrolet-camaro-g6-zl1-1le) para el 0 a 100 |
| Chaleger Demon 170 | 1,039 cv (1,025 hp con E85) | 2.3 s, estimado | 241 km/h, límite de sus llantas | 1,939 kg | [Car and Driver](https://www.aol.com/2023-challenger-srt-demon-170-010000910.html), [KBB](https://www.kbb.com/car-news/dodge-challenger-srt-demon-170-revealed-1025-horsepower-no-leprechaun) para las llantas |
| Arger Redeye | 818 cv (807 hp) | 3.8 s, estimado | 327 km/h | 2,111 kg | [KBB](https://www.kbb.com/dodge/charger/2023/srt-hellcat-redeye-jailbreak-widebody), [Motor1](https://www.motor1.com/reviews/486620/2021-dodge-charger-hellcat-redeye-widebody-review/), [FastestLaps](https://fastestlaps.com/models/dodge-charger) para el peso |
| VYD Seal | 530 cv (390 kW) | 3.8 s | 180 km/h | 2,185 kg | [EVKX](https://evkx.net/models/byd/seal/seal_awd/specifications/), versión AWD |

- El 0 a 100 del Mustang se estima a partir de su 0 a 60 mph medido en 3.0 s; no hay una cifra publicada en km/h.
- Dodge anuncia 0 a 60 mph en 1.66 s para el Demon 170, en pista de arrancones preparada. En el circuito se usa una estimación de calle.
- El 0 a 100 del Arger Redeye se estima a partir de su 0 a 60 mph en 3.6 s.
- El agarre, la carga aerodinámica y las marchas sí son valores de juego.
- En este circuito, corto y con muchas curvas, los autos llegan a entre 172 y 201 km/h. La velocidad máxima no se alcanza.
- Los rivales usan la misma física, con la potencia ajustada según la dificultad.

## Controles

| Acción | Teclado | Control | Táctil |
| --- | --- | --- | --- |
| Girar | Flechas o A y D | Palanca izquierda | Flechas, volante o deslizar |
| Acelerar y frenar | Flechas o W y S | Gatillos | Pedales de gas y freno |
| Derrape | Espacio | B | Botón Derrape; deslizar de Gas a Derrape mantiene el gas |
| Subir y bajar en vuelo | Espacio o E, Shift o Q | Palanca, hacia arriba o abajo | Botones de flecha |
| Cámara, volver a pista, pausa | C, R, P | Y, Select, Start | Iconos de arriba |

Con control de PlayStation, los botones equivalentes son R2 y L2 para gas y freno, ○ para derrapar, △ para la cámara, Create para volver a la pista y Options para la pausa. En los menús: cruceta o palanca para moverse, ✕ para elegir, ○ para volver, L1 y R1 para cambiar de auto y Options para correr. El navegador detecta el control al presionar cualquier botón.

En celular se ajustan dirección, acelerador, ayuda en curvas, sensibilidad, tamaño de botones y mano, desde el menú o la pausa.

En computadora, F muestra cuadros por segundo, resolución y si usa WebGPU o WebGL 2.

## Errores que cuestan

Tocar el muro o salirse de la pista volando quita velocidad, igual para el jugador y los rivales y en las tres dificultades. `CRASH`, en `js/physics.js`, guarda los valores del muro.

- **Muro:** a 200 km/h, un golpe de 35° quita cerca de 36 % y un toque de 5°, 16 %. Recargarse en él frena 12 m/s²: a fondo ya no se gana velocidad. Así, dar la vuelta a fondo y sin girar, rebotando en los muros, deja en último lugar.
- **Aire:** ver Salirse, en [Pistas con vuelo](#pistas-con-vuelo).

`node tools/web/speed-loss.mjs` mide estos casos y falla si se salen de lo acordado.

## Ayuda de giro

Con **Ayudas** activadas, el auto del jugador dobla más fácil que en la física pura. `TURN`, en `js/physics.js`, guarda los valores.

- Al girar, el freno cede para que las llantas delanteras conserven agarre. A 110 km/h, frenar y girar 1.5 s cambia el rumbo 43°; antes, 8°.
- El freno de mano inicia un derrape con ángulo limitado y el auto sigue hacia donde apunta el cofre. Con gas y giro se sostiene un momento más.
- En recta no cambia nada y los rivales no la usan. Da cerca de 0.1 s por vuelta y también funciona en línea.

## Pantalla completa e instalación

- Se activa en **Ajustes, Imagen**. En celular, Correr también la activa, salvo que la persona haya elegido la vista normal.

## Portada

`index.html` es la portada con la descarga del APK. El juego está en `jugar.html`, solo en local. `sw.js` borra la copia sin conexión que guardaron los equipos que ya habían jugado.

```bash
node tools/web/landing.mjs      # portada, llms.txt, robots.txt, sitemap.xml y version.json
```

La página se genera: los datos salen del juego y del APK de `_out/unity/`, con su tamaño y su SHA-256. Los estilos y el portal están en `landing/`. Las imágenes del auto y la nave salen de `tools/blender/landing.py`.

**Al cambiar el APK:** la versión sale de `Build.cs`. Actualiza la redirección de `/sprint.apk` en `vercel.json`, vuelve a generar y publica el APK en GitHub antes que la página: al publicar `version.json`, las apps instaladas avisan que hay una versión nueva.

## Publicar en Vercel

Publica la carpeta `web/` como sitio estático (`npx vercel --prod` dentro de ella). `.vercelignore` deja fuera el juego web, sus modelos y sus texturas.

## Código

| Archivo | Qué hace |
| --- | --- |
| `js/track.js` | Trazado de `f1_track.py`, proyección sobre el eje y trazada ideal |
| `js/courses.js` | Datos de las pistas con vuelo |
| `js/physics.js` | Física de dos ejes, motor, caja, ayudas y choques |
| `js/race.js` | Parrilla, IA, vueltas y posiciones |
| `js/net.js` | Sala, conexión entre jugadores y autos de los demás |
| `js/account.js` | Crear cuenta y entrar |
| `js/supabase.js` | Librería de Supabase empacada con `tools/web/supabase.sh` |
| `js/world.js` | Pista, gradas, público, boxes, árboles, cielo y luz |
| `js/cars.js` | Arma los GLB: pintura, luces, ruedas y alerón activo |
| `js/effects.js` | Humo, chispas y marcas de llanta |
| `js/synth.js`, `js/audio.js` | Síntesis de motores, público y mezcla |
| `js/garage.js` | Taller del menú: mezcla las dos fotos de cada auto en el color elegido |
| `js/menu.js`, `ui.css` | Piezas y estilo de menús, pausa y resultados |
| `js/pad.js` | Control de consola en los menús |
| `js/main.js` | Render, cámaras, lógica de menús y controles |
| `sw.js` | Copia local para abrir rápido y sin internet |

`track.js`, `physics.js` y `race.js` no dependen de gráficos. `node tools/web/simulate.mjs` corre carreras completas y muestra tiempos, choques y posiciones. `node tools/web/bench.mjs` compara cada auto con sus cifras reales.

## Límites conocidos

- Medido en Chrome sobre una Apple M1: 60 cuadros por segundo con ocho autos. Falta medirlo en celulares reales.
- Con gráficos de móvil, Chrome registra avisos de WebGPU al arrancar; la imagen sale bien. Falta corregirlos.
- El sonido se revisó por espectro, no de oído.
- La forma de avión solo existe en las pistas con vuelo; la lancha no está.
- Las pistas con vuelo se probaron en Chrome sin pantalla sobre una Mac. Falta probarlas en celulares reales.
- Three.js y la tipografía se cargan de internet.
En Sierra Alta, pulsa Público varias veces para visitar los 19 grupos. El atlas spectators.png se generó para Sprint. Los planos giran hacia la cámara en el navegador. Para PC hay que implementar esa orientación en el motor de destino.

## Público de Sierra Alta

Pulsa Público para recorrer los grupos y Ángulo para cambiar la perspectiva. Los 182 espectadores usan 17 mallas estáticas con texturas de [Mint](https://mint.gg/free-3d-everyday-people-models), bajo [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Incluyen [fotógrafos](https://mint.gg/free-3d-models/photographer-character) y [aficionados](https://mint.gg/free-3d-models/cheering-soccer-fan). El manifiesto `web/js/fan-models.js` contiene los identificadores de las fichas en `https://mint.gg/free-3d-models/<id>`.

El proceso de construcción ejecuta `python tools/web/fans.py`. También se puede ejecutar por separado para el visor. Necesita curl y acceso a Mint la primera vez. Añade los archivos locales de `web/fans/` al despliegue junto con las texturas y autos.
