# MUST DH 2026 · forma aérea

Morro afilado, alas en flecha y tres barras rojas a cada lado de la cola.

## Exterior en Blender

Fuselaje azul con cowl ranurado, alas en flecha, dos derivas, seis luces rojas y salidas poligonales.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![Planta, perfil, frente y trasera](renders/orthographic.webp)

El modelo está en metros, con el morro hacia +X, la izquierda hacia +Y y arriba hacia +Z. Las cotas se estimaron de la lámina. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/ford/mustang-dark-horse-sc-2026/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/MUST-DH-2026-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views hero rear34 high top side front rear \
  --size 1120 --samples 128
```

También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

[Lámina del diseño anterior](blueprint-previous.webp).

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
