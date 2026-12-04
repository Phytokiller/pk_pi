"""Commandes système que l'écran de la station a le droit de demander.

Le serveur websocket est accessible depuis le réseau local : sans cette liste,
n'importe quel poste du réseau pourrait exécuter une commande sur la station.
Ces textes doivent rester identiques à ceux de www/resources/js/Pages/Setting.vue.
"""

ALLOWED_COMMANDS = (
    'sudo reboot',
    'sudo systemctl restart pk_server.service && '
    'sudo systemctl restart pk_client_ardbox.service && '
    'sudo systemctl restart pk_chromium.service',
)


def allowed_command(data):
    """Retourne la commande demandée si elle est autorisée, sinon None."""
    if not isinstance(data, dict):
        return None
    command = data.get('cmd')
    return command if command in ALLOWED_COMMANDS else None
