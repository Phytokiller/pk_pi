# Démarrage de la station

| Fichier | Rôle |
| --- | --- |
| `pk_server.service` | Lance `pk_update.sh`, puis le serveur socket.io (port 5000) |
| `pk_client_ardbox.service` | Pont entre l'ardbox (série `/dev/ttyAMA3`) et le serveur |
| `pk_chromium.service` | Écran en mode kiosque, ouvert quand le web répond |
| `pk_update.sh` | Auto-réparation, mise à jour depuis `master`, sauvegarde de la base, migrations |
| `nginx-default.conf` | Configuration nginx de la station |

Après un changement d'un fichier `.service`, le `git pull` ne suffit pas :

```sh
sh /var/www/html/pk_pi/startup/install_service.sh
```

Installation complète et dépannage : [doc/INSTALLATION.md](../doc/INSTALLATION.md).
