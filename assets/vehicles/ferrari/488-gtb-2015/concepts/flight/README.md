# Ferri 488 GTB · forma aérea

Ala delta de puntas recortadas, tomas cóncavas y dos toberas separadas.

## Exterior en Blender

Ala delta con bordes de carbono, dos tomas grandes con rampa pintada, derivas inclinadas, aletas de punta y dos toberas con interior dorado.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,90 × 6,12 × 1,56 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 98 %, perfil 78 %, frente 79 %, trasera 89 %. Es el área común entre las dos siluetas.
- **Diferencias:** el perfil muestra las dos derivas a distinta altura porque está dibujado desde arriba. Mandan el frente y la trasera.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/ferrari/488-gtb-2015/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Ferri-488-GTB-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Imágenes de concepto generadas por Codex con ImageGen para Sprint.
