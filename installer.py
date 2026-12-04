"""Installe ce dont Ma Boucle a besoin dans le dossier brouter/ : Java, BRouter et les cartes.

Usage : python installer.py [zone ...]     (par défaut : E0_N45 E0_N50)
Une zone couvre 5° x 5° : E0_N50 = 0 à 5° Est, 50 à 55° Nord. Liste : https://brouter.de/brouter/segments4/
Ce qui est déjà présent n'est pas retéléchargé.
"""
import hashlib
import json
import pathlib
import shutil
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
ZONES = sys.argv[1:] or ["E0_N45", "E0_N50"]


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


def unzip(archive, target):
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)
    archive.unlink()


def main():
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
