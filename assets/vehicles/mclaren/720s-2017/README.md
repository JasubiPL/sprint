# Claren 720S

![Tres cuartos frontal al anochecer con luces y escudo encendidos](renders/hero.webp)

Basado en el McLaren 720S de 2017. Lleva el escudo de JasubiP en lugar de los emblemas de la marca y su nombre en la placa.

| Izquierda | Derecha |
| --- | --- |
| ![Costado izquierdo](renders/day-left.webp) | ![Costado derecho](renders/day-right.webp) |
| ![Frente](renders/day-front.webp) | ![Trasera](renders/day-rear.webp) |
| ![Tres cuartos frontal de día](renders/day-front34.webp) | ![Tres cuartos trasero de día](renders/day-rear34.webp) |
| ![Escudo delantero blanco](renders/shield-front.webp) | ![Escudo trasero rojo](renders/shield-rear.webp) |
| ![Faro de día](renders/headlamp.webp) | ![Faro encendido](renders/headlamp-lit.webp) |

![Tres cuartos trasero con luces encendidas](renders/lights-rear.webp)

Solo exterior, con cristales opacos. No se modelaron cabina, motor, chasis ni suspensión.

[Ficha técnica](vehicle.json) · [Fuentes](references/README.md) · [Proceso de modelado](iterations.md)

## Reproducción

El generador de la carrocería es compartido con el [Claren 750S](../750s-2023/README.md). Desde la raíz con Blender 5.3.1. Las vistas en exterior necesitan los recursos CC0 indicados en la [guía del MUST DH 2026](../../ford/mustang-dark-horse-sc-2026/README.md#reproducción), que también explica las luces.

```sh
export SPRINT_HEAVY="$HOME/sprint-sc"
blender -b --python-exit-code 1 -P assets/vehicles/mclaren/720s-2017/blender/model.py
CAR="$SPRINT_HEAVY/assets/vehicles/mclaren/720s-2017/McLaren-720S-2017.blend"
LIGHTS=drl,tail,badge blender -b "$CAR" --python-exit-code 1 -P tools/blender/render_sides.py
SCENE=dusk EXPOSURE=.55 VIEWS=front34,rear34,badge_front,badge_rear,headlamp \
  blender -b "$CAR" --python-exit-code 1 -P tools/blender/render_sides.py
```
