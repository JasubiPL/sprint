# Maro ZL1 1LE

![Tres cuartos frontal al anochecer con luces y escudo encendidos](renders/hero.webp)

Basado en el Chevrolet Camaro ZL1 1LE de 2018, el Camaro de serie más enfocado a pista: 650 hp, alerón fijo de fibra y aletas en la fascia. Va en blanco con cofre negro satinado. Lleva el escudo de JasubiP en lugar de los emblemas de la marca y su nombre en la placa.

| Izquierda | Derecha |
| --- | --- |
| ![Costado izquierdo](renders/day-left.webp) | ![Costado derecho](renders/day-right.webp) |
| ![Frente](renders/day-front.webp) | ![Trasera](renders/day-rear.webp) |
| ![Tres cuartos frontal de día](renders/day-front34.webp) | ![Tres cuartos trasero de día](renders/day-rear34.webp) |
| ![Escudo delantero blanco](renders/shield-front.webp) | ![Escudo trasero rojo](renders/shield-rear.webp) |
| ![Faro de día](renders/headlamp.webp) | ![Faro encendido](renders/headlamp-lit.webp) |

![Tres cuartos trasero con luces encendidas](renders/lights-rear.webp)

![Alerón, luces y salidas de escape](renders/wing.webp)

Solo exterior, con cristales opacos. No se modelaron cabina, motor, chasis ni suspensión.

[Ficha técnica](vehicle.json) · [Fuentes](references/README.md) · [Proceso de modelado](iterations.md)

## Reproducción

Desde la raíz con Blender 5.3.1. Las vistas en exterior necesitan los recursos CC0 indicados en la [guía del MUST DH 2026](../../ford/mustang-dark-horse-sc-2026/README.md#reproducción), que también explica las luces.

```sh
export SPRINT_HEAVY="$HOME/sprint-sc"
blender -b --python-exit-code 1 -P assets/vehicles/chevrolet/camaro-zl1-1le-2018/blender/model.py
CAR="$SPRINT_HEAVY/assets/vehicles/chevrolet/camaro-zl1-1le-2018/Chevrolet-Camaro-ZL1-1LE-2018.blend"
SAMPLES=128 LIGHTS=drl,tail,badge VIEWS=front34,rear34,left,right,front,rear,headlamp,wing \
  blender -b "$CAR" --python-exit-code 1 -P tools/blender/render_sides.py
SAMPLES=128 SCENE=dusk EXPOSURE=.55 VIEWS=front34,rear34,badge_front,badge_rear,headlamp \
  blender -b "$CAR" --python-exit-code 1 -P tools/blender/render_sides.py
```
