# my-cachyos

Kleine Tools für mein CachyOS-Setup.

## Akku-Widget für Maus und Tastatur

Das [Plasma-Widget](peripheral-battery/) zeigt den Akkustand der Maus unter einem Maussymbol direkt in der Taskleiste an. Es liest die vom 2,4-GHz-Dongle (`1d57:fa60`) gesendeten HID-Reports. Erkennt das Widget zusätzlich einen Tastatur-Dongle mit USB-ID `3151:5038`, erscheint daneben der Tastaturakku. `-- %` steht für einen fehlenden Wert. Meldet ein Dongle, dass sein Gerät lädt, erscheint unter dem jeweiligen Symbol ein Blitz. Der Prozentwert steht dann im Tooltip. Getestet mit Plasma 6.8.3. Der Helfer braucht Python 3 und `python-dbus-next`.

### Installation

Führe das Skript aus dem Repo-Ordner in deiner Plasma-Sitzung aus.

```bash
./peripheral-battery/install.sh
```

Das Skript installiert oder aktualisiert das Widget, richtet die udev-Regel für deine Benutzer-ID ein und startet den Akkudienst. Stecke die Dongles danach neu ein und füge **Geräteakkus** bei Bedarf über den Bearbeitungsmodus zur Taskleiste hinzu. Der Helfer startet bei der nächsten Anmeldung automatisch.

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

Stecke die Dongles anschließend neu ein. Die HID-Dekodierung der Maus basiert auf [x3ctl](https://github.com/Elektrik1/x3ctl) und der [Dokumentation zum Ladezustand der Attack Shark X3](https://github.com/DevITJAX/attack-shark-x3-web/blob/main/docs/reverse-engineering.md). Die Tastaturabfrage folgt dem [MonsGeek/Akko-HID-Protokoll](https://github.com/echtzeit-solutions/monsgeek-akko-linux/blob/master/docs/PROTOCOL.md#22-24ghz-wireless-dongle). Die [MIT-Lizenzhinweise](peripheral-battery/plasmoid/contents/LICENSE) liegen dem Plasmoid bei.
