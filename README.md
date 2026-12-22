# Ma Boucle

Générateur de boucles de course à pied, en local : on choisit un départ, une distance et un terrain, l'appli propose 3 boucles avec profil altimétrique et export GPX.

![Mode Libre : 3 boucles de 10 km notées sur 100, carte et profil altimétrique](docs/capture-libre.jpg)

![Mode Backyard : boucle de 6,71 km avec temps de course et de repos par heure](docs/capture-backyard.jpg)

- **Mode Libre** : de 2 à 42 km, terrain route, mixte ou trail, D+ visé.
- **Mode Backyard** : boucles de 6,706 km (100 miles / 24 h) à 2 % près, avec le temps de repos par heure selon l'allure.
- **Départs pratiques** (Backyard) : boucles au départ de parkings, stades ou aires de détente, avec toilettes et points d'eau quand OpenStreetMap les connaît.
- **Routes sûres** : évite les routes fréquentées ou rapides sans trottoir connu, et signale en rouge les tronçons à risque restants.
- **Course de nuit** : privilégie les rues de bourg, probablement éclairées, et affiche une estimation de l'éclairage de chaque boucle.
- **Départs proches** : si le départ choisi ne donne pas de bonne boucle, l'appli en cherche dans un rayon de 2 km.
- **Note d'adéquation** : chaque boucle proposée a une note sur 100 (verte dès 85, orange de 65 à 84, rouge en dessous) selon qu'elle colle
  à la demande (distance, D+ visé, terrain, routes à risque, éclairage, doublons), avec les écarts notables en clair.
- **Mes boucles** : favoris (renommables) et historique des boucles choisies, rouverts sans recalcul.
- **Sur téléphone** : appli installable sur l'écran d'accueil, carte plein écran avec un panneau qui glisse depuis le bas,
  GPX envoyé par le partage du téléphone (Garmin Connect, Strava…) et lien qui rouvre une boucle telle quelle.

## Installation (Windows)

Prérequis : Python 3.

1. Double-clic sur `installer.bat`. Il télécharge dans `brouter/` (environ 270 Mo) :
   Java 21 portable (Adoptium), BRouter 1.7.10 et les cartes `E0_N45` et `E0_N50`
   (0 à 5° Est, 45 à 55° Nord : de Lyon à Lille).
   Pour une autre région : `python installer.py E5_N45` ([liste des zones](https://brouter.de/brouter/segments4/)).
2. Facultatif mais conseillé : `installer.bat --lieux` télécharge l'extrait OpenStreetMap du Nord-Pas-de-Calais
   (Geofabrik, environ 245 Mo, empreinte vérifiée), installe la bibliothèque Python `osmium` si besoin et en tire
   `brouter/lieux.json` (2 Mo) : lampadaires, toilettes, points d'eau, aires de pique-nique, abris, parkings.
   Sans lui, l'appli interroge Overpass, souvent saturé. Relancer la même commande pour mettre à jour (une fois par mois).
   Autre région : `installer.bat --lieux picardie` ([liste](https://download.geofabrik.de/europe/france.html)).
3. Double-clic sur `lancer.bat` : l'appli s'ouvre sur http://localhost:8642/.
   Fermer la fenêtre noire arrête tout.

## En ligne (VPS)

**Essayer l'outil : [boucle.arnaudduthoit.fr](https://boucle.arnaudduthoit.fr)** (carte de calcul : 0 à 5° Est, 45 à 55° Nord, de Lyon à Lille).

L'appli tourne dans un conteneur Docker derrière Traefik (`Dockerfile`), en accès libre avec des limites par visiteur.
Marche à suivre : [deploiement/DEPLOIEMENT.md](deploiement/DEPLOIEMENT.md).

## Fonctionnement

| Fichier | Rôle |
|---|---|
| `index.html` | Toute l'appli (carte Leaflet, génération des boucles, profil, GPX) |
| `serveur.py` | Sert la page, lance BRouter (127.0.0.1:17777) et le relaie sur `/brouter` ; lieux OSM sur `/lieux` |
| `manifest.webmanifest`, `sw.js`, `icons/` | Appli installable (PWA) : nom, icônes, copie de la page pour l'ouvrir hors réseau |
| `profils/` | Profils de routage adaptés à la course (route, mixte, trail) |
| `installer.py` | Télécharge Java, BRouter et les cartes ; `--lieux` : extrait OSM et lieux utiles |
| `lieux.py` | Tire d'un extrait OSM les lampadaires, toilettes, points d'eau… (`brouter/lieux.json`, servi sur `/lieux`) |

Pour chaque génération, l'appli place des points de passage en cercle ou en triangle dans plusieurs directions, demande l'itinéraire à BRouter, retire les culs-de-sac, recalibre la taille jusqu'à la bonne distance, puis garde les 3 meilleures boucles différentes.

Prochaines améliorations : voir [ROADMAP.md](ROADMAP.md).

Services externes utilisés par la page : fonds de carte IGN et OpenStreetMap, recherche d'adresse IGN (Géoplateforme) complétée par Photon (OpenStreetMap) pour les lieux nommés, BD TOPO IGN et Overpass (OpenStreetMap) pour les départs pratiques.

Données cartographiques © OpenStreetMap contributors (ODbL). Routage : [BRouter](https://github.com/abrensch/brouter).
