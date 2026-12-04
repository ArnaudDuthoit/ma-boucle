"""Ma Boucle : démarre BRouter (calcul d'itinéraire) et la page web, en local uniquement."""
import functools
import http.server
import pathlib
import shutil
import subprocess
import sys
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent
PORT, BROUTER_PORT = 8642, 17777
BR = ROOT / "brouter"


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")   # toujours la dernière version de la page
        super().end_headers()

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
