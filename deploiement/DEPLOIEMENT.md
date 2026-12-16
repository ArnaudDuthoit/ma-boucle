# Déployer Ma Boucle sur le VPS (boucle.arnaudduthoit.fr)

Cible : VPS IONOS Ubuntu 24.04, sites existants derrière **Traefik** (Docker, `/root/docker-compose.yml`).
Ma Boucle y ajoute **un seul conteneur**, `ma-boucle`, protégé par mot de passe. Rien d'autre n'est modifié.

Contraintes connues : disque déjà rempli à ~86 % (prévoir ~1 Go : image ~450 Mo, cartes ~210 Mo, extrait OSM
temporaire ~245 Mo) ; ~1,5 Go de RAM libre (le conteneur est limité à 700 Mo, BRouter à 384 Mo).

Règles : ne redémarrer **que** le service `ma-boucle` (`docker compose up -d ma-boucle`), jamais toute la pile ;
sauvegarder `docker-compose.yml` avant de le modifier ; ne jamais écrire de mot de passe dans le dépôt.

Toutes les commandes se lancent en root, depuis `/root/ma-boucle` sauf mention contraire.

## 0. Prérequis (côté Arnaud)
- **DNS** : enregistrement A `boucle.arnaudduthoit.fr` → `217.154.124.189` dans l'espace IONOS.
  Vérifier : `getent hosts boucle.arnaudduthoit.fr` doit renvoyer cette IP.
- **Accès au dépôt privé** `ArnaudDuthoit/ma-boucle` : une clé de déploiement en lecture seule (étape 1).

## 1. Code
```bash
mkdir -p /root/ma-boucle && cd /root/ma-boucle
ssh-keygen -t ed25519 -N "" -C "vps ma-boucle (lecture seule)" -f /root/.ssh/ma-boucle-deploy
cat /root/.ssh/ma-boucle-deploy.pub
```
Arnaud ajoute cette clé publique dans GitHub : dépôt `ma-boucle` → Settings → Deploy keys → Add deploy key,
**sans** cocher « Allow write access ». Puis :
```bash
GIT_SSH_COMMAND="ssh -i /root/.ssh/ma-boucle-deploy -o IdentitiesOnly=yes" \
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
```bash
curl -fSL -o /tmp/npdc.osm.pbf https://download.geofabrik.de/europe/france/nord-pas-de-calais-latest.osm.pbf
echo "$(curl -fsSL https://download.geofabrik.de/europe/france/nord-pas-de-calais-latest.osm.pbf.md5 | cut -d' ' -f1)  /tmp/npdc.osm.pbf" | md5sum -c -
docker run --rm -v /tmp/npdc.osm.pbf:/in.pbf:ro -v /root/ma-boucle:/out -v /root/ma-boucle/code/lieux.py:/lieux.py:ro \
  python:3.12-slim sh -c "pip install -q osmium && python /lieux.py /in.pbf /out/lieux.json"
rm /tmp/npdc.osm.pbf
```

## 4. Mot de passe (Arnaud le tape lui-même)
```bash
docker run --rm httpd:2.4-alpine htpasswd -nbB arnaud 'MOT_DE_PASSE_CHOISI'
```
Copier la ligne obtenue (`arnaud:$2y$05$…`) dans `/root/.env` (le fichier `.env` à côté de `docker-compose.yml`),
**entre apostrophes** pour que les `$` restent tels quels :
```
MA_BOUCLE_AUTH='arnaud:$2y$05$…'
```

## 5. Brancher sur Traefik
1. Sauvegarde : `cp /root/docker-compose.yml /root/docker-compose.yml.avant-ma-boucle`
2. Relever dans la configuration Traefik existante (labels d'un site qui marche, ou `traefik.yml`) :
   le **réseau** partagé avec Traefik, l'**entrypoint HTTPS** et le **résolveur de certificats**.
3. Ajouter le bloc de `code/deploiement/docker-compose.ma-boucle.yml` sous `services:` en remplaçant les `<…>`.
4. `docker compose config --quiet` (aucune erreur), puis :
```bash
cd /root && docker compose up -d --build ma-boucle
```

## 6. Vérifier
```bash
docker ps --format '{{.Names}}\t{{.Status}}'            # ma-boucle « healthy », les autres sites inchangés
curl -s -o /dev/null -w "%{http_code}\n" https://boucle.arnaudduthoit.fr/          # 401 sans mot de passe
docker exec ma-boucle python3 -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8642/brouter?lonlats=4.0696,50.0505|4.04,49.99|4.0696,50.0505&profile=course-mixte&alternativeidx=0&format=geojson').status)"   # 200
```
Puis ouvrir https://boucle.arnaudduthoit.fr sur le téléphone (mot de passe demandé, géolocalisation possible).

## Mettre à jour
- Code : `cd /root/ma-boucle/code && git pull && cd /root && docker compose up -d --build ma-boucle`
- Lieux OSM (une fois par mois) : refaire l'étape 3 (le conteneur relit `lieux.json` tout seul).
