import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.dbus as DBus

PlasmoidItem {
    id: root

    readonly property string busName: "io.github.attackshark.X3Battery"
    readonly property bool keyboardPresent: serviceWatcher.registered && battery.keyboardConnected

    implicitWidth: display.implicitWidth + 2 * Kirigami.Units.smallSpacing
    implicitHeight: display.implicitHeight
    Layout.minimumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth

    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    activationTogglesExpanded: false

    DBus.DBusServiceWatcher {
        id: serviceWatcher
        busType: DBus.BusType.Session
        watchedService: root.busName
        onRegisteredChanged: {
            if (registered) {
                battery.updateAll();
            }
        }
    }

    DBus.Properties {
        id: battery
        busType: DBus.BusType.Session
        service: root.busName
        path: "/io/github/attackshark/X3Battery"
        iface: root.busName

        property real mouseLevel: -1
        property bool mouseCharging: false
        property real keyboardLevel: -1
        property bool keyboardCharging: false
        property bool keyboardConnected: false

        onPropertiesChanged: {
            // The initial D-Bus reply can wrap primitive values in QML value objects.
            mouseLevel = Number(properties.Percent ?? -1);
            mouseCharging = Number(properties.Charging ?? 0) === 1;
            keyboardLevel = Number(properties.KeyboardPercent ?? -1);
            keyboardCharging = Number(properties.KeyboardCharging ?? 0) === 1;
            keyboardConnected = Number(properties.KeyboardPresent ?? 0) === 1;
        }
    }

    RowLayout {
        id: display
        anchors.centerIn: parent
        height: Math.min(implicitHeight, root.height)
        spacing: Kirigami.Units.smallSpacing

        BatteryDisplay {
            deviceName: "Attack Shark X3"
            iconSource: "input-mouse-symbolic"
            level: serviceWatcher.registered ? battery.mouseLevel : -1
            charging: serviceWatcher.registered && battery.mouseCharging
        }

        BatteryDisplay {
            visible: root.keyboardPresent
            deviceName: "Tastatur"
            iconSource: "input-keyboard-symbolic"
            level: battery.keyboardLevel === 99 ? 100 : battery.keyboardLevel
            charging: battery.keyboardCharging
        }
    }

    component BatteryDisplay: PlasmaCore.ToolTipArea {
        id: device
        required property string deviceName
        required property string iconSource
        required property real level
        required property bool charging
        readonly property string levelText: level >= 0 ? level + " %" : "-- %"

        implicitWidth: column.implicitWidth
        implicitHeight: column.implicitHeight
        Layout.fillHeight: true
        mainText: deviceName
        subText: charging ? (level >= 0 ? levelText + " · Wird geladen" : "Wird geladen") : levelText
        icon: iconSource

        ColumnLayout {
            id: column
            anchors.fill: parent
            spacing: 0

            Kirigami.Icon {
                readonly property int preferredSize: Math.round(Kirigami.Units.iconSizes.small * 1.25)

                source: device.iconSource
                Layout.alignment: Qt.AlignHCenter
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                Layout.preferredWidth: preferredSize
                Layout.preferredHeight: preferredSize
                Layout.maximumHeight: preferredSize
            }

            PlasmaComponents.Label {
                id: label
                text: device.charging ? "\u26A1\uFE0E" : device.levelText
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.9
                horizontalAlignment: Text.AlignHCenter
                Layout.preferredWidth: Math.ceil(widest.advanceWidth)

                TextMetrics {
                    id: widest
                    font: label.font
                    text: "100 %"
                }
            }
        }
    }
}
