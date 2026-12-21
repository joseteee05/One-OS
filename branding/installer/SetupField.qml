import QtQuick
import QtQuick.Controls.Basic

TextField {
    id: input

    implicitHeight: 38
    font.pixelSize: 15
    color: "#1c2742"
    placeholderTextColor: "#596783"
    selectionColor: "#244da7"
    selectedTextColor: "#ffffff"
    leftPadding: 12
    rightPadding: 12

    background: Rectangle {
        radius: 11
        color: input.enabled ? "#ffffff" : "#edf1f8"
        border.width: input.activeFocus ? 2 : 1
        border.color: input.activeFocus ? "#365fc0" : "#d5deed"
    }
}
