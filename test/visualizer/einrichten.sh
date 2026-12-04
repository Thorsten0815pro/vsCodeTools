#!/usr/bin/env bash
# Richtet eine openSUSE-Tumbleweed-VM fuer das Testprojekt ein: Compiler, Debugger, VS Code, Erweiterungen.
#
#   bash einrichten.sh            Pakete, VS Code und Erweiterungen
#   bash einrichten.sh --mit-qt   zusaetzlich die Qt5-Entwicklungspakete (nur fuer das optionale visualizer_qt)
#
# Als normaler Benutzer starten (nicht mit sudo davor): nur die Systemschritte rufen sudo selbst auf.
# Mehrfach ausfuehrbar: Vorhandenes wird uebersprungen. Die Paketsignaturen werden nicht abgeschaltet.
#
# Paketnamen (Tumbleweed-Repo oss, Stand Dezember 2026):
#   clang            Meta-Paket, zieht den aktuellen Compiler und liefert clang++ und clangd
#   gcc-c++, libstdc++-devel   die libstdc++-Header, gegen die clang baut
#   libstdc++6-pp    die gdb-Pretty-Printer fuer libstdc++ (/usr/share/gcc-NN/python/libstdcxx)
#   libboost_headers-devel     boost als reine Header (statt des riesigen boost-devel)
#   libqt5-qtbase-devel        Qt5 Core mit CMake-Dateien (nur mit --mit-qt)
# Die Erweiterung ms-vscode.cmake-tools wird NICHT installiert: gebaut wird per Preset in tasks.json.

set -euo pipefail
trap 'echo "FEHLER: einrichten.sh bricht in Zeile $LINENO ab (Befehl: $BASH_COMMAND)" >&2' ERR

PAKETE=(clang gcc-c++ libstdc++-devel libstdc++6-pp cmake ninja mold gdb git libboost_headers-devel)
QT_PAKETE=(libqt5-qtbase-devel)
ERWEITERUNGEN=(ms-vscode.cpptools llvm-vs-code-extensions.vscode-clangd)
MS_SCHLUESSEL=https://packages.microsoft.com/keys/microsoft.asc
MS_REPO=https://packages.microsoft.com/yumrepos/vscode

mit_qt=0
for arg in "$@"; do
    case $arg in
        --mit-qt) mit_qt=1 ;;
        -h|--help) sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unbekannte Option: $arg (bash einrichten.sh --help)" >&2; exit 2 ;;
    esac
done

info() { echo "== $*"; }
warn() { echo "WARNUNG: $*" >&2; }
die()  { trap - ERR; echo "FEHLER: $*" >&2; exit 1; }

# ---- Voraussetzungen ----
[ "$(id -u)" -ne 0 ] || die "Bitte als normaler Benutzer starten, nicht als root (VS Code und die Erweiterungen gehoeren dem Benutzer)."
command -v zypper >/dev/null 2>&1 || die "zypper nicht gefunden: dieses Skript ist fuer openSUSE gedacht."
command -v sudo >/dev/null 2>&1 || die "sudo nicht gefunden."
if ! grep -qiE 'opensuse' /etc/os-release 2>/dev/null; then
    warn "kein openSUSE laut /etc/os-release, die Paketnamen passen vielleicht nicht."
fi
info "sudo-Passwort (nur fuer die Systemschritte)"
sudo -v || die "sudo funktioniert nicht."

# ---- Pakete ----
installiere() {
    local fehlend=() p
    for p in "$@"; do
        rpm -q --whatprovides "$p" >/dev/null 2>&1 || fehlend+=("$p")
    done
    if [ "${#fehlend[@]}" -eq 0 ]; then
        info "schon installiert: $*"
        return 0
    fi
    info "installiere: ${fehlend[*]}"
    sudo zypper --non-interactive install --no-recommends "${fehlend[@]}" \
        || return 1
}

installiere "${PAKETE[@]}" \
    || die "Pakete konnten nicht installiert werden. Namen pruefen mit: zypper search <name>  (Liste in diesem Skript: PAKETE)"

if [ "$mit_qt" = 1 ]; then
    installiere "${QT_PAKETE[@]}" || warn "Qt5-Pakete nicht installiert; visualizer_qt wird dann nicht gebaut (optional)."
fi

# clangd: gehoert beim aktuellen clang-Paket dazu; sonst im Paket clang-tools suchen
if ! command -v clangd >/dev/null 2>&1; then
    info "clangd fehlt, versuche clang-tools"
    sudo zypper --non-interactive install --no-recommends clang-tools || true
    command -v clangd >/dev/null 2>&1 \
        || warn "clangd nicht gefunden. Die VS-Code-Erweiterung clangd kann es beim ersten Start selbst herunterladen."
fi

# ---- VS Code aus dem Microsoft-Repo (signiert, gpgcheck=1) ----
if command -v code >/dev/null 2>&1; then
    info "VS Code ist schon installiert: $(command -v code)"
else
    if ! zypper lr -u 2>/dev/null | grep -q 'packages.microsoft.com/yumrepos/vscode'; then
        info "richte das Microsoft-Repository fuer VS Code ein"
        sudo rpm --import "$MS_SCHLUESSEL"
        printf '[code]\nname=Visual Studio Code\nbaseurl=%s\nenabled=1\nautorefresh=1\ntype=rpm-md\ngpgcheck=1\ngpgkey=%s\n' \
            "$MS_REPO" "$MS_SCHLUESSEL" | sudo tee /etc/zypp/repos.d/vscode.repo >/dev/null
    fi
    info "installiere VS Code"
    sudo zypper --non-interactive refresh \
        || die "Repository-Aktualisierung fehlgeschlagen. Fragt zypper nach einem Schluessel, einmal 'sudo zypper refresh' von Hand ausfuehren und den Fingerabdruck gegen $MS_SCHLUESSEL pruefen."
    sudo zypper --non-interactive install --no-recommends code \
        || die "VS Code (Paket 'code') konnte nicht installiert werden."
fi
command -v code >/dev/null 2>&1 || die "Befehl 'code' nach der Installation nicht gefunden."

# ---- VS-Code-Erweiterungen (als Benutzer, ohne sudo) ----
vorhanden=$(code --list-extensions 2>/dev/null || true)
for erweiterung in "${ERWEITERUNGEN[@]}"; do
    if grep -qix "$erweiterung" <<<"$vorhanden"; then
        info "Erweiterung schon da: $erweiterung"
    else
        info "installiere Erweiterung: $erweiterung"
        code --install-extension "$erweiterung" \
            || die "Erweiterung $erweiterung nicht installiert (Netzwerk? In VS Code unter Erweiterungen von Hand installieren)."
    fi
done

# ---- Kontrolle ----
info "Kontrolle"
fehlt=0
for werkzeug in clang++ cmake ninja mold gdb git code; do
    if command -v "$werkzeug" >/dev/null 2>&1; then
        echo "   ok  $werkzeug"
    else
        echo "   FEHLT  $werkzeug" >&2
        fehlt=1
    fi
done
[ "$fehlt" = 0 ] || die "Werkzeuge fehlen (siehe oben)."

gdb -batch -nx -ex 'python print("   ok  gdb mit Python " + __import__("sys").version.split()[0])' \
    || die "gdb hat kein Python: gdbinit.py kann nicht laufen."

if compgen -G '/usr/share/*/python/libstdcxx/v6/printers.py' >/dev/null; then
    echo "   ok  libstdc++-Printer: $(compgen -G '/usr/share/*/python/libstdcxx/v6/printers.py' | head -n 1)"
else
    die "libstdc++-Printer nicht gefunden (Paket libstdc++6-pp). gdbinit.py sucht /usr/share/*/python/libstdcxx/v6/printers.py."
fi

[ -f /usr/include/boost/optional.hpp ] && echo "   ok  boost-Header" \
    || die "boost-Header fehlen (Paket libboost_headers-devel)."

if compgen -G '/usr/lib64/cmake/Qt5Core/Qt5CoreConfig.cmake' >/dev/null; then
    echo "   ok  Qt5 (optional): visualizer_qt wird gebaut"
else
    echo "   --  Qt5 nicht installiert (optional): visualizer_qt wird uebersprungen"
fi

cat <<'ENDE'

Fertig. Weiter im Testprojekt-Ordner (die Kopie im Home, nicht der gemeinsame Ordner):

  bash pruefen.sh                                  # bauen und alle Printer pruefen
  code --new-window --force-user-env .             # VS Code oeffnen, dann F5 druecken
ENDE
