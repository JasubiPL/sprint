# Sprint

[Catálogo de vehículos](assets/vehicles/README.md) · [Método de modelado](knowledge/vehicles.md)

## Mustang Dark Horse SC 2026 · Track Pack

[![Mustang Dark Horse SC 2026 en pista](assets/vehicles/ford/mustang-dark-horse-sc-2026/renders/circuit.jpg)](assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md)

[Galería y guía de Blender](assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md) · [Cuatro vistas](assets/vehicles/ford/mustang-dark-horse-sc-2026/renders/orthographic.webp) · [Código del modelo](assets/vehicles/ford/mustang-dark-horse-sc-2026/blender/)

El exterior se genera con Blender. Todavía no aparece en el selector del juego.

## Proyecto

Juego de carreras con vehículos que se transforman en **auto, lancha y avión** según el tramo de la pista.

| Inspiración | Qué tomamos | Qué no copiamos |
| --- | --- | --- |
| Forza | Realismo de autos, materiales y luz natural | Modelos, pistas, interfaz |
| Hot Wheels: Extreme Racing | Transformarse al cruzar un portal, pistas imposibles | Marca, vehículos, circuitos |
| Need for Speed | Velocidad, noche, asfalto mojado, persecución | Marca, historia, autos, efectos de firma |

Los estudios de autos reales se documentan por versión. Su integración en el juego se evalúa por separado.

![Cuadro de referencia de calidad](docs/images/corner-still.jpg)

Este cuadro es el **mínimo de calidad visual** del proyecto. Se hizo solo con código (Blender y Cycles).

## Empezar

- Agentes (Claude Code, Codex): leer [`AGENTS.md`](AGENTS.md).
- Para un auto real, identifica año y versión, consulta medidas y fotos y presenta primero el perfil. Sigue el método del Mustang con las proporciones del nuevo auto.
