# Receta para que un render pase por foto

## Orden

1. Una fija, una pieza, un encuadre.
2. Pruebas baratas para encuadre y luz (640–1280 px, 10–20 muestras).
3. Zoom a resolución final solo en la zona importante (`render.use_border`, unas 40 muestras).
4. Corrige lo más falso y repite.
5. Final: 128 muestras o más con denoise. Rebotes: difuso 4, brillo 4, transmisión 8.

## Luz de día

- **Un solo sol y su cielo:** `ShaderNodeTexSky` (`MULTIPLE_SCATTERING`), elevación de 12–25°, fuerza del mundo cercana a 0.10 con AgX.
- Sol a **45–60° de la cámara**: un lado claro y otro en sombra.

## Noche y asfalto mojado

- La luz sale de fuentes que existen: postes, letreros, faros, ventanas. Nada de luz ambiental azul sin origen.
- Asfalto mojado: el agua llena los huecos del grano, así que baja la rugosidad por zonas y aplana el relieve en los charcos. Los charcos siguen los baches y la orilla, no un ruido parejo.
- Rocío tras las ruedas, gotas en la carrocería y reflejos alargados. Neblina leve para que se vean los haces.

## Agua

- Dos escalas de ola, más estela en V, espuma en la proa y turbulencia atrás. La espuma nace donde el casco golpea y se deshace con el tiempo.
- El casco se moja: línea de agua más oscura y brillante, y escurrimientos al salir.
- La lancha rápida levanta la proa y toca poca agua. Sin salpicadura, parece pegada.

## Aire

- Perspectiva aérea: lo lejano pierde contraste y se va al color del cielo.
- El avión se inclina para girar y vibra un poco. Fondo con desenfoque de movimiento y sombra coherente sobre el terreno.

## Cámara

- **Transmisión:** 200–400 mm, a ras de pista, paneo que llega un poco tarde. **Persecución:** 24–35 mm, cerca y baja.
- Apertura creíble y foco en el faro o el piloto.
- Obturador de 0.1–0.2 para deporte y 0.5 para cine. Las ruedas deben verse girar.
- `AgX - Medium High Contrast`, sin quemar la pintura.
- **Acabado** con `tools/review/camera_finish.py`: grano, viñeta, aberración y resplandor casi invisibles. Nunca en renders de control ni para esconder defectos.

## Materiales por capas

Base, relieve en dos escalas, uso, suciedad por zonas y polvo suelto. Cada capa cambia **color y rugosidad**.

- El polvo se queda entre 3 y 20 %. Si se nota a primera vista, sobra.
- Todo hueco tiene fondo modelado.
- Vidrio con espesor real, refracción y algo de suciedad. Deja pasar los rayos de sombra, o la cabina sale negra.
