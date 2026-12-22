# Transformación: auto, lancha y avión

Es la firma del juego. Si se siente como magia barata, el realismo de lo demás no importa.

## Reglas

1. **Se conserva la materia.** Cada pieza del avión estaba en el auto. Nada aparece, se escala ni atraviesa a otra.
2. **Cada movimiento tiene mecanismo visible:** bisagra, riel, pistón o traba.
3. **Se reconoce el vehículo** en las tres formas por silueta, color, número y firma de luces.
4. **La cabina casi no se mueve.** El piloto sigue en su sitio y da continuidad.
5. **Orden mecánico:** se liberan trabas, se abren paneles, gira lo grande, encajan los seguros. No todo a la vez.
6. **Peso:** las piezas grandes arrancan lento, se pasan un poco y asientan. El chasis reacciona.

## De qué se hace cada forma

| Pieza del auto | En lancha | En avión |
| --- | --- | --- |
| Ruedas | Giran a horizontal y se guardan sobre la línea de agua | Se guardan en los pasos de rueda, con tapa |
| Faldones y piso | Bajan y forman el casco en V | Cierran el vientre |
| Puertas o costados | Flotadores o estabilizadores | Raíz del ala |
| Alerón | Se queda atrás | Cola |
| Difusor | Tobera de chorro | Escape |
| Ala plegada | Oculta bajo el cofre o los costados | Se despliega en 2 o 3 tramos |

Es un punto de partida. Cada vehículo define el suyo en su mapa de piezas.

## Que parezca posible

- **Lancha:** casco cerrado y centro de peso atrás. No hay huecos abiertos bajo la línea de agua.
- **Avión:** ala con perfil, cola y controles que se mueven. El centro de sustentación queda cerca del de peso. Puede ser fantasía, pero no una tabla pegada.

## Tiempo

Metas iniciales, por ajustar jugando:

- Portal: **0.6–1.0 s**, sin quitar el control al jugador.
- Cámara de presentación: 2–4 s, para lucir el mecanismo.

## Comprobación

1. Reproduce la transformación en gris y en 24 pasos o más mide `BVHTree.overlap` entre todas las piezas.
2. Ningún par nuevo se cruza. Los contactos de bisagra se anotan como excepción.
3. Renderiza las tres formas y al menos dos momentos intermedios.
4. Prueba también **avión a auto**, con ruedas que tocan el piso ya girando.
