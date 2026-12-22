---
name: vehicle-modeling
description: Diseñar y modelar un vehículo original que se transforma en auto, lancha y avión, con Blender y scripts. Úsala para cualquier vehículo, pieza de vehículo, cabina, piloto o animación de transformación.
---

# Modelado de vehículos

Lee antes `knowledge/vehicles.md`, `knowledge/transformation.md` y `knowledge/photoreal-render.md`.

## Flujo

1. **Ficha.** En `models/vehicles/<vehiculo>/brief.md`: carácter, tipo de auto, medidas en metros (largo, ancho, alto, distancia entre ejes, rueda), motor, peso y paleta. Reúne 3–6 **fotos reales** de la categoría para proporción y material.
2. **Tres formas en gris.** Auto, lancha y avión con volúmenes simples, a escala, con una figura de 1.76 m. Enseña 2 o 3 propuestas al usuario. **Espera su elección.**
3. **Mapa de piezas.** Tabla de cada pieza: dónde está en cada forma, cómo se mueve (gira, desliza, se pliega) y alrededor de qué eje. Nada aparece ni desaparece.
4. **Transformación en gris.** Comprueba el movimiento completo y mide choques **antes** de detallar.
5. **Auto en alta**, por partes: carrocería, ruedas y frenos, luces, vidrios, cabina y piloto, bajos, y al final suciedad.
6. **Una fija que pase por foto.** Pasa las puertas de `realism-iteration` y espera el OK.
7. **Lancha y avión en alta**, con el mismo rigor y sus propias fijas (en agua y en vuelo).
8. **Animación** y versión de juego (LOD, horneado, colisión).
9. **Cierre:** `progress.md`, `learnings.md`, commit y aviso al usuario.

## Reglas técnicas

- Frente hacia **+X**, izquierda **+Y**, arriba **+Z**, origen en el suelo bajo el centro de los ejes. Todo en metros.
- Un objeto por pieza móvil, con el origen en su bisagra. Jerarquía: raíz → chasis → piezas; cada rueda en su dirección y su giro.
- La llanta no gira como objeto si se deforma al apoyar: gira su textura y el rin.
- Dos versiones de cada material: *alta* (nodos, Cycles) y *juego* (texturas horneadas).
- La suciedad usa coordenadas de la pieza en reposo, no del mundo, para que no se deslice.
