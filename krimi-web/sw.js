// Offline-Speicher fuer die App auf dem Home-Bildschirm.
// Bei jeder Aenderung an den Dateien VERSION erhoehen.
const VERSION = "krimi-raster-1";
const FILES = ["./", "index.html", "style.css", "app.js", "cases.json", "manifest.webmanifest",
  "img/apple-touch-icon.png", "img/icon-192.png", "img/icon-512.png",
  ...[0, 1, 2, 3, 4, 5, 6, 7, 8].map(k => "img/floor" + k + ".png"),
  ...[0, 1, 2, 3, 4, 5, 6].map(k => "img/person" + k + ".png"),
  ...["chair", "bed", "carpet", "plant", "table", "shelf", "tv", "xmark", "xauto"].map(s => "img/" + s + ".png")];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
// Zuerst aus dem Speicher, sonst aus dem Netz (auch die Schriften werden so gemerkt)
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(res => {
    if (res.ok || res.type === "opaque") {
      const copy = res.clone();
      caches.open(VERSION).then(c => c.put(e.request, copy));
    }
    return res;
  }).catch(() => caches.match("index.html"))));
});
