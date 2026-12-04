#!/bin/sh
# Installe (ou met à jour) les services systemd. Peut être relancé sans risque.
set -e
cd "$(dirname "$0")"

sudo groupadd -f www-data
sudo usermod -a -G www-data pi

sudo cp pk_server.service pk_client_ardbox.service pk_chromium.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable pk_server.service pk_client_ardbox.service pk_chromium.service
sudo systemctl reset-failed pk_server.service pk_client_ardbox.service pk_chromium.service || true
sudo systemctl restart pk_server.service
sudo systemctl restart pk_client_ardbox.service pk_chromium.service
sudo sync
