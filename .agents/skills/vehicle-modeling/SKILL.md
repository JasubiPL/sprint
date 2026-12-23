---
name: vehicle-modeling
description: Modelar en Blender un exterior realista, una pieza, un interior o una transformación de Sprint.
---

# Modelado de vehículos

Lee `assets/vehicles/README.md`, `knowledge/vehicles.md` y `knowledge/photoreal-render.md`. Usa el Mustang como ejemplo de proceso, sin reutilizar su silueta.

## Exterior realista

1. Confirma en las fuentes modelo, año, versión y paquete. Registra las medidas y su procedencia en la ficha. Reúne perfil, frente, trasera y tres cuartos de la misma variante.
2. Modela en metros con el generador del vehículo y las rutinas comunes de `tools/blender/shared/`. Documenta ejes y origen del modelo fuente. La convención de juego se aplica al exportar.
3. Sigue los controles de `knowledge/vehicles.md`. Muestra el perfil, los tres cuartos y la lámina ortográfica conforme estén disponibles. Usa renders de la malla actual.
4. Ejecuta `realism-iteration`. Conserva versiones comparables, medidas y defectos pendientes. Reabre el archivo en una sesión limpia y verifica que los materiales y cámaras estén disponibles.
5. Actualiza catálogo, ficha, historial y aprendizajes. Declara por separado el estado del exterior, interior y versión jugable.

## Solo para vehículos transformables

Lee además `knowledge/transformation.md`.

1. **Ficha.** En `assets/vehicles/<marca>/<modelo-año>/brief.md`: carácter, tipo de auto, medidas en metros (largo, ancho, alto, distancia entre ejes, rueda), motor, peso y paleta. Reúne 3–6 **fotos reales** de la categoría para proporción y material.
2. **Tres formas en gris.** Auto, lancha y avión con volúmenes simples, a escala, con una figura de 1.76 m. Enseña 2 o 3 propuestas al usuario. **Espera su elección.**
3. **Mapa de piezas.** Tabla de cada pieza: dónde está en cada forma, cómo se mueve (gira, desliza, se pliega) y alrededor de qué eje. Nada aparece ni desaparece.
4. **Transformación en gris.** Comprueba el movimiento completo y mide choques **antes** de detallar.
5. **Auto en alta**, por partes: carrocería, ruedas y frenos, luces, vidrios, cabina y piloto, bajos, y al final suciedad.
6. **Una fija que pase por foto.** Pasa las puertas de `realism-iteration` y espera el OK.
7. **Lancha y avión en alta**, con el mismo rigor y sus propias fijas (en agua y en vuelo).
8. **Animación** y versión de juego (LOD, horneado, colisión).
9. **Cierre:** `progress.md`, `learnings.md`, commit y aviso al usuario.

## Reglas técnicas para transformación y juego

- Frente hacia **+X**, izquierda **+Y**, arriba **+Z**, origen en el suelo bajo el centro de los ejes. Todo en metros.
- Un objeto por pieza móvil, con el origen en su bisagra. Jerarquía: raíz → chasis → piezas; cada rueda en su dirección y su giro.
- La llanta no gira como objeto si se deforma al apoyar: gira su textura y el rin.
- Dos versiones de cada material: *alta* (nodos, Cycles) y *juego* (texturas horneadas).
- La suciedad usa coordenadas de la pieza en reposo, no del mundo, para que no se deslice.
