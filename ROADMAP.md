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

## 2. Éviter les routes dangereuses

Exemples : départementales sans trottoir ni bas-côté, routes rapides ou très fréquentées.

- BRouter connaît déjà les informations utiles, présentes dans les cartes installées :
  `sidewalk` (trottoir), `maxspeed` (vitesse), `shoulder` (bas-côté), le type de route (`highway`) et `estimated_traffic_class`, une estimation du trafic calculée par BRouter.
- Piste : pénaliser dans les profils de `profils/` une route sans trottoir dès que la vitesse dépasse 50 km/h ou que le trafic est élevé. La règle des profils actuels (copie de `hiking-mountain`) est à reprendre.
- Afficher pour chaque boucle les mètres « à risque » et les surligner sur la carte.
- Limite : les trottoirs sont peu renseignés dans OSM hors des villes ; une route sans information ne veut pas dire « sans trottoir ». Mesurer le taux de remplissage autour de Glageon et d'Aulnoye-Aymeries avant de s'y fier.

## 3. Courir de nuit : itinéraires éclairés

- OSM indique l'éclairage des voies (`lit=yes/no`), et BRouter le lit déjà dans ses cartes.
- Piste : ajouter un mode « Nuit » avec un profil qui favorise `lit=yes` et pénalise `lit=no`, puis afficher le pourcentage éclairé de chaque boucle (comme le « % nature »).
- Compléter avec les lampadaires cartographiés un par un (`highway=street_lamp`) via Overpass, quand les voies ne sont pas renseignées.
- Pour la France, regarder les jeux de données d'éclairage public de certaines communes ou syndicats d'énergie sur data.gouv.fr (couverture inégale).
- Limites : l'extinction de l'éclairage en milieu de nuit est fréquente dans les petites communes, et rarement indiquée (`lit=sunset-sunrise`, horaires) ; l'éclairage est peu renseigné en zone rurale.
