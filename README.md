# Ma Boucle

Générateur de boucles de course à pied, en local : on choisit un départ, une distance et un terrain, l'appli propose 3 boucles avec profil altimétrique et export GPX.

- **Mode Libre** : de 2 à 42 km, terrain route, mixte ou trail, D+ visé.
- **Mode Backyard** : boucles de 6,706 km (100 miles / 24 h) à 2 % près, avec le temps de repos par heure selon l'allure.
- **Départs pratiques** (Backyard) : boucles au départ de parkings, stades ou aires de détente, avec toilettes et points d'eau quand OpenStreetMap les connaît.
- **Routes sûres** : évite les routes fréquentées ou rapides sans trottoir connu, et signale en rouge les tronçons à risque restants.
- **Course de nuit** : privilégie les rues de bourg, probablement éclairées, et affiche une estimation de l'éclairage de chaque boucle.
- **Départs proches** : si le départ choisi ne donne pas de bonne boucle, l'appli en cherche dans un rayon de 2 km.

## Installation (Windows)

Prérequis : Python 3.

1. Double-clic sur `installer.bat`. Il télécharge dans `brouter/` (environ 270 Mo) :
   Java 21 portable (Adoptium), BRouter 1.7.10 et les cartes `E0_N45` et `E0_N50`
   (0 à 5° Est, 45 à 55° Nord : de Lyon à Lille).
   Pour une autre région : `python installer.py E5_N45` ([liste des zones](https://brouter.de/brouter/segments4/)).
2. Double-clic sur `lancer.bat` : l'appli s'ouvre sur http://localhost:8642/.
   Fermer la fenêtre noire arrête tout.

## Fonctionnement

| Fichier | Rôle |
|---|---|
| `index.html` | Toute l'appli (carte Leaflet, génération des boucles, profil, GPX) |
| `serveur.py` | Sert la page et lance BRouter sur 127.0.0.1:17777 |
| `profils/` | Profils de routage adaptés à la course (route, mixte, trail) |
| `installer.py` | Télécharge Java, BRouter et les cartes |

Pour chaque génération, l'appli place des points de passage en cercle ou en triangle dans plusieurs directions, demande l'itinéraire à BRouter, retire les culs-de-sac, recalibre la taille jusqu'à la bonne distance, puis garde les 3 meilleures boucles différentes.

Prochaines améliorations : voir [ROADMAP.md](ROADMAP.md).

Services externes utilisés par la page : fonds de carte IGN et OpenStreetMap, recherche d'adresse IGN (Géoplateforme) complétée par Photon (OpenStreetMap) pour les lieux nommés, BD TOPO IGN et Overpass (OpenStreetMap) pour les départs pratiques.

Données cartographiques © OpenStreetMap contributors (ODbL). Routage : [BRouter](https://github.com/abrensch/brouter).
