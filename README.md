# my-cachyos

Kleine Tools für mein CachyOS-Setup.

## Attack Shark X3 Akku

Das [Plasma-Widget](mouse/) zeigt den Akkustand der Maus unter einem Maussymbol direkt in der Taskleiste an. Es liest die vom 2,4-GHz-Dongle (`1d57:fa60`) gesendeten HID-Reports und zeigt `-- %`, wenn kein aktueller Wert vorliegt. Getestet mit Plasma 6.8.3. Der Helfer braucht Python 3 und `python-dbus-next`.

### Installation

Führe das Skript aus dem Repo-Ordner in deiner Plasma-Sitzung aus.

```bash
./mouse/install.sh
```

Das Skript installiert oder aktualisiert das Widget, richtet die udev-Regel für deine Benutzer-ID ein und startet den Akkudienst. Stecke den Dongle danach neu ein und füge **Attack Shark X3 Akku** bei Bedarf über den Bearbeitungsmodus zur Taskleiste hinzu. Der Helfer startet bei der nächsten Anmeldung automatisch.

### Deinstallation

Entferne das Widget im Bearbeitungsmodus der Taskleiste und führe diese Befehle aus.

```bash
systemctl --user disable --now attack-shark-x3-battery.service
rm "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/attack-shark-x3-battery.service"
systemctl --user daemon-reload
kpackagetool6 --type Plasma/Applet --remove io.github.attackshark.x3battery
sudo rm /etc/udev/rules.d/71-attack-shark-x3-battery.rules
sudo udevadm control --reload-rules
```

Stecke den Dongle anschließend neu ein. Die HID-Dekodierung basiert auf [x3ctl](https://github.com/Elektrik1/x3ctl). Die [MIT-Lizenzhinweise](mouse/plasmoid/contents/LICENSE) liegen dem Plasmoid bei.
