// Offline-Speicher von Ey Pommes Kork (automatisch erzeugt, Fassung 58a9ccbaf3c9)
const CACHE = "kork-58a9ccbaf3c9", DATEIEN = ["./","index.html","manifest.webmanifest","icon-192.png","icon-512.png","apple-touch-icon.png","fonts/fonts.css","fonts/BricolageGrotesque-latin-ext.woff2","fonts/BricolageGrotesque-latin.woff2","fonts/Inter-latin-ext.woff2","fonts/Inter-latin.woff2","pool/blume.json","pool/brenntest.json","pool/buddha.json","pool/hamsa.json","pool/index.json","pool/lebensbaum.json","pool/lotus.json","pool/mandala.json","pool/nautilus.json","pool/om.json","pool/sonnemond.json","pool/sprueche.json","pool/traumfaenger.json","pool/unalome.json","pool/yinyang.json","pool/yoga.json","pool/zen.json"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(DATEIEN)).then(() => self.skipWaiting())); });
self.addEventListener("activate", (e) => { e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n.startsWith("kork-") && n !== CACHE).map((n) => caches.delete(n)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", (e) => {
	if (e.request.method !== "GET") return;
	e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((r) => r || fetch(e.request)));
});
