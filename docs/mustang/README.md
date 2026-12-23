# Mustang Dark Horse SC 2026 · Track Pack

![Exterior azul en estudio](hero.webp)

Estudio independiente en Blender, sin integración en Sprint. Los cristales opacos ocultan la cabina vacía. Las ruedas, la carrocería, los cristales y las fascias están agrupados para edición. Los emblemas y las tomas de aire están simplificados. El fondo plano representa únicamente el volumen inferior. No se reconstruyeron chasis, suspensión ni motor.

![Perfil, planta, frente y trasera](orthographic.webp)

Las vistas frontal y trasera tienen mayor escala. La lámina sirve para revisar proporciones. Para medir, usa la escena en metros.

## Referencias

La [ficha técnica de Ford](https://www.fromtheroad.ford.com/content/dam/fordmediasite/us/en/library/2026/2026-ford-mustang-dark-horse-sc/26MY%20Mustang%20DarkHorseSC%20TechSpecs.pdf) fija la batalla de 107 pulgadas y las vías de 64 y 64,5 pulgadas. Las dimensiones de referencia son 190,6 × 76,5 × 53,7 pulgadas sin espejos. La malla es una aproximación visual y algunos elementos sobresalen.

Sin un plano de fábrica verificable, se estimaron los contornos a partir del [perfil y las fotos de presentación](https://www.mustang7g.com/2026-mustang-dark-horse-sc-official-specs-photos-videos/), la [galería de exteriores](https://www.caranddriver.com/photos/g70002507/2026-ford-mustang-dark-horse-sc-revealed-exterior-gallery/) y las [vistas de la carrocería](https://www.carsales.com.au/editorial/details/2026-ford-mustang-dark-horse-sc-debuts-but-key-details-mia-151211/).

## Reproducción

Desde la raíz con Blender 4.3.2 en un proceso nuevo. El generador borra la escena actual. Usa una carpeta de salida exclusiva.

```sh
SPRINT_HEAVY="$HOME/sprint-sc" SAVE=1 WIDTH=1504 SAMPLES=48 VIEWS=hero,side,back \
  blender -b --python-exit-code 1 -P tools/blender/mustang/model.py
```

Para las vistas ortográficas usa `VIEWS=ortho-side,ortho-top,ortho-front,ortho-rear`. Cycles escribe PNG. Las imágenes publicadas llevan reducción de ruido externa con Open Image Denoise y compresión WebP.

[Proceso de modelado](iterations.md)
