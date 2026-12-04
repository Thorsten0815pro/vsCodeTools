#!/usr/bin/env bash
# Einmal in der VM starten (als normaler Benutzer, nicht mit sudo davor):
#
#   bash /media/sf_Arbeit/test/visualizer/vm_freigeben.sh
#
# 1. SSH-Dienst installieren und starten, in der Firewall erlauben
# 2. den Schluessel des Windows-PCs fuer diesen Benutzer zulassen
# 3. einrichten.sh: Compiler, gdb, VS Code und Erweiterungen
#
# Rueckgaengig: sudo systemctl disable --now sshd
#               und die Zeile mit "claude-vm" aus ~/.ssh/authorized_keys loeschen

set -euo pipefail
trap 'echo "FEHLER in Zeile $LINENO: $BASH_COMMAND" >&2' ERR

SCHLUESSEL='ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEcJRtOPoP4iSxJn0HTxz13otAZdNDgCCMYZajHhHxcN claude-vm'
ordner=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

if [ "$(id -u)" -eq 0 ]; then
    echo "Bitte als normaler Benutzer starten, nicht als root." >&2
    exit 1
fi

echo "== SSH-Dienst"
if ! rpm -q openssh-server >/dev/null 2>&1; then
    sudo zypper --non-interactive install --no-recommends openssh-server
fi
sudo systemctl enable --now sshd
if sudo systemctl is-active --quiet firewalld; then
    sudo firewall-cmd --permanent --add-service=ssh
    sudo firewall-cmd --reload
fi

echo "== Schluessel zulassen"
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/authorized_keys"
chmod 600 "$HOME/.ssh/authorized_keys"
if ! grep -qxF "$SCHLUESSEL" "$HOME/.ssh/authorized_keys"; then
    printf '%s\n' "$SCHLUESSEL" >>"$HOME/.ssh/authorized_keys"
fi
if command -v restorecon >/dev/null 2>&1; then
    restorecon -R "$HOME/.ssh" || true
fi
echo "   SSH ist bereit"

echo "== Werkzeuge und VS Code"
bash "$ordner/einrichten.sh"
