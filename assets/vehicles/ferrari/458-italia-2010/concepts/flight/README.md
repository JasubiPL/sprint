# Ferri 458 Italia · forma aérea

Ala delta curva, una deriva central y tres toberas juntas.

## Exterior en Blender

Casco de una pieza con ala curva, cabina larga, dos tomas ovaladas, deriva central con filo rojo y tres toberas juntas. Los aros de las puntas van pegados al borde del ala.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,90 × 6,48 × 1,82 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 99 %, perfil 94 %, frente 91 %, trasera 91 %. Es el área común entre las dos siluetas.
- **Diferencias:** el frente y la trasera están dibujados cerca de 17 % más altos que el perfil. La cabina quedó en un punto medio.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/ferrari/458-italia-2010/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Ferri-458-Italia-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Imágenes de concepto generadas por Codex con ImageGen para Sprint.
