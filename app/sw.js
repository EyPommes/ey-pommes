// Offline-Speicher der Ey-Pommes-Web-App (automatisch erzeugt, Fassung 815dc39b9e7b)
const CACHE = "eypommes-815dc39b9e7b", DATEIEN = ["./","index.html","manifest.webmanifest","fonts/fonts.css","fonts/LilitaOne-400-latin-ext.woff2","fonts/LilitaOne-400-latin.woff2","fonts/Nunito-600-latin-ext.woff2","fonts/Nunito-600-latin.woff2","fonts/Nunito-800-latin-ext.woff2","fonts/Nunito-800-latin.woff2","apple-touch-icon.png","symbol-192.png","symbol-512.png","symbol-maske-512.png"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(DATEIEN)).then(() => self.skipWaiting())); });
self.addEventListener("activate", (e) => { e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n.startsWith("eypommes-") && n !== CACHE).map((n) => caches.delete(n)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", (e) => {
	if (e.request.method !== "GET") return;
	// erst aus dem Speicher (läuft offline), sonst aus dem Netz
	e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((r) => r || fetch(e.request)));
});
