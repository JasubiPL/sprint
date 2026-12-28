# Catálogo de vehículos

[![MUST DH 2026](ford/mustang-dark-horse-sc-2026/renders/hero.webp)](ford/mustang-dark-horse-sc-2026/README.md)

[MUST DH 2026](ford/mustang-dark-horse-sc-2026/README.md), basado en el Ford Mustang Dark Horse SC 2026 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Ferri 488 GTB](ferrari/488-gtb-2015/renders/hero.webp)](ferrari/488-gtb-2015/README.md)

[Ferri 488 GTB](ferrari/488-gtb-2015/README.md), basado en el Ferrari 488 GTB de 2015 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Ferri 458 Italia](ferrari/458-italia-2010/renders/hero.webp)](ferrari/458-italia-2010/README.md)

[Ferri 458 Italia](ferrari/458-italia-2010/README.md), basado en el Ferrari 458 Italia de 2010 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Ferri SF90 XX](ferrari/sf90-xx-stradale-2023/renders/hero.webp)](ferrari/sf90-xx-stradale-2023/README.md)

[Ferri SF90 XX](ferrari/sf90-xx-stradale-2023/README.md), basado en el Ferrari SF90 XX Stradale de 2023 · Exterior editable · [Forma aérea de prueba](ferrari/sf90-xx-stradale-2023/concepts/flight/README.md).

[![Claren 720S](mclaren/720s-2017/renders/hero.webp)](mclaren/720s-2017/README.md)

[Claren 720S](mclaren/720s-2017/README.md), basado en el McLaren 720S de 2017 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Claren 750S](mclaren/750s-2023/renders/hero.webp)](mclaren/750s-2023/README.md)

[Claren 750S](mclaren/750s-2023/README.md), basado en el McLaren 750S de 2023 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![VYD Yangwang U9](byd/yangwang-u9-2024/renders/hero.webp)](byd/yangwang-u9-2024/README.md)

[VYD Yangwang U9](byd/yangwang-u9-2024/README.md), basado en el Yangwang U9 de 2024 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![VYD Seal](byd/seal-2022/renders/hero.webp)](byd/seal-2022/README.md)

[VYD Seal](byd/seal-2022/README.md), basado en el BYD Seal de 2022 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Maro ZL1 1LE](chevrolet/camaro-zl1-1le-2018/renders/hero.webp)](chevrolet/camaro-zl1-1le-2018/README.md)

[Maro ZL1 1LE](chevrolet/camaro-zl1-1le-2018/README.md), basado en el Chevrolet Camaro ZL1 1LE de 2018 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Chaleger Demon 170](dodge/challenger-srt-demon-170-2023/renders/hero.webp)](dodge/challenger-srt-demon-170-2023/README.md)

[Chaleger Demon 170](dodge/challenger-srt-demon-170-2023/README.md), basado en el Dodge Challenger SRT Demon 170 de 2023 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

[![Arger Redeye](dodge/charger-srt-hellcat-redeye-2023/renders/hero.webp)](dodge/charger-srt-hellcat-redeye-2023/README.md)

[Arger Redeye](dodge/charger-srt-hellcat-redeye-2023/README.md), basado en el Dodge Charger SRT Hellcat Redeye Widebody Jailbreak de 2023 · Exterior editable · [Jugable en la web](https://sprint.jasubip.com).

## Formas aéreas

- [Ferri 458 Italia](ferrari/458-italia-2010/concepts/flight/README.md)
- [Ferri 488 GTB](ferrari/488-gtb-2015/concepts/flight/README.md)
- [Ferri SF90 XX](ferrari/sf90-xx-stradale-2023/concepts/flight/README.md)
- [MUST DH 2026](ford/mustang-dark-horse-sc-2026/concepts/flight/README.md)
- [Maro ZL1 1LE](chevrolet/camaro-zl1-1le-2018/concepts/flight/README.md)
- [Chaleger Demon 170](dodge/challenger-srt-demon-170-2023/concepts/flight/README.md)
- [Arger Redeye](dodge/charger-srt-hellcat-redeye-2023/concepts/flight/README.md)
- [Claren 720S](mclaren/720s-2017/concepts/flight/README.md)
- [Claren 750S](mclaren/750s-2023/concepts/flight/README.md)
- [VYD Seal](byd/seal-2022/concepts/flight/README.md)
- [VYD Yangwang U9](byd/yangwang-u9-2024/concepts/flight/README.md)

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
