# Iteraciones · Prueba realista de la salida

Cámara fija: cuadro 1. Control en movimiento: 130, 225, 430 y 700. Referencias: los renders por auto y dos fotos de parrilla de Suzuka en Wikimedia Commons (CC BY-SA 4.0, solo consulta): *Starting grid at 2016 International Suzuka 1000km (3)* y *Starting grid at 2019 Suzuka 300km (1)*.

| Vuelta | Qué delataba el CGI | Corrección |
| --- | --- | --- |
| 1 | Pintura básica, cielo pintado, asfalto sin textura, colinas y conos | Materiales de `render_sides.py`, HDRI, asfalto escaneado y árboles reales |
| 2 | Autos en sombra, sin volumen | Sol lateral a 250° y 30° de altura, elegido entre cuatro opciones |
| 3 | Boxes planos y haces de faros sobre el asfalto al sol | Garajes abiertos, planta alta con ventanas y luces apagadas |
| 4 | LED encendidos pese al interruptor, marcas de goma muy anchas | Emisión apagada por nombre y vetas más finas |
| 5 | Ruedas fantasma y pasos de rueda vacíos en movimiento | 16 tramos de desenfoque por rueda |

**Sigue débil:** parabrisas lisos porque el cielo no tiene nubes, garajes casi vacíos, líneas pintadas demasiado limpias y vallas publicitarias planas.

**Pendiente antes de aprobar:** revisor nuevo, pruebas de luz y parpadeo entre cuadros seguidos.
