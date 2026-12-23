# Sprint

## Mustang Dark Horse SC 2026 · Track Pack

[![Mustang azul en estudio](docs/mustang/hero.webp)](docs/mustang/README.md)

[Galería y guía de Blender](docs/mustang/README.md) · [Cuatro vistas](docs/mustang/orthographic.webp) · [Código del modelo](tools/blender/mustang/)

El exterior se genera con Blender. Todavía no aparece en el selector del juego.

## Proyecto

Juego de carreras con vehículos que se transforman en **auto, lancha y avión** según el tramo de la pista.

| Inspiración | Qué tomamos | Qué no copiamos |
| --- | --- | --- |
| Forza | Realismo de autos, materiales y luz natural | Modelos, pistas, interfaz |
| Hot Wheels: Extreme Racing | Transformarse al cruzar un portal, pistas imposibles | Marca, vehículos, circuitos |
| Need for Speed | Velocidad, noche, asfalto mojado, persecución | Marca, historia, autos, efectos de firma |

**Todos los vehículos, pistas, nombres y patrocinadores son originales.**

![Cuadro de referencia de calidad](docs/images/corner-still.jpg)

Este cuadro es el **mínimo de calidad visual** del proyecto. Se hizo solo con código (Blender y Cycles).

## Empezar

- Agentes (Claude Code, Codex): leer [`AGENTS.md`](AGENTS.md).
- Prompt para la primera pieza:

```
Lee AGENTS.md. Diseña el primer vehículo siguiendo vehicle-modeling y
realism-iteration. Primero enséñame bocetos de sus tres formas en gris.
Cuando apruebe uno, haz UN cuadro fijo del auto que pase por foto
y espera mi OK antes de seguir con la lancha y el avión.
```
