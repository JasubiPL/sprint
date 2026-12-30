# Contenido descargable en la app

**Estado: pendiente, sin código.** Pedido por el usuario el 2026-12-29 para la versión que sigue a la 1.1.0.

## Qué se quiere

Que la app baje de un servidor los datos de la última temporada y cambie sin instalar otro APK, como Free Fire: autos, pistas, menús, colores, texturas, música y personalización nuevos.

Hace falta **un último APK** que sepa buscar y cargar esos datos. Los instalados hasta la 1.1.0 no pueden: solo saben avisar que hay una versión nueva.

## Cómo funcionaría

1. Al abrir, la app lee un manifiesto en `sprint.jasubip.com`, igual que hoy lee `version.json`.
2. Si `minApp` es mayor que su versión, muestra el aviso de APK nuevo que ya existe.
3. Compara la lista de archivos con los que tiene y baja solo lo que falta, con barra de progreso.
4. Comprueba el `sha256` de cada archivo. La temporada nueva se activa completa o no se activa.
5. Sin internet, o si algo falla, usa la última temporada completa o lo que viene en el APK.

```json
{
  "season": 1,
  "content": "1.2.0",
  "minApp": "1.2.0",
  "theme": { "accent": "#f5b216", "menuMusic": "music-s1" },
  "files": [
    { "key": "Cars/nuevo-medium", "url": "https://…", "sha256": "…", "size": 0 }
  ]
}
```

## Con qué se hace

**Sin Addressables ni AssetBundles.** Esos paquetes sirven para prefabs y materiales de Unity, y Sprint no los usa: autos y pistas son archivos `.bytes` propios (`SPR1`) y el catálogo es JSON. `new Pack(byte[])` ya acepta datos de cualquier origen. Así tampoco hay que rehacer los paquetes al cambiar de versión de Unity.

La pieza central es una clase `Content` que busca primero en lo descargado (`Application.persistentDataPath`) y luego en `Resources`. Reemplaza las llamadas directas a `Resources.Load` en `Pack`, `Sound`, `World`, `Garage`, `Menu`, `MenuFriends` y `Catalog`.

## Qué falta en el código para que cada cosa sea un dato

| Contenido | Hoy | Cambio en el APK |
| --- | --- | --- |
| Autos | Modelo y cifras ya son datos | Pasar a datos el segundo color (`Catalog.Variant`) y el sonido de la nave (`Ships` en `Sound.cs`) |
| Fotos del taller | En `Resources/Garage` | Leerlas de lo descargado |
| Colores | Lista fija en `Catalog.Colors` | Moverla al catálogo |
| Personalización y texturas del auto | El auto se pinta con un color y colores por vértice. No tiene UV ni textura | Diseñar UV o una proyección para vinilos, y nuevos campos en `Car.shader` y en el exportador |
| Pistas con vuelo | El trazo ya sale de `courses.json` | Pasar a datos el texto de `Catalog.Texts` |
| Pistas de tierra | `Track.cs` solo lee `points` si `flight` es verdadero. Circuito y Sierra Alta van en el código | Leer también el trazo de las pistas de tierra |
| Suelo y agua | `World.cs` elige el material por el `id` de la pista (`K_GROUND_NEON`…) | Agregar `theme` al archivo para reutilizar un suelo existente, y un suelo general por parámetros |
| Menús | Colores fijos en `Ui.cs` y acomodo en `Menu.cs` | Tema por datos: colores, fondo, logo, intro y música |
| Música y sonidos | `Resources/Audio` | Cargar OGG desde archivo. Pide el módulo `com.unity.modules.unitywebrequestaudio`, que no está en `manifest.json` |
| Texturas | Unity las comprime a ASTC al compilar | Bajarlas ya en ASTC. Un JPG o PNG se abre sin comprimir y ocupa mucha más memoria |

**Seguirá pidiendo otro APK:** código C# nuevo, shaders nuevos, otra forma de vehículo, otro modo de juego, un acomodo de menú distinto, otra versión de Unity o permisos nuevos.

## Salas con amigos

- Todos deben tener el mismo contenido. Hoy, si falta la pista, `StartOnline` abre otra sin avisar, y si falta el auto pone el Ferri 458. La sala debe comparar `content` y pedir la descarga antes de entrar.
- La base solo acepta las seis pistas actuales (`rooms_track_check` y la función `sala`). Cada pista nueva pide una migración; conviene cambiar la regla por un formato de identificador, como ya se hizo con los autos.
- Cambiar las cifras de un auto cambia la carrera. Un ajuste de balance también debe subir `content`.

## Orden propuesto

1. `Content` con respaldo en `Resources`, sin red. El juego debe verse y correr igual.
2. Manifiesto, descarga, `sha256` y activación, con pruebas de corte a la mitad y sin internet.
3. **Prueba de aceptación:** instalar el APK, publicar después un auto y verlo aparecer sin reinstalar.
4. Colores, tema de menús y música.
5. Pistas, primero una con vuelo y luego de tierra.
6. Versión de contenido en salas y migración.
7. Vinilos y texturas del auto, como fase aparte: es lo único que cambia modelos y shader.
8. Herramienta `tools/unity/publish-content.mjs` que genera el manifiesto y sube los archivos.

## Por decidir con el usuario

1. **Dónde se guardan los archivos.** Propuesta: GitHub Releases, donde ya está el APK, con el manifiesto en el sitio. La otra opción es Supabase Storage, cuidando su límite de transferencia.
2. Si la descarga es obligatoria al abrir o se puede jugar mientras baja.
3. Si avisa antes de bajar con datos móviles.
4. Cuántos autos y pistas quedan dentro del APK, que hoy pesa 136 MB.

## Reglas

- La dirección del manifiesto queda fija en el APK: debe ser una que no cambie.
- Los archivos publicados son públicos. No llevan llaves ni datos personales.
- La versión nueva se firma con la misma llave de siempre, o Android no la instala encima.
