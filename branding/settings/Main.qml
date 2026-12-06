import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: screen
    title: words("Settings", "Ajustes") + " • ONE OS"
    width: 900
    height: 630
    minimumWidth: 700
    minimumHeight: 470
    visible: true
    color: base

    readonly property bool spanish: Qt.locale().name.startsWith("es")
    readonly property bool dark: desktopSettings.dark
    readonly property color base: dark ? "#1c2030" : "#f4f6fd"
    readonly property color sidebarColor: dark ? "#161a28" : "#e8ecf7"
    readonly property color surface: dark ? "#252a3d" : "#ffffff"
    readonly property color border: dark ? "#3c4561" : "#d7deee"
    readonly property color ink: dark ? "#f3f5ff" : "#1d2540"
    readonly property color secondary: dark ? "#b3bfdc" : "#51617c"
    readonly property color accent: dark ? "#a7b9ff" : "#425cc7"
    property var selected: sections[1]
    property string notice: ""

    function words(english, translated) {
        return spanish ? translated : english
    }

    function searchKey(text) {
        return text.toLocaleLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "")
    }

    function openModule(module) {
        if (!desktopSettings.openModule(module))
            notice = words("This setting could not be opened.", "No se pudo abrir este ajuste.")
    }

    function openMaintenance(action) {
        if (!desktopSettings.openMaintenance(action))
            notice = words("This tool could not be opened.", "No se pudo abrir esta herramienta.")
    }

    Shortcut {
        sequence: StandardKey.Find
        onActivated: search.forceActiveFocus()
    }

    Connections {
        target: desktopSettings
        function onAppearanceApplied(success) {
            screen.notice = success ? screen.words("Appearance applied.", "Apariencia aplicada.")
                                    : screen.words("The appearance could not be applied.", "No se pudo aplicar la apariencia.")
        }
    }

    component AppIcon: Image {
        property string icon: ""
        source: iconsDir + "oneos-vivid-" + icon + ".png"
        fillMode: Image.PreserveAspectFit
        sourceSize.width: 96
        sourceSize.height: 96
    }

    component DetailButton: Button {
        id: item
        property string artwork: ""
        Layout.fillWidth: true
        implicitHeight: 54
        leftPadding: 13
        rightPadding: 14
        spacing: 10
        contentItem: RowLayout {
            spacing: 11
            AppIcon {
                icon: item.artwork
                Layout.preferredWidth: 25
                Layout.preferredHeight: 25
            }
            Label {
                text: item.text
                color: screen.ink
                font.pixelSize: 14
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            Label {
                text: "›"
                color: screen.secondary
                font.pixelSize: 22
            }
        }
        background: Rectangle {
            radius: 11
            color: item.hovered ? Qt.tint(screen.surface, "#147e98ec") : screen.surface
            border.color: item.activeFocus ? screen.accent : screen.border
            border.width: item.activeFocus ? 2 : 1
        }
    }

    component ThemeTile: Button {
        id: tile
        property bool night: false
        readonly property bool chosen: screen.dark === night
        Layout.fillWidth: true
        implicitHeight: 143
        Accessible.description: chosen ? screen.words("Selected", "Seleccionado") : ""
        enabled: !desktopSettings.busy
        text: night ? screen.words("Dark", "Oscuro") : screen.words("Light", "Claro")
        onClicked: desktopSettings.setDark(night)
        padding: 9
        contentItem: ColumnLayout {
            spacing: 8
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 7
                color: "#141e4d"
                clip: true
                Image {
                    anchors.fill: parent
                    source: wallpaperUrl
                    sourceSize.width: 450
                    fillMode: Image.PreserveAspectCrop
                }
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * .67
                    height: parent.height * .68
                    radius: 6
                    color: tile.night ? "#202539" : "#eff2ff"
                    border.color: tile.night ? "#555f82" : "#b9c9f8"
                    Rectangle {
                        x: 8
                        y: 7
                        height: 4
                        width: parent.width * .22
                        radius: 2
                        color: "#8296eb"
                    }
                    Rectangle {
                        x: 8
                        y: 19
                        height: 4
                        width: parent.width * .49
                        radius: 2
                        color: tile.night ? "#8692b3" : "#9caacc"
                    }
                }
            }
            Label {
                Layout.alignment: Qt.AlignHCenter
                text: tile.text
                color: screen.ink
                font.pixelSize: 14
            }
        }
        background: Rectangle {
            radius: 12
            color: screen.surface
            border.color: tile.chosen || tile.activeFocus ? screen.accent : screen.border
            border.width: tile.chosen || tile.activeFocus ? 2 : 1
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.preferredWidth: 230
            Layout.fillHeight: true
            color: screen.sidebarColor

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 15
                spacing: 12

                Label {
                    text: screen.words("Settings", "Ajustes")
                    color: screen.ink
                    font.pixelSize: 22
                    font.weight: Font.DemiBold
                }
                TextField {
                    id: search
                    Layout.fillWidth: true
                    placeholderText: screen.words("Search settings", "Buscar en Ajustes")
                    color: screen.ink
                    placeholderTextColor: screen.secondary
                    Accessible.name: placeholderText
                    leftPadding: 11
                    background: Rectangle {
                        radius: 9
                        color: screen.surface
                        border.color: search.activeFocus ? screen.accent : screen.border
                    }
                }
                ListView {
                    Layout.fillHeight: true
                    Layout.fillWidth: true
                    clip: true
                    spacing: 3
                    model: {
                        const query = screen.searchKey(search.text)
                        return sections.filter(section => screen.searchKey(section[screen.spanish ? 3 : 2]).includes(query))
                    }
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                    delegate: ItemDelegate {
                        id: entry
                        required property var modelData
                        width: ListView.view.width - 6
                        height: 38
                        text: modelData[screen.spanish ? 3 : 2]
                        highlighted: modelData[0] === screen.selected[0]
                        onClicked: {
                            screen.selected = modelData
                            screen.notice = ""
                        }
                        contentItem: RowLayout {
                            spacing: 8
                            AppIcon { icon: entry.modelData[1]; Layout.preferredWidth: 23; Layout.preferredHeight: 23 }
                            Label {
                                text: entry.text
                                color: screen.ink
                                font.pixelSize: 13
                                font.bold: entry.highlighted
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }
                        }
                        background: Rectangle {
                            radius: 8
                            color: entry.highlighted ? Qt.tint(screen.surface, "#508090ed")
                                  : entry.hovered ? screen.surface : "transparent"
                            border.color: screen.accent
                            border.width: entry.activeFocus ? 1 : 0
                        }
                    }
                }
                Label {
                    text: "ONE OS 12.0"
                    color: screen.secondary
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }
            }
        }

        ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true
            ColumnLayout {
                width: parent.width
                spacing: 16
                RowLayout {
                    Layout.fillWidth: true
                    Layout.margins: 25
                    Layout.bottomMargin: 2
                    spacing: 14
                    AppIcon { icon: screen.selected[1]; Layout.preferredWidth: 43; Layout.preferredHeight: 43 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        Label {
                            text: screen.selected[screen.spanish ? 3 : 2]
                            color: screen.ink
                            font.pixelSize: 26
                            font.weight: Font.DemiBold
                        }
                        Label {
                            text: screen.selected[screen.spanish ? 5 : 4]
                            color: screen.secondary
                            font.pixelSize: 14
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.margins: 25
                    Layout.topMargin: 3
                    spacing: 10
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        visible: screen.selected[0] === "appearance"
                        ThemeTile { night: false }
                        ThemeTile { night: true }
                    }
                    DetailButton {
                        visible: screen.selected[0] === "appearance"
                        artwork: "wallpaper"
                        text: screen.words("Wallpaper", "Fondo de pantalla")
                        onClicked: screen.openModule("kcm_wallpaper")
                    }
                    DetailButton {
                        visible: screen.selected[0] === "notifications" || screen.selected[0] === "sound"
                        artwork: "sound"
                        text: screen.words("System sounds", "Sonidos del sistema")
                        onClicked: screen.openModule("kcm_soundtheme")
                    }
                    DetailButton {
                        visible: screen.selected[0] === "general"
                        artwork: "updates"
                        text: screen.words("One OS updates", "Actualizaciones de One OS")
                        onClicked: screen.openMaintenance("updates")
                    }
                    DetailButton {
                        visible: screen.selected[0] === "general"
                        artwork: "recovery"
                        text: screen.words("Recovery and backups", "Recuperación y copias")
                        onClicked: screen.openMaintenance("recovery")
                    }
                    DetailButton {
                        artwork: screen.selected[1]
                        text: screen.selected[0] === "general" ? screen.words("System information", "Información del sistema")
                              : screen.selected[0] === "appearance" ? screen.words("Advanced appearance settings", "Ajustes avanzados de apariencia")
                              : screen.words("Open settings", "Abrir ajustes")
                        onClicked: screen.openModule(screen.selected[6])
                    }
                    Label {
                        visible: screen.notice.length > 0
                        text: screen.notice
                        color: screen.secondary
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                    }
                }
            }
        }
    }
}
