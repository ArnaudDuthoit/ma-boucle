"""Ma Boucle : démarre BRouter (calcul d'itinéraire) et sert la page web.

Sur le PC : `python serveur.py --ouvrir` (lancer.bat), tout en local sur 127.0.0.1.
En conteneur (Dockerfile) : la configuration vient des variables d'environnement ci-dessous.

La page n'appelle jamais BRouter directement : elle passe par /brouter, que ce serveur relaie
vers BRouter, qui n'écoute que sur 127.0.0.1. C'est ce qui permet de l'utiliser depuis un téléphone.

Le relais n'accepte que les demandes que la page sait faire (clean_query) et, en ligne, limite les calculs
de chaque visiteur (Limiter) : l'outil peut être ouvert au public sans qu'un seul visiteur occupe tout le serveur.
"""
import bisect
import functools
import http.server
import ipaddress
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent
DATA = pathlib.Path(os.environ.get("MA_BOUCLE_DATA", ROOT / "brouter"))   # java/, app/, segments4/, lieux.json
HOST = os.environ.get("MA_BOUCLE_HOST", "127.0.0.1")    # 0.0.0.0 dans le conteneur
PORT = int(os.environ.get("MA_BOUCLE_PORT", "8642"))
BROUTER_PORT = int(os.environ.get("BROUTER_PORT", "17777"))
BROUTER_MEM = os.environ.get("BROUTER_MEM", "512m")
# "1" derrière Traefik : l'adresse du visiteur est lue dans X-Forwarded-For et le quota par visiteur s'applique
PROXY = os.environ.get("MA_BOUCLE_PROXY", "") == "1"
LIEUX = DATA / "lieux.json"   # produit par lieux.py à partir d'un extrait OpenStreetMap régional
_lieux = {"mtime": None, "data": None}
_lieux_lock = threading.Lock()   # une seule relecture à la fois, même si cent demandes arrivent ensemble
LAMP_LAT, POI_LAT = (lambda p: p[0]), (lambda p: p["p"][0])


def band(items, lat, south, north):
    """Les éléments (rangés par latitude) situés entre deux latitudes."""
    return items[bisect.bisect_left(items, south, key=lat):bisect.bisect_right(items, north, key=lat)]


def lieux():
    """Lieux OSM (lampadaires, toilettes, eau…), relus si le fichier a changé ; None s'il n'existe pas."""
    try:
        m = LIEUX.stat().st_mtime
    except OSError:
        return None
    if _lieux["mtime"] != m:
        with _lieux_lock:
            if _lieux["mtime"] != m:   # relu entre-temps par la demande précédente
                try:
                    data = json.loads(LIEUX.read_text(encoding="utf-8"))
                except (OSError, ValueError):   # en cours de réécriture (mise à jour mensuelle) : on garde l'ancien
                    return _lieux["data"]
                data["lamps"].sort(key=LAMP_LAT)   # rangés par latitude : une zone se trouve sans tout parcourir
                data["pois"].sort(key=POI_LAT)
                _lieux.update(mtime=m, data=data)
    return _lieux["data"]


# ---------- Demandes acceptées par /brouter ----------
PROFILES = {"course-route", "course-mixte", "course-trail"}
MAX_POINTS = 6            # la page en envoie 4 ou 5
MAX_KM = 100              # longueur à vol d'oiseau de point en point ; la page s'arrête à des boucles de 42 km
MAX_BBOX = (0.25, 0.35)   # degrés (latitude, longitude) pour /lieux ; la page demande au plus 16 km de côté


def km_between(a, b):
    """Distance à vol d'oiseau entre deux points (lon, lat), en km."""
    (lo1, la1), (lo2, la2) = ((math.radians(v) for v in p) for p in (a, b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1, h)))


def clean_query(query):
    """Réécrit une demande à BRouter avec les seuls paramètres connus ; ValueError si elle sort du cadre de la page."""
    q = dict(urllib.parse.parse_qsl(query, max_num_fields=10))
    if q.get("profile") not in PROFILES:
        raise ValueError("profil inconnu")
    pts = []
    for part in q.get("lonlats", "").split("|"):
        lon, lat = (float(x) for x in part.split(","))
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):   # écarte aussi nan et inf
            raise ValueError("coordonnees invalides")
        pts.append((lon, lat))
    if not 2 <= len(pts) <= MAX_POINTS:
        raise ValueError("nombre de points invalide")
    if sum(km_between(a, b) for a, b in zip(pts, pts[1:])) > MAX_KM:
        raise ValueError("parcours trop long")
    out = {"lonlats": "|".join(f"{lon:.6f},{lat:.6f}" for lon, lat in pts), "profile": q["profile"],
           "alternativeidx": "0", "format": "geojson"}
    for k in ("profile:avoid_risk", "profile:night"):
        if k in q:
            if q[k] not in ("0", "1"):
                raise ValueError("option invalide")
            out[k] = q[k]
    return urllib.parse.urlencode(out)


# ---------- Limites par visiteur ----------
class Limiter:
    """Partage BRouter entre les visiteurs.

    - Calculs simultanés : `per_ip` par visiteur (la page en lance 4), `total` en tout. BRouter en accepte 8 et
      interrompt le plus ancien au-delà : on reste en dessous, les suivants attendent leur tour.
      Une place libérée va d'abord au visiteur qui en occupe le moins : un nouveau venu ne reste pas derrière
      ceux qui en tiennent déjà plusieurs.
    - Quota : `burst` demandes d'avance par visiteur, puis `rate` par seconde. Une recherche en fait au pire
      environ 750, la plupart bien moins : l'usage normal ne l'atteint pas, un robot si.
    """
    def __init__(self, per_ip=4, total=6, burst=1500, rate=5, wait=5, queue=12, quota=True):
        self.per_ip, self.total, self.burst, self.rate = per_ip, total, burst, rate
        self.wait, self.queue, self.quota = wait, queue, quota
        self.cond = threading.Condition()
        self.running = {}   # visiteur -> calculs en cours
        self.waiting = {}   # visiteur -> demandes qui attendent une place
        self.left = {}      # visiteur -> (demandes restantes, heure du dernier décompte)

    def spend(self, ip):
        """Décompte une demande ; False si le quota du visiteur est épuisé."""
        if not self.quota:
            return True
        with self.cond:
            now = time.monotonic()
            if len(self.left) > 5000:   # oublie ceux dont le quota est revenu au maximum
                self.left = {k: v for k, v in self.left.items() if v[0] + (now - v[1]) * self.rate < self.burst}
            n, t = self.left.get(ip, (self.burst, now))
            n = min(self.burst, n + (now - t) * self.rate)
            self.left[ip] = (n - 1 if n >= 1 else n, now)
            return n >= 1

    def acquire(self, ip):
        """Attend une place de calcul ; False si aucune ne se libère à temps ou si le visiteur en attend déjà trop."""
        def free():
            mine = self.running.get(ip, 0)
            return (mine < self.per_ip and sum(self.running.values()) < self.total
                    and all(mine <= self.running.get(other, 0) for other in self.waiting))
        with self.cond:
            if self.waiting.get(ip, 0) >= self.queue:
                return False
            self.waiting[ip] = self.waiting.get(ip, 0) + 1
            ok = self.cond.wait_for(free, self.wait)
            self.waiting[ip] -= 1
            if not self.waiting[ip]:
                del self.waiting[ip]
            self.cond.notify_all()   # la file a changé : un autre a peut-être maintenant son tour
            if not ok:
                return False
            self.running[ip] = self.running.get(ip, 0) + 1
            return True

    def release(self, ip):
        with self.cond:
            self.running[ip] -= 1
            if not self.running[ip]:
                del self.running[ip]
            self.cond.notify_all()


limiter = Limiter(quota=PROXY)
# /lieux a sa propre file, pour ne pas prendre les places des calculs.
# L'attente reste sous les 4 s au bout desquelles la page abandonne ; le quota, lui, est décompté par `limiter`.
lieux_limiter = Limiter(per_ip=1, total=2, wait=3, queue=4, quota=False)


_warned = []   # avertissement donné une seule fois


def visitor(peer, forwarded):
    """Identifiant du visiteur : son adresse IP (son réseau /64 en IPv6, où chacun dispose de milliards d'adresses)."""
    # La dernière adresse est celle que Traefik a vue lui-même ; les précédentes peuvent être inventées
    ip = forwarded.split(",")[-1].strip() if PROXY and forwarded else peer
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return peer
    if PROXY and forwarded and a.is_private and not _warned:
        _warned.append(True)
        print("ATTENTION : Traefik transmet une adresse interne, les visiteurs partagent le meme quota", flush=True)
    if a.version == 6:
        return str(a.ipv4_mapped or ipaddress.ip_network((a, 64), strict=False))
    return str(a)


class Server(http.server.ThreadingHTTPServer):
    """Serveur web qui refuse les connexions au-delà de MAX_CONN, pour que des connexions muettes ne l'épuisent pas."""
    MAX_CONN = 128
    request_queue_size = 64   # connexions en attente d'être prises (5 par défaut, trop peu pour un afflux)
    daemon_threads = True

    def __init__(self, *args, **kw):
        self.slots = threading.BoundedSemaphore(self.MAX_CONN)
        super().__init__(*args, **kw)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


PUBLIC = {"/", "/index.html", "/favicon.ico", "/manifest.webmanifest", "/sw.js"}   # appli installable (PWA)
ICON = re.compile(r"/icons/[a-z0-9-]+\.png")


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json", ".js": "text/javascript"}
    timeout = 20   # secondes : une connexion qui n'envoie rien est fermée
    server_version, sys_version = "MaBoucle", ""   # ne pas annoncer les versions installées

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")   # toujours la dernière version de la page
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")   # pas d'affichage dans le cadre d'un autre site
        self.send_header("Content-Security-Policy", "frame-ancestors 'self'; object-src 'none'; base-uri 'self'")
        if PROXY:   # en ligne, derrière Traefik : toujours en HTTPS
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        super().end_headers()

    def log_message(self, *args):
        pass

    def send_json(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_text(self, code, text):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def public_path(self, path):
        """Vrai pour les seuls fichiers publics ; rien d'autre n'est servi (ni le code, ni les données brutes)."""
        if path not in PUBLIC and not ICON.fullmatch(path):
            self.send_error(404)
            return False
        self.path = path   # le chemin contrôlé est exactement celui qui est servi
        return True

    def do_HEAD(self):
        if self.public_path(urllib.parse.urlsplit(self.path).path):
            super().do_HEAD()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path in ("/brouter", "/lieux"):
            ip = visitor(self.client_address[0], self.headers.get("X-Forwarded-For"))
            if not limiter.spend(ip):   # 429 : la page arrête sa recherche et le dit au visiteur
                return self.send_text(429, "Trop de demandes : reessaie dans quelques minutes")
            return self.relay_brouter(url.query, ip) if url.path == "/brouter" else self.serve_lieux(url.query, ip)
        if self.public_path(url.path):
            super().do_GET()

    def relay_brouter(self, query, ip):
        try:
            query = clean_query(query)
        except ValueError:
            return self.send_text(400, "Demande refusee")
        if not limiter.acquire(ip):   # 503 : la page passe à la direction suivante
            return self.send_text(503, "Serveur occupe")
        try:
            code, ctype, body = self.ask_brouter(query)
        finally:
            limiter.release(ip)
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    @staticmethod
    def ask_brouter(query):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{BROUTER_PORT}/brouter?{query}", timeout=30) as r:
                return r.status, r.headers.get("Content-Type", "application/json"), r.read()
        except urllib.error.HTTPError as e:   # BRouter répond 400/500 avec un message texte : on le transmet
            return e.code, "text/plain; charset=utf-8", e.read()
        except OSError:
            return 502, "text/plain; charset=utf-8", b"BRouter ne repond pas"

    def serve_lieux(self, query, ip):
        # /lieux?bbox=sud,ouest,nord,est&types=lamp,toilets,... : lieux de la zone, au format JSON
        data = lieux()
        if data is None:
            self.send_error(404, "lieux.json absent : lance installer.bat --lieux")
            return
        q = urllib.parse.parse_qs(query)
        try:
            s, w, n, e = (float(x) for x in q["bbox"][0].split(","))
        except (KeyError, ValueError):
            self.send_error(400, "bbox=sud,ouest,nord,est attendu")
            return
        if not (0 <= n - s <= MAX_BBOX[0] and 0 <= e - w <= MAX_BBOX[1]):   # écarte aussi nan et inf
            self.send_error(400, "zone trop grande")
            return
        types = set(q.get("types", ["lamp,toilets,drinking_water,shelter,picnic,parking"])[0].split(","))
        if not lieux_limiter.acquire(ip):   # 503 : la page se rabat sur Overpass
            return self.send_text(503, "Serveur occupe")
        try:
            body = json.dumps({
                "date": data.get("date"),
                "lamps": [p for p in band(data["lamps"], LAMP_LAT, s, n) if w <= p[1] <= e] if "lamp" in types else [],
                "pois": [p for p in band(data["pois"], POI_LAT, s, n) if p["k"] in types and w <= p["p"][1] <= e],
            }, separators=(",", ":")).encode("utf-8")
        finally:
            lieux_limiter.release(ip)
        self.send_json(200, body)


def find_java():
    """Java portable de installer.py (PC), sinon celui du système (conteneur)."""
    local = next((DATA / "java").glob("*/bin/java.exe"), None) or next((DATA / "java").glob("*/bin/java"), None)
    return str(local) if local else shutil.which("java")


def main():
    java = find_java()
    jar = next((DATA / "app").glob("brouter-*/brouter-*-all.jar"), None)
    if not java or not jar:
        sys.exit("BRouter ou Java introuvable : lance d'abord installer.bat.")
    if not list((DATA / "segments4").glob("*.rd5")):
        sys.exit(f"Aucune carte dans {DATA / 'segments4'} : lance installer.bat (ou télécharge les fichiers .rd5).")
    for brf in (ROOT / "profils").glob("*.brf"):   # profils de course à jour
        shutil.copy(brf, jar.parent / "profiles2" / brf.name)
    web = Server((HOST, PORT), functools.partial(Handler, directory=str(ROOT)))
    (DATA / "custom").mkdir(exist_ok=True)
    lieux()   # lu dès le démarrage, pas à la première demande
    proc = subprocess.Popen(
        [java, f"-Xmx{BROUTER_MEM}", "-DmaxRunningTime=8", "-cp", str(jar), "btools.server.RouteServer",
         str(DATA / "segments4"), str(jar.parent / "profiles2"), str(DATA / "custom"),
         str(BROUTER_PORT), "8", "127.0.0.1"], cwd=str(DATA),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Ma Boucle tourne sur http://localhost:{PORT}/  (ferme cette fenetre pour l'arreter)", flush=True)
    if "--ouvrir" in sys.argv:
        webbrowser.open(f"http://localhost:{PORT}/")
    try:
        web.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
