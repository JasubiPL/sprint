# MUST DH 2026

![Tres cuartos frontal al anochecer con luces y escudo encendidos](renders/hero.webp)

Basado en el Ford Mustang Dark Horse SC 2026 con Track Pack. Lleva el escudo de JasubiP en lugar de los emblemas de la marca.

| Izquierda | Derecha |
| --- | --- |
| ![Costado izquierdo](renders/day-left.webp) | ![Costado derecho](renders/day-right.webp) |
| ![Frente](renders/day-front.webp) | ![Trasera](renders/day-rear.webp) |
| ![Escudo delantero blanco](renders/shield-front.webp) | ![Escudo trasero rojo](renders/shield-rear.webp) |

![Tres cuartos trasero con luces encendidas](renders/lights-rear.webp)

Estudio independiente en Blender, sin integración en Sprint. Los cristales opacos ocultan la cabina vacía. Las ruedas, la carrocería, los cristales y las fascias están agrupados para edición. Las tomas de aire están simplificadas. El fondo plano representa únicamente el volumen inferior. No se reconstruyeron chasis, suspensión ni motor.

![Perfil, planta, frente y trasera](renders/orthographic.webp)

Las vistas frontal y trasera tienen mayor escala. La lámina sirve para revisar proporciones. Para medir, usa la escena en metros.

[Ficha técnica](vehicle.json) · [Fuentes](references/README.md) · [Cotas y ejes](blueprints/README.md)

## Luces

Cada función es una propiedad de la escena entre 0 y 1: `light_drl`, `light_low`, `light_high`, `light_tail`, `light_brake`, `light_turn_left`, `light_turn_right` y `light_badge` para el escudo. Se cambian en Blender en *Scene > Custom Properties* y admiten fotogramas clave. Este auto no tiene luz de reversa modelada. Desde la terminal, `LIGHTS` acepta una lista, `all` u `off`.

## Reproducción

Desde la raíz con Blender 5.3.1 en un proceso nuevo. El generador borra la escena actual. Usa una carpeta de salida exclusiva.

```sh
SPRINT_HEAVY="$HOME/sprint-sc" SAVE=1 WIDTH=1504 SAMPLES=48 VIEWS=hero,side,back \
  blender -b --python-exit-code 1 -P assets/vehicles/ford/mustang-dark-horse-sc-2026/blender/model.py
```

Las vistas en exterior parten de ese `.blend`. Necesitan en `$SPRINT_HEAVY/polyhaven/` dos recursos CC0 de Poly Haven: `driving_school_8k.hdr` y los mapas `asphalt_track_{diff,rough,disp}_4k.jpg`.

```sh
export SPRINT_HEAVY="$HOME/sprint-sc"
CAR="$SPRINT_HEAVY/assets/vehicles/ford/mustang-dark-horse-sc-2026/Dark-Horse-SC-2026.blend"
# De día: left, front, right, rear
LIGHTS=drl,tail,badge blender -b "$CAR" --python-exit-code 1 -P tools/blender/render_sides.py
# Al anochecer con luces y acercamientos al escudo
SCENE=dusk EXPOSURE=.55 VIEWS=front34,rear34,badge_front,badge_rear \
  blender -b "$CAR" --python-exit-code 1 -P tools/blender/render_sides.py
```

Para las vistas ortográficas usa `VIEWS=ortho-side,ortho-top,ortho-front,ortho-rear`. Cycles escribe PNG. Las imágenes publicadas llevan reducción de ruido externa con Open Image Denoise y compresión WebP.

El archivo editable queda en `$HOME/sprint-sc/assets/vehicles/ford/mustang-dark-horse-sc-2026/Dark-Horse-SC-2026.blend`. Los PNG quedan en la misma carpeta. Sin `SPRINT_HEAVY` se usa `_out/` como raíz.

[Proceso de modelado](iterations.md)
