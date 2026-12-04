#!/usr/bin/env python3
"""Suivi à distance : transmet l'état de la station au manager.

Purement passif : écoute le serveur socket.io local sans jamais rien émettre,
lit la base en lecture seule et envoie l'état en HTTPS. Sans internet ou en cas
de panne de ce service, la station fonctionne normalement.
Aucun réglage manuel : la station génère son identité au premier lancement.
"""
import hashlib
import json
import os
import secrets
import socket
import sqlite3
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid

APP_DIR = os.environ.get("PK_APP_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.environ.get("PK_AGENT_DIR", "/home/pi/.phytokiller")
PUBLIC_DIR = os.environ.get("PK_PUBLIC_DIR") or os.path.join(APP_DIR, "www", "public")
SOCKET_URL = os.environ.get("PK_SOCKET_URL", "http://localhost:5000")

FAST = 3       # secondes entre deux envois pendant un bain ou après un changement
SLOW = 15      # au repos
MAX_BACKOFF = 60
REFUSED_BACKOFF = 600


def log(message):
    print("pk_agent: %s" % message, flush=True)


def manager_url():
    url = os.environ.get("PK_MANAGER_URL")
    if url is None:
        try:
            with open(os.path.join(APP_DIR, "core", "pk_agent.json")) as f:
                url = json.load(f).get("manager_url", "")
        except (OSError, ValueError):
            url = ""
    return url.rstrip("/")


def write_atomic(path, content, mode=0o600):
    """Écriture qui résiste à une coupure de courant."""
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, mode)
    os.replace(tmp, path)
    directory = os.open(os.path.dirname(path), os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def read_identity(path):
    try:
        with open(path) as f:
            data = json.load(f)
        if len(data["id"]) == 36 and len(data["secret"]) >= 32:
            return data
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def load_identity(directory=STATE_DIR):
    os.makedirs(directory, mode=0o700, exist_ok=True)
    main, backup = (os.path.join(directory, n) for n in ("identity.json", "identity.bak"))
    identity = read_identity(main) or read_identity(backup)
    if identity is None:
        identity = {"id": str(uuid.uuid4()), "secret": secrets.token_hex(32)}
        log("nouvelle identité de station")
    for path in (main, backup):
        if read_identity(path) != identity:
            write_atomic(path, json.dumps(identity))
    return identity


def pairing_code(identity):
    """Code affiché sur la station et dans le manager pour confirmer le rattachement."""
    return hashlib.sha256(identity["secret"].encode()).hexdigest()[:6].upper()


def publish_station_file(identity, directory=PUBLIC_DIR):
    content = json.dumps({"id": identity["id"], "code": pairing_code(identity)})
    path = os.path.join(directory, "station.json")
    try:
        with open(path) as f:
            if f.read() == content:
                return
    except OSError:
        pass
    try:
        write_atomic(path, content, 0o644)
    except OSError as e:
        log("impossible d'écrire station.json : %s" % e)


def known_accounts(app_dir=APP_DIR):
    path = os.path.join(app_dir, "www", "database", "database.sqlite")
    try:
        db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=1)
        try:
            return [int(row[0]) for row in db.execute("select id from accounts order by id limit 20")]
        finally:
            db.close()
    except (sqlite3.Error, ValueError, TypeError):
        return []


def version(app_dir=APP_DIR):
    try:
        return subprocess.check_output(
            ["git", "-C", app_dir, "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL
        ).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # n'envoie rien
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def number(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if -100 < result < 500 else None


class Station:
    """Dernier état entendu sur le serveur local."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.changed = threading.Event()
        self.sensors = None
        self.sensors_at = None
        self.door = None
        self.boiler = None
        self.processing = None
        self.processing_at = None

    def on_sensors(self, data):
        with self.lock:
            self.sensors = {"T1": number(data.get("T1")), "T2": number(data.get("T2"))}
            self.sensors_at = self.clock()

    def _set(self, name, value):
        with self.lock:
            if getattr(self, name) != value:
                setattr(self, name, value)
                self.changed.set()

    def on_door(self, data):
        self._set("door", bool(data.get("door")))

    def on_boiler(self, data):
        self._set("boiler", bool(data.get("boiler")))

    def on_processing(self, data):
        palettes = [
            {"number": str(p.get("number", "")), "account_id": p.get("account_id")}
            for p in (data.get("palettes") or [])[:50] if isinstance(p, dict)
        ]
        with self.lock:
            if self.processing is None:
                self.changed.set()
            self.processing = {
                "bath": str(data.get("bath", "")),
                "elapsed_time": str(data.get("elapsed_time", "")),
                "palettes": palettes,
            }
            self.processing_at = self.clock()

    def on_stop(self, data=None):
        self._set("processing", None)

    def snapshot(self):
        with self.lock:
            now = self.clock()
            # Sans nouvelles depuis 10 s, le bain n'est plus considéré en cours.
            running = self.processing is not None and now - self.processing_at < 10
            fresh = self.sensors_at is not None and now - self.sensors_at < 30
            return {
                "sensors": self.sensors if fresh else None,
                "door": self.door,
                "boiler": self.boiler,
                "processing": self.processing if running else None,
            }


def send(url, identity, payload, timeout=10):
    request = urllib.request.Request(
        url + "/api/stations/heartbeat",
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": "Bearer " + identity["secret"],
            "User-Agent": "phytokiller-station",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status


def payload_for(identity, station):
    return {
        "id": identity["id"],
        "version": version(),
        "local_ip": local_ip(),
        "accounts": known_accounts(),
        "state": station.snapshot(),
    }


def local_client(station):
    """Client d'écoute. À créer depuis le fil principal : la bibliothèque y installe
    un gestionnaire de signaux."""
    import socketio

    client = socketio.Client()
    client.on("sensors", station.on_sensors)
    client.on("door", station.on_door)
    client.on("boiler", station.on_boiler)
    client.on("/processing", station.on_processing)
    client.on("/stop", station.on_stop)
    return client


def listen(client):
    """Se connecte au serveur local et réessaie tant qu'il n'est pas là."""
    while True:
        try:
            client.connect(SOCKET_URL)
            client.wait()  # la bibliothèque se reconnecte seule
        except Exception:
            pass
        time.sleep(5)


def main():
    identity = load_identity()
    publish_station_file(identity)
    station = Station()
    threading.Thread(target=listen, args=(local_client(station),), daemon=True).start()

    url = manager_url()
    if not url:
        log("aucun manager configuré, suivi à distance désactivé")
    status = None
    backoff = FAST
    while True:
        station.changed.clear()
        publish_station_file(identity)
        delay = SLOW
        if url:
            payload = payload_for(identity, station)
            try:
                send(url, identity, payload)
                new_status, backoff = "connecté au manager", FAST
                delay = FAST if payload["state"]["processing"] else SLOW
            except urllib.error.HTTPError as e:
                new_status = "refusé par le manager (HTTP %s)" % e.code
                backoff = REFUSED_BACKOFF if e.code in (401, 403) else min(backoff * 2, MAX_BACKOFF)
                delay = backoff
            except Exception as e:  # hors ligne, DNS, TLS...
                new_status = "manager injoignable (%s)" % type(e).__name__
                backoff = min(backoff * 2, MAX_BACKOFF)
                delay = backoff
            # Journal seulement aux changements, pour ménager la mémoire eMMC.
            if new_status != status:
                log(new_status)
                status = new_status
        time.sleep(FAST)
        if delay > FAST:
            if backoff > FAST:
                time.sleep(delay - FAST)
            else:
                station.changed.wait(delay - FAST)


if __name__ == "__main__":
    main()
