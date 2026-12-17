#!/bin/bash
# Schiebt web/ nach machart.example.org (/srv/http/machart.example.org).
# Wurzel, Zertifikat und vhost legt einmal dotfiles: setup-server.sh machart.
# Die Wurzel gehoert dem ausrollenden Nutzer, Gruppe http (setgid), nginx liest nur.
set -euo pipefail
cd "$(dirname "$0")"
rsync -rlt --delete --chmod=D2750,F640 --exclude='.*' web/ server.example.org:/srv/http/machart.example.org/
echo "ausgerollt: https://machart.example.org"
