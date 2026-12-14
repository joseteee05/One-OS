import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: screen
    title: words("Settings", "Ajustes") + " • ONE OS"
    width: Math.min(1130, Screen.width - 40)
    height: Math.min(780, Screen.height - 70)
    minimumWidth: 735
    minimumHeight: 480
    flags: Qt.Window | Qt.FramelessWindowHint
    visible: true
    color: dark ? "#172440" : "#e8effb"

    readonly property bool spanish: Qt.locale().name.startsWith("es")
    readonly property bool dark: desktopSettings.dark
    readonly property real material: desktopSettings.glassStrength / 100
    readonly property color ink: dark ? "#f5f7ff" : "#18253b"
    readonly property color secondary: dark ? "#c2cde7" : "#3e5070"
    readonly property color rim: dark ? "#694f669f" : "#cffbffff"
    readonly property color panelTone: dark ? "#293955" : "#edf3ff"
    readonly property color panel: glassColor(panelTone, 1 - material * .24)
    readonly property color panelHover: dark ? "#354b70" : "#f8fbff"
    readonly property color accent: dark ? "#83c7ff" : "#166cbd"
    readonly property color selection: dark ? "#674285bc" : "#6376b9ff"
    readonly property var groups: [
        [words("System", "Sistema"), ["general", "tools", "appearance", "desktop", "displays", "language", "accessibility"]],
        [words("Connections", "Conexiones"), ["wifi", "bluetooth", "printers"]],
        [words("Devices", "Dispositivos"), ["sound", "notifications", "energy", "keyboard", "mouse", "touchpad"]],
        [words("Accounts and privacy", "Usuarios y privacidad"), ["users", "privacy", "defaults"]]
    ]
    property var history: [sections.find(entry => entry[0] === requestedSection) || sections[0]]
    property int position: 0
    readonly property var selected: history[position]
    property string notice: ""

    function words(english, translated) {
        return spanish ? translated : english
    }

    function glassColor(color, opacity) {
        return Qt.rgba(color.r, color.g, color.b, opacity)
    }

    function searchKey(text) {
        return text.toLocaleLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "")
    }

    function navigate(entry) {
        if (entry[0] !== selected[0]) {
            history = history.slice(0, position + 1).concat([entry])
            position = history.length - 1
        }
    }

    function openModule(module) {
        if (!desktopSettings.openModule(module))
            notice = words("This setting could not be opened.", "No se pudo abrir este ajuste.")
    }

    function openMaintenance(action) {
        if (!desktopSettings.openMaintenance(action))
            notice = words("This tool could not be opened.", "No se pudo abrir esta herramienta.")
    }

    function openTool(tool) {
        if (!desktopSettings.openTool(tool))
            notice = words("This tool could not be opened.", "No se pudo abrir esta herramienta.")
    }

    function toggleMaximized() {
        if (screen.visibility === Window.Maximized)
            screen.showNormal()
        else
            screen.showMaximized()
    }

    onSelectedChanged: notice = ""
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

    Timer {
        interval: 5000
        repeat: true
        running: screen.active && screen.selected[0] === "wifi"
        triggeredOnStart: true
        onTriggered: desktopSettings.refreshWifi()
    }

    component VividIcon: Image {
        property string artwork: ""
        source: artwork ? iconsDir + "oneos-vivid-" + artwork + ".png" : ""
        fillMode: Image.PreserveAspectFit
        sourceSize.width: 96
        sourceSize.height: 96
    }

    component ChromeButton: Button {
        id: chrome
        implicitWidth: 34
        implicitHeight: 30
        hoverEnabled: true
        contentItem: Label {
            text: chrome.text
            color: screen.ink
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.pixelSize: 17
        }
        background: Rectangle {
            radius: 11
            color: chrome.hovered ? screen.panelHover : screen.panel
            border.color: chrome.activeFocus ? screen.accent : screen.rim
            opacity: chrome.enabled ? 1 : .45
        }
    }

    component Card: Rectangle {
        id: card
        default property alias contents: body.data
        Layout.fillWidth: true
        implicitHeight: body.implicitHeight + 30
        radius: 19
        border.color: screen.rim
        color: screen.panel
        ColumnLayout {
            id: body
            anchors.fill: parent
            anchors.margins: 15
            spacing: 9
        }
    }

    component ActionRow: Button {
        id: action
        property string detail: ""
        property string artwork: ""
        Layout.fillWidth: true
        implicitHeight: Math.max(61, contentItem.implicitHeight + 22)
        topPadding: 11
        bottomPadding: 11
        leftPadding: 14
        rightPadding: 14
        hoverEnabled: true
        contentItem: RowLayout {
            spacing: 13
            VividIcon {
                visible: action.artwork.length > 0
                artwork: action.artwork
                Layout.preferredWidth: 37
                Layout.preferredHeight: 37
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                Label {
                    text: action.text
                    color: screen.ink
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                }
                Label {
                    visible: action.detail.length > 0
                    text: action.detail
                    color: screen.secondary
                    font.pixelSize: 13
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                }
            }
            Label { text: "›"; color: screen.secondary; font.pixelSize: 24 }
        }
        background: Rectangle {
            radius: 16
            color: action.hovered ? screen.panelHover : screen.panel
            border.color: action.activeFocus ? screen.accent : screen.rim
        }
    }

    component ThemeTile: Button {
        id: tile
        property bool night: false
        readonly property bool chosen: screen.dark === night
        Layout.fillWidth: true
        implicitHeight: 104
        enabled: !desktopSettings.busy
        text: night ? screen.words("Dark", "Oscuro") : screen.words("Light", "Claro")
        onClicked: desktopSettings.setDark(night)
        Accessible.description: chosen ? screen.words("Selected", "Seleccionado") : ""
        contentItem: ColumnLayout {
            spacing: 6
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 10
                color: tile.night ? "#202b4b" : "#afc8ed"
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width * .71
                    height: parent.height * .64
                    radius: 7
                    color: tile.night ? "#354266" : "#f1f6ff"
                    border.color: tile.night ? "#60729b" : "#e5f4ff"
                    Rectangle {
                        width: parent.width * .47
                        height: 5
                        x: 8
                        y: 9
                        radius: 2
                        color: "#589ae6"
                    }
                }
            }
            Label { Layout.alignment: Qt.AlignHCenter; text: tile.text; color: screen.ink; font.pixelSize: 14 }
        }
        background: Rectangle {
            radius: 13
            color: screen.panel
            border.color: tile.chosen || tile.activeFocus ? screen.accent : screen.rim
            border.width: tile.chosen ? 2 : 1
        }
    }

    Rectangle {
        anchors.fill: parent
        border.color: screen.rim
        gradient: Gradient {
            GradientStop { position: 0; color: screen.dark ? "#293c62" : "#cfdef5" }
            GradientStop { position: .58; color: screen.dark ? "#172440" : "#e8effb" }
            GradientStop { position: 1; color: screen.dark ? "#24213e" : "#e2d9ef" }
        }
        Image {
            anchors.fill: parent
            visible: screen.material > 0
            opacity: screen.material * .48
            source: visible ? wallpaperUrl : ""
            asynchronous: true
            fillMode: Image.PreserveAspectCrop
            sourceSize.width: 1024
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 3
        spacing: 0

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 57
            MouseArea {
                anchors.fill: parent
                onPressed: screen.startSystemMove()
                onDoubleClicked: screen.toggleMaximized()
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 17
                spacing: 7
                Label {
                    text: screen.words("One OS Settings", "Ajustes de ONE OS")
                    color: screen.ink
                    font.pixelSize: 16
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                ChromeButton {
                    text: "‹"
                    enabled: screen.position > 0
                    Accessible.name: screen.words("Back", "Atrás")
                    onClicked: --screen.position
                }
                ChromeButton {
                    text: "›"
                    enabled: screen.position + 1 < screen.history.length
                    Accessible.name: screen.words("Forward", "Adelante")
                    onClicked: ++screen.position
                }
                Item { Layout.preferredWidth: 8 }
                ChromeButton {
                    text: "−"
                    Accessible.name: screen.words("Minimize", "Minimizar")
                    onClicked: screen.showMinimized()
                }
                ChromeButton {
                    text: "□"
                    Accessible.name: screen.words("Toggle maximized", "Cambiar tamaño de ventana")
                    onClicked: screen.toggleMaximized()
                }
                ChromeButton {
                    text: "×"
                    Accessible.name: screen.words("Close", "Cerrar")
                    onClicked: screen.close()
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: 13
            Layout.rightMargin: 13
            Layout.bottomMargin: 13
            spacing: 11

            Rectangle {
                Layout.preferredWidth: screen.width >= 950 ? 255 : 220
                Layout.fillHeight: true
                radius: 19
                color: screen.dark ? "#55243360" : "#6ab6cbef"
                border.color: screen.rim

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 11
                    spacing: 9

                    TextField {
                        id: search
                        Layout.fillWidth: true
                        implicitHeight: 37
                        placeholderText: screen.words("Search settings", "Buscar en Ajustes")
                        color: screen.ink
                        placeholderTextColor: screen.secondary
                        Accessible.name: placeholderText
                        leftPadding: 12
                        background: Rectangle {
                            radius: 12
                            color: screen.panel
                            border.color: search.activeFocus ? screen.accent : screen.rim
                        }
                    }

                    ScrollView {
                        id: nav
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        contentWidth: availableWidth
                        clip: true
                        ColumnLayout {
                            width: nav.availableWidth
                            spacing: 10

                            Repeater {
                                model: screen.groups
                                delegate: ColumnLayout {
                                    id: group
                                    required property var modelData
                                    readonly property var entries: group.modelData[1].map(key => sections.find(entry => entry[0] === key))
                                        .filter(entry => screen.searchKey(entry[screen.spanish ? 3 : 2]).includes(screen.searchKey(search.text)))
                                    visible: entries.length > 0
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Label {
                                        text: group.modelData[0]
                                        color: screen.secondary
                                        font.pixelSize: 12
                                        font.weight: Font.DemiBold
                                        Layout.leftMargin: 8
                                        Layout.topMargin: 4
                                    }
                                    Repeater {
                                        model: group.entries
                                        delegate: ItemDelegate {
                                            id: entry
                                            required property var modelData
                                            Layout.fillWidth: true
                                            implicitHeight: 36
                                            text: modelData[screen.spanish ? 3 : 2]
                                            highlighted: modelData[0] === screen.selected[0]
                                            onClicked: screen.navigate(modelData)
                                            contentItem: RowLayout {
                                                spacing: 8
                                                VividIcon {
                                                    artwork: entry.modelData[1]
                                                    Layout.preferredWidth: 24
                                                    Layout.preferredHeight: 24
                                                }
                                                Label {
                                                    text: entry.text
                                                    color: screen.ink
                                                    font.pixelSize: 14
                                                    font.weight: entry.highlighted ? Font.DemiBold : Font.Normal
                                                    Layout.fillWidth: true
                                                    elide: Text.ElideRight
                                                }
                                            }
                                            background: Rectangle {
                                                radius: 10
                                                color: entry.highlighted ? screen.selection : entry.hovered ? screen.panel : "transparent"
                                                border.color: entry.activeFocus ? screen.accent : "transparent"
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    Label {
                        text: "ONE OS" + (desktopSettings.releaseVersion ? " " + desktopSettings.releaseVersion : "")
                        color: screen.secondary
                        font.pixelSize: 12
                        Layout.leftMargin: 8
                    }
                }
            }

            ScrollView {
                id: details
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: availableWidth
                clip: true

                ColumnLayout {
                    width: details.availableWidth - 8
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: 9
                        Layout.rightMargin: 10
                        Layout.topMargin: 12
                        Layout.bottomMargin: 13
                        spacing: 16
                        VividIcon {
                            artwork: screen.selected[1]
                            Layout.preferredWidth: 65
                            Layout.preferredHeight: 65
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 4
                            Label {
                                text: screen.selected[screen.spanish ? 3 : 2]
                                color: screen.ink
                                font.pixelSize: 31
                                font.weight: Font.Bold
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                            }
                            Label {
                                text: screen.selected[screen.spanish ? 5 : 4]
                                color: screen.secondary
                                font.pixelSize: 15
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                            }
                        }
                    }

                    ColumnLayout {
                        visible: screen.selected[0] === "general"
                        Layout.fillWidth: true
                        spacing: 9
                        ActionRow {
                            text: screen.words("System information", "Información del dispositivo")
                            detail: screen.words("Model, processor, memory and system version.", "Modelo, procesador, memoria y versión del sistema.")
                            artwork: "about"
                            onClicked: screen.openModule("kcm_about-distro")
                        }
                        ActionRow {
                            text: screen.words("Software updates", "Actualización de software")
                            detail: screen.words("Install signed packages and repair interrupted updates.", "Instala paquetes firmados y repara actualizaciones interrumpidas.")
                            artwork: "updates"
                            onClicked: screen.openMaintenance("updates")
                        }
                        Card {
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 13
                                VividIcon { artwork: "storage"; Layout.preferredWidth: 37; Layout.preferredHeight: 37 }
                                Label {
                                    text: screen.words("System storage", "Almacenamiento del sistema")
                                    color: screen.ink
                                    font.pixelSize: 16
                                    font.weight: Font.DemiBold
                                    Layout.fillWidth: true
                                    wrapMode: Text.Wrap
                                }
                            }
                            Label { text: desktopSettings.storageSummary; color: screen.secondary; Layout.alignment: Qt.AlignRight }
                            ProgressBar {
                                id: storage
                                Layout.fillWidth: true
                                value: desktopSettings.storageUsed
                                Accessible.name: screen.words("Storage in use", "Almacenamiento en uso")
                                background: Rectangle {
                                    implicitHeight: 11
                                    radius: 5.5
                                    color: screen.selection
                                }
                                contentItem: Item {
                                    Rectangle {
                                        width: storage.visualPosition * parent.width
                                        height: parent.height
                                        radius: 5.5
                                        color: screen.accent
                                    }
                                }
                            }
                        }
                        ActionRow {
                            text: screen.words("Backups and recovery", "Copias y recuperación")
                            detail: screen.words("Save your files, restore a backup or prepare to reinstall.", "Guarda tus archivos, restaura una copia o prepara la reinstalación.")
                            artwork: "recovery"
                            onClicked: screen.openMaintenance("recovery")
                        }
                    }

                    ColumnLayout {
                        visible: screen.selected[0] === "tools"
                        Layout.fillWidth: true
                        spacing: 9

                        Repeater {
                            model: screen.selected[0] === "tools" ? [
                                ["diagnostics", "about", "Hardware diagnostics", "Diagnóstico de hardware",
                                 "Inspect detected devices and export a report.", "Comprueba los dispositivos detectados y exporta un informe."],
                                ["disks", "backup", "Storage inspection", "Revisión de unidades",
                                 "Check each drive’s model and capacity.", "Comprueba el modelo y la capacidad de cada unidad."],
                                ["repair-boot-menu", "recovery", "Repair the boot menu", "Reparar el menú de arranque",
                                 "Regenerate GRUB from the kernels on this disk.", "Regenera GRUB con los núcleos del disco."],
                                ["graphics-once", "display", "Test accelerated graphics", "Probar gráficos acelerados",
                                 "Use acceleration on the next boot. Compatible graphics remain the default.",
                                 "Usa aceleración en el próximo arranque. El modo compatible sigue siendo el predeterminado."],
                                ["rollback", "updates", "Undo a desktop update", "Deshacer una actualización del escritorio",
                                 "Restore the previous verified package.", "Restaura el paquete verificado anterior."],
                                ["search", "search", "Search One OS", "Buscar en One OS",
                                 "Find applications, indexed files and settings.", "Busca aplicaciones, archivos indexados y ajustes."],
                                ["workspaces", "dock", "Workspace applications", "Apps del espacio de trabajo",
                                 "Save a group to reopen together.", "Guarda un grupo de aplicaciones para abrirlas juntas."],
                                ["tiles", "display", "Window shortcuts", "Atajos de ventanas",
                                 "Use the Plasma tiling controls.", "Consulta los controles de mosaico de Plasma."],
                                ["activity", "about", "System activity", "Actividad del sistema",
                                 "See apps using CPU, memory and storage.", "Consulta el consumo de CPU, memoria y almacenamiento."],
                                ["autostart", "power", "Startup applications", "Apps al iniciar sesión",
                                 "Choose which applications start with your session.", "Elige qué aplicaciones se abren al iniciar sesión."],
                                ["history", "backup", "File versions", "Versiones de archivos",
                                 "Track selected files and restore a copy of an earlier version.", "Guarda versiones de archivos elegidos y recupera copias."],
                                ["games", "app-library", "Game mode", "Modo Juego",
                                 "Launch an executable with GameMode and an optional performance overlay.", "Abre un juego con GameMode y estadísticas opcionales."],
                                ["phone", "link", "Connect a phone", "Vincular un móvil",
                                 "Pair devices and transfer files with KDE Connect.", "Vincula dispositivos y envía archivos con KDE Connect."],
                                ["scan", "printer", "Scan a document", "Escanear un documento",
                                 "Open the scanner and combine pages in a PDF.", "Abre el escáner y guarda varias páginas en PDF."],
                                ["media", "privacy", "Camera and microphone activity", "Actividad de cámara y micrófono",
                                 "Inspect active on-device PipeWire capture streams.", "Consulta los flujos de captura activos en PipeWire."],
                                ["lock", "privacy", "Lock screen and contrast", "Bloqueo y contraste",
                                 "Open lock screen and accessibility controls.", "Abre los controles de bloqueo y accesibilidad."],
                            ] : []

                            ActionRow {
                                required property var modelData
                                artwork: modelData[1]
                                text: screen.words(modelData[2], modelData[3])
                                detail: screen.words(modelData[4], modelData[5])
                                onClicked: screen.openTool(modelData[0])
                            }
                        }
                    }

                    Card {
                        visible: screen.selected[0] === "touchpad"

                        Label {
                            text: screen.words("Test clicks and scrolling", "Prueba de clics y desplazamiento")
                            color: screen.ink
                            font.pixelSize: 17
                        }

                        Rectangle {
                            id: touchTest
                            property string result: screen.words("Use the touchpad inside this area", "Usa el panel táctil dentro de esta zona")
                            Layout.fillWidth: true
                            Layout.preferredHeight: 128
                            color: screen.dark ? "#1c2943" : "#dce8f9"
                            radius: 12
                            border.color: screen.rim

                            Text {
                                anchors.centerIn: parent
                                text: touchTest.result
                                color: screen.ink
                                font.pixelSize: 15
                            }

                            MouseArea {
                                anchors.fill: parent
                                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                                onClicked: function(event) {
                                    touchTest.result = event.button === Qt.RightButton
                                        ? screen.words("Right click", "Clic derecho")
                                        : event.button === Qt.MiddleButton
                                          ? screen.words("Middle click", "Clic central")
                                          : screen.words("Left click", "Clic izquierdo")
                                }
                                onWheel: function(event) {
                                    touchTest.result = screen.words("Scroll detected", "Desplazamiento detectado")
                                    event.accepted = true
                                }
                            }
                        }
                    }

                    ColumnLayout {
                        visible: screen.selected[0] === "appearance"
                        Layout.fillWidth: true
                        spacing: 10
                        Item {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 180
                            clip: true
                            Image {
                                anchors.fill: parent
                                source: wallpaperUrl
                                fillMode: Image.PreserveAspectCrop
                                sourceSize.width: 850
                            }
                            Rectangle {
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                height: 23
                                color: screen.dark ? "#9d25345a" : "#b3d9e8ff"
                                Label {
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.left: parent.left
                                    anchors.leftMargin: 12
                                    text: "ONE OS"
                                    color: screen.ink
                                    font.pixelSize: 10
                                    font.weight: Font.DemiBold
                                }
                            }
                            Rectangle {
                                anchors.horizontalCenter: parent.horizontalCenter
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 12
                                width: dockIcons.implicitWidth + 26
                                height: 43
                                radius: 16
                                color: screen.dark ? "#b0425b8d" : "#b3d9e8ff"
                                border.color: screen.rim
                                Row {
                                    id: dockIcons
                                    anchors.centerIn: parent
                                    spacing: 7
                                    Repeater {
                                        model: ["files", "browser", "settings", "store", "notes", "clock"]
                                        delegate: Image {
                                            required property string modelData
                                            width: 29
                                            height: 29
                                            fillMode: Image.PreserveAspectFit
                                            source: modelData === "browser" ? browserIconUrl
                                                 : iconsDir + "oneos-vivid-" + modelData + ".png"
                                            sourceSize.width: 72
                                            sourceSize.height: 72
                                        }
                                    }
                                }
                            }
                        }
                        Card {
                            Label {
                                text: screen.words("Appearance mode", "Modo de apariencia")
                                color: screen.ink
                                font.pixelSize: 16
                                font.weight: Font.DemiBold
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                ThemeTile { night: false }
                                ThemeTile { night: true }
                            }
                        }
                        Card {
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Label {
                                        text: "Liquid Glass"
                                        color: screen.ink
                                        font.pixelSize: 17
                                        font.weight: Font.DemiBold
                                    }
                                    Label {
                                        Layout.fillWidth: true
                                        text: screen.words("Adjust the translucent finish over the Settings backdrop.",
                                                           "Ajusta el acabado translúcido sobre el fondo de Ajustes.")
                                        color: screen.secondary
                                        wrapMode: Text.Wrap
                                    }
                                }
                                Switch {
                                    id: glassToggle
                                    Accessible.name: "Liquid Glass"
                                    checked: desktopSettings.glassStrength > 0
                                    onToggled: desktopSettings.setGlassStrength(checked ? 25 : 0)
                                    indicator: Rectangle {
                                        implicitWidth: 52
                                        implicitHeight: 28
                                        x: glassToggle.leftPadding
                                        y: (glassToggle.height - height) / 2
                                        radius: height / 2
                                        color: glassToggle.checked ? screen.accent : screen.selection
                                        border.color: glassToggle.activeFocus ? screen.accent : screen.rim
                                        Rectangle {
                                            width: 20
                                            height: 20
                                            radius: 10
                                            x: glassToggle.checked ? parent.width - width - 4 : 4
                                            anchors.verticalCenter: parent.verticalCenter
                                            color: "#f4f8ff"
                                        }
                                    }
                                }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                Label {
                                    text: screen.words("Intensity", "Intensidad")
                                    color: screen.ink
                                }
                                Slider {
                                    id: glassSlider
                                    Layout.fillWidth: true
                                    Accessible.name: screen.words("Liquid Glass intensity", "Intensidad de Liquid Glass")
                                    from: 0
                                    to: 60
                                    stepSize: 5
                                    value: desktopSettings.glassStrength
                                    onMoved: desktopSettings.setGlassStrength(value)
                                    background: Rectangle {
                                        x: glassSlider.leftPadding
                                        y: (glassSlider.height - height) / 2
                                        width: glassSlider.availableWidth
                                        height: 6
                                        radius: 3
                                        color: screen.selection
                                        Rectangle {
                                            width: parent.width * glassSlider.visualPosition
                                            height: parent.height
                                            radius: 3
                                            color: screen.accent
                                        }
                                    }
                                    handle: Rectangle {
                                        x: glassSlider.leftPadding + glassSlider.visualPosition * (glassSlider.availableWidth - width)
                                        y: (glassSlider.height - height) / 2
                                        implicitWidth: 20
                                        implicitHeight: 20
                                        radius: 10
                                        color: "#f4f8ff"
                                        border.color: glassSlider.activeFocus ? screen.accent : screen.rim
                                    }
                                }
                                Label {
                                    text: desktopSettings.glassStrength + "%"
                                    color: screen.secondary
                                }
                            }
                        }
                        ActionRow {
                            artwork: "wallpaper"
                            text: screen.words("Wallpaper", "Fondo de pantalla")
                            onClicked: screen.openModule("kcm_wallpaper")
                        }
                        ActionRow {
                            artwork: "dock"
                            text: screen.words("Desktop and Dock", "Escritorio y Dock")
                            onClicked: screen.navigate(sections.find(entry => entry[0] === "desktop"))
                        }
                        ActionRow {
                            artwork: "appearance"
                            text: screen.words("Advanced appearance settings", "Ajustes avanzados de apariencia")
                            onClicked: screen.openModule("kcm_lookandfeel")
                        }
                    }

                    ColumnLayout {
                        visible: screen.selected[0] === "wifi"
                        Layout.fillWidth: true
                        spacing: 10
                        Card {
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Label { text: "Wi-Fi"; color: screen.ink; font.pixelSize: 18; font.weight: Font.DemiBold }
                                    Label {
                                        Layout.fillWidth: true
                                        text: desktopSettings.wifiAvailable
                                            ? (desktopSettings.wifiHardwareEnabled
                                                ? screen.words("Wireless networking", "Conexión inalámbrica")
                                                : screen.words("The device has disabled its Wi-Fi radio.", "El equipo ha desactivado su radio Wi-Fi."))
                                            : screen.words("No Wi-Fi adapter detected on this device.", "Este equipo no detecta un adaptador Wi-Fi.")
                                        color: screen.secondary
                                        wrapMode: Text.Wrap
                                    }
                                }
                                Switch {
                                    id: radioSwitch
                                    checked: desktopSettings.wifiEnabled && desktopSettings.wifiAvailable && desktopSettings.wifiHardwareEnabled
                                    enabled: desktopSettings.wifiAvailable && desktopSettings.wifiHardwareEnabled
                                    Accessible.name: "Wi-Fi"
                                    onClicked: desktopSettings.setWifiEnabled(checked)
                                    indicator: Rectangle {
                                        x: radioSwitch.leftPadding
                                        y: (radioSwitch.height - height) / 2
                                        implicitWidth: 47
                                        implicitHeight: 27
                                        radius: 13.5
                                        color: radioSwitch.checked ? screen.accent : screen.selection
                                        border.color: radioSwitch.activeFocus ? screen.accent : screen.rim
                                        opacity: radioSwitch.enabled ? 1 : .65
                                        Rectangle {
                                            x: radioSwitch.checked ? parent.width - width - 3 : 3
                                            y: 3
                                            width: 21
                                            height: 21
                                            radius: 10.5
                                            color: "#f6fbff"
                                        }
                                    }
                                }
                            }
                        }
                        Card {
                            visible: !!desktopSettings.currentNetwork.name
                            RowLayout {
                                Layout.fillWidth: true
                                VividIcon { artwork: "wifi"; Layout.preferredWidth: 41; Layout.preferredHeight: 41 }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Label {
                                        text: desktopSettings.currentNetwork.name || ""
                                        color: screen.ink
                                        font.pixelSize: 17
                                        font.weight: Font.DemiBold
                                        Layout.fillWidth: true
                                        wrapMode: Text.Wrap
                                    }
                                    Label {
                                        text: screen.words("Connected", "Conectado") + " · " + (desktopSettings.currentNetwork.strength || 0) + "%"
                                            + (desktopSettings.currentNetwork.frequency ? " · " + desktopSettings.currentNetwork.frequency + " MHz" : "")
                                        color: screen.secondary
                                    }
                                }
                            }
                        }
                        Card {
                            visible: desktopSettings.wifiAvailable && desktopSettings.wifiEnabled
                            RowLayout {
                                Layout.fillWidth: true
                                Label {
                                    text: screen.words("Available networks", "Redes disponibles")
                                    color: screen.ink
                                    font.pixelSize: 16
                                    font.weight: Font.DemiBold
                                    Layout.fillWidth: true
                                }
                                ChromeButton {
                                    text: "↻"
                                    enabled: !desktopSettings.wifiScanning
                                    Accessible.name: screen.words("Scan for networks", "Buscar redes")
                                    onClicked: desktopSettings.scanWifi()
                                }
                            }
                            Label {
                                visible: desktopSettings.wifiScanning || desktopSettings.networks.length === 0
                                text: desktopSettings.wifiScanning ? screen.words("Scanning…", "Buscando…")
                                    : screen.words("No networks detected yet.", "Todavía no se detectan redes.")
                                color: screen.secondary
                            }
                            Repeater {
                                model: desktopSettings.networks
                                delegate: ActionRow {
                                    required property var modelData
                                    text: modelData.name
                                    detail: modelData.strength + "% · " + (modelData.secured
                                        ? screen.words("Secured network", "Red protegida") : screen.words("Open network", "Red abierta"))
                                    artwork: "wifi"
                                    onClicked: screen.openModule("kcm_networkmanagement")
                                }
                            }
                            Label {
                                Layout.fillWidth: true
                                text: desktopSettings.wifiError
                                visible: text.length > 0
                                color: screen.secondary
                                wrapMode: Text.Wrap
                            }
                        }
                        ActionRow {
                            artwork: "network"
                            text: screen.words("Manage connections", "Gestionar conexiones")
                            detail: screen.words("Connect to a network or change saved connection settings.", "Conéctate a una red o cambia los ajustes de las conexiones guardadas.")
                            onClicked: screen.openModule("kcm_networkmanagement")
                        }
                    }

                    ColumnLayout {
                        visible: screen.selected[0] === "privacy"
                        Layout.fillWidth: true
                        spacing: 9
                        ActionRow {
                            artwork: "privacy"
                            text: screen.words("Recent file history", "Historial de archivos recientes")
                            detail: screen.words("Choose what is saved in your recent files list.", "Elige qué se guarda en la lista de archivos recientes.")
                            onClicked: screen.openModule("kcm_recentFiles")
                        }
                        ActionRow {
                            artwork: "secure-network"
                            text: screen.words("Firewall", "Cortafuegos")
                            detail: screen.words("Review and manage rules for incoming connections.", "Revisa y gestiona las reglas de las conexiones entrantes.")
                            onClicked: screen.openModule("kcm_firewall")
                        }
                        ActionRow {
                            artwork: "privacy"
                            text: screen.words("Lock screen", "Pantalla de bloqueo")
                            detail: screen.words("Set when the system locks and requires your password.", "Configura cuándo se bloquea el sistema y cuándo pide la contraseña.")
                            onClicked: screen.openModule("kcm_screenlocker")
                        }
                    }

                    ActionRow {
                        visible: screen.selected[0] === "sound" || screen.selected[0] === "notifications"
                        artwork: "sound"
                        text: screen.words("System sounds", "Sonidos del sistema")
                        onClicked: screen.openModule("kcm_soundtheme")
                    }
                    ActionRow {
                        visible: !["general", "tools", "appearance", "wifi", "privacy"].includes(screen.selected[0])
                        artwork: screen.selected[1]
                        text: screen.words("Open settings", "Abrir ajustes")
                        detail: screen.selected[screen.spanish ? 5 : 4]
                        onClicked: screen.openModule(screen.selected[6])
                    }
                    Label {
                        visible: screen.notice.length > 0
                        text: screen.notice
                        color: screen.secondary
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                    }
                }
            }
        }
    }

    MouseArea {
        width: 15
        height: 15
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        enabled: screen.visibility !== Window.Maximized
        cursorShape: Qt.SizeFDiagCursor
        onPressed: screen.startSystemResize(Qt.RightEdge | Qt.BottomEdge)
    }
}
