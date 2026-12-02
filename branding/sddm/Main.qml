import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: screen
    width: 1440
    height: 900
    property date now: new Date()

    component GlassField: TextField {
        implicitHeight: 47
        leftPadding: 16
        rightPadding: 16
        font.pixelSize: 15
        color: "#23302a"
        placeholderTextColor: "#56655b"
        background: Rectangle {
            radius: 17
            color: "#eef3ee"
            border.color: parent.activeFocus ? "#5e7b68" : "#fbfdf8"
        }
    }

    function authenticate() {
        if (username.text.trim().length && password.text.length) {
            feedback.text = qsTr("Signing in…")
            sddm.login(username.text.trim(), password.text, sessions.currentIndex)
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: screen.now = new Date()
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            password.clear()
            feedback.text = qsTr("Sign-in failed. Check your username and password.")
            password.forceActiveFocus()
        }
        function onLoginSucceeded() {
            password.clear()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: "#b3c3b8"
        Image {
            anchors.fill: parent
            source: "wallpaper.svg"
            fillMode: Image.PreserveAspectCrop
            sourceSize.width: 1920
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "#27dfe9de" }
                GradientStop { position: 1; color: "#507c9485" }
            }
        }
    }

    Text {
        anchors { left: parent.left; top: parent.top; margins: 28 }
        text: "One OS  ·  iOne"
        color: "#202f28"
        font.pixelSize: 22
        font.weight: Font.DemiBold
    }

    Column {
        visible: screen.width >= 820
        anchors { left: parent.left; leftMargin: Math.round(screen.width * 0.065); top: parent.top; topMargin: Math.round(screen.height * 0.18) }
        spacing: 3
        Text {
            text: screen.now.toLocaleDateString(Qt.locale(), Locale.LongFormat)
            font.pixelSize: 19
            color: "#394840"
        }
        Text {
            text: Qt.formatTime(screen.now, "HH:mm")
            font.pixelSize: Math.min(154, screen.width * 0.105)
            font.weight: Font.Light
            color: "#f9fcf7"
        }
    }

    Rectangle {
        id: card
        width: Math.min(474, screen.width - 44)
        height: content.implicitHeight + 48
        anchors.verticalCenter: parent.verticalCenter
        x: screen.width >= 820 ? screen.width - width - Math.max(34, screen.width * 0.07) : (screen.width - width) / 2
        radius: 32
        border.color: "#f8fcf7"
        gradient: Gradient {
            GradientStop { position: 0; color: "#eaf6faf5" }
            GradientStop { position: 1; color: "#ecdde8df" }
        }

        ColumnLayout {
            id: content
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 24 }
            spacing: 13
            Image {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 132
                Layout.preferredHeight: 103
                source: "orbit.svg"
                fillMode: Image.PreserveAspectFit
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "One OS"
                color: "#1b2922"
                font.pixelSize: 38
                font.weight: Font.DemiBold
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: qsTr("Sign in to your local account")
                color: "#46594d"
                font.pixelSize: 15
            }
            GlassField {
                id: username
                Layout.fillWidth: true
                Layout.topMargin: 8
                text: userModel.lastUser
                placeholderText: qsTr("Username")
                Accessible.name: placeholderText
                selectByMouse: true
                onAccepted: password.forceActiveFocus()
                Component.onCompleted: {
                    if (text.length)
                        password.forceActiveFocus()
                    else
                        forceActiveFocus()
                }
            }
            GlassField {
                id: password
                Layout.fillWidth: true
                placeholderText: qsTr("Password")
                Accessible.name: placeholderText
                echoMode: TextInput.Password
                inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                onAccepted: screen.authenticate()
            }
            Button {
                Layout.fillWidth: true
                Layout.preferredHeight: 42
                text: qsTr("Sign In")
                enabled: username.text.trim().length > 0 && password.text.length > 0
                onClicked: screen.authenticate()
                background: Rectangle {
                    radius: 13
                    color: parent.down ? "#3e5b4b" : "#526f5b"
                    opacity: parent.enabled ? 1 : 0.48
                }
                contentItem: Text {
                    text: parent.text
                    color: "white"
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    font.weight: Font.DemiBold
                }
            }
            Text {
                id: feedback
                Layout.fillWidth: true
                color: "#913d50"
                wrapMode: Text.WordWrap
                visible: text.length > 0
            }
            ComboBox {
                id: sessions
                Layout.fillWidth: true
                Layout.preferredHeight: 38
                background: Rectangle {
                    radius: 13
                    color: "#edf2ed"
                    border.color: parent.activeFocus ? "#5e7b68" : "#fbfdf8"
                }
                model: sessionModel
                textRole: "name"
                currentIndex: sessionModel.lastIndex
                Accessible.name: qsTr("Desktop session")
            }
        }
    }

    RowLayout {
        anchors { left: parent.left; bottom: parent.bottom; margins: 23 }
        Button {
            text: qsTr("Shut Down")
            visible: sddm.canPowerOff
            onClicked: sddm.powerOff()
        }
        Button {
            text: qsTr("Restart")
            visible: sddm.canReboot
            onClicked: sddm.reboot()
        }
    }
}
