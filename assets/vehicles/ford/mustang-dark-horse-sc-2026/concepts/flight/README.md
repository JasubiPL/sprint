# MUST DH 2026 · forma aérea

Morro afilado, alas en flecha y tres barras rojas a cada lado de la cola.

## Exterior en Blender

Fuselaje de paneles planos con lomo gris, faros triangulares, tomas laterales con borde de luz, alas en flecha con luces en las puntas, tres barras rojas por lado y dos salidas rectangulares.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![La lámina y el modelo en la misma posición](renders/comparison.webp)

La envolvente mide **5,91 × 4,82 × 1,32 m** (largo, ancho y alto). Es una escala de trabajo, sin cotas oficiales. El morro apunta hacia +X, la izquierda hacia +Y y arriba hacia +Z. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

- **Coincidencia con la lámina:** planta 97 %, perfil 83 %, frente 82 %, trasera 81 %. Es el área común entre las dos siluetas.
- **Diferencias:** la trasera dibuja la popa más ancha que la planta. Manda la planta. El escudo es el de JasubiP, en lugar del emblema de la lámina.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/ford/mustang-dark-horse-sc-2026/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/MUST-DH-2026-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views sheet hero rear34 high \
  --size 1200 --samples 28
```

La vista `sheet` rinde planta, perfil, frente y trasera en la posición exacta de la lámina. Con [`blueprint.py`](../../../../../../tools/blender/shared/blueprint.py) se obtiene la comparación. También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

[Lámina del diseño anterior](blueprint-previous.webp).

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
