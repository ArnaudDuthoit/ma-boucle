#!/bin/sh
# Mise à jour automatique de Ma Boucle (lancée par /etc/cron.d/ma-boucle).
# Si un nouveau commit est sur GitHub (branche main), le récupère et reconstruit
# UNIQUEMENT le service ma-boucle. Sinon, ne fait rien.
# Journal : /root/ma-boucle/maj.log
set -u
LOG=/root/ma-boucle/maj.log
CODE=/root/ma-boucle/code
exec 9>/root/ma-boucle/.maj.lock
flock -n 9 || exit 0   # une seule exécution à la fois

log() { echo "$(date '+%F %T') $*" >> "$LOG"; }

if ! git -C "$CODE" fetch -q origin main 2>>"$LOG"; then
  log "ÉCHEC git fetch"; exit 1
fi
AVANT=$(git -C "$CODE" rev-parse HEAD)
APRES=$(git -C "$CODE" rev-parse origin/main)
# Dernier commit réellement mis en ligne : après un échec de construction, on réessaie à l'heure suivante
FAIT=$(cat /root/ma-boucle/.deploye 2>/dev/null || echo "$AVANT")
[ "$FAIT" = "$APRES" ] && exit 0
[ -f /root/ma-boucle/.deploye ] || echo "$AVANT" > /root/ma-boucle/.deploye

log "Nouveau code : ${FAIT%${FAIT#???????}} -> ${APRES%${APRES#???????}}"
if ! git -C "$CODE" merge -q --ff-only origin/main >>"$LOG" 2>&1; then
  log "ÉCHEC git merge (modifs locales ?) : rien n'est redéployé"; exit 1
fi
if (cd /root && docker compose up -d --build ma-boucle) >>"$LOG" 2>&1; then
  echo "$APRES" > /root/ma-boucle/.deploye
  log "OK : ma-boucle reconstruit et relancé"
else
  log "ÉCHEC docker compose : voir ci-dessus"; exit 1
fi

# Garde le journal court
tail -n 1000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
