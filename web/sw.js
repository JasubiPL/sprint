// El juego web se retiró. Este archivo reemplaza al que guardaba el juego en los equipos: borra esa copia y se quita solo.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const key of await caches.keys()) if (key.startsWith('sprint-')) await caches.delete(key);
  await self.registration.unregister();
  for (const page of await self.clients.matchAll({ type: 'window' })) page.navigate(page.url).catch(() => {});
})()));
