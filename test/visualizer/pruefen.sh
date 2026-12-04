#!/usr/bin/env bash
# Baut das Testprojekt und prueft die Pretty-Printer aus gdbinit.py in gdb (Batch, ohne VS Code).
#
#   bash pruefen.sh                 bauen und alle Faelle pruefen
#   bash pruefen.sh -f vektor       nur Faelle, deren Variable auf den Regex "vektor" passt
#   bash pruefen.sh -n              nicht bauen (build/ muss schon da sein)
#   bash pruefen.sh -v              auch erfolgreiche Faelle mit ihrer Ausgabe zeigen
#   bash pruefen.sh -i              gdb interaktiv am Haltepunkt starten (zum Untersuchen)
#   bash pruefen.sh -i -q           dasselbe fuer das Qt-Programm
#   bash pruefen.sh -g DATEI        eine andere gdbinit.py laden (Standard: ../../gdbinit.py)
#
# Exitcode 0: alles gruen. Sonst 1 (Abweichung, Python-Fehler, Build-Fehler) oder 2 (Voraussetzung fehlt).
# Die Faelle stehen in faelle.py (std/boost) und faelle_qt.py (Qt5, nur wenn gebaut).

set -u

hier=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd) || exit 2
gdbinit=$hier/../../gdbinit.py
filter=
bauen=1
ausfuehrlich=0
interaktiv=0
qt_interaktiv=0

while getopts "f:g:nviqh" opt; do
    case $opt in
        f) filter=$OPTARG ;;
        g) gdbinit=$OPTARG ;;
        n) bauen=0 ;;
        v) ausfuehrlich=1 ;;
        i) interaktiv=1 ;;
        q) qt_interaktiv=1 ;;
        h) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unbekannte Option, siehe: bash pruefen.sh -h" >&2; exit 2 ;;
    esac
done

fehler() { echo "FEHLER: $*" >&2; exit 2; }

[ -f "$gdbinit" ] || fehler "gdbinit.py nicht gefunden: $gdbinit"
gdbinit=$(cd "$(dirname "$gdbinit")" && pwd)/$(basename "$gdbinit")

# Auf dem gemeinsamen VirtualBox-Ordner nicht bauen (mold, Symlinks und Dateisperren vertragen sich nicht damit).
if [ "$(stat -f -c %T "$hier" 2>/dev/null)" = vboxsf ] && [ "${PRUEFEN_SF_OK:-0}" != 1 ]; then
    fehler "$hier liegt auf einem gemeinsamen VirtualBox-Ordner. Bitte den Ordner ins Home kopieren (z. B. cp -r /media/sf_Arbeit ~/Arbeit) und dort arbeiten. Trotzdem: PRUEFEN_SF_OK=1 setzen."
fi

fehlend=
for werkzeug in gdb cmake ninja clang++ mold; do
    command -v "$werkzeug" >/dev/null 2>&1 || fehlend="$fehlend $werkzeug"
done
if [ -n "$fehlend" ] && { [ "$bauen" = 1 ] || ! command -v gdb >/dev/null 2>&1; }; then
    fehler "Werkzeuge fehlen:$fehlend. Zuerst: bash $hier/einrichten.sh"
fi

if [ "$bauen" = 1 ]; then
    cd "$hier" || exit 2
    echo "== Konfigurieren und Bauen (Preset linux-debug)"
    cmake --preset linux-debug || { echo "FEHLER: cmake --preset linux-debug ist fehlgeschlagen" >&2; exit 1; }
    cmake --build --preset linux-debug || { echo "FEHLER: Bauen ist fehlgeschlagen" >&2; exit 1; }
fi

bin=$hier/build/linux-debug
mkdir -p "$hier/build"
gesamt=0

# lauf PROGRAMM FAELLE_DATEI: gdb im Batch-Modus, Auswertung der Ausgabe
lauf() {
    local exe=$bin/$1 faelle=$2
    local log=$hier/build/pruefen_$1.log befehle
    befehle=$(mktemp) || exit 2

    printf '%s\n' \
        'set pagination off' \
        'set confirm off' \
        'set width 0' \
        'set height 0' \
        'set python print-stack full' \
        "source $gdbinit" \
        "source $hier/haltepunkt.py" \
        'run' > "$befehle"
    [ "$interaktiv" = 1 ] || printf '%s\n' "source $hier/pruefen_gdb.py" >> "$befehle"

    if [ "$interaktiv" = 1 ]; then
        gdb -q -nx -x "$befehle" "$exe"
        rm -f "$befehle"
        return 0
    fi

    echo "== $1 ($faelle)"
    # timeout (Exitcode 124): falls ein Printer nicht fertig wird
    PRUEFEN_FAELLE=$hier/$faelle PRUEFEN_FILTER=$filter PRUEFEN_AUSFUEHRLICH=$ausfuehrlich \
        timeout -k 10 600 gdb -q -batch -nx -x "$befehle" "$exe" < /dev/null > "$log" 2>&1
    local gdb_status=$?
    rm -f "$befehle"

    local zeige_log=0
    grep '^@@ ' "$log" | sed 's/^@@ //'

    if ! grep -q '^@@ ERGEBNIS' "$log"; then
        echo "FEHLER: gdb hat die Pruefung nicht beendet (Exitcode $gdb_status), siehe gdb-Ausgabe unten" >&2
        zeige_log=1
        gesamt=1
    elif [ "$gdb_status" -ne 0 ]; then
        gesamt=1  # Abweichungen, schon oben aufgelistet
    fi
    # Alles, was nicht vom Pruefskript kommt: Python-Tracebacks aus gdbinit.py, Meldungen beim Laden
    if grep -v '^@@ ' "$log" | grep -qE 'Traceback \(most recent|Python Exception|Error while executing Python|pretty printers (not found|not loaded)'; then
        echo "FEHLER: gdb meldet Python-Fehler oder nicht geladene Printer" >&2
        zeige_log=1
        gesamt=1
    fi
    if [ "$zeige_log" = 1 ]; then
        echo "---- gdb-Ausgabe (ohne Pruefzeilen), vollstaendig in $log ----"
        grep -v '^@@ ' "$log"
        echo "----"
    fi
}

if [ "$interaktiv" = 1 ]; then
    if [ "$qt_interaktiv" = 1 ]; then lauf visualizer_qt faelle_qt.py; else lauf visualizer faelle.py; fi
    exit 0
fi

[ -x "$bin/visualizer" ] || fehler "$bin/visualizer fehlt (nicht gebaut?)"
lauf visualizer faelle.py

if [ -x "$bin/visualizer_qt" ]; then
    lauf visualizer_qt faelle_qt.py
else
    echo "== visualizer_qt: uebersprungen (Qt5 wurde beim Konfigurieren nicht gefunden; optional)"
fi

if [ "$gesamt" = 0 ]; then
    echo "ALLES GRUEN"
else
    echo "ES GIBT FEHLER (Details oben)"
fi
exit "$gesamt"
