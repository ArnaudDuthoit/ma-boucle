"""Ma Boucle : démarre BRouter (calcul d'itinéraire) et la page web, en local uniquement."""
import functools
import http.server
import json
import pathlib
import shutil
import subprocess
import sys
import urllib.parse
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent
PORT, BROUTER_PORT = 8642, 17777
BR = ROOT / "brouter"


LIEUX = BR / "lieux.json"   # produit par lieux.py à partir d'un extrait OpenStreetMap régional
_lieux = {"mtime": None, "data": None}


def lieux():
    """Lieux OSM (lampadaires, toilettes, eau…), relus si le fichier a changé ; None s'il n'existe pas."""
    try:
        m = LIEUX.stat().st_mtime
    except OSError:
        return None
    if _lieux["mtime"] != m:
        _lieux.update(mtime=m, data=json.loads(LIEUX.read_text(encoding="utf-8")))
    return _lieux["data"]


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")   # toujours la dernière version de la page
        super().end_headers()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path != "/lieux":
            return super().do_GET()
        # /lieux?bbox=sud,ouest,nord,est&types=lamp,toilets,... : lieux de la zone, au format JSON
        data = lieux()
        if data is None:
            self.send_error(404, "lieux.json absent : lance installer.bat --lieux")
            return
        q = urllib.parse.parse_qs(url.query)
        try:
            s, w, n, e = (float(x) for x in q["bbox"][0].split(","))
        except (KeyError, ValueError):
            self.send_error(400, "bbox=sud,ouest,nord,est attendu")
            return
        types = set(q.get("types", ["lamp,toilets,drinking_water,shelter,picnic,parking"])[0].split(","))
        inside = lambda p: s <= p[0] <= n and w <= p[1] <= e
        body = json.dumps({
            "date": data.get("date"),
            "lamps": [p for p in data["lamps"] if inside(p)] if "lamp" in types else [],
            "pois": [p for p in data["pois"] if p["k"] in types and inside(p["p"])],
        }, separators=(",", ":")).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    java = next((BR / "java").glob("*/bin/java.exe"), None)
    jar = next((BR / "app").glob("brouter-*/brouter-*-all.jar"), None)
    if not java or not jar:
        sys.exit("BRouter ou Java introuvable : lance d'abord installer.bat.")
    for brf in (ROOT / "profils").glob("*.brf"):   # profils de course à jour
        shutil.copy(brf, jar.parent / "profiles2" / brf.name)
    web = http.server.ThreadingHTTPServer(
        ("127.0.0.1", PORT), functools.partial(Handler, directory=str(ROOT)))
    (BR / "custom").mkdir(exist_ok=True)
    proc = subprocess.Popen(
        [str(java), "-Xmx512m", "-DmaxRunningTime=8", "-cp", str(jar), "btools.server.RouteServer",
         str(BR / "segments4"), str(jar.parent / "profiles2"), str(BR / "custom"),
         str(BROUTER_PORT), "8", "127.0.0.1"], cwd=str(BR),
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
