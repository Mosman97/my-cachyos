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
    readonly property var percent: serviceWatcher.registered ? battery.properties.Percent : undefined
    readonly property string batteryText: typeof percent === "number" && percent >= 0
        ? percent + " %" : "-- %"

    implicitWidth: display.implicitWidth + 2 * Kirigami.Units.smallSpacing
    implicitHeight: display.implicitHeight
    Layout.minimumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth

    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    activationTogglesExpanded: false
    toolTipMainText: "Attack Shark X3"
    toolTipSubText: batteryText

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
    }

    RowLayout {
        id: display
        anchors.centerIn: parent
        spacing: Kirigami.Units.smallSpacing

        Kirigami.Icon {
            source: "input-mouse-symbolic"
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
        }

        PlasmaComponents.Label {
            id: label
            text: root.batteryText
            horizontalAlignment: Text.AlignRight
            Layout.preferredWidth: widest.advanceWidth

            TextMetrics {
                id: widest
                font: label.font
                text: "100 %"
            }
        }
    }
}
