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
    // The initial D-Bus property reply can wrap the integer in a QML value object.
    readonly property real percent: serviceWatcher.registered
        ? Number(battery.properties.Percent ?? -1) : -1
    readonly property string batteryText: percent >= 0 ? percent + " %" : "-- %"
    readonly property bool keyboardPresent: serviceWatcher.registered && battery.keyboardConnected
    readonly property real keyboardPercent: keyboardPresent ? battery.keyboardLevel : -1
    readonly property string keyboardText: keyboardPercent >= 0 ? keyboardPercent + " %" : "-- %"

    implicitWidth: display.implicitWidth + 2 * Kirigami.Units.smallSpacing
    implicitHeight: display.implicitHeight
    Layout.minimumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth

    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    activationTogglesExpanded: false
    toolTipMainText: keyboardPresent ? "Geräteakkus" : "Attack Shark X3"
    toolTipSubText: keyboardPresent
        ? "Attack Shark X3: " + batteryText + "\nTastatur: " + keyboardText : batteryText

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

        property bool keyboardConnected: false
        property real keyboardLevel: -1

        onPropertiesChanged: {
            // Read both keys after Plasma has applied the entire D-Bus update.
            keyboardLevel = Number(properties.KeyboardPercent ?? -1);
            keyboardConnected = Number(properties.KeyboardPresent ?? 0) === 1;
        }
    }

    RowLayout {
        id: display
        anchors.centerIn: parent
        height: Math.min(implicitHeight, root.height)
        spacing: Kirigami.Units.smallSpacing

        BatteryDisplay {
            iconSource: "input-mouse-symbolic"
            levelText: root.batteryText
        }

        BatteryDisplay {
            visible: root.keyboardPresent
            iconSource: "input-keyboard-symbolic"
            levelText: root.keyboardText
        }
    }

    component BatteryDisplay: ColumnLayout {
        id: device
        required property string iconSource
        required property string levelText

        Layout.fillHeight: true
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
            text: device.levelText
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
