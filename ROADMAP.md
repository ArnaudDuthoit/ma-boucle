# Roadmap

Idées d'amélioration, avec les pistes techniques repérées.

## 1. Backyard : départ sur un parking ou un lieu pratique — fait (première version)

En mode Backyard, la case « Proposer des départs pratiques » cherche dans un rayon de 3 km les parkings,
stades, équipements sportifs et aires de détente (BD TOPO de l'IGN), complétés par les toilettes, points d'eau,
aires de pique-nique et abris d'OpenStreetMap (Overpass). Les 5 lieux les mieux notés servent de départ ;
la meilleure boucle de chacun s'affiche sous « Départs pratiques ».

Reste à faire :
- Overpass est souvent saturé : sans lui, toilettes et eau ne sont pas vérifiées (l'appli le signale).
  Piste : extraire ces lieux une fois pour toutes d'un fichier OSM régional, en local.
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

## 3. Courir de nuit : itinéraires éclairés

- OSM indique l'éclairage des voies (`lit=yes/no`), et BRouter le lit déjà dans ses cartes.
- Piste : ajouter un mode « Nuit » avec un profil qui favorise `lit=yes` et pénalise `lit=no`, puis afficher le pourcentage éclairé de chaque boucle (comme le « % nature »).
- Compléter avec les lampadaires cartographiés un par un (`highway=street_lamp`) via Overpass, quand les voies ne sont pas renseignées.
- Pour la France, regarder les jeux de données d'éclairage public de certaines communes ou syndicats d'énergie sur data.gouv.fr (couverture inégale).
- Limites : l'extinction de l'éclairage en milieu de nuit est fréquente dans les petites communes, et rarement indiquée (`lit=sunset-sunrise`, horaires) ; l'éclairage est peu renseigné en zone rurale.
