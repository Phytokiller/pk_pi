# Démarrage de la station

| Fichier | Rôle |
| --- | --- |
| `pk_server.service` | Lance `pk_update.sh`, puis le serveur socket.io (port 5000) |
| `pk_client_ardbox.service` | Pont entre l'ardbox (série `/dev/ttyAMA3`) et le serveur |
| `pk_chromium.service` | Écran en mode kiosque, ouvert quand le web répond |
| `pk_update.sh` | Auto-réparation, mise à jour depuis `master`, sauvegarde de la base, migrations |
| `pk_healthcheck.sh` + `.service` / `.timer` | Confirme une nouvelle version ou revient à la précédente |
| `nginx-default.conf` | Configuration nginx de la station |

`pk_update.sh` installe lui-même les services modifiés ; ils prennent effet au redémarrage suivant.
Sur une station restée sur l'ancien système, il faut deux redémarrages.

## Retour arrière automatique

1. Avant installation, une version incomplète ou avec une erreur de syntaxe est refusée.
2. Après installation, la version est « à l'essai ». Le contrôle (toutes les 5 min) vérifie le web,
   le serveur (port 5000) et le client ardbox s'il fonctionnait avant.
3. En cas d'échec, retour à la version précédente. La version rejetée est ignorée jusqu'au commit suivant.

La base n'est pas restaurée automatiquement (les traitements récents seraient perdus) : les migrations
doivent rester compatibles avec la version précédente. Copies dans `/home/pi/pk_db_backups/`.

Journal : `journalctl -u pk_server -u pk_healthcheck | grep pk_`

Installation complète et dépannage : [doc/INSTALLATION.md](../doc/INSTALLATION.md).
