import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import io.calamares.ui 1.0

Rectangle {
    id: footer
    height: 62
    color: "#edf1f8"

    function accelerator(text) {
        const match = /&(\w)/.exec(text)
        return match ? "Alt+" + match[1] : ""
    }

    Rectangle {
        anchors.top: parent.top
        width: parent.width
        height: 1
        color: "#d8dfeb"
    }

    component NavigationButton: Button {
        id: control
        property bool primary: false
        implicitHeight: 38
        implicitWidth: Math.max(100, implicitContentWidth + 34)
        font.pixelSize: 14
        font.weight: primary ? Font.DemiBold : Font.Normal
        focusPolicy: Qt.StrongFocus

        background: Rectangle {
            radius: 11
            border.width: control.visualFocus ? 2 : 1
            border.color: control.visualFocus ? "#7b54cf" : control.primary && control.enabled ? "#2451ae" : "#cbd5e7"
            color: !control.enabled ? "#e4e9f2" : control.primary
                   ? (control.down ? "#1b3d86" : control.hovered ? "#315ebc" : "#244da7")
                   : (control.down ? "#dce4f2" : control.hovered ? "#f1f5ff" : "#ffffff")
        }

        contentItem: Text {
            text: control.text.replace(/&([^&])/g, "$1")
            color: !control.enabled ? "#5c687e" : control.primary ? "#ffffff" : "#25314c"
            font: control.font
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 24
        anchors.rightMargin: 24
        spacing: 8

        NavigationButton {
            text: ViewManager.quitLabel
            enabled: ViewManager.quitEnabled
            visible: ViewManager.quitVisible
            primary: !ViewManager.backAndNextVisible && enabled
            onClicked: ViewManager.quit()
            ToolTip.visible: hovered && ToolTip.text.length > 0
            ToolTip.text: ViewManager.quitTooltip
        }

        Item { Layout.fillWidth: true }

        NavigationButton {
            id: back
            text: ViewManager.backLabel
            enabled: ViewManager.backEnabled
            visible: ViewManager.backAndNextVisible && enabled
            onClicked: ViewManager.back()
        }

        NavigationButton {
            id: next
            readonly property string originalLabel: ViewManager.nextLabel
            readonly property string plainLabel: originalLabel.replace("&", "")
            text: plainLabel === "Next" ? "Continue" : plainLabel === "Siguiente" ? "Continuar" : originalLabel
            primary: true
            enabled: ViewManager.nextEnabled
            visible: ViewManager.backAndNextVisible
            onClicked: ViewManager.next()
        }
    }

    Shortcut {
        sequence: footer.accelerator(back.text)
        enabled: back.enabled && back.visible
        onActivated: ViewManager.back()
    }

    Shortcut {
        sequence: footer.accelerator(next.originalLabel)
        enabled: next.enabled && next.visible
        onActivated: ViewManager.next()
    }
}
