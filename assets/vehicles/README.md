# Catálogo de vehículos

[![Mustang Dark Horse SC 2026](ford/mustang-dark-horse-sc-2026/renders/hero.webp)](ford/mustang-dark-horse-sc-2026/README.md)

[Ford Mustang Dark Horse SC 2026 · Track Pack](ford/mustang-dark-horse-sc-2026/README.md) · Exterior editable, pendiente de integración.

## Cómo añadir un auto

Crea `assets/vehicles/<marca>/<modelo-año>/` en minúsculas con guiones. Si hay dos versiones del mismo año, incluye la variante en el nombre. Sigue la [guía de modelado](../../knowledge/vehicles.md) y añade una entrada al catálogo con su mejor render.

| Ruta | Contenido |
| --- | --- |
| vehicle.json | Identidad, versión, etapa, cotas en metros, estimaciones, generador, portada y exportaciones verificadas |
| references/ | Fuentes, ángulo, versión y derechos de uso de archivos incluidos |
| blueprints/ | Planos autorizados, cotas y proyecciones propias identificadas como tales |
| blender/model.py | Generador ejecutable desde la raíz |
| textures/ | Recetas procedurales o inventario de mapas |
| renders/ | Vistas de revisión ligeras y portada |
| exports/high, medium, low | Estado y validación de cada nivel de detalle |
| README.md, iterations.md | Reproducción, galería y registro de correcciones |

Usa [el Mustang](ford/mustang-dark-horse-sc-2026/vehicle.json) como ejemplo de datos. Sustituye todas sus medidas y referencias. Coloca las utilidades independientes del vehículo en [tools/blender/shared](../../tools/blender/shared/). Conserva los binarios pesados bajo `$SPRINT_HEAVY/assets/vehicles/<marca>/<modelo-año>/`. Cada generador debe escribir en su propia carpeta.
