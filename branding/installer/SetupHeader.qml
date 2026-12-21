import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: header

    property url artwork
    property string title
    property string subtitle
    property int iconSize: 46
    property int titleSize: 24

    spacing: 8

    Image {
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: header.iconSize
        Layout.preferredHeight: header.iconSize
        source: header.artwork
        fillMode: Image.PreserveAspectFit
        mipmap: true
    }

    Text {
        Layout.fillWidth: true
        text: header.title
        font.pixelSize: header.titleSize
        font.weight: Font.DemiBold
        color: "#1c2742"
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        Accessible.role: Accessible.Heading
    }

    Text {
        Layout.fillWidth: true
        visible: text.length > 0
        text: header.subtitle
        font.pixelSize: 14
        color: "#495875"
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }
}
