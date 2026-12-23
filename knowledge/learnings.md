# Bitácora de descubrimientos

## 2026-12-22 · Codex · Catálogo por vehículo

Resolver la ficha a partir de la ubicación del generador permite abrir Blender desde otras carpetas. Separar las salidas por marca y modelo evita sobrescribir vistas con nombres iguales. Tras el traslado se revisaron perfil y tres cuartos y se reabrieron las nueve colecciones del Mustang.

## 2026-12-22 · Codex · Perfil de carrocería

Fijar primero la batalla y las vías permite comparar el arco del techo y los voladizos sin alterar el tamaño de las ruedas. La cámara ortográfica evita el acortamiento del cofre por perspectiva. Revisar también en tres cuartos para detectar piezas que sobresalen, como las salidas del escape. [Vistas](../assets/vehicles/ford/mustang-dark-horse-sc-2026/iterations.md)

## 2026-12-22 · Claude (chat) · Cuadro de referencia de los dos autos

- **Qué se probó:** dos autos originales en una curva, solo con Blender 5.3.1 y Cycles, sin modelos descargados ni IA de imagen. Código en `tools/blender/example/`.
- **Lo que más sumó:** sol bajo único con cielo físico, teleobjetivo con poca profundidad de campo, fondo real desenfocado, interior detrás de vidrios y rejillas, suciedad por zonas y revisar con zoom.
- **Lo que delataba el CGI y se corrigió:** retrovisores de juguete, contorno brillante en salpicaderas, spoiler separado de la defensa, rejilla dorada por exceso de polvo, público hecho con cilindros y huecos blancos tras los anuncios.
- **Lo que quedó débil:** tacos en la banda de rodadura junto al piso, pilotos que casi no se ven, canto del spoiler demasiado parejo, asfalto muy liso a distancia y humo tenue.
- **Error que costó tiempo:** árboles fuera de cuadro taparon el sol. Si algo sale oscuro, busca qué lo tapa.
- **`sun_rotation` del Sky Texture:** 0 apunta a +Y y crece hacia +X (medido).
- **Tiempo:** 34 min por cuadro (1080p, 128 muestras) en 2 núcleos sin GPU.
- **El humo por planos con transparencia** salió negro cuando superó el límite de rebotes transparentes. El volumen real funcionó mejor.
