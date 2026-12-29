# Arger Redeye · forma aérea

Fuselaje ancho en cuña, barra roja trasera y dos toberas rectangulares.

## Exterior en Blender

Cuña azul facetada con lomo negro, faros en C, tomas laterales con lamas en V, cabina con franja clara, aleta central, barra roja y dos salidas rectangulares.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,87 × 4,90 × 1,54 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 97 %, perfil 83 %, frente 93 %, trasera 93 %. Es el área común entre las dos siluetas.
- **Diferencias:** la lámina es azul y el auto es morado. El modelo sigue la lámina.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/dodge/charger-srt-hellcat-redeye-2023/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Arger-Redeye-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
