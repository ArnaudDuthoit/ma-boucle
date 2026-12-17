# Roadmap

Idées d'amélioration, avec les pistes techniques repérées.

## 1. Backyard : départ sur un parking ou un lieu pratique — fait (première version)

En mode Backyard, la case « Proposer des départs pratiques » cherche dans un rayon de 3 km les parkings,
stades, équipements sportifs et aires de détente (BD TOPO de l'IGN), complétés par les toilettes, points d'eau,
aires de pique-nique et abris d'OpenStreetMap (Overpass). Les 5 lieux les mieux notés servent de départ ;
la meilleure boucle de chacun s'affiche sous « Départs pratiques ».

Reste à faire :
- Réglé : toilettes, eau, pique-nique et abris viennent d'un extrait OSM régional local (`installer.bat --lieux`,
  `lieux.py`) ; Overpass ne sert plus qu'en secours.
- Le nombre de places est estimé d'après la surface (25 m² par place) : il peut être surestimé.
- Avec beaucoup de lieux difficiles, la recherche peut prendre jusqu'à 10 à 11 s.

## 2. Éviter les routes dangereuses — fait (première version)

Mesure préalable sur 272 km de boucles autour de Glageon, Aulnoye, Avesnes, Fourmies, Maubeuge et Lille :
trottoirs renseignés sur moins de 10 % des routes (inutilisables seuls), vitesse limite sur 25 à 46 %,
trafic estimé par BRouter (`estimated_traffic_class`) sur 99 à 100 % des départementales.

Règle (identique dans `profils/course-*.brf`, `road_risk`, et dans `index.html`, `roadRisk`) :
note = type de route (nationale 3, D secondaire 2, D tertiaire 1,5, petite route 1) + trafic (+1 si 3–4, +2 si 5–7)
+ vitesse (+1 si 70 km/h ou plus, −1 si 50 ou moins) − 1 si éclairée (indice de bourg).
Trottoir, bas-côté ou limite à 30 km/h connus : aucun risque. Note ≥ 3 : dangereuse ; ≥ 2 : à risque.

- Profils : surcoût de 4 (à risque) et 15 (dangereuse), coupable par `profile:avoid_risk=0`.
- Appli : case « Éviter les routes à risque » ; une boucle dont plus de 20 % du parcours est à risque
  (dangereux comptés triple) n'est pas proposée ; mètres à risque affichés et tracés en rouge sur la carte.

Reste à faire :
- L'absence de trottoir n'est presque jamais connue : une départementale fréquentée en bourg sans éclairage
  renseigné est comptée à risque même si elle a un trottoir.
- Traverser une route dangereuse reste parfois inévitable (sortie de ville) : quelques dizaines de mètres subsistent.
- Pistes : utiliser les limites d'agglomération (panneaux) ou la BD TOPO de l'IGN (largeur, nature de la route).

## 3. Courir de nuit : itinéraires éclairés — fait (première version)

Mesure préalable sur 471 km de boucles autour de Glageon, Aulnoye, Avesnes, Fourmies, Maubeuge, Trélon et Liessies :
l'éclairage (`lit=*`) n'est renseigné dans OpenStreetMap que sur 1 à 3 % des voies. Les lampadaires cartographiés
(`highway=street_lamp`) n'ont pas pu être comptés : Overpass refuse les requêtes automatiques.

Faute de données, l'éclairage est **estimé** (règle `lit_class` dans `profils/course-*.brf`, `litClass` dans `index.html`) :
- éclairé : `lit=yes` (rare) ;
- probablement éclairé : rue de bourg (résidentielle, zone de rencontre, piétonne), route limitée à 50 km/h ou moins,
  et passage de route sans indication de moins de 400 m entre deux voies éclairées (dans le bourg) ;
- probablement noir : chemins, routes de campagne, `lit=no`.

- Profils : paramètre `night` (surcoût 0,4 rue de bourg, 1,2 route sans indication, 3 chemin ou route de campagne).
- Affichage de nuit : fond Plan IGN en négatif, halos jaunes symboliques tous les 40 m le long des portions éclairées
  (plus vifs si confirmé), lampadaires OSM en halos francs quand Overpass répond, palette de boucles claire.
- Appli : case « Course de nuit » ; boucles éclairées à moins de 40 % écartées ; « Éclairage estimé : X % »
  sur chaque boucle ; tronçons probablement noirs en pointillé blanc ; avertissement si 60 % éclairé au mieux.

Reste à faire :
- C'est une estimation : l'extinction de l'éclairage en milieu de nuit, fréquente dans les petites communes,
  n'est connue nulle part.
- Les bourgs de moins de 6,7 km de rues (Glageon, Liessies) plafonnent autour de 55 à 60 % éclairé.
- Fait : les lampadaires OSM de l'extrait local (29 901 dans le Nord-Pas-de-Calais) confirment l'éclairage des tronçons
  à moins de 35 m et comptent dans le classement. Nombreux à Aulnoye (812 à moins de 2 km) et Fourmies (870),
  absents à Glageon, Avesnes et Liessies.
- Piste : jeux de données d'éclairage public sur data.gouv.fr (couverture inégale).

## 4. Pack téléphone — fait (première version)

Depuis la mise en ligne sur boucle.arnaudduthoit.fr, l'outil sert surtout sur téléphone.

- Appli installable (PWA) : `manifest.webmanifest`, icônes, `sw.js`. La page passe par le réseau d'abord
  (toujours à jour) ; hors réseau, la dernière copie s'ouvre (le calcul, lui, demande le réseau).
- GPX : sur téléphone, le bouton passe par le partage natif (`navigator.share` avec fichier) quand le navigateur
  l'accepte pour un .gpx ; sinon, téléchargement classique.
- Bouton « Lien » : le tracé voyage dans l'adresse après le `#` (jamais envoyé au serveur), simplifié à 3 m près
  et 1 m d'altitude, avec ses indications par point (nature, risque, éclairage) et le D+ : 650 à 750 caractères
  pour une boucle backyard. Ouvert, il réaffiche la boucle sans recalcul.
- Mise en page mobile : carte plein écran, panneau à trois hauteurs (titre seul, moitié, presque plein écran)
  qu'on tire par la poignée ou qu'on ouvre d'un toucher ; la boucle choisie se cale au-dessus du panneau.

Reste à faire :
- Testé sur téléphone : l'installation fonctionne malgré le mot de passe du site. Le navigateur refuse le partage
  d'un fichier .gpx, le bouton le télécharge donc ; l'import manuel dans Garmin Connect ou Strava suffit.
- Le site est protégé par mot de passe : le destinataire d'un lien doit le connaître.

## 5. Mémoire des boucles — fait (première version)

- Section « Mes boucles » sous le formulaire, en deux onglets : Favoris et Historique.
- Bouton « Favori » sous la boucle choisie (à côté de Lien et GPX) ; les favoris se renomment et se suppriment.
- L'historique retient les 30 dernières boucles vraiment choisies : GPX téléchargé, lien copié ou mise en favori
  (pas chaque boucle générée, qui noierait la liste).
- Une boucle gardée se rouvre telle quelle, sans recalcul, avec son D+, sa distance, ses tronçons à risque et son
  éclairage. Même format que les liens partagés (environ 700 caractères par boucle).

Limites :
- Tout est gardé dans le navigateur (localStorage) : favoris et historique ne passent pas du PC au téléphone,
  et disparaissent si on efface les données du site.
- Écarté à la demande : l'option « éviter ce que j'ai déjà couru ».

## 6. Entretien côté serveur — fait (première version)

- `deploiement/maj-donnees.sh`, lancé le 3 de chaque mois à 4 h 40 sur le VPS : nouveau `lieux.json` depuis
  l'extrait Geofabrik (MD5 vérifié, refusé s'il perd plus de 20 % des lampadaires ou des lieux), relu sans coupure ;
  cartes BRouter retéléchargées seulement si brouter.de en a de plus récentes.
- Limite : une mise à jour des cartes redémarre le site une vingtaine de secondes, la nuit.

## Plus tard

- Réglages de génération plus fins : dénivelé voulu (plat, vallonné ou costaud, d'après le D+ au kilomètre)
  et direction imposée (« vers la forêt de Trélon »).

## Écarté

- Mode nuit activé automatiquement après le coucher du soleil.
- Suivi pendant la course (position en direct, compteur de tours backyard) : la course se fait avec la montre
  Garmin, Ma Boucle sert à préparer le parcours.
- Option « éviter ce que j'ai déjà couru ».
