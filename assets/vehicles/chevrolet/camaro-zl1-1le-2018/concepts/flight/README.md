# Maro ZL1 1LE · forma aérea

VTOL de silueta en H, con fuselaje en cuña y dos ventiladores basculantes.

## Exterior en Blender

Casco facetado en dos tonos, góndolas octogonales con ventilador hacia arriba, articulación con aro ámbar y pistón, dos brazos de cola y alerón con luces rojas.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,39 × 7,31 × 2,15 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 94 %, perfil 64 %, frente 82 %, trasera 85 %. Es el área común entre las dos siluetas.
- **Diferencias:** las góndolas miden el doble de largo en la planta que en el perfil, y el frente es más alto que el perfil. Mandan la planta y el frente, con la altura reducida 8 %.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/chevrolet/camaro-zl1-1le-2018/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Maro-ZL1-1LE-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Los ventiladores se muestran en posición de despegue vertical. Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

[Lámina del diseño anterior](blueprint-previous.webp).

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
