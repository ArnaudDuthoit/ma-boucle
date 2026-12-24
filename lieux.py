"""Extrait d'un fichier OpenStreetMap régional (.osm.pbf) les lieux utiles à Ma Boucle.

Usage : python lieux.py brouter/osm/nord-pas-de-calais-latest.osm.pbf [sortie.json]
Produit brouter/lieux.json (ou le fichier indiqué) : lampadaires, toilettes, points d'eau, aires de pique-nique, abris et parkings.
Remplace Overpass (serveurs publics souvent saturés) : serveur.py sert ce fichier à la page.
"""
import json
import math
import pathlib
import sys
import time

import osmium

OUT = pathlib.Path(__file__).resolve().parent / "brouter" / "lieux.json"
BAD_ACCESS = {"private", "no", "customers", "permissive_no"}
BAD_PARKING = {"street_side", "lane", "underground", "multi-storey", "rooftop"}


def kind_of(tags):
    """Type de lieu retenu, ou None."""
    if tags.get("highway") == "street_lamp":
        return "lamp"
    a = tags.get("amenity")
    if a in ("toilets", "drinking_water", "shelter"):
        return a
    if a == "water_point":
        return "drinking_water"
    if tags.get("tourism") == "picnic_site" or tags.get("leisure") == "picnic_table":
        return "picnic"
    if a == "parking" and tags.get("access") not in BAD_ACCESS and tags.get("parking") not in BAD_PARKING:
        return "parking"
    return None


class Collector(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.lamps, self.pois = [], []

    def keep(self, tags, lat, lon, area=0.0):
        k = kind_of(tags)
        if not k:
            return
        if k == "lamp":
            self.lamps.append((round(lat, 6), round(lon, 6)))
            return
        cap = tags.get("capacity", "")
        self.pois.append({"k": k, "p": [round(lat, 6), round(lon, 6)], "n": tags.get("name") or None,
                          "c": int(cap) if cap.isdecimal() and len(cap) < 7 else None, "f": tags.get("fee") == "yes",
                          "a": round(area)})

    def node(self, n):
        if n.tags and n.location.valid():
            self.keep(n.tags, n.location.lat, n.location.lon)

    def way(self, w):
        if not w.tags or not kind_of(w.tags):
            return
        pts = [(nd.lat, nd.lon) for nd in w.nodes if nd.location.valid()]
        if len(pts) < 2:
            return
        lat = sum(p[0] for p in pts) / len(pts)
        lon = sum(p[1] for p in pts) / len(pts)
        area = 0.0
        if len(pts) > 3 and pts[0] == pts[-1]:   # surface fermée (m², approximation locale)
            kx, ky = 111320 * math.cos(math.radians(lat)), 110540
            area = abs(sum(pts[i][1] * kx * pts[i + 1][0] * ky - pts[i + 1][1] * kx * pts[i][0] * ky
                           for i in range(len(pts) - 1))) / 2
        self.keep(w.tags, lat, lon, area)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    t = time.time()
    c = Collector()
    c.apply_file(sys.argv[1], locations=True, idx="flex_mem")
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    out.write_text(json.dumps({"source": pathlib.Path(sys.argv[1]).name, "date": time.strftime("%Y-%m-%d"),
                               "lamps": c.lamps, "pois": c.pois}, separators=(",", ":")), encoding="utf-8")
    kinds = {}
    for p in c.pois:
        kinds[p["k"]] = kinds.get(p["k"], 0) + 1
    print(f"{len(c.lamps)} lampadaires, {kinds} -> {out} ({out.stat().st_size / 1e6:.1f} Mo, {time.time() - t:.0f} s)")


if __name__ == "__main__":
    main()
