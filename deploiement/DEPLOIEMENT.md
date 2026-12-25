# Déployer Ma Boucle sur le VPS (boucle.arnaudduthoit.fr)

Cible : VPS IONOS Ubuntu 24.04, sites existants derrière **Traefik** (Docker, `/root/docker-compose.yml`).
Ma Boucle y ajoute **un seul conteneur**, `ma-boucle`, en accès libre avec des limites par visiteur. Rien d'autre n'est modifié.

Place nécessaire : ~1 Go de disque (image ~450 Mo, cartes ~200 Mo, `lieux.json` 2 Mo, extrait OSM temporaire
~235 Mo) ; ~1,5 Go de RAM libre (le conteneur est limité à 700 Mo, BRouter à 384 Mo, ~60 Mo en usage courant).

Règles : ne redémarrer **que** le service `ma-boucle` (`docker compose up -d ma-boucle`), jamais toute la pile ;
sauvegarder `docker-compose.yml` avant de le modifier ; ne jamais écrire de mot de passe dans le dépôt.

Toutes les commandes se lancent en root, depuis `/root/ma-boucle` sauf mention contraire.

## 0. Prérequis (côté Arnaud)
- **DNS** : enregistrement A `boucle.arnaudduthoit.fr` → `217.154.124.189` dans l'espace IONOS.
  Vérifier : `getent hosts boucle.arnaudduthoit.fr` doit renvoyer cette IP.
- **Accès au dépôt** `ArnaudDuthoit/ma-boucle` : une clé de déploiement en lecture seule (étape 1).

## 1. Code
```bash
mkdir -p /root/ma-boucle && cd /root/ma-boucle
ssh-keygen -t ed25519 -N "" -C "vps ma-boucle (lecture seule)" -f /root/.ssh/ma-boucle-deploy
cat /root/.ssh/ma-boucle-deploy.pub
```
Arnaud ajoute cette clé publique dans GitHub : dépôt `ma-boucle` → Settings → Deploy keys → Add deploy key,
**sans** cocher « Allow write access ». Puis :
```bash
GIT_SSH_COMMAND="ssh -i /root/.ssh/ma-boucle-deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" \
  git clone git@github.com:ArnaudDuthoit/ma-boucle.git code
git -C code config core.sshCommand "ssh -i /root/.ssh/ma-boucle-deploy -o IdentitiesOnly=yes"
```

## 2. Cartes BRouter (0 à 5° Est, 45 à 55° Nord)
```bash
mkdir -p segments4
for z in E0_N45 E0_N50; do curl -fSL -o segments4/$z.rd5 https://brouter.de/brouter/segments4/$z.rd5; done
ls -lh segments4
```

## 3. Lieux OSM (lampadaires, toilettes, points d'eau…), dans un conteneur jetable
L'extrait est téléchargé dans `/root/ma-boucle/osm-tmp` plutôt que dans `/tmp` : si le fichier monté n'existe pas
(ou n'est pas visible du démon Docker), Docker crée à sa place un **dossier** vide et `lieux.py` échoue
(« Read failed: Is a directory »). L'image `python:3.12-slim` n'a pas `libexpat1`, dont `osmium` a besoin
(sinon « libexpat.so.1: cannot open shared object file ») : on l'installe dans le conteneur jetable.
```bash
mkdir -p osm-tmp
curl -fSL -o osm-tmp/npdc.osm.pbf https://download.geofabrik.de/europe/france/nord-pas-de-calais-latest.osm.pbf
echo "$(curl -fsSL https://download.geofabrik.de/europe/france/nord-pas-de-calais-latest.osm.pbf.md5 | cut -d' ' -f1)  osm-tmp/npdc.osm.pbf" | md5sum -c -
docker run --rm -e DEBIAN_FRONTEND=noninteractive \
  -v /root/ma-boucle/osm-tmp/npdc.osm.pbf:/in.pbf:ro -v /root/ma-boucle:/out -v /root/ma-boucle/code/lieux.py:/lieux.py:ro \
  python:3.12-slim sh -c "apt-get update -qq && apt-get install -y -qq --no-install-recommends libexpat1 \
    && pip install -q --root-user-action=ignore osmium && python /lieux.py /in.pbf /out/lieux.json"
rm osm-tmp/npdc.osm.pbf && rmdir osm-tmp
docker rmi python:3.12-slim      # facultatif : libère ~120 Mo
```
Résultat attendu (décembre 2026) : ~30 000 lampadaires, ~17 000 lieux, `lieux.json` ~2 Mo, ~1 min 30.

## 4. Mot de passe (facultatif, Arnaud le tape lui-même)
Le site est en accès libre : passer à l'étape 5, sauf pour refermer l'accès.
```bash
docker run --rm -it httpd:2.4-alpine htpasswd -nB arnaud
```
La commande demande le mot de passe deux fois, sans l'afficher ni le laisser dans l'historique du shell.
Copier la ligne obtenue (`arnaud:$2y$05$…`) dans `/root/.env` (le fichier `.env` à côté de `docker-compose.yml`,
par exemple avec `nano /root/.env`), **entre apostrophes** pour que les `$` restent tels quels :
```
MA_BOUCLE_AUTH='arnaud:$2y$05$…'
```
Puis décommenter les deux labels `ma-boucle-auth` du bloc `ma-boucle` et relancer `docker compose up -d ma-boucle`.
Ensuite : `docker rmi httpd:2.4-alpine` (facultatif, ~70 Mo).

## 5. Brancher sur Traefik
1. Sauvegarde : `cp /root/docker-compose.yml /root/docker-compose.yml.avant-ma-boucle`
2. Relever dans la configuration Traefik existante (labels d'un site qui marche, ou `traefik.yml`) :
   le **réseau** partagé avec Traefik, l'**entrypoint HTTPS** et le **résolveur de certificats**.
   Valeurs relevées sur le VPS (décembre 2026) : Traefik est dans le même `docker-compose.yml` sans réseau
   déclaré, donc tout passe par le réseau par défaut `root_default` ; entrypoint `websecure` (le port 80, `web`,
   redirige vers HTTPS) ; résolveur `mytlschallenge`.
3. Ajouter le bloc de `code/deploiement/docker-compose.ma-boucle.yml` sous `services:` (avant la section
   `volumes:` de premier niveau) en remplaçant les `<…>`. Si Traefik est sur le réseau par défaut du projet,
   comme ici, supprimer tout le bloc `networks:` du service.
4. Vérifier que le DNS répond (`getent hosts boucle.arnaudduthoit.fr` → `217.154.124.189`) **avant** de démarrer :
   sinon Traefik demande le certificat Let's Encrypt trop tôt, et les échecs de validation sont limités en nombre.
5. `docker compose config --quiet` (aucune erreur), puis :
```bash
cd /root && docker compose up -d --build ma-boucle
```

## 6. Vérifier
```bash
docker ps --format '{{.Names}}\t{{.Status}}'            # ma-boucle « healthy », les autres sites inchangés
curl -s -o /dev/null -w "%{http_code}\n" https://boucle.arnaudduthoit.fr/          # 200 (401 si le mot de passe est activé)
docker exec ma-boucle python3 -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8642/brouter?lonlats=4.0696,50.0505|4.04,49.99|4.0696,50.0505&profile=course-mixte&alternativeidx=0&format=geojson').status)"   # 200
```
Puis ouvrir https://boucle.arnaudduthoit.fr sur le téléphone (géolocalisation possible).

## Protections contre les abus
Dans `serveur.py`, donc livrées par la mise à jour automatique :
- **par visiteur** : 4 calculs à la fois, 1 500 demandes d'avance puis 5 par seconde (une recherche en fait au pire
  environ 750). Au-delà, la page affiche « BRouter limite les requêtes pour le moment » ;
- **en tout** : 6 calculs à la fois (BRouter en accepte 8), les suivants attendent leur tour ; 128 connexions au plus ;
- **lieux** (`/lieux`) : zones de 0,25° × 0,35° au plus, 1 demande à la fois par visiteur et 2 en tout, dans une file à part ;
- **demandes filtrées** : les 3 profils de course, 2 à 6 points, 100 km à vol d'oiseau au plus.

À la main, une seule fois, sur un VPS déjà installé : ajouter `cpus: 1.0` sous `mem_limit: 700m` du service
`ma-boucle` dans `/root/docker-compose.yml` (après l'avoir sauvegardé), puis :
```bash
cd /root && docker compose config --quiet && docker compose up -d ma-boucle
docker inspect -f '{{.HostConfig.NanoCpus}}' ma-boucle      # 1000000000 = un cœur
```
Le conteneur n'a aucun droit système (`cap_drop: [ALL]`, `no-new-privileges:true`, sous `cpus:` dans le bloc du
service). Sur un VPS déjà installé, les ajouter à la main dans `/root/docker-compose.yml`, comme `cpus:`.

Avant d'ouvrir au public, vérifier que l'adresse des visiteurs arrive bien jusqu'à l'appli (sinon ils partagent tous
le même quota). Faire une recherche depuis un téléphone **en 4G**, puis :
```bash
docker logs ma-boucle 2>&1 | grep "adresse interne"      # rien = tout va bien
```

## Mettre à jour
- **Code, automatiquement** : chaque minute, `maj-auto.sh` regarde s'il y a un nouveau commit sur
  `main` ; si oui, il le récupère et reconstruit **uniquement** `ma-boucle`. Une fusion est donc en ligne
  une à deux minutes après, sans secret ni accès donné à GitHub. Après un échec, le même commit n'est réessayé
  qu'une heure plus tard (un commit plus récent, tout de suite).
  Journal : `tail -20 /root/ma-boucle/maj.log` (seules les mises à jour et les erreurs y sont notées).
  Installation (déjà faite sur le VPS) :
  ```bash
  install -m 700 /root/ma-boucle/code/deploiement/maj-auto.sh /root/ma-boucle/maj-auto.sh
  install -m 700 /root/ma-boucle/code/deploiement/maj-donnees.sh /root/ma-boucle/maj-donnees.sh
  install -m 644 /root/ma-boucle/code/deploiement/cron-ma-boucle /etc/cron.d/ma-boucle
  ```
  Pour l'arrêter : supprimer `/etc/cron.d/ma-boucle`. Ne pas modifier les fichiers de `/root/ma-boucle/code` sur
  le VPS : la mise à jour (`git merge --ff-only`) s'arrêterait (erreur notée dans le journal).
- **Code, à la main** (sans attendre) : `cd /root/ma-boucle/code && git pull && cd /root && docker compose up -d --build ma-boucle`
- **Données, automatiquement** : le 3 de chaque mois à 4 h 40, `maj-donnees.sh` :
  - refait l'étape 3 dans un dossier temporaire (`/root/ma-boucle/donnees-tmp`, effacé à la fin) et ne remplace
    `lieux.json` que si le nouveau est lisible et garde au moins 80 % des lampadaires et des lieux. Le fichier est
    réécrit en place (même inode) car il est monté seul dans le conteneur ; le site le relit sans redémarrer ;
  - retélécharge les cartes `segments4/*.rd5` seulement si brouter.de en a de plus récentes, puis redémarre
    `ma-boucle` (une vingtaine de secondes de coupure, la nuit).
  - reconstruit enfin l'image de zéro (`build --pull --no-cache`) pour recevoir les correctifs de sécurité de
    Java, Python et du système, puis relance `ma-boucle` (quelques secondes de coupure).
  Lancement à la main : `/root/ma-boucle/maj-donnees.sh` (environ 3 min, ~450 Mo téléchargés si tout a changé).
  Journal : lignes `[données]` de `/root/ma-boucle/maj.log`.
  Les scripts sont copiés hors du dépôt : après une modification de `maj-auto.sh`, `maj-donnees.sh` ou
  `cron-ma-boucle`, refaire les trois `install` ci-dessus.
