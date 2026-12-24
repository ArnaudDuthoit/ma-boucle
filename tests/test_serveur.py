"""Protections de serveur.py (sans BRouter ni cartes) : python -m unittest discover tests"""
import functools
import http.client
import json
import pathlib
import random
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import serveur

OK = "lonlats=4.0696,50.0505|4.04,49.99|4.0696,50.0505&profile=course-mixte&alternativeidx=0&format=geojson"


class Demandes(unittest.TestCase):
    def test_demande_de_la_page_acceptee(self):
        q = serveur.clean_query(OK + "&profile:avoid_risk=1&profile:night=0")
        self.assertIn("profile=course-mixte", q)
        self.assertIn("profile%3Aavoid_risk=1", q)

    def test_boucle_de_42_km_acceptee(self):   # triangle le plus étiré que la page puisse demander
        serveur.clean_query("lonlats=3,50|3.3,50|3.15,50.2|3,50&profile=course-route")

    def test_parametres_inconnus_retires(self):
        self.assertNotIn("nogos", serveur.clean_query(OK + "&nogos=1,2,3&engineMode=2"))

    def test_demandes_refusees(self):
        for q in ("", OK.replace("course-mixte", "../../etc/passwd"), OK.replace("course-mixte", "trekking"),
                  "lonlats=1,46|4,54&profile=course-route", "lonlats=4,50&profile=course-route",
                  "lonlats=nan,50|4,50&profile=course-route", "lonlats=a,b|4,50&profile=course-route",
                  "lonlats=" + "|".join(["4,50"] * 7) + "&profile=course-route", OK + "&profile:night=9"):
            with self.subTest(q), self.assertRaises(ValueError):
                serveur.clean_query(q)


class Limites(unittest.TestCase):
    def test_quota_par_visiteur(self):
        lim = serveur.Limiter(burst=3, rate=0)
        self.assertEqual([lim.spend("a") for _ in range(5)], [True] * 3 + [False] * 2)
        self.assertTrue(lim.spend("b"))

    def test_quota_se_recharge(self):
        lim = serveur.Limiter(burst=1, rate=50)
        self.assertTrue(lim.spend("a"))
        self.assertFalse(lim.spend("a"))
        time.sleep(0.05)
        self.assertTrue(lim.spend("a"))

    def test_un_visiteur_laisse_de_la_place(self):
        lim = serveur.Limiter(per_ip=2, total=3, wait=0.05)
        self.assertEqual([lim.acquire("a") for _ in range(3)], [True, True, False])
        self.assertTrue(lim.acquire("b"))
        self.assertFalse(lim.acquire("c"))   # total atteint
        lim.release("a")
        self.assertTrue(lim.acquire("c"))

    def test_la_place_libre_va_au_moins_servi(self):
        lim = serveur.Limiter(per_ip=4, total=2, wait=1)
        self.assertTrue(lim.acquire("a") and lim.acquire("a"))
        got = {}
        ask = lambda ip: threading.Thread(target=lambda: got.setdefault(ip, lim.acquire(ip)))
        threads = [ask("a"), ask("nouveau")]   # « a » demande le premier
        for t in threads:
            t.start()
            time.sleep(0.1)
        lim.release("a")
        threads[1].join(0.5)
        self.assertIs(got.get("nouveau"), True)
        self.assertNotIn("a", got)
        lim.release("nouveau")
        threads[0].join()
        self.assertIs(got["a"], True)

    def test_adresse_du_visiteur(self):
        with mock.patch.object(serveur, "PROXY", True):
            self.assertEqual(serveur.visitor("172.18.0.2", "1.1.1.1, 8.8.8.8"), "8.8.8.8")   # la première est inventée
            self.assertEqual(serveur.visitor("172.18.0.2", "2a01:db8:1:2::1"), serveur.visitor("x", "2a01:db8:1:2:9::5"))
        self.assertEqual(serveur.visitor("127.0.0.1", "8.8.8.8"), "127.0.0.1")   # sans Traefik, en-tête ignoré


class Serveur(unittest.TestCase):
    def setUp(self):
        self.web = serveur.Server(("127.0.0.1", 0), functools.partial(serveur.Handler, directory=str(serveur.ROOT)))
        threading.Thread(target=self.web.serve_forever, daemon=True).start()
        self.addCleanup(self.web.server_close)
        self.addCleanup(self.web.shutdown)

    def ask(self, path, method="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.web.server_port, timeout=5)
        c.request(method, path)
        r = c.getresponse()
        return r.status, r.read()

    def test_page_servie(self):
        for path in ("/", "/index.html", "/sw.js", "/manifest.webmanifest", "/icons/appli-192.png"):
            self.assertEqual(self.ask(path)[0], 200, path)

    def test_en_tetes_de_protection(self):
        c = http.client.HTTPConnection("127.0.0.1", self.web.server_port, timeout=5)
        c.request("GET", "/")
        r = c.getresponse()
        r.read()
        self.assertEqual(r.getheader("X-Content-Type-Options"), "nosniff")
        self.assertIn("frame-ancestors 'self'", r.getheader("Content-Security-Policy"))
        self.assertEqual(r.getheader("Server"), "MaBoucle ")

    def test_code_jamais_servi(self):
        for path in ("/serveur.py", "/index.html/../serveur.py", "/index.html/%2e%2e/profils/", "/profils/",
                     "/index.htmlx", "/icons/", "/icons/../serveur.py"):
            for method in ("GET", "HEAD"):
                self.assertEqual(self.ask(path, method)[0], 404, f"{method} {path}")
        self.assertNotIn(b"Directory listing", self.ask("//profils/")[1])

    def test_quota_repond_429(self):
        with mock.patch.object(serveur, "limiter", serveur.Limiter(burst=1, rate=0)), \
             mock.patch.object(serveur.Handler, "ask_brouter", staticmethod(lambda q: (200, "application/json", b"{}"))):
            self.assertEqual(self.ask("/brouter?" + OK)[0], 200)
            self.assertEqual(self.ask("/brouter?" + OK)[0], 429)

    def test_place_rendue_apres_un_calcul(self):
        with mock.patch.object(serveur, "limiter", serveur.Limiter(per_ip=1, total=1, wait=0.1)), \
             mock.patch.object(serveur.Handler, "ask_brouter", staticmethod(lambda q: (200, "application/json", b"{}"))):
            self.assertEqual([self.ask("/brouter?" + OK)[0] for _ in range(3)], [200] * 3)

    def test_lieux_en_file_d_attente(self):
        path = "/lieux?bbox=49.9,3.9,50.1,4.1&types=lamp"
        lim = serveur.Limiter(per_ip=1, total=2, wait=0.1)
        with mock.patch.object(serveur, "lieux", lambda: {"date": "", "lamps": [[50, 4]], "pois": []}), \
             mock.patch.object(serveur, "lieux_limiter", lim):
            self.assertEqual([self.ask(path)[0] for _ in range(3)], [200] * 3)   # la place est rendue
            lim.acquire("127.0.0.1")
            self.assertEqual(self.ask(path)[0], 503)
            self.assertEqual(self.ask("/")[0], 200)

    def test_lieux_de_la_zone(self):   # même résultat qu'en parcourant tout le fichier, bords compris
        rnd = random.Random(1)
        pt = lambda: [round(50 + rnd.random() / 2, 2), round(3 + rnd.random() / 2, 2)]
        lamps, pois = [pt() for _ in range(2000)], [{"k": rnd.choice(["parking", "toilets"]), "p": pt()} for _ in range(2000)]
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "lieux.json"
            path.write_text(json.dumps({"date": "x", "lamps": lamps, "pois": pois}), encoding="utf-8")
            with mock.patch.object(serveur, "LIEUX", path), mock.patch.dict(serveur._lieux, mtime=None, data=None):
                code, body = self.ask("/lieux?bbox=50.1,3.1,50.25,3.3&types=lamp,toilets")
        inside = lambda p: 50.1 <= p[0] <= 50.25 and 3.1 <= p[1] <= 3.3
        got = json.loads(body)
        self.assertEqual(code, 200)
        self.assertCountEqual(got["lamps"], [p for p in lamps if inside(p)])
        self.assertCountEqual(got["pois"], [p for p in pois if p["k"] == "toilets" and inside(p["p"])])
        self.assertTrue(got["lamps"] and got["pois"])

    def test_zone_de_lieux_limitee(self):
        with mock.patch.object(serveur, "lieux", lambda: {"date": "", "lamps": [[50, 4]], "pois": []}):
            self.assertEqual(self.ask("/lieux?bbox=49.9,3.9,50.1,4.1&types=lamp")[0], 200)
            for bbox in ("-90,-180,90,180", "nan,1,2,3"):
                self.assertEqual(self.ask("/lieux?types=lamp&bbox=" + bbox)[0], 400)


if __name__ == "__main__":
    unittest.main()
