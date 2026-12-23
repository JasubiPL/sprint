# Vehículos creíbles

## Exterior realista por modelo

Usa el [Mustang SC](../assets/vehicles/ford/mustang-dark-horse-sc-2026/README.md) como ejemplo de revisión y el [catálogo](../assets/vehicles/README.md) para las rutas. El objetivo es reconocer el auto por su silueta incluso sin pintura, emblemas ni iluminación de estudio.

1. **Identifica la versión.** Busca la ficha del fabricante y fotos del mismo año y paquete. Compara alerón, fascia y rines para descartar variantes. Guarda enlaces y observaciones. Si falta un plano fiable, indica qué inferiste. Una proyección del modelo sirve para inspección, nunca como prueba independiente de exactitud.
2. **Fija la escala.** Registra largo, ancho sin espejos, alto, batalla, vías y diámetro exterior de neumáticos. Separa estimaciones de cotas publicadas. Fija suelo, centros de rueda y voladizos antes de dibujar el techo. Para una foto lateral con poca perspectiva, divide la batalla en metros entre la distancia en píxeles de los centros de rueda. Usa ese factor para estimar las demás distancias en el mismo plano.
3. **Comprueba el perfil en gris.** Alinea los ejes de foto y render con escala uniforme. Compara punta del cofre, base del parabrisas, punto alto del techo, caída del medallón, cajuela, cintura y huecos de rueda. Anota las diferencias en centímetros. Si los ejes coinciden pero el techo falla, corrige la sección de cabina. Evita estirar el modelo entero. Con perspectiva marcada, iguala la cámara de la foto primero.
4. **Construye el volumen.** Traza secciones transversales en defensas, pasos de rueda, postes y hombros. Interpola curvas suaves y conserva los pliegues reales. En planta comprueba cómo se estrechan los extremos y cuánto se mete el techo respecto a las salpicaderas. Revisa simetría de frente y atrás, luego pasa una luz alargada sobre los paneles para localizar ondulaciones.
5. **Añade profundidad.** Separa pintura, sellos y cristales curvos polarizados. Modela biseles, juntas, lentes, proyectores, panal con fondo, discos, cálipers, dibujo del neumático y tubos de escape. Verifica apoyo en el suelo, posición de las ruedas dentro de los arcos y ausencia de intersecciones. Ajusta rugosidad y reflejos por material. Conserva el interior para su propia etapa.
6. **Compara y corrige.** Renderiza perfil, planta, frente, atrás y ambos tres cuartos. Alterna luz neutra y rasante. En cada vuelta registra referencia, cámara, defecto, corrección y resultado en `iterations.md`. Prioriza proporciones, después superficies y al final materiales. Repite las mismas cámaras y publica vistas ligeras durante el avance. Distingue las pruebas de un render aprobado.

## Recursos técnicos

El código de `tools/blender/example/` implementa lo marcado con ✔.

## Proporción

- Define primero ejes, diámetro de rueda y postura. Un auto se lee mal por la postura antes que por el detalle.
- En diseños originales usa fotos de la categoría. En réplicas usa la versión exacta.
- En vehículos transformables, la costura entre piezas móviles **es parte del estilo**, no algo que esconder.

## Carrocería

- ✔ Superficie por secciones a lo largo del auto, con curvas suaves y aristas marcadas donde el diseño lo pide.
- ✔ Juntas de 3–5 mm con sombra, y labio con volumen en los pasos de rueda.
- ✔ Pintura: base, capa transparente, micro-ondulación fina y ondulación lenta de la lámina.
- ✔ Parrilla y tomas de aire como **huecos con fondo y malla 3D**. Nunca pintadas.

## Luces y vidrios

- ✔ Faro: hueco, reflector cromado, lente, punto caliente y mica transparente.
- ✔ Parabrisas con espesor, banda negra y limpiador.

## Ruedas

- ✔ Rin con profundidad, tuercas, disco perforado, mordaza y válvula.
- ✔ Llanta que se aplana al apoyar y se abomba en el costado. Rin y textura giran; la deformación no.
- Banda de rodadura: surcos y hule, sin tacos de ruido.

## Cabina

- ✔ Tablero, volante, asientos, jaula y piloto con casco, visera, brazos y cinturones.
- El piloto **debe distinguirse** desde la cámara principal: casco de color claro y luz suficiente dentro.

## Dinámica

- Se inclina hacia afuera en la curva, clava la nariz al frenar y se sienta al acelerar.
- Vibra por baches en alta frecuencia y poca amplitud. Giro de rueda = velocidad ÷ radio, salvo que patine.
