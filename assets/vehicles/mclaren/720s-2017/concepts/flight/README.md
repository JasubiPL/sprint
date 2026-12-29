# Claren 720S · forma aérea

Morro redondeado, túneles ovalados amplios y puntas alares simétricas inclinadas hacia abajo.

## Exterior en Blender

Ala de una pieza con dos huecos ovalados, puntas hacia abajo, cabina redonda, carbono en el lomo, dos toberas juntas y alerón alto sobre dos soportes.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,88 × 7,09 × 2,22 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 83 %, perfil 47 %, frente 79 %, trasera 73 %. Es el área común entre las dos siluetas.
- **Diferencias:** en el perfil el ala apunta hacia atrás y en la planta hacia el frente. Manda la planta. La vista de perfil se renderiza en ángulo, como está dibujada.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/mclaren/720s-2017/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Claren-720S-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
