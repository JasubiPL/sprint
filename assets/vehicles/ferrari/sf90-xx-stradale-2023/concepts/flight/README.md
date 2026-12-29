# Ferri SF90 XX · forma aérea

Nave atmosférica de carreras del [Ferri SF90 XX](../../README.md) de Sprint. La forma aérea tiene una silueta propia y comparte con el auto el gris, el carbono y los acentos naranjas.

![Render del modelo editable en Blender](renders/hero.webp)

El exterior tiene un fuselaje delta continuo, cristal blindado opaco, dos tomas cóncavas, dos toberas y aletas separadas. El modelo incluye seis cámaras de revisión y un marcador invisible para alinear la cabina con el auto durante la transición. La cabina queda vacía.

![Lámina con planta, perfil, frente y trasera de la nave](blueprint.webp)

## Referencia de modelado

- **Planta:** traza el morro, el contorno de las alas y la posición longitudinal de la cabina y las tomas.
- **Perfil:** alinea el morro y el extremo de las toberas con la planta. Usa esta vista para la altura de la cabina y el fuselaje.
- **Frente y trasera:** centra ambas en el eje del fuselaje y reescala por envergadura antes de usarlas en Blender. Úsalas para la inclinación de las aletas, la sección alar y la separación de las toberas.

Las vistas de concepto son aproximadas. Se usó la planta para el contorno, el perfil para las alturas y la [vista en vuelo elegida](concept.webp) para el volumen y los materiales. Las [vistas ortográficas del modelo](renders/orthographic.webp) y la [vista trasera en tres cuartos](renders/rear34.webp) muestran la geometría resultante.

## Modelo y regeneración

La envolvente del modelo mide aproximadamente **6,31 × 5,17 × 1,47 m**. Es una escala de trabajo inferida del concepto. El archivo usa +X hacia el morro, +Y a la izquierda y +Z hacia arriba. El generador del auto usa −X hacia el frente. Al combinarlos, hay que alinear los ejes y el marcador `Pilot anchor | align to road model`.

Ejecuta desde la raíz de Sprint con Blender 5.3.1. El generador guarda el archivo binario fuera del repositorio e incluye materiales procedurales y cámaras en el propio `.blend`.

```bash
blender -b --python-exit-code 1 \
  --python assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/blender/model.py -- \
  --blend /ruta/de/salida/Ferri-SF90-XX-Aircraft.blend \
  --renders /ruta/de/salida/renders \
  --views hero rear34 top side front rear --size 1050 --samples 24
```

Si se omite `--blend`, el archivo se escribe bajo `SPRINT_HEAVY`. La [bitácora visual](iterations.md) describe los ajustes de silueta y acabado. El modelo está preparado para revisión de exterior y para el bloqueo de la [transición nanotecnológica](transition/README.md).

## Tomas en vuelo

![Vistas frontal, lateral y trasera en vuelo](renders/flight.webp)

Tres tomas en Cycles de **4096 × 2304 px**, hasta 128 muestras y PNG de 16 bits. El fuselaje y sus reflejos se renderizan a partir del `.blend`. El compositor coloca los tres fondos alpinos generados con ImageGen detrás de la nave. La iluminación usa el [HDRI Driving School de Poly Haven](https://polyhaven.com/a/driving_school), CC0, junto con luz solar suave.

```bash
blender -b /ruta/Ferri-SF90-XX-Aircraft.blend --python-exit-code 1 \
  --python assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/blender/render_flight.py -- \
  --plates assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/renders/flight-plates \
  --environment /ruta/polyhaven/driving_school_8k.hdr \
  --output /ruta/de/salida/vuelo --width 4096 --samples 128 --device METAL
```

Elige `--device CPU` en equipos sin Metal. La opción `--views` acepta `front`, `side` y `rear` para repetir una toma.
