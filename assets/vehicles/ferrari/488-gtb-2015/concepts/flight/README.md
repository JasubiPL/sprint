# Ferri 488 GTB · forma aérea

Ala delta de puntas recortadas, tomas cóncavas y dos toberas separadas.

![Render del modelo en Blender](renders/hero.webp)

![Tres cuartos trasero](renders/rear34.webp)

![Planta, perfil, frente y trasera del modelo](renders/orthographic.webp)

## Modelo

La envolvente mide **5,90 × 6,14 × 1,43 m** (largo, ancho y alto). Es una escala de trabajo inferida del concepto. Usa los mismos ejes que la nave del [Ferri SF90 XX](../../../sf90-xx-stradale-2023/concepts/flight/README.md): +X hacia el morro, +Y a la izquierda y +Z hacia arriba, con el marcador `Pilot anchor | align to road model`. La raíz guarda la posición de las toberas (`jets`) y de las puntas (`tips`) para la animación.

- **Coincidencia con la lámina:** planta 98 %, perfil 85 %, frente 69 %, trasera 82 %. Es el área común entre las dos siluetas.
- **Alturas:** el frente de la lámina es cerca de un 30 % más alto que el perfil. El modelo usa un punto intermedio.
- **Aletas:** el perfil dibuja las dos en posiciones distintas. En el modelo son simétricas, como en la planta.

Ejecuta desde la raíz de Sprint con Blender 5.3.1. El `.blend` se guarda fuera del repositorio.

```bash
blender --background --python-exit-code 1 --python assets/vehicles/ferrari/488-gtb-2015/concepts/flight/blender/model.py -- \
  --blend /ruta/de/salida/Ferri-488-GTB-Aircraft.blend \
  --renders /ruta/de/salida/renders --views hero rear34 high top side front rear \
  --size 1120 --samples 128
```

Si se omite `--blend`, el archivo se escribe bajo `SPRINT_HEAVY`. Las piezas comunes están en [`aircraft.py`](../../../../../../tools/blender/shared/aircraft.py) y las correcciones, en la [bitácora visual](iterations.md).

## Referencias

![Concepto en vuelo](concept.webp)

![Planta, perfil izquierdo, frente y trasera](blueprint.webp)

Las vistas son referencias visuales sin cotas. Imágenes de concepto generadas por Codex con ImageGen para Sprint.
