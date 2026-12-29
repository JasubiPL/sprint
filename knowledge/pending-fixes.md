# Correcciones pendientes

Rama: `bugfix/multiplayer-and-speed-loss`. **Nada de esto está hecho todavía.** Lo pidió el usuario el 2026-12-29, después de jugar el APK 1.0.0.

## 1. Multijugador en la app

**Problema:** la app de Unity no tiene salas para jugar en línea. Solo existían en la versión web, que ya no se publica.

**Se espera:** jugar con amigos desde el APK, como funcionaba en la web: cuenta con usuario y contraseña, crear sala, entrar con código y hasta 4 jugadores.

**Punto de partida**

- La guía es la sección [Con amigos](../web/README.md#con-amigos). El código a portar está en `web/js/net.js` y `web/js/account.js`; la sala entra a la carrera por `grid` en `web/js/race.js`.
- Las cuentas y salas de Supabase siguen activas y aceptan las seis pistas.
- **Riesgo:** la web manda las posiciones con WebRTC y Unity necesita un paquete para eso. Conviene probarlo primero en dos celulares reales, uno en WiFi y otro con datos. El respaldo por Supabase Realtime da unas 6 posiciones por segundo con 4 jugadores.

## 2. Perder velocidad al chocar con las paredes

**Problema:** chocar o rozar el muro casi no cuesta tiempo, así que ganar es muy fácil.

**Se espera:** que el golpe quite velocidad, para que sea más real o al menos más difícil ganar.

**Hoy:** `Walls` en `unity/Assets/Scripts/Core/CarBody.cs` llama a `Push` con rebote `.18` y fricción `.10`. Un golpe de lado solo quita la velocidad que va contra el muro y muy poca de avance.

## 3. Perder velocidad al salirse de la pista volando

**Problema:** salirse de la pista aérea casi no frena la nave.

**Se espera:** que salirse cueste velocidad de forma clara.

**Hoy:** al final de `Fly`, en `unity/Assets/Scripts/Core/Flight.cs`, pasar de 34 m del centro (`Half`) frena 0.5 m/s² por cada metro de más, con límite a 48 m (`Wall`). A 5 m fuera son 2.5 m/s², contra un empuje de hasta 27, y además la nave acelera sola.

## 4. Mínimo 4 vueltas en todas las pistas

**Problema:** cuatro de las seis pistas tienen menos de 4 vueltas.

**Se espera:** que ninguna carrera baje de 4 vueltas.

| Pista | Hoy | Debe ser | Carrera hoy | Con 4 vueltas |
| --- | --- | --- | --- | --- |
| Circuito | 4 | 4 | 2.2 min | Igual |
| Sierra Alta | 4 | 4 | 4.1 min | Igual |
| Piloto de avión | 3 | 4 | 2.2 min | Unos 3 min |
| Ciudad Neón | 2 | 4 | 3 min | Unos 6 min |
| Glaciar Boreal | 2 | 4 | 3.3 min | Unos 6.5 min |
| Cañón Rojo | 2 | 4 | 3.4 min | Unos 6.5 min |

Los tiempos de hoy son del piloto automático con el Ferri 458, tomados de `golden.json`. Los de 4 vueltas son una estimación.

**Dónde se cambia**

- `laps` de cada pista en `web/js/courses.js`. De ahí sale `unity/Assets/Resources/Data/courses.json` con `tools/unity/export-data.mjs`; no se edita a mano.
- La base de Supabase repite las vueltas para las salas: hace falta una migración nueva, y revisar el margen que tiene quien llega después del primero.
- Los textos que dicen "2 a 4 vueltas" o las vueltas por pista: `README.md`, `web/README.md` y `tools/web/landing.mjs`.

## Por definir con el usuario

- Cuánta velocidad se pierde en cada caso.
- Si la pérdida aplica también a los rivales de la máquina o solo al jugador.
- Si cambia según la dificultad (Fácil, Normal, Difícil).

## Al trabajarlo

- La física vive dos veces: `web/js/physics.js` y `web/js/flight.js`, y su copia en `unity/Assets/Scripts/Core`. Hay que cambiar las dos y regenerar `golden.json` con `tools/unity/export-data.mjs`, o fallará `tools/unity/build.sh test`.
- Para publicar, sube `bundleVersion` y `bundleVersionCode` en `unity/Assets/Editor/Build.cs` y firma con la misma llave.
- Al terminar, pasa el resultado a [`progress.md`](progress.md) y borra este archivo.
