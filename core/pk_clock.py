#!/usr/bin/env python3
"""Heure de secours pour les réseaux qui bloquent les serveurs d'heure (NTP).

Chaque réponse du manager porte sa date. Si la station s'en écarte et que NTP
n'a pas pu la synchroniser, elle se recale dessus, jamais pendant un bain. La
connexion est chiffrée et vérifiée : une horloge trop fausse pour la valider
(pile de sauvegarde vide) n'est pas corrigée. Hors ligne, rien ne change.
"""
import email.utils
import subprocess
import time

TOLERANCE = 30  # secondes d'écart acceptées


def output(argv):
    return subprocess.check_output(argv, timeout=10).decode().strip()


def drift(date_header, now):
    """Secondes à ajouter à l'horloge, ou None si la date est illisible."""
    try:
        return email.utils.parsedate_to_datetime(date_header).timestamp() - now
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def adjust(date_header, busy, now=time.time, read=output, run=subprocess.call):
    """Recale l'horloge si nécessaire. Retourne la correction appliquée, ou None."""
    if busy or not date_header:
        return None
    seconds = drift(date_header, now())
    if seconds is None or abs(seconds) <= TOLERANCE:
        return None
    try:
        if read(["timedatectl", "show", "-p", "NTPSynchronized", "--value"]) != "no":
            return None
    except (OSError, subprocess.SubprocessError):
        return None
    if run(["sudo", "-n", "date", "-u", "-s", "@%d" % round(now() + seconds)]) != 0:
        return None
    run(["sudo", "-n", "hwclock", "-w", "-u"])  # conservée après coupure de courant
    return int(round(seconds))
