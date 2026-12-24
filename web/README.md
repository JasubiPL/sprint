# Sprint en el navegador

![Carrera con el Ferri 458 Italia](renders/race.webp)

Carrera jugable de 4 vueltas con los cinco autos del catálogo y el circuito de la [intro](../assets/scenes/race-intro/README.md). Usa Three.js sobre WebGPU y pasa a WebGL 2 si el navegador no lo admite. Es un prototipo: **no decide el motor del juego**, que sigue abierto en [`decisions.md`](../knowledge/decisions.md).

| Menú | Controles táctiles |
| --- | --- |
| ![Selección de auto](renders/menu.webp) | ![Celular en horizontal](renders/touch.webp) |

## Probarlo

Los modelos y texturas no están en el repo; se generan. Hacen falta Python 3.13, Node 22 y Blender 5.3, o el módulo `bpy` de `requirements.txt`. Desde la raíz:

```bash
pip install -r requirements.txt
python3 tools/web/build.py
python3 -m http.server -d web 8000
```

Tarda unos 5 min la primera vez. `--only f458` construye un solo auto y `--force` lo rehace todo. Los GLB quedan en `_out/web/glb/` (o en `$SPRINT_HEAVY`) para usarlos en otros proyectos.

## Controles

| Acción | Teclado | Control | Táctil |
| --- | --- | --- | --- |
| Girar | Flechas o A y D | Palanca izquierda | Flechas, volante o deslizar |
| Acelerar y frenar | Flechas o W y S | Gatillos | Pedales de gas y freno |
| Derrape | Espacio | B | Botón Derrape; deslizar de Gas a Derrape mantiene el gas |
| Cámara, volver a pista, pausa | C, R, P | Y, Select, Start | Iconos de arriba |

En celular se ajustan dirección, acelerador, ayuda en curvas, sensibilidad y mano, desde el menú o la pausa.

En computadora, F muestra cuadros por segundo, resolución y si usa WebGPU o WebGL 2.

## Código

| Archivo | Qué hace |
| --- | --- |
| `js/track.js` | Trazado de `f1_track.py`, proyección sobre el eje y trazada ideal |
| `js/physics.js` | Física de dos ejes, motor, caja, ayudas y choques |
| `js/race.js` | Parrilla, IA, vueltas y posiciones |
| `js/world.js` | Pista, gradas, público, boxes, árboles, cielo y luz |
| `js/cars.js` | Arma los GLB: pintura, luces, ruedas y alerón activo |
| `js/effects.js` | Humo, chispas y marcas de llanta |
| `js/synth.js`, `js/audio.js` | Síntesis de motores, público y mezcla |
| `js/main.js` | Render, cámaras, interfaz y controles |

`track.js`, `physics.js` y `race.js` no dependen de gráficos. `node tools/web/simulate.mjs` corre carreras completas y muestra tiempos, choques y posiciones.

## Límites conocidos

- Probado en Chromium con render por software. El usuario lo jugó en celular y PC; falta registrar cuadros por segundo.
- El sonido se revisó por espectro, no de oído.
- `build.py` se probó con el módulo `bpy`; falta probarlo con el ejecutable de Blender.
- Potencia, peso y agarre son valores de juego, no fichas oficiales.
- Solo la forma de auto; lancha y avión no están.
- Three.js y la tipografía se cargan de internet.
