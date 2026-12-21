import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import io.calamares.ui 1.0

Rectangle {
    id: page
    color: "#f6f7fb"

    readonly property bool spanish: /atrás|anterior|volver/i.test(ViewManager.backLabel.replace("&", ""))
    readonly property string timezone: config ? config.currentTimezoneCode : ""
    readonly property var country: catalog.entries.find(entry => entry[3].includes(timezone))
    readonly property var countries: catalog.entries.filter(entry =>
        page.fold(entry[1] + " " + entry[2]).includes(page.fold(search.text)))
        .sort((left, right) => page.label(left).localeCompare(page.label(right)))
    property bool showFormats: false
    property string zoneError: ""

    CountryCatalog { id: catalog }

    function label(entry) {
        return page.spanish ? entry[2] : entry[1]
    }

    function fold(value) {
        return value.trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    }

    function chooseZone(zone) {
        if (config && zone) {
            config.setCurrentLocation(zone)
            zoneError = config.currentTimezoneCode === zone ? "" : spanish
                ? "No se pudo aplicar esa zona horaria. Elige otra."
                : "That time zone could not be applied. Choose another."
        }
    }

    function chooseCountry(entry) {
        if (!entry[3].includes(timezone))
            chooseZone(entry[3][0])
    }

    component SetupChoice: ComboBox {
        id: choice
        implicitHeight: 36
        font.pixelSize: 14
        background: Rectangle {
            radius: 10
            color: "#ffffff"
            border.width: choice.activeFocus ? 2 : 1
            border.color: choice.activeFocus ? "#365fc0" : "#d5deed"
        }
    }

    Flickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: form.y * 2 + form.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: form
            width: Math.min(page.width - 44, 472)
            x: (page.width - width) / 2
            y: Math.max(12, (page.height - implicitHeight) / 2)
            spacing: 10

            SetupHeader {
                Layout.fillWidth: true
                artwork: "language.png"
                title: page.spanish ? "Elige tu país o región" : "Choose your country or region"
            }

            SetupField {
                id: search
                Layout.fillWidth: true
                placeholderText: page.spanish ? "Buscar país o región" : "Find a country or region"
                Accessible.name: placeholderText
                onAccepted: {
                    if (page.countries.length === 1)
                        page.chooseCountry(page.countries[0])
                    if (page.countries.length > 0) {
                        areas.forceActiveFocus()
                        areas.currentIndex = 0
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(196, Math.max(110, page.height - 212))
                radius: 14
                color: "#ffffff"
                border.width: areas.activeFocus ? 2 : 1
                border.color: areas.activeFocus ? "#365fc0" : "#d5deed"

                ListView {
                    id: areas
                    anchors.fill: parent
                    anchors.margins: 7
                    model: page.countries
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    activeFocusOnTab: true
                    keyNavigationEnabled: true
                    Accessible.name: search.placeholderText
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    function revealCountry() {
                        const index = page.countries.indexOf(page.country)
                        currentIndex = index >= 0 ? index : (count ? 0 : -1)
                        if (currentIndex >= 0)
                            positionViewAtIndex(currentIndex, ListView.Contain)
                    }

                    Component.onCompleted: Qt.callLater(revealCountry)
                    onModelChanged: Qt.callLater(revealCountry)
                    Keys.onReturnPressed: {
                        if (currentIndex >= 0)
                            page.chooseCountry(page.countries[currentIndex])
                    }
                    Keys.onSpacePressed: {
                        if (currentIndex >= 0)
                            page.chooseCountry(page.countries[currentIndex])
                    }

                    delegate: ItemDelegate {
                        id: option
                        required property var modelData
                        required property int index
                        readonly property bool selected: page.country && modelData[0] === page.country[0]
                        width: areas.width - 10
                        height: 32
                        text: page.label(modelData)
                        focusPolicy: Qt.NoFocus
                        Accessible.selected: selected
                        onClicked: {
                            areas.currentIndex = index
                            areas.forceActiveFocus()
                            page.chooseCountry(modelData)
                        }

                        background: Rectangle {
                            radius: 8
                            border.width: areas.activeFocus && option.ListView.isCurrentItem ? 2 : 0
                            border.color: "#6e54bb"
                            color: option.selected ? "#244da7" : option.hovered ? "#edf2fc" : "transparent"
                        }
                        contentItem: Text {
                            text: option.text
                            color: option.selected ? "#ffffff" : "#25314c"
                            font.pixelSize: 15
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }
                    }
                }

                Text {
                    anchors.centerIn: parent
                    visible: areas.count === 0
                    text: page.spanish ? "No se encontraron países o regiones." : "No matching countries or regions."
                    color: "#495875"
                    font.pixelSize: 14
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: page.spanish ? "Zona horaria" : "Time zone"
                    color: "#495875"
                    font.pixelSize: 14
                }
                SetupChoice {
                    Layout.fillWidth: true
                    Accessible.name: page.spanish ? "Zona horaria" : "Time zone"
                    model: page.country ? page.country[3] : (page.timezone ? [page.timezone] : [])
                    currentIndex: indexOfValue(page.timezone)
                    displayText: currentText.replace(/_/g, " ")
                    onActivated: page.chooseZone(currentText)
                }
            }

            Text {
                Layout.fillWidth: true
                visible: text.length > 0
                text: page.zoneError
                wrapMode: Text.WordWrap
                color: "#a12436"
                font.pixelSize: 13
            }

            Button {
                Layout.alignment: Qt.AlignRight
                flat: true
                checkable: true
                checked: page.showFormats
                text: page.spanish ? "Idioma y formatos" : "Language and formats"
                onToggled: page.showFormats = checked
            }

            GridLayout {
                Layout.fillWidth: true
                visible: page.showFormats
                columns: 2
                rowSpacing: 7
                Text { text: page.spanish ? "Idioma del sistema" : "System language"; color: "#495875" }
                SetupChoice {
                    Layout.fillWidth: true
                    Accessible.name: page.spanish ? "Idioma del sistema" : "System language"
                    model: config ? config.supportedLocales : []
                    currentIndex: config ? indexOfValue(config.currentLanguageCode) : -1
                    onActivated: config.currentLanguageCode = currentText
                }
                Text { text: page.spanish ? "Números y fechas" : "Numbers and dates"; color: "#495875" }
                SetupChoice {
                    Layout.fillWidth: true
                    Accessible.name: page.spanish ? "Números y fechas" : "Numbers and dates"
                    model: config ? config.supportedLocales : []
                    currentIndex: config ? indexOfValue(config.currentLCCode) : -1
                    onActivated: config.currentLCCode = currentText
                }
            }
        }
    }
}
