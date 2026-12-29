# Claren 750S · forma aérea

Morro afilado, túneles angulares y puntas alares simétricas inclinadas hacia abajo.

## Exterior en Blender

Morro en punta, ala con huecos angulosos y borde negro, puntas dobladas, lomo de carbono, dos toberas y alerón con placas en los extremos.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **6,56 × 4,87 × 1,46 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 95 %, perfil 58 %, frente 83 %, trasera 59 %. Es el área común entre las dos siluetas.
- **Diferencias:** el frente está dibujado más ancho que la planta. Se conservó la planta. La vista de perfil se renderiza en ángulo, como está dibujada.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/mclaren/750s-2023/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Claren-750S-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
