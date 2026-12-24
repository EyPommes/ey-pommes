// Läuft als GitHub-Action (.github/workflows/zahlen.yml) alle 15 Minuten: sammelt Download-Zahlen (GitHub-Releases)
// und YouTube-Aufrufe (RSS-Feed des Kanals) in zahlen.json. Die Action legt die Datei im Zweig „daten“ ab,
// die Zähler-Seite liest sie über raw.githubusercontent.com (dort erlaubt, YouTube selbst lässt Browser nicht ran).
// Mit dem Action-Token gilt ein hohes Abfrage-Limit, die Zähler-Seite fragt GitHub dadurch gar nicht mehr selbst.
import { readFileSync, writeFileSync } from "node:fs";

const REPO = process.env.GITHUB_REPOSITORY || "EyPommes/ey-pommes";
const KANAL = "UCc7Qg5igb9DUmVESX8_kJ5w";
const APPS = { "ey-pommes-spielesammlung.apk": "spielesammlung", "ey-pommes-adventskalender.apk": "adventskalender", "ey-pommes-kork.apk": "kork", "ey-pommes-kork-windows.exe": "kork", "ey-pommes-multikonverter-windows.exe": "multikonverter", "ey-pommes-multikonverter-light-windows.exe": "multikonverter", "ey-pommes-alldown-windows.exe": "alldown", "ey-pommes-alldown.apk": "alldown", "ey-pommes-retroplayer-windows.exe": "retroplayer", "ey-pommes-frittenland-windows.exe": "frittenland", "ey-pommes-frittenland-android.apk": "frittenland", "ey-pommes-frittenland-android-beta.apk": "frittenland", "ey-pommes-overlay-windows.exe": "overlay", "ey-pommes-handycut.apk": "handycut" };

async function api(pfad) {
	const r = await fetch(`https://api.github.com/repos/${REPO}/${pfad}`, {
		headers: { Accept: "application/vnd.github+json", "User-Agent": "ey-pommes-zahlen", ...(process.env.GITHUB_TOKEN ? { Authorization: `Bearer ${process.env.GITHUB_TOKEN}` } : {}) },
	});
	if (!r.ok) throw new Error(`GitHub ${pfad}: HTTP ${r.status}`);
	return r.json();
}

// Downloads: Die Release-Liste kam leer zurück → Tags holen, dann jedes Release einzeln (Fehler = Abbruch, keine halben Zahlen)
// alle Seiten der Tag-Liste holen (je 100), damit bei vielen Releases keine verloren gehen
const alleTags = [];
for (let s = 1; ; s++) { const t = await api(`tags?per_page=100&page=${s}`); alleTags.push(...t); if (t.length < 100) break; }
const tags = alleTags.map((t) => t.name).filter((n) => /^(spielesammlung|adventskalender|kork|kork-windows|multikonverter-windows|multikonverter-light-windows|alldown-windows|alldown|retroplayer-windows|frittenland-windows|frittenland-android|overlay-windows|handycut)-v/.test(n));
const downloads = { spielesammlung: { summe: 0, versionen: [] }, adventskalender: { summe: 0, versionen: [] }, kork: { summe: 0, versionen: [] }, multikonverter: { summe: 0, versionen: [] }, alldown: { summe: 0, versionen: [] }, retroplayer: { summe: 0, versionen: [] }, frittenland: { summe: 0, versionen: [] }, overlay: { summe: 0, versionen: [] }, handycut: { summe: 0, versionen: [] } };
// Gelöschte alte Releases: ihre letzten Zahlen stehen fest in zahlen-archiv.json (Tag → Titel, Datum, Dateien). Gibt es das Release noch, zählt GitHub.
const archiv = JSON.parse(readFileSync(new URL("zahlen-archiv.json", import.meta.url), "utf8"));
const releases = [];
for (const t of tags) {
	try { releases.push({ tag: t, ...(await api(`releases/tags/${encodeURIComponent(t)}`)) }); }
	catch (e) { if (!(archiv[t] && e.message.endsWith("HTTP 404"))) throw e; }
}
const live = new Set(releases.map((r) => r.tag));
for (const [tag, r] of Object.entries(archiv)) if (!live.has(tag)) releases.push({ tag, name: r.titel, published_at: r.datum, assets: Object.entries(r.dateien).map(([name, n]) => ({ name, download_count: n })) });
for (const rel of releases) {
	const t = rel.tag;
	for (const a of rel.assets) {
		const app = APPS[a.name];
		if (!app) continue;
		downloads[app].summe += a.download_count;
		downloads[app].versionen.push({ titel: rel.name || t, datum: rel.published_at, n: a.download_count });
	}
}
for (const d of Object.values(downloads)) d.versionen.sort((a, b) => new Date(b.datum) - new Date(a.datum));

// YouTube: öffentlicher Feed, neueste 15 Videos
let youtube = null;
try {
	const r = await fetch(`https://www.youtube.com/feeds/videos.xml?channel_id=${KANAL}`, { headers: { "User-Agent": "Mozilla/5.0 ey-pommes-zahlen" } });
	if (!r.ok) throw new Error(`HTTP ${r.status}`);
	const xml = await r.text();
	if (!xml.includes("<feed")) throw new Error("kein Feed");
	const ent = (s) => s.replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
	const videos = xml.split("<entry>").slice(1).map((e) => ({
		titel: ent(e.match(/<title>([^<]*)<\/title>/)?.[1] ?? "?").replace(/\s*#Shorts\s*$/, ""),
		id: e.match(/<yt:videoId>([^<]+)<\/yt:videoId>/)?.[1] ?? "",
		aufrufe: Number(e.match(/<media:statistics views="(\d+)"/)?.[1] ?? 0),
		likes: Number(e.match(/<media:starRating count="(\d+)"/)?.[1] ?? 0),
	}));
	youtube = { aufrufe: videos.reduce((s, v) => s + v.aufrufe, 0), likes: videos.reduce((s, v) => s + v.likes, 0), videos };
} catch (e) {
	console.error("YouTube nicht lesbar:", e.message); // Downloads trotzdem schreiben
}

const zahlen = { stand: new Date().toISOString(), downloads, youtube };
writeFileSync(process.argv[2] || "zahlen.json", JSON.stringify(zahlen, null, 1));
console.log(JSON.stringify({ downloads: Object.fromEntries(Object.entries(downloads).map(([k, v]) => [k, v.summe])), youtube: youtube?.aufrufe }));
