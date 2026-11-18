# my-cachyos

Kleine Tools für mein CachyOS-Setup.

## Attack Shark X3 Akku

Das [Plasma-Widget](mouse/) zeigt den Akkustand der Maus neben einem Maussymbol direkt in der Taskleiste an. Es liest die vom 2,4-GHz-Dongle (`1d57:fa60`) gesendeten HID-Reports und zeigt `-- %`, wenn kein aktueller Wert vorliegt. Getestet mit Plasma 6.8.3. Der Helfer braucht Python 3 und `python-dbus-next`.

### Installation

Wechsle in `mouse/`. Die udev-Regel gibt UID `1000` Lesezugriff auf die Statusschnittstelle. Prüfe deine UID mit `id -u` und passe sie bei Bedarf in der Regel an.

```fish
kpackagetool6 --type Plasma/Applet --install ./plasmoid
sudo install -m 0644 71-attack-shark-x3-battery.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
install -Dm644 attack-shark-x3-battery.service ~/.config/systemd/user/attack-shark-x3-battery.service
systemctl --user enable --now attack-shark-x3-battery.service
```

Stecke den Dongle neu ein und füge **Attack Shark X3 Akku** über den Bearbeitungsmodus zur Taskleiste hinzu. Plasma speichert die Position. Der Helfer startet bei der nächsten Anmeldung automatisch.

### Deinstallation

Entferne das Widget im Bearbeitungsmodus der Taskleiste und führe diese Befehle aus.

```fish
systemctl --user disable --now attack-shark-x3-battery.service
rm ~/.config/systemd/user/attack-shark-x3-battery.service
systemctl --user daemon-reload
kpackagetool6 --type Plasma/Applet --remove io.github.attackshark.x3battery
sudo rm /etc/udev/rules.d/71-attack-shark-x3-battery.rules
sudo udevadm control --reload-rules
```

Stecke den Dongle anschließend neu ein. Die HID-Dekodierung basiert auf [x3ctl](https://github.com/Elektrik1/x3ctl). Die [MIT-Lizenzhinweise](mouse/plasmoid/contents/LICENSE) liegen dem Plasmoid bei.
