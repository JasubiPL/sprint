# Correcciones pendientes

Las pidió el usuario el 2026-12-29, después de jugar el APK 1.0.0. Las demás de esa lista ya están en la 1.0.1; ver el historial de [`progress.md`](progress.md).

## Multijugador en la app

**Problema:** la app de Unity no tiene salas para jugar en línea. Solo existían en la versión web, que ya no se publica.

**Se espera:** jugar con amigos desde el APK, como funcionaba en la web: cuenta con usuario y contraseña, crear sala, entrar con código y hasta 4 jugadores.

**Punto de partida**

- La guía es la sección [Con amigos](../web/README.md#con-amigos). El código a portar está en `web/js/net.js` y `web/js/account.js`; la sala entra a la carrera por `grid` en `web/js/race.js`.
- Las cuentas y salas de Supabase siguen activas y aceptan las seis pistas.
- **Riesgo:** la web manda las posiciones con WebRTC y Unity necesita un paquete para eso. Conviene probarlo primero en dos celulares reales, uno en WiFi y otro con datos. El respaldo por Supabase Realtime da unas 6 posiciones por segundo con 4 jugadores.
- Todas las pistas se corren a 4 vueltas: la base necesita la migración `20261229120000_four_laps.sql` antes de abrir las salas en la app.

## Al trabajarlo

- Va en su propia rama desde `main`, por decisión del usuario.
- Al terminar, pasa el resultado a [`progress.md`](progress.md) y borra este archivo.
