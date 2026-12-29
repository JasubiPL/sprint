# VYD Seal · forma aérea

Alas rectas con guías cian y dos motores sobre soportes separados.

## Exterior en Blender

Cápsula negra con línea cian alrededor de la cabina, alas rectas con franja quebrada, dos motores sobre soportes y cola en mariposa con filo rojo.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **4,85 × 8,33 × 1,56 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 95 %, perfil 49 %, frente 57 %, trasera 74 %. Es el área común entre las dos siluetas.
- **Diferencias:** el frente y la trasera están dibujados desde arriba. Por eso las aletas parecen subir en una y bajar en la otra. En el modelo suben, como en el perfil. Estas vistas se renderizan inclinadas.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/byd/seal-2022/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/VYD-Seal-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
