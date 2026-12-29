# Chaleger Demon 170 · forma aérea

Morro ancho, cuatro luces redondas y dos toberas circulares ámbar.

## Exterior en Blender

Morro ancho con cuatro faros redondos y escudo, toma sobre el cofre, franja negra, tomas laterales con lamas en V, alas con placas negras y dos toberas ámbar.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,79 × 5,27 × 1,51 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 85 %, perfil 81 %, frente 88 %, trasera 88 %. Es el área común entre las dos siluetas.
- **Diferencias:** el frente dibuja la parrilla más ancha que la planta. El morro quedó 10 cm más ancho por lado que en la planta y la altura se redujo 5 %.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/dodge/challenger-srt-demon-170-2023/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Chaleger-Demon-170-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
