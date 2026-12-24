---
name: realism-iteration
description: Ciclo obligatorio de render, crítica y corrección para vehículos, pistas, materiales y escenas. Se itera hasta que un cuadro pase por foto; no se entrega el primer intento. Úsala siempre que generes o cambies algo que se revisa con renders.
---

# Iterar hasta que pase por foto

## Alcance del exterior

Para autos reales usa las fotos y cotas de la versión elegida. Registra cada pasada en la carpeta del vehículo. Mantén fijas las cámaras y añade perfil, planta, frente y trasera ortográficos. Compara las líneas de techo, cintura y cristales y los centros de rueda antes de evaluar acabados. Revisa el vidrio polarizado por su curvatura, sellos y reflejos. Piloto, cabina visible, movimiento y cámara de juego se revisan cuando formen parte del encargo.

## 0. Antes

1. **Referencia fotográfica.** 3–6 fotos reales de la misma situación (hora, lente, material). Los bocetos mandan en el diseño, no en el realismo.
2. **Criterios.** 5–8, concretos y comprobables, en `iterations.md` de la pieza.
3. **Cámaras de control fijas:** frente ¾, atrás ¾, perfil, detalle a 1 m y, si existe, la cámara del jugador.

## 1. Ciclo

1. Renderiza barato (640–1280 px, 10–20 muestras).
2. **Abre la imagen y mírala** junto a la foto. Que el script no falle no significa nada.
3. Escribe los 3–5 defectos que más delatan el CGI, con su zona exacta, y corrige **primero lo más falso**.
4. Repite las mismas cámaras. Si empeoró, revierte.
5. Anota la vuelta en `iterations.md`.

## 2. Puertas obligatorias

La pieza no se aprueba si falla alguna que le aplique:

1. **Formas y movimiento (solo transformables).** Se revisan auto, lancha, avión **y al menos dos momentos intermedios**. Mide choques entre piezas con `BVHTree.overlap` sobre las mallas evaluadas en toda la transformación: ningún par nuevo debe cruzarse. Suspensión al máximo y dirección a tope también cuentan.
2. **Tres escalas, calificadas por separado:**
   - **grande:** proporción, postura y silueta
   - **media:** juntas, biseles, bisagras, bordes de toma de aire
   - **fina:** grano, micro-ondulación de la pintura, polvo, rayones
3. **Desgaste con causa.** Hule tras las ruedas, polvo en faldones, insectos al frente, sal y escurrimientos tras el agua, hollín en el escape. El ruido solo rompe bordes de máscaras.
4. **Luces.** Sol bajo lateral, luz rasante y contraluz. Los vehículos suman **noche con asfalto mojado**.
5. **Zoom al 100 %** en llantas, faros, reflejos, vidrios, piloto y **contacto con el piso o el agua**.
6. **Revisor nuevo.** Al "terminar", un subagente **sin contexto** recibe solo los renders y la foto, con esta orden: *"Lista todo lo que delata que esto es CGI, por gravedad y con la zona exacta"*. Corrige y repite con otro. Máximo 3 rondas.
7. **Llegar al juego.** Hornea de alta a baja y compara Cycles contra el motor con la misma cámara y luz. Se cumple antes de exportar; no bloquea los avances visuales.

## 3. Cuándo parar

- **Terminado:** todos los criterios en 4 o más de 5, confirmados por el revisor nuevo. Render final con 128 muestras o más. Se lo enseñas al usuario con lo que sigue débil.
- **Atascado:** tras 3 vueltas sin mejorar, cambia de técnica y anótalo.
- **Presupuesto:** 10–12 vueltas por sesión.

## 4. Delatores de CGI

- Aristas vivas, juntas pintadas sin profundidad, piezas flotando.
- Brillo uniforme: plástico. Pintura sin nada real que reflejar.
- Manchas grandes de ruido como suciedad. Auto perfectamente limpio.
- Contornos de color parejo en salpicaderas o molduras.
- Huecos negros: faros sin interior, parrilla pintada, cabina vacía.
- Llanta perfectamente redonda en el piso, o que no gira a la velocidad del auto.
- Agua sin estela, espuma ni casco mojado. Avión sin alabeo ni flexión.
- Público de fichas, árboles clonados, barreras idénticas.
- Todo enfocado, cámara imposible, varias luces de estudio de colores.
