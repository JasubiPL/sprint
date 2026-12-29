# Transición del Ferri SF90 XX a nave

Prueba visual de una transformación por nanomaterial. El gris metálico de la carrocería y el material oscuro de ruedas y faldones pasan a una corriente densa que recorre el vehículo y se recompone en el fuselaje, las alas y la cola. El piloto y su asiento conservan su punto de anclaje. La [lámina de la nave](../README.md) fija la forma de llegada.

## Doce poses clave

Los tiempos son una propuesta para un clip de **0,88 s**. Las imágenes son referencias generadas con ImageGen. La cámara del bloqueo 3D y el anclaje del piloto se comparten entre las dos formas para corregir las pequeñas variaciones de encuadre y proporción de las imágenes.

[Ver las doce poses en un GIF](preview.gif). La reproducción se ralentizó para facilitar la revisión.

| Pose | Tiempo | Geometría y flujo |
| --- | --- | --- |
| [01](01.webp) | 0,00 s | Auto completo. Fijar el origen de ambas formas en el asiento del piloto. |
| [02](02.webp) | 0,08 s | Arranca una línea tenue en el borde inferior del frente. La silueta sigue cerrada. |
| [03](03.webp) | 0,16 s | La erosión recorre el labio delantero y el borde exterior del paso de rueda. |
| [04](04.webp) | 0,24 s | La corriente de material se extiende hasta los faldones. Aún se leen el cofre y las ruedas. |
| [05](05.webp) | 0,32 s | Cede la defensa y se retira la sección visible de la rueda delantera. Empiezan el morro y las raíces alares. |
| [06](06.webp) | 0,40 s | El morro se afila, desaparece la parrilla y la envolvente acristalada empieza a estrecharse alrededor del piloto. |
| [07](07.webp) | 0,48 s | Quedan la cabina y el fuselaje básico. La superficie alar crece desde la raíz y empiezan las tomas y la cola. |
| [08](08.webp) | 0,56 s | Se definen las tomas naranjas y las salidas de propulsión. El material sigue concentrado en los bordes alares. |
| [09](09.webp) | 0,64 s | El fuselaje queda sellado. El borde de material construye el último tramo de ala hacia las puntas. |
| [10](10.webp) | 0,72 s | Se completan las puntas negras y las aletas traseras. La corriente se reduce a las uniones. |
| [11](11.webp) | 0,80 s | Se estabiliza la silueta final. Se apagan los últimos puntos en las puntas y alrededor de las toberas. |
| [12](12.webp) | 0,88 s | Nave completa y superficie limpia. Termina el efecto de transición. |

## Propuesta de animación

1. **Modelos.** Usar dos mallas finales, auto y nave, con la misma escala y un punto de anclaje en el asiento. Mantener el piloto en ese punto durante todo el clip.
2. **Superficies.** Animar máscaras por zona sobre ambas mallas. La máscara del auto retira material por el frente y los bajos. La de la nave revela el morro, fuselaje, raíces alares, alas, aletas y toberas. La corriente se adhiere a los bordes activos y sigue curvas continuas.
3. **Deformación.** Usar una deformación local en el contorno de los cristales si hace falta. Las ruedas, la carrocería y las alas pueden conservar topologías propias; sus cambios de silueta se resuelven con las máscaras y la corriente entre ellas.
4. **Juego.** Mantener la trayectoria y velocidad del mismo vehículo al pasar al modo de vuelo. La duración, el punto de entrega al control aéreo y el recorrido de partículas se afinan con el primer bloqueo.

Entre las poses 05 y 07 se concentra el mayor cambio de silueta. En ese tramo, solapar la retirada de la defensa con la construcción del morro y la aparición de las raíces alares. El material debe seguir conectado al vehículo durante el cambio.

## Prueba 3D en Blender

Prueba visual aprobada el 27 de diciembre de 2026. [Video a velocidad normal y lenta](hologram.mp4)

![Transición holográfica del auto a la nave](hologram.gif)

Con el auto y la nave generados, ejecutar desde la raíz del repositorio.

```sh
blender -b /ruta/auto.blend --python-exit-code 1 -P assets/vehicles/ferrari/sf90-xx-stradale-2023/concepts/flight/blender/transition.py -- /ruta/nave.blend /ruta/cuadros
```

El material holográfico aparece en el cuadro 6. El barrido espacial recorre las dos mallas hasta el cuadro 18 y recupera el acabado original en el 23. El efecto de puntos combina Voronoi y Fresnel con emisión cian. La prueba dura 0,88 s a 25 fps y usa 18 muestras por cuadro.
