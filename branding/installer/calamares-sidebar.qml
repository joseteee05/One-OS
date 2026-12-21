import QtQuick
import io.calamares.ui 1.0

Rectangle {
    id: header
    height: 64
    color: "#f6f7fb"

    // Calamares exposes the translated page names through its step model.
    Repeater {
        model: ViewManager
        delegate: Item {
            required property int index
            required property string display

            anchors.fill: parent
            // The language, country and account pages have their own heading.
            visible: index > 1 && index !== 4 && index === ViewManager.currentStepIndex

            readonly property var icons: ["logo.png", "language.png", "keyboard.png",
                                           "disks.png", "users.png", "tasks.png",
                                           "logo.png", "logo.png"]

            Column {
                anchors.centerIn: parent
                spacing: 2

                Image {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 28
                    height: 28
                    source: icons[index] || "logo.png"
                    fillMode: Image.PreserveAspectFit
                    mipmap: true
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: display
                    textFormat: Text.PlainText
                    color: "#1c2742"
                    font.pixelSize: 20
                    font.weight: Font.DemiBold
                    Accessible.role: Accessible.Heading
                }
            }
        }
    }
}
