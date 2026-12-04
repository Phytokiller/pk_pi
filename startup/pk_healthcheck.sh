#!/bin/sh
# Confirme la version à l'essai, ou revient à la précédente si la station ne fonctionne plus.
# Exécuté depuis /usr/local/lib/phytokiller par pk_healthcheck.timer.

APP_DIR="${PK_APP_DIR:-/var/www/html/pk_pi}"
LOCK_FILE="${PK_LOCK_FILE:-/tmp/pk_update.lock}"
PROBATION=".git/pk_probation"
BAD_REV=".git/pk_bad_rev"
PENDING=".git/pk_update_pending"
# Présent si le client ardbox fonctionnait avec la version confirmée.
CLIENT_OK=".git/pk_client_ok"
SUDO="${PK_SUDO-sudo -n}"
SYSTEMCTL="${PK_SYSTEMCTL:-systemctl}"
WEB_URL="${PK_WEB_URL:-http://127.0.0.1/}"
WS_PORT="${PK_WS_PORT:-5000}"
TRIES="${PK_TRIES:-12}"

log() { echo "pk_healthcheck: $*"; }

healthy() {
    $SYSTEMCTL is-active --quiet pk_server.service || { log "serveur inactif"; return 1; }
    python3 -c 'import socket, sys; socket.create_connection(("127.0.0.1", int(sys.argv[1])), 5).close()' "$WS_PORT" 2>/dev/null \
        || { log "port $WS_PORT fermé"; return 1; }
    curl -fsS -o /dev/null -m 20 "$WEB_URL" || { log "le web ne répond pas"; return 1; }
    # Le client dépend du matériel : exigé seulement s'il fonctionnait avant la mise à jour.
    if [ -f "$CLIENT_OK" ]; then
        $SYSTEMCTL is-active --quiet pk_client_ardbox.service || { log "client ardbox inactif"; return 1; }
    fi
}

main() {
    cd "$APP_DIR" || return 0
    if [ ! -s "$PROBATION" ]; then
        if $SYSTEMCTL is-active --quiet pk_client_ardbox.service; then
            [ -f "$CLIENT_OK" ] || touch "$CLIENT_OK"
        else
            rm -f "$CLIENT_OK"
        fi
        return 0
    fi

    # Pas pendant une mise à jour.
    exec 9>>"$LOCK_FILE"
    flock -w 900 9 || return 0
    [ -s "$PROBATION" ] || return 0
    read -r previous < "$PROBATION"
    flock -u 9

    # Deux succès espacés pour confirmer : un service qui redémarre en boucle ne suffit pas.
    i=0
    ok=0
    while [ "$i" -lt "$TRIES" ]; do
        if healthy; then ok=$((ok + 1)); else ok=0; fi
        if [ "$ok" -ge 3 ]; then
            rm -f "$PROBATION"
            sync
            log "version $(git log -1 --format='%h') confirmée"
            return 0
        fi
        i=$((i + 1))
        sleep "${PK_DELAY:-15}"
    done

    flock -w 900 9 || return 0
    current=$(git rev-parse HEAD)
    if [ "$current" = "$previous" ] || ! git cat-file -e "$previous^{commit}" 2>/dev/null; then
        log "ERREUR: station en défaut, aucune version précédente utilisable"
        rm -f "$PROBATION"
        return 0
    fi
    log "ERREUR: retour de $(git log -1 --format='%h') à $(git log -1 --format='%h' "$previous")"
    echo "$current" > "$BAD_REV"
    git reset -q --hard "$previous" || return 1
    touch "$PENDING"
    rm -f "$PROBATION"
    sync
    # Libérer le verrou : le redémarrage relance pk_update.sh.
    flock -u 9
    $SUDO $SYSTEMCTL reset-failed pk_server.service pk_client_ardbox.service pk_chromium.service 2>/dev/null
    $SUDO $SYSTEMCTL restart --no-block pk_server.service
    $SUDO $SYSTEMCTL start --no-block pk_client_ardbox.service pk_chromium.service
}

# Tout est dans main : le script peut être remplacé pendant son exécution.
main
exit $?
