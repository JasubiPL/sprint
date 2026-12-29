# Sprint para Android con Unity

El juego de [`web/`](../../web/README.md) hecho en Unity 6.3 LTS con URP, como APK. La física, los rivales y las pistas son los mismos: el código de `unity/Assets/Scripts/Core` da las mismas carreras que la web, con menos de 1 cm de diferencia.

## Generar y compilar

Hace falta el juego web ya generado (`web/cars`, `web/tex` y `_out/web/glb`), Node 24, Chrome, ImageMagick y Unity 6000.3.31f1 con Android.

```bash
cd tools/web && npm install && cd ../..
node tools/unity/assets.mjs        # pistas, autos, sonidos, texturas y datos
tools/unity/build.sh setup         # escena, URP y ajustes de Android
tools/unity/build.sh test          # física contra la web
tools/unity/build.sh apk           # _out/unity/sprint.apk firmado
```

`assets.mjs --keep` no repite lo que ya existe. `build.sh dev` compila sin la llave de publicación.

## Llave de firma

`build.sh apk` crea la llave en `~/.sprint/` la primera vez. **Respáldala y no la subas:** Android solo acepta actualizaciones firmadas con la misma llave.

## Capturas sin ventana

```bash
SPRINT_SHOTS="menu;race;circuito:14;neon:20:2;piloto:0:0:20" tools/unity/build.sh shots
```

Cada paso es `pista:segundos:cámara`. Un cuarto número espera al primer vuelo y avanza esos cuadros. `piloto:hands` suelta los controles al despegar y anota la velocidad. `update:9.9.9` muestra el aviso de versión nueva y `update:web` pregunta al sitio. Las imágenes quedan en `_out/unity/shots`.

`sound` graba 16 s de lo que suena en el taller y al salir a la pista; `sound:0` lo hace sin música. `cine:pista` congela el auto al cruzar el portal y lo captura como auto, mezcla y nave.

## Música y efectos

`export-music.mjs` compone la música del taller (32 compases, 74 s en bucle) y los efectos de los botones. Todo es síntesis propia. Al elegir un auto se oye su propio motor. La música se apaga en Ajustes, Sonido.

## Cómo está armado

| Carpeta | Qué tiene |
| --- | --- |
| `Scripts/Core` | Pista, física, vuelo, rivales y carrera. No depende de Unity |
| `Scripts/Game/Pack.cs` | Lee los `.bytes` de `export-world.mjs` y `export-cars.mjs` |
| `Scripts/Game/World.cs` | Escenario, objetos repetidos por celdas, cielo y luz |
| `Scripts/Game/CarModel.cs` | Auto, nave y transformación |
| `Scripts/Game/Game.cs` | Menú, fases de la carrera y ajuste automático de resolución |
| `Shaders/World.shader` | Un material por clase de objeto, con las fórmulas de la web |

Los ejes de Unity son `x`, altura y `y` de la pista. Los autos miran a `+Z`.

## Aviso de versión nueva

Al abrir, la app lee `https://sprint.jasubip.com/version.json`. Si ahí hay una versión mayor que la suya, muestra un aviso con botón para descargarla, una vez por apertura; el botón también queda en Ajustes, Acerca de, junto a la versión instalada. Sin internet no pasa nada. La versión 1.0.0 no trae este aviso.

Para publicar una versión, sube `bundleVersion` y `bundleVersionCode` en `Assets/Editor/Build.cs`, repite `setup` y `apk`, y sigue los pasos de la [portada](../../web/README.md#portada).

## Diferencias con la web

En modo avión la nave acelera sola: solo quedan la dirección, el freno, subir y bajar. Al aterrizar mantiene el gas 1.6 s mientras el dedo vuelve al pedal.

Los botones táctiles se ocultan solo cuando se usa un control. Un toque en la pantalla los regresa.

## Qué falta

Las salas con amigos no están en esta versión. Si cambia la física, las pistas o los autos de la web, hay que repetir `assets.mjs` y portar el cambio a `Scripts/Core`.
