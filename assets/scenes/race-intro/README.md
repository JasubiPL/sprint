# Intro de carrera

![Salida en EEVEE](renders/eevee-start.webp)

Primera versión de la intro: 30 s, 720 cuadros a 24 fps. MUST DH 2026, Ferri 458, Ferri 488, Claren 720S y Claren 750S se disputan la recta y gana el 750S. **Movimiento y cámaras aprobados por el usuario el 2026-12-23.** El render final en Full HD está pendiente.

**[Ver la vista previa de 30 s](renders/preview-720p.mp4)** (1280×720, sin audio). Está hecha con Workbench: enseña movimiento, ruedas y cámaras, pero no luces, reflejos ni desenfoque.

| | |
| --- | --- |
| ![Salida](renders/start.webp) Salida | ![Adelantamiento](renders/overtake.webp) El 458 adelanta al Mustang |
| ![Persecución](renders/chase.webp) Persecución | ![Paso junto a la cámara](renders/trackside.webp) Cámara fija junto a la pista |
| ![Freno de aire](renders/air-brake.webp) Alerones como freno de aire | ![Mano a mano](renders/side-by-side.webp) Tres en paralelo |
| ![Meta](renders/finish.webp) Cruce de meta | ![Final](renders/winner.webp) Plano final |

## Scripts

Están en `blender/` y se aplican en este orden. Cada uno comprueba su resultado y ninguno guarda ni renderiza por su cuenta, salvo `f1_track.py`, que crea su propio `.blend`.

| Script | Qué hace |
| --- | --- |
| `f1_track.py` | Genera el circuito, las gradas, los boxes y los pórticos |
| `race_choreography.py` | Trayectorias de los cinco autos y diez tomas de cámara |
| `wheel_spin.py` | Giro de las 20 ruedas según el avance real, con las pinzas fijas |
| `f1_track_realism.py` | Materiales de la pista, asientos y público |
| `mclaren_air_brake.py` | Alerones activos sincronizados con la frenada (cuadros 407 a 458) |
| `camera_fixes.py` | Corrige las tomas 171-245 y 546-620 |
| `build_race.py` | Aplica los cinco pasos sobre una copia de la escena base |
| `preview_720p.py` | Genera la vista previa |

```bash
blender -b base.blend --python-exit-code 1 --python assets/scenes/race-intro/blender/build_race.py -- race.blend
blender -b race.blend --python-exit-code 1 --python assets/scenes/race-intro/blender/preview_720p.py -- _out/frames _out/preview.mp4
```

Probado con Blender 5.2.2 en una Apple M1. Repetir la cadena desde la escena base dio las mismas posiciones, cámaras y mallas que la versión aprobada.

## Límites conocidos

- **La escena base no sale de un script.** Los cinco autos, la pista, las luces y las dos cámaras están reunidos en un `.blend` que se conserva fuera del repo y no hay script que lo arme. Sin él no se puede ejecutar `build_race.py`.
- La recta mide unos 280 m. Cada toma vuelve a usarla y el salto queda entre dos cuadros, en el corte.
- En la vista previa las ruedas pueden parecer lentas o ir al revés: es el efecto de muestrear a 24 fps sin desenfoque.
- Con calidad final solo se han revisado los cuadros 1 y 60. El 60 queda oscuro lejos de los focos de la salida.
- Los identificadores del código están en español; falta pasarlos a inglés.
