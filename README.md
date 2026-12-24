# Ma Boucle

Générateur de boucles de course à pied : on choisit un départ, une distance et un terrain, l'appli propose 3 boucles
notées sur 100, avec profil altimétrique et export GPX pour la montre.

**[Essayer l'outil en ligne : boucle.arnaudduthoit.fr](https://boucle.arnaudduthoit.fr)**, sans compte ni installation.
À la première visite, le lien « Essayer avec un exemple » lance une recherche de 10 km à Lille.
Zone couverte : de Lyon à Lille, Paris compris (0 à 5° Est, 45 à 55° Nord).

![Trois boucles de 10 km au départ de la citadelle de Lille, notées sur 100, avec la carte](docs/exemple-lille.jpg)

| Course de nuit | Sur téléphone |
|---|---|
| <img src="docs/nuit.jpg" width="620" alt="Boucle de nuit dans Lille : fond sombre et halos jaunes le long des rues éclairées"> | <img src="docs/telephone.jpg" width="180" alt="L'appli sur téléphone : carte en haut, trois boucles notées dans un panneau glissant"> |

![Mode Backyard : boucles de 6,7 km au départ de lieux pratiques, avec temps de course et de repos par heure](docs/backyard.jpg)

## Ce que fait l'appli

- **Mode Libre** : de 2 à 42 km, terrain route, mixte ou trail, D+ visé.
- **Mode Backyard** : boucles de 6,706 km (100 miles / 24 h) à 2 % près, avec le temps de repos par heure selon l'allure.
- **Départs pratiques** (Backyard) : boucles au départ de parkings, stades ou aires de détente, avec toilettes et points d'eau quand OpenStreetMap les connaît.
- **Routes sûres** : évite les routes fréquentées ou rapides sans trottoir connu, et signale en rouge les tronçons à risque restants.
- **Course de nuit** : privilégie les rues de bourg, probablement éclairées, et affiche une estimation de l'éclairage de chaque boucle.
  Le bouton JOUR/NUIT de la carte montre ou cache l'éclairage des boucles déjà trouvées, sans recalcul.
- **Départs proches** : si le départ choisi ne donne pas de bonne boucle, l'appli en cherche dans un rayon de 2 km.
- **Note d'adéquation** : chaque boucle proposée a une note sur 100 (verte dès 85, orange de 65 à 84, rouge en dessous) selon qu'elle colle
  à la demande (distance, D+ visé, terrain, routes à risque, éclairage, doublons), avec les écarts notables en clair.
- **Recherche en direct** : les parcours essayés se dessinent sur la carte, et les trois fiches se remplissent dès qu'une boucle convient.
- **Mes boucles** : favoris (renommables) et historique des boucles choisies, rouverts sans recalcul.
- **Sur téléphone** : appli installable sur l'écran d'accueil, carte plein écran avec un panneau qui glisse depuis le bas,
  GPX envoyé par le partage du téléphone (Garmin Connect, Strava…) et lien qui rouvre une boucle telle quelle.

## Comment une boucle est trouvée

Un moteur d'itinéraire sait aller d'un point A à un point B, pas inventer une boucle d'une longueur donnée. L'appli procède donc par essais :

1. Elle place des points de passage en cercle ou en triangle autour du départ, dans plusieurs directions.
2. Elle demande l'itinéraire réel à [BRouter](https://github.com/abrensch/brouter), avec des profils adaptés à la course à pied.
3. Elle retire les culs-de-sac et les demi-tours, puis mesure la boucle obtenue.
4. Trop longue ou trop courte ? Elle corrige la taille de la figure et recommence, jusqu'à la bonne distance.
5. Elle garde les 3 meilleures boucles, en écartant celles qui se ressemblent trop.

## Choix techniques

- **Peu de dépendances.** La page est un seul fichier HTML/CSS/JavaScript, sans framework ni étape de compilation ; seule Leaflet est chargée,
  pour la carte. Le serveur n'utilise que la bibliothèque standard de Python.
- **La recherche tourne dans le navigateur.** Le serveur ne calcule que les itinéraires. Il relaie BRouter, qui n'est jamais exposé directement.
- **Des règles fondées sur des mesures.** Avant d'écrire la règle « route à risque », 272 km de boucles ont été analysés : les trottoirs ne sont
  renseignés que sur moins de 10 % des routes, le trafic estimé sur presque toutes les départementales. La règle s'appuie donc sur le trafic,
  la vitesse et le type de route. Même démarche pour l'éclairage de nuit (détails dans la [feuille de route](ROADMAP.md)).
- **Des estimations annoncées comme telles.** L'éclairage est affiché « estimé », et « confirmé » seulement si OpenStreetMap l'indique ou qu'un lampadaire y est cartographié.
- **Pas de compte.** Favoris et historique restent dans le navigateur. Un lien partagé contient le tracé lui-même,
  compressé en 700 caractères environ après le `#` de l'adresse : il n'est jamais envoyé au serveur.
- **Ouvert au public sans se laisser déborder.** Le serveur n'accepte que les demandes que la page sait faire, limite les calculs simultanés
  et le nombre de demandes par visiteur, et ne sert que les fichiers publics. Ces protections ont leurs tests.
- **Mise en ligne automatique.** L'appli tourne dans un conteneur Docker derrière Traefik. Une version fusionnée sur `main` est
  reconstruite sur le serveur, et les données cartographiques sont renouvelées chaque mois.
  Marche à suivre : [deploiement/DEPLOIEMENT.md](deploiement/DEPLOIEMENT.md).

## Organisation du code

| Fichier | Rôle |
|---|---|
| `index.html` | Toute l'appli (carte Leaflet, génération des boucles, profil, GPX) |
| `serveur.py` | Sert la page, lance BRouter (127.0.0.1:17777) et le relaie sur `/brouter` ; lieux OSM sur `/lieux` |
| `manifest.webmanifest`, `sw.js`, `icons/` | Appli installable (PWA) : nom, icônes, copie de la page pour l'ouvrir hors réseau |
| `profils/` | Profils de routage adaptés à la course (route, mixte, trail) |
| `installer.py` | Télécharge Java, BRouter et les cartes ; `--lieux` : extrait OSM et lieux utiles |
| `lieux.py` | Tire d'un extrait OSM les lampadaires, toilettes, points d'eau… (`brouter/lieux.json`, servi sur `/lieux`) |
| `tests/` | Tests des protections du serveur : `python -m unittest discover tests` |
| `deploiement/` | Mise en ligne sur un VPS, mise à jour automatique du code et des données |

Prochaines améliorations : voir [ROADMAP.md](ROADMAP.md).

## Installation (Windows)

Prérequis : Python 3.10 ou plus récent.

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

## Données et services

Services externes utilisés par la page : fonds de carte IGN et OpenStreetMap, recherche d'adresse IGN (Géoplateforme) complétée par Photon (OpenStreetMap) pour les lieux nommés, BD TOPO IGN et Overpass (OpenStreetMap) pour les départs pratiques.

Données cartographiques © OpenStreetMap contributors (ODbL). Routage : [BRouter](https://github.com/abrensch/brouter).
