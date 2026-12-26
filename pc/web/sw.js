/* Service worker mínimo: Chrome lo necesita para ofrecer "Instalar app".
   No guarda nada en caché para que los cambios se vean siempre al momento. */
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function () { /* la red se encarga */ });
