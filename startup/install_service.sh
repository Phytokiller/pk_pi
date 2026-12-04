#!/bin/sh
# Installe (ou met à jour) les services systemd. Peut être relancé sans risque.
set -e
cd "$(dirname "$0")"

sudo groupadd -f www-data
sudo usermod -a -G www-data pi

sudo cp pk_server.service pk_client_ardbox.service pk_chromium.service pk_agent.service pk_healthcheck.service pk_healthcheck.timer /etc/systemd/system/
sudo mkdir -p /usr/local/lib/phytokiller
sudo cp pk_healthcheck.sh /usr/local/lib/phytokiller/
sudo systemctl daemon-reload
sudo systemctl enable pk_server.service pk_client_ardbox.service pk_chromium.service pk_agent.service pk_healthcheck.timer
sudo systemctl start pk_healthcheck.timer
sudo systemctl reset-failed pk_server.service pk_client_ardbox.service pk_chromium.service || true
sudo systemctl restart pk_server.service
sudo systemctl restart pk_client_ardbox.service pk_chromium.service
sudo systemctl restart pk_agent.service
sudo sync
