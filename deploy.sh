#!/bin/bash
# Schiebt web/ nach machar.at (/srv/http/machar.at).
# Wurzel, Zertifikat und vhost legt einmal dotfiles: setup-server.sh machart.
# Die Wurzel gehoert dem ausrollenden Nutzer, Gruppe http (setgid), nginx liest nur.
set -euo pipefail
cd "$(dirname "$0")"
# Die API (server/machart_daten.json) muss zum app.js passen, das hier rausgeht,
# sonst zeigen Seite und API verschiedene Woerter oder Plaketten.
python3 -I -c "import sys; sys.path.insert(0, 'server'); import kern; sys.exit(0 if kern.app_js_passt('web/app.js') else 1)" \
    || { echo "FEHLER: server/machart_daten.json passt nicht zu web/app.js -- python3 -I werkzeuge/kern-bauen.py, committen, dann dotfiles: setup-server.sh machart" >&2; exit 1; }
rsync -rlt --delete --chmod=D2750,F640 --exclude='.*' web/ server.example.org:/srv/http/machar.at/
echo "ausgerollt: https://machar.at"
