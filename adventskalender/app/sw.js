// Offline-Speicher des Ey-Pommes-Adventskalenders (automatisch erzeugt, Fassung 948c1bcff326)
const CACHE = "advent-948c1bcff326", DATEIEN = ["./","index.html","manifest.webmanifest","icon-192.png","icon-512.png","apple-touch-icon.png","fonts/fonts.css","fonts/LilitaOne-400-latin-ext.woff2","fonts/LilitaOne-400-latin.woff2","fonts/Nunito-600-latin-ext.woff2","fonts/Nunito-600-latin.woff2","fonts/Nunito-800-latin-ext.woff2","fonts/Nunito-800-latin.woff2"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(DATEIEN)).then(() => self.skipWaiting())); });
self.addEventListener("activate", (e) => { e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n.startsWith("advent-") && n !== CACHE).map((n) => caches.delete(n)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", (e) => {
	if (e.request.method !== "GET") return;
	e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((r) => r || fetch(e.request)));
});
