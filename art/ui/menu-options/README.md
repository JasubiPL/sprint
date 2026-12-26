# Opciones de menú

Prototipo para elegir la interfaz del juego web. No forma parte del juego. Abre `index.html` con un servidor local:

```bash
python3 -m http.server -d art/ui/menu-options 8199
```

| Parte | Opciones |
| --- | --- |
| Menú | A. Taller, B. Tres pasos, C. Mosaico |
| En carrera | 1. Limpia, 2. Tacómetro, 3. Dos pulgares |
| Pausa | 1. Lateral, 2. Botonera |

**Elegidas por el usuario el 2026-12-26: A, 1 y 1.** Ya están en el [juego web](../../../web/README.md#menús).

## Archivos

- `data.js`: autos y trazados, tomados de `web/js/physics.js` y `web/js/track.js`.
- `garage/` y `side/`: autos en el taller y de perfil, de [`tools/blender/garage.py`](../../../tools/blender/garage.py) a 1600 px y 56 muestras.
- `tracks/`: capturas del juego sin interfaz.
- Tipografía: Saira Condensed, The Saira Project Authors, licencia OFL. El letrero del taller usa el mismo archivo, en `SPRINT_HEAVY/fonts/`.

## Vueltas del taller

1. Letrero cortado, mancha blanca en el piso, llantas como donas y lado derecho vacío.
2. Llantas con ranuras, cortina metálica a la derecha y letrero completo. La puerta y el letrero quemaban la imagen.
3. Brillos más bajos, sin mancha en el piso y más luz al frente del auto. Es la versión del prototipo.

El juego usa imágenes propias de 1440 px, generadas con `tools/web/garage.py`.
