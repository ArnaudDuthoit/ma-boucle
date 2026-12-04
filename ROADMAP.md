# Roadmap

Idées d'amélioration, avec les pistes techniques repérées. Rien n'est commencé.

## 1. Backyard : départ sur un parking ou un lieu pratique

Pour une backyard, le départ sert aussi de base entre deux tours : se garer, poser une table, se reposer.

- Chercher autour du départ choisi les lieux utiles dans OpenStreetMap, via l'API Overpass (gratuite, sans clé) :
  parkings (`amenity=parking`), aires de pique-nique (`leisure=picnic_site`), points d'eau (`amenity=drinking_water`), toilettes (`amenity=toilets`), salles ou terrains de sport.
- Lancer la recherche de boucles depuis ces lieux (ce que fait déjà la recherche de « départs proches », mais avec des points choisis au hasard).
- Classer les boucles en tenant compte de la qualité du départ, et afficher sur la carte ce qu'il y a sur place.
- À vérifier : la taille et l'accès des parkings (`capacity`, `access`, `fee`) sont souvent absents dans OSM.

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
