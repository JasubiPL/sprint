# Sprint para Android con Unity

El juego de [`web/`](../../web/README.md) hecho en Unity 6.3 LTS con URP, como APK. La física, los rivales y las pistas son los mismos: el código de `unity/Assets/Scripts/Core` da las mismas carreras que la web, con menos de 1 cm de diferencia.

## Generar y compilar

Hace falta el juego web ya generado (`web/cars`, `web/tex` y `_out/web/glb`), Node 24, Chrome, ImageMagick y Unity 6000.3.31f1 con Android.

```bash
cd tools/web && npm install && cd ../..
node tools/unity/assets.mjs        # pistas, autos, sonidos, texturas y datos
tools/unity/build.sh setup         # escena, URP y ajustes de Android
tools/unity/build.sh test          # física contra la web y salas
tools/unity/build.sh apk           # _out/unity/sprint.apk firmado
```

`assets.mjs --keep` no repite lo que ya existe. `build.sh dev` compila sin la llave de publicación. `build.sh test RoomTests` corre solo las pruebas cuyo nombre lleva ese texto.

## Llave de firma

`build.sh apk` crea la llave en `~/.sprint/` la primera vez. **Respáldala y no la subas:** Android solo acepta actualizaciones firmadas con la misma llave.

## Capturas sin ventana

```bash
SPRINT_SHOTS="menu;race;circuito:14;neon:20:2;piloto:0:0:20" tools/unity/build.sh shots
```

Cada paso es `pista:segundos:cámara`. Un cuarto número espera al primer vuelo y avanza esos cuadros. `piloto:hands` suelta los controles al despegar y anota la velocidad. `update:9.9.9` muestra el aviso de versión nueva y `update:web` pregunta al sitio. Las imágenes quedan en `_out/unity/shots`. `season` baja la temporada de `SPRINT_SEASON`, vuelve a cargar y sigue con ella; `season:off` la quita.

`sound` graba 16 s de lo que suena en el taller y al salir a la pista; `sound:0` lo hace sin música. `fly:pista:auto` graba desde 4 s antes del primer despegue hasta 9 s después, y anota la fuerza del auto y de la nave. `cine:pista` congela el auto al cruzar el portal y lo captura como auto, mezcla y nave.

`friends:pista` recorre cuenta, sala y carrera con dos amigos simulados; `friends:pista:end` sigue hasta los resultados y la vuelta a la sala, y tarda lo que dura la carrera. `host:ABCDE:pista` abre la sala con ese código y espera a otro equipo. Para entrar desde el emulador con una versión `dev`:

```bash
adb shell am start -n com.jasubip.sprint/com.unity3d.player.UnityPlayerGameActivity --es rooms http://10.0.2.2:8791 --es unity -force-gles
```

El emulador necesita `-force-gles`: su Vulkan se cierra con las versiones de desarrollo.

## Música y efectos

`export-music.mjs` compone la música del taller (32 compases, 74 s en bucle) y los efectos de los botones. Todo es síntesis propia. Al elegir un auto se oye su propio motor. La música se apaga en Ajustes, Sonido.

## Sonido de las naves

En vuelo, el motor del auto se funde con el de su nave mientras dura la transformación, y regresa al aterrizar. `export-ships.mjs` sintetiza cinco familias, según lo que muestra la lámina de cada nave:

| Familia | Naves | Cómo suena |
| --- | --- | --- |
| `jet` | Ferri 458, 488 y SF90 XX | Silbido de compresor y chorro ancho |
| `burner` | MUST, Chaleger y Arger | Grave, con crepitar de posquemador |
| `turbine` | Claren 720S y 750S | Turbina aguda y limpia |
| `fan` | Maro ZL1 1LE | Dos ventiladores de siete aspas que baten entre sí |
| `ion` | VYD Yangwang U9 y VYD Seal | Bobinas y descargas, sin turbina |

Cada nave tiene además su propio tono. La turbina tarda en tomar vueltas, baja con el freno y da un empujón al despegar y en cada posta. Las parejas son `ship` y `tone` en `Data/cars.json`; salen de `APP`, en `export-data.mjs`. Los rivales y amigos también suenan como su nave.

## Con amigos

Funciona [como en la web](../../web/README.md#con-amigos) y usa las mismas cuentas y salas: usuario y contraseña, crear sala o entrar con un código de 5 letras, y hasta 4 jugadores. El botón **Invitar** abre el menú de compartir de Android con el código. Si alguien abre el menú o recibe una llamada, la carrera sigue para todos.

- **Posiciones:** directo entre celulares por UDP, 30 veces por segundo. Cada uno averigua su dirección pública con un servidor STUN (Cloudflare o Google) y la manda por el canal privado de la sala. Cada paquete va firmado con una llave que solo conocen esos dos jugadores.
- **Respaldo:** si no hay enlace directo, las posiciones pasan por Supabase Realtime, unas 8 por segundo con 3 jugadores.
- **Salida:** todos usan el reloj del servidor, así el semáforo se apaga a la vez.
- **Privacidad:** el enlace directo muestra tu dirección IP a los demás de la sala, igual que en la web.

**Probar sin tocar la base real:** `build.sh test` y las capturas `friends` levantan `tools/web/rooms.mjs`, un Supabase de mentira con las migraciones del repo en un Postgres temporal. Necesita Postgres 14 o más nuevo y `npm install` en `tools/web`; si faltan, esas pruebas se saltan. `RoomTests.DireccionPublica` pregunta a un servidor STUN real y solo corre si se pide por nombre.

## Cómo está armado

| Carpeta | Qué tiene |
| --- | --- |
| `Scripts/Core` | Pista, física, vuelo, rivales y carrera. No depende de Unity |
| `Scripts/Game/Pack.cs` | Lee los `.bytes` de `export-world.mjs` y `export-cars.mjs` |
| `Scripts/Game/Content.cs` | De dónde sale cada archivo: temporada descargada o APK |
| `Scripts/Game/Season.cs` | Busca, baja y comprueba la temporada publicada |
| `Scripts/Game/World.cs` | Escenario, objetos repetidos por celdas, cielo y luz |
| `Scripts/Game/CarModel.cs` | Auto, nave y transformación |
| `Scripts/Game/Game.cs` | Menú, fases de la carrera y ajuste automático de resolución |
| `Scripts/Game/Net/Account.cs` | Cuentas y permiso de la sesión |
| `Scripts/Game/Net/Room.cs` | Sala, reloj común y envío de posiciones |
| `Scripts/Game/Net/Direct.cs` | Enlace directo por UDP |
| `Scripts/Game/Net/Realtime.cs` | Canales de Supabase Realtime |
| `Scripts/Game/MenuFriends.cs` | Pantallas de cuenta, sala y resultados |
| `Shaders/World.shader` | Un material por clase de objeto, con las fórmulas de la web |

Los ejes de Unity son `x`, altura y `y` de la pista. Los autos miran a `+Z`.

## Aviso de versión nueva

Al abrir, la app lee `https://sprint.jasubip.com/version.json`. Si ahí hay una versión mayor que la suya, muestra un aviso con botón para descargarla, una vez por apertura; el botón también queda en Ajustes, Acerca de, junto a la versión instalada. Sin internet no pasa nada. La versión 1.0.0 no trae este aviso.

Para publicar una versión, sube `bundleVersion` y `bundleVersionCode` en `Assets/Editor/Build.cs`, repite `setup` y `apk`, y sigue los pasos de la [portada](../../web/README.md#portada).

## Temporadas

La app cambia sin otro APK. Al abrir lee `https://sprint.jasubip.com/season.json`, baja solo los archivos que cambiaron, comprueba el `sha256` de cada uno y ofrece **Ver ahora**. Si algo falta o llega mal, sigue con lo que tenía. Los APK 1.1.0 y anteriores no saben hacerlo.

- **Con WiFi** baja sola y se puede seguir en el menú; en carrera la descarga espera. **Con datos móviles** pregunta antes y dice cuánto pesa.
- **Con amigos** hay que tener la temporada al día.
- Una temporada que no se puede leer, o con la que la app se cierra cuatro veces seguidas antes de llegar al menú, se descarta y no vuelve a bajar.

| Qué cambia | Dónde, en `unity/Assets/Resources/` |
| --- | --- |
| Imagen de carga | `Ui/<nombre>.jpg` y `loading` en `Data/season.json`. `cover: true` llena la pantalla; `false` la centra como logo. `seconds` es cuánto dura al abrir |
| Colores del menú y música | `colors` y `music` en `Data/season.json`. Fondo `ink`, texto `paper`, botones `action`, acento `accent`. La música va en `Audio/` como WAV, OGG o MP3 y su nombre empieza con `music` |
| Pinturas y vinilos | `Data/paints.json` y `Wraps/` |
| Autos | `Data/cars.json`, cuatro modelos en `Cars/` y tres fotos en `Garage/` |
| Pistas | `Data/courses.json`, `Tracks/<id>.bytes`, `Textures/<id>-sky.jpg` y `Garage/track-<id>.jpg` |
| Texturas, fotos y sonidos existentes | El mismo archivo, con el mismo nombre |

Autos y pistas siguen saliendo de la web y Blender con los generadores de arriba. Una pista con vuelo nueva se agrega en `web/js/courses.js`, `COURSES` y `TRACKS`. Una de tierra también funciona en la app si trae `points`, pero el generador de paisajes de la web todavía no sabe hacerle escenario.

### Pinturas

```json
{ "name": "Franjas 27", "color": "#0b3f9d", "wrap": "franjas", "metal": 0.4, "rough": 0.3, "coat": 1, "cars": ["f458"] }
```

Solo `name` y `color` son obligatorios. `metal`, `rough` y `coat` dan el acabado (mate, oro) y se ven en la pista, no en la foto del taller. `cars` limita la pintura a esos autos. **El color identifica a la pintura**, también para los amigos en la sala: no puede repetirse ni ser el de fábrica de un auto; basta cambiar un dígito.

El vinilo es un PNG cuadrado con transparencia, de 1024 o 2048 px, y sirve para todos los autos:

| Zona de la imagen | Qué cubre |
| --- | --- |
| Mitad de arriba | Techo, cofre, frente y cola, vistos desde arriba con el frente a la derecha |
| Tercer cuarto | Lado izquierdo, con el frente a la izquierda |
| Último cuarto | Lado derecho, con el frente a la derecha |

En el taller se calca sobre la foto, con su luz y sus reflejos.

### Publicar una temporada

1. Cambia los archivos y sube `content` en `Data/season.json`, por ejemplo de `1.2.0` a `1.2.1`.
2. Pruébala en esta computadora:

```bash
node tools/unity/content.mjs serve          # revisa todo y la sirve en el puerto 8792
SPRINT_SEASON=http://127.0.0.1:8792/season.json SPRINT_SHOTS="season;race" tools/unity/build.sh shots
```

3. Publícala. `build` escribe `web/season.json` y da el comando para subir los archivos a GitHub. **Primero los archivos y después el sitio.**

```bash
node tools/unity/content.mjs build
```

`content.mjs` se detiene si falta un modelo, una foto, un sonido o una textura. Compara contra `unity/content-base.json`, que `build.sh apk` escribe con lo que trae cada APK: guárdalo en el repo con la versión que publiques y corre `build`, para que `web/season.json` pida esa versión.

**Para retirar una temporada**, regresa los archivos y `content` a los del APK, y publica otra vez: las apps vuelven a lo que traían. Para probar en el emulador con una versión `dev`, sirve con `SPRINT_HOST=10.0.2.2` y abre la app con `--es season http://10.0.2.2:8792/season.json`.

**Piden otro APK:** código, shaders, otra clase de objeto o de terreno, otra forma de vehículo, fuentes, el ícono de la app y permisos.

## Diferencias con la web

En modo avión la nave acelera sola: solo quedan la dirección, el freno, subir y bajar. Al aterrizar mantiene el gas 1.6 s mientras el dedo vuelve al pedal.

Los botones táctiles se ocultan solo cuando se usa un control. Un toque en la pantalla los regresa.

## Qué falta

Probar las salas entre dos celulares reales, uno en WiFi y otro con datos. Si cambia la física, las pistas o los autos de la web, hay que repetir `assets.mjs` y portar el cambio a `Scripts/Core`.
