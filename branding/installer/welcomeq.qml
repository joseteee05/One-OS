import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import io.calamares.ui 1.0

Rectangle {
    id: page
    color: "#f6f7fb"

    readonly property bool spanish: /siguiente|continuar/i.test(ViewManager.nextLabel.replace("&", ""))

    ColumnLayout {
        width: Math.min(parent.width - 44, 472)
        anchors.centerIn: parent
        spacing: 18

        SetupHeader {
            Layout.fillWidth: true
            artwork: "logo.png"
            iconSize: 66
            titleSize: 30
            title: page.spanish ? "Instalar One OS" : "Install One OS"
            subtitle: page.spanish ? "Selecciona el idioma de la instalación y del sistema."
                                   : "Choose the language for setup and your system."
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(228, Math.max(118, page.height - 230))
            color: "#ffffff"
            radius: 15
            border.width: languages.activeFocus ? 2 : 1
            border.color: languages.activeFocus ? "#365fc0" : "#d5deed"

            ListView {
                id: languages
                objectName: "oneos-language-list"
                anchors.fill: parent
                anchors.margins: 7
                clip: true
                model: config ? config.languagesModel : null
                currentIndex: config ? config.localeIndex : -1
                boundsBehavior: Flickable.StopAtBounds
                activeFocusOnTab: true
                Accessible.name: page.spanish ? "Idioma" : "Language"
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                function select(index) {
                    if (config && index >= 0 && index < count && index !== config.localeIndex)
                        config.localeIndex = index
                }

                Keys.onUpPressed: select(currentIndex - 1)
                Keys.onDownPressed: select(currentIndex + 1)
                Keys.onPressed: function(event) {
                    if (event.key === Qt.Key_Home) {
                        select(0)
                        event.accepted = true
                    } else if (event.key === Qt.Key_End) {
                        select(count - 1)
                        event.accepted = true
                    }
                }

                onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)
                Component.onCompleted: positionViewAtIndex(currentIndex, ListView.Contain)

                delegate: ItemDelegate {
                    id: language
                    required property int index
                    required property string label
                    readonly property bool selected: config && index === config.localeIndex
                    width: languages.width - 10
                    height: 32
                    text: label
                    Accessible.selected: selected
                    focusPolicy: Qt.NoFocus

                    onClicked: {
                        languages.forceActiveFocus()
                        languages.select(index)
                    }

                    background: Rectangle {
                        radius: 8
                        color: language.selected ? "#244da7" : language.hovered ? "#edf2fc" : "transparent"
                    }

                    contentItem: Text {
                        text: language.label
                        elide: Text.ElideRight
                        verticalAlignment: Text.AlignVCenter
                        color: language.selected ? "#ffffff" : "#25314c"
                        font.pixelSize: 15
                    }
                }
            }
        }

        ListView {
            Layout.fillWidth: true
            Layout.preferredHeight: visible ? Math.min(contentHeight, 66) : 0
            clip: true
            visible: count > 0
            model: config ? config.unsatisfiedRequirements : null
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            delegate: Text {
                required property string negatedText
                required property bool mandatory
                width: ListView.view.width - 10
                topPadding: 2
                bottomPadding: 2
                text: negatedText
                color: mandatory ? "#a12436" : "#4d5972"
                font.pixelSize: 13
                wrapMode: Text.WordWrap
            }
        }
    }
}
