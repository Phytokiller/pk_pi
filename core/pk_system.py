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


def is_local(environ):
    """La connexion vient-elle de la station elle-même ?"""
    address = (environ or {}).get('REMOTE_ADDR', '')
    return address == '::1' or address.startswith('127.')


class Gate:
    """Réserve les ordres à la station (écran, ardbox, suivi à distance).

    Les autres postes du réseau peuvent toujours écouter ; seuls les évènements
    non protégés leur sont ouverts. Une connexion inconnue est refusée.
    """

    def __init__(self):
        self.local = set()

    def connect(self, sid, environ):
        if is_local(environ):
            self.local.add(sid)

    def disconnect(self, sid):
        self.local.discard(sid)

    def local_only(self, handler):
        def guarded(sid, *args):
            if sid not in self.local:
                print('évènement refusé à un autre poste du réseau (%s)' % sid)
                return None
            return handler(sid, *args)
        return guarded
