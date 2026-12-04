#!/bin/sh
# Attend que l'application web réponde avant d'ouvrir le navigateur (évite l'écran blanc).
i=0
while [ "$i" -lt 45 ]; do
    curl -fsS -o /dev/null -m 5 http://127.0.0.1/ && exit 0
    i=$((i + 1))
    sleep 2
done
echo "pk_wait_web: le web ne répond pas, ouverture du navigateur quand même"
exit 0
