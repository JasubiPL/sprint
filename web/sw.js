// Guarda el juego en el equipo: abre rápido y funciona sin internet después de la primera carrera.
// Al cambiar modelos o texturas, sube ASSETS para que se descarguen de nuevo.
const ASSETS = 'sprint-assets-4';
const CODE = 'sprint-code-15';
const LIBS = /^https:\/\/(cdn\.jsdelivr\.net|fonts\.gstatic\.com)\//;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const key of await caches.keys()) {
    if (key.startsWith('sprint-') && key !== ASSETS && key !== CODE) await caches.delete(key);
  }
  await self.clients.claim();
})()));

const save = async (name, request, response) => {
  if (response.ok) await (await caches.open(name)).put(request, response.clone()).catch(() => {});
  return response;
};

self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET') return;
  const url = new URL(request.url), own = url.origin === location.origin;
  if ((own && /\/(cars|tex|icons|garage)\//.test(url.pathname)) || LIBS.test(request.url)) {
    // Archivos pesados y librerías con versión fija: primero lo guardado.
    event.respondWith(caches.match(request).then(hit => hit || fetch(request).then(r => save(ASSETS, request, r))));
  } else if (own || url.hostname === 'fonts.googleapis.com') {
    // Código: primero la red, para tener siempre la última versión.
    event.respondWith(fetch(request).then(r => save(CODE, request, r))
      .catch(async () => (await caches.match(request, { ignoreSearch: true })) || Response.error()));
  }
});
