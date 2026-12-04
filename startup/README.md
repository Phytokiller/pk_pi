# Démarrage de la station

| Fichier | Rôle |
| --- | --- |
| `pk_server.service` | Lance `pk_update.sh`, puis le serveur socket.io (port 5000) |
| `pk_client_ardbox.service` | Pont entre l'ardbox (série `/dev/ttyAMA3`) et le serveur |
| `pk_chromium.service` | Écran en mode kiosque, ouvert quand le web répond |
| `pk_agent.service` | Suivi à distance (`core/pk_agent.py`) |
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

Un téléchargement coupé par le réseau est retenté (5 essais, 3 minutes au plus). S'il échoue
encore, la station démarre avec la version en place et réessaie à la mise à jour suivante.

Les adaptateurs réseau USB Realtek (`r8152`) coupaient les gros transferts : avant le
téléchargement, `core/pk_net.py` confie au processeur la vérification des données reçues. Si un
adaptateur est rebranché en marche, relancer « Mise à jour » ou redémarrer.

## Réseau du site

Le port 5000 reste lisible depuis le réseau (suivi, manager), mais seule la station peut donner des
ordres ; les autres postes ne peuvent que demander la synchronisation (`core/pk_system.py`).

Si le réseau bloque les serveurs d'heure, la station se recale sur la date du manager
(`core/pk_clock.py`). Le détail des erreurs web est masqué ; pour déboguer, ajouter `PK_DEBUG=true`
à `www/.env`.

## Sauvegardes

La base n'est pas restaurée automatiquement (les traitements récents seraient perdus) : les migrations
doivent rester compatibles avec la version précédente. Copies dans `/home/pi/pk_db_backups/`.

Journal : `journalctl -u pk_server -u pk_healthcheck | grep pk_`

## Suivi à distance

- **Sur le réseau du site**, même sans internet : `http://phytokiller.local/live.html` (lecture seule).
- **Depuis le manager**, si la station a internet : elle envoie son état à l'adresse de
  `core/pk_agent.json`. Le rattachement à un compte se confirme dans le manager, page « Stations »,
  en vérifiant le code affiché par `live.html`.

Depuis cette page, l'administrateur du compte peut aussi demander un **calibrage**, une **mise à
jour** ou un **redémarrage**. La station vient chercher la demande (rien n'entre depuis internet),
la refuse pendant un traitement, ne l'exécute qu'une fois et l'abandonne après 5 minutes. Un
calibrage n'est enregistré qu'une fois confirmé par la chaudière (`core/pk_commands.py`).

L'agent lit la base en lecture seule et n'émet sur le serveur local que pour lire les réglages au
repos ou appliquer un calibrage. Son identité est dans `/home/pi/.phytokiller/`.
Tests : `python3 core/test/test_pk_agent.py` et `python3 core/test/test_pk_commands.py`.

Installation complète et dépannage : [doc/INSTALLATION.md](../doc/INSTALLATION.md).
