# Mustang Dark Horse SC 2026 · Track Pack

![Exterior azul en estudio](renders/hero.webp)

Estudio independiente en Blender, sin integración en Sprint. Los cristales opacos ocultan la cabina vacía. Las ruedas, la carrocería, los cristales y las fascias están agrupados para edición. Los emblemas y las tomas de aire están simplificados. El fondo plano representa únicamente el volumen inferior. No se reconstruyeron chasis, suspensión ni motor.

![Perfil, planta, frente y trasera](renders/orthographic.webp)

Las vistas frontal y trasera tienen mayor escala. La lámina sirve para revisar proporciones. Para medir, usa la escena en metros.

[Ficha técnica](vehicle.json) · [Fuentes](references/README.md) · [Cotas y ejes](blueprints/README.md)

## Reproducción

Desde la raíz con Blender 4.3.2 en un proceso nuevo. El generador borra la escena actual. Usa una carpeta de salida exclusiva.

```sh
SPRINT_HEAVY="$HOME/sprint-sc" SAVE=1 WIDTH=1504 SAMPLES=48 VIEWS=hero,side,back \
  blender -b --python-exit-code 1 -P assets/vehicles/ford/mustang-dark-horse-sc-2026/blender/model.py
```

Para las vistas ortográficas usa `VIEWS=ortho-side,ortho-top,ortho-front,ortho-rear`. Cycles escribe PNG. Las imágenes publicadas llevan reducción de ruido externa con Open Image Denoise y compresión WebP.

El archivo editable queda en `$HOME/sprint-sc/assets/vehicles/ford/mustang-dark-horse-sc-2026/Dark-Horse-SC-2026.blend`. Los PNG quedan en la misma carpeta. Sin `SPRINT_HEAVY` se usa `_out/` como raíz.

[Proceso de modelado](iterations.md)
