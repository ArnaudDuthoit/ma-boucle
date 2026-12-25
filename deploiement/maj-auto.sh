#!/bin/sh
# Mise à jour automatique de Ma Boucle (lancée chaque minute par /etc/cron.d/ma-boucle).
# Si un nouveau commit est sur GitHub (branche main), le récupère et reconstruit
# UNIQUEMENT le service ma-boucle. Sinon, ne fait rien.
# Après un échec, le même commit n'est réessayé qu'une heure plus tard : une construction ratée en boucle
# ralentirait les autres sites du VPS. Un commit plus récent, lui, est essayé tout de suite.
# Journal : /root/ma-boucle/maj.log
set -u
LOG=/root/ma-boucle/maj.log
CODE=/root/ma-boucle/code
ECHEC=/root/ma-boucle/.echec          # commit dont la mise en ligne a échoué
RESEAU=/root/ma-boucle/.echec-reseau  # GitHub injoignable : noté une fois par heure
exec 9>/root/ma-boucle/.maj.lock
flock -n 9 || exit 0   # une seule exécution à la fois

log() { echo "$(date '+%F %T') $*" >> "$LOG"; }
recent() { [ -n "$(find "$1" -mmin -60 2>/dev/null)" ]; }   # fichier écrit il y a moins d'une heure

if ! ERREUR=$(timeout 45 git -C "$CODE" fetch -q origin main 2>&1); then
  recent "$RESEAU" || { log "ÉCHEC git fetch : $ERREUR"; : > "$RESEAU"; }
  exit 1
fi
rm -f "$RESEAU"
AVANT=$(git -C "$CODE" rev-parse HEAD)
APRES=$(git -C "$CODE" rev-parse origin/main)
# Dernier commit réellement mis en ligne : après un échec de construction, on réessaie une heure après
FAIT=$(cat /root/ma-boucle/.deploye 2>/dev/null || echo "$AVANT")
[ "$FAIT" = "$APRES" ] && exit 0
recent "$ECHEC" && [ "$(cat "$ECHEC")" = "$APRES" ] && exit 1
[ -f /root/ma-boucle/.deploye ] || echo "$AVANT" > /root/ma-boucle/.deploye

log "Nouveau code : ${FAIT%${FAIT#???????}} -> ${APRES%${APRES#???????}}"
if ! git -C "$CODE" merge -q --ff-only origin/main >>"$LOG" 2>&1; then
  echo "$APRES" > "$ECHEC"
  log "ÉCHEC git merge (modifs locales ?) : rien n'est redéployé"; exit 1
fi
if (cd /root && docker compose up -d --build ma-boucle) >>"$LOG" 2>&1; then
  echo "$APRES" > /root/ma-boucle/.deploye
  rm -f "$ECHEC"
  log "OK : ma-boucle reconstruit et relancé"
else
  echo "$APRES" > "$ECHEC"
  log "ÉCHEC docker compose : voir ci-dessus"; exit 1
fi

# Garde le journal court
tail -n 1000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
