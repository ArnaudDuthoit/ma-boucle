"""Installe ce dont Ma Boucle a besoin dans le dossier brouter/ : Java, BRouter et les cartes.

Usage : python installer.py [zone ...]     (par défaut : E0_N45 E0_N50)
Une zone couvre 5° x 5° : E0_N50 = 0 à 5° Est, 50 à 55° Nord. Liste : https://brouter.de/brouter/segments4/
Ce qui est déjà présent n'est pas retéléchargé.

Lieux OSM (lampadaires, toilettes, points d'eau…) : python installer.py --lieux [région Geofabrik]
(par défaut nord-pas-de-calais, environ 245 Mo ; liste : https://download.geofabrik.de/europe/france.html).
Retélécharge l'extrait à chaque fois : c'est aussi la commande de mise à jour (une fois par mois suffit).
"""
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
BR = ROOT / "brouter"
BROUTER_VERSION = "1.7.10"
BROUTER_URL = f"https://github.com/abrensch/brouter/releases/download/v{BROUTER_VERSION}/brouter-{BROUTER_VERSION}.zip"
BROUTER_SHA256 = "023fec3ba997758e8cd7ab9e1bae52e962af3f00b57683e3de86b84ffad01532"
JRE_API = "https://api.adoptium.net/v3/assets/latest/21/hotspot?os=windows&architecture=x64&image_type=jre"
SEGMENTS = "https://brouter.de/brouter/segments4/"
ARGS = [a for a in sys.argv[1:] if a != "--lieux"]
ZONES = ARGS if "--lieux" not in sys.argv and ARGS else ["E0_N45", "E0_N50"]
GEOFABRIK = "https://download.geofabrik.de/europe/france/{}-latest.osm.pbf"


def download(url, dest, sha256=None):
    print(f"  téléchargement de {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    h = hashlib.sha256()
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
    if sha256 and h.hexdigest() != sha256:
        tmp.unlink()
        sys.exit(f"Empreinte incorrecte pour {url} : fichier rejeté.")
    tmp.replace(dest)


def lieux(region):
    """Télécharge l'extrait OSM régional (empreinte MD5 vérifiée) et en tire brouter/lieux.json avec lieux.py."""
    url = GEOFABRIK.format(region)
    with urllib.request.urlopen(url + ".md5") as r:
        md5 = r.read().decode().split()[0]
    dest = BR / "osm" / f"{region}-latest.osm.pbf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Extrait OpenStreetMap {region}")
    print(f"  téléchargement de {url}")
    h = hashlib.md5()
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
    if h.hexdigest() != md5:
        tmp.unlink()
        sys.exit("Empreinte incorrecte pour l'extrait OSM : fichier rejeté.")
    tmp.replace(dest)
    try:
        import osmium  # noqa: F401
    except ImportError:
        print("  installation de la bibliothèque osmium (PyPI)")
        subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-q", "osmium"], check=True)
    subprocess.run([sys.executable, str(ROOT / "lieux.py"), str(dest)], check=True)


def unzip(archive, target):
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)
    archive.unlink()


def main():
    if "--lieux" in sys.argv:
        lieux(ARGS[0] if ARGS else "nord-pas-de-calais")
        return
    (BR / "dl").mkdir(parents=True, exist_ok=True)

    if not list((BR / "java").glob("*/bin/java.exe")):
        print("Java (Temurin 21, portable)")
        with urllib.request.urlopen(JRE_API) as r:
            asset = next(b for a in json.load(r) for b in [a["binary"]["package"]] if b["name"].endswith(".zip"))
        download(asset["link"], BR / "dl" / "jre.zip", asset["checksum"])
        unzip(BR / "dl" / "jre.zip", BR / "java")

    if not list((BR / "app").glob("brouter-*/brouter-*-all.jar")):
        print(f"BRouter {BROUTER_VERSION}")
        download(BROUTER_URL, BR / "dl" / "brouter.zip", BROUTER_SHA256)
        unzip(BR / "dl" / "brouter.zip", BR / "app")

    (BR / "segments4").mkdir(exist_ok=True)
    for zone in ZONES:
        dest = BR / "segments4" / f"{zone}.rd5"
        if not dest.exists():
            print(f"Carte {zone}")
            download(SEGMENTS + dest.name, dest)

    profiles = next((BR / "app").glob("brouter-*/profiles2"))
    for brf in (ROOT / "profils").glob("*.brf"):
        shutil.copy(brf, profiles / brf.name)
    print("Installation terminée. Lance lancer.bat.")


if __name__ == "__main__":
    main()
