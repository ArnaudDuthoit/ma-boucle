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
