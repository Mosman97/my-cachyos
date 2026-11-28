#!/usr/bin/env bash
set -euo pipefail

if (( EUID == 0 )); then
    echo 'Starte das Skript als normaler Benutzer in deiner Plasma-Sitzung.' >&2
    exit 1
fi

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
service=attack-shark-x3-battery.service
rule_name=71-attack-shark-x3-battery.rules
package_root="$HOME/.local/share/plasma/plasmoids"
plugin_id=io.github.attackshark.x3battery

if [[ ! -x /usr/bin/setfacl ]] || ! /usr/bin/python3 -I -c 'import dbus_next' 2>/dev/null; then
    sudo pacman -S --needed acl python-dbus-next
fi

mkdir -p -- "$package_root"
if [[ -d "$package_root/$plugin_id" ]]; then
    kpackagetool6 --type Plasma/Applet --packageroot "$package_root" --upgrade "$script_dir/plasmoid"
else
    kpackagetool6 --type Plasma/Applet --packageroot "$package_root" --install "$script_dir/plasmoid"
fi

rule_file=$(mktemp)
trap 'rm -f -- "$rule_file"' EXIT
sed "s/@UID@/$EUID/g" "$script_dir/$rule_name.in" > "$rule_file"
sudo install -m 0644 -- "$rule_file" "/etc/udev/rules.d/$rule_name"
sudo udevadm control --reload-rules

install -Dm644 -- "$script_dir/$service" "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/$service"
systemctl --user daemon-reload
systemctl --user enable "$service"
systemctl --user restart "$service"

echo 'Stecke die Dongles von Maus und Tastatur neu ein und füge bei Bedarf „Attack Shark X3 Akku“ zur Taskleiste hinzu.'
