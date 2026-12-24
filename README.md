<div align="center">

# Sprint

**Carreras en 3D con autos realistas, directo en el navegador.**

### [▶ Jugar ahora](https://sprint.jasubip.com)

Gratis, sin descargas ni registro · Computadora y celular

[![Carrera con el Ferri 458 Italia](web/renders/race.webp)](https://sprint.jasubip.com)

[Última versión](https://github.com/JasubiPL/sprint/releases/latest) · [Juego web](web/README.md) · [Catálogo de autos](assets/vehicles/README.md) · [Video de la intro](assets/scenes/race-intro/renders/race-intro-1080p.mp4)

</div>

## Qué trae

- **Carreras de 4 vueltas** contra rivales controlados por la computadora, en tres niveles de dificultad.
- **Cinco autos** con peso, potencia, agarre y sonido propios.
- **Física de dos ejes** con transferencia de peso, derrape y ayudas de frenado, tracción y estabilidad.
- **Teclado, control o pantalla táctil**, con botones y sensibilidad ajustables en celular.
- **Instalable** como aplicación. Después de la primera carga abre sin internet.

| Elige tu auto | Juega en el celular |
| --- | --- |
| ![Menú de selección](web/renders/menu.webp) | ![Controles táctiles](web/renders/touch.webp) |

## Controles

| Acción | Teclado | Control | Táctil |
| --- | --- | --- | --- |
| Girar | Flechas o A y D | Palanca izquierda | Flechas, volante o deslizar |
| Acelerar y frenar | Flechas o W y S | Gatillos | Pedales |
| Derrapar | Espacio | B | Botón Derrape |
| Cámara, volver a pista, pausa | C, R, P | Y, Select, Start | Iconos de arriba |

## Los autos

| | |
| --- | --- |
| [![MUST DH 2026](assets/vehicles/ford/mustang-dark-horse-sc-2026/renders/hero.webp)](assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md) **MUST DH 2026** | [![Ferri 458 Italia](assets/vehicles/ferrari/458-italia-2010/renders/hero.webp)](assets/vehicles/ferrari/458-italia-2010/README.md) **Ferri 458 Italia** |
| [![Ferri 488 GTB](assets/vehicles/ferrari/488-gtb-2015/renders/hero.webp)](assets/vehicles/ferrari/488-gtb-2015/README.md) **Ferri 488 GTB** | [![Claren 720S](assets/vehicles/mclaren/720s-2017/renders/hero.webp)](assets/vehicles/mclaren/720s-2017/README.md) **Claren 720S** |
| [![Claren 750S](assets/vehicles/mclaren/750s-2023/renders/hero.webp)](assets/vehicles/mclaren/750s-2023/README.md) **Claren 750S** | Cada auto se genera por código en Blender a partir de medidas y fotos. Haz clic en uno para ver su galería, sus fuentes y cómo reproducirlo. |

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
python3 -m http.server -d web 8000    # abre http://localhost:8000
```

Los detalles y la publicación en Vercel están en la [guía del juego web](web/README.md).

## Cómo está organizado

| Carpeta | Contenido |
| --- | --- |
| [`web/`](web/README.md) | El juego: física, rivales, sonido, gráficos y controles, con Three.js |
| [`assets/vehicles/`](assets/vehicles/README.md) | Generadores, medidas y renders de cada auto |
| [`assets/scenes/`](assets/scenes/race-intro/README.md) | La intro de carrera |
| `tools/` | Herramientas de Blender, exportación web y revisión |
| [`knowledge/`](knowledge/README.md) | Guías, decisiones, avances y aprendizajes |

## Hacia dónde va

La versión 1.0.0 es la primera jugable, con una pista y autos en tierra. La idea completa es un juego de carreras con vehículos que se transforman en **auto, lancha y avión** según el tramo, sobre pistas imposibles. Se inspira en el realismo de Forza, las transformaciones de Hot Wheels: Extreme Racing y la velocidad de Need for Speed, con autos, pistas e interfaz propios.

El motor de esa versión sigue abierto. Consulta las [decisiones](knowledge/decisions.md) y los [avances](knowledge/progress.md).

## Derechos

**© 2026 JasubiPL. Todos los derechos reservados.** El código es público solo para consulta: no es de código abierto y no se puede copiar, modificar ni distribuir sin permiso por escrito. Los recursos de terceros conservan sus licencias. Consulta [`LICENSE`](LICENSE).

## Aviso

Proyecto independiente, sin relación con los fabricantes ni con los juegos mencionados. Los autos se inspiran en modelos reales, y sus datos de juego no son fichas oficiales.
