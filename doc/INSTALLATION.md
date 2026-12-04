# Station Phytokiller : installation, réinstallation, dépannage

> **ATTENTION** : les écrans Chipsee avec Pi intégré utilisent une image système spéciale.
> **Ne pas faire de mise à niveau du système** (`apt upgrade`, `rpi-update`, changement de version).

## 1. Matériel et logiciel de référence

Relevé sur une station en fonctionnement (décembre 2026).

| Élément | Valeur |
| --- | --- |
| Matériel | Raspberry Pi Compute Module 4 (eMMC 32 Go) dans un écran Chipsee 1024×600 |
| Carte d'E/S | Ardbox Industrial Shields (USB pour la programmation, RS-485 sur `/dev/ttyAMA3` à 38400 bauds) |
| Système | Raspbian 10 buster (image Chipsee, `/opt/chipsee`) |
| Web | nginx 1.14.2, PHP 8.0.12 (FPM, extensions sqlite3, xml, curl), Composer 2.1.9 |
| Python | 3.7.3, python-socketio 4.4.0, python-engineio 3.11.2, eventlet 0.32.0, pyserial 3.4 |
| Divers | Chromium 84, git 2.20, omxplayer (sons), Node 14 (inutile pour faire tourner la station) |
| Application | `/var/www/html/pk_pi`, lien `/home/pi/pk_pi` (utilisé pour les sons) |
| Base de données | `www/database/database.sqlite` (non suivie par git : **à sauvegarder**) |

Services : `pk_server` (mise à jour puis socket.io, port 5000), `pk_client_ardbox` (série ↔ socket.io),
`pk_chromium` (écran en kiosque sur `http://127.0.0.1`). Voir [startup/README.md](../startup/README.md).

## 2. Réinstallation : choisir la méthode

1. **Cloner une image de l'eMMC** d'une station saine : la méthode la plus sûre. Le CM4 passe en mode
   USB avec [rpiboot](https://github.com/raspberrypi/usbboot), puis l'eMMC se copie avec Raspberry Pi
   Imager ou `dd`. La manipulation sur le boîtier Chipsee est à vérifier dans la documentation Chipsee.
   *Aucune image n'a encore été faite : à faire dès qu'une station est disponible.*
2. **Repartir de l'image Chipsee** (buster) fournie par Chipsee, puis suivre la section 3.

Buster est en fin de vie : certains dépôts apt ont pu être déplacés ou archivés. La procédure de la
section 3 n'a pas été rejouée sur une machine vierge.

## 3. Installation à partir de l'image Chipsee

### 3.1 Réglages système (`sudo raspi-config`)

- Hostname : `phytokiller`
- Interface Options : activer SSH (et VNC si souhaité)
- Boot : bureau avec connexion automatique de l'utilisateur `pi`

Changer le mot de passe par défaut de `pi`.

### 3.2 `/boot/config.txt`

Référence complète : [config/boot-config.txt](config/boot-config.txt). Comparer avant de copier, car
elle dépend du modèle d'écran Chipsee. Lignes importantes : `enable_uart=1`, `dtoverlay=miniuart-bt`,
`dtoverlay=uart3` (liaison ardbox), `i2c-rtc`, `gt9xx` (tactile), `pwm-backlight`, `hdmi_*` (écran),
`dwc2,dr_mode=host` (USB). Ajouter `i2c-dev` dans `/etc/modules`.

### 3.3 Horloge (pile CR1220)

```sh
sudo apt-get -y remove fake-hwclock
sudo timedatectl set-time 'AAAA-MM-JJ HH:MM:SS'
sudo hwclock -w
```

Ajouter `sudo hwclock -s` dans `/etc/rc.local`, avant `exit 0`.

### 3.4 Réseau

DHCP par défaut. Une IP fixe se règle dans `/etc/dhcpcd.conf` (à reprendre de la sauvegarde selon le
site). La station a besoin d'accéder à `github.com` pour se mettre à jour, mais démarre sans.

### 3.5 Paquets

```sh
sudo apt update
sudo apt install -y lsb-release apt-transport-https ca-certificates wget curl git omxplayer chromium-browser python3-pip python3-serial
sudo wget -O /etc/apt/trusted.gpg.d/php.gpg https://packages.sury.org/php/apt.gpg
echo "deb https://packages.sury.org/php/ buster main" | sudo tee /etc/apt/sources.list.d/php.list
sudo apt update
sudo apt install -y nginx php8.0-fpm php8.0-cli php8.0-xml php8.0-curl php8.0-sqlite3 php8.0-mbstring
```

Composer :

```sh
wget -O /tmp/composer-setup.php https://getcomposer.org/installer
sudo php /tmp/composer-setup.php --install-dir=/usr/local/bin --filename=composer --2.2
```

Python :

```sh
pip3 install --user python-socketio==4.4.0 python-engineio==3.11.2
sudo pip3 install eventlet==0.32.0
```

### 3.6 Application

```sh
sudo groupadd -f www-data
sudo usermod -a -G www-data pi
sudo mkdir -p /var/www/html
sudo chown -R pi:www-data /var/www
sudo chmod -R g+rwX /var/www
sudo find /var/www -type d -exec chmod g+s {} +
cd /var/www/html
git clone https://github.com/Phytokiller/pk_pi.git
ln -s /var/www/html/pk_pi /home/pi/pk_pi
cd pk_pi/www
composer install --no-interaction --prefer-dist --optimize-autoloader
```

Base de données : **restaurer la sauvegarde** (section 5). Pour une station neuve seulement :

```sh
touch database/database.sqlite
php artisan migrate --force
sudo chgrp www-data database database/database.sqlite
sudo chmod 775 database database/database.sqlite
```

### 3.7 nginx

```sh
sudo cp /var/www/html/pk_pi/startup/nginx-default.conf /etc/nginx/sites-available/default
sudo nginx -t && sudo systemctl enable --now php8.0-fpm nginx && sudo systemctl reload nginx
```

### 3.8 Services

`pi` doit pouvoir utiliser `sudo` sans mot de passe (réglage par défaut de Raspbian).

```sh
sh /var/www/html/pk_pi/startup/install_service.sh
sudo reboot
```

### 3.9 Ardbox (seulement si la carte est à reprogrammer)

Sources : dépôt `Phytokiller/pk_arduino`, dossier `_pk_ardbox`. Arduino IDE 1.8.16, gestionnaire de
cartes `https://apps.industrialshields.com/main/arduino/boards/package_industrialshields_index.json`,
paquet `industrialshields` 1.1.38, carte `ardbox` (`ardboxrelayhfplus485`), bibliothèque `PID_v2` 2.0.1.

## 4. Vérifications

```sh
systemctl is-active pk_server pk_client_ardbox pk_chromium nginx php8.0-fpm
journalctl -u pk_server -b | grep pk_update
curl -I http://127.0.0.1/
ls -l /dev/ttyAMA3
```

À l'écran : les températures T1 et T2 s'affichent et changent, les voyants Capot et Chaudière réagissent.

## 5. Sauvegarde et restauration

### Sauvegarder la base

Depuis la Pi (copie cohérente même si la station tourne) :

```sh
python3 -c "import sqlite3;s=sqlite3.connect('/var/www/html/pk_pi/www/database/database.sqlite');d=sqlite3.connect('/home/pi/database-backup.sqlite');s.backup(d)"
```

Puis la rapatrier avec `scp`. La mise à jour garde aussi les 5 dernières copies avant migration dans
`/home/pi/pk_db_backups/` : elles ne protègent pas d'une panne de la Pi.

### Archive système (`system.tar.gz`)

Contient `/boot`, `/etc`, `/opt/chipsee`, `/usr/local`, `/home/pi` (hors caches, téléchargements, clés
SSH) et `/var/www/html/pk_pi` (hors base, fournie à part). Les mots de passe système et les clés SSH du
serveur en sont exclus. Elle peut contenir d'autres secrets (réseau, VNC) : **ne jamais la publier**.

C'est une source pour récupérer des fichiers, pas une image à écraser sur le système. Extraire à part :

```sh
mkdir restauration && tar -xzf system.tar.gz -C restauration
```

### Restaurer la base

```sh
sudo systemctl stop pk_chromium pk_client_ardbox pk_server
cp /home/pi/database-backup.sqlite /var/www/html/pk_pi/www/database/database.sqlite
sudo chgrp www-data /var/www/html/pk_pi/www/database/database.sqlite
sudo chmod 775 /var/www/html/pk_pi/www/database/database.sqlite
sudo systemctl start pk_server pk_client_ardbox pk_chromium
```

## 6. Dépannage

| Symptôme | Cause probable | Action |
| --- | --- | --- |
| Services en échec, fichiers de 0 octet | Coupure de courant pendant une écriture | `sudo systemctl restart pk_server` (restauration automatique) |
| Écran blanc | Page chargée avant que l'application soit prête | `sudo systemctl restart pk_chromium` |
| `dépôt git illisible` dans le journal | Dépôt git abîmé | Recloner (ci-dessous) |
| Erreur PHP après coupure, `vendor` abîmé | Dépendances incomplètes | `rm -rf www/vendor` puis `sudo systemctl restart pk_server` |
| Pas de températures | Liaison RS-485 ou ardbox | `journalctl -u pk_client_ardbox -b`, vérifier le câblage |

Recloner sans perdre la base :

```sh
sudo systemctl stop pk_chromium pk_client_ardbox pk_server
cd /var/www/html && mv pk_pi pk_pi.casse
git clone https://github.com/Phytokiller/pk_pi.git
cp pk_pi.casse/www/database/database.sqlite pk_pi/www/database/
sh pk_pi/startup/install_service.sh
```

## 7. Éviter la casse

- Éteindre avant de couper le courant : `sudo shutdown -h now`.
- `master` est déployée automatiquement sur les stations au démarrage : ne fusionner que du code testé.
- La mise à jour fait `git reset --hard` : toute modification locale d'un fichier suivi est perdue.
