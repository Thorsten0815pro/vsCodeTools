#!/usr/bin/env bash
# Listet die Build-Umgebung auf, damit sie auf einem anderen Rechner
# nachgebaut werden kann. Liest nur, aendert nichts.
#
# Aufruf in einer normalen Konsole (damit die Variablen aus .bashrc gelten):
#   bash umgebung_erfassen.sh [Build-Ordner] | tee ~/umgebung.txt
#
# Mit Build-Ordner (dort, wo CMakeCache.txt liegt) kommen Compiler, Linker und
# Flags des echten Builds dazu.
# Die Ausgabe vor dem Weitergeben durchsehen und nicht ins Repo legen.

build_dir=${1:-}

titel() { printf '\n=== %s ===\n' "$1"; }

titel "System"
grep -E '^(NAME|VERSION|VERSION_ID|PRETTY_NAME)=' /etc/os-release 2>/dev/null
uname -rm
echo "Kerne: $(nproc 2>/dev/null)"

titel "Werkzeuge (Pfad, Version, Paket)"
for tool in clang clang++ clangd clang-format clang-tidy gcc g++ ld.lld mold \
            cmake ninja make ccache icecc gdb lldb python3 git code \
            qmake qmake-qt5 qmake6 moc; do
    pfad=$(command -v "$tool" 2>/dev/null)
    if [ -z "$pfad" ]; then
        printf '%-13s fehlt\n' "$tool"
        continue
    fi
    version=$("$tool" --version 2>/dev/null </dev/null | head -n 1)
    echt=$(readlink -f "$pfad")
    paket=$(rpm -qf "$echt" 2>/dev/null) || paket="kein Paket"
    printf '%-13s %s -> %s\n%-13s %s [%s]\n' "$tool" "$pfad" "$echt" "" "$version" "$paket"
done

titel "Umgebungsvariablen"
for var in PATH CC CXX CFLAGS CXXFLAGS LDFLAGS LD_LIBRARY_PATH LIBRARY_PATH \
           CPATH CMAKE_PREFIX_PATH PKG_CONFIG_PATH QTDIR Qt5_DIR Qt6_DIR \
           USERLIBDIR USERLIBDIRPARENT ICECC_VERSION ICECC_CXX CCACHE_PREFIX; do
    [ -n "${!var:-}" ] && printf '%s=%s\n' "$var" "${!var}"
done

titel "Clang-Umgebungsskript aus .bashrc"
grep -hoE "[^[:space:]\"';]*set_clang[^[:space:]\"';]*\.sh" "$HOME/.bashrc" 2>/dev/null | sort -u |
while IFS= read -r skript; do
    skript=${skript/#\~/$HOME}
    skript=${skript/#\$HOME/$HOME}
    skript=${skript/#\$\{HOME\}/$HOME}
    echo "--- $skript"
    cat -- "$skript" 2>/dev/null || echo "(nicht lesbar)"
done

titel "Eigene Bibliotheken"
lib_dir=${USERLIBDIRPARENT:-$HOME/Libraries}
if [ -d "$lib_dir" ]; then
    du -sh "$lib_dir"/*/ 2>/dev/null
    find "$lib_dir" -maxdepth 8 \( -name 'libQt*Core.so.*.*.*' -o -name 'Qt*CoreConfigVersion.cmake' \) 2>/dev/null
else
    echo "$lib_dir gibt es nicht"
fi

titel "Installierte Entwicklungspakete"
rpm -qa --qf '%{NAME} %{VERSION}\n' 2>/dev/null |
    grep -E -- '-devel(-static)? |^(clang|llvm|lld|gcc|libstdc|cmake|ninja|mold|gdb|icecream|ccache)' | sort

titel "VS-Code-Erweiterungen"
if command -v code >/dev/null 2>&1; then
    code --list-extensions --show-versions 2>/dev/null
else
    echo "code nicht gefunden"
fi

titel "CMake-Einstellungen des Builds"
if [ -z "$build_dir" ]; then
    echo "kein Build-Ordner angegeben"
elif [ -f "$build_dir/CMakeCache.txt" ]; then
    grep -E '^(CMAKE_(GENERATOR|BUILD_TYPE|(C|CXX)_(COMPILER|COMPILER_LAUNCHER|FLAGS[A-Z_]*|STANDARD)|(EXE|SHARED|MODULE)_LINKER_FLAGS[A-Z_]*|LINKER|LINKER_TYPE|PREFIX_PATH|TOOLCHAIN_FILE)|Qt[56][A-Za-z]*_DIR|Boost[A-Za-z_]*_DIR)(:|-)' \
        "$build_dir/CMakeCache.txt"
else
    echo "keine CMakeCache.txt in $build_dir"
fi
