#!/usr/bin/env python3
"""Contourne un défaut des adaptateurs réseau USB Realtek (pilote r8152).

Sur les stations qui en utilisent un, la vérification des données reçues faite
par l'adaptateur coupe les gros transferts (mises à jour, sauvegardes, pages).
On la confie au processeur. Les autres interfaces ne sont pas touchées, rien
n'est écrit sur la station : le réglage est réappliqué à chaque lancement de
pk_update.sh. À lancer avec les droits root.
"""
import ctypes
import fcntl
import os
import socket
import struct

DRIVERS = ("r8152",)
SIOCETHTOOL = 0x8946
GET_RX_CHECKSUM = 0x14
SET_RX_CHECKSUM = 0x15


def affected(sys_net="/sys/class/net"):
    """Interfaces gérées par un pilote concerné."""
    result = []
    try:
        names = sorted(os.listdir(sys_net))
    except OSError:
        return result
    for name in names:
        driver = os.path.join(sys_net, name, "device", "driver")
        if os.path.exists(driver) and os.path.basename(os.path.realpath(driver)) in DRIVERS:
            result.append(name)
    return result


def ethtool(sock, interface, command, value=0):
    data = ctypes.create_string_buffer(struct.pack("II", command, value))
    request = struct.pack("16sP", interface.encode(), ctypes.addressof(data))
    fcntl.ioctl(sock, SIOCETHTOOL, request + bytes(40 - len(request)))
    return struct.unpack("II", data.raw[:8])[1]


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    status = 0
    for interface in affected():
        try:
            if ethtool(sock, interface, GET_RX_CHECKSUM):
                ethtool(sock, interface, SET_RX_CHECKSUM, 0)
                print("pk_net: %s, vérification en réception confiée au processeur" % interface)
        except OSError as e:
            print("pk_net: %s non réglable (%s)" % (interface, e.strerror))
            status = 1
    sock.close()
    return status


if __name__ == "__main__":
    raise SystemExit(main())
