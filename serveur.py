"""Ma Boucle : démarre BRouter (calcul d'itinéraire) et sert la page web.

Sur le PC : `python serveur.py --ouvrir` (lancer.bat), tout en local sur 127.0.0.1.
En conteneur (Dockerfile) : la configuration vient des variables d'environnement ci-dessous.

La page n'appelle jamais BRouter directement : elle passe par /brouter, que ce serveur relaie
vers BRouter, qui n'écoute que sur 127.0.0.1. C'est ce qui permet de l'utiliser depuis un téléphone.
"""
import functools
import http.server
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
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
LIEUX = DATA / "lieux.json"   # produit par lieux.py à partir d'un extrait OpenStreetMap régional
_lieux = {"mtime": None, "data": None}


def lieux():
    """Lieux OSM (lampadaires, toilettes, eau…), relus si le fichier a changé ; None s'il n'existe pas."""
    try:
        m = LIEUX.stat().st_mtime
    except OSError:
        return None
    if _lieux["mtime"] != m:
        try:
            data = json.loads(LIEUX.read_text(encoding="utf-8"))
        except (OSError, ValueError):   # fichier en cours de réécriture (mise à jour mensuelle) : on garde l'ancien
            return _lieux["data"]
        _lieux.update(mtime=m, data=data)
    return _lieux["data"]


PUBLIC = {"/", "/favicon.ico", "/manifest.webmanifest", "/sw.js"}   # appli installable (PWA)
ICON = re.compile(r"/icons/[a-z0-9-]+\.png")


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json", ".js": "text/javascript"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")   # toujours la dernière version de la page
        super().end_headers()

    def log_message(self, *args):
        pass

    def send_json(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path == "/brouter":
            return self.relay_brouter(url.query)
        if url.path == "/lieux":
            return self.serve_lieux(url.query)
        if url.path in PUBLIC or url.path.startswith("/index.html") or ICON.fullmatch(url.path):
            return super().do_GET()
        self.send_error(404)   # rien d'autre n'est servi (ni le code, ni les données brutes)

    def relay_brouter(self, query):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{BROUTER_PORT}/brouter?{query}", timeout=30) as r:
                body, code, ctype = r.read(), r.status, r.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as e:   # BRouter répond 400/500 avec un message texte : on le transmet
            body, code, ctype = e.read(), e.code, "text/plain; charset=utf-8"
        except OSError:
            body, code, ctype = b"BRouter ne repond pas", 502, "text/plain; charset=utf-8"
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_lieux(self, query):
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
        types = set(q.get("types", ["lamp,toilets,drinking_water,shelter,picnic,parking"])[0].split(","))
        inside = lambda p: s <= p[0] <= n and w <= p[1] <= e
        self.send_json(200, json.dumps({
            "date": data.get("date"),
            "lamps": [p for p in data["lamps"] if inside(p)] if "lamp" in types else [],
            "pois": [p for p in data["pois"] if p["k"] in types and inside(p["p"])],
        }, separators=(",", ":")).encode("utf-8"))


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
    web = http.server.ThreadingHTTPServer((HOST, PORT), functools.partial(Handler, directory=str(ROOT)))
    (DATA / "custom").mkdir(exist_ok=True)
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
