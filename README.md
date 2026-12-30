<div align="center">

# Sprint

**Carreras en 3D con autos realistas, para Android.**

### [Descargar para Android](https://sprint.jasubip.com)

Gratis · Android 9 o superior

[![Carrera con el Ferri 458 Italia](web/renders/race.webp)](https://sprint.jasubip.com)

[Última versión](https://github.com/JasubiPL/sprint/releases/latest) · [App para Android](tools/unity/README.md) · [Catálogo de autos](assets/vehicles/README.md) · [Video de la intro](assets/scenes/race-intro/renders/race-intro-1080p.mp4)

</div>

## Qué trae

- **Carreras de 4 vueltas** contra rivales controlados por la computadora, en tres niveles de dificultad.
- **[Seis pistas](#las-pistas):** dos de asfalto y cuatro que alternan auto y avión. Al ganar una se avanza a la siguiente, y todas se corren contra rivales.
- **Autos que vuelan:** al cruzar un portal, cada auto se transforma en su propia nave, sin cortes y sin perder el control.
- **Once autos**, dos de ellos eléctricos, con potencia, peso, velocidad máxima y 0 a 100 km/h [reales](web/README.md#cifras-reales).
- **Sonido propio** para cada tipo de motor y de nave.
- **Física de dos ejes** con transferencia de peso, derrape y ayudas de frenado, tracción, estabilidad y giro.
- **Pantalla táctil o control** de PlayStation o Xbox.
- **Con amigos o sin conexión.** Salas en línea de hasta 4 jugadores con usuario y contraseña. Contra la computadora no hace falta internet ni cuenta.

## Temporadas

Desde la versión 1.2.0, el juego recibe **contenido nuevo sin instalar otro APK**: autos, pistas, pinturas, vinilos, música, colores del menú y pantalla de carga. Con WiFi se descarga solo y con datos móviles pregunta antes. Si no hay internet, se juega con lo que ya tienes.

[Cómo se crea y se publica una temporada](tools/unity/README.md#temporadas)

## Las pistas

| | |
| --- | --- |
| ![Circuito](web/garage/track-circuito.webp) **1. Circuito** · 989 m, 4 vueltas, con las gradas llenas al atardecer | ![Sierra Alta](web/garage/track-sierra.webp) **2. Sierra Alta** · 1,977 m, 4 vueltas, carretera de montaña con 51 m de desnivel |
| ![Piloto de avión](web/garage/track-piloto.webp) **3. Piloto de avión** · 3,005 m, 4 vueltas, un vuelo sobre un lago | ![Ciudad Neón](web/garage/track-neon.webp) **4. Ciudad Neón** · 5,055 m, 4 vueltas, dos vuelos entre rascacielos de noche y con lluvia |
| ![Glaciar Boreal](web/garage/track-glaciar.webp) **5. Glaciar Boreal** · 5,315 m, 4 vueltas, dos vuelos bajo la aurora y asfalto resbaloso con escarcha | ![Cañón Rojo](web/garage/track-desierto.webp) **6. Cañón Rojo** · 6,012 m, 4 vueltas, tres vuelos entre arcos de roca, dunas y ruinas |

| Elige tu auto en el taller | Juega en el celular |
| --- | --- |
| ![Taller con los autos](web/renders/menu.webp) | ![Controles táctiles](web/renders/touch.webp) |

## Controles

En pantalla: flechas para girar, gas, freno y derrape. En el aire la nave acelera sola y los botones cambian a subir, bajar y freno.

## Los autos

| | |
| --- | --- |
| [![MUST DH 2026](assets/vehicles/ford/mustang-dark-horse-sc-2026/renders/hero.webp)](assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md) **MUST DH 2026** | [![Ferri 458 Italia](assets/vehicles/ferrari/458-italia-2010/renders/hero.webp)](assets/vehicles/ferrari/458-italia-2010/README.md) **Ferri 458 Italia** |
| [![Ferri 488 GTB](assets/vehicles/ferrari/488-gtb-2015/renders/hero.webp)](assets/vehicles/ferrari/488-gtb-2015/README.md) **Ferri 488 GTB** | [![Claren 720S](assets/vehicles/mclaren/720s-2017/renders/hero.webp)](assets/vehicles/mclaren/720s-2017/README.md) **Claren 720S** |
| [![Claren 750S](assets/vehicles/mclaren/750s-2023/renders/hero.webp)](assets/vehicles/mclaren/750s-2023/README.md) **Claren 750S** | [![VYD Yangwang U9](assets/vehicles/byd/yangwang-u9-2024/renders/hero.webp)](assets/vehicles/byd/yangwang-u9-2024/README.md) **VYD Yangwang U9** |
| [![VYD Seal](assets/vehicles/byd/seal-2022/renders/hero.webp)](assets/vehicles/byd/seal-2022/README.md) **VYD Seal** | [![Ferri SF90 XX](assets/vehicles/ferrari/sf90-xx-stradale-2023/renders/hero.webp)](assets/vehicles/ferrari/sf90-xx-stradale-2023/README.md) **Ferri SF90 XX** |
| [![Maro ZL1 1LE](assets/vehicles/chevrolet/camaro-zl1-1le-2018/renders/hero.webp)](assets/vehicles/chevrolet/camaro-zl1-1le-2018/README.md) **Maro ZL1 1LE** | [![Chaleger Demon 170](assets/vehicles/dodge/challenger-srt-demon-170-2023/renders/hero.webp)](assets/vehicles/dodge/challenger-srt-demon-170-2023/README.md) **Chaleger Demon 170** |
| [![Arger Redeye](assets/vehicles/dodge/charger-srt-hellcat-redeye-2023/renders/hero.webp)](assets/vehicles/dodge/charger-srt-hellcat-redeye-2023/README.md) **Arger Redeye** | Cada auto se genera por código en Blender a partir de medidas y fotos. Haz clic en uno para ver su galería, sus fuentes y cómo reproducirlo. |

## La intro

[![Salida de la carrera](assets/scenes/race-intro/renders/final-start.webp)](assets/scenes/race-intro/renders/race-intro-1080p.mp4)

Treinta segundos, cinco autos y diez tomas. [Ver el video](assets/scenes/race-intro/renders/race-intro-1080p.mp4) · [Cómo se hizo](assets/scenes/race-intro/README.md)

## Ejecutarlo en tu computadora

Los modelos no están en el repositorio: se generan con scripts. Necesitas Python 3.13, Node 22 y Blender 5.3.

```bash
git clone https://github.com/JasubiPL/sprint.git
cd sprint
pip install -r requirements.txt
python3 tools/web/build.py            # unos 5 min la primera vez
python3 -m http.server -d web 8000
```

Esto abre la versión web en `http://localhost:8000/jugar.html`. Ya no se publica, pero es la base de la app. Para compilar el APK sigue la [guía de Unity](tools/unity/README.md).

## Cómo está organizado

| Carpeta | Contenido |
| --- | --- |
| [`unity/`](tools/unity/README.md) | La app para Android |
| [`web/`](web/README.md) | La portada del sitio y la versión web de la que sale la app: física, pistas y sonido |
| [`assets/vehicles/`](assets/vehicles/README.md) | Generadores, medidas y renders de cada auto |
| [`assets/scenes/`](assets/scenes/race-intro/README.md) | La intro de carrera |
| `tools/` | Herramientas de Blender, exportación web y revisión |
| [`knowledge/`](knowledge/README.md) | Guías, decisiones, avances y aprendizajes |

## Hacia dónde va

El juego empezó en la web y hoy es una app hecha con Unity, con auto y avión. La idea completa es un juego de carreras con vehículos que se transforman en **auto, lancha y avión** según el tramo, sobre pistas imposibles. Se inspira en el realismo de Forza, las transformaciones de Hot Wheels: Extreme Racing y la velocidad de Need for Speed, con autos, pistas e interfaz propios.

Consulta las [decisiones](knowledge/decisions.md) y los [avances](knowledge/progress.md).

## Derechos

**© 2026 JasubiPL. Todos los derechos reservados.** El código es público solo para consulta: no es de código abierto y no se puede copiar, modificar ni distribuir sin permiso por escrito. Los recursos de terceros conservan sus licencias. Consulta [`LICENSE`](LICENSE).

## Aviso

Proyecto independiente, sin relación con los fabricantes ni con los juegos mencionados. Los autos se inspiran en modelos reales. Sus cifras vienen de [fuentes públicas](web/README.md#cifras-reales) y no son fichas oficiales.
