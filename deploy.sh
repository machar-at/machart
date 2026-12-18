#!/bin/bash
# Schiebt web/ nach machar.at (/srv/http/machar.at).
# Wurzel, Zertifikat und vhost legt einmal dotfiles: setup-server.sh machart.
# Die Wurzel gehoert dem ausrollenden Nutzer, Gruppe http (setgid), nginx liest nur.
set -euo pipefail
cd "$(dirname "$0")"
rsync -rlt --delete --chmod=D2750,F640 --exclude='.*' web/ server.example.org:/srv/http/machar.at/
echo "ausgerollt: https://machar.at"
