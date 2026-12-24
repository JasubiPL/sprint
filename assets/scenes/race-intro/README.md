# Intro de carrera

![Salida al atardecer](renders/final-start.webp)

Primera versión de la intro: 30 s, 720 cuadros a 24 fps. MUST DH 2026, Ferri 458, Ferri 488, Claren 720S y Claren 750S se disputan la recta y gana el 750S. **Movimiento y cámaras aprobados por el usuario el 2026-12-23.** El render final en Full HD terminó ese mismo día, tras unas 4 h.

**[Ver el video final de 30 s](renders/race-intro-1080p.mp4)** (1920×1080, sin audio, 10 MB; copia optimizada del original de 35 MB).

**[Ver la vista previa de 30 s](renders/preview-720p.mp4)** (1280×720, sin audio). Está hecha con Workbench: enseña movimiento, ruedas y cámaras, pero no luces, reflejos ni desenfoque.

## Aspecto final

Cuadros sueltos en Full HD con la luz de atardecer de `race_lighting.py`. El usuario dio paso al render final con ellos el 2026-12-23.

| | |
| --- | --- |
| ![Adelantamiento](renders/final-overtake.webp) | ![Persecución](renders/final-chase.webp) |
| ![Freno de aire](renders/final-air-brake.webp) | ![Final](renders/final-winner.webp) |

## Tomas de la vista previa

| | |
| --- | --- |
| ![Salida](renders/start.webp) Salida | ![Adelantamiento](renders/overtake.webp) El 458 adelanta al Mustang |
| ![Persecución](renders/chase.webp) Persecución | ![Paso junto a la cámara](renders/trackside.webp) Cámara fija junto a la pista |
| ![Freno de aire](renders/air-brake.webp) Alerones como freno de aire | ![Mano a mano](renders/side-by-side.webp) Tres en paralelo |
| ![Meta](renders/finish.webp) Cruce de meta | ![Final](renders/winner.webp) Plano final |

## Prueba realista con Cycles

![Salida con Cycles](renders/realism-start.webp)

Un solo cuadro, pendiente de la aprobación del usuario. Conserva movimiento y cámaras. Cambia el motor, la pintura de los autos, el cielo, el asfalto, los árboles y los boxes. De día los autos van con las luces apagadas (pedido del usuario). [Vueltas y puntos débiles](iterations.md).

Necesita en `$SPRINT_HEAVY/polyhaven/` (o `_out/polyhaven/`) los recursos CC0 que lista `race_realism.py`.

```bash
blender -b $RACE --python-exit-code 1 --python $R/render_still.py -- _out/still.png --frames 1 --samples 128
```

Tiempo en una Apple M1, Full HD: 46 a 71 s por cuadro en movimiento con 48 muestras, unas 12 h para los 720 cuadros. Con 128 muestras, unas 22 h (estimado).

## Reconstruir en otra computadora

Hacen falta Blender 5.2, Python 3.9 o posterior y este repo. No se usa ningún `.blend` previo ni se descarga nada. Desde la raíz:

```bash
python3 assets/scenes/race-intro/blender/rebuild.py
```

Si no encuentra Blender, añade `--blender /ruta/a/blender`. Genera los cinco autos, la pista, la escena base y la carrera en `$SPRINT_HEAVY/assets/scenes/race-intro/race.blend`, o en `_out/` si la variable no existe. Tarda unos 3 min en una Apple M1. Lo ya generado se reutiliza; `--force` lo rehace.

Con ese archivo se obtienen los dos vídeos:

```bash
RACE=_out/assets/scenes/race-intro/race.blend
R=assets/scenes/race-intro/blender
# Vista previa de movimiento, unos 2 min
blender -b $RACE --python-exit-code 1 --python $R/preview_720p.py -- _out/preview _out/preview.mp4
# Render final en Full HD, de 4 a 6 h. Si se corta, el mismo comando continúa donde iba
blender -b $RACE --python-exit-code 1 --python $R/render_final.py -- _out/final _out/race-intro.mp4
```

## Scripts

Están en `blender/`, en el orden en que los usa `rebuild.py`.

| Script | Qué hace |
| --- | --- |
| `f1_track.py` | Genera el circuito, las gradas, los boxes y los pórticos |
| `compose_scene.py` | Reúne los autos y la pista en la escena base, con parrilla y cámaras |
| `build_race.py` | Aplica a la escena base los seis scripts siguientes |
| `race_choreography.py` | Trayectorias de los cinco autos y diez tomas de cámara |
| `wheel_spin.py` | Giro de las 20 ruedas según el avance real, con las pinzas fijas |
| `f1_track_realism.py` | Materiales de la pista, asientos y público |
| `mclaren_air_brake.py` | Alerones activos sincronizados con la frenada (cuadros 407 a 458) |
| `camera_fixes.py` | Corrige las tomas 171-245 y 546-620 |
| `race_lighting.py` | Sol y cielo de atardecer, brillo de las luces y calidad del render |
| `preview_720p.py`, `render_final.py` | Vídeos de revisión y final |
| `race_realism.py` | Acabado fotográfico para Cycles, en memoria; no lo usa `rebuild.py` |
| `render_still.py` | Cuadros sueltos con ese acabado, con el tiempo de cada uno |

La reconstrucción se comparó con la escena aprobada en ocho cuadros: las mismas 7121 piezas, con una diferencia máxima de 0,4 mm, y las mismas cámaras.

## Límites conocidos

- La recta mide unos 280 m. Cada toma vuelve a usarla y el salto queda entre dos cuadros, en el corte.
- En la vista previa las ruedas pueden parecer lentas o ir al revés: es el efecto de muestrear a 24 fps sin desenfoque.
- Con calidad final solo se han revisado cinco cuadros sueltos. De cerca, los rines y el pilar trasero del 458 muestran un punteado fino que podría vibrar en movimiento.
- Solo se ha probado en macOS con Blender 5.2.2.
- Los identificadores del código están en español; falta pasarlos a inglés.
