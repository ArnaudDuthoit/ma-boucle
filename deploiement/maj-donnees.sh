#!/bin/sh
# Mise à jour mensuelle des données de Ma Boucle (lancée par /etc/cron.d/ma-boucle) :
#   1. lieux.json (lampadaires, toilettes, eau, parkings…) depuis l'extrait OpenStreetMap de Geofabrik,
#      empreinte MD5 vérifiée, contrôlé avant de remplacer l'ancien. Le site le relit tout seul : pas de coupure.
#   2. cartes BRouter (segments4/*.rd5), seulement si brouter.de en a de plus récentes. ma-boucle redémarre
#      alors pour les relire (une vingtaine de secondes, la nuit).
# Usage : maj-donnees.sh [région Geofabrik]   (par défaut nord-pas-de-calais)
# Journal : /root/ma-boucle/maj.log (le même que pour le code)
set -u
BASE=/root/ma-boucle
LOG=$BASE/maj.log
REGION=${1:-nord-pas-de-calais}
TMP=$BASE/donnees-tmp    # sous /root/ma-boucle (pas /tmp) : les fichiers montés dans Docker doivent y être visibles
exec 9>"$BASE/.maj-donnees.lock"
flock -n 9 || exit 0

log() { echo "$(date '+%F %T') [données] $*" >> "$LOG"; }
rm -rf "$TMP" && mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT

# ---------- 1. Lieux OSM ----------
URL="https://download.geofabrik.de/europe/france/$REGION-latest.osm.pbf"
if ! curl -fsSL -o "$TMP/extrait.osm.pbf" "$URL" 2>>"$LOG"; then
  log "ÉCHEC téléchargement de l'extrait $REGION"
elif ! echo "$(curl -fsSL "$URL.md5" | cut -d' ' -f1)  $TMP/extrait.osm.pbf" | md5sum -c --status -; then
  log "ÉCHEC empreinte MD5 de l'extrait $REGION : lieux.json inchangé"
elif ! docker run --rm -e DEBIAN_FRONTEND=noninteractive \
       -v "$TMP:/work" -v "$BASE/code/lieux.py:/lieux.py:ro" python:3.12-slim sh -c \
       "apt-get update -qq && apt-get install -y -qq --no-install-recommends libexpat1 >/dev/null \
        && pip install -q --root-user-action=ignore osmium \
        && python /lieux.py /work/extrait.osm.pbf /work/lieux.json" >>"$LOG" 2>&1; then
  log "ÉCHEC lieux.py : lieux.json inchangé"
# Contrôle : fichier lisible, et au moins 80 % des lampadaires et des lieux de l'ancien (un extrait tronqué est refusé)
elif ! RES=$(python3 - "$TMP/lieux.json" "$BASE/lieux.json" <<'EOF'
import json, sys
new = json.load(open(sys.argv[1], encoding="utf-8"))
try:
    old = json.load(open(sys.argv[2], encoding="utf-8"))
except (OSError, ValueError):
    old = {"lamps": [], "pois": []}
print(f"{len(new['lamps'])} lampadaires, {len(new['pois'])} lieux (avant : {len(old['lamps'])}, {len(old['pois'])})")
sys.exit(0 if len(new["lamps"]) >= 0.8 * len(old["lamps"]) and len(new["pois"]) >= 0.8 * len(old["pois"]) else 1)
EOF
); then
  log "REFUSÉ nouveau lieux.json, trop maigre : $RES"
else
  # Réécrit le fichier en place (même inode) : le conteneur le monte en tant que fichier, un mv ne serait pas vu
  cat "$TMP/lieux.json" > "$BASE/lieux.json"
  log "OK lieux.json : $RES"
fi
rm -f "$TMP/extrait.osm.pbf"

# ---------- 2. Cartes BRouter ----------
CHANGE=""
for f in "$BASE"/segments4/*.rd5; do
  z=$(basename "$f")
  # -z : ne télécharge que si le fichier de brouter.de est plus récent ; -R : garde sa date pour la fois suivante
  if ! curl -fsS -R -z "$f" -o "$TMP/$z" "https://brouter.de/brouter/segments4/$z" 2>>"$LOG"; then
    log "ÉCHEC téléchargement $z : carte inchangée"; continue
  fi
  [ -s "$TMP/$z" ] || continue   # pas plus récent
  if [ "$(stat -c %s "$TMP/$z")" -lt "$(( $(stat -c %s "$f") * 9 / 10 ))" ]; then
    log "REFUSÉ $z : nouvelle carte bien plus petite que l'ancienne"; continue
  fi
  mv "$TMP/$z" "$f" && CHANGE="$CHANGE $z"
done
if [ -n "$CHANGE" ]; then
  if docker restart ma-boucle >/dev/null 2>>"$LOG"; then log "OK cartes mises à jour :$CHANGE (ma-boucle redémarré)"
  else log "ÉCHEC redémarrage de ma-boucle après mise à jour de :$CHANGE"; fi
else
  log "Cartes déjà à jour"
fi

tail -n 1000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
