#!/usr/bin/env python3
"""Prüft die Datenbank-Definitionen web/schema/v1-{postgresql,sqlite,mysql}.sql (Spezifikation, Vikunja 1390) an echten Datenbanken.

Je Datenbank: die Datei ausführen, alle 10 975 kanonischen Angaben als einzelne Spalten und als
kompakte Zahl (14 Bit) einfügen und prüfen, dass die berechnete Spalte genau kern.encode() ergibt;
alle Codes in die Code-Spalte; und dass Ungültiges abgewiesen wird (Unterpunkte bei Stufe 0,
alles selbst ohne meins, Stufe 4, Code mit d01, Großbuchstaben, d20, Zahl außerhalb 0..16383).
Vor den Ablehnungen eine Gegenprobe: ein gültiger Eintrag muss klappen (sonst hieße „abgewiesen“
nur, dass die Tabelle fehlt).

SQLite über Python; PostgreSQL und MariaDB als Wegwerf-Instanz in einem temporären Ordner, nur
über einen Unix-Socket (kein Netzwerk, kein Dienst). Fehlt eine Datenbank, sagt der Test das laut
und endet mit Fehler: nichts gilt still als geprüft.

Aufruf: python3 -I werkzeuge/test_sql.py   (braucht sqlite3, postgresql, mariadb)
"""
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL = os.path.join(REPO, "web", "schema")
sys.path.insert(0, os.path.join(REPO, "server"))
import kern  # noqa: E402

ANGABEN = list(kern.angaben())
UNGUELTIGE_ZEILEN = [  # idea, research, content, polish, details, own_view
    (0, 0, 0, 1, 1, 1),   # Text, aber Inhalt 0
    (0, 0, 1, 0, 16, 1),  # Übersetzung, aber Schliff 0
    (0, 0, 0, 0, 0, 0),   # alles selbst, aber nicht meins
    (4, 0, 0, 0, 0, 1),   # Stufe 4
    (0, 0, 1, 1, 32, 1),  # Bit 32
]
# kompakt: idea<<12 | research<<10 | content<<8 | polish<<6 | details<<1 | own_view
SPALTEN = "(idea, research, content, polish, details, own_view)"


def kompakt(st):
    return st[0][0] << 12 | st[0][1] << 10 | st[0][2] << 8 | st[0][3] << 6 | st[1] << 1 | st[2]


UNGUELTIGE_KOMPAKT = [kompakt(((0, 0, 0, 1), 1, 1)), kompakt(((0, 0, 1, 0), 16, 1)), 0, 16384, -1]
UNGUELTIGE_CODES = ["v1-a0333-d1-m0\n", "v1-a0333-d01-m0", "V1-A0333-D1-M0", "v1-a0333-d20-m0", "v1-a0433-d1-m0", "v1-a0333-d1-m2", "v1-a0333-d1-m0 "]
fehler = []


def pruefe(name, bedingung, info=""):
    print(("ok    " if bedingung else "FEHL  ") + name + ("" if bedingung else f" -- {info}"))
    if not bedingung:
        fehler.append(name)


def werte(st):
    (i, r, c, p), k, m = st
    return i, r, c, p, k, m


def sqlite_pruefen():
    db = sqlite3.connect(":memory:")
    with open(os.path.join(SQL, "v1-sqlite.sql"), encoding="utf-8") as f:
        db.executescript(f.read())
    db.executemany(f"INSERT INTO machart_statement {SPALTEN} VALUES (?,?,?,?,?,?)",
                   [werte(st) for st in ANGABEN])
    codes = [r[0] for r in db.execute("SELECT code FROM machart_statement ORDER BY rowid")]
    pruefe("sqlite: berechneter Code = kern.encode für alle Angaben", codes == [kern.encode(st) for st in ANGABEN])
    db.executemany("INSERT INTO machart_code VALUES (?)", [(c,) for c in codes])
    pruefe("sqlite: alle Codes in die Code-Spalte", db.execute("SELECT count(*) FROM machart_code").fetchone()[0] == len(ANGABEN))
    db.executemany("INSERT INTO machart_compact (machart) VALUES (?)", [(kompakt(st),) for st in ANGABEN])
    pruefe("sqlite: kompakt, berechneter Code = kern.encode für alle Angaben",
           [r[0] for r in db.execute("SELECT code FROM machart_compact ORDER BY rowid")] == [kern.encode(st) for st in ANGABEN])
    def ausfuehren(sql):
        try:
            db.execute(sql)
            return True
        except sqlite3.IntegrityError:
            return False
    einzeln_abgewiesen(ausfuehren, "sqlite")


def stapel(dialekt):
    """SQL-Text: Tabellen anlegen, alle Angaben und Codes einfügen, Codes ausgeben."""
    with open(os.path.join(SQL, "v1-" + dialekt + ".sql"), encoding="utf-8") as f:
        teile = [f.read()]
    zeilen = ",".join(f"({i},{r},{c},{p},{k},{'TRUE' if m else 'FALSE'})" for i, r, c, p, k, m in map(werte, ANGABEN))
    teile.append(f"INSERT INTO machart_statement {SPALTEN} VALUES {zeilen};")
    teile.append("INSERT INTO machart_code SELECT code FROM machart_statement;")
    teile.append("INSERT INTO machart_compact (machart) VALUES " + ",".join(f"({kompakt(st)})" for st in ANGABEN) + ";")
    teile.append("SELECT code FROM machart_statement ORDER BY idea, research, content, polish, details, own_view;")
    teile.append("SELECT code FROM machart_compact ORDER BY machart;")
    return "\n".join(teile)


def einzeln_abgewiesen(ausfuehren, dialekt):
    # Gegenprobe: gültige Einträge gehen (sonst hieße „abgewiesen“ nur, dass die Tabelle fehlt)
    gegen = [ausfuehren(f"INSERT INTO machart_statement {SPALTEN} VALUES (0,3,3,3,1,TRUE);"),
             ausfuehren("INSERT INTO machart_code VALUES ('v1-a0333-d1-m0');"),
             ausfuehren(f"INSERT INTO machart_compact (machart) VALUES ({kompakt(((0, 3, 3, 3), 1, 0))});")]
    pruefe(f"{dialekt}: Gegenprobe, gültige Einträge gehen", all(gegen), gegen)
    if not all(gegen):
        return
    for v in UNGUELTIGE_KOMPAKT:
        ok = ausfuehren(f"INSERT INTO machart_compact (machart) VALUES ({v});")
        pruefe(f"{dialekt}: kompakt weist {v} ab", not ok, "angenommen")
    for z in UNGUELTIGE_ZEILEN:
        i, r, c, p, k, m = z
        ok = ausfuehren(f"INSERT INTO machart_statement {SPALTEN} VALUES ({i},{r},{c},{p},{k},{'TRUE' if m else 'FALSE'});")
        pruefe(f"{dialekt}: weist {z} ab", not ok, "angenommen")
    for code in UNGUELTIGE_CODES:
        ok = ausfuehren(f"INSERT INTO machart_code VALUES ('{code}');")
        pruefe(f"{dialekt}: weist {code!r} ab", not ok, "angenommen")


def soll_codes():
    """Codes in der Reihenfolge der beiden SELECTs: erst nach Spalten, dann nach kompakter Zahl."""
    return [kern.encode(st) for st in sorted(ANGABEN, key=werte)] + [kern.encode(st) for st in sorted(ANGABEN, key=kompakt)]


def postgresql_pruefen(tmp):
    if not shutil.which("initdb"):
        pruefe("postgresql vorhanden", False, "initdb fehlt (pacman -S postgresql)")
        return
    daten, sock = os.path.join(tmp, "pg"), os.path.join(tmp, "pgsock")
    os.makedirs(sock)
    subprocess.run(["initdb", "-D", daten, "-U", "machart", "--auth=trust", "-E", "UTF8"], check=True, capture_output=True)
    subprocess.run(["pg_ctl", "-D", daten, "-o", f"-k {sock} -c listen_addresses=''", "-w", "-l", os.path.join(tmp, "pg.log"), "start"],
                   check=True, capture_output=True)
    try:
        psql = ["psql", "-h", sock, "-U", "machart", "-d", "postgres", "-v", "ON_ERROR_STOP=1", "-At", "-q"]
        r = subprocess.run(psql, input=stapel("postgresql"), capture_output=True, text=True)
        pruefe("postgresql: Datei läuft, alle Angaben eingefügt", r.returncode == 0, r.stderr[-500:])
        if r.returncode == 0:
            pruefe("postgresql: berechneter Code = kern.encode für alle Angaben (Spalten und kompakt)", r.stdout.split() == soll_codes(), r.stdout[:200])
        einzeln_abgewiesen(lambda s: subprocess.run(psql, input=s, capture_output=True, text=True).returncode == 0, "postgresql")
    finally:
        subprocess.run(["pg_ctl", "-D", daten, "-m", "immediate", "stop"], capture_output=True)


def mariadb_pruefen(tmp):
    if not shutil.which("mariadbd"):
        pruefe("mariadb vorhanden", False, "mariadbd fehlt (pacman -S mariadb)")
        return
    daten, sock = os.path.join(tmp, "my"), os.path.join(tmp, "my.sock")
    subprocess.run(["mariadb-install-db", f"--datadir={daten}", "--auth-root-authentication-method=normal", "--skip-test-db"],
                   check=True, capture_output=True)
    proz = subprocess.Popen(["mariadbd", f"--datadir={daten}", f"--socket={sock}", "--skip-networking",
                             f"--pid-file={os.path.join(tmp, 'my.pid')}", "--skip-grant-tables", f"--log-error={os.path.join(tmp, 'my.log')}"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if os.path.exists(sock):
                break
            time.sleep(0.1)
        cli = ["mariadb", f"--socket={sock}", "-N", "-B"]
        subprocess.run(cli, input="CREATE DATABASE m;", check=True, capture_output=True, text=True)
        cli += ["m"]
        r = subprocess.run(cli, input=stapel("mysql"), capture_output=True, text=True)
        pruefe("mariadb: Datei läuft, alle Angaben eingefügt", r.returncode == 0, r.stderr[-500:])
        if r.returncode == 0:
            pruefe("mariadb: berechneter Code = kern.encode für alle Angaben (Spalten und kompakt)", r.stdout.split() == soll_codes(), r.stdout[:200])
        einzeln_abgewiesen(lambda s: subprocess.run(cli, input=s, capture_output=True, text=True).returncode == 0, "mysql")
    finally:
        proz.terminate()
        proz.wait(timeout=30)


def main():
    sqlite_pruefen()
    with tempfile.TemporaryDirectory() as tmp:
        postgresql_pruefen(tmp)
        mariadb_pruefen(tmp)
    print(f"\n{len(fehler)} FEHLER" if fehler else "\nalles gut")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
