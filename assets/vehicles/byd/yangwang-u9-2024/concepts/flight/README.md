# VYD Yangwang U9 · forma aérea

Alas articuladas con juntas ámbar. Tomas oscuras al frente y cuatro salidas violetas hacia atrás. Para estas caras manda la lámina corregida.

## Exterior en Blender

Casco negro facetado con faros ámbar en garra, alas y aletas bajas unidas por anillos ámbar, motores con cuatro salidas violetas, dos derivas y dos puntas de cola.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,43 × 7,91 × 2,05 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 95 %, perfil 59 %, frente 55 %, trasera 61 %. Es el área común entre las dos siluetas.
- **Diferencias:** el perfil muestra las alas mucho más atrás que la planta, y el frente está dibujado desde arriba. Manda la planta. Las vistas de frente, trasera y perfil se renderizan inclinadas.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/byd/yangwang-u9-2024/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/VYD-Yangwang-U9-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
