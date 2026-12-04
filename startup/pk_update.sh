#!/bin/sh
# Mise à jour et auto-réparation de la station Phytokiller.
# Lancé par pk_server.service avant le serveur. Ne bloque jamais le démarrage :
# en cas d'échec, on garde la version en place et on réessaie la prochaine fois.

APP_DIR="${PK_APP_DIR:-/var/www/html/pk_pi}"
BRANCH="${PK_BRANCH:-master}"
BACKUP_DIR="${PK_BACKUP_DIR:-/home/pi/pk_db_backups}"
LOCK_FILE="${PK_LOCK_FILE:-/tmp/pk_update.lock}"
PENDING=".git/pk_update_pending"
# Version à l'essai après une mise à jour : contient la dernière version confirmée
PROBATION=".git/pk_probation"
# Version rejetée : ignorée tant qu'une nouvelle n'est pas publiée
BAD_REV=".git/pk_bad_rev"
UNIT_DIR="${PK_UNIT_DIR:-/etc/systemd/system}"
LIB_DIR="${PK_LIB_DIR:-/usr/local/lib/phytokiller}"
SUDO="${PK_SUDO-sudo -n}"
SYSTEMCTL="${PK_SYSTEMCTL:-systemctl}"
# Téléchargement : nombre d'essais, durée totale maximale et pause (en secondes,
# allongée à chaque essai)
FETCH_TRIES="${PK_FETCH_TRIES:-5}"
FETCH_BUDGET="${PK_FETCH_BUDGET:-180}"
FETCH_DELAY="${PK_FETCH_DELAY:-5}"

log() { echo "pk_update: $*"; }

set_git_option() {
    [ "$(git config --local --get "$1")" = "$2" ] || git config --local "$1" "$2"
}

# Répare les dégâts typiques d'une coupure de courant.
repair() {
    # Verrous git abandonnés (on détient le verrou de mise à jour).
    if ! pgrep -x git >/dev/null 2>&1; then
        find .git -name '*.lock' -type f -delete
    fi

    if ! git rev-parse -q --verify HEAD >/dev/null; then
        log "ERREUR: dépôt git illisible, réinstallation nécessaire (doc/INSTALLATION.md)"
        return 1
    fi

    set_git_option core.fileMode false
    set_git_option core.fsyncObjectFiles true

    # Index illisible : on le reconstruit.
    if ! git status --porcelain >/dev/null 2>&1; then
        log "index git corrompu, reconstruction"
        rm -f .git/index
        git reset -q || return 1
    fi

    # Fichiers suivis vidés, modifiés ou supprimés. On ne réécrit que si besoin.
    git update-index -q --refresh >/dev/null 2>&1
    if ! git diff --quiet HEAD --; then
        log "fichiers à restaurer :"
        git diff --name-only HEAD -- | head -n 20
        touch "$PENDING"
        git reset -q --hard HEAD || return 1
    fi

    # Caches Laravel vides (non suivis par git) : ils seront régénérés.
    if [ -n "$(find www/bootstrap/cache www/storage/framework -type f -name '*.php' -empty -print -delete 2>/dev/null)" ]; then
        log "caches vides supprimés"
        touch "$PENDING"
    fi
}

# Ne touche qu'aux fichiers dont les droits sont faux : un chown/chmod récursif
# à chaque démarrage forçait git à réécrire tous les fichiers.
fix_permissions() {
    $SUDO find "$APP_DIR" ! -group www-data -exec chgrp -h www-data {} +
    $SUDO find www/storage www/bootstrap/cache ! -type l ! -perm -777 -exec chmod 777 {} +
    git update-index -q --refresh >/dev/null 2>&1
}

wait_network() {
    i=0
    while [ "$i" -lt 15 ]; do
        getent hosts github.com >/dev/null 2>&1 && return 0
        i=$((i + 1))
        sleep 2
    done
    return 1
}

# Refuse une version manifestement cassée avant de l'installer.
validate_rev() {
    for f in startup/pk_update.sh core/pk_socketio_server.py core/pk_socketio_client_ardbox.py \
             www/public/index.php www/public/js/app.js; do
        size=$(git cat-file -s "$1:$f" 2>/dev/null) && [ "$size" -gt 0 ] || { log "fichier absent ou vide : $f"; return 1; }
    done
    for f in $(git ls-tree --name-only "$1" startup/ | grep '\.sh$'); do
        git show "$1:$f" | sh -n || { log "erreur de syntaxe : $f"; return 1; }
    done
    for f in $(git ls-tree --name-only "$1" core/ | grep '\.py$'); do
        git show "$1:$f" | python3 -c 'import sys; compile(sys.stdin.buffer.read(), sys.argv[1], "exec")' "$f" \
            || { log "erreur de syntaxe : $f"; return 1; }
    done
}

# Horloge insensible aux remises à l'heure (la station se synchronise au démarrage).
seconds() {
    cut -d. -f1 /proc/uptime 2>/dev/null || date +%s
}

# Certains réseaux coupent le téléchargement en cours de route : on insiste, sans
# retarder le démarrage du serveur au-delà de $FETCH_BUDGET secondes.
download() {
    deadline=$(($(seconds) + FETCH_BUDGET))
    try=1
    while :; do
        left=$((deadline - $(seconds)))
        [ "$left" -gt 0 ] || return 1
        [ "$left" -le 120 ] || left=120
        timeout "$left" git fetch -q origin "$BRANCH" && return 0
        log "téléchargement interrompu (essai $try/$FETCH_TRIES)"
        [ "$try" -lt "$FETCH_TRIES" ] || return 1
        sleep $((try * FETCH_DELAY))
        try=$((try + 1))
    done
}

# Réglage des adaptateurs réseau à problème, avant tout téléchargement.
fix_network() {
    [ -s core/pk_net.py ] || return 0
    $SUDO python3 core/pk_net.py || log "réglage réseau impossible"
}

fetch_code() {
    wait_network
    online=$?
    # Même sans internet : le réseau du site en profite aussi.
    fix_network
    if [ "$online" -ne 0 ]; then
        log "pas de réseau, mise à jour ignorée"
        return 0
    fi
    if ! download; then
        log "échec du téléchargement, mise à jour ignorée"
        return 0
    fi
    new=$(git rev-parse FETCH_HEAD)
    if [ "$(git rev-parse HEAD)" != "$new" ]; then
        if [ "$new" = "$(cat "$BAD_REV" 2>/dev/null)" ]; then
            log "version $(git log -1 --format='%h' "$new") déjà rejetée, en attente d'une suivante"
            return 0
        fi
        if ! validate_rev "$new"; then
            log "ERREUR: nouvelle version rejetée"
            echo "$new" > "$BAD_REV"
            return 0
        fi
        log "nouvelle version : $(git log -1 --format='%h %s' "$new")"
        # On garde la dernière version confirmée tant que l'essai n'est pas terminé.
        if [ ! -s "$PROBATION" ]; then
            git rev-parse HEAD > "$PROBATION"
        fi
        touch "$PENDING"
        sync
        git reset -q --hard "$new" || return 1
    fi
}

backup_database() {
    db="$APP_DIR/www/database/database.sqlite"
    [ -s "$db" ] || return 0
    mkdir -p "$BACKUP_DIR" || return 1
    python3 - "$db" "$BACKUP_DIR/database-$(date +%Y%m%d-%H%M%S).sqlite" <<'PY' || return 1
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
dst.close()
PY
    # On garde les 5 dernières.
    ls -1t "$BACKUP_DIR"/database-*.sqlite | tail -n +6 | xargs -r rm -f
}

# Dépendances et migrations, uniquement après un changement. Le témoin $PENDING
# reste en place tant que tout n'a pas réussi (coupure pendant la mise à jour).
apply_update() {
    [ -f "$PENDING" ] || [ ! -s www/vendor/autoload.php ] || return 0
    if ! backup_database; then
        log "ERREUR: sauvegarde de la base impossible, migrations annulées"
        return 1
    fi
    (
        cd www &&
        timeout 600 composer install --no-interaction --prefer-dist --optimize-autoloader &&
        php artisan migrate --force &&
        php artisan config:clear &&
        php artisan optimize:clear
    ) || { log "ERREUR: installation incomplète, nouvel essai au prochain lancement"; return 1; }
    rm -f "$PENDING"
    log "mise à jour appliquée"
}

# Installe les services modifiés : un "git pull" seul ne les met pas à jour.
# Pris en compte au prochain redémarrage des services.
install_units() {
    changed=""
    for f in startup/*.service startup/*.timer; do
        [ -s "$f" ] || continue
        name=${f##*/}
        cmp -s "$f" "$UNIT_DIR/$name" && continue
        $SUDO cp "$f" "$UNIT_DIR/$name" || return 1
        log "service installé : $name"
        changed="$changed $name"
    done
    # Le contrôle de santé est exécuté depuis une copie hors du dépôt, remplacée
    # seulement par une version confirmée.
    if [ -s startup/pk_healthcheck.sh ] && { [ ! -s "$PROBATION" ] || [ ! -s "$LIB_DIR/pk_healthcheck.sh" ]; } \
       && ! cmp -s startup/pk_healthcheck.sh "$LIB_DIR/pk_healthcheck.sh"; then
        $SUDO mkdir -p "$LIB_DIR" && $SUDO cp startup/pk_healthcheck.sh "$LIB_DIR/pk_healthcheck.sh" || return 1
    fi
    [ -n "$changed" ] || return 0
    $SUDO $SYSTEMCTL daemon-reload
    $SUDO $SYSTEMCTL enable $changed >/dev/null 2>&1
    for name in pk_healthcheck.timer pk_agent.service; do
        case "$changed " in
            *" $name "*) $SUDO $SYSTEMCTL start --no-block "$name" ;;
        esac
    done
}

main() {
    # Un seul lancement à la fois.
    exec 9>>"$LOCK_FILE"
    flock -w 800 9 || { log "une autre mise à jour est en cours"; return 0; }

    cd "$APP_DIR" || return 0
    repair || return 0
    fix_permissions
    fetch_code
    fix_permissions
    apply_update
    install_units || log "ERREUR: installation des services impossible"
    sync
    log "terminé, version $(git log -1 --format='%h')"
}

# Tout est dans main : le script peut être remplacé par git pendant son exécution.
main
exit 0
