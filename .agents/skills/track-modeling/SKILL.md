---
name: track-modeling
description: Diseñar y modelar pistas con tramos de tierra, agua y aire, portales de transformación, gradas, vallas, vegetación y ambiente. Úsala para cualquier circuito, tramo o escenario.
---

# Modelado de pistas

Lee antes `knowledge/tracks.md` y `knowledge/photoreal-render.md`.

## Flujo

1. **Trazado en papel.** Línea central, longitud, velocidad esperada, tipo de cada tramo y dónde van los portales. Enséñalo como plano antes de modelar.
2. **Pista gris recorrible.** Anchos, peraltes, saltos y transiciones a escala. Comprueba que cada forma del vehículo cabe y que el portal se ve a tiempo.
3. **Un tramo piloto de 100–200 m** llevado hasta que pase por foto. El resto espera.
4. **Puertas de `realism-iteration`** desde la altura del jugador y desde una cámara de transmisión.
5. **Extender** el método al resto, con variación.
6. **Versión de juego:** sectores, LOD, colisión y horneado.

## Reglas técnicas

- La pista se genera desde **una línea central con distancia `s` y desvío lateral `d`**. Asfalto, líneas, pianos, vallas y marcas usan esas coordenadas.
- Todo lo repetido (gente, árboles, llantas, postes) se instancia y varía en giro, escala, color y alineación.
- Los anuncios son de marcas inventadas.
