# Maro ZL1 1LE · forma aérea

VTOL de silueta en H, con fuselaje en cuña y dos ventiladores basculantes.

## Exterior en Blender

Góndolas octogonales con nueve aspas por conducto, uniones laterales y cola elevada de doble soporte.

![Vista de estudio](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![Planta, perfil, frente y trasera](renders/orthographic.webp)

El modelo está en metros, con el morro hacia +X, la izquierda hacia +Y y arriba hacia +Z. Las cotas se estimaron de la lámina. La raíz contiene las posiciones de las salidas y de las puntas, junto al marcador del piloto para alinear la forma terrestre.

Ejecuta desde la raíz de Sprint. Sustituye `blender` por la ruta del ejecutable de Blender 5.3.1 si hace falta.

```bash
blender --background --python-exit-code 1 \
  --python assets/vehicles/chevrolet/camaro-zl1-1le-2018/concepts/flight/blender/model.py -- \
  --blend "/ruta/fuera-del-repo/Maro-ZL1-1LE-Aircraft.blend" \
  --renders "/ruta/fuera-del-repo/renders" --views hero rear34 high top side front rear \
  --size 1120 --samples 128
```

También se puede definir `SPRINT_HEAVY` y omitir `--blend`. Consulta la [bitácora de revisión](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Los ventiladores se muestran en posición de despegue vertical. Las vistas son referencias visuales sin cotas. Ajusta planta y perfil por el largo, y frente y trasera por la envergadura antes de modelar.

[Lámina del diseño anterior](blueprint-previous.webp).

Imágenes de concepto generadas por Codex con ImageGen para Sprint.
