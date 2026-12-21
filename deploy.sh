#!/bin/bash
# Baut aus web/ die Ausgabe (werkzeuge/ausgabe-bauen.py) und schiebt sie nach
# machar.at (/srv/http/machar.at).
# Wurzel, Zertifikat und vhost legt einmal dotfiles: setup-server.sh machart.
# Die Wurzel gehoert dem ausrollenden Nutzer, Gruppe http (setgid), nginx liest nur.
set -euo pipefail
cd "$(dirname "$0")"
# Die API (server/machart_daten.json) muss zum app.js passen, das hier rausgeht,
# sonst zeigen Seite und API verschiedene Woerter oder Plaketten.
python3 -I -c "import sys; sys.path.insert(0, 'server'); import kern; sys.exit(0 if kern.app_js_passt('web/app.js') else 1)" \
    || { echo "FEHLER: server/machart_daten.json passt nicht zu web/app.js, web/schrift.js oder web/bild.js -- python3 -I werkzeuge/kern-bauen.py, committen, dann dotfiles: setup-server.sh machart" >&2; exit 1; }
# Ohne JavaScript stehen die deutschen Texte fest in den Seiten (werkzeuge/texte-einsetzen.mjs):
# veraltet, wenn T in app.js geändert wurde und das Werkzeug nicht lief
# Die Messpunkte für das Zurücklesen einer PNG-Datei (web/bild.js) gehören zum heutigen Aussehen der Plakette
python3 -I werkzeuge/messpunkte-bauen.py --schnell \
    || { echo "FEHLER: python3 -I werkzeuge/messpunkte-bauen.py, dann kern-bauen.py, committen, dann dotfiles: setup-server.sh machart, dann erneut" >&2; exit 1; }
# Die Buchstaben der Plakette (web/schrift.js) müssen zu den Wörtern in T und zur Schrift passen
python3 -I werkzeuge/schrift-bauen.py --pruefen \
    || { echo "FEHLER: python3 -I werkzeuge/schrift-bauen.py, dann kern-bauen.py, committen, dann erneut" >&2; exit 1; }
node werkzeuge/texte-einsetzen.mjs --pruefen \
    || { echo "FEHLER: node werkzeuge/texte-einsetzen.mjs, committen, dann erneut" >&2; exit 1; }
# Ausgabe bauen (werkzeuge/ausgabe-bauen.py): Namen mit Pruefsumme fuer Skripte,
# Stylesheet und Favicon, vorkomprimierte .gz, ohne archiv/.
aus=$(mktemp -d)
trap 'rm -rf "$aus"' EXIT
python3 -I werkzeuge/ausgabe-bauen.py "$aus/web" >/dev/null
# Zwei Schritte: erst alles ausser den Seiten (neue Namen mit Pruefsumme kommen dazu,
# nichts faellt weg), dann die Seiten mit --delete. So verweist nie eine ausgelieferte
# Seite auf eine Datei, die es noch nicht gibt. -c: nach Inhalt vergleichen.
# Namen mit Pruefsumme schuetzt der zweite Schritt (P): eine Seite, die ein Besucher
# kurz vorher geladen hat, holt ihre alten Skripte noch. Weg sind sie erst, wenn sie
# laenger als einen Tag auf dem Server liegen und zur neuen Ausgabe nicht gehoeren.
# Punktdateien auf dem Server bleiben unangetastet (--exclude schuetzt vor --delete).
ziel=server.example.org:/srv/http/machar.at/
gehasht='.*\.[0-9a-f]{10}\.(js|css|svg)(\.map)?(\.gz)?'
rsync -rltc --chmod=D2750,F640 --exclude='.*' --exclude='*.html' --exclude='*.html.gz' "$aus/web/" "$ziel"
rsync -rltc --delete --chmod=D2750,F640 --exclude='.*' \
    --filter='P *.[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f].*' \
    "$aus/web/" "$ziel"
# Alte Namen mit Pruefsumme: die mtime ist die der Quelle, also zaehlt die ctime. chmod
# setzt sie bei den aktuellen auf jetzt; so ist sie bei jeder Datei der letzte Deploy,
# in dem sie noch dazugehoerte, und weg ist nur, was seit mehr als einem Tag fehlt.
(cd "$aus/web" && find . -regextype posix-extended -regex "$gehasht" | sed 's|^\./||') > "$aus/aktuell"
ssh server.example.org "cd /srv/http/machar.at && xargs -r -d '\n' chmod 640 --" < "$aus/aktuell"
ssh server.example.org "cd /srv/http/machar.at && find . -regextype posix-extended -regex '$gehasht' -cmin +1440 | sed 's|^\./||'" \
    | { grep -vxF -f "$aus/aktuell" || true; } \
    | ssh server.example.org "cd /srv/http/machar.at && xargs -r -d '\n' rm -f --"
echo "ausgerollt: https://machar.at"
