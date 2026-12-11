import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: launcher

    readonly property string installCommand: "/usr/bin/pkexec /usr/local/sbin/oneos-live-installer"
    readonly property bool launching: executable.connectedSources.length > 0
    property bool launchFailed: false
    readonly property bool spanish: Qt.locale().name.startsWith("es")
    readonly property string caption: spanish ? "Instalar One OS" : "Install One OS"

    implicitWidth: 112
    implicitHeight: 88
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground

    function launch() {
        if (launching)
            return;
        launchFailed = false;
        executable.connectSource(installCommand);
    }

    Plasma5Support.DataSource {
        id: executable
        engine: "executable"
        onNewData: (source, data) => {
            launcher.launchFailed = data["exit code"] !== 0;
            executable.disconnectSource(source);
        }
    }

    fullRepresentation: MouseArea {
        activeFocusOnTab: true
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        Accessible.role: Accessible.Button
        Accessible.name: launcher.caption
        Accessible.onPressAction: launcher.launch()
        Keys.onReturnPressed: launcher.launch()
        Keys.onEnterPressed: launcher.launch()
        Keys.onSpacePressed: launcher.launch()
        onPressed: forceActiveFocus()
        onDoubleClicked: launcher.launch()

        Rectangle {
            anchors.fill: parent
            radius: 11
            color: parent.containsMouse || parent.activeFocus ? "#253b5895" : "transparent"
        }

        Kirigami.Icon {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 3
            width: 58
            height: width
            source: "file:///usr/share/pixmaps/pearos-logo.png"
            opacity: launcher.launching ? 0.67 : 1
        }

        PlasmaExtras.ShadowedLabel {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 7
            text: launcher.launchFailed
                ? (launcher.spanish ? "No se pudo abrir" : "Could not open installer")
                : launcher.caption
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: 13
            color: "white"
        }
    }
}
