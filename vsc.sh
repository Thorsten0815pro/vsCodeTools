#!/usr/bin/env bash
# Oeffnet einen Ordner/ein Repo in einem neuen VS-Code-Fenster.
#
#   vsc.sh                     aktueller Ordner
#   vsc.sh ~/Repos/Projekt     bestimmter Ordner
#   vsc.sh Projekt             Kurzname, wird auch unter ~/Repos gesucht
#   vsc.sh -p NAME [ORDNER]    mit eigenem VS-Code-Profil (eigene Einstellungen
#                              und Erweiterungen; wird bei Bedarf angelegt)
#
# Anderer Repo-Ordner: Umgebungsvariable REPO_DIR setzen.
set -euo pipefail

repo_dir="${REPO_DIR:-$HOME/Repos}"
# --force-user-env: ~/.bashrc & Co. laden wie beim Start ueber das Startmenue. Ohne
# den Schalter laesst VS Code das beim Aufruf ueber 'code' weg, und Build-Tasks
# bekommen dann evtl. einen anderen PATH (z. B. ohne icecc).
args=(--new-window --force-user-env)

usage() { sed -n '2,/^set /{/^#/s/^# \{0,1\}//p}' "$0"; }
fehler() { echo "Fehler: $*" >&2; exit 1; }

while getopts ":p:h" opt; do
    case "$opt" in
        p) args+=(--profile "$OPTARG") ;;
        h) usage; exit 0 ;;
        :) fehler "-$OPTARG braucht einen Profilnamen" ;;
        *) fehler "unbekannte Option -$OPTARG (Hilfe: -h)" ;;
    esac
done
shift $((OPTIND - 1))
[ $# -le 1 ] || fehler "nur ein Ordner erlaubt (Leerzeichen im Pfad? Dann in Anfuehrungszeichen setzen)"

ziel="${1:-.}"
if [ ! -d "$ziel" ]; then
    [ -d "$repo_dir/$ziel" ] || fehler "Ordner nicht gefunden: $ziel (auch nicht unter $repo_dir)"
    ziel="$repo_dir/$ziel"
fi
# Absoluter Pfad, aber Symlinks NICHT aufloesen (kein realpath): CMake merkt sich
# den Pfad im Build-Ordner und bricht ab, wenn er ploetzlich anders lautet.
ziel="$(CDPATH='' cd -- "$ziel" && pwd -L)"

command -v code >/dev/null || fehler "'code' ist nicht im PATH"
exec code "${args[@]}" "$ziel"
