# VYD Yangwang U9 · forma aérea

Alas articuladas con juntas ámbar. Tomas oscuras al frente y cuatro salidas violetas hacia atrás. Para estas caras manda la lámina corregida.

## Exterior en Blender

Dos niveles de alas, bandas ámbar, rejillas delanteras y cuatro salidas violetas.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![Planta, perfil, frente y trasera](renders/orthographic.webp)

El modelo está en metros, con el morro hacia +X, la izquierda hacia +Y y arriba hacia +Z. Las cotas se estimaron de la lámina. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/byd/yangwang-u9-2024/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/VYD-Yangwang-U9-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views hero rear34 high top side front rear \
  --size 1120 --samples 128
```

También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
