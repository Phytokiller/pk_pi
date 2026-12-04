"""Commandes demandées depuis le manager : calibrage, redémarrage, mise à jour.

La station va les chercher elle-même (réponse à l'envoi de son état) : rien
n'entre depuis internet. Seules les trois commandes ci-dessous existent, leurs
paramètres sont bornés, rien n'interrompt un bain et chaque commande n'est
exécutée qu'une fois, même après un redémarrage.
"""
import json
import os
import subprocess
import urllib.request

LOCAL_API = os.environ.get("PK_LOCAL_API", "http://localhost/api/calibration")

# Bornes acceptées par le firmware de l'Ardbox
LIMITS = {"T1offset": (-20.0, 20.0), "T2offset": (-20.0, 20.0), "Tboiler": (10.0, 90.0)}

SYSTEM = {
    "reboot": (["sudo", "-n", "reboot"], "Redémarrage de la station demandé"),
    "update": (["sudo", "-n", "systemctl", "restart", "--no-block", "pk_server.service"],
               "Mise à jour lancée, la station redémarre ses services"),
}

WARMUP = 15        # secondes d'écoute avant de pouvoir affirmer qu'aucun bain ne tourne
SERVER_LOST = 60   # serveur local absent : redémarrage et mise à jour servent à réparer
HISTORY = 50


def calibration(params):
    """Paramètres validés, ou None."""
    if not isinstance(params, dict):
        return None
    result = {}
    for name, (low, high) in LIMITS.items():
        value = params.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            return None
        result[name] = round(float(value), 2)
    return result


class Journal:
    """Commandes déjà reçues et résultats pas encore transmis."""

    def __init__(self, directory, write):
        self.path = os.path.join(directory, "commands.json")
        self.write = write
        try:
            with open(self.path) as f:
                self.entries = [e for e in json.load(f) if isinstance(e, dict) and "id" in e]
        except FileNotFoundError:
            self.entries = []
        except (OSError, ValueError, TypeError):
            # Journal illisible : on ne sait plus ce qui a été fait
            self.entries = []

    def find(self, command_id):
        return next((e for e in self.entries if e["id"] == command_id), None)

    def record(self, command_id, ok, message):
        entry = {"id": command_id, "ok": ok, "message": message[:200], "sent": False}
        entries = [e for e in self.entries if e["id"] != command_id] + [entry]
        self.write(self.path, json.dumps(entries[-HISTORY:]))
        self.entries = entries[-HISTORY:]

    def pending(self):
        return [{k: e[k] for k in ("id", "ok", "message")} for e in self.entries if not e["sent"]][:20]

    def acknowledge(self, results):
        ids = {r["id"] for r in results}
        if not ids:
            return
        for e in self.entries:
            if e["id"] in ids:
                e["sent"] = True
        self.write(self.path, json.dumps(self.entries))


def save_to_station(values):
    """Enregistre le calibrage dans la base de la station, via l'application locale."""
    request = urllib.request.Request(
        LOCAL_API,
        data=json.dumps(values).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        # L'application répond 200 à certaines erreurs : seul 204 confirme
        if response.status != 204:
            raise OSError("calibrage non enregistré (HTTP %s)" % response.status)


class Runner:
    def __init__(self, station, journal, emit, report, save=save_to_station, run=subprocess.call):
        self.station = station
        self.journal = journal
        self.emit = emit      # envoi vers le serveur socket.io local
        self.report = report  # transmission immédiate des résultats au manager
        self.save = save
        self.run = run

    def refusal(self, kind):
        """Raison de ne pas exécuter maintenant, ou None."""
        connected, since = self.station.link()
        if self.station.snapshot()["processing"]:
            return "Refusé : un traitement est en cours"
        if connected and since >= WARMUP:
            return None
        if kind != "calibrate" and not connected and since >= SERVER_LOST:
            return None
        return "Refusé : la station vient de démarrer ou son serveur local est indisponible, réessayez dans une minute"

    def handle(self, command):
        if not isinstance(command, dict) or not isinstance(command.get("id"), str):
            return
        command_id, kind = command["id"], command.get("type")
        known = self.journal.find(command_id)
        if known:  # déjà traitée : on renvoie seulement le résultat
            self.journal.record(command_id, known["ok"], known["message"])
            return
        if kind != "calibrate" and kind not in SYSTEM:
            self.journal.record(command_id, False, "Commande inconnue de cette station")
            return
        reason = self.refusal(kind)
        if reason:
            self.journal.record(command_id, False, reason)
            return
        if kind == "calibrate":
            self.calibrate(command_id, command.get("params"))
        else:
            self.system(command_id, kind)

    def system(self, command_id, kind):
        argv, message = SYSTEM[kind]
        # Noté AVANT l'exécution : si le journal ne peut pas être écrit, on
        # n'exécute pas, sinon la commande pourrait revenir après le redémarrage.
        self.journal.record(command_id, True, message)
        self.report()
        if self.run(argv) != 0:
            self.journal.record(command_id, False, "La station n'a pas pu exécuter la commande")

    def calibrate(self, command_id, params):
        values = calibration(params)
        if values is None:
            self.journal.record(command_id, False, "Refusé : valeurs hors limites")
            return
        self.journal.record(command_id, False, "Calibrage interrompu, vérifiez les réglages")
        try:
            self.emit("setSettings", values)
            self.station.wait(3)
            self.station.forget_settings()
            self.emit("getSettings", {"getSettings": True})
            applied = self.station.wait_settings(10)
        except Exception:
            self.journal.record(command_id, False, "Impossible de communiquer avec le serveur local")
            return
        if applied is None or any(abs(applied[k] - values[k]) > 0.02 for k in values):
            self.journal.record(command_id, False, "Non confirmé par la chaudière, vérifiez les réglages")
            return
        try:
            self.save(values)
        except Exception:
            self.journal.record(command_id, False, "Appliqué à la chaudière mais non enregistré sur la station")
            return
        self.journal.record(command_id, True, "Calibrage confirmé par la chaudière")
