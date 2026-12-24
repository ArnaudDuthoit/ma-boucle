/*
 * Service worker de Ma Boucle : rend l'appli installable et garde une copie de la page pour l'ouvrir hors réseau.
 * La page et ses fichiers passent par le réseau d'abord (toujours la dernière version), le cache ne sert qu'en secours.
 * Le calcul (/brouter), les lieux (/lieux), la recherche et les fonds de carte ne sont jamais mis en cache.
 */
const CACHE = "ma-boucle-v4";
const SHELL = ["/", "/manifest.webmanifest", "/icons/appli-192.png",
  "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css",
  "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"];
const LEAFLET = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/";

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // Leaflet (version figée) : le cache d'abord
  if (url.href.startsWith(LEAFLET)) {
    e.respondWith(caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
      return res;
    })));
    return;
  }
  if (url.origin !== location.origin) return;
  const page = req.mode === "navigate" && (url.pathname === "/" || url.pathname === "/index.html");   // la page, pas /lieux ouvert à la main
  const shell = page || url.pathname === "/manifest.webmanifest" || url.pathname.startsWith("/icons/");
  if (!shell) return;   // /brouter, /lieux : toujours le réseau
  const key = page ? "/" : req;   // un lien partagé (/#b=…) ouvre la même page
  e.respondWith(fetch(req).then((res) => {
    if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(key, copy)); }
    return res;
  }).catch(() => caches.match(key)));
});
