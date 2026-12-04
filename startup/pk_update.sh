#!/bin/sh
# Mise à jour et auto-réparation de la station Phytokiller.
# Lancé par pk_server.service avant le serveur. Ne bloque jamais le démarrage :
# en cas d'échec, on garde la version en place et on réessaie la prochaine fois.

APP_DIR="${PK_APP_DIR:-/var/www/html/pk_pi}"
BRANCH="${PK_BRANCH:-master}"
BACKUP_DIR="${PK_BACKUP_DIR:-/home/pi/pk_db_backups}"
LOCK_FILE="${PK_LOCK_FILE:-/tmp/pk_update.lock}"
PENDING=".git/pk_update_pending"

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
    sudo -n find "$APP_DIR" ! -group www-data -exec chgrp -h www-data {} +
    sudo -n find www/storage www/bootstrap/cache ! -type l ! -perm -777 -exec chmod 777 {} +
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

fetch_code() {
    if ! wait_network; then
        log "pas de réseau, mise à jour ignorée"
        return 0
    fi
    if ! timeout 120 git fetch -q origin "$BRANCH"; then
        log "échec du téléchargement, mise à jour ignorée"
        return 0
    fi
    if [ "$(git rev-parse HEAD)" != "$(git rev-parse FETCH_HEAD)" ]; then
        log "nouvelle version : $(git log -1 --format='%h %s' FETCH_HEAD)"
        touch "$PENDING"
        sync
        git reset -q --hard FETCH_HEAD || return 1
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
    sync
    log "terminé, version $(git log -1 --format='%h')"
}

# Tout est dans main : le script peut être remplacé par git pendant son exécution.
main
exit 0
