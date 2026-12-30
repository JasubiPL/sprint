# Bitácora de descubrimientos

## 2026-12-30 · Claude Code · Contenido descargable

- **`Application.persistentDataPath` solo se puede pedir desde el hilo principal.** Pedirlo dentro de `Task.Run` hacía fallar todas las descargas, y las pruebas unitarias no lo veían: lo encontró la captura que baja una temporada de verdad.
- **`GZipStream` de Unity lanza `IOException` con un archivo cortado**, no `InvalidDataException`. Hay que atrapar las dos.
- **Vinilos en la foto del taller:** dibujar solo el color del vinilo con la cámara de Blender (33 mm, sensor de 36) y mezclar después las fotos negra y blanca conserva luz y reflejos. El origen es la punta del auto, medida en el propio modelo.
- **Texturas compartidas entre pistas:** los números de las postas se llamaban por orden de aparición y la última pista exportada pisaba a las demás; en Piloto de avión la posta 9 decía 1. Ahora llevan el número que muestran. Las reglas del exportador van por tema, no por nombre de pista.
- **Prueba de sala que a veces fallaba:** el segundo jugador podía quedar de anfitrión y ser reemplazado por su propia cuenta. La prueba ahora saca a un anfitrión que sigue conectado.

## 2026-12-29 · Claude Code · Salas con amigos en la app

- **WebRTC en Unity, descartado:** el paquete `com.unity.webrtc` ya no tiene soporte, su última versión es la 3.0.1 y hay reportes abiertos de cierres en Android con Vulkan. Para mandar 30 posiciones por segundo basta UDP con STUN, sin paquetes nuevos.
- **Probar sin la base real:** `tools/web/rooms.mjs` corre las migraciones del repo en un Postgres temporal y atiende cuentas, la función `sala` y Realtime. También corta la conexión, vence sesiones y adelanta el reloj, que con la base real no se puede hacer a gusto.
- **`PlayerPrefs` en un campo de `MonoBehaviour`:** falla al construir el objeto y el campo queda vacío. Las pruebas no lo vieron porque crean la cuenta aparte; salió al recorrer la app con capturas. Se crea en `Awake`.
- **`trap EXIT` en zsh:** dentro de una función se dispara al salir de ella, no al terminar el script. Apagaba el servidor de pruebas recién iniciado.
- **HTTP sin cifrar:** Unity lo bloquea en juego. `insecureHttpOption: 1` lo permite solo en el editor y en versiones de desarrollo.
- **Capturas colgadas:** un error corta la corrutina y Unity se queda abierto. `ShotRunner` ahora sale con aviso si hay un error o se pasa del tiempo.
- **Teclado de Android en horizontal:** tapa dos tercios de la pantalla y Unity ya no dibuja su propio campo encima. La hoja sube hasta el campo enfocado. Además, al tocar otro campo Unity cierra el teclado anterior y suelta el campo nuevo: hay que volver a enfocarlo unos 120 ms después. En las capturas del editor no se nota.
- **Emulador:** su Vulkan se cierra con las versiones de desarrollo. Con `--es unity -force-gles` abre bien.
- **Error de posición:** depende del vuelo y de la red simulada; el máximo de Piloto de avión varía de 2.0 a 2.9 m entre corridas de la web. Conviene vigilar el percentil 95 y dejar holgura en el máximo.

## 2026-12-29 · Claude Code · Sonido de las naves

- **Dos capas bastan:** un silbido (turbina, aspas o bobinas) y un chorro de ruido, cada uno con su tono y volumen. La diferencia entre naves sale de las bandas, no de más capas.
- **Bucles sin corte:** todos los tonos y temblores dan vueltas completas en 3 s y el ruido se filtra dos veces con la misma semilla.
- **El filtro del motor:** `AudioLowPassFilter` afecta a todo su objeto. La nave va en un objeto aparte.
- **Revisar sin oírlo:** `fly:pista:auto` graba el despegue. El espectrograma muestra si el motor del auto se apaga y la fuerza media evita que la nave quede más baja o sature. No sustituye oírlo en un celular.

## 2026-12-29 · Claude Code · Velocidad perdida en el muro

- **Qué se probó:** quitar velocidad por cada golpe y, aparte, frenar mientras dura el roce. Con el primer ajuste un toque de 5° quitaba 18 %; casi todo venía del roce, no del golpe.
- **Lo que funcionó:** medir golpes por ángulo con `node tools/web/speed-loss.mjs` antes y después, y calibrar con esos números.
- **Probar la trampa, no solo el golpe:** en un celular real, ir a fondo sin girar y rebotando en los muros quedaba en primer lugar. En la 1.0.0 ganaba siempre. Subir el roce de 7 a 12 m/s² lo cerró en los once autos y casi no cambió el golpe suelto.
- **Las carreras de referencia no bastaban:** el piloto automático casi no toca el muro ni se sale volando. `slips.json` lleva esos errores a propósito y comprueba que Unity y la web pierdan lo mismo.
- **Topes escondidos al alargar carreras:** `net-test.mjs` cortaba a los 200 s, y las salas daban 75 s a quien llega después del primero.

## 2026-12-28 · Claude Code · Juego para Android con Unity

- **Misma física:** se portó a C# sin depender de Unity y se compara con carreras exportadas de la web. Así cada diferencia se ve en números y no manejando.
- **Luz ambiental:** los coeficientes exportados ya venían divididos entre pi y el shader los dividía otra vez. Se notaba en el asfalto café y las sombras muy negras.
- **Cielo oscuro:** la imagen guarda su propia curva, así que en Unity va sin conversión sRGB.
- **Objetos repetidos:** en el editor se veían y en el APK faltaban público y árboles. Unity quita esas variantes si ningún material guardado las usa. Se arregla con `m_InstancingStripping: 2`.
- **Capturas sin ventana:** la interfaz va en su propia imagen y se combina al guardar. Sobre la misma imagen de la cámara se encimaba y los botones salían opacos.
- **Instalar Unity:** no abrir el editor mientras el instalador sigue trabajando, aunque la app ya aparezca en la carpeta. El primer intento falló al extraer; el segundo, sin tocarlo, terminó bien.
- **Botones que no salen en un celular real:** la app los ocultaba si `Gamepad.current` existía. Android registra como control algunos lectores de huellas, así que un celular sin control parecía tenerlo. Ahora solo se ocultan cuando llega una pulsación de control. Se reproduce en el emulador con `adb shell uinput` y un dispositivo con `BTN_GAMEPAD`.
- **Sonido sin oírlo:** `SPRINT_SHOTS="sound;sound:0"` graba lo que sale del juego. Sin música se vio que el acelerón de gasolina saturaba y los botones quedaban tapados.
- **Ruta local dentro del APK:** los pases de render de Unity guardan la ruta completa del archivo donde se declaran, con el nombre de usuario de la computadora. Se evita con `#line 1 "/sprint/PostFeature.cs"` al inicio; con un nombre relativo el compilador le vuelve a poner la carpeta. Se revisa buscando la ruta en el APK descomprimido.
- **Letra:** Saira Condensed, de Omnibus-Type, con licencia OFL 1.1, tomada de Google Fonts. La licencia está junto a los archivos en `unity/Assets/Resources/Fonts/`.

## 2026-12-28 · Claude Code · Portada del sitio

- **Misma toma, dos formas:** auto y nave se renderizan con cámara, suelo y luz iguales, y la página descubre una sobre la otra. La pintura debe ser la misma en los dos modelos; con la de origen el auto salía rosado al sol.
- **Suelo:** el asfalto solo parecía agua. Los pianos y la marca de parrilla le dan escala.
- **Fuentes del render:** cielo [Zwartkops Curve Sunset](https://polyhaven.com/a/zwartkops_curve_sunset) y textura [Asphalt Track](https://polyhaven.com/a/asphalt_track), de Poly Haven, CC0. Se evitó el cielo de la recta porque muestra marcas reales.
- **Descarga:** el APK pesa más de 100 MB y va en las versiones de GitHub; `/sprint.apk` redirige ahí.

## 2026-12-28 · Claude Code · Pistas con vuelo por ambiente

- **Varios vuelos por vuelta:** separar los datos (`courses.js`) del código permitió pasar de una a cuatro pistas sin tocar la física. La simulación avisó de lo que no se veía en el plano: pendientes de más de 26° y postas que ni el piloto automático alcanzaba.
- **Asfalto mojado:** oscurecerlo y poner reflejos de color alargados en la dirección de la calle se ve mojado; bajar solo la rugosidad se ve sucio. Los charcos reflejan las luces del entorno, así que una luz cálida los volvía café.
- **Guías sobre fondos claros:** la luz aditiva se lava en nieve y arena. Ahí van en color sólido: violeta en el hielo y azul en el desierto.
- **Grietas del hielo:** deformar la retícula con la textura de ruido a resolución completa daba motas negras. Con su versión reducida (`level(4)`) salen líneas continuas.
- **Ventanas:** una retícula igual en todos los edificios delata el truco. Cambiar el ancho por edificio, bajar persianas y agregar locales en planta baja lo corrige.
- **Rendimiento:** ciudad, hielo y desierto se arman con objetos repetidos y texturas ya existentes. Miden 5.1 a 5.5 ms por cuadro en la Mac de prueba, contra 8.8 de Sierra Alta.

## 2026-12-28 · Claude Code · Piloto de avión en salas

- **Estado en vuelo:** basta agregar altura, velocidad vertical, cabeceo y alabeo al envío. La transformación no viaja: cada equipo la avanza con la duración de siempre. `net-test.mjs` mide también esta pista.
- **`case` dentro de un `if` en plpgsql:** va entre paréntesis. Sin ellos, el `then` del `case` cierra la condición y la función no compila.
- **Después de la meta:** el auto sigue en automático y vuelve a despegar. Los avisos de portales y postas solo valen mientras se corre, y la cámara de resultados sigue la altura.

## 2026-12-28 · Claude · Once naves en Piloto de avión

- **Datos en el modelo:** toberas, rotores y puntas de ala se guardan en la raíz de cada nave al generarla. El juego los lee del GLB y no hay posiciones escritas a mano por auto.
- **Papel del material:** `export_raw.py` marca cada material como pintura, cristal, luz o acabado. Deducirlo del nombre en el juego confundía el panel claro de la cabina con cristal.
- **Archivo truncado:** con el `bpy` de pip, el proceso puede terminar sin vaciar lo escrito. Al 458 le faltaban 3 KB y `orient.py` fallaba. `export_raw.py` ahora cierra el archivo.
- **Manchas oscuras en las alas:** las juntas de panel tapaban los rayos de oclusión. La pintura de las naves usa la misma separación de 2 cm que la de los autos.
- **Peso:** once naves suman 2.0 MB en calidad Móvil y 3.5 MB en las demás. Pesan mucho menos que los autos, así que llevan más detalle por nivel.
- **Envergadura:** con alas de hasta 8.3 m, el espacio entre naves es un óvalo según su ancho y se abre a 6 m/s. Antes se separaban de golpe al despegar.
- **Probar sin pantalla:** `self.__sprint = {manual: true}` permite avanzar la carrera cuadro por cuadro con `frame(ms)` y capturar el lienzo.

## 2026-12-28 · Claude · Naves ajustadas a su lámina

- **Comparar en el mismo lugar:** `tools/blender/shared/blueprint.py` guarda la escala de cada lámina. La vista `sheet` rinde el modelo en los mismos píxeles, así que la imagen encimada muestra en rojo lo que falta y en azul lo que sobra. A ojo, una nave 47 % más ancha que su lámina había pasado la revisión.
- **Paneles con nombre:** para cuerpos facetados, escribir cada vértice leído de la lámina y cada cara con su material (`aircraft_panels.py`). Queda más parecido que un cuerpo por secciones, porque las aristas y los colores caen donde están dibujados.
- **Alas con hueco:** `Slab` rellena el contorno de la planta y toma la altura de una función. Para que el hueco se vea de frente, el ala va inclinada: borde delantero bajo y trasero alto.
- **Láminas que se contradicen:** el Seal y el U9 están dibujados desde arriba de frente y por detrás, y varios perfiles están en ángulo. Manda la planta para el contorno y el frente para las alturas. La cámara de la hoja usa el mismo ángulo del dibujo.
- **Porcentaje de coincidencia:** solo sirve cuando el dibujo es ortográfico. En las vistas en ángulo baja aunque las piezas estén bien. En las naves claras el fondo se confunde con la pintura.
- **Error que costó tiempo:** el máximo entre cuerpo y ala dejaba la punta plana, porque el cuerpo seguía activo lejos del eje. Hay que apagarlo al salir de su ancho.
- **Luces de color:** con AgX se lavan. En las vistas de estudio se baja su emisión a 42 %.
- **Tiempo:** 3 min por nave en 2 núcleos, con las cuatro vistas y tres tomas de estudio a 1200 px.

## 2026-12-28 · Codex · Exteriores aéreos de la flota

- **Huecos alares.** Unir dos pieles y cerrar el borde del hueco con un conducto inclinado permite que la abertura exista en tres dimensiones. Un hueco que solo cruza la planta se cierra a la vista frontal.
- **Formas facetadas.** El perfil delantero ayuda a detectar un fuselaje demasiado angosto aunque la planta se lea bien. Los faros largos se proyectan por tramos cortos para que sigan la carrocería.
- **Encuadre y luz.** Las aletas, el acristalado y las gargantas cambian de lectura con la luz rasante. La cámara elevada necesita margen extra para incluir los alerones de cola.
- **Referencias de acabado.** La geometría parte de las láminas originales de Sprint. Se consultaron fotografías de [NASA y Tony Landis](https://www.nasa.gov/news-release/x-48b-bwb-team-completes-phase-1-test-flights/) para las uniones de ala y fuselaje, de [NASA Quesst](https://www.nasa.gov/image-article/wheels-up-for-x-59/) para la transición entre cabina y cubierta y de [NASA y Joby Aviation](https://www.nasa.gov/image-article/jobys-all-electric-vertical-takeoff-landing-evtol-aircraft/) para la relación visual entre góndolas y soportes. El repositorio conserva los renders propios.


## 2026-12-28 · Claude · Naves del Ferri 458 y del 488

- **Lámina a metros:** poner una cuadrícula métrica sobre cada vista permite leer las curvas directo. Comparar la silueta del modelo con la lámina muestra lo que sobra y lo que falta en cada vuelta.
- **Las vistas no coinciden entre sí:** el frente y la trasera están dibujados más altos que el perfil. Manda la planta para el contorno y el perfil para las alturas.
- **Ala y cuerpo en una sola superficie:** unir las alturas con un máximo suavizado da la transición sin costuras. Los ductos se suman como una curva, porque con ese máximo dejaban escalones.
- **Reflejos de la cabina:** suavizar a lo largo la altura tomada de la cubierta quita las ondulaciones del cristal.

## 2026-12-28 · Codex · Referencias de vuelo

Las láminas de ImageGen son estudios visuales. Alinear por largo y envergadura antes de bloquear volumen en Blender. En el U9, la primera lámina repetía las toberas en varias vistas. La corregida usa tomas oscuras delante y las cuatro salidas violetas detrás. Las imágenes publicadas son conceptos originales de Sprint generados con ImageGen.

## 2026-12-27 · Claude Code · Transformación en tiempo real

- **Misma fórmula en Blender y en el juego:** el barrido se calcula en metros del vehículo, así que el auto se retira donde la nave se descubre y no quedan huecos. Código en `web/js/hologram.js`.
- **Dos mallas, no una deformación:** cada forma tiene sus materiales y una máscara opuesta. Fuera de la transición solo se dibuja una.
- **El letrero va después.** «Modo avión» tapaba la transformación; ahora aparece 1.1 s más tarde.
- **Rivales frente a la cámara:** en vuelo van pegados y tapaban la vista. Se desvanecen con una trama entre 8.5 y 4.5 m.
- **Fluidez:** con la GPU libre, 3.5 a 4.0 ms por cuadro en vuelo y 6 a 7 ms en asfalto, a 1280 × 720. Con Blender renderizando al mismo tiempo la medida no sirve: baja a la mitad.
- **Servidor de pruebas:** `python3 -m http.server` perdió archivos con dos navegadores a la vez. Para pruebas en paralelo conviene otro servidor.

## 2026-12-27 · Codex · Holograma del Ferri SF90 XX

Al superponerse las superficies transparentes, las ruedas y la cabina acumulaban demasiado brillo. Reducir la emisión base y concentrar la luz en los puntos y el contorno mejoró la lectura de la transición.

## 2026-12-27 · Codex · Tomas en vuelo del Ferri SF90 XX

- El compositor de Blender permite iluminar el modelo con un HDRI y usar un fondo alpino independiente por cámara. Revisar primero las tres poses en pequeño reveló recortes de las puntas en perfil y trasera.
- En macOS, el compositor de esta versión de Blender requiere acceso al dispositivo Metal aunque Cycles renderice en CPU.

## 2026-12-27 · Codex · Modelado de la nave del Ferri SF90 XX

- Unir el ala y los volúmenes de las dos toberas en una superficie por secciones evitó que la nave se leyera como un casco con motores pegados. Se mantuvieron las puntas, la cola y los labios de las tomas como piezas editables.
- La banda de carbono sigue una fracción suave de la cuerda alar. Umbrales independientes por fila dejaban un borde escalonado visible en el primer render.
- La revisión en una segunda sesión de Blender confirmó el casco cerrado, materiales, cámara principal y cinco vistas adicionales.

## 2026-12-26 · Codex · Transición nanotecnológica del Ferri SF90 XX

- Las poses generadas con el auto y la nave como extremos funcionan como objetivos de silueta. Las referencias intermedias requieren fijar la cámara y el origen del piloto en el bloqueo 3D para obtener continuidad.
- En la prueba, concentrar las partículas en los límites activos de cada superficie conserva la lectura de ambas formas. Las máscaras por zona y un flujo de partículas permitirían reutilizar las dos mallas con topologías distintas.

## 2026-12-26 · Codex · Lámina de la forma aérea del Ferri SF90 XX

- En el estudio con ImageGen, conservar el morro del auto hizo que la forma aérea se leyera como un auto con alas. El concepto elegido reconfigura el morro, la cabina y la cola, con el gris y las tomas naranjas como continuidad visual.
- En la lámina de cuatro vistas, frente y trasera tienen una escala distinta a la planta. Para el bloqueo 3D, tomar la envergadura de la planta como referencia y reescalar las dos vistas a ese ancho.

## 2026-12-26 · Claude Code · Control en el juego web

- **Varios controles a la vez:** macOS puede agregar uno virtual y ocupar el primer lugar de la lista. Se usa el último que se movió y, si ninguno lo ha hecho, el que tenga `mapping: 'standard'`.
- **Foco en menús que se redibujan:** al cambiar el HTML se pierde el botón marcado. `js/pad.js` guarda su identificador y marca el equivalente.

## 2026-12-26 · Claude Code · Taller, menús y manejo del juego web

- **Cualquier color con dos renders:** la luz se suma, así que un auto en negro y otro en blanco bastan. Por canal, `negro + (blanco - negro) × color` da el auto en ese color, con reflejos y rebotes. Hay que mezclar en luz lineal y aplicar AgX después con una tabla (`lut.png`).
- **Un taller para todos:** `tools/blender/garage.py` abre cualquier auto, quita su estudio y construye el mismo taller con la misma cámara. Al cambiar la imagen, solo cambia el auto. Cada auto tarda cerca de minuto y medio.
- **Vuelta con frenos:** al frenar a fondo, las llantas delanteras gastaban todo el agarre en frenar y el auto seguía recto. Si el freno cede cuando se gira, 1.5 s de freno con volante a 110 km/h cambian el rumbo 43°, antes 8°. Solo lo usa el jugador con Ayudas encendidas.
- **Piezas que faltaban en el juego:** Blender dibuja las dos caras y el juego solo la de afuera. En las piezas en espejo un lado quedaba al revés, así que faltaban alerones, espejos y media tira de luces en los once autos. `tools/web/orient.py` lanza rayos desde cada pieza y voltea las que dan la espalda al exterior.
- **Parrillas de panal:** la del Ferri SF90 XX dejaba el modelo alto en 10 MB. Con un tope de 60 mil triángulos por parrilla en `simplify.mjs` bajó a 6.6 MB.
- **Captura y render a la vez:** con Cycles usando la GPU, el juego en Chrome sin interfaz puede no alcanzar a cargar y la prueba falla. Van uno después del otro.
- **Probar la sala sin tocar Supabase:** el service worker responde antes que la intercepción de Puppeteer. Hay que desactivarlo para que la librería simulada entre en lugar de la real.

## 2026-12-26 · Claude (chat) · Multijugador

- **Rivales:** dibujarlos con 100 ms de retraso los deja más de 5 m atrás a 200 km/h. Se calcula su posición actual con velocidad y giro; con pilotos automáticos y red simulada, el error quedó bajo 0.5 m.
- **Supabase Realtime gratis:** 100 mensajes por segundo, contando cada envío y cada entrega. No alcanza para las posiciones de 4 jugadores a 20 por segundo; por eso van directo por WebRTC y Realtime queda de respaldo.
- **Avisos perdidos:** la base manda la sala completa, y cada latido la vuelve a traer. El juego compara contra la anterior, así que no depende de recibir cada aviso.
- **Cuentas:** `app_metadata` puede escribirse después de crear la fila en `auth.users`; el disparador atiende las dos operaciones.

## 2026-12-26 · Claude Code · Exterior del Maro ZL1 1LE

- **Foto y modelo lado a lado:** desde la misma cámara muestran errores que la silueta encimada no enseña. Así salieron los calipers invertidos en los tres autos: el delantero va detrás del eje y el trasero, delante.
- **Pliegues vivos:** dos caras planas que se unen en un canto se leen como lámina doblada; un cordón redondeado parece pegado (`press` en `forms.py`).
- **Caras volteadas en un recorte:** `Shell.tidy = True` reparte los puntos del contorno. Es opcional porque mueve hasta 25 mm algunos puntos de los VYD y el Ferri. Sin activarlo, sus mallas quedan idénticas.
- **Formas comunes:** `tools/blender/shared/forms.py` reúne pliegues, zonas hundidas y parrillas de celdas o hexágonos.

## 2026-12-26 · Claude Code · Exterior del Ferri SF90 XX

- **Herramientas comunes:** `kit.py` y `loft.py` pasaron de `byd/shared` a `tools/blender/shared`. Los dos VYD se regeneraron y sus mallas son idénticas a las de `main`.
- **Líneas que se juntan y se separan:** para fundir el pilar trasero con la aleta, cada sección se interpola por su propia distancia entre líneas (`ChordLoft` en `loft.py`). Con un reparto fijo salían ondas donde dos líneas se acercan.
- **Medir sobre el modelo:** con la superficie ya encimada, lanzar rayos desde las cámaras de las fotos da en segundos los contornos de faros, tomas y juntas en coordenadas del auto.
- **Piezas que asoman lejos de su sitio:** si un rayo no toca la zona esperada, devuelve un punto del otro extremo del auto. Las rejillas traseras aparecieron en la puerta y en el morro. Para piezas sueltas conviene un plano propio.
- **Naranja con AgX:** los colores saturados se aclaran hacia salmón. Hay que oscurecer el color base.
- **Render detenido:** una tanda pasó de 40 s a 11 min con la GPU esperando. No se repitió al lanzar Blender con `caffeinate -di`.
- **Cambiar una herramienta común:** antes de unir se regeneran los autos que la usan y se comparan malla por malla. `Shell.tidy` es opcional porque alteraba autos ya aprobados.

## 2026-12-26 · Codex y Claude Code · Apagones en carrera

En Chrome con WebGPU, un reflejo HDR extremo entraba al bloom y sus escalas de desenfoque teñían de negro toda la imagen 3D durante varios segundos, mientras el HUD seguía visible. Acotar a 32 la luz que entra al bloom lo eliminó sin cambiar el rango de la imagen base. Para medirlo sirve Chrome sin interfaz por CDP con `--enable-unsafe-webgpu`, `self.__sprint={auto:true}` y capturas cada 0.1 s del brillo de la franja central. Sin el arreglo, el circuito original dio 446 cuadros negros en 100 s; con él, ninguno en 3 vueltas del circuito ni en 2 de Sierra Alta.

## 2026-12-26 · Codex · Reflejos del 750S

En Chrome con WebGPU, el mapa de entorno de CubeCamera oscurecía la pintura hasta el negro. Al retirar el mapa del material, el mismo 750S recuperó el color con el entorno prefiltrado. Probado en Alta y Ultra. En WebGL se mantiene la captura dinámica.

## 2026-12-26 · Codex · Cambio de circuito

Al cambiar de pista sin recargar, el ancho de asfalto y los límites de colisión deben cambiar junto con la ruta. Se reconstruye el minimapa tras seleccionar la pista y se reutiliza el arranque gráfico. En Chrome se probaron segundo lugar, cancelación, avance automático y fin en Sierra Alta.

## 2026-12-26 · Codex · Cycles en Sierra Alta

El HDRI de los autos con giro de 45° dejaba la meta en sombra. Con −10° ilumina el pórtico. Usar OptiX en la RTX 4070 y compartir las mallas de los pinos permitió renderizar la pista completa sin convertir las instancias en mallas únicas. Los parámetros y cámaras se conservan en [la guía](../tools/blender/sierra.md).

## 2026-12-26 · Codex · Modelos de espectadores

Las 17 mallas de Mint usan mapas normales. Calcular tangentes tras ajustar las poses evitó 17 advertencias de portabilidad en el validador glTF. Se comprobó la vista inversa de las señales.

## 2026-12-26 · Codex · Público

El apoyo de cada espectador se calcula interpolando el triángulo de terreno. Usar la cota del asfalto producía diferencias con la ladera. En GLB los planos quedan orientados hacia los autos que se acercan.

## 2026-12-26 · Codex · Meta

Una línea plana se hundía en los laterales de la carretera. Subdividir la pintura y aplicar la misma elevación que al asfalto resolvió el recorte. Dos filas de cuadros grandes se leen mejor desde el auto.

## 2026-12-26 · Codex · Sierra Alta

Medir solo en planta omitía casi cinco metros. Integramos la pendiente y comprobamos la longitud en 3D con `node tools/web/sierra.mjs`. La niebla de carretera ocultaba el trazado desde arriba. El visor reduce su densidad en la vista aérea.

## 2026-12-23 · Claude Code · Cifras reales y autos eléctricos en el juego web

- **Cifras:** con la potencia y el peso publicados, la física ya quedaba cerca de los tiempos reales. Solo hubo que ajustar por auto la tracción al arrancar (`trac`), la forma del par (`pull`) y la resistencia del aire (`drag`). `tools/web/bench.mjs` detecta si un cambio de física los desvía.
- **Agarre de salida aparte del de curva:** subir el agarre general para cumplir el 0 a 100 aceleraba también las curvas. `trac` solo cuenta al empujar.
- **Choques al arrancar:** con arranques tan distintos, los rivales se cruzaban hacia la trazada ideal y chocaban. Conservan su carril los primeros 110 m, frenan según la velocidad con que se acercan y no rebasan al entrar a una curva. Los golpes fuertes por carrera bajaron de 7.5 a 1.1 en nivel normal con ocho autos. En difícil siguen en 4.4, contra 1.7 de la versión anterior.
- **Rivales:** se tomaban siempre los primeros autos de la lista y los nuevos casi no aparecían. Ahora se eligen al azar.
- **Caché al probar:** `python3 -m http.server` no manda `Cache-Control` y Chrome puede mezclar HTML viejo con código nuevo. Prueba con `no-store` o con un perfil limpio. En producción no pasa.

## 2026-12-23 · Claude Code · VYD Yangwang U9 y VYD Seal

- **Carrocería por líneas medidas:** `tools/blender/shared/loft.py` hace pasar la superficie por líneas reales del auto (hombro, cintura, techo). Corregir una zona es mover un punto, sin tocar el resto.
- **Encimar antes de renderizar:** dibujar esas líneas sobre las fotos mostró un cofre 4 cm bajo y una cola 5 cm larga.
- **Medir con fotos separadas:** medir un borde en dos fotos tomadas casi desde el mismo sitio dio un pilar 13 cm más ancho de lo real. Hacen falta ángulos muy distintos; una foto del lado contrario, reflejada, también sirve.
- **Fotos de atrás:** con pocas fotos traseras, la cola del Seal pasó por buena y el usuario la rechazó. Hay que reunir varias de cada esquina antes de modelar.
- **Tapas entre dos bordes:** la cajuela dejó de ondular al calcularla entre dos bordes medidos en vez de cruzarla con líneas sueltas.
- **Proyecciones que se salen:** un contorno proyectado desde atrás que rebasa la carrocería puede caer en la parte delantera. Conviene buscar piezas fuera de su zona.
- **Recortes rasantes:** cortar un faro desde un ángulo casi paralelo a la chapa deja el borde dentado. Hay que elegir una vista que lo mire de frente.
- **Costura en los arcos:** si la malla cambia de golpe donde empieza el arco, el reflejo marca un escalón. Las filas deben curvarse unos 16 cm antes.
- **Tiempo en Apple M1, Full HD:** cerca de 40 s por vista con 128 muestras, con todas las vistas de una escena en la misma ejecución de Blender.

## 2026-12-23 · Claude Code · Intro de carrera con Cycles

- **Por qué el video se veía menos real que los autos:** `render_sides.py` aplica la pintura buena solo en memoria. Los `.blend` de los autos guardan la básica, y esa fue la que llegó a la carrera. Además, la escena no tenía ninguna textura de imagen.
- **Ruedas en Cycles:** con el desenfoque normal salían fuera de su sitio, porque giran más de media vuelta por cuadro. Se corrige con `obj.cycles.motion_steps = 5` en los pivotes y en las piezas de cada rueda. En un cuadro parado no se nota: hay que probar cuadros en movimiento.
- **Luces que no se apagan:** los `.blend` guardados con Blender 5.3 y abiertos con 5.2 tienen los drivers de emisión en otra entrada (`Thin Film IOR`), porque la ruta va por número. Los haces sí responden.
- **Tiempo en Apple M1, Full HD:** 46 a 71 s por cuadro con 48 muestras. La primera ejecución suma cerca de 2 min mientras se prepara la GPU.
- **Recursos de Poly Haven, CC0:** *Zwartkops Start Sunset* de Dimitrios Savva y Jarod Guest, *Jacaranda Tree* de Rico Cilliers y Rob Tuytel, y *Asphalt Track* de Dimitrios Savva.

## 2026-12-23 · Claude (chat) · Juego web con los autos de Blender

- **Niveles de detalle:** `meshoptimizer` con normales bajó el 458 de 1.6 millones de triángulos a 178 mil (error de 0.5 mm en la chapa), 60 mil y 32 mil. El error por milímetros conserva mejor los reflejos que un porcentaje fijo.
- **Oclusión por vértice:** si los rayos salen pegados a la chapa, el negro de los huecos se corre por los triángulos largos. Separar el origen 2 cm lo quitó.
- **Cristales:** al reducir, la chapa atraviesa el parabrisas. Sacar el cristal 6 mm en media y 14 mm en baja lo resolvió.
- **Sombra de contacto:** con un `polygonOffset` alto tapa la base de las llantas y el auto parece flotar.
- **WebGPU:** admite 8 buffers de vértices por malla; el público pedía 9. Conviene empaquetar atributos.
- **Captura sin pantalla:** leer el canvas de WebGPU devuelve negro. Hay que renderizar a una textura y leerla.
- **Audio:** la respuesta de un `ConvolverNode` debe tener la misma frecuencia de muestreo que el contexto.
- **Tirones en PC:** la física a 120 pasos por segundo necesita interpolar al dibujar; a 144 Hz algunos cuadros no avanzaban. Los reflejos del cubo cada tres cuadros sumaban un pico de 35 %.
- **Instancias sin recorte:** las pilas de llantas gastaban 760 mil triángulos aunque no se vieran. Una malla por curva y por tribuna deja que se descarten.
- **Acelerador automático en celular:** el usuario lo sintió inestable. El modo normal es con pedales.
- **Barra del navegador en celular:** `requestFullscreen` la quita en Android y debe pedirse dentro de un toque. En iPhone solo se logra instalando la aplicación.
- **Táctil:** en el modo de deslizar, la dirección debe medirse desde donde se apoya el dedo; con un centro fijo el auto da un tirón al tocar.

## 2026-12-23 · Claude Code · Intro de carrera

- **Vista previa barata:** Workbench a 1280×720 con `use_persistent_data` y `render(animation=True)` tardó unos 0,13 s por cuadro. Cuadro a cuadro y con sombras eran 2,4 s. Permite revisar 30 s de movimiento en 2 min.
- **EEVEE es lento en esta escena:** 75 a 94 s por cuadro a 960×540 con 64 muestras en una Apple M1. Con 8 muestras a 720p, unos 10 s. Hay que medir y ajustar antes del render final.
- **Ver el movimiento, no solo los cálculos:** las comprobaciones de colisión y cámara pasaban, pero la vista previa enseñó que el semáforo tapaba los autos en 603-606 y que el 750S salía cortado en la persecución.
- **Luz de toda la recta:** los focos de estudio del auto solo iluminaban la parrilla. Un sol bajo, casi en la dirección de la pista para que las gradas no la tapen, y un cielo con nubes para los reflejos funcionan igual en todas las tomas. Los reflejos trazados de EEVEE no aportaron nada visible.
- **Tiempo real en EEVEE:** con `use_persistent_data` y render de animación, un cuadro Full HD con 32 muestras tarda de 20 a 27 s. La cifra de 75 a 94 s incluía reconstruir la escena en cada cuadro.
- **Ruedas y cortes:** el giro sale del avance real y descuenta el salto de cada corte. Si cambia la coreografía hay que recalcularlo.

## 2026-12-23 · Claude Code · Alerón activo de los Claren

- **Piezas que se mueven:** `tools/blender/shared/active_wing.py` mueve ala, brazos y cilindros con una propiedad de la escena, igual que las luces. La geometría se modela en reposo y se cuelga de articulaciones.
- **Probar todo el recorrido:** se revisó el choque entre mallas en 41 posiciones, no solo en las tres principales. Así aparecieron roces de milímetros en el borde delantero.
- **Actualizar la escena:** al cambiar la propiedad por código hay que llamar a `update_tag`, `frame_set` y `view_layer.update`. Si no, la medición sale con la posición anterior.
- **Fotos con el ala levantada:** la altura en reposo se había medido en ellas y quedó unos 4 cm arriba. Antes de medir una pieza móvil hay que confirmar en qué posición está.

## 2026-12-23 · Claude Code · Exteriores Claren 720S y Claren 750S

- **Ajustar varias fotos a la vez:** calcular las cámaras juntas, con puntos que aparecen en más de una foto, da medidas más firmes que ajustar cada foto por separado. Las dos cámaras traseras del 750S salieron giradas hasta que se fijaron con la tapa de gasolina y la placa.
- **Aberturas exactas:** `tools/blender/shared/skin.py` proyecta cualquier contorno sobre la carrocería sin cortar y ajusta los vértices del borde a ese contorno. Evita bordes dentados y piezas flotando.
- **Curvar las esquinas en planta:** la curvatura debe empezar después de los arcos. Si los toca, los deforma y la llanta atraviesa la defensa.
- **Dos versiones, un generador:** la carrocería común está en `assets/vehicles/mclaren/shared/super_series.py` y cada auto cambia solo sus piezas. Al agregar el 750S se comparó el 720S malla por malla para confirmar que no cambió.
- **Panal:** se corta donde pasa el escape. Si no, se ve a través del tubo.

## 2026-12-23 · Claude Code · Exterior del Ferri 458 Italia

- **Encimar el modelo en varias fotos:** con seis u ocho puntos conocidos (ruedas, techo, piso, calaveras) se calcula la cámara de cada foto por mínimos cuadrados. Después se renderiza el modelo con esa cámara y se compara el contorno. Mostró errores de 3 a 10 cm que a ojo no se notaban.
- **Medir piezas:** lanzar rayos desde esa cámara por el contorno de un faro o una rejilla da sus coordenadas sobre la carrocería.
- **Cuidado con el ajuste:** si los puntos usan medidas supuestas, la cámara sale mal y todo se ve corrido. Conviene apoyarse en ruedas y altura del techo.
- **Nariz y cofre:** la nariz debe terminar con la misma pendiente que el cofre. Si no, aparece una línea oscura en la unión.
- **Placa:** `tools/blender/shared/plate.py` pone el nombre de `vehicle.json` en relieve. Usa Inter, de licencia SIL OFL, incluida en Blender.
- **Tiempo del generador:** probar puntos contra polígonos con NumPy y descartar por caja bajó de 86 a 21 s.
- **Compartido:** curvas, huecos, mallas y mica están en `tools/blender/shared/body_tools.py`.

## 2026-12-23 · Claude Code · Exterior del Ferri 488 GTB

- **Medir una foto lateral:** corregir la escala por la distancia de la cámara a cada plano. Con 4.4 m a las ruedas la suma dio 4.570 m contra 4.568 m reales.
- **Reflejos ondulados:** la interpolación monótona cambia de curvatura en cada punto. Suavizar las curvas largas con un núcleo gaussiano los limpió.
- **Esquinas:** el costado debe terminar en elipse para empatar con la defensa. El quiebre bajó de 28° a menos de 2°.
- **Tomas de aire y difusor:** los paneles pegados se ven planos de día. Abrir la malla y añadir paredes y fondo fue lo que más acercó el auto a las fotos.
- **Faros:** el interior negro los hace ver falsos. En el auto real casi todo es metal satinado con LED blancos y solo el sello es negro. Hay que comparar el faro con un acercamiento de la foto, no solo el auto completo.
- **Mica:** transparencia recta con reflejo Fresnel. Deja ver el interior sin el ruido de un vidrio con refracción.
- **Escudo en superficies inclinadas:** proyectarlo por longitud de arco. Con la altura como parámetro se deforma.

## 2026-12-23 · Claude Code · Luces, escudo y luz real en el Mustang

- **Luces:** los materiales y focos leen propiedades de la escena con drivers de expresión simple, que funcionan sin habilitar Python en Blender. Código en `tools/blender/shared/vehicle_lights.py`.
- **Haz de los faros:** un cono redondo dejaba una mancha recortada junto a la defensa. Aplanar el foco en vertical la eliminó.
- **Escudo:** se vectoriza con `tools/branding/trace_shield.py` y se proyecta sobre la carrocería con `tools/blender/shared/badge.py`. Los trazos del águila se engrosaron para leerse a distancia. En la parrilla necesita 24 mm de separación para librar la malla.
- **Realismo:** cambiar el estudio por un cielo fotografiado y asfalto escaneado fue lo que más sumó. El barniz necesita rugosidad baja (0.018) para reflejar nítido.
- **Recursos de Poly Haven, CC0:** *Driving School* de Sergej Majboroda y *Asphalt Track* de Dimitrios Savva.
- **Tiempo:** unos 45 s por vista en Full HD y 5 min en 4K con una Apple M1. El primer render tarda 2 min más mientras Blender prepara la GPU.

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
